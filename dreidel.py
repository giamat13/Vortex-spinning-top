"""Dreidel variants of Vortex V2: four Hebrew letters engraved in the rim wall, one every 90 degrees.
NGHP (nun gimel he pe, "a great miracle happened here") and NGHSH (... shin, "... there").
Each letter's depth is scaled so all four have the same volume; 
(so they can be printed in another colour). Parts: stem, disc, rim, letters.
Run: python dreidel.py  -> store/files/Vortex_<TAG>_<name>.3mf  (TAG below; same solid as V2)
"""
import json, shutil, os
import numpy as np, trimesh
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from shapely.geometry import Polygon, box
from shapely.affinity import scale, translate
import design
from simulate import spin_test

TAG, FONT, H, DEPTH, REC, Z0 = 'V2', 'C:/Windows/Fonts/arialbd.ttf', 3.0, 0.9, 0.4, 9.4   # letter height, depth, recess of the letter surface, wall mid-height (mm)
STEM_Z, STEM_R, RIM_R = 8.0, 3.6, 22.0                  # stem = column above the disc; rim = beyond this radius (mm)
WORDS = {'NGHP': 'נגהפ', 'NGHSH': 'נגהש'}


def glyph(ch):
    """Letter as a list of shapely polygons (mm, centred, y up), tallest side = H."""
    rings = [Polygon(r) for r in TextPath((0, 0), ch, size=10, prop=FontProperties(fname=FONT)).to_polygons() if len(r) > 2]
    g = rings[0]
    for r in sorted(rings, key=lambda r: -r.area)[1:]: g = g.symmetric_difference(r)   # holes by even-odd
    x0, y0, x1, y1 = g.bounds
    g = scale(translate(g, -(x0 + x1) / 2, -(y0 + y1) / 2), H / max(x1 - x0, y1 - y0), H / max(x1 - x0, y1 - y0), origin=(0, 0))
    return list(g.geoms) if hasattr(g, 'geoms') else [g]


def cutter(poly, k, depth, R, top=2.0):
    """Prism for letter k in the profile frame (tip down, stem up = how the top is held): upright, readable from outside,
    facing outward at -k*90 deg, so the word runs clockwise seen from above."""
    th = -np.pi / 2 * k
    r, t, z = np.array([np.cos(th), np.sin(th), 0]), np.array([-np.sin(th), np.cos(th), 0]), np.array([0, 0, 1])
    T = np.eye(4); T[:3, 0], T[:3, 1], T[:3, 2] = t, z, r            # u = reading direction, v = up, w = outward (u x v = w)
    T[:3, 3] = (R - depth) * r + Z0 * z
    m = trimesh.util.concatenate([trimesh.creation.extrude_polygon(q, depth + top) for q in poly]); m.apply_transform(T)
    return m


def revolve(poly):
    """Solid of revolution of a profile polygon (r, z); parts that share an edge get identical vertices."""
    xy = np.array(poly.exterior.coords)[:-1]
    on = xy[:, 0] < 1e-3                                           # the union leaves hair-wide notches on the axis
    if on.any():                                                   # touches the axis: the longest off-axis run, axis to axis
        n = len(xy); xy = np.roll(xy, -np.flatnonzero(on)[0], 0); on = xy[:, 0] < 1e-3
        edges = np.flatnonzero(np.diff(np.r_[on, True].astype(int)))
        s, e = max(zip(edges[::2], edges[1::2]), key=lambda se: se[1] - se[0])
        xy = np.r_[xy, xy[:1]][s:e + 2].copy(); xy[[0, -1], 0] = 0
    else:
        xy = np.r_[xy, xy[:1]]
    m = trimesh.creation.revolve(xy, sections=256)
    m.merge_vertices(); m.update_faces(m.nondegenerate_faces()); m.fix_normals()
    assert m.is_watertight and m.volume > 0, 'part not a closed solid'
    return m


def split_parts(profile):
    """Stem (the column above the disc), disc, rim (r > RIM_R): the colour zones of the top."""
    stem = profile.intersection(box(-1, STEM_Z, STEM_R, 40))
    rest = profile.difference(stem)
    return dict(stem=stem, disc=rest.intersection(box(-1, 0, RIM_R, 40)), rim=rest.intersection(box(RIM_R, 0, 40, 40)))


def engrave(rim, word):
    """Cut the word into the rim: returns the rim with the cuts and the letters that fill them (own colour)."""
    R = rim.bounds[1, 0]
    polys = [glyph(c) for c in word]
    depth = [DEPTH] * 4
    for _ in range(3):                                                # equalise the removed volumes
        vol = [rim.volume - rim.difference(cutter(p, k, d, R), engine='manifold').volume for k, (p, d) in enumerate(zip(polys, depth))]
        depth = [d * np.mean(vol) / v for d, v in zip(depth, vol)]
    letters = [rim.intersection(cutter(p, k, d, R, top=-REC), engine='manifold') for k, (p, d) in enumerate(zip(polys, depth))]
    out = rim
    for k, (p, d) in enumerate(zip(polys, depth)): out = out.difference(cutter(p, k, d, R), engine='manifold')
    return out, trimesh.util.concatenate(letters), depth


def export_parts(parts, path, name):
    """One 3MF with one object made of several parts (each can get its own filament), with the same pillar,
    tip temperature and P1S project as the single-part top."""
    for m in parts.values():                                         # print pose: stem on the bed, tip up (as design.finalize)
        m.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
    zmin = min(m.bounds[0, 2] for m in parts.values())
    for m in parts.values(): m.apply_translation([0, 0, -zmin])
    design.export_3mf(parts, path, name)
    os.makedirs('store/files/stl', exist_ok=True)                     # for other slicers (no pillar)
    tag = os.path.basename(path)[:-4]
    trimesh.util.concatenate(list(parts.values())).export(f'store/files/stl/{tag}_all.stl')
    if tag.endswith('_parts'):
        for k, m in parts.items(): m.export(f'store/files/stl/Vortex_{TAG}_{k}.stl')
    design.bambu_project(path)


if __name__ == '__main__':
    props = json.load(open('vortex_V2_props.json'))
    P = split_parts(design.profile(props['genome']))
    P = {k: revolve(v) for k, v in P.items()}
    whole = trimesh.util.concatenate(list(P.values()))
    print('V2 parts', {k: round(m.volume * design.RHO * 1e-6, 2) for k, m in P.items()}, 'g; total', round(whole.volume * design.RHO * 1e-6, 2), 'g; design', round(props['m'] * 1e3, 2))
    os.makedirs('store/files', exist_ok=True)
    shutil.copy('Vortex_V2.3mf', 'store/files/Vortex_V2.3mf')
    export_parts({k: m.copy() for k, m in P.items()}, f'store/files/Vortex_V2_parts.3mf', 'Vortex V2')
    for name, word in WORDS.items():
        rim, letters, depth = engrave(P['rim'], word)
        parts = {**{k: m.copy() for k, m in P.items() if k != 'rim'}, 'rim': rim, 'letters': letters}
        full = trimesh.util.concatenate(list(parts.values()))
        dm = (whole.volume - full.volume) * design.RHO * 1e-6            # grams left out: the groove above each letter part
        print(f"{name}: depths {np.round(depth, 2)} mm, letters {letters.volume * design.RHO * 1e-6:.3f} g, groove {dm:.4f} g, CM off axis {np.hypot(*full.center_mass[:2]) * 1e3:.1f} um")
        export_parts(parts, f'store/files/Vortex_{TAG}_{name}.3mf', f'Vortex {TAG} {name}')
