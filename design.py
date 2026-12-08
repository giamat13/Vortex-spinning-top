"""Vortex - a PLA-only, finger-spun top, shape-optimised for long spin time.

Free-form solid of revolution: a short tip, a disc/flywheel whose thickness is evolved, a finger stem.
z = 0 at the tip apex, z up toward the stem; lengths in mm unless noted.
The shape is found by evolve.py, which writes Vortex_<VERSION>.3mf + vortex_<VERSION>_props.json (input of simulate.py).
Versions: preN-VM = candidate N of version M; M goes up only after a real print is approved.
"""
import json, os, subprocess, tempfile
import zipfile
import numpy as np, shapely, trimesh
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

VERSION = 'V2'
NAME = f'Vortex {VERSION}'
RHO = 1240 * 0.98            # kg/m^3, PLA printed at 100% infill
RHO_AIR, NU = 1.2, 1.5e-5    # air at 20 C
G = 9.81
R_STEM = 3.0                 # finger grip radius
TIP_HALF_ANGLE = 40          # deg
TIP_R = 0.4e-3               # m, effective printed tip radius
TIP_STICK = 4.0              # mm of stick between the tip cone and the body, so the tip is not right under the bowl (issue #1)
BOSS = 0.15                  # the underside dips gently (15 %) from the foot of the stick to the clearance cone
GRIP = 16.10                 # free stem above the body (16 or more: issue #1); 16.10 puts the layer grid where the printed tip is sharp and the steps keep the rim clearance (printcheck.py)
GRIP_R = 3.5                 # finger grip radius above the disc (7 mm; a 5 mm stem was hard to twist: issue #1)
GRIP_WALL = 0.8              # the grip is a tube with this wall (2 lines of a 0.4 mm nozzle; stiffer in bending than the old solid 5 mm stem)
MIN_TOUCH = 13.5             # deg, least tilt at which the body may touch the table (12 was too low for a hand launch: issue #1)
MAX_R = 40.0                 # palm-sized
FINGER_V, FINGER_E = 0.47, 0.061   # finger twist limits: stem surface speed m/s, energy J
AIR_SCALE, PIVOT_SCALE = 0.631, 3.249   # calibrated by calibrate.py on the old top (142 s) and the printed model of V1 (155 s)
# As printed vs CAD, from the printed model of pre5-V2 (printcheck.py): beads, layer steps (lower rim clearance), last tip layer.
PRINT = dict(m=1.015, I1=1.016, I3=1.016, l=0.977, k_air=1.001, e=15e-6, tip_r=0.26e-3, dtouch=0.93)
EDGE_R, FILLET_R, MIN_T = 0.55, 1.0, 1.2   # edge rounding, inner fillets, thinnest wall (mm; 1.2 = 5 layers of 0.24, a lighter inner disc)
K = 16                       # thickness stations from the stem to the rim
# genes (evolve.py works in [0, 1] per gene): outer radius, clearance angle (deg), stem radius, thicknesses
GENES = [('R', 25, MAX_R), ('touch', MIN_TOUCH, 20), ('r_stem', 1.8, 4.5)] + [(f't{i}', MIN_T, 25) for i in range(K)]


def genome(x):
    """Unit vector -> genome dict."""
    v = [lo + min(1, max(0, xi)) * (hi - lo) for xi, (_, lo, hi) in zip(x, GENES)]
    return dict(R=v[0], touch=v[1], r_stem=v[2], t=v[3:])


def unit(g):
    v = [g['R'], g['touch'], g['r_stem'], *g['t']]
    return [(vi - lo) / (hi - lo) for vi, (_, lo, hi) in zip(v, GENES)]


