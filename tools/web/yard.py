"""The website's pictures, painted with the game's own kit: the yard at night with a bedsheet strung between two
trees (the page puts the game on it), the cloth itself, the fire, the pond the page ends at.

    from yard import yard, cloth, rope, pond"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', '..', 'art', 'photos')]
import art_ceremony as AC  # noqa: E402
import art_fire as AF  # noqa: E402
from px import Canvas, bands, conifer, leaves, spread  # noqa: E402
from scene import NIGHT, TUFT, cabin  # noqa: E402

W, H, GY = 960, 336, 190                  # the page centres it: the sheet hangs over the middle
CX = W // 2
SHEET = (264, 198)                        # the game, in the picture's pixels (4:3, as on a television)
TOP = 54                                  # its top edge
EDGE = 9                                  # cloth all round it
HOUSE = 100                               # where scene.cabin's left edge goes: the peak stands clear of the sheet
FIRE = (CX + 214, 288)
TREES = (CX - 158, CX + 158)              # trunks, a rope's length from the cloth
FOOT = GY + 90                            # where they stand


def rgba(c, pal):
    """a Canvas whose first material is nothing"""
    a = np.dstack([np.asarray(c.image({**pal, 'none': ['#000000']})), np.where(c.mat == 0, 0, 255)]).astype(np.uint8)
    return Image.fromarray(a, 'RGBA')


def overlay():
    c = Canvas(W, H, ['none'] + list(NIGHT))
    R = random.Random(77)
    # spruces: over the join on the left, and closing the yard in on both sides
    for x, base, h, half, hi in ((HOUSE + 8, 10, 112, 26, 3), (HOUSE - 28, 6, 84, 20, 4), (HOUSE - 62, 12, 130, 30, 3), (HOUSE - 96, 8, 100, 25, 3),
                                 (752, 6, 92, 21, 4), (790, 11, 128, 29, 3), (836, 7, 100, 24, 4), (880, 14, 142, 33, 3), (934, 9, 112, 27, 3),
                                 (640, 1, 58, 14, 4), (706, 2, 70, 16, 4)):
        conifer(c, R, 'pine', x, GY + base, h, half, hi=hi)
    # the two that hold the sheet: maples, near enough that their crowns leave the picture
    for x, s in ((TREES[0], -1), (TREES[1], 1)):
        foot = FOOT
        for y in range(foot, -1, -1):
            f = (foot - y) / foot
            w = 11 - 4.5 * f + 6 * max(0, 1 - (foot - y) / 8) ** 2
            mid = x + 1.6 * math.sin(f * 5 + s) - s * 2 * f
            for i in range(int(round(mid - w / 2)), int(round(mid + w / 2)) + 1):
                u = (i - mid) / (w / 2) * -s                       # 1 on the side that faces the sheet
                v = 2 + (u > .45) + (u > .8) - (u < -.35)
                if (i * 5 + y // 5 * 7) % 9 < 2 and y % 5:
                    v -= 1                                         # furrows
                c.dot(i, y, 'bark', max(0, min(4, v)))
        for y0, d, ln in ((96, s, 30), (62, s, 40), (40, s, 48)):      # boughs
            for k in range(ln):
                xx, yy = x + d * (3 + k * .86), y0 - k * .62 - 2 * math.sin(k * .18)
                for t in range(3 if k < ln * .4 else 2 if k < ln * .75 else 1):
                    c.dot(int(xx), int(yy) + t, 'bark', 3 - (t > 0))
        for lx, ly, rx, ry, b in ((s * 48, 44, 17, 9, 0), (s * 30, 38, 15, 8, 0), (s * 52, 26, 19, 11, 1), (s * 20, 22, 18, 9, 1), (-s * 3, 4, 13, 6, 1), (s * 6, 6, 20, 9, 2),
                                  (s * 40, 10, 22, 11, 2), (s * 66, 14, 15, 9, 2), (s * 24, 6, 16, 8, 3)):
            leaves(c, R, 'gold', [(x + lx, ly, rx, ry)], base=b, span=3, gap=4.4, hi=5)
    return c


def friend(role, name, v):
    """somebody from the campfire (art_fire.CREW), 32 x 48"""
    k = [n for r, n, _ in AF.GANG if r == role].index(name)
    arm = AF.seat_arm
    AF.seat_arm = lambda *a: None
    pal, pics = AF._friend((AF.CREW[role][v], role))
    AF.seat_arm = arm
    return AF.ix_rgba(pics[k].astype(int), pal)


def put(im, q, x, y, flip=False):
    """feet at x, y"""
    q = q.transpose(Image.FLIP_LEFT_RIGHT) if flip else q
    im.paste(q, (x - q.width // 2, y - q.height), q)


def chair(im, x, y, face):
    """the ceremony's armchair paints on a 256-pixel square: lend it one"""
    box = (x - 128, y - 200, x + 128, y + 56)
    q = im.crop(box)
    AC.armchair(q, 128, 200, face)
    im.paste(q, box[:2])


