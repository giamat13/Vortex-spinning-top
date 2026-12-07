"""As-printed check: slice a Bambu Studio project 3MF, rebuild the printed top's mass, centre of mass
and inertia from the G-code (supports and brim left out) and simulate that top.

Run: python printcheck.py Vortex_<VERSION>.3mf vortex_<VERSION>_props.json
"""
import json, os, re, shutil, subprocess, sys, tempfile, zipfile
import numpy as np
from shapely.geometry import box
from shapely.ops import unary_union
from design import BAMBU_EXE, bambu_project, air_k, touch_deg, export_view_mesh
from simulate import spin_test

LAUNCHES = [(3, 0.02, 1.0), (4, 0.03, 1.0), (8, 0.08, 1.0), (5, 0.05, 0.8)]   # as in evolve.py
NOT_PART = ('support', 'brim', 'skirt', 'prime tower', 'custom')   # custom = the printer's purge line
NUM = re.compile(r'([XYZEIJ])(-?[\d.]+)')


def slice_3mf(path):
    """G-code and settings of plate 1, sliced by the Bambu Studio command line."""
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, 'sliced.3mf')
        path = shutil.copy(path, os.path.join(tmp, 'in.3mf')); bambu_project(path)   # give the model a printer (P1S) to slice for
        subprocess.run([BAMBU_EXE, '--slice', '0', '--export-3mf', out, os.path.abspath(path)], timeout=900, check=True, cwd=tmp)
        with zipfile.ZipFile(out) as z:
            return z.read('Metadata/plate_1.gcode').decode(), json.loads(z.read('Metadata/project_settings.config'))


def deposits(gcode, piece=0.5):
    """Beads of the part: x, y, z (mm, z = middle of the layer), filament length (mm), line width, layer height.
    Lines and arcs are cut into pieces of about `piece` mm. Last column: the object id."""
    assert 'M83' in gcode, 'expects relative extrusion (Bambu default)'
    out, x, y, z, lh, w, part, debt, obj = [], 0.0, 0.0, 0.0, 0.2, 0.42, False, 0.0, 0
    for line in gcode.splitlines():
        if line.startswith('; FEATURE:'): part = not any(k in line.lower() for k in NOT_PART)
        elif line.startswith('; Z_HEIGHT:'): z = float(line[11:])
        elif line.startswith('; LAYER_HEIGHT:'): lh = float(line[15:])
        elif line.startswith('; LINE_WIDTH:'): w = float(line[13:])
        elif line.startswith('; OBJECT_ID:'): obj = int(line[12:])
        if not line.startswith(('G0 ', 'G1 ', 'G2 ', 'G3 ')): continue
        v = dict(NUM.findall(line.split(';')[0]))
        nx, ny, e = float(v.get('X', x)), float(v.get('Y', y)), float(v.get('E', 0))
        if e < 0: debt -= e                                       # retracted filament (also during wipes)
        elif debt > 0: e, debt = max(0.0, e - debt), max(0.0, debt - e)   # re-priming the retraction lays no plastic
        if e > 0 and part:
            if line[:2] in ('G2', 'G3'):                          # arc around (x + I, y + J)
                cx, cy = x + float(v.get('I', 0)), y + float(v.get('J', 0))
                a0, a1, r = np.arctan2(y - cy, x - cx), np.arctan2(ny - cy, nx - cx), np.hypot(x - cx, y - cy)
                da = (a1 - a0) % (2 * np.pi) if line[:2] == 'G3' else -((a0 - a1) % (2 * np.pi))
                if abs(da) < 1e-9: da = 2 * np.pi if line[:2] == 'G3' else -2 * np.pi   # full circle
                n = max(1, int(abs(da) * r / piece)); a = a0 + da * (np.arange(n) + 0.5) / n
                px, py = cx + r * np.cos(a), cy + r * np.sin(a)
            else:
                n = max(1, int(np.hypot(nx - x, ny - y) / piece)); f = (np.arange(n) + 0.5) / n
                px, py = x + (nx - x) * f, y + (ny - y) * f
            out.append(np.c_[px, py, np.full(n, z - lh / 2), np.full(n, e / n), np.full(n, w), np.full(n, lh), np.full(n, obj)])
        x, y = nx, ny
    return np.vstack(out)


