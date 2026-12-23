"""GO FLY A KITE: the whole landscape, hills to raft, on one layer that never
comes apart (BG1); behind it nothing but a very tall sky: bands with broken
edges, clouds, two decks, the moon at the top (BG2, 1024 px, rows streamed by
ev_kite.s); kites, pilot frames, geese, the plane and its banner, the friend in
the tube (sprites).

Drawn after the photos (gazebo, cedars, dogwood, the honeycomb raft), then
exaggerated: the trees glow, the spruce has a mouth, the moon has opinions. Everything big is LZ-packed (lz() here, unlz in
ev_kite.s) so the event's three ROM banks hold it. Screen y of the sky at the
bottom of the climb = map y - SKY_H + 224."""
import copy
import math
import os
import re
import random
import struct
import numpy as np
from PIL import Image, ImageDraw
from snes import (TileSet, map_bytes, raw_map_bytes, pal_bytes, hexrgb, snap, out, preview,
                  tile_bytes, bgr555, BUILD)
from paint import fit_tiles, reduce_tiles, convert, render
from px import Canvas, leaves, conifer, bands
from sprites import Sheet
import cast as C
import headkit as HK

SKY_H = 832
BANK_Y = 166            # the far bank's waterline on screen
WATER_Y = 194           # the pond's surface under the kite (altitude 0)

SKY = [(0, '#080818'), (80, '#101040'), (170, '#202878'), (260, '#2c48a8'), (350, '#2468c8'), (440, '#2c80dc'), (540, '#4490e0'),
       (640, '#5ca4ec'), (720, '#7cbcf4'), (780, '#a4d4f8'), (812, '#c4e4fc'), (832, '#f0f0d8')]


# the storm's: heavy over the cloud bank, a lid right under it, and what light there is comes in low, grey-green
SKY_S = [(0, '#080818'), (80, '#101040'), (170, '#181848'), (260, '#202050'), (350, '#282858'), (440, '#303058'), (512, '#383858'), (586, '#303048'),
         (600, '#404460'), (620, '#586074'), (650, '#64707c'), (690, '#748480'), (740, '#98a890'), (790, '#b8c098'), (832, '#d0d0a0')]
# and what it leaves behind: the sun comes in low on all of it, and the dark is still there to hang a rainbow on
SKY_A = [(0, '#080818'), (80, '#101040'), (170, '#202060'), (350, '#304088'), (512, '#405090'), (600, '#48609c'), (640, '#5478a8'), (690, '#7498b0'),
         (725, '#a8b8b0'), (750, '#d8cca8'), (790, '#f0d8a0'), (832, '#f8e8b8')]


def sky_at(y, sky=SKY):
    for (a, ca), (b, cb) in zip(sky, sky[1:]):
        if a <= y <= b:
            t = (y - a) / (b - a)
            p, q = hexrgb(ca), hexrgb(cb)
            return tuple(p[k] + (q[k] - p[k]) * t for k in range(3))
    return hexrgb(sky[-1][1])


# ------------------------------------------------------------------ packing
def lz(data):
    """t < $80: t+1 literals; t >= $80: copy (t & $7F)+4 bytes from the word
    that follows (distance back - 1). Ends when the caller has enough."""
    data = bytes(data)
    n, i, lit = len(data), 0, bytearray()
    out_ = bytearray()
    heads = {}

    def flush():
        while lit:
            k = min(128, len(lit))
            out_.append(k - 1)
            out_.extend(lit[:k])
            del lit[:k]

    def note(p):
        if p + 4 <= n:
            heads.setdefault(data[p:p + 4], []).append(p)

    def longest(p):
        best, bp = 0, 0
        for q in reversed(heads.get(data[p:p + 4], ())[-96:]):
            m = 4
            while m < 131 and p + m < n and data[q + m] == data[p + m]:
                m += 1
            if m > best:
                best, bp = m, q
                if m == 131:
                    break
        return best, bp
    while i < n:
        m, q = longest(i)
        if m >= 4 and i + 1 < n:
            m2, _ = longest(i + 1)
            if m2 > m + 1:
                m = 0
        if m >= 4:
            flush()
            out_.append(0x80 | (m - 4))
            d = i - q - 1
            out_.extend((d & 0xFF, d >> 8))
            for k in range(m):
                note(i + k)
            i += m
        else:
            lit.append(data[i])
            note(i)
            i += 1
    flush()
    return bytes(out_)


def unlz(b, n):
    o, i = bytearray(), 0
    while len(o) < n:
        t = b[i]
        i += 1
        if t < 0x80:
            o += b[i:i + t + 1]
            i += t + 1
        else:
            d = (b[i] | b[i + 1] << 8) + 1
            i += 2
            for _ in range((t & 0x7F) + 4):
                o.append(o[-d])
    return bytes(o)


def pack(name, data):
    z = lz(data)
    assert unlz(z, len(data)) == bytes(data), name
    out(name, z)
    return len(z)


# ------------------------------------------------------------------ scenery
# Painted with px.py in materials and light levels: one sun from the upper left,
# cool shadows, warm lights. Everything that stands casts a shadow.
G = ['#142c48', '#1c5054', '#2a7450', '#4c9c44', '#84bc3c', '#bce04c', '#f4f498']           # the monster's greens
DAY = {
    'clear': ['#000000'],
    'hillw': ['#5c5c4c', '#74744c', '#909054', '#b0ac64'],                  # the hillside in bud, and what is out already
    'maple': ['#3c6c4c', '#548c4c', '#7cac50', '#a8cc5c', '#c8e480'],
    'far': ['#24583c', '#4c7c44', '#548c4c'],
    'ced': ['#182c2c', '#2c4028', '#505c20', '#808424', '#b4ac34', '#dcd05c'],     # white cedar, gold where the sun is on it
    'spr': ['#142c3c', '#1c4040', '#24583c', '#4c7c44', '#84a04c'],
    'gz': ['#2c2030', '#583438', '#8c5038', '#b87c48', '#dcac6c', '#f4dca0'],
    'rail': ['#583438', '#8c8484', '#c4b8a4', '#ecdcbc', '#fcf4d8'],
    'dry': ['#583438', '#8c5038', '#b87c48', '#dcac6c', '#f4dca0'],
    'roots': [G[0], G[1], G[2]],                                # (the same bank, in the monster's shade)
    'gr': ['#1c4438', '#28543c', '#488428', '#6cac30', '#9cd044', '#d0ec74'],
    'gold': ['#b87c48', '#f0c020', '#fce868'],
    'chair': ['#583438', '#d03038', '#d03038'],
    'cap': ['#8c8484', '#fcf4d8', '#fcf4d8'],
    'tan': ['#6c5448', '#a08468', '#c8a884', '#e4caa0', '#f8e8c8'],
    'alu': ['#3c4c68', '#7c90a8', '#b4c4d0', '#dce8ec', '#fcfcf4'],
    'mon': [G[0], G[1], G[2], G[3], G[4], G[5]],
    'red': ['#84203c', '#84203c', '#e4586c', '#f8a0a0'],
    'water': ['#143c68', '#18547c', '#207494', '#3498ac', '#60bcc0', '#a8e4dc'],
    'ink': ['#141c34'],
    'white': ['#a8e4dc', '#fcfcf0', '#fcfcf0'],
    'mouth': ['#3c1028', '#84203c', '#84203c'],
    'tongue': ['#84203c', '#e4586c', '#f8a0a0'],
    # and from the air
    'glow': ['#a4d0f0', '#bce0f4', '#dcecec', '#f4f0d0'],
    'ridge': ['#88b0c4', '#7ca4ac', '#6c988c'],
    'field': ['#5c8c4c', '#78a848', '#98c050', '#b8d468', '#d8e488'],
    'crop': ['#a88c5c', '#ccb474', '#dcc488'],
    'hedge': ['#3c6448', '#54804c'],
    'lake': ['#103454', '#185078', '#2474a4', '#3c9cc8', '#74c4e0', '#c0ecf4'],
    'deep': ['#1c4040', '#2c5c4c', '#4c7c4c'],
    'road': ['#8c7c68', '#b8a88c', '#dcd0b4'],
    'slate': ['#2c3448', '#485470'],
    'pane': ['#38203c'],                                        # every window there is; they light up as it gets dark
}


# The storm: every one of those colours again, picked by eye. Slate and grey-green under a violet-grey lid; nothing goes
# down to black, nothing on the ground is as bright or as strong as a kite.
STORM = {
    'hillw': ['#444a50', '#565c58', '#6a6e60', '#828470'],
    'maple': ['#3a5050', '#486254', '#5e785c', '#7c9068', '#98a67c'],
    'far': ['#2c4648', '#46604e', '#486254'],
    'ced': ['#20283a', '#2c383e', '#424e46', '#5c684c', '#808858', '#a0a470'],
    'spr': ['#1c263c', '#223444', '#2c4648', '#46604e', '#70805c'],
    'gz': ['#242034', '#3e3044', '#5c4450', '#7c6460', '#9c887c', '#bcb0a0'],
    'rail': ['#3e3044', '#64647c', '#8c8c98', '#a4a4ac', '#b4b4bc'],
    'gr': ['#243844', '#28404a', '#3c5c4c', '#527654', '#74965e', '#a0b67c'],
    'gold': ['#7c6460', '#b89848', '#c8ac64'],
    'chair': ['#3e3044', '#90405a', '#90405a'],
    'tan': ['#504a58', '#685e68', '#887c80', '#a49a98', '#c4beb8'],
    'alu': ['#343e58', '#5c6880', '#8490a4', '#a8b4c0', '#ccd4d8'],
    'mon': ['#1c2840', '#24404c', '#2f5850', '#4a7454', '#7a9860', '#a8bc78'],
    'water': ['#1c2c48', '#243c58', '#30506a', '#486a7c', '#6c8c94', '#a0b8b8'],
    'ink': ['#1c2038'],
    'white': ['#a0b8b8', '#d4dcdc', '#d4dcdc'],
    'mouth': ['#301430', '#702040', '#702040'],
    'tongue': ['#702040', '#b04c68', '#c87c8c'],
    'glow': ['#6c6c8c', '#8c84a0', '#b89c9c', '#e0bc90'],       # a slit of clear evening along the edge of it all
    'ridge': ['#5c6480', '#545c74', '#4c566c'],
    'field': ['#40544e', '#506454', '#64785a', '#7c8c64', '#949c78'],
    'crop': ['#6c6464', '#847c6c', '#948c78'],
    'hedge': ['#304448', '#40544e'],
    'lake': ['#1c2c48', '#283f5a', '#3c566e', '#587488', '#8098a4', '#b0c4c8'],
    'deep': ['#223444', '#304a4c', '#485f54'],
    'road': ['#5c5868', '#807c84', '#a09c9c'],
    'slate': ['#282c40', '#3c4058'],
    'pane': ['#f0b058'],                                        # somebody has gone in and put the lights on
}


def rgba(a, alpha):
    return Image.fromarray(np.dstack([np.clip(a, 0, 255), alpha * 255.]).astype(np.uint8), 'RGBA')


def canvas(w, h):
    return Canvas(w, h, DAY)


def cut(c):
    """the canvas as RGBA: 'clear' is transparent"""
    return rgba(np.asarray(c.image(DAY)).astype(float), c.mat != 0)


def mark(c, rows, x, y, key, flip=False):
    """a hand-drawn stamp: key maps a character to (material, level)"""
    for j, r in enumerate(rows):
        for i, ch in enumerate(r[::-1] if flip else r):
            if ch in key:
                c.dot(x + i, y + j, *key[ch])


# ---- the near shore, after the photos: the gazebo on its tongue of lawn, a wall of cedars with the sun on it,
# spruces behind, the hill in bud, last year's reeds along the cut
CROWN = [['..33..', '.3322.', '332221', '322211', '.2111.', '..11..'], ['.333..', '33222.', '322221', '.22111', '..11..'],
         ['..3.', '.332', '3221', '2211', '.11.']]
SPRAY = [['..4..', '.44..', '.432.', '4332.', '.321.', '.21..'], ['.4..', '443.', '4332', '.322', '.21.', '.1..'], ['..4.', '.43.', '4432', '.321', '..1.'],
         ['.4...', '.43..', '4432.', '.4321', '.321.', '..1..']]
SPRIG = [['.4.', '432', '321', '.1.'], ['4..', '43.', '.32', '.1.'], ['.4', '43', '32', '1.']]


def hillside(c, R, land, ridge):
    """crowns heaped on crowns, olive and brown, with the odd maple already out"""
    c.fill(land, 'hillw', 0)
    y, pts = 80, []
    while y < 150:
        x = -4 + R.uniform(0, 6)
        while x < 260:
            pts.append((x, y + R.uniform(-1.6, 1.6)))
            x += R.uniform(4.6, 7.4)
        y += 3.6
    for x, y in pts:
        X = int(np.clip(x, 0, 255))
        if y < ridge[X] - 1 or y > 164:
            continue
        s, r, up = R.choice(CROWN), R.random(), y - ridge[X]
        n, off = 'hillw', 0
        if r < .16 or up < 5 and r < .55:
            n, off = 'maple', R.choice((0, 0, 1))
        elif r < .40:
            off = -1
        c.stamp(s, int(x - len(s[0]) / 2), int(y - len(s) / 2), n, off, 0, 4 if n == 'maple' else 3)
    for i in range(26):                                         # birches
        x = R.randrange(256)
        y = int(ridge[x] + R.uniform(8, 34))
        for k in range(R.randrange(3, 6)):
            if land[min(255, y + k), x]:
                c.dot(x, y + k, 'hillw', 3 if i % 3 == 0 else 0)


def thicket(c, m, w, h, n, r, seed):
    """a dark understorey: soft blobs on a small repeat"""
    q = np.random.default_rng(seed)
    t = np.zeros((h, w), int)
    Y, X = np.mgrid[0:h, 0:w]

    def spot(x, y, rx, ry, k):
        dx, dy = (X + .5 - x + w / 2) % w - w / 2, (Y + .5 - y + h / 2) % h - h / 2
        t[(dx / rx) ** 2 + (dy / ry) ** 2 <= 1] = k
    for _ in range(n):
        x, y, a = q.uniform(0, w), q.uniform(0, h), q.uniform(*r)
        spot(x, y, a, a * .72, 1)
        spot(x - a * .25, y - a * .22, a * .62, a * .42, 2)
    yy, xx = np.mgrid[0:c.h, 0:c.w]
    k = t[yy % h, xx % w]
    for i in range(3):
        c.fill(m & (k == i), 'spr', max(0, i - 1))


def cedar(c, R, x, base, h, w, seed=0):
    """A white cedar: a flame, fat low down, of upswept sprays in heaps; gold on the sun's side, near black in its folds"""
    def half(y):
        T = (y - (base - h)) / h
        return w / 2 * (min(1, max(0, T / .68)) ** .7 if T < .68 else 1 - (T - .68) * .5) * (1 + .10 * math.sin(y * .8 + seed) + .07 * math.sin(y * 1.9 + seed * 2))
    for y in range(int(base - h) + 2, int(base)):
        q = half(y + .5) * .93
        a, b = int(round(x - q)), int(round(x + q))
        c.fill(c.rect(a, y, b, y), 'ced', 1)
        c.fill(c.rect(int(x + q * .25), y, b, y), 'ced', 0)
    slim = w < 15
    g = 2.7 if slim else 3.4
    pts, y, ph = [], base - h + 1, R.uniform(0, 6)
    while y < base - 1:
        q = half(y)
        n = max(1, int(round(2 * q / g)))
        for i in range(n):
            u = ((i + .5) / n * 2 - 1) if n > 1 else 0
            pts.append((x + u * q + R.uniform(-.8, .8), y + abs(u) * 3.0 + R.uniform(-1, 1), u))
        y += g * .92
    pts.sort(key=lambda p: -abs(p[2]) * 2 + R.random() * .8)
    for px_, py, u in pts:
        T = (py - (base - h)) / h
        heap = .42 * math.sin(py * .42 + u * 2.2 + ph) + .22 * math.sin(py * .23 + px_ * .5 + ph * 2)
        light = -u * .95 + (.36 - T) * .55 + heap + R.uniform(-.14, .14)
        s = R.choice(SPRIG if slim or T < .12 else SPRAY)
        c.stamp(s, int(round(px_ - len(s[0]) / 2)), int(round(py - len(s) / 2)), 'ced', -3 + int(np.clip(round(1.9 + light * 1.7), 0, 4)), 0, 5, flip=u > .25)


WHO = ['..bBBb..', '.BBBbbb.', '.kkkkkkk', '..ssssk.', '..sssS..', '.RRrRR..', 'RRRrrRRs', 'RRRrrRss', 'RRRrr.yS', 'RRRrr.yy']


def gazebo(c, x, y):
    """56 wide, 50 tall: a hipped roof of cedar shingle on brown posts, a pale railing, chairs in the shade, one early customer"""
    c.fill(c.rect(x + 6, y + 19, x + 50, y + 46), 'gz', 0)
    c.fill(c.rect(x + 8, y + 30, x + 48, y + 30), 'gz', 2)                          # the far rail
    for bx in range(10, 48, 3):
        c.fill(c.rect(x + bx, y + 31, x + bx, y + 45), 'gz', 1)
    c.fill(c.rect(x + 8, y + 22, x + 48, y + 29), 'gr', 0)                          # the wood seen through it
    for bx, h in ((11, 3), (16, 5), (22, 2), (29, 5), (34, 3), (41, 4), (45, 2)):
        c.fill(c.rect(x + bx, y + 29 - h, x + bx + 3, y + 29), 'gr', 1)
    mark(c, WHO, x + 25, y + 25, {'B': ('cap', 1), 'b': ('cap', 2), 'k': ('cap', 0), 's': ('gz', 4), 'S': ('gz', 3), 'R': ('gz', 3), 'r': ('gz', 2), 'y': ('gz', 5)})
    mark(c, ['.rr..rr', 'rrr..rr', 'rRr..rr', 'rRr..rr', 'rRrrrrr', 'rRRRRRR', 'r.....r'], x + 9, y + 29, {'r': ('chair', 1), 'R': ('chair', 0)})
    mark(c, ['tt..tt.', 'tt..ttt', 'tt..tTt', 'tttttTt', 'TTTTTTt', 't.....t'], x + 39, y + 30, {'t': ('gr', 3), 'T': ('gr', 1)})
    for bx in (4, 17, 36, 49):
        for i, l in enumerate((4, 3, 1)):
            c.fill(c.rect(x + bx + i, y + 19, x + bx + i, y + 47), 'gz', l)
    c.shade(c.rect(x + 3, y + 19, x + 52, y + 23), -2, ('gz',))
    c.shade(c.rect(x + 6, y + 19, x + 50, y + 24), -1, ('gr',))
    c.fill(c.rect(x + 4, y + 35, x + 51, y + 35), 'rail', 4)
    c.fill(c.rect(x + 4, y + 36, x + 51, y + 36), 'rail', 1)
    for bx in range(7, 49, 2):
        if bx not in (17, 18, 19, 36, 37, 38):
            c.fill(c.rect(x + bx, y + 37, x + bx, y + 45), 'rail', 4 if bx < 34 else 2)
    c.fill(c.rect(x + 4, y + 45, x + 51, y + 45), 'rail', 2)
    for bx in (4, 17, 36, 49):
        c.fill(c.rect(x + bx, y + 34, x + bx + 1, y + 46), 'gz', 4)
    c.fill(c.rect(x + 3, y + 46, x + 52, y + 46), 'gz', 4)
    c.fill(c.rect(x + 3, y + 47, x + 52, y + 48), 'gz', 2)
    c.fill(c.rect(x + 4, y + 49, x + 53, y + 49), 'gz', 0)
    # roof: three faces, courses of shingles that get deeper toward the eave
    cx, top, rows = x + 28, y + 1, [0, 2, 4, 7, 10, 13, 17]
    for j in range(18):
        half = 1 + j * 28 / 17.
        a, b = int(round(cx - half)), int(round(cx + half - 1))
        r1, r2 = cx - half * .30, cx + half * .40
        k = sum(j >= q for q in rows)
        for xx in range(a, b + 1):
            l = 4 if xx < r1 else 3 if xx < r2 else 2
            if j + 1 in rows or j not in rows and (xx * 2 + k * 5) % 9 == 0:
                l -= 1
            c.dot(xx, top + j, 'gz', l)
        c.dot(a - 1, top + j, 'gz', 0)
        c.dot(b + 1, top + j, 'gz', 0)
        c.dot(int(r1), top + j, 'gz', 5 if j % 3 else 4)
    c.fill(c.rect(x - 1, y + 19, x + 57, y + 19), 'gz', 0)
    c.fill(c.rect(x, y + 18, x + 24, y + 18), 'gz', 5)
    c.fill(c.rect(x + 25, y + 18, x + 56, y + 18), 'gz', 3)
    c.fill(c.rect(cx - 1, y - 2, cx, y), 'gz', 2)
    c.dot(cx - 1, y - 2, 'gz', 4)


EYE = ['kkkk............', 'kLLLkkkk........', '.kLLLLLLkkk.....', '.kllllLLLLLkk...', '..kkkkllllllLkk.', '..kwwwkkkklllllk',
       '..kwwwwwwwkkkkkk', '..kwwwwwwwwwwwgk', '..kwwwwwwwwwwwgk', '...kwwwwwwwwwgk.', '...kwwwwwwwwwgk.', '....kgwwwwwggk..',
       '.....kkkkkkkk...']
MAW = ['kk..........................................kk',
       'kLkk......................................kkLk',
       '.kwwkkkk..............................kkkkwwk.',
       '.kWwwkWwwkkkkkkk..........kkkkkkkkWwwwkWwwkx..',
       '..kWwkWwwwkWwwwwkkkkkkkkkkWwwwwkWwwwwwkWwkx...',
       '..kxwkxWwwkWwwwwkWwwwwkWwwwwwwkxWwwwwkxwkx....',
       '...kxkxxwgkxWwwgkxWwwgkxWwwwgkxxWwwgkxxkxx....',
       '...krxxxxxxxwgkxxxxwgkxxxwwgkxxxxwgkxxxxk.....',
       '....krxxxxxxxkxxxxxxkxxxxxgkxxxxxxkxxxrk......',
       '....krrxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxrrk......',
       '.....krrrrxxxxxxxxxxxxxxxxxxxxxxxxrrrrk.......',
       '.....krrrrrrrrxxxxxTTTTxxxxxxrrrrrrrrrk.......',
       '......kRrrrrrrTTTTtttttttTTTrrrrrrrrRk........',
       '......kRRrrrTTttttttttttttttttTrrrrRRk........',
       '.......kRRTTtttttttttqtttttttttttrRRk.........',
       '.......kwRttttttttttqqtttttttttttRwk..........',
       '........kwwtttttttttqtttttttttttwWk...........',
       '.........kkwwttttttttttttttttwwWkk............',
       '...........kkkwwwttttttttwwWkkkk..............',
       '..............kkkkkkkkkkkkkk..................']


