"""Every still picture on the website (`make webart`): web/img/*.png, the icons, and the picture a shared link shows.
The moving ones are clips.py's. None of it comes from a photograph."""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, '..', '..', 'web')
sys.path[:0] = [HERE, os.path.join(HERE, '..')]
import yard as Y  # noqa: E402  (puts art/photos on the path)
import aframe  # noqa: E402
import art_menu  # noqa: E402
import art_title  # noqa: E402
import cast  # noqa: E402
import signs  # noqa: E402
from art_ceremony import FIRE_H, FIRE_N, FIRE_W, FLAME  # noqa: E402
from px import fire  # noqa: E402

SIGNS = dict(off='off', steamwhistle='steam', fireball='fireball', belmonts='belmont', martin='martin', kaboom='kaboom', reynolds='reynolds', nuts='nuts',
             redbull='redbull')
TINY = '''
................
.......oo.......
......oooo......
......oyyo......
.....orrrro.....
.....oryyro.....
....orryyrro....
....orrrrrro....
...orrrrrrrro...
...orrrwwrrro...
..orryrwwryrro..
..orryrwwryrro..
.orrrrrwwrrrrro.
.orrrrrwwrrrrro.
gggggggggggggggg
gggggggggggggggg'''


def save(im, name):
    p = os.path.join(WEB, name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if im.mode == 'RGB' and len(im.getcolors(1 << 24)) <= 256:
        im = im.quantize(256, dither=0)
    im.save(p, optimize=True)
    print('%-22s %4d x %-4d %4d KB' % (name, *im.size, os.path.getsize(p) // 1024))


def logo():
    im = art_title.logo_layer()
    return im.crop(im.getbbox())


INKS = {'.': None, 'k': '#080818', 'b': '#34305c', 'B': '#4c4880', 'd': '#201c40', 'p': '#f0e8dc', 'P': '#c8b8b0', 'o': '#e87830', 'y': '#f8d868', 't': '#3c9890',
        'w': '#100c20', 'n': '#5c3830', 'N': '#78503c', 'h': '#f0e8dc', 's': '#9088b8'}


def cassette():
    """the mixtape, 144 x 92, and its hub turning a sixth of the way round in six drawings (reel.png)"""
    from lettering import text
    a = np.full((92, 144), '.')

    def box(x0, y0, x1, y1, c, r=0):
        y, x = np.mgrid[0:92, 0:144] + .5
        cx, cy = np.clip(x, x0 + r, x1 - r), np.clip(y, y0 + r, y1 - r)
        a[(np.hypot(x - cx, y - cy) <= max(r, .1)) & (x > x0) & (x < x1) & (y > y0) & (y < y1) if r else (x > x0) & (x < x1) & (y > y0) & (y < y1)] = c
    box(0, 0, 144, 92, 'k', 6)
    box(1, 1, 143, 91, 'B', 5)
    box(2, 3, 143, 91, 'b', 5)
    box(2, 86, 142, 90, 'd', 2)
    # the paper label, and its stripes
    box(9, 7, 135, 71, 'k', 4)
    box(10, 8, 134, 70, 'p', 3)
    for y0, y1, c in ((33, 43, 'o'), (43, 53, 'y'), (53, 63, 't')):
        box(10, y0, 134, y1, c)
    m = text('MAY 24', w=144, h=20, y=5)
    q = a[11:31]
    big = np.repeat(np.repeat(m[5:15, 48:96] > 0, 2, 0), 2, 1)                 # twice the size, in pen
    q[:, 24:120][big[:, :96]] = 'b'
    # the window: two packs of tape, the left one fatter
    box(30, 35, 114, 61, 'k', 5)
    box(31, 36, 113, 60, 'w', 4)
    y, x = np.mgrid[0:92, 0:144] + .5
    inside = (a == 'w')
    for cx, r in ((48, 21), (96, 14)):
        d = np.hypot(x - cx, y - 48)
        a[inside & (d < r)] = 'n'
        a[inside & (d < r) & (np.round(d) % 4 == 0)] = 'N'
        a[d < 11] = 'k'
    # the thick edge at the bottom, its holes, and four screws
    for r in range(75, 91):
        e = 26 - (r - 75) // 4
        a[r, e:144 - e] = 'k' if r == 75 else 'B' if r == 76 else 'b'
        a[r, e] = a[r, 143 - e] = 'k'
    for cx, r in ((40, 3), (56, 2), (88, 2), (104, 3)):
        a[np.hypot(x - cx, y - 83) <= r] = 'k'
    for cx, cy in ((6, 6), (138, 6), (6, 86), (138, 86)):
        a[np.hypot(x - cx, y - cy) <= 2] = 's'
        a[int(cy), int(cx) - 1:int(cx) + 1] = 'k'
    # the hub
    n, z = 6, 24
    h = np.full((z, z * n), '.')
    y, x = np.mgrid[0:z, 0:z] + .5 - z / 2
    for i in range(n):
        q = h[:, i * z:i * z + z]
        d, t = np.hypot(x, y), (np.degrees(np.arctan2(y, x)) - i * 60 / n) % 60
        q[d <= 10.4] = 'P'
        q[d <= 9.4] = 'h'
        q[d <= 6.6] = 'w'
        q[(d <= 6.6) & (d > 4) & (np.abs(t - 30) * d * np.pi / 180 < 1.1)] = 'h'

    def ink(a):
        im = Image.new('RGBA', a.shape[::-1])
        im.putdata([(0, 0, 0, 0) if INKS[c] is None else tuple(int(INKS[c][k:k + 2], 16) for k in (1, 3, 5)) + (255,) for c in a.ravel()])
        return im
    return ink(a), ink(h)


def the_map():
    """the album's map (docs/map.png) without its lettering; what the big letters leave along the top becomes sky"""
    im = Image.open(os.path.join(WEB, '..', 'docs', 'map.png')).convert('RGB').resize((256, 224), 0).crop((0, 38, 256, 196))
    px = im.load()
    ink = lambda c: sum(c) < 240 or c[0] > c[2] + 40
    for y in range(6):
        for x in range(200):
            if ink(px[x, y]):
                px[x, y] = next(px[q, y] for d in range(1, 200) for q in (x - d, x + d) if 0 <= q < 256 and not ink(px[q, y]))
    return im


def flames():
    o = np.zeros((FIRE_H, FIRE_W * FIRE_N, 4), np.uint8)
    pal = np.array([(0, 0, 0, 0)] + [(*(int(c[i:i + 2], 16) for i in (1, 3, 5)), 255) for c in FLAME], np.uint8)
    for k in range(FIRE_N):
        o[:, k * FIRE_W:(k + 1) * FIRE_W] = pal[fire(FIRE_W, FIRE_H, k, FIRE_N).astype(int)]
    return Image.fromarray(o, 'RGBA')


def crew():
    o = Image.new('RGBA', (8 * cast.PORT_W, 3 * cast.PORT_H))
    for i, w in enumerate(cast.CAST):
        p = cast.portrait(i)
        a = np.dstack([cast.rgb(p, w), np.where(p > 0, 255, 0)]).astype(np.uint8)
        o.paste(Image.fromarray(a, 'RGBA'), (i % 8 * cast.PORT_W, i // 8 * cast.PORT_H))
    return o


def tiny():
    pal = dict(zip('.oyrwg', ((24, 32, 72), (224, 128, 72), (248, 216, 104), (112, 48, 48), (248, 224, 176), (40, 68, 60))))
    im = Image.new('RGB', (16, 16))
    for y, r in enumerate(TINY.strip().split('\n')):
        for x, c in enumerate(r):
            im.putpixel((x, y), pal[c])
    return im


if __name__ == '__main__':
    night = Y.yard()
    save(night, 'img/yard.png')
    save(Y.pond(), 'img/ponds.png')
    save(flames(), 'img/fire.png')
    save(crew(), 'img/crew.png')
    for im, name in zip(cassette(), ('tape', 'reel')):
        save(im, 'img/%s.png' % name)
    save(art_menu.pattern_layer().convert('RGB').crop((0, 0, 128, 128)), 'img/blanket.png')
    save(the_map(), 'img/map.png')
    for name, f in SIGNS.items():
        save(getattr(signs, f)().convert('RGB'), 'img/sign_%s.png' % name)

    house = aframe.paint()
    house = house if isinstance(house, Image.Image) else house.image(aframe.P)
    gable = house.convert('RGB').crop((48, 28, 176, 156))
    save(gable.resize((512, 512), 0), 'play/icon-512.png')
    save(gable.crop((16, 0, 112, 96)).resize((192, 192), 0), 'play/icon-192.png')
    save(gable.crop((19, 0, 109, 90)).resize((180, 180), 0), 'icon.png')
    save(tiny().resize((32, 32), 0), 'favicon.png')

    # the link's picture: the yard with badminton on the sheet
    game = Image.open(os.path.join(WEB, 'img', 'badm.png')).convert('RGB')
    og = night.crop((180, 0, 780, 315)).resize((1200, 630), 0)
    game = game.resize((256 * 8, 224 * 8), 0).resize((Y.SHEET[0] * 2, Y.SHEET[1] * 2), Image.LANCZOS)
    og.paste(game, ((Y.CX - Y.SHEET[0] // 2 - 180) * 2, Y.TOP * 2))
    lg = logo()
    lg = lg.resize((lg.width * 2, lg.height * 2), 0)
    og.paste(lg, ((Y.CX - 180) * 2 - lg.width // 2, 6), lg)
    f = flames().crop((0, 0, FIRE_W, FIRE_H)).resize((FIRE_W * 2, FIRE_H * 2), 0)
    og.paste(f, ((Y.FIRE[0] - 180 - FIRE_W // 2) * 2, (Y.FIRE[1] + 8 - FIRE_H) * 2), f)
    save(og, 'og.png')