def profile(g):
    """Free-form axisymmetric body. The underside follows the clearance cone (g['touch'] from the
    tip apex; near the axis it slopes gently down from the foot of the tip stick); the top is the
    underside plus a thickness interpolated between K stations from the stem to the rim.
    Plus the tip cone on its stick and the hollow finger grip.
    Returns None if the shape breaks apart."""
    R, rs, tan_t = g['R'], g['r_stem'], np.tan(np.radians(g['touch']))
    zc = rs / np.tan(np.radians(TIP_HALF_ANGLE))
    zs = zc + TIP_STICK                                                            # the tip cone stands on a stick
    r = np.linspace(rs, R, 240)
    under = np.maximum(zs - BOSS * (r - rs), r * tan_t)                            # boss around the stick, then the clearance cone
    top = under + np.interp(r, np.linspace(rs, R, K), g['t']) * np.hypot(1, np.minimum(np.gradient(under, r), 0))   # same wall across the boss slope
    zt = top.max() + GRIP
    disc = Polygon([(0, zs), *zip(r, under), *zip(r[::-1], top[::-1]), (0, top[0])])
    gr = max(rs, GRIP_R)
    stem = unary_union([box(0, zc - 0.01, rs, zt - 0.6), box(0, top[0] - 0.5, gr, zt - 0.6),
                        box(0, zt - 1, gr - 0.6, zt)])                                # thick grip, chamfered flat end
    tip = Polygon([(0, 0), (rs, zc), (rs, zc + EDGE_R), (0, zc + EDGE_R)])          # also fills the rounded foot of the stick
    body = unary_union([disc, stem]).buffer(-EDGE_R, 16).buffer(EDGE_R, 16)       # round the edges
    p = body.buffer(FILLET_R, 16).buffer(-FILLET_R, 16).union(tip).intersection(box(0, 0, 200, 200))
    rb = gr - GRIP_WALL                                                            # hollow grip: light, so the CM stays low
    p = p.difference(Polygon([(0, top[0]), (rb, top[0] + rb), (rb, zt + 1), (0, zt + 1)]))   # 45 deg bore end prints without support
    return p if p.geom_type == 'Polygon' and not p.interiors else None


def mass_props(p, step=0.1):
    _, y0, x1, y1 = p.bounds
    r, z = np.meshgrid(np.arange(step / 2, x1, step), np.arange(y0 + step / 2, y1, step))
    inside = shapely.contains_xy(p, r, z)
    r, z = r[inside] * 1e-3, z[inside] * 1e-3
    dm = RHO * 2 * np.pi * r * (step * 1e-3) ** 2
    return dm, r, z


def air_k(p):
    """Laminar air torque k * w^1.5 from the profile outline: each segment adds von Karman disc
    torque for its radial extent (1.935 R^4 for a whole disc, both faces) or wall skin friction
    for its height (2.354 R^3 h), blended by its slope."""
    xy = np.array(p.exterior.coords) * 1e-3
    r1, z1, r2, z2 = xy[:-1, 0], xy[:-1, 1], xy[1:, 0], xy[1:, 1]
    ds = np.hypot(r2 - r1, z2 - z1); c2 = ((r2 - r1) / np.maximum(ds, 1e-12)) ** 2
    r3 = (r1**3 + r1**2 * r2 + r1 * r2**2 + r2**3) / 4                      # mean r^3 along the segment
    return RHO_AIR * np.sqrt(NU) * np.sum(r3 * ds * (3.87 * c2 + 2.354 * (1 - c2)))


def pivot_torque(m, mu=0.3, tip_r=TIP_R, E_table=12e9, nu_table=0.3):
    """Spin friction of the tip over its Hertz (or plastic, PLA hardness ~120 MPa) contact patch."""
    N = m * G
    Es = 1 / ((1 - 0.36**2) / 3.5e9 + (1 - nu_table**2) / E_table)
    a = max((3 * N * tip_r / (4 * Es)) ** (1 / 3), np.sqrt(N / (np.pi * 1.2e8)))
    return PIVOT_SCALE * 3 * np.pi / 16 * mu * N * a


