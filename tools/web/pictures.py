"""Every picture on the website (`make webart`): web/img/*.png, the icons, and the picture a shared link shows.
None of it comes from a photograph, and none of it shows an event: the game is the surprise."""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, '..', '..', 'web')
sys.path[:0] = [HERE, os.path.join(HERE, '..')]
import yard as Y  # noqa: E402  (puts art/photos on the path)
import aframe  # noqa: E402
from art_ceremony import FIRE_H, FIRE_N, FIRE_W, FLAME  # noqa: E402
from px import fire  # noqa: E402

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


def title():
    """the real title screen, off the ROM: what a phone sees on the sheet, and a shared link"""
    sys.path.insert(0, os.path.join(HERE, '..', 'pt'))
    from pt import Game
    g = Game()
    g.step(570)                                  # PRESS START is blinked off: the page's Play button goes there
    p = os.path.join(WEB, 'img', 'title.png')
    g.core.shot(p, 1)
    return Image.open(p).convert('RGB')


INKS = {'.': None, 'k': '#080818', 'b': '#34305c', 'B': '#4c4880', 'd': '#201c40', 'p': '#f0e8dc', 'P': '#c8b8b0', 'o': '#e87830', 'y': '#f8d868', 't': '#3c9890',
        'w': '#100c20', 'n': '#5c3830', 'N': '#78503c', 'h': '#f0e8dc', 's': '#9088b8',
        # the cartridge: its plastic, then the picture on its label
        'c': '#c0bccc', 'C': '#e0dce8', 'g': '#9c98ac', 'G': '#6c6880', '1': '#241c48', '2': '#442860', '3': '#7c3868', '4': '#b84c60', '5': '#e87c48', '6': '#f8b860',
        'e': '#141c34', 'E': '#1c3440', 'f': '#28483c', 'F': '#3c6048', 'r': '#a86840', 'R': '#5c3434', 'q': '#3c2430', 'l': '#f8d868', 'a': '#2c5088', 'A': '#4878b0', 'i': '#e8a868'}


def boxes(a):
    """box(x0, y0, x1, y1, colour, corner) on a grid of INKS letters"""
    def box(x0, y0, x1, y1, c, r=0):
        y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]] + .5
        cx, cy = np.clip(x, x0 + r, x1 - r), np.clip(y, y0 + r, y1 - r)
        a[(np.hypot(x - cx, y - cy) <= max(r, .1)) & (x > x0) & (x < x1) & (y > y0) & (y < y1) if r else (x > x0) & (x < x1) & (y > y0) & (y < y1)] = c
    return box


def ink(a):
    im = Image.new('RGBA', a.shape[::-1])
    im.putdata([(0, 0, 0, 0) if INKS[c] is None else tuple(int(INKS[c][k:k + 2], 16) for k in (1, 3, 5)) + (255,) for c in a.ravel()])
    return im


def cassette():
    """the mixtape, 144 x 92, and its hub turning a sixth of the way round in six drawings (reel.png)"""
    from lettering import text
    a = np.full((92, 144), '.')
    box = boxes(a)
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
    return ink(a), ink(h)