def spruce(c, R, x, base, maw=True):
    """The kite-eating tree: 98 tall, boughs like the others but fatter, and a face"""
    for y in range(base - 86, base - 4):                        # a body behind the boughs
        h = 3 + (y - base + 86) * .40 + 2 * ((y * 5) % 7 > 3)
        c.fill(c.rect(int(x - h), y, int(x + h), y), 'mon', 1)
        c.fill(c.rect(int(x + h * .3), y, int(x + h), y), 'mon', 0)
    conifer(c, R, 'mon', x, base, 98, 39, lo=0, hi=5, lift=0)
    for dy, rx, ry in ((13, 33, 7), (29, 27, 9), (46, 22, 9), (62, 15, 8), (76, 9, 7)):     # skirts of needles
        leaves(c, R, 'mon', [(x, base - dy, rx, ry)], sun=(-.75, -.55), base=1, span=3, gap=4.2, hi=4)
        for i in range(-rx, rx + 1):                            # each hangs a ragged dark hem over the next
            n = (0, 2, 3, 1, 0, 2, 1)[(i + dy) % 7]
            yy = int(base - dy + ry * (1 - (i / rx) ** 2) ** .5 * .8 + abs(i) * .22)
            c.fill(c.rect(x + i, yy, x + i, yy + n), 'mon', 1 if i < rx * .3 else 0)
    f = {'k': ('mon', 0), 'L': ('mon', 4), 'l': ('mon', 2), 'W': ('white', 2), 'w': ('white', 2), 'g': ('white', 0),
         'x': ('mouth', 0), 'r': ('mouth', 1), 'R': ('mouth', 2), 't': ('tongue', 1), 'T': ('tongue', 2), 'q': ('tongue', 0)}
    mark(c, EYE, x - 23, base - 60, f)
    mark(c, EYE, x + 7, base - 60, f, flip=True)
    if maw:
        mark(c, MAW, x - 23, base - 40, f)

SHIMMER = ['#c8f4ec', '#6cc4cc', '#3090ac']     # BG1 palette entries 13-15, rotated by water_tick


SHIMMER_S = ['#b0c8c8', '#64848c', '#3c5c70']