def as_printed(d):
    """Estimate the printed top from the CAD one (PRINT); printcheck.py gives the exact printed model."""
    out = dict(d, m=d['m'] * PRINT['m'], I1=d['I1'] * PRINT['I1'], I3=d['I3'] * PRINT['I3'], l=d['l'] * PRINT['l'], e=PRINT['e'],
               k_air=d['k_air'] * PRINT['k_air'], tip_r=PRINT['tip_r'], touch=d['touch'] - PRINT['dtouch'])
    out['t'], out['w0'], out['wc'] = spin_time(out)
    return out


def grip_r(d):
    """Radius (mm) the fingers twist; older props without r_grip twisted the stem itself."""
    return d.get('r_grip', d.get('r_stem', R_STEM))


def spin_time(d):
    """Spin-down from the finger launch to the sleeping-top stability limit (quadrature)."""
    tr = d.get('tip_r', TIP_R); L = d['l'] - tr
    wc = 2 * np.sqrt(d['m'] * G * L * (d['I1'] + d['m'] * L * L)) / d['I3']
    w0 = min(FINGER_V / (grip_r(d) * 1e-3), np.sqrt(2 * FINGER_E / d['I3']))
    w = np.linspace(wc, max(w0, wc), 400)
    t = np.trapezoid(d['I3'] / (AIR_SCALE * d['k_air'] * w**1.5 + d['k_arm'] * w**2 + pivot_torque(d['m'], tip_r=tr)), w)
    return t, w0, wc


def touch_deg(p, r_stem):
    xy = np.array(p.exterior.coords)
    sel = xy[:, 0] > r_stem + 1
    return np.degrees(np.arctan2(xy[sel, 1], xy[sel, 0])).min()


def evaluate(g, step=0.15):
    """Mass properties (kg, m), air drag and the quick spin-time estimate of a genome; None if invalid."""
    p = profile(g)
    if p is None:
        return None
    dm, r, z = mass_props(p, step)
    m = dm.sum(); zg = (dm * z).sum() / m
    d = dict(R=g['R'], r_stem=g['r_stem'], r_grip=max(g['r_stem'], GRIP_R), m=m, I1=(dm * (r**2 / 2 + (z - zg) ** 2)).sum(), I3=(dm * r**2).sum(),
             l=zg, k_air=air_k(p), k_arm=0.0, touch=touch_deg(p, g['r_stem']))
    d['t'], d['w0'], d['wc'] = spin_time(d)
    d['p'] = p
    return d


def build_mesh(d, segments=128):
    """Revolve a lightly simplified axisymmetric profile into a compact, watertight mesh."""
    p = d['p'].simplify(0.05, preserve_topology=True)
    xy = np.array(p.exterior.coords)[:-1]
    xy = np.roll(xy, -np.argmin(xy[:, 1] + 1e3 * xy[:, 0]), 0)   # start at the apex
    if xy[1, 0] < 1e-6: xy = np.r_[xy[:1], xy[1:][::-1]]          # walk outward first
    end = np.flatnonzero(xy[1:, 0] < 1e-6)[0] + 1                # back on the axis = top of the stem
    core = trimesh.creation.revolve(xy[:end + 1], sections=segments)
    return core


def export_view_mesh(mesh, l_mm, path):
    """Mesh for viewer.html in the simulation body frame (origin = CM, +z toward the tip),
    un-indexed, with 8 alternating colour sectors so the spin is visible."""
    P = mesh.vertices[mesh.faces].copy()
    P[..., 2] -= l_mm; P[..., 1:] *= -1                       # 180 deg about x: tip side becomes +z
    cen = P.mean(1); r = np.hypot(cen[:, 0], cen[:, 1])
    sector = (((np.arctan2(cen[:, 1], cen[:, 0]) + np.pi) / (2 * np.pi) * 8).astype(int) % 2)[:, None]
    col = np.where(sector == 0, [20, 60, 200], [0, 200, 230]).astype(np.uint8)
    col[r < GRIP_R + 0.6] = [240, 240, 240]
    with open(path, 'wb') as f:
        np.array([len(P)], np.uint32).tofile(f); P.astype(np.float32).tofile(f); np.repeat(col, 3, 0).tofile(f)