def cartridge():
    """the game, 144 x 96: a North American cartridge, and on its label the name without a word: a cabin between two ponds"""
    W, H = 144, 96
    a = np.full((H, W), '.')
    box = boxes(a)
    y, x = np.mgrid[0:H, 0:W] + .5
    # the two wings, a little lower than the middle, with grips
    for x0 in (1, 121):
        box(x0, 8, x0 + 22, 94, 'k', 4)
        box(x0 + 1, 9, x0 + 21, 93, 'g', 3)
        box(x0 + 1, 9, x0 + 20, 91, 'c', 3)
        box(x0 + 3, 9, x0 + 19, 10, 'C')
        for gy in range(26, 74, 8):
            box(x0 + 3, gy, x0 + 19, gy + 3, 'G')
            box(x0 + 3, gy + 3, x0 + 19, gy + 4, 'C')
    # the middle
    box(16, 0, 128, 96, 'k', 5)
    box(17, 1, 127, 95, 'g', 4)
    box(17, 1, 126, 93, 'c', 4)
    box(20, 1, 123, 2, 'C')
    box(17, 5, 18, 90, 'C')
    # the mouth it plugs in by, with a glint of gold
    box(32, 87, 112, 96, 'k', 2)
    box(34, 89, 110, 96, 'w')
    for gx in range(36, 109, 4):
        box(gx, 90, gx + 2, 94, 'i')
    # the arrow every cartridge has, and its two screws
    for r in range(6):
        box(66 + r, 77 + r, 78 - r, 78 + r, 'G')
    box(71, 83, 73, 84, 'C')
    for cx in (30, 114):
        a[np.hypot(x - cx, y - 80) <= 4] = 'G'
        a[np.hypot(x - cx, y - 80) <= 3] = 'g'
        box(cx - 2, 79, cx + 2, 81, 'G')
    # the label
    box(24, 5, 120, 74, 'G', 4)
    box(25, 6, 119, 73, 'k', 3)
    L = np.full((65, 92), '1')
    v, u = np.mgrid[0:65, 0:92]
    # the sky, dithered from night down to the last of the sun
    ramp, tall = '123456', 40
    t = v / tall * (len(ramp) - 1)
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16
    n = np.clip(np.floor(t + (bayer[v % 4, u % 4] - .5) * .7 + .5), 0, 5).astype(int)
    L[:] = np.array(list(ramp))[n]
    for sx, sy in ((8, 4), (21, 9), (37, 3), (58, 7), (70, 3), (86, 12), (14, 15)):
        L[sy, sx] = 'h'
    m = np.hypot(u - 76, v - 11)
    L[(m < 5.2) & (np.hypot(u - 73.4, v - 9.6) > 4.8)] = 'y'
    # spruces against it
    rng = np.random.default_rng(5)
    for tx in list(range(-1, 94, 5)):
        h = int(rng.integers(9, 20))
        for k in range(h):
            w = [0, 1, 1.6, .8][k % 4] * (.5 + k / 14) + .3 + k * .1
            L[(v == 40 - h + k) & (np.abs(u - tx - .5) <= w)] = 'e'
    L[(v >= 37) & (v < 41)] = 'e'
    # the grass, and a pond on either side
    L[v >= 40] = 'E'
    L[(v >= 40) & ((u * 7 + v * 13) % 17 == 0)] = 'F'
    for cx, cy, rx in ((18, 49, 16), (74, 49, 16)):
        d = np.hypot((u - cx) / rx, (v - cy) / 6)
        L[d < 1.12] = 'q'
        L[d < 1] = 'a'
        L[(d < .94) & (v % 3 == 0) & ((u + v * 5) % 11 < 6)] = 'A'
        L[(d < .9) & (v < cy) & (v % 2 == 0) & (np.abs(u - cx) < 9 - (v - cy + 6))] = '5'
    # the cabin
    top, foot, mid = 9, 48, 46
    for r in range(top, foot):
        half = (r - top) * .52 - .6
        L[r, (np.abs(u[r] - mid + .5) < half + 2.5)] = 'k'
        L[r, (np.abs(u[r] - mid + .5) < half + 1.5)] = 'r'
        L[r, (np.abs(u[r] - mid + .5) < half - .5)] = 'R'
        L[r, (np.abs(u[r] - mid + .5) < half - .5) & (u[r] % 4 == 0)] = 'q'
    L[22:30, 42:50] = 'q'                                     # the loft window, the door and two more
    L[23:29, 43:49] = 'l'
    L[23:29, 46] = L[26, 43:49] = 'q'
    L[34:48, 42:50] = 'q'
    L[35:48, 43:49] = 'i'
    L[41, 47] = 'q'
    for wx in (35, 52):
        L[36:43, wx:wx + 5] = 'q'
        L[37:42, wx + 1:wx + 4] = 'l'
    L[48, 28:64] = 'q'
    for k in range(5):                                        # light from the door on the grass
        L[49 + k, 43 - k:49 + k] = np.where((u[49 + k, 43 - k:49 + k] + k) % 2 == 0, 'f', 'l' if k < 2 else 'F')
    L[56:] = 'p'                                              # the band along the bottom: the tape's stripes
    for k, c in enumerate('oyt'):
        L[58 + k * 2:60 + k * 2] = c
    L[56] = 'k'
    a[7:72, 26:118] = L
    return ink(a)


def grass():
    """dark grass along the front of the yard: the page goes on from its colour (--night)"""
    W, H = 960, 26
    a = np.zeros((H, W), bool)
    rng = np.random.default_rng(12)
    for _ in range(620):
        x, h, lean = rng.uniform(0, W), rng.uniform(6, 12) + 9 * rng.random() ** 8, rng.normal(0, .16)
        for k in range(int(h)):
            w = 1.1 * (1 - k / h) + .35
            c = x + lean * k * k / h * 1.6
            for q in range(int(np.floor(c - w + .5)), int(np.floor(c + w + .5)) + 1):
                a[H - 1 - k, q % W] = True
    a[-7:] = True
    im = np.zeros((H, W, 4), np.uint8)
    im[a] = (12, 16, 40, 255)
    return Image.fromarray(im, 'RGBA')


def flames():
    o = np.zeros((FIRE_H, FIRE_W * FIRE_N, 4), np.uint8)
    pal = np.array([(0, 0, 0, 0)] + [(*(int(c[i:i + 2], 16) for i in (1, 3, 5)), 255) for c in FLAME], np.uint8)
    for k in range(FIRE_N):
        o[:, k * FIRE_W:(k + 1) * FIRE_W] = pal[fire(FIRE_W, FIRE_H, k, FIRE_N).astype(int)]
    return Image.fromarray(o, 'RGBA')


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
    for im, name in zip(cassette(), ('tape', 'reel')):
        save(im, 'img/%s.png' % name)
    save(cartridge(), 'img/cart.png')
    save(grass(), 'img/grass.png')

    house = aframe.paint()
    house = house if isinstance(house, Image.Image) else house.image(aframe.P)
    gable = house.convert('RGB').crop((48, 28, 176, 156))
    save(gable.resize((512, 512), 0), 'play/icon-512.png')
    save(gable.crop((16, 0, 112, 96)).resize((192, 192), 0), 'play/icon-192.png')
    save(gable.crop((19, 0, 109, 90)).resize((180, 180), 0), 'icon.png')
    save(tiny().resize((32, 32), 0), 'favicon.png')

    # the link's picture: the yard, with the title on the sheet
    og = night.crop((180, 20, 780, 335)).resize((1200, 630), 0)
    og.paste(title().resize((256 * 8, 224 * 8), 0).resize((Y.SHEET[0] * 2, Y.SHEET[1] * 2), Image.LANCZOS), ((Y.CX - Y.SHEET[0] // 2 - 180) * 2, (Y.TOP - 20) * 2))
    f = flames().crop((0, 0, FIRE_W, FIRE_H)).resize((FIRE_W * 2, FIRE_H * 2), 0)
    og.paste(f, ((Y.FIRE[0] - 180 - FIRE_W // 2) * 2, (Y.FIRE[1] + 8 - 20 - FIRE_H) * 2), f)
    save(og, 'og.png')