def dog(n):
    pal, _, _, _, art = AC.DOGS[n]
    rows = art.strip('\n').split('\n')
    q = Image.new('RGBA', (max(map(len, rows)), len(rows)))
    for v, r in enumerate(rows):
        for u, ch in enumerate(r):
            if ch in pal:
                q.putpixel((u, v), AC.rgb(pal[ch]))
    return q.crop(q.getbbox())


def ring(im, fx, fy):
    """the fire's stones (as at the ceremony)"""
    d = ImageDraw.Draw(im)
    d.ellipse([fx - 19, fy - 1, fx + 19, fy + 11], fill=(40, 16, 24))
    d.ellipse([fx - 15, fy + 1, fx + 15, fy + 9], fill=(120, 40, 24))
    d.ellipse([fx - 10, fy + 3, fx + 10, fy + 8], fill=(224, 96, 32))
    for q in sorted(range(12), key=lambda q: math.sin(q * math.pi / 6 + .2)):
        t = q * math.pi / 6 + .2
        px, py = fx + 22 * math.cos(t), fy + 5 + 8 * math.sin(t)
        rx, ry = 4 + (q * 5 % 3) * .5, 3 + (q * 7 % 2) * .6 + (math.sin(t) > .3)
        d.ellipse([px - rx - 1, py - ry - 1, px + rx + 1, py + ry + 1], fill=(28, 16, 32))
        d.ellipse([px - rx, py - ry, px + rx, py + ry], fill=(88, 64, 80))
        d.ellipse([px - rx + 1, py - ry, px + rx - 1, py + ry - 2], fill=(136, 100, 100))
        ix = -1 if math.cos(t) > 0 else 1
        hot = (240, 160, 96) if math.sin(t) < .3 else (184, 120, 104)
        d.line([px + ix * (rx - 2), py - ry + 1, px + ix * (rx - 1), py + 1], fill=hot)
        d.line([px - 1, py - ry, px + 1, py - ry], fill=hot)


def light(im):
    """a pool of warm light round the fire and a pale one off the sheet, in steps whose edges break into streaks"""
    a = np.asarray(im, float)
    Y, X = np.mgrid[0:H, 0:W].astype(float)
    R = random.Random(9)
    streak = np.zeros((H, W))
    for y in range(H):
        x = 0
        while x < W:
            n = R.randrange(5, 22)
            streak[y, x:x + n] = R.uniform(-1, 1)
            x += n
    down = Y > GY + 4
    fx, fy = FIRE
    d = np.where(down, np.hypot(X - fx, (Y - fy) * 2.4) + streak * 11, np.hypot(X - fx, (Y - fy) * .95) + streak * 3)
    warm = np.select([d < 28, d < 52, d < 86, d < 126, d < 170], [4, 3, 2, 1, .5], 0)
    foot = TOP + SHEET[1] + 26
    s = np.where(down, np.maximum(0, np.abs(X - CX) - SHEET[0] / 2) * .9 + np.abs(Y - foot) * 1.15 + streak * 7, 99)
    cool = np.select([s < 16, s < 34, s < 58], [3, 2, 1], 0) * (warm < 3)
    # both die away before the picture's bottom edge, where the page goes on in plain gravel
    low = np.clip((H - 3 - Y + streak * 4) / 34, 0, 1)
    warm, cool = np.minimum(warm, np.ceil(low * 8) / 2), np.minimum(cool, np.ceil(low * 6) / 2) * (low > .1)
    warm = warm * (low > .1)
    lum = (a @ np.array([.3, .59, .11]))[..., None]
    k, q = warm[..., None] / 4, cool[..., None] / 4
    a = a * (1 + k * np.array([.95, .5, .10])) + lum * k * np.array([.35, .14, 0]) + k * np.array([22, 8, 0])
    a = a * (1 + q * np.array([.55, .55, .7])) + q * np.array([12, 13, 24])
    return Image.fromarray(np.clip(np.round(a / 8) * 8, 0, 255).astype(np.uint8))


