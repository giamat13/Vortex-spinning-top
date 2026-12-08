"""One Bambu Studio project per Bambu Lab printer (its own machine, process and PLA preset, the Vortex print settings on top),
plus STL files for other brands. For the store page: store/files/printers/.
Run: python printers.py   (about 15 s per file; needs Bambu Studio)
"""
import json, os, shutil, sys
import design
from design import BAMBU_SYS, bambu_preset, bambu_project

MODELS = ['Vortex_V2', 'Vortex_V2_parts', 'Vortex_V2_NGHP', 'Vortex_V2_NGHSH']
OUT = 'store/files/printers'


def presets(machine):
    m = bambu_preset('machine', machine)
    names = [n[:-5] for n in sorted(os.listdir(os.path.join(BAMBU_SYS, 'filament'))) if n.startswith('Bambu PLA Basic @BBL') and n.endswith('.json') and 'nozzle' not in n]
    ok = [n for n in names if machine in bambu_preset('filament', n).get('compatible_printers', [])]
    filament = (ok or [f for f in m.get('default_filament_profile', []) if f in names] or ['Bambu PLA Basic @BBL X1C'])[0]
    return dict(machine=machine, process=m['default_print_profile'], filament=filament)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    machines = sorted(n[:-5] for n in os.listdir(os.path.join(BAMBU_SYS, 'machine')) if n.endswith('0.4 nozzle.json') and 'template' not in n)
    for mach in machines:
        try: p = presets(mach)
        except StopIteration: print('no PLA preset for', mach); continue
        tag = mach.replace('Bambu Lab ', '').replace(' 0.4 nozzle', '').replace(' ', '')
        for model in MODELS:
            src = f'store/files/{model}.3mf'
            if not os.path.exists(src): src = f'{model}.3mf'
            dst = f'{OUT}/{model}_{tag}.3mf'; shutil.copy(src, dst)
            bambu_project(dst, p)
        print(tag, p, flush=True)


def stl_files(out='store/files/stl'):
    """STL (every part, and the whole top) from the 3MFs, for slicers that do not read 3MF parts."""
    import zipfile, xml.etree.ElementTree as ET, numpy as np, trimesh
    os.makedirs(out, exist_ok=True)
    for model in MODELS:
        z = zipfile.ZipFile(f'store/files/{model}.3mf'); root = ET.fromstring(z.read('3D/3dmodel.model'))
        ns = {'m': root.tag.split('}')[0][1:]}; parts = {}
        for o in root.iterfind('.//m:object', ns):
            mesh = o.find('m:mesh', ns)
            if mesh is None: continue
            v = np.array([[float(x.get(k)) for k in 'xyz'] for x in mesh.iterfind('.//m:vertex', ns)])
            f = np.array([[int(t.get(k)) for k in ('v1', 'v2', 'v3')] for t in mesh.iterfind('.//m:triangle', ns)])
            if 'pillar' in o.get('name'): continue
            parts[o.get('name')] = trimesh.Trimesh(v, f, process=False)
        trimesh.util.concatenate(list(parts.values())).export(f'{out}/{model}_all.stl')
        if model == 'Vortex_V2_parts':
            for k, m in parts.items(): m.export(f'{out}/Vortex_V2_{k}.stl')
        print(model, list(parts), flush=True)