def pond(c, R, trees, phase):
    """BG1's water from BANK_Y down. The wood hangs upside down in it, cut into
    dashes that slide further apart the nearer they come."""
    H = 256 - BANK_Y
    ta = np.asarray(trees).astype(int)
    hgt = [int((ta[:, x, 3] > 0).argmax()) for x in range(256)]
    bands(c, R, 'water', BANK_Y, 256, [4, 3, 3, 2, 2, 1, 1, 0])
    slide = np.zeros(H, int)
    y = 0
    while y < H:
        n = 1 + y // 12
        slide[y:y + n] = R.choice((-1, 1)) * (R.randrange(0, 2) + y // 6)
        y += n
    for y in range(3, H):
        x = 0
        while x < 256:                                          # greener by the bank, in runs that thin out
            green = R.random() < (30 - y) / 20.
            n = R.randrange(6, 22)
            mid = (x + n // 2 + slide[y]) % 256
            lum = ta[min(143, max(hgt[mid], 117 - int(y / .56))), mid, 1]
            for x in range(x, min(256, x + n)):
                sx = (x + slide[y]) % 256
                if y < (118 - hgt[sx]) * .56:
                    if green:
                        c.dot(x, BANK_Y + y, 'mon', 3 if lum > 170 and y < 24 else 2)
                    else:
                        c.dot(x, BANK_Y + y, 'water', 1 if lum < 150 else 2)
            x += 1
    # dashes that stitch the bands and the reflections together
    for y, l, n, lo, hi in ((4, 5, 7, 8, 26), (7, 4, 7, 8, 24), (13, 3, 9, 10, 30), (17, 2, 8, 10, 34), (21, 3, 6, 12, 26), (24, 1, 9, 12, 30),
                            (27, 2, 8, 12, 34), (33, 1, 8, 16, 40), (38, 2, 6, 14, 36), (43, 0, 7, 16, 44), (50, 1, 6, 16, 40)):
        for _ in range(n):
            x, w = R.randrange(-10, 256), R.randrange(lo, hi)
            c.fill(c.rect(x, BANK_Y + y, min(255, x + w), BANK_Y + y), 'water', l)
    for y in range(5, H - 2, 3):                                # ripples that catch the sky: long lenses
        for k in range(3 if y < 30 else 2):
            if R.random() < .3:
                continue
            x, w = R.randrange(-8, 250), int(R.randrange(8, 15) * (1 + y / 24))
            for i in range(w + 1):
                if 0 <= x + i < 256:
                    q = 1 + (i * 3 // (w + 1) + y // 3) % 3
                    phase[BANK_Y + y, x + i] = q
                    if y > 24 and w * .2 < i < w * .75:
                        phase[BANK_Y + y + 1, x + i] = q

RAFT = (14, 104, 192, 206)      # x0, x1, back edge y, front edge y


def raft(c, R):
    """The swim raft as it is: tan honeycomb panels on an aluminium truss with dark triangles in it, a pair of ladder hoops"""
    x0, x1, y0, y1 = RAFT
    for y, a, b in ((14, -2, 12), (15, 2, 16), (16, 9, 8), (17, 18, 18), (18, 34, 4)):     # its shadow
        c.fill(c.rect(x0 + a, y1 + y, x1 + b, y1 + y), 'water', 0)
    edge = lambda y: int(round(9 * (1 - (y - y0) / (y1 - y0))))
    for y in range(y0, y1 + 1):
        c.fill(c.rect(x0 + edge(y), y, x1 - edge(y), y), 'tan', 3 if y > y0 + 1 else 4)
        c.dot(x0 + edge(y), y, 'ink', 0)
        c.dot(x1 - edge(y), y, 'ink', 0)
    c.fill(c.rect(x0 + 9, y0, x1 - 9, y0), 'ink', 0)
    for n, y in enumerate((194, 196, 199, 202, 205)):           # rows of slots, longer the nearer they come
        s = 3 + round((y - y0) / (y1 - y0) * 2.2)
        w = max(1, s - 2)
        x = x0 + edge(y) + 2 + (n % 2) * (s // 2)
        while x < x1 - edge(y) - w - 1:
            c.fill(c.rect(x, y, x + w - 1, y), 'tan', 1 if y > 196 else 2)
            x += s
    for y in range(y0 + 1, y1):                                 # where the two halves meet
        c.dot(59, y, 'tan', 2)
    c.fill(c.rect(x0 + 1, 200, x1 - 1, 200), 'tan', 4)
    c.fill(c.rect(x0 + 1, y1, x1 - 1, y1), 'tan', 1)
    c.fill(c.rect(x0 - 2, y1 + 1, x1 + 2, y1 + 13), 'ink', 0)
    c.fill(c.rect(x0 - 1, y1 + 2, x1 + 1, y1 + 12), 'alu', 3)
    for y, l in ((2, 4), (11, 2), (12, 1)):
        c.fill(c.rect(x0 - 1, y1 + y, x1 + 1, y1 + y), 'alu', l)
    up = ['....kk....', '...kkkk...', '...kkkkk..', '..kkkkkk..', '.kkkkkkkk.', '.wkkkkkkw.']
    dn = ['.kkkkkkkk.', '..kkkkkkk.', '..kkkkkk..', '...kkkkw..', '...kkkk...', '....kw....']
    for i in range(9):
        mark(c, up if i % 2 else dn, x0 + 1 + i * 10, y1 + 4, {'k': ('ink', 0), 'w': ('alu', 1)})
    for xa in (x0 - 1, x1 - 1):
        for i, l in enumerate((4, 3, 2)):
            c.fill(c.rect(xa + i, y1 + 2, xa + i, y1 + 12), 'alu', l)
    c.fill(c.rect(x1 + 2, y1 + 1, x1 + 2, y1 + 13), 'ink', 0)
    for x in (82, 93):                                          # ladder hoops
        mark(c, ['.kkkk..', 'kLLwwk.', 'kLkkkwk', 'kwk.kLk'] + ['kwk.kwk'] * 3 + ['kwk.kgk'] * 5 + ['kwk..k.', 'kgk....', 'kgk....', '.k.....'], x, 180,
             {'k': ('ink', 0), 'L': ('alu', 4), 'w': ('alu', 3), 'g': ('alu', 2)})
    for i, (m, l) in enumerate((('ink', 0), ('alu', 4), ('alu', 2), ('ink', 0))):           # the windsock's pole
        c.fill(c.rect(x0 + 11 + i, y0 - 36, x0 + 11 + i, y0 + 3), m, l)
    c.fill(c.rect(x0 + 12, y0 - 37, x0 + 13, y0 - 37), 'ink', 0)
    mark(c, ['kkkkkk', 'k4321k', 'k3211k', 'kkkkkk'], x0 + 10, y0 + 2, dict({'k': ('ink', 0)}, **{str(i): ('alu', i) for i in range(5)}))


# cattails, and marsh marigolds: they really are that yellow in May
REED = [['...cc.....', '...cC...c.', '...cC..cC.', '...cc..cC.', '.4..1..cc.', '.4.31.4.1.', '4..31.43.4', '.4.31.31.4', '.43131313.', '..3113113.', '..1111111.'],
        ['....cc....', '....cC....', '.4..cC..4.', '.4..cc..4.', '..4..1.43.', '4.34.1.3.4', '.4.3313.34', '.34313131.', '..1131311.', '..1111111.'],
        ['.4......4', '..4..4..4', '4.34.4.43', '.43.343.3', '..3133134', '..1311311', '..1111111']]
MARIGOLD = [['..y..y...', '.yYy.Yy.y', '..L.yL.yY', '.LlLlLLlL', 'LlLllLlLl', '.l.lll.l.'], ['.y..y..', 'yYyyYy.', '.LlL.L.', 'LlLlLlL', '.l.ll..']]
PADS = [['..44443..', '.444433211', '4443321.11', '.111111111'], ['.4443.', '443321', '.1111.']]


def shore():
    """BG1, 256x256: transparent above the trees -> (canvas, where the water shimmers)"""
    c = canvas(256, 256)
    R = random.Random(5)
    yy, xx = np.mgrid[0:256, 0:256]
    X = np.arange(256)
    ridge = np.interp(X, [0, 20, 44, 70, 96, 120, 146, 170, 196, 226, 256], [113, 109, 107, 103, 99, 97, 92, 88, 85, 83, 82]) + 1.2 * np.sin(X * .33) + .8 * np.sin(X * .71 + 2)
    hillside(c, R, (yy >= ridge[xx]) & (yy < 166), ridge)
    for x, b, h, w in ((92, 124, 32, 4), (112, 122, 34, 5), (124, 126, 30, 4), (136, 118, 32, 4), (150, 121, 34, 5), (158, 124, 26, 4), (171, 116, 36, 5), (182, 119, 32, 4)):
        conifer(c, R, 'far', x, b, h, w, lo=0, hi=2)
    thicket(c, (yy > 126 + 3 * np.sin(xx * .13) + 2 * np.sin(xx * .31)) & (yy < 160) & (xx > 70), 40, 24, 60, (1.4, 3), 9)
    for x, b, h, w in ((4, 156, 92, 20), (27, 150, 80, 17), (67, 152, 88, 20), (188, 152, 62, 14)):
        conifer(c, R, 'spr', x, b, h, w, lo=0, hi=4)
    for i, (x, b, h, w) in enumerate(((14, 152, 58, 20), (47, 150, 66, 24), (84, 152, 62, 25), (106, 153, 74, 28), (134, 153, 60, 24), (163, 153, 66, 26),
                                      (96, 154, 40, 18), (121, 154, 46, 20), (149, 155, 40, 20), (177, 156, 46, 22), (196, 156, 34, 18))):
        cedar(c, R, x, b, h, w, i)
    top = lambda x: 150.5 + 1.6 * math.sin((x + 10) / 26.) + 1.0 * math.sin(x / 9. + 1)
    for x in range(256):                                        # the lawn: a sunny lip, then long flat strokes
        t = int(round(top(x)))
        c.fill(c.rect(x, t, x, 167), 'gr', 3)
        c.dot(x, t, 'gr', 4)
    for d, n, l, a, b in ((1, 9, 4, 8, 26), (3, 12, 5, 8, 30), (4, 9, 4, 10, 30), (5, 8, 2, 6, 18), (7, 12, 4, 10, 34), (8, 10, 2, 8, 22), (9, 8, 5, 6, 16), (11, 12, 2, 8, 30), (12, 9, 3, 8, 20)):
        for _ in range(n):
            x, w = R.randrange(256), R.randrange(a, b)
            for i in range(min(w, 256 - x)):
                c.dot(x + i, int(round(top(x + i))) + d, 'gr', l)
    for x0, x1, y in ((2, 20, 153), (6, 26, 154), (38, 60, 152), (74, 100, 153), (80, 104, 154), (96, 122, 154), (100, 126, 155), (126, 146, 154),
                      (130, 150, 155), (152, 178, 154), (156, 182, 155), (170, 206, 156), (174, 214, 157)):       # what the trees throw down it
        c.shade(c.rect(x0, y, x1, y), -2, ('gr',))
    gazebo(c, 20, 102)
    c.shade(c.rect(24, 152, 84, 153), -2, ('gr',))
    c.shade(c.rect(34, 154, 88, 154), -1, ('gr',))
    for x in range(256):                                        # the cut: roots and last year's reeds
        e = 163 + int(round(.9 * math.sin(x / 7.) + .7 * math.sin(x / 3.1 + 2)))
        c.fill(c.rect(x, e, x, 165), 'dry', 1)
        c.fill(c.rect(x, 166, x, 167), 'dry', 0)
        if (x * 7 + x // 5) % 5 < 3:
            c.dot(x, e, 'dry', 2)
        if (x * 5 + x // 3) % 7 < 2:
            c.dot(x, e + 1, 'dry', 3)
    c.lev = np.maximum(c.lev, 0)
    land = (c.mat.copy(), c.lev.copy())
    phase = np.zeros((258, 256), np.uint8)
    pond(c, R, cut(c).crop((0, BANK_Y - 126, 256, BANK_Y + 18)), phase)
    c.mat[:BANK_Y + 2], c.lev[:BANK_Y + 2] = land[0][:BANK_Y + 2], land[1][:BANK_Y + 2]
    water = (c.mat.copy(), c.lev.copy())
    x = 0
    while x < 256:                                              # a broken bright waterline
        w = R.randrange(4, 20)
        c.fill(c.rect(x, BANK_Y + 2, min(255, x + w), BANK_Y + 2), 'water', 5)
        x += w + R.randrange(3, 11)
    tails = {'c': ('gz', 2), 'C': ('gz', 1)}
    tan = dict(tails, **{'4': ('dry', 3), '3': ('dry', 2), '1': ('dry', 0)})
    green = dict(tails, **{'4': ('gr', 4), '3': ('gr', 3), '1': ('gr', 1)})
    for x, k, g in ((90, 0, 0), (99, 2, 1), (130, 1, 1), (139, 2, 0), (168, 0, 1), (176, 2, 1), (8, 1, 0), (76, 2, 1), (150, 2, 0)):
        mark(c, REED[k], x, BANK_Y + 2 - len(REED[k]), green if g else tan, flip=x % 2 == 1)
    for x, k in ((108, 0), (118, 1), (158, 0), (84, 1), (1, 1)):
        mark(c, MARIGOLD[k], x, BANK_Y - len(MARIGOLD[k]) + 2, {'y': ('gold', 1), 'Y': ('gold', 2), 'L': ('gr', 3), 'l': ('gr', 1)})
    t = canvas(256, 256)
    spruce(t, random.Random(21), 222, BANK_Y + 1)
    on = t.mat != 0
    on[BANK_Y + 3:] = False
    c.shade(c.rect(180, BANK_Y - 6, 255, BANK_Y + 1), -2, ('gr',))
    c.lev = np.maximum(c.lev, 0)
    c.mat[on], c.lev[on] = t.mat[on], t.lev[on]
    under = (c.mat == c.m('dry')) & (xx > 183)
    c.mat[under], c.lev[under] = c.m('roots'), np.minimum(c.lev[under], 2)
    raft(c, R)
    built = np.isin(c.mat, [c.m(k) for k in ('tan', 'alu', 'ink')])
    for ty in range(20, 28):                                    # its tiles have only three colours to spare for the water round it
        for tx in range(32):
            q = np.s_[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            if built[q].any():
                wet = ~built[q] & np.isin(c.mat[q], [c.m('water'), c.m('mon')])
                c.lev[q] = np.where(wet, np.where(c.mat[q] == c.m('mon'), 2, np.clip(c.lev[q], 1, 2)), c.lev[q])
    kp = {'4': ('mon', 5), '3': ('mon', 4), '2': ('mon', 2), '1': ('mon', 1), 'w': ('white', 1), 'p': ('red', 3)}
    for x, y, k in ((146, 196, 0), (159, 199, 1), (138, 201, 1), (124, 180, 1), (242, 184, 1)):
        mark(c, PADS[k], x, y, kp)
    mark(c, ['..w..', 'wpwpw', '.wpw.'], 149, 193, kp)
    phase = phase[:256].copy()
    phase[(c.mat != water[0]) | (c.lev != water[1])] = 0        # raft, bank, pads and tree stay put
    c.mat[240:] = 0
    phase[240:] = 0
    for ty in range(12, 20):                                    # the wood beside its face: a tile with an eye or a tooth in it has no colours for that
        for tx in range(24, 32):
            q = np.s_[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            if np.isin(c.mat[q], [c.m('white'), c.m('mouth'), c.m('tongue')]).any():
                wood = np.isin(c.mat[q], [c.m(k) for k in ('maple', 'ced', 'spr', 'hillw')])
                c.lev[q] = np.where(wood, np.clip(c.lev[q], 1, 4), c.lev[q])
                c.mat[q] = np.where(wood, c.m('mon'), c.mat[q])
    return c, phase


# ---- the valley from the air, looking north: the A-frame in the middle, a pond either side of it and the drive down between
# them; cedar lane, the archery field, the farmhouse on its hill
TREES = [[['.3.', '342', '221'], ['.4.', '332', '210'], ['3.', '32', '21']],
         [['..4..', '.343.', '.332.', '33221', '.2110'], ['..3.', '.43.', '3321', '2210'], ['.4.', '343', '322', '221', '.1.']],
         [['...4..', '..43..', '..432.', '.4332.', '.33221', '433211', '.22110', '..100.'], ['..4...', '..43..', '.4332.', '.33221', '443211', '.32110', '..10..'],
          ['..3..', '.43..', '.432.', '43321', '33211', '.2110']]]
AIR_H = 128


def wood(c, R, m, k):
    """treetops, three sizes deep. A small repeat on the tile grid; only the edges of the wood are its own"""
    w, h = 64, (16, 24, 32)[k]
    t = canvas(w * 3, h * 3)
    t.fill(t.mat == 0, 'ced', 0)
    gx, gy = (3., 4.4, 5.6)[k], (2., 3., 4.)[k]
    nx, ny = round(w / gx), round(h / gy)
    spots = [((i + (j % 2) / 2 + R.uniform(-.13, .13)) * w / nx, (j + R.uniform(-.2, .2)) * h / ny, R.choice(TREES[k]), R.choice(('ced', 'ced', 'spr')), R.random() < .45)
             for j in range(ny) for i in range(nx)]
    for oy in range(3):
        for x, y, s, n, sun in spots:
            for ox in range(4):
                t.stamp(s, int(x - len(s[0]) / 2) + ox * w - w // 2, int(y - len(s) + 2) + oy * h, n, int(sun and n == 'ced'), 0, 5 if n == 'ced' else 4)
    yy, xx = np.mgrid[0:c.h, 0:c.w]
    a, b = t.mat[h:2 * h, w // 2:w // 2 + w], t.lev[h:2 * h, w // 2:w // 2 + w]
    c.mat[m], c.lev[m] = a[yy % h, xx % w][m], b[yy % h, xx % w][m]


def edge_trees(c, R, xs, y, k):
    for x in xs:
        s, n = R.choice(TREES[k]), R.choice(('ced', 'ced', 'spr'))
        c.stamp(s, int(x - len(s[0]) / 2), int(y(x) - len(s) + 2 + R.uniform(-.6, .6)), n, 0, 0, 5 if n == 'ced' else 4)


def mere(c, cx, cy, rx, ry, seed):
    """how far each pixel is from the middle of a pond with a wandering shore: < 1 is water"""
    yy, xx = np.mgrid[0:c.h, 0:c.w]
    a = np.arctan2((yy - cy) / ry, (xx - cx) / rx)
    return np.hypot((xx - cx) / rx, (yy - cy) / ry) / (1 + .10 * np.sin(a * 3 + seed) + .06 * np.sin(a * 5 + seed * 2))


def upside(c, w, hgt, seed):
    """the wood hanging in it, cut into dashes"""
    for x in range(c.w):
        ys = np.where(w[:, x])[0]
        if len(ys):
            h = hgt + 2.2 * math.sin(x * .9 + seed) + 1.6 * math.sin(x * .37 + seed * 2)
            for y in range(ys.min(), min(c.h, int(ys.min() + h))):
                k = (y - ys.min()) / max(1, h)
                if w[y, x] and not (k > .45 and (x * 3 + y * 7 + int(3 * math.sin(y * 1.7))) % (5 if k > .75 else 9) < 2):
                    c.dot(x, y, 'deep', 2 if (x * 5 + y) % 11 == 0 and k < .7 else 1 if k > .3 else 0)


def lap(c, R, w, rows):
    for y, n, l, a, b in rows:
        xs = np.where(w[y])[0]
        for _ in range(n if len(xs) else 0):
            x, q = R.randrange(xs.min(), xs.max()), R.randrange(a, b)
            for i in range(q):
                if x + i < c.w and w[y, x + i]:
                    c.dot(x + i, y, 'lake', l)


AFRAME = ['.....oo.....', '....oRRo....', '....RwwR....', '...oRwwRo...', '...RwllwR...', '..oRwllwRo..', '..RwwWWwwR..', '.oRwlWWlwRo.', '.RwwlWWlwwR.', 'oRwwwWWwwwRo', 'RbbbbbbbbbbR', '.b..b..b..b.']
FARM = ['....sss....', '...sssss...', '..sssssss..', '.SSSSSSSSS.', '.wWlWWlWww.', '.wWWWlWWww.']
HUT = ['......r.....', '....RRrr....', '..RRRRrrrr..', 'RRRRRRrrrrrr', '.p.kkpkk.kp.', '.pkkkpkkkkp.', '.PPPPPPPPPP.', '.p.p.p.p.pp.']
RAFTLET = ['.tttttt.', 'tTtTtTtT', 'wwwwwwww', 'kkkkkkkk']
RAFTLET_AT = (164, 95)


def valley():
    """256 x AIR_H, transparent above the glow"""
    c = canvas(256, AIR_H)
    R = random.Random(12)
    yy, xx = np.mgrid[0:AIR_H, 0:256]
    X = np.arange(256)
    # haze along the horizon: strokes on a 128 repeat
    for y0, y1, l in ((8, 14, 0), (14, 20, 1), (20, 25, 2), (25, 34, 3)):
        c.fill(c.rect(0, y0, 255, y1), 'glow', l)
    for y, l, n, lo, hi in ((3, 0, 1, 10, 26), (5, 0, 2, 16, 36), (6, 0, 2, 20, 50), (7, 0, 3, 20, 50), (12, 1, 2, 14, 36), (13, 1, 3, 20, 36), (15, 0, 2, 12, 30),
                            (18, 2, 2, 14, 36), (19, 2, 3, 16, 36), (21, 1, 2, 12, 30), (23, 3, 2, 20, 40), (24, 3, 3, 20, 44)):
        for _ in range(n):
            x, w = R.randrange(128), R.randrange(lo, hi)
            for i in range(w):
                c.dot((x + i) % 128, y, 'glow', l)
                c.dot((x + i) % 128 + 128, y, 'glow', l)
    for l, pts, wob in ((0, [(0, 26), (40, 25), (90, 28), (128, 26)], .8), (1, [(0, 30), (50, 29), (100, 31), (128, 30)], 1.), (2, [(0, 33), (60, 32), (100, 34), (128, 33)], 1.2)):
        f = math.tau / 128
        r = np.interp(X % 128, *zip(*pts)) + wob * np.sin(X * f * 4 + l) + wob * .7 * np.sin(X * f * 11 + l * 2)
        c.fill(yy >= np.round(r)[xx], 'ridge', l)
    # farm country: fields that narrow with distance, hedges between
    c.fill(yy >= 36, 'field', 1)
    for pts, n, l in ((((0, 37), (34, 36), (22, 41), (0, 42)), 'field', 3), (((36, 36), (70, 36), (64, 41), (24, 41)), 'crop', 1), (((72, 36), (107, 36), (101, 41), (66, 41)), 'field', 2),
                      (((145, 36), (190, 36), (200, 41), (150, 41)), 'crop', 2), (((192, 36), (226, 36), (246, 41), (202, 41)), 'field', 3), (((228, 36), (256, 36), (256, 41), (248, 41)), 'field', 2),
                      (((0, 43), (20, 42), (4, 50), (0, 50)), 'crop', 1), (((22, 42), (62, 42), (50, 51), (6, 51)), 'field', 3), (((64, 42), (100, 42), (91, 52), (52, 52)), 'field', 2),
                      (((151, 42), (200, 42), (214, 51), (160, 52)), 'field', 3), (((202, 42), (247, 42), (256, 44), (256, 51), (218, 51)), 'crop', 2)):
        c.fill(c.poly(pts), n, l)
    for y0, x0, x1 in ((36, 0, 256), (42, 0, 101), (42, 151, 256)):
        for x in range(x0, x1):
            if (x * 7 + x // 6) % 11 > 1:
                c.dot(x, y0 + ((x // 8) % 4 == 0), 'hedge', 0 if x % 3 else 1)
    for a, b in (((35, 36), (22, 42)), ((22, 42), (4, 51)), ((71, 36), (64, 42)), ((64, 42), (51, 52)), ((191, 36), (201, 42)), ((201, 42), (216, 52)), ((227, 36), (249, 43)),
                 ((107, 36), (100, 42)), ((100, 42), (91, 52)), ((145, 36), (151, 42)), ((151, 42), (160, 53))):
        for i in range(21):
            c.dot(a[0] + (b[0] - a[0]) * i / 20, a[1] + (b[1] - a[1]) * i / 20, 'hedge', i % 2)
    on = np.isin(c.mat, [c.m('field'), c.m('crop')])
    for i in range(30):                                         # furrows
        x, y = R.randrange(256), R.randrange(38, 51)
        for u in range(x, min(256, x + R.randrange(4, 12))):
            if on[y, u]:
                c.lev[y, u] = max(0, c.lev[y, u] - 1)
    hill = ((xx - 126) / 30.) ** 2 + ((yy - 54) / 14.) ** 2 < 1
    c.fill(hill & (yy < 56), 'field', 3)
    c.fill(hill & (yy < 56) & (xx > 134 + (yy - 44)), 'field', 2)
    c.fill(hill & (yy < 44) & (xx < 126), 'field', 4)
    mark(c, FARM, 121, 35, {'s': ('slate', 0), 'S': ('slate', 0), 'w': ('ridge', 0), 'W': ('white', 1), 'l': ('pane', 0)})
    for x, y in ((113, 42), (117, 40), (135, 41), (139, 43), (143, 46), (108, 46)):
        c.stamp(TREES[1][(x + y) % 3], x - 2, y - 3, 'ced', 0, 0, 5)
    mark(c, ['.rrr.', 'rRRRr', 'bBBBb'], 99, 46, {'r': ('slate', 0), 'R': ('slate', 0), 'b': ('crop', 1), 'B': ('crop', 1)})
    mark(c, ['wr', 'w.'], 143, 50, {'w': ('white', 1), 'r': ('chair', 1)})          # the archery butt
    # the wood
    lane = lambda y: 121 + 5 * (80 - y) / 23 + 4 * math.sin((80 - y) / 23 * 3)              # cedar lane, north to the fields
    glade = lambda y: max(0, 1.5 + (67 - y) * .8)               # where it comes out of the wood the meadow runs down to meet it
    c.fill((yy >= 56) & (yy < 68), 'field', 1)
    open_ = np.array([[abs(x - lane(y)) < glade(y) and y < 67 for x in range(256)] for y in range(AIR_H)])
    wood(c, R, (yy >= 56) & (yy < 68) & ~open_, 0)
    edge_trees(c, R, [x for x in range(0, 256, 3) if abs(x - lane(57)) > glade(57)], lambda x: 57, 0)
    wood(c, R, (yy >= 68) & (yy < 92), 1)
    edge_trees(c, R, [x for x in range(0, 256, 4) if abs(x - lane(69)) > 3], lambda x: 70, 1)
    for i in range(30):
        t = i / 29
        x, y, w = 121 + 5 * t + 4 * math.sin(t * 3), 80 - 23 * t, 2.6 * (1 - t) + .8
        c.fill(c.rect(int(x - w), int(y), int(x + w), int(y) + 1), 'gr', 3 if t < .6 else 4)
    for y, l, r in ((59, 1, 2), (61, 0, 0), (63, 2, 1), (65, 1, 2), (67, 0, 1), (69, 2, 0), (72, 1, 1), (75, 0, 2), (78, 1, 0)):      # and its own trees, stepping in from both sides
        k = int(y > 64)
        edge_trees(c, R, [lane(y) - glade(y) - 1 - k * 3 - l], lambda x: y, k)
        edge_trees(c, R, [lane(y) + glade(y) + 1 + k * 3 + r], lambda x: y + 1, k)
    yard = np.hypot((xx - 121) / 21., (yy - 84) / 8.) + .08 * np.sin(xx * .5) < 1
    c.fill(yard, 'gr', 3)
    c.fill(yard & (yy < 83), 'gr', 4)
    c.fill(yard & (yy > 89), 'gr', 2)
    wood(c, R, yy >= 93, 2)
    for x, y in ((99, 80), (97, 83), (143, 79), (146, 82)):                         # the wood comes in round it
        edge_trees(c, R, [x], lambda x: y, 1)
    pts = [(122, 87), (124, 93), (121, 99), (116, 106), (113, 114), (113, 130)]     # the drive, down between the ponds
    for i in range(140):
        t = i / 139 * (len(pts) - 1)
        j = min(len(pts) - 2, int(t))
        x, y = [pts[j][k] + (pts[j + 1][k] - pts[j][k]) * (t - j) for k in (0, 1)]
        w = 2.0 + (y - 87) * .06
        c.fill(c.rect(int(x - w - 1), int(y), int(x + w + 1), int(y)), 'gr', 2)
        c.fill(c.rect(int(x - w), int(y), int(x + w), int(y)), 'road', 1)
        c.fill(c.rect(int(x - w), int(y), int(x), int(y)), 'road', 2)
    c.fill(((xx - 124) / 11.) ** 2 + ((yy - 86.) / 2.8) ** 2 < 1, 'road', 1)
    c.fill(((xx - 122) / 8.) ** 2 + ((yy - 85.5) / 1.9) ** 2 < 1, 'road', 2)
    # the two ponds. The swim pond on the right, with the gazebo on its point and the raft; the quiet one on the left
    ROWS = ((86, 2, 2, 6, 18), (88, 2, 3, 8, 24), (90, 3, 4, 6, 20), (92, 3, 2, 8, 26), (94, 3, 4, 10, 26), (96, 3, 2, 8, 24), (98, 3, 4, 10, 28), (100, 3, 5, 6, 18),
            (101, 2, 3, 10, 26), (103, 3, 5, 8, 22), (105, 3, 3, 8, 22), (107, 2, 5, 6, 14))
    for cx, cy, rx, ry, seed in ((60, 96, 47, 12.6, 2.6), (194, 95.5, 50, 13.2, 1.)):
        d = mere(c, cx, cy, rx, ry, seed)
        c.fill(d < 1.13, 'gr', 2)
        c.fill((d < 1.11) & (yy < cy - 3), 'gr', 4)
        c.fill((d < 1.09) & (yy >= cy - 3), 'gr', 3)
        w = d < 1
        if cx > 128:
            point = ((xx - 147) / 13.) ** 2 + ((yy - 92) / 4.6) ** 2 < 1
            c.fill(point, 'gr', 3)
            c.fill(point & (yy < 90), 'gr', 4)
            w &= ~point
        for y in range(80, 112):
            c.fill(w & (yy == y), 'lake', 2 if y < 90 else 3 if y < 103 else 4)
        upside(c, w, 7, seed)
        lap(c, R, w, ROWS)
        c.fill(w & np.roll(~w, -1, 0) & (yy > 98), 'lake', 1)
        c.fill(~w & np.roll(w, -1, 0) & (yy < 98), 'road', 0)
        for x, y in ((rx + 6, -7), (rx + 9, -3), (rx + 11, 1), (rx + 7, 5), (rx + 10, 7)):       # trees at either end
            for s in (-1, 1):
                if abs(cx + s * x - 121) > 17:
                    edge_trees(c, R, [cx + s * x], lambda _: cy + y, 1)
        edge_trees(c, R, [x for x in range(int(cx - rx), int(cx + rx), 6) if abs(x - 114) > 11], lambda x: cy + 18 - .0017 * (x - cx) ** 2, 2)
    for x, y in ((30, 104), (38, 106), (47, 107), (88, 105)):   # reeds along the quiet one
        for i in range(5):
            c.dot(x + i, y - (i * 5 % 3), 'gr', 1 + i % 2)
    # what people built: the A-frame seen from its gable, the fire, the gazebo, the raft
    c.shade(c.rect(121, 85, 133, 86), -2, ('gr',))
    c.shade(c.rect(121, 85, 132, 86), -1, ('road',))
    c.lev[c.mat == c.m('road')] = np.maximum(c.lev[c.mat == c.m('road')], 1)
    mark(c, AFRAME, 113, 73, {'o': ('gz', 0), 'R': ('gz', 3), 'w': ('gz', 4), 'W': ('gz', 5), 'l': ('pane', 0), 'b': ('gz', 1)})
    mark(c, ['.f.', 'fFf', 'kkk'], 130, 82, {'f': ('chair', 1), 'F': ('gold', 1), 'k': ('gz', 0)})
    c.shade(c.rect(150, 90, 159, 91), -2, ('gr',))
    mark(c, HUT, 143, 83, {'R': ('gz', 4), 'r': ('gz', 3), 'p': ('gz', 4), 'P': ('rail', 4), 'k': ('pane', 0)})
    x, y = RAFTLET_AT
    mark(c, RAFTLET, x - 4, y, {'t': ('gz', 5), 'T': ('gz', 4), 'w': ('white', 1), 'k': ('lake', 0)})
    c.lev = np.maximum(c.lev, 0)
    return c


# ---- the sky
CLOUD = ['#fffff4', '#e4ecfc', '#c0d8fc', '#9cc0f4', '#7ca0e4', '#6080cc']
CLOUD_S = ['#b0b0c4', '#9090a8', '#707090', '#585878', '#404060', '#303050']       # ... with rain in it
CLOUD_A = ['#fff8e0', '#f8e0c0', '#dcc4c0', '#a8a4c0', '#7c84b0', '#586498']       # ... and with the sun back on it
STAR = ['#ffffff', '#a4c8f4', '#5860b0']
MOON = ['#fff6c8', '#ece0a0', '#d0bc84', '#483c58', '#f4c0a0']
DECK_Y = 512                      # map row of the cloud bank's top; it is 80 tall and BG1 changes over behind its middle
NIGHT_Y = 256                     # stars above here


SUN = np.array([-.58, -.60, .55]) / np.linalg.norm([-.58, -.60, .55])
# what a lobe is painted in: a row for where it sits on its heap (sunny face, turning, shade, deep shade), a column for its own four lights
HEAPED = [[0, 0, 1, 2], [0, 1, 2, 3], [2, 2, 3, 3], [3, 3, 3, 4]]


def lit(xx, yy, x, y, rx, ry):
    """a ball: where it is, and how squarely each point of it looks at the sun"""
    u, v = (xx - x) / rx, (yy - y) / ry
    q = u * u + v * v
    return q < 1, u * SUN[0] + v * SUN[1] + np.sqrt(np.clip(1 - q, 0, 1)) * SUN[2]


def curds(w, h, seed, g=5.2):
    """a sheet of small bumps, lit: what breaks up the edge of a shadow"""
    R = random.Random(seed)
    yy, xx = np.mgrid[0:h, 0:w] + .5
    z, o = np.full((h, w), -9.), np.zeros((h, w))
    nx, ny = round(w / g), round(h / (g * .85))
    for j in range(-1, ny + 1):
        for i in range(nx):
            x, y, r = (i + (j % 2) / 2 + R.uniform(-.25, .25)) * w / nx, (j + R.uniform(-.25, .25)) * h / ny, R.uniform(.62, .95) * g
            for q in (-w, 0, w):
                u, v = (xx - x - q) / r, (yy - y) / r
                t = np.sqrt(np.clip(1 - u * u - v * v, 0, 1)) * r
                m = (u * u + v * v < 1) & (t > z)
                z[m], o[m] = t[m], (u * SUN[0] + v * SUN[1])[m]
    return o


def cumulus(lev, form, lobes, seed, dk=0, tone=HEAPED, own=(.70, .30, -.10), wrap=True):
    """One heap of cloud on a map of levels (-1 clear, 0 sunlit .. 5 deep). `form` (x, y, rx, ry) is the whole heap as one round
    thing, and that decides which of its lobes are in the sun and which in the shade; each lobe then only gets a little
    modelling of its own. Lobes (x, y, r[, ry]) from the back; small florets sit round the crown of each."""
    h, w = lev.shape
    R = random.Random(seed)
    yy, xx = np.mgrid[0:h, 0:w] + .5
    B = curds(w, h, seed + 50)
    tone = np.array(tone)
    todo = []
    for x, y, r, *q in lobes:
        q = q[0] if q else r * .94
        a = R.uniform(186, 205)
        while a < 350:
            s = max(1.8, R.uniform(.20, .42) * min(r, q * 1.1))
            c = math.radians(a)
            todo.append((x + math.cos(c) * (r - s * .5), y + math.sin(c) * (q - s * .5), s, s, x, y))
            a += math.degrees(s * R.uniform(1.3, 1.8) / r)
        todo.append((x, y, r, q, x, y))
    for x, y, r, q, px, py in todo:
        for o in ((-w, 0, w) if wrap else (0,)):
            m, l = lit(xx, yy, x + o, y, r, q)
            if not m.any():
                continue
            l = l + .20 * B * (r > 5)
            _, L = lit(xx * .35 + (px + o) * .65, yy * .35 + py * .65, form[0] + o, form[1], form[2], form[3])
            L = L + .05 * B
            t = tone[np.select([L > .60, L > .26, L > -.16], [0, 1, 2], 3), np.select([l > k for k in own], [0, 1, 2], 3)] + dk
            if r > 5:                                           # what's behind it is a step darker along its edge
                s = lit(xx, yy, x + o + 1.1, y + .4, r + .7, q + .7)[0] & ~m & (lev >= 0)
                lev[s] = np.maximum(lev[s], np.minimum(4, lev[s] + 1))
            lev[m] = np.clip(t, 0, 5)[m]


def tidy(lev, least=6, wrap=True):
    """no crumbs: a patch smaller than `least` takes the level it has most of around it"""
    h, w = lev.shape
    lev, seen = lev.copy(), np.zeros((h, w), bool)

    def by(y, x):
        for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= yy < h and (wrap or 0 <= xx < w):
                yield yy, xx % w
    for y in range(h):
        for x in range(w):
            if seen[y, x]:
                continue
            k, patch, rim = lev[y, x], [(y, x)], []
            seen[y, x] = True
            for p in patch:
                for q in by(*p):
                    if lev[q] != k:
                        rim.append(int(lev[q]))
                    elif not seen[q]:
                        seen[q] = True
                        patch.append(q)
            if len(patch) < least and rim:
                n = max(sorted(set(rim)), key=rim.count)
                for q in patch:
                    lev[q] = n
    return lev


def belly(lev, base, seed, wrap=True, deep=1.4):
    """flat underneath and in shade: long level strokes, a ragged hem"""
    h, w = lev.shape
    R = random.Random(seed)
    yy = np.arange(h)
    t = math.tau / w
    for x in range(w):
        e = base + int(round(1.2 * math.sin(x * t * 3 + seed) + .9 * math.sin(x * t * 7 + 1)))
        c = lev[:, x]
        c[e:] = -1
        k = (yy >= e - round(.6 * deep) - round(deep + deep * math.sin(x * t * 4 + seed * 2))) & (c >= 0)
        c[k] = np.maximum(c[k], 4)
    for y, l, n, lo, hi in ((base - 5, 4, w // 50, w // 16, w // 8), (base - 7, 4, w // 80, w // 20, w // 10), (base - 4, 3, w // 60, w // 20, w // 9)):
        for _ in range(n):
            x, q = R.randrange(w), R.randrange(lo, hi)
            for i in range(q):
                u = (x + i) % w
                if (wrap or x + i < w) and lev[y, u] in (3, 4):
                    lev[y, u] = l


def bank():
    """the bank of cloud right across the sky, 256x80: two great heaps with the sun on one side of them, two behind in the
    haze, and the long low shelf they all stand on. Solid from row 44 to 66: the land changes over behind it"""
    lev = np.full((80, 256), -1)
    cumulus(lev, (112, 54, 34, 32), [(92, 42, 7), (127, 41, 8), (108, 35, 11), (98, 48, 10), (119, 49, 12)], 3, 1)
    cumulus(lev, (238, 52, 32, 30), [(225, 42, 7), (251, 43, 8), (238, 36, 10), (230, 49, 10), (248, 51, 11)], 5, 1)
    cumulus(lev, (180, 44, 50, 46), [(213, 40, 9), (203, 27, 10), (161, 31, 9), (178, 14, 13), (191, 21, 10), (148, 44, 9), (219, 51, 9), (167, 27, 8), (183, 33, 12), (171, 39, 11),
                                     (199, 42, 12), (141, 53, 7), (158, 50, 11), (210, 54, 11), (184, 53, 13), (150, 58, 8)], 1)
    cumulus(lev, (44, 50, 52, 42), [(79, 45, 9), (69, 33, 9), (24, 36, 9), (40, 23, 11), (55, 30, 10), (12, 47, 9), (33, 31, 9), (87, 55, 8), (46, 41, 12), (30, 45, 11), (65, 47, 12),
                                    (2, 56, 8), (20, 56, 10), (77, 58, 10), (50, 58, 12)], 2)
    cumulus(lev, (128, 20, 900, 60), [(112, 56, 15, 8), (240, 57, 17, 8), (146, 60, 14, 8), (6, 59, 15, 8), (88, 62, 15, 7), (198, 61, 17, 7)], 9, tone=[[2, 2, 3, 3]] * 4, own=(.80, .62, 0))
    cumulus(lev, (128, 20, 900, 60), [(34, 67, 22, 9), (134, 68, 22, 9), (66, 70, 21, 8), (172, 68, 23, 9), (226, 69, 21, 8), (104, 71, 20, 7), (254, 70, 18, 7), (200, 73, 20, 7)], 10,
            tone=[[2, 3, 3, 3]] * 4, own=(.86, .3, .02))
    lev[44:69][lev[44:69] < 0] = 3
    belly(lev, 71, 4)
    R = random.Random(4)
    for y, n, a, b, l in ((73, 3, 18, 44, 4), (75, 2, 12, 30, 3)):
        for _ in range(n):
            x, q = R.randrange(256), R.randrange(a, b)
            lev[y, [(x + i) % 256 for i in range(q)]] = l
    return tidy(lev)


def cloudlets():
    """name -> level map: a tall one, a flat one, a scrap"""
    o = {}
    a = np.full((40, 80), -1)
    cumulus(a, (38, 24, 34, 22), [(60, 21, 7), (50, 14, 7), (22, 20, 7), (36, 12.4, 9), (13, 28, 6), (66, 29, 6), (29, 23, 8), (45, 22, 9), (56, 29, 8), (21, 31, 7), (37, 31, 9)], 1, wrap=False)
    cumulus(a, (40, 8, 200, 60), [(12, 35, 9, 4), (66, 35, 10, 4), (30, 36, 14, 5), (52, 36, 13, 5)], 3, tone=[[2, 3, 3, 3]] * 4, own=(.86, .3, .02), wrap=False)
    belly(a, 38, 1, False, .8)
    o['T'] = tidy(a, 7, False)
    a = np.full((24, 64), -1)
    cumulus(a, (30, 14, 26, 13), [(46, 13, 5), (22, 11, 5), (34, 8, 6), (13, 17, 4), (51, 17, 4), (27, 15, 6), (40, 15, 6)], 2, wrap=False)
    cumulus(a, (32, 4, 200, 40), [(12, 20, 9, 3), (52, 20, 9, 3), (32, 20, 14, 4)], 3, tone=[[2, 3, 3, 3]] * 4, own=(.86, .3, .02), wrap=False)
    belly(a, 22, 2, False, .5)
    o['F'] = tidy(a, 5, False)
    a = np.full((16, 32), -1)
    cumulus(a, (15, 9, 12, 8), [(20, 8, 3.4), (13, 6, 4), (8, 10, 3), (17, 10, 4)], 4, wrap=False)
    cumulus(a, (16, 2, 200, 30), [(8, 11.4, 5, 2.2), (23, 11.4, 5.4, 2.2), (15, 11.6, 7, 2.6)], 3, tone=[[2, 3, 3, 3]] * 4, own=(.86, .3, .02), wrap=False)
    belly(a, 13, 3, False, .3)
    o['S'] = tidy(a, 3, False)
    return o


def moon():
    """64x64 day-moon: a big round smug one"""
    s = 4
    im = Image.new('RGB', (64 * s, 64 * s), (255, 0, 255))
    d = ImageDraw.Draw(im)

    def e(x, y, rx, ry, c):
        d.ellipse([(x - rx) * s, (y - ry) * s, (x + rx) * s, (y + ry) * s], fill=c)
    e(32, 32, 30, 30, (255, 246, 200))
    for (x, y, r) in ((14, 20, 5), (47, 13, 5), (52, 40, 6), (12, 42, 4), (28, 9, 3), (38, 55, 4)):
        e(x, y, r, r * .85, (228, 212, 160))
        e(x + .8, y + .8, r * .75, r * .6, (244, 230, 184))
    ink = (72, 60, 88)
    for x in (24, 42):                                          # heavy lids: it has seen kites before
        e(x, 27, 5, 6, (255, 255, 255))
        e(x - 1, 29, 2.4, 3, ink)
        d.pieslice([(x - 5.6) * s, 20 * s, (x + 5.6) * s, 33 * s], 180, 360, fill=(236, 220, 168))
        d.line([(x - 5.4) * s, 26.4 * s, (x + 5.4) * s, 26.4 * s], fill=ink, width=s)
    e(33, 36, 3, 2.4, (232, 200, 148))
    d.arc([22 * s, 32 * s, 46 * s, 49 * s], 20, 150, fill=ink, width=int(1.5 * s))
    e(17, 38, 4, 2.6, (248, 200, 168))
    e(49, 36, 4, 2.6, (248, 200, 168))
    a = np.asarray(im.resize((64, 64), Image.BOX), float)
    yy, xx = np.mgrid[0:64, 0:64]
    r = np.hypot(xx - 31.5, yy - 31.5)
    return rgba(a, r < 29.6)

MOON_X, MOON_Y = 136, 40          # map position of its corner

DUCK = [(10, 40), (22, 52), (46, 52), (58, 38), (50, 28), (62, 20), (74, 22), (64, 12), (52, 8), (42, 16), (44, 28), (28, 32)]


# The sky is bands (HDMA: a backdrop colour each two lines) whose edges break up in long dashes. The dashes are
# tiles in ONE colour, DASH: a second HDMA channel keeps it at the next band's colour above an edge and at the last
# band's below, so the same tiles serve every edge there is.
DASH = 15
EDGES = list(range(40, 820, 24))


def band_colours(sky=SKY):
    e = [0] + EDGES + [SKY_H]
    c = []
    for a, b in zip(e, e[1:]):
        w = snap(tuple(int(round(v)) for v in sky_at((a + b) / 2, sky)))
        c.append(w)
    return e, c


def dashes(r, w=128):
    """16 rows round an edge: True where a dash is. Long and thick by the edge, short and rare further out"""
    m = np.zeros((16, w), bool)
    for y, n, lo, hi in ((7, 3, 18, 40), (6, 2, 16, 34), (5, 1, 10, 22), (4, 2, 8, 20), (2, 1, 8, 16), (1, 1, 5, 10),
                         (8, 3, 16, 36), (9, 2, 12, 30), (10, 1, 12, 24), (12, 2, 6, 16), (14, 1, 6, 12)):
        for k in range(n):
            x, l = (k * w // n + r.randrange(0, w // n)), r.randrange(lo, hi)
            m[y, [(x + i) % w for i in range(l)]] = True
    return m

def backdrop():
    """BG2, 256xSKY_H: RGBA of clouds, stars and moon (clear = the HDMA sky), and the dashes"""
    im = np.zeros((SKY_H, 256, 4), np.uint8)

    def paint(lev, x, y):
        for n, q in enumerate(CLOUD):
            im[y:y + lev.shape[0], x:x + lev.shape[1]][lev == n] = tuple(int(v) for v in hexrgb(q)) + (255,)
    cl = cloudlets()
    for k, x, y in (('F', 184, 656), ('S', 128, 648), ('S', 40, 656), ('T', 96, 432), ('F', 8, 456), ('S', 200, 440), ('F', 160, 376), ('S', 48, 368), ('S', 112, 312)):
        paint(cl[k], x, y)
    paint(bank(), 0, DECK_Y)
    im = Image.fromarray(im, 'RGBA')
    im.alpha_composite(moon(), (MOON_X, MOON_Y))
    d = ImageDraw.Draw(im)
    ox, oy = 26, 88                                             # a rubber duck in the stars
    hi, mid, lo = [hexrgb(c) for c in STAR]
    for (x0, y0), (x1, y1) in zip(DUCK, DUCK[1:] + DUCK[:1]):
        n = max(abs(x1 - x0), abs(y1 - y0))
        for i in range(3, n - 2):
            if i % 3:
                d.point((ox + round(x0 + (x1 - x0) * i / n), oy + round(y0 + (y1 - y0) * i / n)), fill=lo)
    for i, (x, y) in enumerate(DUCK + [(54, 14)]):
        d.point((ox + x, oy + y), fill=hi)
        if i % 3 == 0:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                d.point((ox + x + dx, oy + y + dy), fill=mid)
    r = random.Random(77)
    a = np.asarray(im)[..., 3]
    for _ in range(120):
        x, y = r.randrange(256) // 8 * 8 + 3, int(r.random() ** 1.3 * (NIGHT_Y - 8)) // 8 * 8 + 3
        if MOON_X - 8 < x < MOON_X + 68 and MOON_Y - 8 < y < MOON_Y + 68 or 28 < x < 108 and 84 < y < 152 or a[y - 1:y + 2, x - 1:x + 2].any():
            continue
        c = r.choice((hi, mid, lo))
        d.point((x, y), fill=c)
        if c == hi and r.random() < .35:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                d.point((x + dx, y + dy), fill=lo)
    dash = np.zeros((SKY_H, 256), bool)
    kinds = [dashes(random.Random(q)) for q in (5, 11)]
    for i, y in enumerate(EDGES):
        dash[y - 8:y + 8] = np.tile(np.roll(kinds[i % 2], (i * 5 % 16) * 8, 1), (1, 2))
    return im, dash


def err(name, im, ix, lab, pals):
    """how many drawn pixels lost their colour to the palettes"""
    a, b = np.asarray(im.convert('RGBA')).astype(int), np.asarray(render(ix, lab, pals)).astype(int)
    k = a[..., 3] > 127
    print(name, 'off by > 24:', int(((np.abs(a - b)[..., :3].max(-1) > 24) & k).sum()), 'of', int(k.sum()))


def shrink(ix, lab, pals, budget):
    """reduce_tiles until it really fits (one pass only merges pairs)"""
    for _ in range(6):
        ts = TileSet(4)
        convert(ix, lab, 2, ts)
        if len(ts) <= budget:
            break
        ix = reduce_tiles(ix, lab, pals, budget)
    return ix


def lay(im, pals, ban=None, weigh=1., wild=None):
    """RGBA -> indices and tile labels: every tile takes the hand-picked palette that hurts it least
    (ban: for each palette, a mask of pixels whose tiles can't have it; weigh: which pixels matter most;
    wild: a mask of foliage and the colours it may never turn into, however near they are by the numbers)"""
    a = np.asarray(im.convert('RGBA')).astype(float)
    h, w = a.shape[:2]
    ix, lab = np.zeros((h, w), np.uint8), np.zeros((h // 8, w // 8), int)
    W = np.array([.55, .8, .4])
    P = [np.array(p[1:], float) for p in pals]
    d = [(((a[:, :, None, :3] - q[None, None]) * W) ** 2).sum(-1) for q in P]
    if wild:
        for x, p in zip(d, pals):
            x[np.ix_(*[range(n) for n in x.shape[:2]], [i for i, c in enumerate(p[1:]) if c in wild[1]])] += wild[0][..., None] * 1e5
    near, cost = [x.argmin(-1) for x in d], [np.sqrt(x.min(-1)) * weigh for x in d]
    on = a[..., 3] > 127
    for ty in range(h // 8):
        for tx in range(w // 8):
            q = np.s_[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            k = int(np.argmin([(c[q] * on[q]).sum() + (1e9 if ban is not None and ban[j] is not None and ban[j][q].any() else 0) for j, c in enumerate(cost)]))
            lab[ty, tx] = k
            ix[q] = np.where(on[q], near[k][q] + 1, 0)
    return ix, lab


def hand(*names, n=15, book=None):
    """a palette out of DAY: 'fir' the whole ramp, 'fir:23' those levels (book: STORM's colours in the same places)"""
    p, q = [], []
    for s in names:
        k, _, l = s.partition(':')
        for i in (map(int, l) if l else range(len(DAY[k]))):
            c = snap(hexrgb(DAY[k][i]))
            if c not in p:
                p.append(c)
                q.append(snap(hexrgb((book or DAY)[k][i])))
    assert len(p) <= n, (names, len(p))
    return [(0, 0, 0)] + q + [q[0]] * (n - len(q))


def sky_tables(e, c):
    """two HDMA tables (mode 3, CGRAM), an entry every two lines of the sky: the backdrop, and the dashes' colour"""
    back, dash = bytearray(), bytearray()
    n = 0
    for y in range(0, SKY_H, 2):
        while y >= e[n + 1]:
            n += 1
        w = bgr555(c[n])
        back += bytes((2, 0, 0, w & 0xFF, w >> 8))
        w = bgr555(c[max(0, n - 1) if y < (e[n] + e[n + 1]) // 2 else min(len(c) - 1, n + 1)])
        dash += bytes((2, 112 + DASH, 112 + DASH, w & 0xFF, w >> 8))
    return bytes(back) + b'\0' + bytes(dash) + b'\0'

LAMP = (snap(hexrgb(DAY['pane'][0])), hexrgb('#ffb848'))        # somebody lights the lamps down there
DIM_M, DIM_A = (.26, .32, .56), (6, 10, 34)


def dim(c, t, k=.70):
    """a colour on its way into the night, t = 0 noon .. 7 moonlight"""
    f = t / 7 * k
    return tuple(int(round(v * (1 - f) + (v * m + a) * f)) for v, m, a in zip(c, DIM_M, DIM_A))


BG_LOW = 21                       # rows of the near shore from here down (water and raft) share their tiles with the valley


def scenery():
    """One tile set, three parts: [0, a) the wood and what stands in it; [a, b) the water, which the valley takes over once it
    has sunk from view (kite_hi.bin / kite_lo.bin); [b, ...) the sky. The moon and stars borrow the top of the first part."""
    sc, phase = shore()
    vc = valley()
    land, air = cut(sc), cut(vc)
    up = np.arange(phase.shape[0])[:, None] * np.ones((1, phase.shape[1])) < 160   # (the water's and the raft's palettes go to the valley while these are still in the picture)
    low = [(('mon', 'white:1', 'mouth:01', 'tongue:12'), 12), (('water', 'mon:12345', 'white:1'), 12), (('tan:1234', 'alu:1234', 'mon:2', 'ink', 'water:12'), 12),
           (('ced', 'spr:0123', 'maple:123', 'hillw:12'), 15), (('gz', 'rail:14', 'gr:12345', 'gold:1', 'chair:1'), 15)]
    base, base_s = [[hand(*q, n=n, book=b) for q, n in low] for b in (DAY, STORM)]
    fi, fl = lay(land, base, [None, up, up] + [phase > 0] * 2)
    err('land', land, fi, fl, base)
    lp, lps = [[q[:13] + [snap(hexrgb(c)) for c in w] for q in b[:3]] + b[3:] for b, w in ((base, SHIMMER), (base_s, SHIMMER_S))]
    fi = np.where(phase > 0, phase + 12, fi).astype(np.uint8)
    hp, hps = [[a[0], hand('lake', 'deep', 'road:12', 'gr:234', book=b), hand('glow', 'ridge:01', 'field:0123', 'crop:1', 'hedge:0', 'slate:0', 'white:1', 'pane', book=b), a[3],
                hand('gz:0345', 'pane', 'gr:234', 'chair:1', 'ced:034', 'spr:2', 'road:12', book=b)] for a, b in ((base, DAY), (base_s, STORM))]
    hand_made = np.isin(vc.mat, [vc.m(k) for k in ('gz', 'pane', 'rail', 'slate', 'chair', 'gold')]) * 5. + 1
    built = [snap(hexrgb(c)) for k in ('gz', 'pane', 'rail', 'chair', 'road', 'crop') for c in DAY[k]]      # (a treetop next to a house has the house's palette: not its paint)
    ai, al = lay(air, hp, [None, None, np.isin(vc.mat, [vc.m('gz'), vc.m('rail')]), None, None], hand_made, wild=(np.isin(vc.mat, [vc.m(k) for k in ('ced', 'spr', 'gr')]), built))
    err('air', air, ai, al, hp)
    bg, dash = backdrop()
    e, bc = band_colours()
    sp = [(0, 0, 0)] + [snap(hexrgb(q)) for q in CLOUD + STAR[2:] + MOON]
    sp += [(0, 0, 0)] * (16 - len(sp))
    bi, _ = lay(bg, [sp[:DASH]])
    dash[DECK_Y:DECK_Y + 80] = False                            # (the bank's in front of the valley: no strokes of sky up there with it)
    clear = ~(bi.reshape(-1, 8, 32, 8).any((1, 3)))             # (a dash stops short of a cloud: no odd tiles)
    bi = np.where(clear.repeat(8, 0).repeat(8, 1) & dash, DASH, bi).astype(np.uint8)
    # -- tiles
    ts, th, tn = TileSet(4), TileSet(4), TileSet(4)
    m1 = [None] * 64
    cuts = []                                                   # where each part of the near shore starts
    for a, b in ((0, 13), (13, BG_LOW), (BG_LOW, 32)):
        cuts.append(len(ts))
        m1[a:b] = convert(fi[a * 8:b * 8], fl[a:b], 2, ts)
    cuts.append(len(ts))
    lawn = np.zeros((256, 256), bool)                           # the bank and all in front of it: what sinks low goes down behind it
    lawn[BANK_Y - 9:] = np.asarray(land)[BANK_Y - 9:, :, 3] > 0
    lawn[:BANK_Y - 9, 176:] = (sc.mat == sc.m('mon'))[:BANK_Y - 9, 176:]
    for ty in range(32):
        for tx in range(32):
            if lawn[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8].any():
                m1[ty][tx] |= 0x2000
    for ty in (8, 9):                                           # and the spruces' tips stand in front of the cloud, not in it
        m1[ty] = [w | 0x2000 if w & 1023 else w for w in m1[ty]]
    sk = TileSet(4)                                             # the sky's are its own: were a plain bit of cloud to share with a plain bit
    m2 = convert(bi, np.zeros((SKY_H // 8, 32), int), 7, sk)    # of the shore, it would turn into valley along with it
    rows = {}
    for r in range(SKY_H // 8):
        for w in m2[r]:
            rows.setdefault(w & 1023, []).append(r)
    star = [i for i, r in rows.items() if i and max(r) < NIGHT_Y // 8]      # the night's own
    keep = [i for i in range(1, len(sk)) if i not in star]
    move = {i: cuts[3] + k for k, i in enumerate(keep)}
    move.update({i: 1 + k for k, i in enumerate(star)})         # stars and moon sit where the treetops were
    assert len(star) < cuts[1], (len(star), cuts)
    tiles = ts.tiles + [sk.tiles[i] for i in keep]
    assert len(tiles) <= 1024, len(tiles)
    m2 = [[w & 0xFC00 | move.get(w & 1023, 0) for w in r] for r in m2]
    for r in range(DECK_Y // 8, DECK_Y // 8 + 10):
        m2[r] = [w | 0x2000 if w & 1023 else w for w in m2[r]]   # the bank of cloud goes in front of the valley
    ma = convert(ai, al, 2, th)
    slots = list(range(cuts[2], cuts[3])) + list(range(cuts[1], cuts[2]))
    assert len(th) - 1 <= len(slots), (len(th), len(slots))
    where = {0: 0}
    where.update({k + 1: slots[k] for k in range(len(th) - 1)})
    m1[32:48] = [[w & 0xFC00 | where[w & 1023] for w in r] for r in ma]
    m1[48:64] = [[0] * 32 for _ in range(16)]
    late = min(r for r in range(16) for w in ma[r] if where[w & 1023] and where[w & 1023] < cuts[2])
    assert 192 + 8 * late > 262, late                           # (it's still behind the cloud when its tiles come in)
    # -- the swaps: [first tile, tiles, from which height], and both faces of each
    high = dict([(where[k], th.tiles[k]) for k in range(1, len(th))] + [(1 + k, sk.tiles[i]) for k, i in enumerate(star)])
    swaps, lo, hi = [], [], []
    for a, b, cam in ((cuts[2], cuts[3], 176), (cuts[1], cuts[2], 244), (1, 1 + len(star), 308)):
        used = [i for i in range(a, b) if i in high]
        n = len(used)
        parts = -(-n // 64)
        for k in range(parts):
            q = used[k * n // parts:(k + 1) * n // parts]
            swaps.append((q[0], len(q), cam))
            lo += [tiles[i] for i in q]
            hi += [high[i] for i in q]
    # -- what it all looks like
    tall = np.zeros((SKY_H, 256, 3), np.uint8)
    for y in range(SKY_H):
        n = max(i for i in range(len(bc)) if e[i] <= y)
        o = bc[max(0, n - 1) if y < (e[n] + e[n + 1]) // 2 else min(len(bc) - 1, n + 1)]
        tall[y] = np.array([bc[n]] + sp[1:DASH] + [o])[bi[y]]
    tall = Image.fromarray(tall).convert('RGBA')
    front, back = render(fi, fl, lp), render(ai, al, hp)

    def look(cam):
        v = tall.crop((0, SKY_H - 224 - cam, 256, SKY_H - cam))
        s, ya, seam = sink(cam), valley_y(cam), cam - 48
        if seam > ya:
            v.alpha_composite(back.crop((0, 0, 256, min(AIR_H, 224 - ya, seam - ya))), (0, ya))
        if s < 224:
            v.alpha_composite(front.crop((0, 0, 256, 224 - s)), (0, s))
        if seam > ya:                                           # the cloud bank in front of it all
            top = DECK_Y - (SKY_H - 224 - cam)
            if top < 224:
                b = bg.crop((0, DECK_Y, 256, DECK_Y + 80)).crop((0, 0, 256, min(80, 224 - top)))
                v.alpha_composite(b, (0, top))
        return v
    cams = (0, 60, 120, 180, 240, 330, 420, 600)
    view = Image.new('RGBA', (256 * 4, 448))
    for i, cam in enumerate(cams):
        view.paste(look(cam), (256 * (i % 4), 224 * (i // 4)))
    return dict(ai=ai, al=al, fi=fi, fl=fl, bi=bi, bg=bg, lps=lps, hps=hps, tiles=tiles, m1=m1, m2=m2, lp=lp, hp=hp, sp=sp, sky=sky_tables(e, bc), swaps=swaps, lo=lo, hi=hi, cuts=cuts, view=view, tall=tall, front=front, back=back, look=look)


def sink(cam):
    """how far the near shore has gone down"""
    return cam * 77 // 256 if cam < 147 else cam - 103


def valley_y(cam):
    """the valley's top line on screen: it settles a little as the kite climbs"""
    return 96 + max(0, min(16, (cam - 200) // 16))


SS = 4
INK = 1


def vote(img, w, h, outline=True, thin=None):
    """4x index canvas -> pixels (majority), then a one-pixel ink outline"""
    a = np.asarray(img, np.uint8).reshape(h, SS, w, SS).swapaxes(1, 2).reshape(h, w, SS * SS)
    counts = np.stack([(a == c).sum(-1) for c in range(16)], -1).astype(float)
    solid = counts[..., 1:].sum(-1) >= SS * SS // 2
    wt = np.ones(16)
    wt[INK] = 1.4
    for c in thin or ():
        wt[c] = 1.5
    o = np.where(solid, (counts * wt)[..., 1:].argmax(-1) + 1, 0).astype(np.uint8)
    if outline:
        m = o > 0
        n = np.zeros_like(m)
        n[1:] |= m[:-1]
        n[:-1] |= m[1:]
        n[:, 1:] |= m[:, :-1]
        n[:, :-1] |= m[:, 1:]
        o[n & ~m] = INK
    return o


class Pen:
    """ImageDraw on a 4x canvas in pixel units"""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.img = Image.new('P', (w * SS, h * SS), 0)
        self.d = ImageDraw.Draw(self.img)

    def poly(self, pts, c):
        self.d.polygon([(x * SS, y * SS) for x, y in pts], fill=c)

    def ell(self, x, y, rx, ry, c):
        self.d.ellipse([(x - rx) * SS, (y - ry) * SS, (x + rx) * SS, (y + ry) * SS], fill=c)

    def rect(self, x0, y0, x1, y1, c):
        self.d.rectangle([x0 * SS, y0 * SS, x1 * SS - 1, y1 * SS - 1], fill=c)

    def line(self, pts, c, w=1.0):
        self.d.line([(x * SS, y * SS) for x, y in pts], fill=c, width=int(w * SS), joint='curve')

    def arc(self, x, y, rx, ry, a0, a1, c, w=1.0):
        self.d.arc([(x - rx) * SS, (y - ry) * SS, (x + rx) * SS, (y + ry) * SS], a0, a1, fill=c, width=int(w * SS))

    def pie(self, x, y, rx, ry, a0, a1, c):
        self.d.pieslice([(x - rx) * SS, (y - ry) * SS, (x + rx) * SS, (y + ry) * SS], a0, a1, fill=c)

    def cell(self, outline=True, thin=None):
        return vote(self.img, self.w, self.h, outline, thin)


def H(lst):
    return [hexrgb(c) for c in lst]


P_KITE = H(['#000000', '#181020', '#f03028', '#a81428', '#ffd820', '#e09010', '#2878f0', '#1840a0',
            '#ffffff', '#c0d0e8', '#d8a058', '#a86830', '#f0c888', '#40b848', '#ff80b0', '#ff8818'])
P_BIRD = H(['#000000', '#181020', '#483028', '#805838', '#b88858', '#f8f8f8', '#c8c8d0', '#1c2c44',      # (and the tree's jaws:
            '#f04030', '#a01828', '#ffd020', '#4c9c44', '#60c8f8', '#2a7450', '#84bc3c', '#1c5054'])     # its greens are 7, 11, 13-15)
P_FX = H(['#000000', '#ffffff', '#203060', '#c8f0ff', '#80d0f0', '#3088c8', '#48b850', '#207838',
          '#ffe040', '#f89820', '#f04838', '#fff8d0', '#d0c098', '#886848', '#ff90c0', '#181020'])
P_HUD = H(['#000000', '#181020', '#ffffff', '#58a8f8', '#2860c0', '#50e060', '#209840', '#ffb020',
           '#f04030', '#a01020', '#c8d0e0', '#606880', '#ffe860', '#f8f8f8', '#ff7060', '#203050'])
def kite_pic(kind):
    """The kite pointing up on a 48x48 canvas (4x), centre (24,24)"""
    p = Pen(48, 48)
    if kind == 0:                                               # the classic: a diamond with a grin
        t, l, r, b, m = (24, 3), (11, 18), (37, 18), (24, 44), (24, 18)
        p.poly([t, l, m], 2)
        p.poly([t, r, m], 2)
        p.poly([l, b, m], 4)
        p.poly([r, b, m], 4)
        p.poly([(24, 3), (24, 8), (15.5, 18), l], 3)
        p.poly([(24, 44), (24, 37), (32, 18), r], 5)
        p.line([l, r], 1, .8)
        p.line([(24, 30), b], 1, .8)
        for x in (20.4, 27.6):
            p.ell(x, 14.6, 2.7, 3.2, 8)
            p.ell(x, 15.4, 1.3, 1.7, 1)
        p.pie(24, 20, 5.4, 6.4, 0, 180, 1)
        p.pie(24, 20.6, 4.0, 2.2, 0, 180, 8)
    elif kind == 1:                                             # the bed sheet: flowers, worry, knotted corners
        c = [(10, 9), (24, 11.5), (38, 9), (35.5, 24), (37, 39), (24, 36), (11, 39), (12.5, 24)]
        p.poly(c, 8)
        p.poly([(38, 9), (35.5, 24), (37, 39), (32, 37.5), (32, 10.4)], 9)
        for (x, y) in ((15, 15), (33, 14), (17, 32), (31, 33), (24, 35)):
            for q in range(5):
                a = q * math.tau / 5
                p.ell(x + 1.9 * math.cos(a), y + 1.9 * math.sin(a), 1.4, 1.4, 14)
            p.ell(x, y, 1.0, 1.0, 4)
        for (x, y) in ((10, 9), (38, 9), (11, 39), (37, 39)):
            p.ell(x, y, 2.4, 2.4, 6)
        for x in (20, 28):
            p.ell(x, 21, 2.8, 3.4, 1)
            p.ell(x, 21.4, 1.9, 2.4, 8)
            p.ell(x, 22.2, 1.0, 1.2, 1)
        p.line([(18, 16.4), (21.5, 15)], 1, 1.0)
        p.line([(30, 16.4), (26.5, 15)], 1, 1.0)
        p.arc(24, 30.5, 3.6, 3, 200, 340, 1, 1.2)
    else:                                                       # the pizza box: lid up, grease and all
        p.rect(9.5, 8, 38.5, 38, 10)
        p.rect(34.5, 8, 38.5, 38, 11)
        p.rect(9.5, 35, 38.5, 38, 11)
        p.rect(12, 10.5, 33, 13.5, 2)
        p.rect(12, 32, 33, 34, 2)
        p.poly([(15, 16), (31, 16), (23, 31)], 4)
        p.poly([(14, 15), (32, 15), (31, 18), (15, 18)], 15)
        for (x, y) in ((20, 20.5), (26, 20), (23, 25)):
            p.ell(x, y, 1.9, 1.9, 2)
        p.ell(34, 28, 2.4, 3.6, 12)
        p.ell(12.6, 23, 1.8, 2.6, 12)
        for x in (19, 27):                                      # it has regrets
            p.ell(x, 11.6, 2.5, 2.7, 8)
            p.ell(x, 12.4, 1.1, 1.3, 1)
    return p.img


N_ANG = 17                        # 0..90 degrees in 5.6 degree steps: the other three quarters are flips
SMALL_K = .69                     # seen from high up


def blocks(ix, limit=8):
    """Cover an index picture with the fewest 16x16 blocks: list of (x, y)"""
    h, w = ix.shape
    best = None
    rows = np.flatnonzero(ix.any(1))
    if not len(rows):
        return [(0, 0)]
    for oy in range(16):
        got = []
        y = rows[0] - oy
        while y <= rows[-1]:
            band = np.zeros((16, w), np.uint8)
            y0, y1 = max(0, y), min(h, y + 16)
            if y1 > y0:
                band[y0 - y:y1 - y] = ix[y0:y1]
            cols = np.flatnonzero(band.any(0))
            x = -99
            for c in cols:
                if c >= x + 16:
                    x = c
                    got.append((int(x), int(y)))
            y += 16
        if best is None or len(got) < len(best):
            best = got
    assert len(best) <= limit, len(best)
    return best


def stream_frame(ix, n=8):
    """-> (n blocks of 16x16: their 2n tops, then their 2n bottoms; block list)"""
    h, w = ix.shape
    bl = blocks(ix, n)
    sheet = np.zeros((16, 16 * n), np.uint8)
    for k, (x, y) in enumerate(bl):
        for yy in range(max(0, -y), min(16, h - y)):
            for xx in range(max(0, -x), min(16, w - x)):
                sheet[yy, k * 16 + xx] = ix[y + yy, x + xx]
    data = bytearray()
    for ty in range(2):
        for tx in range(2 * n):
            data += tile_bytes(sheet[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8].reshape(-1).tolist(), 4)
    return bytes(data), bl


def kite_frames(kind):
    """17 frames at full size (8 blocks), 17 at SMALL_K (4 blocks)"""
    src = kite_pic(kind)
    k = round(48 * SS * SMALL_K)
    far = Image.new('P', (32 * SS, 32 * SS), 0)
    far.paste(src.resize((k, k), Image.NEAREST), ((32 * SS - k) // 2,) * 2)
    pics, frames = [], []
    for im, w, n in ((src, 48, 8), (far, 32, 4)):
        for i in range(N_ANG):
            ix = vote(im.rotate(-i * 360 / 64., Image.NEAREST, center=(w / 2 * SS, w / 2 * SS), fillcolor=0), w, w)
            pics.append(ix)
            frames.append(stream_frame(ix, n))
    return pics, frames


# ---- the pilot
_hand = [0, 0]


# ------------------------------------------------------------------ people
# Pixel-true limbs: each is a tapered capsule lit from the upper left, with a
# line of its own deep tone where it crosses the body. The heads are the cast's
# (tools/cast.py), sprites of their own with colours of their own: see HEADS.
# 1 ink 2 skin 3 shade 4 pale yellow 5 jersey 6 jersey shade 7 trim 8 deep skin
# 9 lit skin 10 white 11 steel 12 yellow 13 rust 14 jersey light 15 amber
# (2, 3, 5-9, 14: from the player's own colours, by pilot_colours in ev_kite.s; the rest is the reel's, the duck's
# and the straw hat's)
P_GUY = H(['#000000', '#1c1420', '#f0b48c', '#c87c5c', '#fcf0a0', '#f87028', '#b83c20', '#f8f8f8', '#8c4838',
           '#fcd8b4', '#fcfcf4', '#9cb0d0', '#f8d020', '#a05c3c', '#fca860', '#d87818'])
SKIN, CLOTH = (9, 2, 3, 8), (14, 5, 6, 6)


class Guy:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.a = np.zeros((h, w), np.uint8)
        self.yy, self.xx = np.mgrid[0:h, 0:w] + .5
        self.crease = CLOTH, 6, 8                               # what a limb's line is over cloth, over skin

    def limb(self, p0, p1, r0, r1, tones, seam=True, dark=0.):
        (x0, y0), (x1, y1) = p0, p1
        dx, dy = x1 - x0, y1 - y0
        L2 = max(1e-6, dx * dx + dy * dy)
        t = np.clip(((self.xx - x0) * dx + (self.yy - y0) * dy) / L2, 0, 1)
        r = r0 + (r1 - r0) * t
        ox, oy = self.xx - x0 - t * dx, self.yy - y0 - t * dy
        q = np.hypot(ox, oy) / r
        m = q < 1
        l = -(ox * .62 + oy * .74) / r - dark
        v = np.where(l > .42, tones[0], np.where(l > -.28, tones[1], np.where(l > -.80, tones[2], tones[3])))
        if seam:                                                # where it lies over the body: a line on the shade side
            ring = ((np.hypot(ox - .75, oy - .75) / r) < 1) & ~m & (self.a > 0)
            cloth, c, k = self.crease
            self.a[ring] = np.where(np.isin(self.a[ring], cloth), c, k)
        self.a[m] = v[m]
        return m

    def stamp(self, rows, x, y, key=None, flip=False):
        for j, r in enumerate(rows):
            for i, ch in enumerate(r[::-1] if flip else r):
                xx, yy = int(x) + i, int(y) + j
                if ch != '.' and 0 <= xx < self.w and 0 <= yy < self.h:
                    self.a[yy, xx] = CH[ch]

    def dot(self, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h and self.a[y, x]:
            self.a[y, x] = c

    def cell(self, ink=1):
        m = self.a > 0
        f = self.a > 1                                          # (stamps bring their own ink)
        n = np.zeros_like(m)
        n[1:] |= f[:-1]
        n[:-1] |= f[1:]
        n[:, 1:] |= f[:, :-1]
        n[:, :-1] |= f[:, 1:]
        o = self.a.copy()
        o[n & ~m] = ink
        return o


CH = dict(k=1, s=2, S=3, h=4, c=5, C=6, t=7, d=8, l=9, w=10, g=11, y=12, m=13, L=14, o=15)
REEL = ['.kk.......kk.', 'kLck.....kLck', 'kcckkkkkkkcck', 'kcckwwwwwkcck', 'kcCkwgwgwkcCk', 'kcCkwwwwwkcCk', 'kcCkgwgwgkcCk', 'kcCkkkkkkkcCk', 'kCCk.....kCCk', '.kk.......kk.']
FIST = ['.ks.', 'klss', 'kssS', '.sS.']
def rad(a):
    a = math.radians(a)
    return math.sin(a), math.cos(a)


# The pilot's head: a pose is (yaw, pitch, roll, face) for headkit; no face named = their own look, which is half the
# likeness, so it's what they wear whenever nothing's going on. It carries no neck: the body has one, and the line under
# the jaw is where they meet, so there's no seam to show.
HS = 8.0                          # pixels a unit
HEADS = dict(own=(35, 0, 3, None), up=(38, -20, 4, None), grit=(35, -10, 8, 'ow'), lean=(36, -14, 12, None), hard=(35, -6, 22, 'ow'),
             drag=(32, -8, 10, 'yell'), air=(34, -18, -10, 'yell'), run=(32, -4, -6, 'yell'), fall=(28, -14, 40, 'yell'), butt=(28, 6, 10, 'oh'),
             sad=(30, 18, -4, 'flat'), shrug=(15, 0, 10, 'gulp'), cheer=(32, -16, 6, 'laugh'), zap=(24, 0, 0, 'flat'))
HEAD_ID = list(HEADS)
HEAD_PY = 23                      # the line of a head's 32x32 that sits on the neck


def bald(w):
    """somebody without a neck"""
    w = copy.copy(w)
    w.neck = -1.
    return w


def spectacles(a, q, cx, cy, s):
    """the kit draws glasses at this size as a line over the eyes, which reads as eyebrows: rims all the way round, a bridge
    and an arm back to the ear"""
    from PIL import ImageDraw
    m = Image.new('L', a.shape[::-1], 0)
    d = ImageDraw.Draw(m)

    def see(x, y, z):
        v = q @ np.array((x, y, z))
        return int(round(cx + v[0] * s - .5)), int(round(cy - v[1] * s - .5))
    for sx in (-1, 1):
        x0, y0 = see(sx * .37, .05, .86)
        k = max(1, int(round(2.6 * (1 if sx < 0 else .62))))
        t = q[1, 0] * s * .3                                    # (they tilt with the head)
        pts = [(x0 - k, y0 - 2 + t), (x0 + k, y0 - 2 - t), (x0 + k, y0 + 2 - t), (x0 - k, y0 + 2 + t)]
        d.line([(round(u), round(v)) for u, v in pts + pts[:1]], fill=1)
    d.line([see(-.10, .08, .98), see(.12, .08, .98)], fill=1)
    d.line([see(-.68, .12, .72), see(-.98, .10, .10)], fill=1)
    m = (np.array(m) > 0) & (a > 0) & ~np.isin(a, (HK.C1, HK.C2, HK.C3, HK.TRIM))
    m &= ~((a == HK.INK) & edge(a))
    a[m] = HK.LENS


MOUTHS = dict(laugh=['.kkkkkk', 'kwwwwwk', 'kwwwwwk', 'kttttk.', '.kttk..', '..kk...'],
              yell=['.kkkkk.', 'kwwwwwk', 'kkkkkkk', 'kkttkk.', 'kttttk.', '.kkkk..'])


def mouth(a, rows, q, cx, cy, s):
    """the kit's open mouths at this size have teeth up to the nose: a row of them, a tongue, and lips round it all"""
    C_ = dict(k=HK.INK, w=HK.WHITE, t=HK.S4)
    see = lambda x, y, z: (cx + (q @ np.array((x, y, z)))[0] * s - .5, cy - (q @ np.array((x, y, z)))[1] * s - .5)
    (x0, y0), (x1, y1) = see(-.34, -.42, .86), see(.34, -.42, .86)
    t = (y1 - y0) / max(1, x1 - x0)                             # (it tilts with the head)
    mx, my = see(.03, -.44, .95)
    inside = (a > 0) & ~edge(a)
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            x = int(round(mx)) - 4 + i
            y = int(round(my + (i - (4 if t < 0 else 3)) * t)) - 1 + j
            if ch != '.' and inside[y, x]:
                a[y, x] = C_[ch]


def edge(a):
    """what's next to nothing"""
    return grow(a == 0) & (a > 0)


def big_head(i, pose):
    """person i in a pose on 64x64, the neck at (32, 44)"""
    yaw, pitch, roll, face = HEADS[pose]
    w = bald(C.CAST[i])
    cx, cy = HK.place((32, 44), HS, yaw, pitch, roll)
    open_ = MOUTHS.get(face or w.look)
    a = HK.head(w, s=HS, yaw=yaw, pitch=pitch, roll=roll, face='none' if open_ else face, W=64, H=64, cx=cx, cy=cy).copy()
    if open_:
        mouth(a, open_, HK._rot(yaw, pitch, roll), cx, cy, HS)
    if w.specs in ('wire', 'frames') and pose != 'zap':
        spectacles(a, HK._rot(yaw, pitch, roll), cx, cy, HS)
    if pose == 'zap':                                           # you can see their skull; the hat, the shades and the beard are still there
        q = HK._rot(yaw, pitch, roll)
        m = np.isin(a, (HK.S1, HK.S2, HK.S3, HK.S4))
        a[m] = HK.WHITE
        yy, xx = np.mgrid[0:64, 0:64] + .5
        see = lambda x, y, z: (cx + (q @ np.array((x, y, z)))[0] * HS, cy - (q @ np.array((x, y, z)))[1] * HS)
        on = (a > 0) & ~np.isin(a, (HK.C1, HK.C2, HK.C3, HK.TRIM))
        x0, y0 = see(0, .30, .8)
        x1, y1 = see(0, -.86, .8)
        a[on & (a == HK.INK) & (yy > y0 + 1) & (yy < y1) & (abs(xx - x0) < 6)] = HK.WHITE        # (their own eyes and mouth)
        if w.specs not in ('sport', 'big', 'visor', 'shades'):
            for ex in (-.40, .40):
                x, y = see(ex, .02, .82)
                a[on & (((xx - x) / (2.5 if ex < 0 else 2.2)) ** 2 + ((yy - y) / 2.7) ** 2 < 1)] = HK.INK
        x, y = see(0, -.30, 1.)
        a[on & (abs(xx - x) < 1.1) & (abs(yy - y) < 1.1)] = HK.INK
        x, y = (int(round(v)) for v in see(0, -.62, .86))       # teeth, right through whatever's growing there
        for d in range(-4, 4):
            for e in (-1, 0, 1, 2):
                if a[y + e, x + d]:
                    a[y + e, x + d] = HK.INK if e in (-1, 2) or d % 2 else HK.WHITE
    return a


def head_pins():
    """where the neck goes in each pose's 32x32, so everybody fits: brims, buns and all"""
    pins = {}
    for n in HEADS:
        lo, hi, top, bot = 64, 0, 64, 0
        for i in range(len(C.CAST)):
            ys, xs = np.nonzero(big_head(i, n))
            lo, hi, top, bot = min(lo, xs.min()), max(hi, xs.max()), min(top, ys.min()), max(bot, ys.max())
        assert hi - lo < 32 and top >= 44 - HEAD_PY and bot < 44 - HEAD_PY + 32, (n, lo, hi, top, bot)
        pins[n] = 32 - (lo + hi - 31) // 2
    return pins


def cast_heads(pool=None):
    """-> [person][pose] 32x32, and the pins"""
    list((pool or map)(_warm, [(i, n) for i in range(len(C.CAST)) for n in HEADS]))
    pins = head_pins()
    return [[big_head(i, n)[44 - HEAD_PY:76 - HEAD_PY, 32 - pins[n]:64 - pins[n]] for n in HEADS] for i in range(len(C.CAST))], pins


def _warm(a):
    big_head(*a)


def guy(pose, w=88, h=72, spool=True, shirt=False):
    """pose: legs ((thigh, shin), (back)), arms ((upper, fore), (back)): degrees from straight
    down, forward positive; lean; head = which of HEADS; up = feet off the ground; crank 0-3; zap = you can see the bones
    -> picture, hand, where the neck ends, what's in front of the face"""
    g = Guy(w, h)
    TH, SH, TO, UA, FA = 9.0, 9.0, 13.0, 7.4, 7.2
    (ft, fs), (bt, bs) = pose['legs']
    lean, zap = pose.get('lean', 0), pose.get('zap')
    front = np.zeros((h, w), bool)

    def leg(hx, hy, t, s):
        kx, ky = hx + rad(t)[0] * TH, hy + rad(t)[1] * TH
        return (kx, ky), (kx + rad(s)[0] * SH, ky + rad(s)[1] * SH)

    def ankle(t, s):
        return leg(0, 0, t, s)[1][1] + 1.8 * abs(math.cos(math.radians(s)))
    low = max(ankle(ft, fs), ankle(bt, bs), 4.2 if pose.get('sit') else 0)
    feet = (leg(0, 0, ft, fs)[1][0] + leg(0, 0, bt, bs)[1][0]) / 2
    hx = w / 2 + pose.get('dx', 0) - feet * pose.get('plant', 1)
    hy = h - 1.6 - low - pose.get('up', 0)
    ux, uy = rad(180 - lean)                                    # up the spine; (-uy, ux) = forward
    fx, fy = -uy, ux
    sx, sy = hx + ux * TO, hy + uy * TO
    pin = (round(sx + ux * 3.4 + .6 + pose.get('hx', 0)), round(sy + uy * 3.4 + pose.get('hy', 0)))

    def foot(p, s):
        a, b = math.cos(math.radians(s)), -math.sin(math.radians(s))
        return (p[0] - a * .8, p[1] - b * .8), (p[0] + a * 4.0, p[1] + b * 4.0)
    ends = [None, None]

    def arm(k, back):
        u, f = pose['arms'][k]
        ax, ay = sx + (1.8 if not back else -1.0) * fx - ux * 2.4, sy + (1.8 if not back else -1.0) * fy - uy * 2.4
        ex, ey = ax + rad(u)[0] * UA, ay + rad(u)[1] * UA
        px, py = ex + rad(f)[0] * FA, ey + rad(f)[1] * FA
        ends[k] = (px, py)
        if zap:
            return bone(g, [(ax, ay), (ex, ey), (px, py)])
        d = .45 if back else 0
        body = g.a.copy()
        if shirt and not back:                                  # (the arm comes out of an armhole: the strap goes over the shoulder)
            ax, ay = ax - ux * 1.6 + fx * .5, ay - uy * 1.6 + fy * .5
            was, old = np.isin(g.a, CLOTH), g.a.copy()
            m = g.limb((ax, ay), (ex, ey), 2.4, 2.2, SKIN, dark=d, seam=False)
            yy, xx = np.mgrid[:h, :w]
            al = (xx + .5 - hx) * ux + (yy + .5 - hy) * uy      # the strap: two rows of it, whatever the arm does
            q = m & was & (al > TO - 1.9)
            g.a[q] = np.where(old[q] == 6, 5, old[q])
            m &= ~q
            q = grow(m) & was & ~m & (yy < round(ay) + 1)       # the edge of the armhole, in shade
            g.a[q & (al <= TO - 1.0)] = 6
        else:
            if not back:
                g.limb((ax, ay), (ax + (ex - ax) * .3, ay + (ey - ay) * .3), 3.3, 3.2, SKIN, dark=d)      # shoulder
            m = g.limb((ax, ay), (ex, ey), 2.9, 2.2, SKIN, dark=d, seam=back)
        n = g.limb((ex, ey), (px, py), 2.5, 1.7, SKIN, dark=d)
        if shirt and back:                                      # (the far arm's behind the shirt, trim and all)
            q = np.isin(body, CLOTH + (7,))
            g.a[q] = body[q]
        if not back:
            front[m | n] = True

    def hold(rows, x, y):                                       # something in front of all that
        was = g.a.copy()
        g.stamp(rows, x, y)
        front[was != g.a] = True
    if zap:
        for p, q, r in (((hx, hy), (sx, sy), 7), ((sx, sy), (sx + ux * 5, sy + uy * 5), 4)):
            g.limb(p, q, r, r, (1, 1, 1, 1), seam=False)
        for t, s in ((bt, bs), (ft, fs)):
            k, a = leg(hx, hy, t, s)
            bone(g, [(hx, hy), k, a, foot(a, s)[1]])
        bone(g, [(hx, hy), pin])
        for i in range(4):                                      # ribs
            x, y = hx + ux * (5 + i * 2.6), hy + uy * (5 + i * 2.6)
            g.limb((x - 4, y - .6), (x + 4.4, y + .6), .7, .7, (10,) * 4, seam=False)
        arm(1, True)
        arm(0, False)
        return g.cell(), (ends[0][0] - w // 2, ends[0][1] - h), pin, front
    # back to front
    if not spool:
        arm(1, True)
        g.stamp(['.sS.', 'ssSS', 'sSSd', '.Sd.'], round(ends[1][0]) - 2, round(ends[1][1]) - 2)
    k, a = leg(hx - 1, hy, bt, bs)
    g.limb((hx - 1, hy), k, 3.6, 2.6, SKIN, dark=.5)
    g.limb(k, a, 2.7, 1.6, SKIN, dark=.5)
    g.limb(*foot(a, bs), 1.8, 1.4, SKIN, dark=.5)
    m = (hx - 1 + (k[0] - hx + 1) * .80, hy + (k[1] - hy) * .80)
    g.limb((hx - 1, hy), m, 4.2, 4.0, CLOTH, dark=.6)

    def on(al, fo, c):
        g.dot(hx + ux * al + fx * fo, hy + uy * al + fy * fo, c)
    g.limb((sx - ux * 1.5, sy - uy * 1.5), (pin[0] - .2, pin[1] - 1), 3.6, 3.1, SKIN, dark=.35)               # the neck
    if shirt:                                                   # a tank top: a plain straight one, tucked in
        g.limb((hx, hy - 1), (hx + ux * 6, hy + uy * 6), 4.7, 4.9, CLOTH, seam=False)
        g.limb((hx + ux * 5.5, hy + uy * 5.5), (sx - ux * 2.2, sy - uy * 2.2), 4.9, 5.2, CLOTH, seam=False)
        for fo, d in ((-3.4, 1.0), (-2.4, .4), (-1.4, 0), (-.4, 0), (.6, 0), (1.6, .4), (2.6, 1.0), (3.6, 1.8)):    # its neckline
            for al in np.arange(TO + 1.2 - d, TO + 5, .5):
                x, y = int(hx + ux * al + fx * fo), int(hy + uy * al + fy * fo)
                if g.a[y, x] in CLOTH:
                    g.a[y, x] = 2 if fo < 2 else 9
            on(TO + .7 - d, fo, 7)
        for al, fo in ((4.6, 2.4), (5.6, 3.0), (7.4, 1.0)):      # and where it creases
            on(al, fo, 6)
    else:                                                       # the trunk: a waist, a rib cage, a chest that sticks out in front
        g.limb((hx, hy - 1), (hx + ux * 6, hy + uy * 6), 4.6, 4.9, SKIN)
        g.limb((hx + ux * 5.5, hy + uy * 5.5), (sx - ux * 1.5, sy - uy * 1.5), 5.0, 5.9, SKIN, seam=False)
        g.limb((sx - ux * 3.2 + fx * 1.6, sy - uy * 3.2 + fy * 1.6), (sx - ux * 2.6 + fx * 2.0, sy - uy * 2.6 + fy * 2.0), 4.5, 4.5, SKIN, seam=False)
        for fo in (.6, 1.6, 2.6, 3.6, 4.6):                     # under the chest
            on(TO - 6.6 - (fo > 3) * -.6, fo, 3)
        for al, fo, c in ((5.6, 3.0, 3), (4.8, 3.0, 3), (TO - 4.4, 3.6, 8), (5.6, .4, 9)):
            on(al, fo, c)
    k, a = leg(hx + .6, hy, ft, fs)
    bare = g.a.copy()
    g.limb((hx + .6, hy), k, 3.8, 2.8, SKIN)
    g.limb(k, a, 3.0, 1.7, SKIN)
    g.dot(k[0] + .8, k[1] + .4, 3)
    g.limb(*foot(a, fs), 2.0, 1.5, SKIN)
    m = (hx + .6 + (k[0] - hx - .6) * .82, hy + (k[1] - hy) * .82)
    g.limb((hx + .4, hy - .8), m, 4.8, 4.3, CLOTH)
    q = rad(ft)
    for i in np.arange(0, TH * .82 + 2.6, .5):                  # a stripe down the side
        g.dot(hx + 1.0 + q[0] * i, hy + 1.6 + q[1] * i, 7)
    # the waist is cut straight across: skin (or the vest) down to it, the band in the sponsor's trim, the cloth gathered under that
    al, fo = (g.xx - hx) * ux + (g.yy - hy) * uy, (g.xx - hx) * fx + (g.yy - hy) * fy
    one = max(abs(ux), abs(uy))                                 # (a line exactly one pixel thick, whichever way they lean)
    near = abs(fo) < 7
    g.a[near & (al >= WAIST + one)] = bare[near & (al >= WAIST + one)]
    on_ = near & (g.a > 1)
    g.a[on_ & (al >= WAIST) & (al < WAIST + one)] = 7
    g.a[on_ & (al >= WAIST - one) & (al < WAIST)] = 6
    k_ = on_ & (al >= WAIST + one) & (al < WAIST + 2 * one)
    g.a[k_] = np.where(np.isin(g.a[k_], CLOTH), 6, 8 if not shirt else 6)
    hand = None
    if spool:
        u, f = pose['arms'][0]
        ax, ay = sx + 1.8 * fx - ux * 2.4, sy + 1.8 * fy - uy * 2.4
        px, py = ax + rad(u)[0] * UA + rad(f)[0] * FA, ay + rad(u)[1] * UA + rad(f)[1] * FA
        bx, by = round(px + 1.5), round(py - 2)
        arm(1, True)
        hold(REEL, bx - 6, by - 6)
        hand = (bx - w // 2 + 1, by - 4 - h)
        c = pose.get('crank')
        if c is not None:                                       # the handle goes round on the near disc
            ox, oy = ((0, -4), (3, 0), (0, 4), (-3, 0))[c]
            hold(['kkk', 'kyk', 'kkk'], bx + 3 + ox, by - 2 + oy)
        arm(0, False)
        hold(FIST, round(ends[0][0]) - 2, round(ends[0][1]) - 2)
    else:
        arm(0, False)
        hold(['.ss.', 'lssS', 'ssSS', '.SS.'], round(ends[0][0]) - 2, round(ends[0][1]) - 2)
    return g.cell(), hand, pin, front


def bone(g, pts):
    for (a, b) in zip(pts, pts[1:]):
        g.limb(a, b, 2.6, 2.6, (1, 1, 1, 1), seam=False)
    for (a, b) in zip(pts, pts[1:]):
        g.limb(a, b, 1.0, 1.0, (10, 10, 10, 10), seam=False)
        for p in (a, b):
            g.limb(p, p, 1.7, 1.7, (10, 10, 10, 11), seam=False)


WAIST = 3.0                       # how far up from the hip the shorts come
ST = ((20, 6), (-14, -20))        # the stance: planted, the same in every standing frame
PILOT = [
    ('calm0', dict(legs=((12, 2), (-12, -16)), arms=((62, 112), (40, 100)), lean=-3, head='own')),
    ('calm1', dict(legs=((12, 2), (-12, -16)), arms=((64, 116), (42, 104)), lean=-5, head='up')),
    ('reel0', dict(legs=ST, arms=((52, 118), (34, 100)), lean=-10, crank=0, head='grit')),
    ('reel1', dict(legs=ST, arms=((58, 124), (40, 106)), lean=-12, crank=1, head='grit')),
    ('reel2', dict(legs=ST, arms=((52, 118), (34, 100)), lean=-14, crank=2, head='grit')),
    ('reel3', dict(legs=ST, arms=((46, 112), (30, 96)), lean=-12, crank=3, head='grit')),
    ('lean0', dict(legs=((38, 18), (6, -18)), arms=((84, 104), (72, 98)), lean=-22, plant=.8, head='lean')),
    ('lean1', dict(legs=((38, 18), (6, -18)), arms=((87, 107), (75, 101)), lean=-25, plant=.8, head='lean', hy=1)),
    ('hard0', dict(legs=((58, 38), (30, 2)), arms=((102, 106), (94, 102)), lean=-40, head='hard', plant=.7)),
    ('hard1', dict(legs=((58, 38), (30, 2)), arms=((105, 109), (97, 105)), lean=-44, head='hard', plant=.7, hy=1)),
    ('drag0', dict(legs=((52, 40), (34, 24)), arms=((98, 100), (90, 98)), lean=-18, head='drag', plant=.6)),
    ('drag1', dict(legs=((56, 46), (40, 30)), arms=((102, 104), (94, 102)), lean=-24, head='drag', plant=.6)),
    ('air0', dict(legs=((-30, -62), (-58, -96)), arms=((99, 103), (91, 99)), lean=36, up=4, hx=-2, hy=-1, head='air', plant=.35)),
    ('air1', dict(legs=((-60, -98), (-28, -58)), arms=((102, 106), (93, 102)), lean=40, up=4, hx=-2, hy=-1, head='air', plant=.35)),
    ('out0', dict(legs=((18, 0), (-16, -30)), arms=((66, 88), (50, 84)), lean=6, crank=0, head='up')),
    ('out1', dict(legs=((18, 0), (-16, -30)), arms=((70, 92), (54, 88)), lean=8, crank=2, head='up')),
    ('run0', dict(legs=((52, 6), (-36, -84)), arms=((72, 118), (50, 110)), lean=-10, head='run', plant=.5)),
    ('run1', dict(legs=((-30, -80), (50, 8)), arms=((64, 110), (56, 116)), lean=-10, head='run', plant=.5, up=1)),
    ('fall0', dict(legs=((104, 86), (78, 50)), arms=((120, 150), (-110, -140)), lean=-58, up=9, head='fall', plant=.4), 0),
    ('butt', dict(legs=((82, 70), (64, 88)), arms=((-28, -8), (-50, -20)), lean=-24, sit=1, head='butt', plant=.5), 0),
    ('sad', dict(legs=((5, 2), (-6, -8)), arms=((6, 14), (-8, 0)), lean=8, hx=1, hy=1, head='sad'), 0),
    ('shrug', dict(legs=((9, 2), (-9, -12)), arms=((36, 118), (-42, -124)), head='shrug'), 0),
    ('cheer0', dict(legs=((14, 4), (-14, -16)), arms=((106, 156), (-106, -156)), head='cheer', lean=-3), 0),
    ('cheer1', dict(legs=((44, -16), (-34, -74)), arms=((98, 140), (-98, -140)), head='cheer', up=6, plant=.5), 0),
    ('hold', dict(legs=((12, 2), (-12, -16)), arms=((122, 168), (-122, -168)), head='up'), 0),
    ('zap', dict(legs=((34, -6), (-34, 6)), arms=((112, 140), (-112, -140)), zap=1, up=3, plant=.5, head='zap'), 0),
]
PW, PH = 88, 72                   # pilot cell; feet at its bottom centre


def grow(m):
    n = m.copy()
    n[1:] |= m[:-1]
    n[:-1] |= m[1:]
    n[:, 1:] |= m[:, :-1]
    n[:, :-1] |= m[:, 1:]
    return n


def pilot_frames(pins, shirt=False):
    """-> pictures (whole), tiles (8 blocks: those over the head first), hands, and for each: where the head goes from the
    feet, which, and how many blocks are over it"""
    pics, frames, hands, necks = [], [], [], []
    for row in PILOT:
        ix, hd, pin, front = guy(row[1], PW, PH, spool=len(row) < 3, shirt=shirt)
        n = row[1]['head']
        x0, y0 = pin[0] - pins[n], pin[1] - HEAD_PY             # the head's cell
        box = np.zeros_like(front)
        box[max(0, y0):y0 + 32, max(0, x0):x0 + 32] = True
        over = grow(front) & (ix > 0) & box if n in ('air', 'cheer', 'up', 'fall') and (front & box).sum() > 12 and row[0] not in ('calm1', 'out0', 'out1') else np.zeros_like(front)
        a, b = np.where(over, ix, 0).astype(np.uint8), np.where(over, 0, ix).astype(np.uint8)
        ba = blocks(a, 4) if over.any() else []
        bb = blocks(b, 8 - len(ba))
        sheet = np.zeros((16, 128), np.uint8)
        for k, (q, (x, y)) in enumerate([(a, t) for t in ba] + [(b, t) for t in bb]):
            for yy in range(max(0, -y), min(16, PH - y)):
                for xx in range(max(0, -x), min(16, PW - x)):
                    sheet[yy, k * 16 + xx] = q[y + yy, x + xx]
        data = b''.join(tile_bytes(sheet[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8].reshape(-1).tolist(), 4) for ty in range(2) for tx in range(16))
        pics.append((ix, over, x0, y0, HEAD_ID.index(n)))
        frames.append((data, ba + bb))
        hands.append(hd or {'sad': (3, -20), 'butt': (4, -14), 'shrug': (11, -29)}.get(row[0], (8, -30)))
        necks.append((x0 - PW // 2, y0 - PH, HEAD_ID.index(n), len(ba)))
    return pics, frames, hands, necks


# ---- everything that stays in VRAM: a 128 px sheet, metasprites by name
def put(sh, name, ix, x, y, ax=None, ay=None):
    im = Image.new('P', (ix.shape[1], ix.shape[0]))
    im.putdata(ix.reshape(-1).tolist())
    sh.img.paste(im, (x, y))
    h, w = ix.shape
    if name:
        sh.obj(name, x, y, w, h, ax, ay)


def line_tiles():
    """9 steep (dx 0..8 over 8 rows) then 9 shallow: 1 = line, 2 = its shadow"""
    out_ = []
    for shallow in (0, 1):
        for m in range(9):
            t = np.zeros((8, 8), np.uint8)
            for r in range(8):
                q = min(7, m * (2 * r + 1) // 16)
                x, y = (q, r) if not shallow else (r, q)
                t[y, x] = 1
                sx, sy = (x + 1, y) if not shallow else (x, y + 1)
                if sx < 8 and sy < 8 and t[sy, sx] == 0:
                    t[sy, sx] = 2
            out_.append(t)
    return out_


def goose():
    """32x16 Canada goose flying left, without its near wing: long black neck, white chin strap, pale breast"""
    p = Pen(32, 16)
    p.poly([(24, 6.6), (31.4, 6), (30.6, 9.4), (25, 10.4)], 7)  # tail
    p.poly([(23, 9.4), (28.6, 8.8), (27, 11.4), (21, 12.2)], 5)  # white under it
    p.ell(19, 8.6, 7.6, 3.9, 3)
    p.ell(18.4, 10.4, 6.8, 2.3, 4)
    p.ell(13.6, 10, 2.5, 2.0, 6)
    p.line([(14, 8.4), (10.4, 7.2), (5.4, 4.6)], 7, 3.0)
    p.ell(4.9, 4.2, 2.8, 2.4, 7)
    p.poly([(2.6, 3.4), (.2, 5.0), (2.8, 5.8)], 15)
    p.ell(5.6, 5.6, 1.5, 1.3, 5)
    a = p.cell()
    for x, y in ((4, 2), (5, 2), (7, 4), (8, 5), (9, 5), (10, 6), (11, 6)):   # sun along the crown and neck
        if a[y, x] == 7:
            a[y, x] = 15
    return a


def wing(k):
    """16x16, the near wing (and a sliver of the far one): up, sweeping, down, folding; root at (6, 13 or 2)"""
    p = Pen(16, 16)
    if k == 0:
        p.poly([(1, 14), (5, 13), (8, 1), (5, 2.6)], 2)
        p.poly([(3, 14), (12.6, 14.4), (15, 3), (13.4, .6), (8.8, 5)], 3)
        p.poly([(9, 5), (13.4, .6), (15, 3), (14, 8), (11.4, 8.6)], 2)
        p.line([(4.4, 13), (9.4, 5.4)], 4, 1.4)
    elif k == 1:
        p.poly([(2, 9), (13, 9.4), (15.6, 5.4), (14, 3.4), (7, 5)], 3)
        p.poly([(11, 4.4), (14, 3.4), (15.6, 5.4), (14.2, 8), (12, 8)], 2)
        p.line([(3, 8.2), (8, 5.6)], 4, 1.2)
    elif k == 2:
        p.poly([(2, 2), (12, 1.6), (14.6, 12), (13, 15), (8.4, 11)], 3)
        p.poly([(8.6, 11), (13, 15), (14.6, 12), (13.6, 8), (10.4, 8.4)], 2)
        p.line([(3.4, 3), (8.6, 10)], 4, 1.4)
    else:
        p.poly([(2, 5), (12, 4.6), (15.6, 8), (14.4, 9.8), (7, 9)], 3)
        p.poly([(11, 6), (15.6, 8), (14.4, 9.8), (10.4, 9.4)], 2)
        p.line([(3, 5.6), (10, 6)], 4, 1.2)
    return p.cell()


def plane(k):
    """40x24 little red seaplane flying right; k = propeller"""
    p = Pen(40, 24)
    p.poly([(4, 9), (12, 8), (30, 7), (34, 10), (33, 14), (24, 16), (12, 14)], 8)
    p.poly([(12, 13), (33, 13), (24, 16)], 9)
    p.poly([(4, 9.4), (2, 3), (7, 3), (11, 9)], 10)
    p.poly([(18, 8), (20, 4), (27, 4.4), (29, 8)], 12)
    p.rect(23, 4, 24, 8, 8)
    p.ell(24.6, 6.4, 1.5, 1.6, 4)                               # the pilot, unimpressed
    p.poly([(14, 10), (25, 10), (22, 13), (11, 13)], 10)
    p.line([(17, 15), (16, 19)], 15, 1.2)
    p.line([(26, 15), (27, 19)], 15, 1.2)
    p.poly([(11, 18.6), (33, 18.6), (30, 21.6), (14, 21.6)], 5)
    p.ell(35, 11, 1.4, 1.6, 10)
    if k:
        p.line([(36.6, 4), (36.6, 18)], 6, 1.1)
    else:
        p.line([(36.6, 7.6), (36.6, 14.4)], 15, 1.6)
    return p.cell()


def banner(text):
    """96x16 towed banner"""
    from font import G as GL
    a = np.zeros((16, 96), np.uint8)
    for x in range(1, 95):
        y = 1 + (1 if (x // 8) % 3 == 1 else 0)
        a[y:y + 13, x] = 5
        a[y, x] = a[y + 12, x] = 8
        a[y + 11, x] = 6
    x = (96 - len(text) * 6) // 2 + 1
    for ch in text:
        for yy, r in enumerate(GL[ch]):
            for xx, c in enumerate(r):
                if c == '#':
                    dy = 1 if ((x + xx) // 8) % 3 == 1 else 0
                    a[4 + yy + dy, x + xx] = 9
        x += 6
    a[1:15, 0] = a[1:15, 95] = 1
    return a


CAN = [['.kkk....', 'kgggk...', 'kwyok...', 'kwyok...', 'kwwgk...', '.kkk....'], ['kkkkkk..', 'kwwwwgk.', 'kwyyygk.', 'koooogk.', 'kkkkkk..']]      # held, and tipped up
BARE = (2, 3, 4, 5)               # the friend's all in the colours of a head: skin,
TANK = (9, 10, 11, 11)            # and for those who keep a shirt on, a tank top the colour of their hat (or KT_TANK's)


def floater(k, shirt=False):
    """32x24 friend from the duck up, but for the head: 0 chill, 1 sip, 2 HEY!, 3 wrapped in string"""
    g = Guy(32, 30)
    g.crease = TANK, 11, 5
    hand = [(25.5, 21), (22.5, 13.5), (30, 3), (20, 26)][k]
    back = [(3.5, 14.5), (3, 23), (2, 3), (11, 26)][k]
    elbow = [(21.5, 22.5), (25.5, 18.5), (25.5, 13), (22, 22)][k]
    bel = [(5, 20.5), (6.5, 20), (5.5, 13), (8, 21)][k]
    for a, b, r0, r1 in (((10, 17.5), bel, 2.8, 2.4), (bel, back, 2.4, 1.9)):
        g.limb(a, b, r0, r1, BARE, dark=.45)
    g.limb((14.5, 29), (14.5, 18.8), 6.8, 5.4, TANK if shirt else BARE)
    if shirt:
        for x in range(9, 21):                                  # its neckline: a scoop, with a trim
            y = 17 - int(round(((x - 14.5) / 5.) ** 2 * 2.4)) + (1 if k == 2 else 0)
            for yy in range(12, y):
                if g.a[yy, x] in TANK:
                    g.a[yy, x] = 3 if x < 16 else 4
            g.dot(x, y, 12)
    else:
        for x, y, c in ((16, 20, 4), (17, 21, 4), (18, 21, 4), (19, 20, 4)):
            g.dot(x, y, c)
    if k != 2:
        g.limb((14.5, 18), (15, 14.5), 3.2, 3.0, BARE, dark=.4)
    g.limb((18.5, 18), elbow, 3.0, 2.4, BARE)
    g.limb(elbow, hand, 2.4, 1.9, BARE)
    x, y = round(hand[0]) - 1, round(hand[1]) - 1
    for x, y in [(x, y)] + [(round(back[0]) - 2, round(back[1]) - 1)] * (k == 0):
        for j, r in enumerate(['33.', '234', '.44']):
            for i, ch in enumerate(r):
                if ch != '.' and 0 <= x + i < 32:
                    g.a[y + j, x + i] = int(ch)
    if k == 3:                                                  # a friend, professionally wrapped
        for n, y0 in enumerate((17, 20, 23, 26)):
            for x in range(32):
                y = y0 + round((16 - x) * .14 + .8 * math.sin(x / 5. + n))
                if 0 <= y < 30 and g.a[y, x] > 1:
                    g.a[y, x] = 14
                    if y + 1 < 30 and g.a[y + 1, x] > 1:
                        g.a[y + 1, x] = 5
    return g.cell()[:24]


TANKS = {'COOL SHADES': ('#f8d850', '#d8a028', '#a06818', '#fcf4c8'), 'THE BOB': ('#f07878', '#c84458', '#882840', '#fce0d8'), 'SILVER BUN': ('#70c8c0', '#3890a0', '#205c78', '#e0f8f0')}
FLOAT = [('own', 15, 15, 0), ('up', 14, 14, 0), ('run', 15, 16, 1), ('shrug', 15, 15, 0), ('drag', 15, 15, 0)]      # k_pal -> which head, the neck, arms before it


def duck():
    """48x24 inner tube with ideas above its station (the pilot's palette)"""
    Y = (4, 12, 15, 13)
    g = Guy(48, 24)
    g.limb((9, 13), (3.6, 4.6), 4.2, 1.3, Y)
    g.limb((8.6, 15.6), (35.4, 15.6), 6.8, 6.8, Y)
    g.limb((36, 14), (38.6, 7.5), 6.4, 4.6, Y, seam=False)
    g.limb((38.8, 6.4), (39.6, 6.4), 5.4, 5.2, Y, seam=False)
    g.a[8:11, 11:31][g.a[8:11, 11:31] > 0] = 15                 # the seat
    g.a[8, 11:31] = 0
    g.stamp(['.hhhhyyy...', 'hyyyyyyyyo.', 'oyyyyyyyyoo', '.ooyyyyyoo.', '...ooooo...'], 13, 13)      # a wing
    g.stamp(['.kk', 'kwk', 'kkk', '.k.'], 39, 4)
    g.stamp(['kkk..', 'oyyok', 'ooooo', 'mmmk.', 'kk...'], 43, 5)
    g.stamp(['.oo.'], 40, 9)
    o = g.cell()
    o[22:] = np.where(o[22:] > 0, np.array([[11, 10], [10, 11]] * 1)[:, np.arange(48) // 3 % 2], 0)     # sits in the water
    return o


HAT = ['.........kkkkkk.........', '.......kkhhyyyykk.......', '......khhyyyyyyook......', '......khyyyyyyyyok......', '.....khhyyyyyyyyook.....',
       '.....khyyyyyyyyyyok.....', '.....kommmmmmmmmmmk.....', '..kkkkommmmmmmmmmmkkkk..', '.khhhhkkkkkkkkkkkkyyyok.', 'khhyyyyyyyyyyyyyyyyyyook',
       'koyyoyyyoyyyoyyyoyyooook', '.kkoooooooooooooooookkk.', '...kkkkkkkkkkkkkkkkkk...']


def hat():
    g = Guy(24, 16)
    g.stamp(HAT, 0, 3)
    return g.a


def splash(k):
    """a crown of water: up, open, and falling back in a ring (P_FX)"""
    W = (1, 3, 4, 5)
    g = Guy(32, 32)
    if k < 2:
        arms = [((16, 29), (16, 19), 5, 2.2), ((12, 29), (7, 21), 3.4, 1.4), ((20, 29), (25, 21), 3.4, 1.4)] if k == 0 else \
               [((16, 29), (17, 7), 3.6, 1.3), ((12, 29), (9, 11), 3.2, 1.2), ((20, 29), (24, 12), 3.2, 1.2), ((9, 30), (2.5, 19), 2.8, 1.1), ((23, 30), (29.5, 20), 2.8, 1.1)]
        for a, b, r0, r1 in arms:
            g.limb(a, b, r0, r1, W, seam=False)
        drops = [(16, 13, 1.4), (5, 16, 1.2), (27, 17, 1.2)] if k == 0 else [(18, 3, 1.6), (7, 6, 1.4), (26, 7, 1.4), (1.8, 14, 1.2), (30, 15, 1.2)]
    else:
        drops = [(6, 18, 1.4), (13, 10, 1.3), (20, 12, 1.4), (27, 19, 1.3), (16, 22, 1.2)]
    for x, y, r in drops:
        g.limb((x, y), (x, y + 1), r, r, W, seam=False)
    ww = (9, 13, 15.4)[k]
    q = ((g.xx - 16) / ww) ** 2 + ((g.yy - 29) / 2.8) ** 2
    if k < 2:
        g.a[(q < 1) & (g.yy > 28)] = 4
        g.a[(q < .7) & (g.yy > 29)] = 3
    else:
        g.a[(q < 1) & (q > .45)] = 3
        g.a[(q < 1) & (q > .72) & (g.yy < 29)] = 1
    return g.cell(ink=5)


CURL1 = ['...............11111....', '.............111...111..', '.............11.....11..', '.............11.33..11..', '..............1133..11..', '...................111..',
         '1111..............111...', '..1111111......11111....', '......11111111111.......', '........................', '...33333................', '......333333333333......',
         '..............33333.....', '........................', '........................', '........................']
CURL2 = ['..............1111......', '.............11..11.....', '..............11..1.....', '1111.............11.....', '..11111111111111111.....', '......1111111111........',
         '........................', '........................']


def fxbits():
    """name -> index picture (P_FX)"""
    o = {}
    # three curls of wind, each its own shape, with a blue under-edge so they read on cloud and sky alike
    p = Pen(32, 16)
    p.line([(0, 10.6), (9, 11.4), (18, 11), (24, 9), (27.6, 6)], 1, 1.9)
    p.arc(23.6, 5.4, 4.6, 4.2, 150, 390, 1, 1.9)
    p.arc(22.6, 5.6, 2.2, 1.8, 20, 200, 3, 1.3)
    p.line([(4, 14), (13, 14.2), (20, 13.4)], 3, 1.3)
    o['gust0'] = shadow(p.cell(outline=False), 5)
    o['gust1'] = shadow(small(CURL1), 5)
    o['gust2'] = shadow(small(CURL2), 5)
    p = Pen(16, 8)
    p.line([(0, 3), (15, 2.6)], 1, 1.4)
    p.line([(4, 6), (12, 5.8)], 3, 1.0)
    o['streak'] = shadow(p.cell(outline=False), 4)
    # a whitecap: a curling lip, its shadow, foam trailing off it
    for n, rows in (('cap0', ['................', '......111.......', '....11113311....', '..1113..44111...', '.113.....55.11..', '.....3311.......', '..44....3334....', '................']),
                    ('cap1', ['................', '.......111......', '.....111133.....', '...11134.4411...', '..13.......111..', '.....113........', '....44..3344....', '................'])):
        o[n] = small(rows)
    return o


def hoop():
    """one turn of the updraft: a flat golden hoop, near side fat and bright, far side thin and dark (P_FX)"""
    p = Pen(64, 16)
    p.arc(31.5, 7, 28.5, 5, 180, 360, 9, 2.0)                   # far side
    p.arc(31.5, 7.6, 29, 5.4, 0, 180, 9, 4.6)                   # near side: a dark edge under it
    p.arc(31.5, 7.0, 29, 5.2, 2, 178, 8, 3.0)
    p.arc(31.5, 6.6, 28.6, 5.0, 100, 160, 11, 1.6)              # lit from the upper left
    return p.cell(outline=False)


def shadow(a, c):
    b = a.copy()
    h, w = a.shape
    for y in range(h - 1):
        for x in range(w):
            if a[y, x] in (1, 3) and a[y + 1, x] == 0:
                b[y + 1, x] = c
    return b


SMALL = {                                                       # 8x8, P_FX unless noted
    'glint0': ['........', '........', '..1111..', '........', '.3....3.', '........', '........', '........'],
    'glint1': ['........', '........', '........', '.111111.', '........', '..3333..', '........', '........'],
    'leaf0': ['........', '...67...', '..6667..', '.66676..', '.6676...', '..77....', '.7......', '........'],
    'leaf1': ['........', '........', '.66.....', '.6667777', '..667666', '....666.', '........', '........'],
    'drop0': ['...1....', '...1....', '..131...', '.13331..', '.13341..', '..141...', '........', '........'],
    'drop1': ['........', '........', '...1....', '..131...', '...1....', '........', '........', '........'],
    'star0': ['...f....', '..f8f...', 'fff8fff.', 'f88888f.', '.f888f..', '.f8f8f..', '.ff.ff..', '........'],
    'star1': ['........', '...8....', '..8b8...', '.8bbb8..', '..8b8...', '...8....', '........', '........'],
    'star2': ['........', '........', '...8....', '..8b8...', '...8....', '........', '........', '........'],
    'fluff0': ['.1..1.1.', '..1b11..', '11bbb11.', '..bbb...', '11bbb11.', '..1b11..', '.1.c..1.', '...c....'],
    'fluff1': ['..1.1...', '.1b1b1..', '..bbb...', '.1b1b1..', '..1c1...', '...c....', '...c....', '........'],
    'needle0': ['11111111', '12222221', '12222221', '.122221.', '.122221.', '..1221..', '..1221..', '...11...'],
    'icon': ['...2....', '..2a2...', '.2aab2..', '2aa8882.', '.28892..', '..282...', '...2.2..', '..2.2...'],
    'iconx': ['........', '2a2.2a2.', '.2a2a2..', '..2a2...', '.2a2a2..', '2a2.2a2.', '........', '........'],
    'pupil': ['.fff....', 'f1fff...', 'fffff...', 'fffff...', '.fff....', '........', '........', '........'],
    'zz': ['........', '11111...', '...1....', '..1.....', '.1......', '11111...', '........', '........'],
}


ROW11 = {
    'puff0': ['........', '...99...', '..9889..', '.98bb89.', '.98bb89.', '..9889..', '...99...', '........'],
    'puff1': ['........', '........', '...99...', '..9b89..', '..9889..', '...99...', '........', '........'],
    'feather0': ['......1.', '....1c1.', '...1cd1.', '..1cd1..', '.1cd1...', '.1d1....', '.d......', 'd.......'],
    'feather1': ['........', '.1111...', '1ccccc1.', '.1dddddd', '..1111..', '........', '........', '........'],
}


def alert():
    """16x16 yellow road-sign diamond with a goose-sized '!' on it (P_FX)"""
    p = Pen(16, 16)
    p.poly([(8, .8), (15.2, 8), (8, 15.2), (.8, 8)], 8)
    p.poly([(15.2, 8), (8, 15.2), (5, 12.2), (11.8, 7)], 9)
    p.poly([(8, 3), (12.4, 7.6), (8, 12.6), (3.6, 7.6)], 8)
    a = p.cell()
    a[4:9, 7:9] = 15
    a[10:12, 7:9] = 15
    return a


FAR = (['........', '........', '.22..22.', '2..22..2', '........', '........', '........', '........'],
       ['........', '........', '........', '..2222..', '22....22', '........', '........', '........'])


def small(rows):
    return np.array([[int(c, 16) if c != '.' else 0 for c in r] for r in rows], np.uint8)


def tailbits():
    """8x8 tail pieces for the three kites: bow, sock, pizza slice (P_KITE)"""
    r = []
    r.append(small(['........', '.11..11.', '16611661', '16666661', '17711771', '.11..11.', '........', '........']))
    r.append(small(['..1111..', '..1dd1..', '..1881..', '..1dd1..', '.18881..', '1dd881..', '.1111...', '........']))
    r.append(small(['11111111', '1ffffff1', '.144441.', '.142441.', '..1441..', '..1421..', '...11...', '........']))
    r.append(small(['..11....', '.1661...', '.16671..', '..1661..', '.17661..', '.1771...', '..11....', '........']))
    return r


def gauge():
    """96x16: slack (blue, droopy) - green - orange - red (about to go)"""
    a = np.zeros((16, 96), np.uint8)
    a[4:15, 0:96] = 1
    a[5:14, 1:95] = 10
    a[6:13, 2:94] = 15
    for x in range(3, 93):
        t = (x - 3) / 90
        c, c2 = (3, 4) if t < .20 else (5, 6) if t < .70 else (7, 7) if t < .86 else (8, 9)
        a[7:12, x] = c
        a[11, x] = c2
        a[7, x] = 2 if c == 5 and x % 2 else c
    for t in (.20, .70, .86):
        a[6:13, 3 + int(t * 90)] = 1
    for x in range(82, 92, 3):                                  # hazard stripes
        for y in range(7, 12):
            if x + (y - 7) // 2 < 93:
                a[y, x + (y - 7) // 2] = 9
    a[4, 0] = a[4, 95] = a[14, 0] = a[14, 95] = 0
    return a


def windsock(k):
    """24x16 orange and white windsock, hung from (1,3): limp .. bar-taut"""
    p = Pen(24, 16)
    ang = (82, 52, 24, 2)[k]
    ln = (12, 15, 18, 20)[k]
    x, y = 2.0, 3.4
    n = 5
    for i in range(n):
        a = math.radians(ang + (6 * math.sin(i * 1.4) if k < 3 else 0))
        nx, ny = x + math.cos(a) * ln / n, y + math.sin(a) * ln / n
        w0, w1 = 2.9 - i * .3, 2.9 - (i + 1) * .3
        ux, uy = -math.sin(a), math.cos(a)
        p.poly([(x + ux * w0, y + uy * w0), (nx + ux * w1, ny + uy * w1),
                (nx - ux * w1, ny - uy * w1), (x - ux * w0, y - uy * w0)], 7 if i % 2 == 0 else 2)
        x, y = nx, ny
    return p.cell()


def fish(k):
    p = Pen(24, 16)
    p.ell(11, 8, 7, 4, 4)
    p.ell(11, 9.4, 6, 2.4, 3)
    p.poly([(17, 8), (23, 4 + k * 2), (22, 8), (23, 13 - k * 2)], 5)
    p.poly([(9, 4), (14, 2), (14, 5)], 5)
    p.ell(7, 6.8, 1.9, 1.9, 1)
    p.ell(6.6, 7, .9, .9, 15)
    p.line([(4.4, 10), (7, 10.6)], 15, .9)
    a = p.cell(outline=False)
    m = a > 0
    n = np.zeros_like(m)
    n[1:] |= m[:-1]
    n[:-1] |= m[1:]
    n[:, 1:] |= m[:, :-1]
    n[:, :-1] |= m[:, 1:]
    a[n & ~m] = 15
    return a


TREE_X, TREE_Y = 256 - 78, BANK_Y - 98
MOUTH = (200, 127)                # the 48x32 patch chew() covers


def chew(k):
    """The tree with its jaws shut: 48x32 of cheeks and gritted teeth (P_BIRD); what's stuck in them is a tail's knots"""
    def tree(maw):
        c = canvas(256, 256)
        spruce(c, random.Random(21), 222, BANK_Y + 1, maw=maw)
        return c
    was, c = tree(True), tree(False)
    R = random.Random(3)
    for sx in (-16, 16):                                        # cheeks: packed, and proud of it
        leaves(c, R, 'mon', [(222 + sx, 141, 8.5, 7)], sun=(-.7, -.7), base=1, span=3, gap=4, lo=0, hi=4)
    y0, x0 = MOUTH[1], MOUTH[0]
    q = np.s_[y0:y0 + 32, x0:x0 + 48]
    a = np.array([7, 15, 13, 11, 14, 14], np.uint8)[np.clip(c.lev[q], 0, 5)]
    hit = np.zeros((32, 48), bool)

    def dot(x, y, v):
        if 0 <= x < 48 and 0 <= y < 32:
            a[y, x], hit[y, x] = v, True
    for x in range(3, 42):                                      # a grin from ear to ear, clamped shut
        u = (x - 22) / 19
        y = int(round(15.5 - 4.5 * u * u))
        h = 3 if abs(u) < .55 else 2 if abs(u) < .85 else 1
        saw = (0, 1, 1, 0, -1, -1)[x % 6] if h > 1 else 0
        for d in range(-h, h + 1):
            dot(x, y + d, 5)
        dot(x, y - h - 1, 1)
        dot(x, y + h + 1, 1)
        dot(x, y + saw, 1)
        if x % 6 == 0 and h > 1:
            for d in range(1, h + 1):
                dot(x, y + d, 1)
        if x % 6 == 3 and h > 1:
            for d in range(-h, 0):
                dot(x, y + d, 1)
    for x, y, v in ((2, 10, 1), (1, 9, 1), (42, 10, 1), (43, 9, 1), (3, 10, 1), (41, 10, 1)):
        dot(x, y, v)
    same = (was.mat[q] == c.mat[q]) & (was.lev[q] == c.lev[q]) & ~hit
    same[:-1] &= same[1:]                                       # it chews, a pixel up and down: the open mouth must not show
    a[same | ((c.mat[q] == 0) & ~hit)] = 0
    return a


def button(ch):
    """16x16: the pad's button, as the cards draw it (P_FX)"""
    from font import G as GL
    p = Pen(16, 16)
    p.ell(8, 8, 7.2, 7.2, 9)
    p.ell(7.6, 7.4, 6.4, 6.2, 8)
    a = p.cell()
    a[2, 5:9] = a[3, 3:6] = a[4, 3] = 11
    for y, r in enumerate(GL[ch]):
        for x, c in enumerate(r):
            if c == '#':
                a[4 + y, 5 + x] = 15
    return a


def bolt(k):
    """16x16 of lightning, enters and leaves at x 7-8 (P_FX)"""
    pts = ([(8, 0), (4.4, 5), (10.6, 8), (7.6, 16)], [(8, 0), (11.6, 6), (4.6, 9.6), (8, 16)])[k]
    p = Pen(16, 16)
    p.line(pts, 8, 4.2)
    p.line(pts, 1, 2.2)
    q = ([(10.6, 8), (14.6, 12)], [(4.6, 9.6), (1.4, 13.6)])[k]
    p.line(q, 8, 1.4)
    return p.cell(outline=False)


CLOUD_IX = 10                     # the bank's six colours in the string's palette: whatever the light does to it, it does to these


WISP = [['................', '......000.......', '....0000011.....', '..00000001122...', '.0000001112223..', '.223322333332333', '..33333..3333...', '................'],
        ['................', '....000.........', '...000011.......', '..00001122.00...', '.0000112220012..', '322333323322233.', '..333...333333..', '................']]


def wisp(k):
    """16x8 scrap of cloud to fly through (the string's palette)"""
    return np.array([[0 if c == '.' else int(c) + CLOUD_IX for c in r] for r in WISP[k]], np.uint8)


# where the string goes into the cloud: a billow in front of it, a small one while there's hardly any way in
PUFF = [['................', '................', '................', '................', '......1111......', '....11000011....', '...1100000001...', '...10000001112..',
         '..210000011122..', '..2110001112223.', '..3221111222233.', '...33222222333..', '....443333344...', '......44444.....', '................', '................'],
        ['......111.......', '....1100011.....', '...110000001....', '...1000000011...', '..21000000112111', '.2110000011210001', '.110000001120000', '11000000011100001',
         '10000000111000011', '21000001111100112', '32110011122211223', '.3322112233322233', '..433222334433334', '...44333444.4444.', '.....44444.......', '................']]


def puff(k):
    d = (2, 0)[k]                       # (the small one's down in the bank's dark belly)
    return np.array([[min(int(c) + d, 5) + CLOUD_IX if c != '.' else 0 for c in r[:16].ljust(16, '.')] for r in PUFF[k]], np.uint8)


# the pilot from five hundred feet up: calm, hauling; the friend; what a crash costs
# (two tiles each: the body in the colours of the head, the shorts over it in the pilot's)
TINY = [['........', '........', '........', '.33333..', '..344.1.', '........', '........', '..3.4...'],
        ['........', '........', '........', '.33333..', '..344.1.', '........', '........', '....3.4.']]
SHORTS = [['........', '........', '........', '........', '........', '..Lcc...', '..c.C...', '........'],
          ['........', '........', '........', '........', '........', '...Lcc..', '...c.C..', '........']]


def tiny_head(w, k):
    """a person four pixels wide: 0, 1 the pilot, 2 the friend (only the head)"""
    a = np.array([[int(c) if c != '.' else 0 for c in r] for r in TINY[k]], np.uint8) if k < 2 else np.zeros((8, 8), np.uint8)
    x = (2, 1, 4)[k]
    top, dark = ((9, 10) if w.hat else (6, 7))
    y = 1 if k == 2 else 0
    a[y, x:x + 3] = top, top, dark
    a[y + 1, x:x + 3] = top, top if w.hat else 3, 3 if not w.hat else dark
    a[y + 2, x:x + 3] = 3, 3, 4
    if w.hat in ('straw', 'bush', 'bucket'):
        a[y + 1, x - 1:x + 4] = top, top, dark, dark, dark
    elif w.hat == 'back':
        a[y + 1, x - 1] = 11
    elif w.hat:
        a[y + 1, x + 3] = 11 if w.hat not in ('beanie', 'bandana') else 0
    if w.hair in ('long', 'bob', 'ponytail'):
        a[y + 2, x] = 7
        a[y + 1, x] = 7 if not w.hat else a[y + 1, x]
    if w.hair in ('long', 'ponytail') and k < 2:
        a[y + 3, x] = 7
    if w.beard:
        a[y + 2, x + 1] = 7
        if w.beard in ('full', 'big'):
            a[y + 2, x:x + 3] = 7, 7, 8
    return a


TINYDUCK = ['........', '..k.....', '.kyyo...', '..yyyyy.', '.yyyyyy.', '.oyyyyo.', '..www...', '........']
MINUS = ['..kkkkkkkkkkkkkkkkkkkk..', '.kaaaaaaaaaaaaaaaaaaaak.', 'kaaaaaaaaaaaaaaaaaaaaaak', 'kaaaaaaawwwwwaawwwwaaaak', 'kaaaaaaawwaaaawwaawwaaak', 'kaawwwwawwwwaawwaawwaaak',
         'kaawwwwaaaawwawwaawwaaak', 'kaaaaaaawwawwawwaawwaaak', 'kaaaaaaaawwwaaawwwwaaaak', 'krrrrrrrrrrrrrrrrrrrrrrk', '.krrrrrrrrrrrrrrrrrrrrk.', '..kkkkkkkkkkkkkkkkkkkk..']
BALLOON = ['.....kkkkkk.....', '...kkrrrrrrkk...', '..krrwwrrrrrrk..', '..krwwprrrrrrk..', '.krrwprrrrrrrRk.', '.krrprrrrrrrrRk.', '.krrrrrrrrrrrRk.', '.krrrrrrrrrrRRk.',
           '.krrrrrrrrrrRRk.', '..krrrrrrrrRRk..', '..kRrrrrrrRRRk..', '...kRrrrrRRRk...', '....kRRRRRRk....', '.....kkRRkk.....', '......krRk......', '......kkkk......',
           '.......ss.......', '........s.......', '........s.......', '.......s........', '......s.........', '......s.........', '.......s........', '.......s........']


def keyed(rows, key):
    return np.array([[key.get(c, 0) for c in r] for r in rows], np.uint8)


def dark15(a):
    a = np.array(a)
    a[a == 15] = 7                                              # (the birds' slate went to the tree)
    return a


def head_tiles(a):
    """32x32 -> four blocks: their tops, then their bottoms"""
    q = np.hstack([a[y:y + 16, x:x + 16] for y in (0, 16) for x in (0, 16)])
    return b''.join(tile_bytes(q[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8].reshape(-1).tolist(), 4) for ty in range(2) for tx in range(8))


def person_set(a):
    i, heads = a
    w = C.CAST[i]
    d = b''.join(head_tiles(h) for h in heads) + b''.join(tile_bytes(tiny_head(w, k).reshape(-1).tolist(), 4) for k in range(3))
    z = lz(d)
    assert unlz(z, len(d)) == d
    return z, len(d)


def people(heads, pool):
    """everybody's heads, a person at a time, in as few banks as they'll go in; then the friend's bodies"""
    lens, where, banks = [], [], [bytearray() for _ in range(4)]
    for z, size in pool(person_set, list(enumerate(heads))):
        b = min(range(4), key=lambda k: (len(banks[k]) + len(z) > 0x7000, k))
        where.append((b, len(banks[b])))
        banks[b] += z
        lens.append(len(z))
    fl = b''
    for shirt in (False, True):
        for k in range(4):
            a = floater(k, shirt)
            rows = [b''.join(tile_bytes(a[y:y + 8, x:x + 8].reshape(-1).tolist(), 4) for x in range(0, 32, 8)) for y in (0, 8, 16)]
            fl += rows[0] + rows[2] + rows[1]                   # (its feet go beside its head: two sends)
    return banks, where, size, fl


def sheet():
    """The resident sprite sheet: tiles 64.. (rows 4..31 of OBJ VRAM)"""
    sh = Sheet(224)
    names = {}
    x = y = 0

    def tile(name, ix, tx, ty):
        im = Image.new('P', (8, 8))
        im.putdata(ix.reshape(-1).tolist())
        sh.img.paste(im, (tx * 8, ty * 8))
        names[name] = 64 + ty * 16 + tx
    ty = 0
    for i, t in enumerate(line_tiles()):
        tile('LINE%d' % i, t, i % 16, ty + i // 16)
    tl = tailbits()
    for i, t in enumerate(tl):
        tile('TAIL%d' % i, t, 2 + i, 1)
    for i, (n, rows) in enumerate(SMALL.items()):
        if i < 10:
            tile(n.upper(), small(rows), 6 + i, 1)
        else:
            tile(n.upper(), small(rows), i - 10, 2)
    # rows 2-3, col 6..: streak, caps
    fx = fxbits()
    put(sh, 'streak', fx['streak'], 48, 16)
    put(sh, 'cap0', fx['cap0'], 64, 16)
    put(sh, 'cap1', fx['cap1'], 80, 16)
    put(sh, 'gust0', fx['gust0'], 96, 16)
    put(sh, 'gust1', fx['gust1'], 64, 32)
    put(sh, 'gust2', fx['gust2'], 0, 24)                        # row 3: 8x8s
    put(sh, 'alert0', alert()[:8], 24, 24, 8, 8)
    put(sh, 'alert1', alert()[8:], 40, 24, 8, 0)
    for i, rows in enumerate(FAR):
        tile('FAR%d' % i, small(rows), 7 + i, 3)
    tile('SLOT', small(['...2....', '..252...', '2225222.', '2555552.', '.25552..', '.25252..', '.22.22..', '........']), 9, 3)      # a star to come
    for k, (ax, ay) in enumerate(((6, 13), (6, 8), (6, 3), (6, 6))):  # rows 4-5
        put(sh, 'wing%d' % k, dark15(wing(k)), k * 16, 32, ax, ay)
    put(sh, 'hat', hat(), 96, 32, 12, 12)
    put(sh, 'gauge', gauge(), 0, 48, 0, 0)                      # rows 6-7
    put(sh, 'fish0', fish(0), 96, 48)
    put(sh, 'plane0', dark15(plane(0)), 0, 64)                          # rows 8-10
    put(sh, 'prop', dark15(plane(1))[:, 32:], 40, 64, -12, 12)          # the other half turn of the propeller, over the first
    put(sh, 'goose', dark15(goose()), 48, 64, 16, 8)
    for k in range(2):
        put(sh, 'sock%d' % k, windsock(k), 80 + k * 24, 64, 1, 3)
    put(sh, 'banner0', banner('SEND BUG SPRAY!'), 0, 96, 0, 8)  # rows 12-13 (never 11-12: a 16x16's lower half wraps at tile 256)
    put(sh, 'banner1', banner('HEY, NICE KITE!'), 0, 112, 0, 8)  # rows 14-15
    for k in range(2):
        put(sh, 'sock%d' % (k + 2), windsock(k + 2), 96, 96 + k * 16, 1, 3)
    names['HEADS'] = 64 + 16 * 16                               # rows 16-17: two heads, the pilot's and the friend's
    names['FRIEND'] = 64 + 18 * 16                              # rows 18-19: the friend's body: all three streamed
    for k in range(2):                                          # and row 18's other half: what's in the friend's hand, shorts for the tiny one
        tile('CAN%d' % k, keyed(CAN[k] + ['.' * 8] * (8 - len(CAN[k])), CH), 8 + k, 18)
        tile('SHORTS%d' % k, keyed(SHORTS[k], CH), 10 + k, 18)
    names['TINYPAL'] = 64 + 18 * 16 + 12
    put(sh, 'duck', duck(), 32, 152, 24, 18)
    put(sh, 'chew', chew(0), 80, 152, 0, 0)
    for k in range(3):                                          # rows 23-26
        w = splash(k)
        t = 0 if k == 1 else 8                                  # (only the tall one needs row 23: the others' is other things')
        assert not w[:t].any()
        put(sh, 'splash%d' % k, w[t:], k * 32, 184 + t, 16, 31 - t)
    h = hoop()                                                  # and the updraft's hoop, in two halves
    put(sh, 'hoop0', h[:, :32], 96, 184, 32, 8)
    put(sh, 'hoop1', h[:, 32:], 96, 200, 0, 8)
    g = Guy(24, 8)                                              # what the pilot throws on the deck
    g.stamp(['...mmmmmmmmmmmmmmm......', 'mmmmmmmmmmmmmmmmmmmmmmm.', '..mmmmmmmmmmmmmmmmmmmmmm', '......mmmmmmmmmmmm......'], 0, 0)
    put(sh, 'shade', g.a, 0, 88, 12, 2)                         # row 11: only 8x8s
    for i, (n, rows) in enumerate(ROW11.items()):
        tile(n.upper(), small(rows), 4 + i, 11)
    # -- what flies at the kite, and what the pad is asked for
    put(sh, 'keya', button('A'), 64, 80, 8, 8)                  # rows 10-11
    put(sh, 'keyb', button('B'), 80, 80, 8, 8)
    put(sh, 'bolt0', bolt(0), 96, 80, 8, 0)
    put(sh, 'bolt1', bolt(1), 112, 80, 8, 0)
    fx = {'k': 15, 'a': 10, 'R': 9, 'r': 14, 'w': 1, 'b': 13, 'f': 15}
    put(sh, 'minus', keyed(MINUS + ['.' * 24] * 4, dict(k=1, a=2, r=3, w=8)), 0, 176, 12, 6)   # rows 22-23 (P_KITE's red)
    names['TINY0'] = 64 + 27 * 16 + 2                           # (streamed)
    tile('TINYDUCK', keyed(TINYDUCK, dict(CH, w=10)), 4, 27)
    put(sh, 'puff_s', puff(0), 64, 176, 8, 8)                   # rows 22-23
    put(sh, 'puff_b', puff(1), 80, 176, 8, 8)
    put(sh, 'wisp0', wisp(0), 40, 216, 8, 4)
    put(sh, 'wisp1', wisp(1), 56, 216, 8, 4)
    ball = keyed(BALLOON, {'k': 1, 'r': 2, 'R': 3, 'w': 8, 'p': 14, 's': 9})
    put(sh, None, ball[:8], 72, 216)                            # a round one: two rows of two, side by side, and its string
    put(sh, None, ball[8:16], 88, 216)
    put(sh, None, ball[16:, 4:12], 104, 216)
    sh.obj('ball0', 72, 216, 16, 8, 8, 8)
    sh.obj('ball1', 88, 216, 16, 8, 8, 0)
    sh.obj('ball2', 104, 216, 8, 8, 4, -8)
    return sh, names


def frame_tables(name, frames, cx, cy):
    """8 (dx, dy) pairs a frame; dx = $80 ends the list early"""
    lines = ['%s:' % name]
    for _, bl in frames:
        row = []
        for (x, y) in bl:
            assert -127 < x - cx < 127
            row += ['$%02X' % ((x - cx) & 255), '$%02X' % ((y - cy) & 255)]
        row += ['$80', '$00'] * (8 - len(bl))
        lines.append('    .byte ' + ', '.join(row))
    return lines


def words(meta):
    """metasprites as words (dx, dy, tile | attr << 8, size; ends $8000): the event's own fast emitter"""
    def f(m):
        v = [int(t.strip().lstrip('$'), 16) for t in m.group(1).split(',')]
        x, y = [(a ^ 128) - 128 & 0xFFFF for a in v[:2]]
        return '.word $%04X, $%04X, $%04X, %d' % (x, y, v[2] | v[3] << 8, v[4])
    return re.sub(r'\.byte ((?:\$\w\w, ){4}\d)', f, meta).replace('.byte $80', '.word $8000')


# how the valley's light goes as the kite climbs: noon, golden hour, dusk, lamps
SUNSET = {'glow': [(0, None), (3, ['#90a8dc', '#e4b8b8', '#fcc488', '#fce8a0']), (5, ['#6060ac', '#b468a0', '#f07c5c', '#fcc060']), (7, ['#24246c', '#4c3480', '#94406c', '#e07c4c'])]}


def dusk_colour(c, t):
    for i, d in enumerate(DAY['glow']):
        if c == snap(hexrgb(d)):
            k = [(a, hexrgb(q[i]) if q else hexrgb(d)) for a, q in SUNSET['glow']]
            for (a, p), (b, q) in zip(k, k[1:]):
                if a <= t <= b:
                    return tuple(int(u + (v - u) * (t - a) / (b - a)) for u, v in zip(p, q))
    if c == LAMP[0]:
        return tuple(int(a + (b - a) * max(0, min(1, (t - 2) / 3))) for a, b in zip(c, LAMP[1]))
    r, g, b = dim(c, t, .82)
    w = max(0, 1 - abs(t - 3) / 3) * .16                        # everything goes a little gold on the way
    return tuple(int(min(255, v + (q - v) * w)) for v, q in zip((r, g, b), (255, 170, 70)))


def dusk_look(s, cam, t):
    """a preview of the valley at step t"""
    pals = [[p[0]] + [dusk_colour(c, t) for c in p[1:]] for p in s['hp']]
    v = s['tall'].crop((0, SKY_H - 224 - cam, 256, SKY_H - cam))
    b = render(s['ai'], s['al'], pals)
    v.alpha_composite(b.crop((0, 0, 256, 224 - valley_y(cam))), (0, valley_y(cam)))
    return v


def after(c):
    """the shore with the evening sun on everything that's wet"""
    r, g, b = c
    y = (r * .35 + g * .5 + b * .15) / 255
    return tuple(int(max(0, min(255, v))) for v in (r * (1.02 + .22 * y) + 10 * y, g * (.94 + .10 * y), b * (.96 - .22 * y)))


def storm_look(s, cam, t=0, sky=SKY_S, cloud=CLOUD_S, shore=None):
    """a preview of the storm at its height"""
    e, bc = band_colours(sky)
    sp = s['sp'][:1] + [hexrgb(c) for c in cloud] + s['sp'][7:]
    tall = np.zeros((SKY_H, 256, 3), np.uint8)
    for y in range(SKY_H):
        n = max(i for i in range(len(bc)) if e[i] <= y)
        o = bc[max(0, n - 1) if y < (e[n] + e[n + 1]) // 2 else min(len(bc) - 1, n + 1)]
        tall[y] = np.array([bc[n]] + sp[1:DASH] + [o])[s['bi'][y]]
    v = Image.fromarray(tall).convert('RGBA')
    top = SKY_H - 224 - cam
    bank = v.crop((0, DECK_Y, 256, DECK_Y + 80))
    bank.putalpha(Image.fromarray(((s['bi'][DECK_Y:DECK_Y + 80] > 0) * 255).astype(np.uint8)))
    v = v.crop((0, top, 256, top + 224))
    ya, seam, k = valley_y(cam), cam - 48, sink(cam)
    if seam > ya:
        v.alpha_composite(render(s['ai'], s['al'], [[p[0]] + [storm_dusk(c, t) for c in p[1:]] for p in s['hps']]).crop((0, 0, 256, min(AIR_H, 224 - ya, seam - ya))), (0, ya))
    if k < 224:
        v.alpha_composite(render(s['fi'], s['fl'], shore or s['lps']).crop((0, 0, 256, 224 - k)), (0, k))
    if seam > ya and DECK_Y - top < 224:
        v.alpha_composite(bank, (0, DECK_Y - top))
    return v


def storm_dusk(c, t):
    """the storm's colours high up, as the evening goes: they were most of the way there already"""
    if c in [snap(hexrgb(STORM[k][i])) for k, i in (('pane', 0), ('glow', 3), ('glow', 2))]:
        return c
    return dim(c, t, .5)


def build():
    s = scenery()
    preview(s['view'], 'kite_view.png', 2)
    preview(s['tall'], 'kite_tall.png', 1)
    sz = {}
    raw = lambda t: b''.join(tile_bytes(q, 4) for q in t)
    swapped = set(i for a, n, _ in s['swaps'] for i in range(a, a + n))
    keep = [t if i not in swapped else (0,) * 64 for i, t in enumerate(s['tiles'])]
    tiles = raw(keep)
    sz['tiles'] = pack('kite_tiles.lz', tiles)
    out('kite_lo.bin', raw(s['lo']))
    out('kite_hi.bin', raw(s['hi']))
    sz['bg1'] = pack('kite_bg1.lz', raw_map_bytes(s['m1']))
    sz['bg2'] = pack('kite_bg2.lz', raw_map_bytes(s['m2']))
    sz['sky'] = pack('kite_sky.lz', s['sky'])
    # the land's five palettes: 0 the shore, 1 the water's gone, 2 the valley by day, 3-9 the evening
    lp, hp = s['lp'], s['hp']
    steps = [lp, [lp[0], hp[1], hp[2], lp[3], lp[4]]] + [[[p[0]] + [dusk_colour(c, t) for c in p[1:]] for p in hp] for t in range(8)]
    out('kite_land.bin', b''.join(pal_bytes(q, 16) for st in steps for q in st))
    lps, hps = s['lps'], s['hps']
    wild = [lps, [lps[0], hps[1], hps[2], lps[3], lps[4]]] + [[[p[0]] + [storm_dusk(c, t) for c in p[1:]] for p in hps] for t in range(8)]
    out('kite_storm.bin', b''.join(pal_bytes(q, 16) for st in wild for q in st))
    out('kite_after.bin', b''.join(pal_bytes([q[0]] + [after(c) for c in q[1:]], 16) for q in lp))
    out('kite_pal.bin', b''.join(pal_bytes(p, 16) for p in lp + [s['sp']]))
    out('kite_spr_pal.bin', b''.join(pal_bytes(p, 16) for p in (P_GUY, P_KITE, P_GUY, P_FX, P_HUD, P_BIRD)))
    sh, names = sheet()
    data = sh.tiles()
    sz['sheet'] = pack('kite_spr.lz', data)
    meta = ['; generated by tools/art_kite.py', 'KT_TILES_LEN = %d' % len(tiles), 'KT_SPR_LEN = %d' % len(data), 'KT_SKY_LEN = %d' % len(s['sky']),
            'KT_SKY_H = %d' % SKY_H, 'KT_DECK_Y = %d' % DECK_Y, 'KT_WATER_Y = %d' % WATER_Y,
            'KT_MOON_X = %d' % (MOON_X + 32), 'KT_MOON_ALT = %d' % (SKY_H - 30 - MOON_Y - 32),
            'KT_RAFT_X = %d' % RAFTLET_AT[0], 'KT_RAFT_Y = %d' % RAFTLET_AT[1]]
    meta += ['T_%s = %d' % kv for kv in names.items()]
    meta.append('KT_SWAPS = %d' % len(s['swaps']))
    meta.append('KT_SWAPS1 = %d                   ; the ones the skyline needs' % sum(1 for q in s['swaps'] if q[2] == s['swaps'][0][2]))
    meta.append('kt_swaps:                       ; first tile (VRAM word), bytes, where in both files, the height it changes at')
    at = 0
    for a, n, cam in s['swaps']:
        meta.append('    .word $%04X, %d, %d, %d' % (a * 16, n * 32, at, cam))
        at += n * 32
    for k in range(3):
        _, fr = kite_frames(k)
        sz['kite%d' % k] = pack('kite_k%d.lz' % k, b''.join(d for d, _ in fr))
        meta += frame_tables('kt_kite%d' % k, fr[:N_ANG], 24, 24)
        meta += frame_tables('kt_far%d' % k, fr[N_ANG:], 16, 16)
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor() as ex:
        heads, pins = cast_heads(ex.map)
        banks, where, size, fl = people(heads, ex.map)
    pics, fr, hands, necks = pilot_frames(pins)
    sz['pilot'] = pack('kite_pilot.lz', b''.join(d for d, _ in fr))
    _, fr2, _, necks2 = pilot_frames(pins, True)
    sz['shirt'] = pack('kite_shirt.lz', b''.join(d for d, _ in fr2))
    for k, b in enumerate(banks):
        out('kite_heads%d.bin' % k, b)
        sz['heads%d' % k] = len(b)
    out('kite_friend.bin', fl)
    meta.append('KT_SET = %d                    ; bytes in a person\'s set of heads: 512 a pose, then three tiny ones' % size)
    meta.append('KT_TINY = %d' % (len(HEADS) * 512))
    meta.append('kt_heads:                       ; where each person\'s set is: address, which of the four banks')
    meta += ['    .word $%04X, %d' % (0x8000 + a, b) for b, a in where]
    meta.append('kt_headcell: .byte 0, 0, 16, 0, 0, 16, 16, 16')
    for nm, nk in (('kt_neck', necks), ('kt_neck2', necks2)):
        meta.append('%s:                        ; the head\'s cell from the feet: dx, dy, which head, blocks in front of it' % nm)
        meta += ['    .byte $%02X, $%02X, %d, %d' % (x & 255, y & 255, h, n) for x, y, h, n in nk]
    meta.append('kt_fneck:                       ; the friend: head cell from the body\'s corner, which head, is the body in front')
    meta += ['    .word %d, %d, %d, %d' % (x - pins[n] & 0xFFFF, y - HEAD_PY & 0xFFFF, HEAD_ID.index(n), f) for n, x, y, f in FLOAT]
    meta.append('kt_tank:                        ; for the friend with a shirt and no hat: its colours')
    for w, c in ((i, TANKS[w.name]) for i, w in enumerate(C.CAST) if w.name in TANKS):
        meta.append('    .word %d, ' % w + ', '.join('$%04X' % bgr555(hexrgb(v)) for v in c))
    meta.append('    .word $FFFF')
    meta.append('kt_guycol: .word ' + ', '.join('$%04X' % bgr555(c) for c in P_GUY[10:16]))
    meta.append('KT_GUY1 = $%04X' % bgr555(P_GUY[1]))
    meta.append('KT_GUY4 = $%04X' % bgr555(P_GUY[4]))
    meta.append('KT_PILOTS = %d' % len(fr))
    # the light: 34 bands of sky, and the clouds' six colours, by day, in the storm and after it
    sky = [band_colours(q) for q in (SKY, SKY_S, SKY_A)]
    n = len(sky[0][1])
    meta.append('KT_BANDS = %d' % n)
    meta.append('kt_band:                        ; where each band starts in the sky\'s table, and entries in each half')
    e = sky[0][0]
    meta += ['    .word %d, %d' % (a // 2 * 5, (b - a) // 4) for a, b in zip(e, e[1:])]
    for name, (_, c), w in zip(('day', 'storm', 'after'), sky, (CLOUD, CLOUD_S, CLOUD_A)):
        meta.append('kt_sky_%s: .word ' % name + ', '.join('$%04X' % bgr555(v) for v in c))
        meta.append('kt_cloud_%s: .word ' % name + ', '.join('$%04X' % bgr555(snap(hexrgb(v))) for v in w))
    lev = bank()
    top = [max(int(np.argmax(lev[:, x] >= 0)) for x in range(c * 8, c * 8 + 8)) for c in range(32)]
    meta.append('kt_crest: .byte ' + ', '.join(map(str, top)) + '   ; the bank, column by column: where it starts to be solid')
    meta += ['PF_%s = %d' % (r[0].upper(), i) for i, r in enumerate(PILOT)]
    meta += frame_tables('kt_pilot', fr, PW // 2, PH)
    meta += frame_tables('kt_pilot2', fr2, PW // 2, PH)
    meta.append('kt_hands:')
    meta += ['    .byte $%02X, $%02X' % (int(x) & 255, int(y) & 255) for x, y in hands]
    meta.append('kt_ratio:                       ; [major][minor] -> 8 * minor / major')
    for a in range(32):
        meta.append('    .byte ' + ', '.join(str(min(8, int(8 * b / a + .5)) if a else 0) for b in range(32)))
    bow, bm, bp = rainbow()
    out('kite_bow.bin', bow)
    out('kite_bowpal.bin', bp)
    meta.append('ms_bow:')
    meta += ['    .word $%04X, $%04X, $%04X, %d' % (x & 0xFFFF, y, t, q) for x, y, t, q in bm] + ['    .word $8000']
    # rain: 4x4 letters' worth of slanting streaks (2 bits a pixel), eight steps of a fall
    out('kite_rain.bin', rain())
    sh_meta = words(sh.meta_inc())
    with open(os.path.join(BUILD, 'kite_meta.inc'), 'w') as f:
        f.write('\n'.join(meta) + '\n' + sh_meta)
    return '%d tiles %s' % (len(s['tiles']), ' '.join('%s %d' % kv for kv in sz.items()))


def rain():
    """8 x 16 tiles of 2bpp: a 32x32 sheet of streaks, driven 8 px down and 4 px downwind a step (eight of them come out even)"""
    r = random.Random(9)
    a = np.zeros((32, 32), np.uint8)
    for x, y, n in ((3, 2, 9), (12, 14, 11), (21, 5, 8), (28, 22, 10), (8, 25, 7), (17, 30, 9)):
        for i in range(n):
            a[(y + i) % 32, (x + i // 2) % 32] = 1
    o = bytearray()
    for k in range(8):
        q = np.roll(np.roll(a, 8 * k, 0), 4 * k, 1)
        for ty in range(4):
            for tx in range(4):
                o += tile_bytes(q[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8].reshape(-1).tolist(), 2)
    return bytes(o)


BOW = ['#f86878', '#f8a060', '#f8e070', '#80d880', '#60b8f0', '#7888e8', '#b080e0']   # red outside; the string's palette, entries 3-9
BOW_R, BOW_CY = 112, 172


def rainbow():
    """what the storm leaves behind the trees: the left half in blocks of 16x16 (it goes where the plane's banners were)
    -> (four rows of 12 tiles, the metasprite for both halves, its palette fading in over eight steps)"""
    yy, xx = np.mgrid[0:224, -128:0] + .5
    d = BOW_R - np.hypot(xx, yy - BOW_CY)
    ix = np.where((d >= 0) & (d < 14), 3 + (d // 2).astype(int), 0).astype(np.uint8)
    use = []
    for y0 in range(56, 104, 16):                                # (the trees have the rest)
        cols = np.flatnonzero(ix[y0:y0 + 16].any(0))
        x = -16
        while x + 15 >= cols.min() - 128:
            if ix[y0:y0 + 16, x + 128:x + 144].any():
                use.append((x, y0))
            x -= 16
    assert len(use) <= 12, len(use)
    sheet = np.zeros((32, 96), np.uint8)
    meta = []
    for k, (x, y) in enumerate(use):
        r, c = k // 6, k % 6
        sheet[r * 16:r * 16 + 16, c * 16:c * 16 + 16] = ix[y:y + 16, x + 128:x + 144]
        t = 64 + (12 + 2 * r) * 16 + 2 * c
        meta += [(x, y, t, 1), (-x - 16, y, t | 0x4000, 1)]
    data = b''.join(tile_bytes(sheet[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8].reshape(-1).tolist(), 4) for ty in range(4) for tx in range(12))
    sky = sky_at(SKY_H - 224 + 84, SKY_A)
    pal = b''
    for s in range(1, 9):
        pal += b''.join(struct.pack('<H', bgr555(tuple(int(a + (b - a) * s / 8 * .80) for a, b in zip(sky, hexrgb(c))))) for c in BOW)
    return data, meta, pal


if __name__ == '__main__':
    print(build())