def tip_temp(H):
    """custom_gcode_per_layer.xml: from the first tip layer on, a cooler nozzle (less stringing, less heat in the tip)."""
    lh, z = float(BAMBU_PROCESS['layer_height']), float(BAMBU_PROCESS['initial_layer_print_height'])
    while z < H - TIP_STICK: z += lh
    g = f'M104 S{TIP_NOZZLE}'
    return ('<?xml version="1.0" encoding="utf-8"?>\n<custom_gcodes_per_layer><plate><plate_info id="1"/>'
            f'<layer top_z="{z:.2f}" type="4" extruder="1" color="" extra="{g}" gcode="{g}"/>'
            '<mode value="SingleExtruder"/></plate></custom_gcodes_per_layer>')


def export_3mf(mesh, path, name=NAME):
    """mesh: one solid, or a dict of parts (one object, a filament per part) in the print pose.
    Plain 3MF plus Bambu/Orca per-object settings (BAMBU_PROCESS; bambu_project() then adds printer and process).
    Object 2 is a throw-away cooling pillar: a one-wall tube printed very slowly, so every tiny tip layer cools while the
    nozzle is away. It keeps extruding there: parking and waiting instead pulled strings off the printed tip."""
    parts = mesh if isinstance(mesh, dict) else {name: mesh}
    H = max(m.bounds[1, 2] for m in parts.values())
    pillar = trimesh.creation.cylinder(radius=PILLAR_R, height=H + 0.6, sections=96)
    pillar.apply_translation([0, 0, (H + 0.6) / 2])
    res, build, cfg, ids = '', '', '<?xml version="1.0" encoding="UTF-8"?>\n<config>', 0

    def add(n, m):
        nonlocal res, ids
        ids += 1
        v = "".join(f'<vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a, b, c in m.vertices)
        t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.faces)
        res += f'<object id="{ids}" type="model" name="{n}"><mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh></object>'
        return ids, f'<part id="{ids}" subtype="normal_part"><metadata key="name" value="{n}"/></part>'

    for n, ps, settings, x in ((name, parts, BAMBU_PROCESS, 128),
                               ('cooling pillar - throw away', {'pillar': pillar}, dict(BAMBU_PROCESS, **PILLAR_PROCESS), 128 + PILLAR_X)):
        made = [add(n if len(ps) == 1 else pn, m) for pn, m in ps.items()]
        top = made[0][0]
        if len(made) > 1:
            ids += 1; top = ids
            comps = ''.join(f'<component objectid="{c}"/>' for c, _ in made)
            res += f'<object id="{top}" type="model" name="{n}"><components>{comps}</components></object>'
        build += f'<item objectid="{top}" transform="1 0 0 0 1 0 0 0 1 {x:.2f} 128 0"/>'
        cfg += (f'<object id="{top}"><metadata key="name" value="{n}"/>'
                + ''.join(f'<metadata key="{k}" value="{v}"/>' for k, v in settings.items())    # per-object: applies on any printer
                + ''.join(p for _, p in made) + '</object>')
    cfg += '</config>'
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<metadata name="Title">{name}</metadata><metadata name="Designer">GIAMAT13</metadata>'
             f'<metadata name="License">MIT</metadata><resources>{res}</resources><build>{build}</build></model>')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model', model)
        z.writestr('Metadata/model_settings.config', cfg)
        z.writestr(CUSTOM, tip_temp(H))


