"""Dreidel variants of Vortex V1: four Hebrew letters engraved in the rim wall, one every 90 degrees.
NGHP (nun gimel he pe, "a great miracle happened here") and NGHSH (... shin, "... there").
Each letter's depth is scaled so all four have the same volume; the letters are separate parts that fill the cuts
(so they can be printed in another colour). Parts: stem, disc, rim, letters.
Run: python dreidel.py  -> Vortex_<TAG>_<name>.3mf  (TAG below; files are pre-release candidates until printed)
"""
import json, sys, zipfile
import numpy as np, trimesh
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from shapely.geometry import Polygon, box
from shapely.affinity import scale, translate
import design
from simulate import spin_test

TAG, FONT, H, DEPTH, Z0 = 'pre1-V2', r'C:\Windows\Fonts\arialbd.ttf', 3.8, 0.6, 9.3   # letter height, depth, wall mid-height (mm)
STEM_Z, STEM_R, RIM_R = 4.6, 2.5, 14.5                  # stem = column above the disc; rim = beyond this radius (mm)
WORDS = {'NGHP': 'נגהפ', 'NGHSH': 'נגהש'}


def glyph(ch):
    """Letter as a list of shapely polygons (mm, centred, y up), tallest side = H."""
    rings = [Polygon(r) for r in TextPath((0, 0), ch, size=10, prop=FontProperties(fname=FONT)).to_polygons() if len(r) > 2]
    g = rings[0]
    for r in sorted(rings, key=lambda r: -r.area)[1:]: g = g.symmetric_difference(r)   # holes by even-odd
    x0, y0, x1, y1 = g.bounds
    g = scale(translate(g, -(x0 + x1) / 2, -(y0 + y1) / 2), H / max(x1 - x0, y1 - y0), H / max(x1 - x0, y1 - y0), origin=(0, 0))
    return list(g.geoms) if hasattr(g, 'geoms') else [g]


def cutter(poly, k, depth, R):
    """Prism for letter k in the profile frame (tip down, stem up = how the top is held): upright, readable from outside,
    facing outward at -k*90 deg, so the word runs clockwise seen from above."""
    th = -np.pi / 2 * k
    r, t, z = np.array([np.cos(th), np.sin(th), 0]), np.array([-np.sin(th), np.cos(th), 0]), np.array([0, 0, 1])
    T = np.eye(4); T[:3, 0], T[:3, 1], T[:3, 2] = t, z, r            # u = reading direction, v = up, w = outward (u x v = w)
    T[:3, 3] = (R - depth) * r + Z0 * z
    m = trimesh.util.concatenate([trimesh.creation.extrude_polygon(q, depth + 2.0) for q in poly]); m.apply_transform(T)
    return m


def revolve(poly):
    """Solid of revolution of a profile polygon (r, z); parts that share an edge get identical vertices."""
    xy = np.array(poly.exterior.coords)[:-1]
    on = xy[:, 0] < 1e-9
    if on.any():                                                   # touches the axis: open path from axis to axis
        n = len(xy); s = next(i for i in range(n) if on[i] and not on[(i + 1) % n])
        xy = np.roll(xy, -s, 0); xy = xy[:np.flatnonzero(on[np.roll(np.arange(n), -s)][1:])[0] + 2]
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
    cut = trimesh.util.concatenate([cutter(p, k, d, R) for k, (p, d) in enumerate(zip(polys, depth))])
    letters = [rim.intersection(cutter(p, k, d, R), engine='manifold') for k, (p, d) in enumerate(zip(polys, depth))]
    out = rim
    for k, (p, d) in enumerate(zip(polys, depth)): out = out.difference(cutter(p, k, d, R), engine='manifold')
    return out, trimesh.util.concatenate(letters), depth


def export_parts(parts, path, name):
    """One 3MF, one object made of several parts (volumes) with the print settings on the object, for any printer.
    Each part can be given its own filament colour in the slicer."""
    for m in parts.values():                                         # print pose: stem on the bed, tip up (as design.finalize)
        m.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
    zmin = min(m.bounds[0, 2] for m in parts.values())
    res, comps, cfg = '', '', ''
    for i, (pn, m) in enumerate(parts.items(), 1):
        v = "".join(f'<vertex x="{a:.4f}" y="{b:.4f}" z="{c - zmin:.4f}"/>' for a, b, c in m.vertices)
        t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.faces)
        res += f'<object id="{i}" type="model" name="{pn}"><mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh></object>'
        comps += f'<component objectid="{i}"/>'
        cfg += f'<part id="{i}" subtype="normal_part"><metadata key="name" value="{pn}"/></part>'
    n = len(parts) + 1
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<metadata name="Title">{name}</metadata><metadata name="Designer">GIAMAT13</metadata><metadata name="License">MIT</metadata>'
             f'<resources>{res}<object id="{n}" type="model" name="{name}"><components>{comps}</components></object></resources>'
             f'<build><item objectid="{n}" transform="1 0 0 0 1 0 0 0 1 128 128 0"/></build></model>')
    conf = (f'<?xml version="1.0" encoding="UTF-8"?>\n<config><object id="{n}"><metadata key="name" value="{name}"/>'
            + ''.join(f'<metadata key="{k}" value="{v}"/>' for k, v in design.BAMBU_PROCESS.items()) + cfg + '</object></config>')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model', model)
        z.writestr('Metadata/model_settings.config', conf)


if __name__ == '__main__':
    props = json.load(open('vortex_V1_props.json'))
    P = split_parts(design.profile(props['genome']))
    P = {k: revolve(v) for k, v in P.items()}
    whole = trimesh.util.concatenate(list(P.values()))
    print('V1 parts', {k: round(m.volume * design.RHO * 1e-6, 2) for k, m in P.items()}, 'g; total', round(whole.volume * design.RHO * 1e-6, 2), 'g; design', round(props['m'] * 1e3, 2))
    export_parts({k: m.copy() for k, m in P.items()}, f'Vortex_V1_parts.3mf', 'Vortex V1')
    for name, word in WORDS.items():
        rim, letters, depth = engrave(P['rim'], word)
        parts = {**{k: m.copy() for k, m in P.items() if k != 'rim'}, 'rim': rim, 'letters': letters}
        full = trimesh.util.concatenate(list(parts.values()))
        dm = (whole.volume - full.volume) * design.RHO * 1e-9           # nothing is removed: the letters fill the cuts
        print(f"{name}: depths {np.round(depth, 2)} mm, letters {letters.volume * design.RHO * 1e-6:.3f} g, CM off axis {np.hypot(*full.center_mass[:2]) * 1e3:.1f} um")
        export_parts(parts, f'Vortex_{TAG}_{name}.3mf', f'Vortex {TAG} {name}')
