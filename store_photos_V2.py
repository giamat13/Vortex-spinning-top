"""Edit the V2 store photos the same way as the V1 ones (store_photos.py): cut the top out, white balance it,
put it on the plain backdrop, add a stopwatch with the measured spin time. Raw photos stay in store/photos/V2/raw/."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage as ndi
from store_photos import backdrop, stopwatch

RAW = 'store/photos/V2/raw/photo_%d.jpg'
BOX = {1: (230, 40, 1080, 580), 2: (270, 190, 890, 760), 3: (230, 80, 1230, 840)}   # keeps the top, leaves out the table edge
THR = {3: 0.14}                                                                        # warmth limit for the top where the wood is light
yy, xx = np.ogrid[-12:13, -12:13]; DISK = xx ** 2 + yy ** 2 <= 144


def otsu(v):
    h, e = np.histogram(v, 256); p = h / h.sum(); c = (e[:-1] + e[1:]) / 2
    w0 = np.cumsum(p); mu = np.cumsum(p * c)
    return c[np.argmax((mu[-1] * w0 - mu) ** 2 / (w0 * (1 - w0) + 1e-12))]


def cutout(i):
    im = Image.open(RAW % i).convert('RGB').crop(BOX[i])
    px0 = np.array(im).astype(float)
    warm = (px0[..., 0] - px0[..., 2]) / (px0[..., 0] + 1)                             # the wood is warm, the white top is neutral
    m = warm < otsu(warm)
    if i in THR:                                                                       # the wood is light in these photos: threshold by hand, dark stem kept
        m = (warm < THR[i]) | ((px0.mean(2) < 120) & (warm < 0.2))
    m = ndi.binary_opening(m, iterations=2)
    lab, n = ndi.label(m)
    sizes = ndi.sum(m, lab, range(1, n + 1)); m = lab == (1 + int(np.argmax(sizes)))
    m = ndi.binary_fill_holes(ndi.binary_closing(m, iterations=6))
    m = ndi.binary_opening(m, structure=DISK)                                          # removes wood bits stuck to the rim
    a = np.array(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(7))) > 127   # smooth the outline
    a = Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.4))
    px = np.array(im).astype(float); w = np.array(a) > 200
    gain = 1 / px[w].mean(0); px = px * gain * 0.80 * 255 / 1                                  # white balance: the top is white
    px = 255 * (np.clip(px, 0, 255) / 255) ** 0.85
    im = Image.fromarray(px.clip(0, 255).astype(np.uint8)); im.putalpha(a)
    return im.crop(im.getchannel('A').getbbox())


def compose(i, out, title, label, watch=None, W=1600, H=1200):
    bg = backdrop(W, H).convert('RGBA'); top = cutout(i)
    s = W * (0.56 if W > H else 0.8) / top.width; top = top.resize((int(top.width * s), int(top.height * s)), Image.LANCZOS)
    x, y = (W - top.width) // 2, int(H * 0.52) - top.height // 2
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(sh)
    g.ellipse([x + top.width * .08, y + top.height * .82, x + top.width * .92, y + top.height * 1.1], fill=(0, 0, 0, 120))
    bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(28)))
    bg.alpha_composite(top, (x, y))
    if watch: bg.alpha_composite(stopwatch(300, watch), (W - 380, 60))
    g = ImageDraw.Draw(bg)
    f = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 56); f2 = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 38)
    g.text((80, 90), title, font=f, fill='#2b2f36'); g.text((80, 165), label, font=f2, fill='#555b66')
    bg.convert('RGB').save(out, quality=93)


if __name__ == '__main__':
    compose(1, 'store/photos/V2/photo_1.jpg', 'Vortex V2', 'PLA only, 61.9 x 29.2 mm, 12.3 g')
    compose(3, 'store/photos/V2/cover_app_3x4.jpg', 'Vortex V2', 'Real print, spun by hand: 2:42', watch='2:42', W=1200, H=1600)
    compose(2, 'store/photos/V2/photo_2.jpg', 'Vortex V2', 'Seen from above')
    compose(3, 'store/photos/V2/photo_3.jpg', 'Vortex V2', 'Real print, spun by hand: 2:42', watch='2:42')