# print settings for a balanced top (stored on the model by export_3mf); bambu_project() makes a full P1S project of it for printcheck.py
BAMBU_EXE = r'C:\Program Files\Bambu Studio\bambu-studio.exe'
BAMBU_SYS = os.path.join(os.environ.get('APPDATA', ''), 'BambuStudio', 'system', 'BBL')
TIP_NOZZLE = 205             # C, nozzle temperature for the tip layers
CUSTOM = 'Metadata/custom_gcode_per_layer.xml'
PILLAR_R, PILLAR_X = 3.0, 45.0   # mm, cooling pillar radius and distance from the top's axis
PILLAR_PROCESS = dict(enable_support='0', wall_loops='1', sparse_infill_density='0%', top_shell_layers='0', bottom_shell_layers='0',
                      outer_wall_speed='2', initial_layer_speed='10')    # ~9 s per layer, ~0.3 g
BAMBU_PRESETS = dict(machine='Bambu Lab P1S 0.4 nozzle', process='0.16mm Optimal @BBL X1C', filament='Bambu PLA Basic @BBL X1C')
BAMBU_PROCESS = {
    'sparse_infill_density': '100%',                     # the spin time depends on a heavy rim
    'sparse_infill_pattern': 'concentric', 'internal_solid_infill_pattern': 'concentric',   # round paths (printed model: zig-zag balances no better)
    'top_surface_pattern': 'concentric', 'bottom_surface_pattern': 'concentric',
    'seam_position': 'random',                           # no seam line on one side, so no imbalance
    'enable_support': '1', 'support_type': 'tree(auto)',  # under the disc and rim (printed stem down)
    'brim_type': 'outer_only', 'brim_width': '5',        # the stem footprint is small
    'layer_height': '0.28', 'initial_layer_print_height': '0.2',                             # printed model of pre5-V2: 0.28 gives a sharper last tip layer than 0.20 (0.27 vs 0.46 mm)
    # slow and gentle: time does not matter, a clean print does
    'outer_wall_speed': '40', 'inner_wall_speed': '60', 'sparse_infill_speed': '60', 'internal_solid_infill_speed': '60',
    'top_surface_speed': '40', 'support_speed': '60', 'initial_layer_speed': '25', 'initial_layer_infill_speed': '40',
    'gap_infill_speed': '40', 'bridge_speed': '25', 'default_acceleration': '1500', 'outer_wall_acceleration': '1000',
    'inner_wall_acceleration': '1500', 'top_surface_acceleration': '1000', 'initial_layer_acceleration': '500',
    'travel_acceleration': '3000',
}


def bambu_preset(kind, name):
    """A Bambu Studio system preset with its 'inherits' and 'include' chain merged in."""
    d = json.load(open(os.path.join(BAMBU_SYS, kind, name + '.json'), encoding='utf-8'))
    out = bambu_preset(kind, d['inherits']) if d.get('inherits') else {}
    for inc in d.get('include', []):
        out.update(bambu_preset(kind, inc))
    out.update(d); out.pop('inherits', None); out.pop('include', None)
    return out


