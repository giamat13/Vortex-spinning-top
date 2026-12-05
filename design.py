"""Vortex - a PLA-only, finger-spun top, shape-optimised for long spin time.

A heavy flywheel ring held by six spiral arms on a short tip and a finger stem.
z = 0 at the tip apex, z up toward the stem; lengths in mm unless noted.
Run: python design.py  ->  Vortex_<VERSION>.3mf + vortex_<VERSION>_props.json (input of simulate.py)
Versions: preN-VM = candidate N of version M; M goes up only after a real print is approved.
"""
import json
import zipfile
import numpy as np, shapely, trimesh
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from scipy.optimize import differential_evolution

VERSION = 'pre3-V1'
NAME = f'Vortex {VERSION}'
RHO = 1240 * 0.98            # kg/m^3, PLA printed at 100% infill
RHO_AIR, NU = 1.2, 1.5e-5    # air at 20 C
G = 9.81
R_STEM = 3.0                 # finger grip radius
TIP_HALF_ANGLE = 40          # deg
TIP_R = 0.4e-3               # m, effective printed tip radius
HUB_R = 6.0                  # hub disc radius the arms start from
ARMS, ARM_W, ARM_T, ARM_SWEEP = 0, 3.5, 2.4, 55   # count (0 = solid web: ~5% longer spin than 6 arms), width, thickness, swirl (deg)
ARM_CD = 1.0                 # drag coefficient of the arms' leading edges (blunt, conservative)
GRIP = 13.0                  # free stem above the ring for the fingers
MIN_TOUCH = 12.0             # deg, tilt at which the ring may first touch the table
MAX_R = 40.0                 # palm-sized
FINGER_V, FINGER_E = 0.47, 0.061   # finger twist limits: stem surface speed m/s, energy J


def profile(R, w, h, zr, fr=0.45, web_t=ARM_T):
    """Axisymmetric part. The disc and ring sit on a cone that rises at MIN_TOUCH from the tip, so
    everything is as low as the table clearance allows. zr: lift of that cone above the apex.
    R outer radius, w ring width, h ring height at its inner edge (the top is flat), fr edge
    rounding as a fraction of min(w, outer height), web_t disc thickness (or a hub when ARMS)."""
    zc = R_STEM / np.tan(np.radians(TIP_HALF_ANGLE))
    # underside: flat at the top of the tip cone (so the tip sticks out), then rising along the
    # MIN_TOUCH line from the apex; zr lifts it a little if rounding pokes below the line
    cone_z = lambda r: zr + np.maximum(zc, np.asarray(r) * np.tan(np.radians(MIN_TOUCH)))
    Ri = R - w; ztop = float(cone_z(Ri)) + h
    rr = np.linspace(Ri, R, 40)
    ring = Polygon([*zip(rr, cone_z(rr)), (R, ztop), (Ri, ztop)])
    f = max(1.0, fr * min(w, ztop - float(cone_z(R))))
    ring = ring.buffer(-f, 32).buffer(f, 32)                 # round all corners, stays inside the cone
    r_web = HUB_R if ARMS else Ri + 1
    rw = np.linspace(0, r_web, 60)
    web = Polygon([*zip(rw, cone_z(rw)), *zip(rw[::-1], cone_z(rw[::-1]) + web_t)])
    zt = ztop + GRIP
    stem = box(0, zc - 0.01, R_STEM, zt - 0.6).union(box(0, zt - 1, R_STEM - 0.6, zt))  # chamfered flat end
    tip = Polygon([(0, 0), (R_STEM, zc), (0, zc)])
    core = unary_union([web, stem, tip]).buffer(1.0, 16).buffer(-1.0, 16).union(tip)  # 1 mm fillets
    return unary_union([core, ring]).intersection(box(0, 0, 200, 200))


def ring_heights(R, w, h):
    """Outer-wall height and inner-wall height of the ring (before subtracting the disc), for air drag."""
    zc = R_STEM / np.tan(np.radians(TIP_HALF_ANGLE)); t = np.tan(np.radians(MIN_TOUCH))
    return h - (max(zc, R * t) - max(zc, (R - w) * t)), h


def arm_geometry(R, w):
    r1, r2 = HUB_R - 1, R - w + 1.5                      # arms overlap hub and ring
    r = np.linspace(r1, r2, 60)
    th = np.radians(ARM_SWEEP) * (r - r1) / (r2 - r1)
    length = np.sum(np.hypot(np.diff(r), r[1:] * np.diff(th)))
    return r1, r2, r, th, length / (r2 - r1)


def arms_props(R, w, zr):
    """Mass, I3 and drag coefficient (torque = k2 * w^2) of the arms, as thin strips."""
    if not ARMS:
        return 0.0, 0.0, zr, 0.0
    r1, r2, _, _, stretch = arm_geometry(R, w)
    r1, r2 = HUB_R, R - w + 0.5                           # exposed part
    lam = RHO * ARM_W * ARM_T * 1e-6 * stretch           # kg per m of radius, per arm
    m = ARMS * lam * (r2 - r1) * 1e-3
    I3 = ARMS * lam * ((r2 * 1e-3) ** 3 - (r1 * 1e-3) ** 3) / 3
    k2 = ARMS * 0.5 * RHO_AIR * ARM_CD * ARM_T * 1e-3 * ((r2 * 1e-3) ** 4 - (r1 * 1e-3) ** 4) / 4
    return m, I3, zr + ARM_T / 2, k2


