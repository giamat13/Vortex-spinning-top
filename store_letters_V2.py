"""Dreidel photo for the store: render NGHP and NGHSH in Blender from an angle that hides the 4th letter,
so one picture serves both files, then put it on the same backdrop as the other photos."""
import json, os, subprocess
import numpy as np, trimesh
from PIL import Image, ImageDraw, ImageFont
import design, dreidel
from store_photos import backdrop

OUT = 'store/files/render'
BLENDER = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'

os.makedirs(OUT, exist_ok=True)
props = json.load(open('vortex_V2_props.json'))
P = {k: dreidel.revolve(v) for k, v in dreidel.split_parts(design.profile(props['genome'])).items()}
for name, word in dreidel.WORDS.items():
    rim, letters, _ = dreidel.engrave(P['rim'], word)
    trimesh.util.concatenate([P['stem'], P['disc'], rim]).export(f'{OUT}/{name}_body.stl')
    letters.export(f'{OUT}/{name}_letters.stl')
subprocess.run([BLENDER, '-b', '--factory-startup', '--python-exit-code', '1', '--python', 'store_letters_blender.py'], check=True, timeout=600)

for k in (1, 2):
    a, b = (np.array(Image.open(f'{OUT}/{n}_{k}.png').convert('RGBA'), float) for n in ('NGHP', 'NGHSH'))
    differ = int((np.abs(a - b).max(2) > 8).sum())
    print(f'view {k}: pixels that differ between NGHP and NGHSH: {differ}')
    assert differ < 100, 'the 4th letter shows: change the camera angle'
    pic = backdrop(1600, 1200).convert('RGBA')
    pic.alpha_composite(Image.open(f'{OUT}/NGHP_{k}.png').convert('RGBA'))
    g = ImageDraw.Draw(pic)
    g.text((80, 90), 'Vortex V2', font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 56), fill='#2b2f36')
    g.text((80, 165), 'Hanukkah dreidel version (computer render)', font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 38), fill='#555b66')
    pic.convert('RGB').save(f'store/photos/V2/dreidel_{k}.jpg', quality=93)