def printed_outline(P, axis, top):
    """Axisymmetric outline of the printed part in design coordinates (r, z up from the tip, mm):
    per layer, the union of the radial bands its beads cover, so layer steps are kept."""
    r = np.hypot(P[:, 0] - axis[0], P[:, 1] - axis[1]); zd = top - P[:, 2]
    boxes = []
    for zz in np.unique(np.round(zd, 4)):
        s = np.abs(zd - zz) < 1e-3; h = P[s, 5].max()
        iv = sorted(zip(np.maximum(0, r[s] - P[s, 4] / 2), r[s] + P[s, 4] / 2))
        cur = list(iv[0])
        for a, b in iv[1:]:
            if a <= cur[1] + 0.05: cur[1] = max(cur[1], b)
            else: boxes.append(box(0 if cur[0] < 0.3 else cur[0], zz - h / 2, cur[1], zz + h / 2)); cur = [a, b]
        boxes.append(box(0 if cur[0] < 0.3 else cur[0], zz - h / 2, cur[1], zz + h / 2))
    p = unary_union(boxes).buffer(0.02, join_style=2).buffer(-0.02, join_style=2)
    return max(p.geoms, key=lambda g: g.area) if p.geom_type == 'MultiPolygon' else p


def tip_radius(P, top):
    """Radius (m) of the printed tip: the last layer is a cap of its outer radius and layer height,
    never sharper than half a line width."""
    s = P[:, 2] > P[:, 2].max() - 1e-3
    a, h = (np.hypot(*(P[s, :2] - P[s, :2].mean(0)).T) + P[s, 4] / 2).max(), P[s, 5].max()
    return max((a * a + h * h) / (2 * h), P[s, 4].max() / 2) * 1e-3


def voxel_mesh(P, axis, top, vox=0.25):
    """Surface of the printed beads on a voxel grid (design coordinates: z up from the tip), for the viewer."""
    xyz = np.c_[P[:, 0] - axis[0], P[:, 1] - axis[1], top - P[:, 2]]
    k = int(np.ceil(0.25 / vox)); off = np.array([(i, j) for i in range(-k, k + 1) for j in range(-k, k + 1)])
    ids = []
    for wz in (-0.33, 0.0, 0.33):                                 # the bead spans its layer height
        q = np.floor((xyz + np.c_[0 * xyz[:, :2], wz * P[:, 5:6]]) / vox).astype(np.int32)
        for o in off:
            if (o * vox) @ (o * vox) <= (0.21) ** 2 + 1e-9: ids.append(q + [o[0], o[1], 0])
    ids = np.unique(np.vstack(ids), axis=0); lo = ids.min(0) - 1
    G = np.zeros(ids.max(0) - lo + 2, bool); G[tuple((ids - lo).T)] = True
    from scipy import ndimage
    G = ndimage.binary_fill_holes(ndimage.binary_closing(G, iterations=1))   # beads touch: no voids between them
    V, F = [], []
    for ax in range(3):
        d = np.diff(G.astype(np.int8), axis=ax, prepend=0)       # +1: solid starts, -1: solid ends (face between cells)
        for sgn in (1, -1):
            c = np.argwhere(d == sgn).astype(float)
            u, v = [(1, 2), (2, 0), (0, 1)][ax]
            q = np.zeros((len(c), 4, 3)); q[:] = c[:, None, :]
            q[:, 1, u] += 1; q[:, 2, u] += 1; q[:, 2, v] += 1; q[:, 3, v] += 1
            if sgn < 0: q = q[:, ::-1]
            n = len(V) and sum(len(x) for x in V)
            V.append(q.reshape(-1, 3)); i = n + 4 * np.arange(len(c))[:, None]
            F.append(np.r_[i + [0, 1, 2], i + [0, 2, 3]] if len(c) else np.zeros((0, 3), int))
    import trimesh
    return trimesh.Trimesh((np.vstack(V) + lo) * vox, np.vstack(F), process=False)