def mass_props(p, step=0.1):
    _, y0, x1, y1 = p.bounds
    r, z = np.meshgrid(np.arange(step / 2, x1, step), np.arange(y0 + step / 2, y1, step))
    inside = shapely.contains_xy(p, r, z)
    r, z = r[inside] * 1e-3, z[inside] * 1e-3
    dm = RHO * 2 * np.pi * r * (step * 1e-3) ** 2
    return dm, r, z


def air_k(R, w, h, web_t=ARM_T):
    """Laminar air torque k * w^1.5: von Karman disc over the full radius (conservative, both faces)
    + skin friction on the ring's outer wall and on the part of its inner wall above the disc."""
    h_out, h_in = ring_heights(R, w, h)
    h_in = h_in if ARMS else max(h_in - web_t, 0.0)
    R, Ri, h_out, h_in = R * 1e-3, (R - w) * 1e-3, h_out * 1e-3, h_in * 1e-3
    return RHO_AIR * np.sqrt(NU) * (1.935 * R**4 + 2.354 * (R**3 * h_out + Ri**3 * h_in))


def pivot_torque(m, mu=0.3, E_table=12e9, nu_table=0.3):
    """Spin friction of the tip over its Hertz (or plastic, PLA hardness ~120 MPa) contact patch."""
    N = m * G
    Es = 1 / ((1 - 0.36**2) / 3.5e9 + (1 - nu_table**2) / E_table)
    a = max((3 * N * TIP_R / (4 * Es)) ** (1 / 3), np.sqrt(N / (np.pi * 1.2e8)))
    return 3 * np.pi / 16 * mu * N * a


def spin_time(d):
    """Spin-down from the finger launch to the sleeping-top stability limit (quadrature)."""
    L = d['l'] - TIP_R
    wc = 2 * np.sqrt(d['m'] * G * L * (d['I1'] + d['m'] * L * L)) / d['I3']
    w0 = min(FINGER_V / (R_STEM * 1e-3), np.sqrt(2 * FINGER_E / d['I3']))
    w = np.linspace(wc, max(w0, wc), 400)
    t = np.trapezoid(d['I3'] / (d['k_air'] * w**1.5 + d['k_arm'] * w**2 + pivot_torque(d['m'])), w)
    return t, w0, wc


def touch_deg(p):
    xy = np.vstack([np.array(g.exterior.coords) for g in getattr(p, 'geoms', [p])])
    sel = xy[:, 0] > R_STEM + 1
    return np.degrees(np.arctan2(xy[sel, 1], xy[sel, 0])).min()


def evaluate(x, step=0.15):
    R, w, h, fr, web_t = (*x, 0.45, ARM_T)[:5] if len(x) == 3 else x
    if w > R - 12 or web_t > h or ring_heights(R, w, h)[0] < 2.5:   # room for hub; web inside ring; outer wall >= 2.5 mm
        return None
    zr = 0.0
    while True:                         # lowest cone lift that still keeps MIN_TOUCH (fillets may poke below it)
        p = profile(R, w, h, zr, fr, web_t)
        if touch_deg(p) >= MIN_TOUCH or zr > 40: break
        zr += 0.1
    dm, r, z = mass_props(p, step)
    ma, I3a, za, k_arm = arms_props(R, w, zr)
    m = dm.sum() + ma; zg = ((dm * z).sum() + ma * za * 1e-3) / m
    I3 = (dm * r**2).sum() + I3a
    I1 = (dm * (r**2 / 2 + (z - zg) ** 2)).sum() + I3a / 2 + ma * (za * 1e-3 - zg) ** 2
    d = dict(R=R, w=w, h=h, fr=fr, web_t=web_t, zr=zr, m=m, I1=I1, I3=I3, l=zg, k_air=air_k(R, w, h, web_t), k_arm=k_arm, touch=touch_deg(p))
    d['t'], d['w0'], d['wc'] = spin_time(d)
    d['p'] = p
    return d


def build_mesh(d, segments=256):
    """Revolve the axisymmetric profile, then add the six spiral arms (boolean union)."""
    geoms = sorted(getattr(d['p'], 'geoms', [d['p']]), key=lambda g: g.bounds[0])
    xy = np.array(geoms[0].exterior.coords)[:-1]           # the part on the axis: tip, hub, stem
    xy = np.roll(xy, -np.argmin(xy[:, 1] + 1e3 * xy[:, 0]), 0)   # start at the apex
    if xy[1, 0] < 1e-6: xy = np.r_[xy[:1], xy[1:][::-1]]          # walk outward first
    end = np.flatnonzero(xy[1:, 0] < 1e-6)[0] + 1                # back on the axis = top of the stem
    core = trimesh.creation.revolve(xy[:end + 1], sections=segments)
    parts = [core]
    for g in geoms[1:]:                                          # the ring (closed loop -> solid torus-like)
        ring = trimesh.creation.revolve(np.array(g.exterior.coords), sections=segments)
        ring.merge_vertices(); ring.fix_normals(); parts.append(ring)
    _, _, r, th, _ = arm_geometry(d['R'], d['w'])
    for k in range(ARMS):
        a = th + 2 * np.pi * k / ARMS
        c = np.c_[r * np.cos(a), r * np.sin(a)]
        arm = shapely.LineString(c).buffer(ARM_W / 2, 16)            # round ends, swirling strip
        parts.append(trimesh.creation.extrude_polygon(arm, ARM_T).apply_translation([0, 0, d['zr']]))
    mesh = trimesh.boolean.union(parts, engine='manifold')
    return mesh


