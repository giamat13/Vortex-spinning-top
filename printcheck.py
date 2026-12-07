"""As-printed check: slice a Bambu Studio project 3MF, rebuild the printed top's mass, centre of mass
and inertia from the G-code (supports and brim left out) and simulate that top.

Run: python printcheck.py Vortex_<VERSION>.3mf vortex_<VERSION>_props.json
"""
import json, os, re, shutil, subprocess, sys, tempfile, zipfile
import numpy as np
from design import BAMBU_EXE, bambu_project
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


def deposits(gcode):
    """Points (x, y, z mm) with the filament length (mm) laid there, for every extrusion of the part.
    Lines and arcs are cut into ~0.5 mm pieces; z is the middle of the layer."""
    assert 'M83' in gcode, 'expects relative extrusion (Bambu default)'
    out, x, y, z, lh, part, debt = [], 0.0, 0.0, 0.0, 0.2, False, 0.0
    for line in gcode.splitlines():
        if line.startswith('; FEATURE:'): part = not any(k in line.lower() for k in NOT_PART)
        elif line.startswith('; Z_HEIGHT:'): z = float(line[11:])
        elif line.startswith('; LAYER_HEIGHT:'): lh = float(line[15:])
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
                n = max(1, int(abs(da) * r / 0.5)); a = a0 + da * (np.arange(n) + 0.5) / n
                px, py = cx + r * np.cos(a), cy + r * np.sin(a)
            else:
                n = max(1, int(np.hypot(nx - x, ny - y) / 0.5)); f = (np.arange(n) + 0.5) / n
                px, py = x + (nx - x) * f, y + (ny - y) * f
            out.append(np.c_[px, py, np.full(n, z - lh / 2), np.full(n, e / n)])
        x, y = nx, ny
    return np.vstack(out)


def printed_props(path, props):
    gcode, cfg = slice_3mf(path)
    P = deposits(gcode)
    rho = float(cfg['filament_density'][0]) * 1e3                       # kg/m^3
    dm = P[:, 3] * np.pi * (float(cfg['filament_diameter'][0]) / 2) ** 2 * 1e-9 * rho   # kg
    xyz = P[:, :3] * 1e-3
    m = dm.sum(); c = (dm[:, None] * xyz).sum(0) / m
    axis = (xyz[:, :2].max(0) + xyz[:, :2].min(0)) / 2                  # the symmetry axis of the printed part
    d = xyz - c
    I3 = (dm * (d[:, 0]**2 + d[:, 1]**2)).sum()
    I1 = (dm * ((d[:, 0]**2 + d[:, 1]**2) / 2 + d[:, 2]**2)).sum()
    tip = xyz[:, 2].max() + float(cfg['layer_height']) * 1e-3 / 2      # printed upside down: the tip is the top layer
    e = float(np.linalg.norm(c[:2] - axis))
    return dict(props, m=m, I1=I1, I3=I3, l=tip - c[2], e=e), e * 1e6


def report(name, d, offset_um=None):
    t = [spin_test(d, *L)[0] for L in LAUNCHES]
    print(f"{name}: {d['m'] * 1e3:.2f} g, I3 {d['I3']:.4e}, CM {d['l'] * 1e3:.2f} mm above the tip"
          + (f", CM {offset_um:.0f} um off the axis" if offset_um is not None else '')
          + f" | launches {[round(x, 1) for x in t]} mean {np.mean(t):.1f} s")
    return t


if __name__ == '__main__':
    props = json.load(open(sys.argv[2]))
    report('model (solid)', props)
    report('as printed', *printed_props(sys.argv[1], props))