def printed_props(path, props, mesh_out=None):
    """The top as it will print: mass, centre of mass, full inertia tensor (principal axes), the outline with its
    layer steps (air drag, rim clearance) and the printed tip, all from the sliced G-code.
    Returns (props, CM offset from the tip axis in um)."""
    gcode, cfg = slice_3mf(path)
    P = deposits(gcode)
    ids, fil = np.unique(P[:, 6], return_inverse=True); P = P[fil == np.bincount(fil, P[:, 3]).argmax()]   # only the biggest object on the plate
    rho = float(cfg['filament_density'][0]) * 1e3                       # kg/m^3
    dm = P[:, 3] * np.pi * (float(cfg['filament_diameter'][0]) / 2) ** 2 * 1e-9 * rho   # kg
    xyz = P[:, :3] * 1e-3
    m = dm.sum(); c = (dm[:, None] * xyz).sum(0) / m
    s = P[:, 2] > P[:, 2].max() - 1e-3
    top = P[:, 2].max() + P[s, 5].max() / 2                             # printed upside down: the tip is the top layer
    zl = np.unique(np.round(P[:, 2], 3))[-3:]                          # the tip point (mm): centre of the last 3 layers' extents
    axis = np.mean([(P[np.abs(P[:, 2] - z) < 1e-3, :2].max(0) + P[np.abs(P[:, 2] - z) < 1e-3, :2].min(0)) / 2 for z in zl], 0)
    d = xyz - c
    I = np.einsum('i,ij,ik->jk', dm, d, d); I = np.trace(I) * np.eye(3) - I
    ev, vec = np.linalg.eigh(I); k = int(np.argmax(np.abs(vec[2])))      # body z: the principal axis nearest the print axis
    zax = vec[:, k] * np.sign(vec[2, k]); others = [ev[i] for i in range(3) if i != k]
    tipv = np.r_[axis * 1e-3, top * 1e-3] - c                           # CM -> tip
    L = float(tipv @ zax); e = float(np.linalg.norm(tipv - L * zax))    # tip off the principal axis (static and dynamic imbalance)
    poly = printed_outline(P, axis, top)
    out = dict(props, m=m, I1=float(np.mean(others)), I3=float(ev[k]), l=L, e=e, I12=float(abs(others[0] - others[1])),
               axis_tilt_deg=float(np.degrees(np.arccos(min(1, abs(zax[2]))))), tip_r=tip_radius(P, top),
               k_air=air_k(poly.simplify(0.3)), touch=touch_deg(poly, props.get('r_stem', 2.0)))   # layer steps sit inside the ~0.4 mm boundary layer: no extra drag; they do touch the table
    if mesh_out:
        mesh = voxel_mesh(P, axis, top); export_view_mesh(mesh, L * 1e3, mesh_out); out['mesh'] = mesh_out
    return out, e * 1e6


def report(name, d, offset_um=None):
    t = [spin_test(d, *L)[0] for L in LAUNCHES]
    print(f"{name}: {d['m'] * 1e3:.2f} g, I3 {d['I3']:.4e}, CM {d['l'] * 1e3:.2f} mm above the tip"
          + (f", CM {offset_um:.0f} um off the axis" if offset_um is not None else '')
          + f" | launches {[round(x, 1) for x in t]} mean {np.mean(t):.1f} s")
    return t


if __name__ == '__main__':
    props = json.load(open(sys.argv[2]))
    report('model (solid)', props)
    out = sys.argv[2].replace('_props.json', '_printed')
    d, e = printed_props(sys.argv[1], props, mesh_out=out + '_mesh.bin')
    report('as printed', d, e)
    d = {k: v for k, v in d.items() if not isinstance(v, (list, dict))}; d['name'] = props.get('name', '') + ' - printed model'
    json.dump(d, open(out + '_props.json', 'w'), indent=1)
    print('printed model:', out + '_props.json', '| tip radius %.2f mm, rim touches at %.2f deg' % (d['tip_r'] * 1e3, d['touch']))