def export_view_mesh(mesh, l_mm, path):
    """Mesh for viewer.html in the simulation body frame (origin = CM, +z toward the tip),
    un-indexed, with 8 alternating colour sectors so the spin is visible."""
    P = mesh.vertices[mesh.faces].copy()
    P[..., 2] -= l_mm; P[..., 1:] *= -1                       # 180 deg about x: tip side becomes +z
    cen = P.mean(1); r = np.hypot(cen[:, 0], cen[:, 1])
    sector = (((np.arctan2(cen[:, 1], cen[:, 0]) + np.pi) / (2 * np.pi) * 8).astype(int) % 2)[:, None]
    col = np.where(sector == 0, [20, 60, 200], [0, 200, 230]).astype(np.uint8)
    col[r < R_STEM + 0.6] = [240, 240, 240]
    with open(path, 'wb') as f:
        np.array([len(P)], np.uint32).tofile(f); P.astype(np.float32).tofile(f); np.repeat(col, 3, 0).tofile(f)


def export_3mf(mesh, path):
    """Plain 3MF plus Bambu/Orca per-object settings (100% infill, tree supports, brim)."""
    v = "".join(f'<vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a, b, c in mesh.vertices)
    t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in mesh.faces)
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<metadata name="Title">{NAME}</metadata><metadata name="Designer">GIAMAT13</metadata>'
             '<metadata name="License">MIT</metadata>'
             f'<resources><object id="1" type="model" name="{NAME}"><mesh><vertices>{v}</vertices>'
             f'<triangles>{t}</triangles></mesh></object></resources>'
             '<build><item objectid="1" transform="1 0 0 0 1 0 0 0 1 128 128 0"/></build></model>')
    cfg = ('<?xml version="1.0" encoding="UTF-8"?>\n<config><object id="1">'
           f'<metadata key="name" value="{NAME}"/><metadata key="sparse_infill_density" value="100%"/>'
           '<metadata key="enable_support" value="1"/><metadata key="support_type" value="tree(auto)"/>'
           '<metadata key="brim_type" value="outer_only"/>'
           f'<part id="1" subtype="normal_part"><metadata key="name" value="{NAME}"/></part></object></config>')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model', model)
        z.writestr('Metadata/model_settings.config', cfg)


def finalize(x, name, prefix, threemf=None):
    """Exact props from the final mesh; writes <prefix>_props.json, _mesh.bin, _preview.stl and the 3MF."""
    d = evaluate(x, step=0.05)
    mesh = build_mesh(d)
    assert mesh.is_watertight, 'mesh not watertight'
    mp = mesh.copy(); mp.apply_scale(1e-3); mp.density = RHO
    I = mp.moment_inertia
    d.update(m=mp.mass, l=mp.center_mass[2], I1=(I[0, 0] + I[1, 1]) / 2, I3=I[2, 2])
    d['t'], d['w0'], d['wc'] = spin_time(d)
    d.pop('p')
    print(name, json.dumps({k: round(float(v), 9) for k, v in d.items()}, indent=1))
    print('mesh: %d faces, %.1f g, %.1f x %.1f mm' % (len(mesh.faces), d['m'] * 1e3, mesh.extents[0], mesh.extents[2]))
    mesh_file = f'{prefix}_mesh.bin'
    json.dump({**{k: float(v) for k, v in d.items()}, 'name': name, 'mesh': mesh_file}, open(f'{prefix}_props.json', 'w'), indent=1)
    mesh.export(f'{prefix}_preview.stl')
    export_view_mesh(mesh, d['l'] * 1e3, mesh_file)
    if threemf:
        mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))   # print: stem on bed, tip up
        mesh.apply_translation([0, 0, -mesh.bounds[0, 2]])
        export_3mf(mesh, threemf)
    return d


if __name__ == '__main__':
    # R, w, h, edge rounding fraction, web thickness (>= 1.6 mm: 8 layers, stiff enough for a 30 mm disc)
    bounds = [(25, MAX_R), (3, 25), (3, 25), (0.15, 0.48), (1.6, 25)]
    res = differential_evolution(lambda x: -(evaluate(x) or {'t': -1})['t'], bounds=bounds,
                                 seed=1, maxiter=80, popsize=15, tol=1e-5, polish=False)
    finalize(res.x, NAME, f'vortex_{VERSION}', f'Vortex_{VERSION}.3mf')
