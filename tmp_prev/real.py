import math
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, '.')
from store_photos import cutout

W, H = 1600, 1200
R, HM = 31.3, 3.8                       # rim radius and letter height in mm (as in dreidel.py)
L = np.asarray(Image.open('store/NGHP_letters.png').convert('RGB')).astype(int)
MASK = Image.fromarray(((L[:, :, 0] > 180) & (L[:, :, 2] < 90)).astype(np.uint8) * 255)


def tex(k):
    g = MASK.crop((k * 400, 0, k * 400 + 400, 400))
    g = g.crop(g.getbbox())
    return np.asarray(g).astype(float) / 255


def place(i):
    top = cutout(i)
    s = (H * 0.58 if i == 3 else W * 0.56) / top.width
    t = top.resize((int(top.width * s), int(top.height * s)), Image.LANCZOS)
    x = (W - t.width) // 2
    y = int(H * (0.56 if i == 3 else 0.52)) - t.height // 2
    alpha = t.split()[3]
    A = Image.new('L', (W, H), 0)
    A.paste(alpha, (x, y))
    x0, y0, x1, y1 = alpha.getbbox()
    return A, x + (x0 + x1) / 2, y + (y0 + y1) / 2, (x1 - x0) / 62.6   # S = px per mm


def wall_letters(i, phi, e):
    A, cx, cy_box, S = place(i)
    se, ce = math.sin(math.radians(e)), math.cos(math.radians(e))
    cy = cy_box if i == 3 else 750 - S * R * se        # photos 1-2: front centre of the wall at y = 750 px
    xs, ys = np.meshgrid(np.arange(W) + .5, np.arange(H) + .5)
    X, Y = (xs - cx) / S, (cy - ys) / S
    th = -np.arccos(np.clip(X / R, -1, 1))             # visible (front) half of the rim only
    dz = (Y - R * np.sin(th) * se) / ce                # height relative to the letter centre
    m = np.zeros((H, W))
    for k in range(4):                                 # letter k sits at phi - 90*k
        t = tex(k)
        h, w = t.shape
        Wm = HM * w / h
        d = th - math.radians(phi - 90 * k)
        d = (d + np.pi) % (2 * np.pi) - np.pi
        s = R * d
        ok = (np.abs(s) <= Wm / 2) & (np.abs(dz) <= HM / 2)
        v = ndi.map_coordinates(t, [(HM / 2 - dz) / HM * (h - 1), (s + Wm / 2) / Wm * (w - 1)], order=1, mode='nearest')
        m = np.maximum(m, np.where(ok, v, 0))
    return m > .5, np.asarray(A) > 127


def render(i, phi, e):
    mb, a = wall_letters(i, phi, e)
    mb &= a
    edge = mb & ~np.roll(mb, 3, axis=0)                # upper edge of each groove is in shade
    fac = 1 - .16 * ndi.gaussian_filter(mb * 1., .7) - .25 * ndi.gaussian_filter(edge * 1., .7)
    img = np.asarray(Image.open(f'store/photos/photo_{i}.jpg').convert('RGB')).astype(float) * fac[..., None]
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(f'tmp_prev/real_{i}.jpg', quality=93)


for i, phi, e in [(1, -45, 20), (2, 135, 20), (3, 45, -70)]:
    render(i, phi, e)
sheet = Image.new('RGB', (1800, 450), 'white')
for n, i in enumerate((1, 2, 3)):
    sheet.paste(Image.open(f'tmp_prev/real_{i}.jpg').resize((600, 450)), (600 * n, 0))
sheet.save('tmp_prev/real_sheet.jpg', quality=85)
print('ok')