def bambu_project(path, presets=None):
    """Turn the plain 3MF into a full Bambu Studio project (printer, filament, process, plate) with
    the Bambu Studio command line (presets: other machine/process/filament names; default P1S). Skipped when Bambu Studio is not installed."""
    if not (os.path.exists(BAMBU_EXE) and os.path.isdir(BAMBU_SYS)):
        print('Bambu Studio not found: the 3MF keeps only its per-object settings'); return False
    with tempfile.TemporaryDirectory() as tmp:
        files = {}
        for kind, name in (presets or BAMBU_PRESETS).items():
            d = bambu_preset(kind, name)
            if kind == 'process': d.update(BAMBU_PROCESS)
            files[kind] = os.path.join(tmp, kind + '.json'); json.dump(d, open(files[kind], 'w', encoding='utf-8'))
        n_ext = len(json.load(open(files['machine'], encoding='utf-8')).get('nozzle_diameter', [0]))   # dual-nozzle printers (H2D...) want one filament per extruder
        out = os.path.join(tmp, 'project.3mf')
        subprocess.run([BAMBU_EXE, '--load-settings', f"{files['machine']};{files['process']}",
                        '--load-filaments', ';'.join([files['filament']] * n_ext), '--export-3mf', out, os.path.abspath(path)], timeout=300, check=True, cwd=tmp)   # cwd: its result.json stays in tmp
        with zipfile.ZipFile(path) as z:
            custom = z.read(CUSTOM) if CUSTOM in z.namelist() else None
        with zipfile.ZipFile(out) as zi, zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as zo:
            if custom: zo.writestr(CUSTOM, custom)
            for it in zi.infolist():
                if custom and it.filename == CUSTOM: continue
                data = zi.read(it.filename)
                if it.filename == 'Metadata/project_settings.config':   # the GUI keeps only the settings listed here as changed
                    cfg = json.loads(data); cfg['different_settings_to_system'][0] = ';'.join(sorted(BAMBU_PROCESS))
                    data = json.dumps(cfg, indent=4).encode()
                zo.writestr(it, data)
    return True


def tip_test(mesh, path):
    """Small test print of the real tip (print-oriented mesh) on a 5 mm pedestal: same layer positions, settings and pillar."""
    H, lh = mesh.extents[2], float(BAMBU_PROCESS['layer_height'])
    down = lh * round((H - TIP_STICK - 5.6) / lh)       # whole layers
    def cyl(z0, z1):
        c = trimesh.creation.cylinder(radius=5, height=z1 - z0, sections=96); c.apply_translation([0, 0, (z0 + z1) / 2]); return c
    tip = trimesh.boolean.intersection([mesh, cyl(H - TIP_STICK - 0.5, H + 1)])
    tip.apply_translation([0, 0, -down])
    piece = trimesh.boolean.union([cyl(0, H - TIP_STICK - down - 0.2), tip])
    assert piece.is_watertight and len(piece.split()) == 1, 'tip test piece is not one solid'
    export_3mf(piece, path)
    bambu_project(path)


def finalize(g, name, prefix, threemf=None):
    """Exact props from the final mesh; writes <prefix>_props.json, _mesh.bin, _preview.stl and the 3MF."""
    d = evaluate(g, step=0.05)
    mesh = build_mesh(d)
    mesh.merge_vertices(); mesh.fix_normals()
    assert mesh.is_watertight, 'mesh not watertight'
    mp = mesh.copy(); mp.apply_scale(1e-3); mp.density = RHO
    I = mp.moment_inertia
    d.update(m=mp.mass, l=mp.center_mass[2], I1=(I[0, 0] + I[1, 1]) / 2, I3=I[2, 2])
    d['t'], d['w0'], d['wc'] = spin_time(d)
    d.pop('p')
    print(name, json.dumps({k: round(float(v), 9) for k, v in d.items()}, indent=1))
    print('mesh: %d faces, %.1f g, %.1f x %.1f mm' % (len(mesh.faces), d['m'] * 1e3, mesh.extents[0], mesh.extents[2]))
    mesh_file = f'{prefix}_mesh.bin'
    json.dump({**{k: float(v) for k, v in d.items()}, 'genome': g, 'name': name, 'mesh': mesh_file}, open(f'{prefix}_props.json', 'w'), indent=1)
    mesh.export(f'{prefix}_preview.stl')
    export_view_mesh(mesh, d['l'] * 1e3, mesh_file)
    if threemf:
        mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))   # print: stem on bed, tip up
        mesh.apply_translation([0, 0, -mesh.bounds[0, 2]])
        export_3mf(mesh, threemf)
        bambu_project(threemf)         # full P1S project: the Bambu Studio GUI dropped the model-only settings
        tip_test(mesh, threemf.replace('.3mf', '_tip-test.3mf'))
    return d