CLOTH = ['#100c20', '#383858', '#686888', '#a0a0b8', '#d0ccd0', '#f0e8dc', '#fcf8ec']
ROPE = ['#382830', '#987058', '#d8a868']


def sheet(im):
    """a bedsheet on a rope: gathered at the corners, pegged along the top, its hem not quite straight"""
    px = im.load()
    pal = [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in CLOTH]
    rope = [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in ROPE]
    x0, x1 = CX - SHEET[0] // 2 - EDGE, CX + SHEET[0] // 2 + EDGE - 1
    y0, y1 = TOP - EDGE, TOP + SHEET[1] + EDGE - 1
    peg = [x0 + 3 + round(i * (x1 - x0 - 6) / 8) for i in range(9)]

    def sag(x):                                             # between two pegs the hem dips
        for a, b in zip(peg, peg[1:]):
            if a <= x <= b:
                t = (x - a) / (b - a)
                return 2.2 * (1 - (2 * t - 1) ** 2)
        return 0
    # the rope: trunk to trunk, pulled down a little by the cloth
    for x in range(TREES[0] + 3, TREES[1] - 2):
        t = (x - CX) / (TREES[1] - CX)
        y = y0 - 1 - round(5 * max(0, abs(t) - .86) / .14)
        px[x, y] = rope[2 if (x // 2) % 2 else 1]
        px[x, y + 1] = rope[0]
    for x in range(x0, x1 + 1):
        top = y0 + round(sag(x))
        bot = y1 + round(1.6 * math.sin(x * .045) + 1.1 * math.sin(x * .13 + 1))
        for y in range(top, bot + 1):
            u = min(x - x0, x1 - x)
            lv = 5
            fold = math.sin(x * .33 + math.sin(y * .05) * 1.4)      # soft pleats, strongest under the pegs
            lv += (fold > .62) - (fold < -.68)
            if y - top < 5 and any(abs(x - p) == 2 for p in peg):
                lv -= 1
            if u < 2 or bot - y < 2:
                lv -= 1 + (u == 0 or bot == y)
            if bot - y == 3:                                # the stitched hem
                lv -= x % 3 == 0
            px[x, y] = pal[max(2, min(6, lv))]
        px[x, bot + 1] = pal[0]
    for y in range(y0, y1 + 1):
        px[x0 - 1, y] = px[x1 + 1, y] = pal[0]
    for p in peg:                                           # wooden pegs
        for j, (l, r) in enumerate(((2, 1), (2, 1), (2, 1), (0, 0), (2, 1), (2, 1))):
            px[p, y0 - 4 + j], px[p + 1, y0 - 4 + j] = rope[l], rope[r]
    # the bottom corners tied back to the trees
    for s_, xa, tr in ((1, x0, TREES[0] + 5), (-1, x1, TREES[1] - 5)):
        n = abs(tr - xa)
        for k in range(n + 1):
            y = y1 - 3 + round(k * .5)
            px[xa - s_ * k, y] = rope[2 if k // 2 % 2 else 1]
            px[xa - s_ * k, y + 1] = rope[0]


def yard(people=True):
    house = cabin(W - HOUSE, H, GY, 'night', chairs=True, moon=(CX + 232 - HOUSE, 44))
    im = Image.new('RGB', (W, H))
    im.paste(house.crop((262, 0, 262 + HOUSE, H)).transpose(Image.FLIP_LEFT_RIGHT), (0, 0))
    im.paste(house, (HOUSE, 0))
    o = rgba(overlay(), NIGHT)
    im.paste(o, (0, 0), o)
    im = light(im)
    sheet(im)
    if people:
        x, y = CX - 262, 292
        put(im, friend('k', 'cheer', 0), x - 34, y - 18, True)
        chair(im, x, y, 1)
        put(im, friend('l', 'laugh', 1), x, y)
        chair(im, x + 46, y + 14, 1)
        put(im, friend('l', 'laugh', 2), x + 46, y + 14)
        put(im, dog(0), x + 86, y + 18)
        fx, fy = FIRE
        AC.bench(ImageDraw.Draw(im), fx - 60, fx - 34, fy - 12, fx - 34)
        put(im, friend('g', 'sing', 0), fx - 46, fy - 3)
        chair(im, fx + 48, fy + 6, -1)
        put(im, friend('l', 'laugh', 0), fx + 48, fy + 6, True)
        put(im, dog(1), fx - 64, fy + 30, True)
        ring(im, fx, fy)
    return im


WATER = ['#080c20', '#0c142c', '#101c40', '#182854', '#24406c', '#4870a0', '#a0b8c8', '#f8f8c0']
MOON = 354                                # over the left pond, clear of the chairs on a phone


def pond(w=960, h=220):
    """where the page ends: both ponds from the lawn, late. The top rows are the night the page above is painted in"""
    pal = {**NIGHT, 'water': WATER}
    c = Canvas(w, h, pal)
    R = random.Random(5)
    gy = 82
    bands(c, R, 'sky', 0, gy, [1, 1, 2, 3, 4])
    c.fill(c.rect(0, 0, w - 1, 9), 'sky', 1)
    for _ in range(70):
        x, y = R.randrange(w), 6 + int(R.random() ** 1.3 * 46)
        c.dot(x, y, *R.choice([('sky', 6), ('sky', 6), ('sky', 5), ('glass', 4)]))
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    c.fill((np.hypot(xx - MOON, yy - 22) < 9.4) & ~(np.hypot(xx - MOON + 5, yy - 19) < 8.6), 'glass', 4)
    # the wooded ridge, then the bush: leaf masses with spruces standing out of them
    x = np.arange(w)
    ridge = gy - 20 - 7 * np.sin(x * .011 + 1) - 3 * np.sin(x * .037)
    for i in range(w):
        c.fill(c.rect(i, int(ridge[i]), i, gy + 2), 'far', 0)
        if (i * 7) % 5 < 2:
            c.dot(i, int(ridge[i]) - 1, 'far', 0)
    for row, (n, top, lift) in enumerate(((40, 17, 0), (34, 8, 1))):
        lob = [(int((k + R.random() * .8) * w / n), gy - top + R.randrange(-4, 5), R.randrange(13, 21), R.randrange(9, 13)) for k in range(-1, n + 1)]
        for lx, ly, rx, ry in lob:
            c.fill(c.rect(int(lx - rx), int(ly), int(lx + rx), gy + 3), 'mid', row)
        for lb in lob:
            leaves(c, R, 'mid', [lb], base=1 + lift, span=2, gap=5.2, small=True, hi=3)
        for k in range(26 if row else 34):
            x0 = int((k + R.random()) * w / (26 if row else 34))
            far = abs(x0 / w - .5) * 2
            tall = 24 + 26 * far ** 1.4 + R.randrange(-5, 12) + row * 6
            conifer(c, R, 'pine', x0, gy + row * 3 + R.randrange(2), int(tall), int(tall * .25), hi=2 + row)
    # the lawn
    edge = gy + 2 + 1.5 * np.sin(x * .07) + 1.2 * np.sin(x * .19)
    for i in range(w):
        c.fill(c.rect(i, int(edge[i]), i, h - 1), 'grass', 2)
        c.fill(c.rect(i, int(edge[i]), i, int(edge[i]) + 2), 'grass', 1)
    # the ponds: sky at the near side, the bush upside down along the far bank
    shore = np.zeros((h, w), bool)
    wet = np.zeros((h, w), bool)
    for cx, rx, cy, ry in ((w * .262, w * .2, 128, 31), (w * .748, w * .185, 125, 28)):
        t = np.arctan2((yy - cy) / ry, (xx - cx) / rx)
        d = np.hypot((xx - cx) / rx, (yy - cy) / ry) / (1 + .035 * np.sin(t * 3 + cx) + .02 * np.sin(t * 7 + 1) + .008 * np.sin(t * 19))
        w2 = Canvas(w, h, pal)
        bands(w2, R, 'water', int(cy - ry), int(cy + ry), [1, 2, 2, 3, 3, 4])
        k = d < 1
        c.fill((d < 1.05) & ~k, 'grass', 3)
        c.fill((d < 1.028) & ~k, 'gravel', 2)
        c.fill((d < 1.028) & ~k & (yy < cy), 'gravel', 1)
        c.mat[k], c.lev[k] = c.m('water'), w2.lev[k]
        wet |= k
        shore |= (d >= 1.0) & (d < 1.06)
        for i in range(int(cx - rx), int(cx + rx)):                         # reflections: long under a tall tree, broken into dashes
            col = np.where(k[:, i])[0]
            if not len(col):
                continue
            ln = 7 + 5 * math.sin(i * .21) + 4 * math.sin(i * .083 + 2) + (i * 13 % 7) * .6
            for y in range(col[0], min(col[-1], col[0] + int(max(3, ln)))):
                if (y - col[0]) < ln * .5 or (y + i // 5) % 3:
                    c.dot(i, y, 'water', 0)
        for _ in range(170):                                                # ripples, longer as they come nearer
            v = R.uniform(-.75, 1)
            y0 = int(cy + v * ry)
            ln = int(R.randrange(4, 11) * (1.3 + v))
            x0 = int(cx + R.uniform(-1, 1) * rx)
            up = R.random() < .55
            for q in range(ln):
                if 0 <= x0 + q < w and k[y0, x0 + q]:
                    c.dot(x0 + q, y0, 'water', min(5, max(1, w2.lev[y0, x0 + q] + (1 if up else -1) + (v > .5 and up and 2 < q < ln - 3))))
        for _ in range(26):                                                 # reeds in clumps at the edge
            a = R.uniform(-.5, 3.6)
            x0, y0 = cx + math.cos(a) * rx * 1.01, cy + math.sin(a) * ry * 1.01
            for q in range(R.randrange(3, 8)):
                rxx, hh = int(x0 + R.uniform(-6, 6)), R.randrange(4, 10)
                for z in range(hh):
                    c.dot(rxx + (z > hh * .6) * R.choice([0, 0, 1]), int(y0) + 1 - z, 'grass', 4 if z > hh * .5 else 3 if q % 2 else 2)
                if q % 3 == 0:
                    c.dot(rxx, int(y0) - hh, 'bark', 3)
                    c.dot(rxx, int(y0) - hh - 1, 'bark', 3)
    # the moon on the water: a column of short bright dashes, breaking up as it comes nearer
    for y in range(103, 157):
        v = (y - 103) / 54
        if R.random() < .82:
            for _ in range(1 + (R.random() < v * .9)):
                x0 = MOON + R.gauss(0, .7 + 4.2 * v)
                ln = R.randrange(2, 5 + int(5 * v))
                for q in range(ln):
                    xi = int(x0 - ln / 2 + q)
                    if wet[y, xi]:
                        c.dot(xi, y, 'water', 7 if .15 < (q + .5) / ln < .85 and R.random() < .9 - .35 * v else 6)
    # grass: tufts, bigger as it comes nearer, and none in the water
    for px, py in spread(R, lambda a, b: not (wet | shore)[int(min(h - 1, b)), int(min(w - 1, a))], (0, gy + 3, w, h), 7, 3600):
        near = (py - gy) / (h - gy)
        c.stamp(R.choice(TUFT[1:]) if near > .3 else TUFT[3], int(px), int(py) - 3, 'grass', R.choice([-1, 0, 0, 1]), 1, 4)
    m = c.image(pal).convert('RGB')
    d = ImageDraw.Draw(m)
    # the dock
    x0, y0 = int(w * .458), 131
    plank = [(132, 100, 96), (104, 76, 84), (120, 90, 92), (92, 66, 78)]
    for q in range(-58, 0):
        for n in range(8):
            m.putpixel((x0 + q + n, y0 + n), plank[(q // 6) % 4] if (q % 6) else (48, 32, 52))
    d.line([x0 - 58, y0 - 1, x0 - 1, y0 - 1], fill=(160, 128, 112))
    d.rectangle([x0 - 50, y0 + 8, x0 + 6, y0 + 9], fill=(28, 18, 38))
    for q in (x0 - 49, x0 - 24):
        d.rectangle([q, y0 + 10, q + 2, y0 + 15], fill=(44, 30, 50))
        d.line([q - 2, y0 + 16, q + 4, y0 + 16], fill=(16, 28, 64))
    red, AC.RED = AC.RED, ['#080818', '#0c2838', '#144850', '#207070', '#409890']
    for cx in (int(w * .506), int(w * .551)):
        d.ellipse([cx - 22, 170, cx + 20, 176], fill=(12, 26, 38))
        box = (cx - 128, 0, cx + 128, h)
        q = Image.new('RGB', (256, 256))
        q.paste(m.crop(box), (0, 0))
        AC.armchair(q, 128, 174, -1)
        m.paste(q.crop((0, 0, 256, h)), box[:2])
        d = ImageDraw.Draw(m)
    AC.RED = red
    for n, cx, y, dim in ((0, .588, 178, (.62, .62, .85)), (1, .466, 180, (.6, .58, .72))):     # moonlit
        a = np.asarray(dog(n), float).copy()
        a[..., :3] = np.round(a[..., :3] * np.array(dim) / 8) * 8
        put(m, Image.fromarray(a.astype(np.uint8), 'RGBA'), int(w * cx), y, True)
    return m
