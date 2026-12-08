"""One Bambu Studio project per Bambu Lab printer (its own machine, process and PLA preset, the Vortex print settings on top). For the store page: store/files/printers/.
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
    import ctypes; ctypes.windll.kernel32.SetErrorMode(0x8003)   # no Windows error boxes from the Bambu command line (children inherit this)
    machines = sorted(n[:-5] for n in os.listdir(os.path.join(BAMBU_SYS, 'machine')) if n.endswith('0.4 nozzle.json') and 'template' not in n)
    for mach in machines:
        try: p = presets(mach)
        except StopIteration: print('no PLA preset for', mach); continue
        if len(bambu_preset('machine', mach).get('nozzle_diameter', [0])) > 1: print('skipped (two nozzles, the command line fails):', mach); continue
        tag = mach.replace('Bambu Lab ', '').replace(' 0.4 nozzle', '').replace(' ', '')
        for model in MODELS:
            src = f'store/files/{model}.3mf'
            if not os.path.exists(src): src = f'{model}.3mf'
            dst = f'{OUT}/{model}_{tag}.3mf'
            if os.path.exists(dst): continue                # resume an interrupted run; delete the folder to rebuild
            shutil.copy(src, dst)
            try: bambu_project(dst, p)
            except Exception: os.remove(dst); print('FAILED', tag, model, flush=True)   # Bambu Studio CLI refuses it
        print(tag, p, flush=True)
