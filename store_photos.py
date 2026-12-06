"""Clean the two photos of the real V1 for the store page: cut the top out, put it on a plain backdrop, add a stopwatch."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage as ndi

SRC = r'C:/Users/furst/AppData/Local/Temp/claude/f4e7f5059f8184e1/dcd2733b-7fe5-4f5b-97b9-f1e5597e9748/images/%d.png'
BOX = {1: (250, 150, 960, 560), 2: (190, 150, 900, 600), 3: (100, 340, 760, 1000)}          # keeps the top, leaves out the keyboard


def cutout(i):
    if i == 3: return round_cutout()
    im = Image.open(SRC % i).convert('RGB').crop(BOX[i])
    hsv = np.array(im.convert('HSV')).astype(float) / 255
    m = (hsv[..., 1] < 0.17) & (hsv[..., 2] > 0.42)
    m = ndi.binary_opening(m, iterations=2)
    lab, n = ndi.label(m)
    sizes = ndi.sum(m, lab, range(1, n + 1)); m = lab == (1 + int(np.argmax(sizes)))
    m = ndi.binary_fill_holes(ndi.binary_closing(m, iterations=6))
    m = ndi.binary_opening(m, iterations=3)
    a = np.array(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(7))) > 127   # smooth the outline
    a = Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.4))
    px = np.array(im).astype(float); w = np.array(a) > 200
    gain = 1 / px[w].mean(0); px = px * gain * 0.80 * 255 / 1                                  # white balance: the top is white
    px = 255 * (np.clip(px, 0, 255) / 255) ** 0.85
    im = Image.fromarray(px.clip(0, 255).astype(np.uint8)); im.putalpha(a)
    return im.crop(im.getchannel('A').getbbox())


def round_cutout(cx=422, cy=672, r=277):
    """The view from below is a circle: cut it with a clean circle, white balanced."""
    im = Image.open(SRC % 3).convert('RGB').crop((cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6))
    a = Image.new('L', im.size, 0); ImageDraw.Draw(a).ellipse([6, 6, 2 * r + 6, 2 * r + 6], fill=255); a = a.filter(ImageFilter.GaussianBlur(1.2))
    px = np.array(im).astype(float); w = np.array(a) > 200
    px = px / px[w].mean(0) * 0.80 * 255; px = 255 * (np.clip(px, 0, 255) / 255) ** 0.85
    im = Image.fromarray(px.clip(0, 255).astype(np.uint8)); im.putalpha(a)
    return im


def backdrop(w, h):
    y = np.linspace(0, 1, h)[:, None]; x = np.linspace(-1, 1, w)[None, :]
    v = 238 - 40 * y - 18 * x ** 2                                   # soft grey, darker toward the bottom and sides
    return Image.fromarray(np.dstack([v, v, v * 1.01]).clip(0, 255).astype(np.uint8))


def stopwatch(size, text):
    S = 4; d = size * S; im = Image.new('RGBA', (d, d), (0, 0, 0, 0)); g = ImageDraw.Draw(im); c = d / 2
    g.rectangle([c - d * .07, 0, c + d * .07, d * .1], fill='#2b2f36')                      # crown
    g.ellipse([d * .04, d * .1, d * .96, d * .98], fill='#2b2f36')
    g.ellipse([d * .09, d * .15, d * .91, d * .93], fill='white')
    cx, cy, r = c, d * .54, d * .38
    for k in range(60):
        a = np.pi * 2 * k / 60; l = .09 if k % 5 == 0 else .04
        g.line([cx + np.sin(a) * r, cy - np.cos(a) * r, cx + np.sin(a) * r * (1 - l), cy - np.cos(a) * r * (1 - l)], fill='#2b2f36', width=int(d * (.012 if k % 5 == 0 else .006)))
    f = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', int(d * .2))
    g.text((cx, cy), text, font=f, fill='#2b2f36', anchor='mm')
    return im.resize((size, size), Image.LANCZOS)


def compose(i, out, label, spinning, W=1600, H=1200, watch=True):
    bg = backdrop(W, H).convert('RGBA'); top = cutout(i)
    s = (H * 0.58 if i == 3 else W * 0.56 if W > H else W * 0.8) / top.width; top = top.resize((int(top.width * s), int(top.height * s)), Image.LANCZOS)
    x, y = (W - top.width) // 2, int(H * (0.56 if i == 3 else 0.52)) - top.height // 2
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(sh)
    g.ellipse([x + top.width * .08, y + top.height * .82, x + top.width * .92, y + top.height * 1.1], fill=(0, 0, 0, 120))
    bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(28)))
    bg.alpha_composite(top, (x, y))
    if watch: bg.alpha_composite(stopwatch(300 if W > H else 280, '2:35'), (W - 380 if W > H else W - 330, 60 if W > H else int(H * 0.72)))
    g = ImageDraw.Draw(bg)
    f = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 56); f2 = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 38)
    g.text((80, 90), 'Vortex V1', font=f, fill='#2b2f36'); g.text((80, 165), label, font=f2, fill='#555b66')
    bg.convert('RGB').save(out, quality=93)


if __name__ == '__main__':
    compose(3, 'store/photos/photo_3.jpg', 'View from below: the tip and the clearance cone', False, watch=False)
    compose(1, 'store/photos/photo_1.jpg', 'Real print, spun by hand: 2:35', True)
    compose(2, 'store/photos/photo_2.jpg', 'PLA only, 62.6 x 27.9 mm, 23.4 g', False)
    compose(2, 'store/photos/cover_web_4x3.jpg', 'PLA only, 62.6 x 27.9 mm, 23.4 g', False)
    compose(2, 'store/photos/cover_app_3x4.jpg', 'PLA only, 62.6 x 27.9 mm, 23.4 g', False, 1200, 1600)
