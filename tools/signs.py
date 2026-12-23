"""The nine sponsor signs: 80x32 cells, each its own little scene with its own
lettering and its own 15 colours (register.s swaps palettes between the rows)."""
import math
import random
import numpy as np
from PIL import Image
from px import fire
from snes import hexrgb, snap

W, H = 80, 32
# the sign painter's alphabet: 10 tall, two-pixel stems
D = {
    'A': '.####. ###### ##..## ##..## ##..## ###### ###### ##..## ##..## ##..##',
    'B': '#####. ###### ##..## ##..## #####. #####. ##..## ##..## ###### #####.',
    'C': '.####. ###### ##..## ##.... ##.... ##.... ##.... ##..## ###### .####.',
    'D': '#####. ###### ##..## ##..## ##..## ##..## ##..## ##..## ###### #####.',
    'E': '##### ##### ##... ##... ####. ####. ##... ##... ##### #####',
    'F': '##### ##### ##... ##... ####. ####. ##... ##... ##... ##...',
    'H': '##..## ##..## ##..## ##..## ###### ###### ##..## ##..## ##..## ##..##',
    'I': '## ## ## ## ## ## ## ## ## ##',
    'K': '##..## ##..## ##.### ##.##. ####.. ####.. ##.##. ##.### ##..## ##..##',
    'L': '##... ##... ##... ##... ##... ##... ##... ##... ##### #####',
    'M': '##...## ##...## ###.### ####### ####### ##.#.## ##.#.## ##...## ##...## ##...##',
    'N': '##..## ##..## ###.## ###.## ###### ###### ##.### ##.### ##..## ##..##',
    'O': '.####. ###### ##..## ##..## ##..## ##..## ##..## ##..## ###### .####.',
    'R': '#####. ###### ##..## ##..## ###### #####. ##.##. ##.##. ##..## ##..##',
    'S': '.##### ###### ##.... ##.... #####. .##### ....## ....## ###### #####.',
    'T': '###### ###### ..##.. ..##.. ..##.. ..##.. ..##.. ..##.. ..##.. ..##..',
    'U': '##..## ##..## ##..## ##..## ##..## ##..## ##..## ##..## ###### .####.',
    'W': '##...## ##...## ##...## ##.#.## ##.#.## ####### ####### ###.### ##...## ##...##',
    'Y': '##..## ##..## ##..## ###### .####. ..##.. ..##.. ..##.. ..##.. ..##..',
    '!': '## ## ## ## ## ## ## .. ## ##', '.': '.. .. .. .. .. .. .. .. ## ##',
    '&': '.###.. ##.##. ##.##. .###.. .##... ####.# ##.### ##.##. ###### .###.#',
}
D = {k: v.split() for k, v in D.items()}


class Sign:
    """pixels are names in a small palette, so the 15-colour limit is by design"""
    def __init__(self, ink='#180c18', **cols):
        self.pal = {'ink': ink, **cols}
        assert len(self.pal) <= 15, len(self.pal)
        self.a = np.full((H, W), '', dtype=object)

    def put(self, x, y, c):
        x, y = int(x), int(y)
        if 2 <= x < W - 2 and 2 <= y < H - 2 and c:
            self.a[y, x] = c

    def each(self, f):
        for y in range(2, H - 2):
            for x in range(2, W - 2):
                c = f(x, y)
                if c:
                    self.a[y, x] = c

    def stamp(self, rows, x, y, key, flip=False):
        for gy, r in enumerate(rows):
            for gx, c in enumerate(r[::-1] if flip else r):
                if c in key:
                    self.put(x + gx, y + gy, key[c])

    def turned(self, cx, prof, col):
        """an upright round thing, lit from the upper left"""
        cells = []
        for y, hw in prof:
            n = int(round(hw * 2))
            x0 = int(round(cx - hw))
            for k in range(n):
                u = (k + .5) / n
                v = 3 if .14 < u < .34 else 2 if u < .6 else 1 if u < .86 else 0
                cells.append((x0 + k, y, col(y, k, v)))
        self.solid(cells)

    def solid(self, cells, line='ink'):
        on = {(x, y) for x, y, c in cells}
        for x, y in on:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (x + dx, y + dy) not in on:
                    self.put(x + dx, y + dy, line)
        for x, y, c in cells:
            self.put(x, y, c)

    def text(self, s, x, y, grad, line, h=10, wide=1, gap=1, drop=None, hop=None):
        """sign lettering: grad = colour names from top to bottom"""
        cells = {}
        for i, ch in enumerate(s):
            if ch == ' ':
                x += 4
                continue
            rows = D[ch]
            oy = hop[i % len(hop)] if hop else 0
            for ry in range(h):
                for gx, c in enumerate(rows[ry * 10 // h]):
                    if c == '#':
                        for b in range(wide):
                            cells[x + gx * wide + b, y + ry + oy] = grad[ry * len(grad) // h]
            x += len(rows[0]) * wide + gap
        for (cx, cy) in cells:
            if drop:
                for q in ((1, 2), (0, 2), (2, 2), (2, 1)):
                    self.put(cx + q[0], cy + q[1], drop)
        for (cx, cy) in cells:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    self.put(cx + dx, cy + dy, line)
        for (cx, cy), c in cells.items():
            self.put(cx, cy, c)
        return x

    def image(self, hi, lo):
        """the enamel edge: lit above and left, dark below and right"""
        a = self.a
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                if x in (1, W - 2) or y in (1, H - 2):
                    a[y, x] = 'ink'
                elif y == 2 or x == 2:
                    a[y, x] = hi
                elif y == H - 3 or x == W - 3:
                    a[y, x] = lo
        for x, y in ((1, 1), (W - 2, 1), (1, H - 2), (W - 2, H - 2)):
            a[y, x] = ''
        for x, y in ((2, 2), (W - 3, 2), (2, H - 3), (W - 3, H - 3)):
            a[y, x] = 'ink'
        im = np.zeros((H, W, 4), np.uint8)
        lut = {k: snap(hexrgb(v)) for k, v in self.pal.items()}
        for y in range(H):
            for x in range(W):
                if a[y, x]:
                    im[y, x] = lut[a[y, x]] + (255,)
        return Image.fromarray(im)


MOZ = ['..w.w...', '...ww.k.', '.kkkkkk.', 'k.k.k..k', '..k..k..']


def off():
    s = Sign(sky1='#f8b030', sky2='#f07818', sky3='#d85010', wood='#401c20', wood2='#782c20', white='#f8f8f8', cream='#e0d8c8', grey='#a09098',
             g1='#0c5828', g2='#189838', g3='#58d050', cap='#484060')
    R = random.Random(2)
    edge = [6 + R.randrange(-1, 2) for _ in range(32)]
    s.each(lambda x, y: 'sky1' if y < edge[x // 6] + (y & 1) * 2 else 'sky2' if y < edge[x // 5] + 9 + (y & 1) * 3 else 'sky3')
    for x0 in range(-2, 82, 5):                                                    # cedars at dusk
        h = R.randrange(6, 14)
        for y in range(h):
            for x in range(-(y // 3) - (y % 3 == 2), y // 3 + 1 + (y % 3 == 2)):
                s.put(x0 + x, 30 - h + y, 'wood2' if x < 0 and h < 10 else 'wood')
    s.turned(11, [(6, 2), (7, 2), (8, 2), (9, 4), (10, 5)] + [(y, 6) for y in range(11, 29)],
             lambda y, k, v: 'cap' if y < 9 else ('ink', 'g1', 'g2', 'g3')[v] if 14 <= y <= 21 else ('grey', 'cream', 'white', 'white')[v])
    for gy, r in enumerate(('w.w', '.w.', 'w.w')):
        for gx, c in enumerate(r):
            if c == 'w':
                s.put(9 + gx, 16 + gy, 'white')
    for r in range(3, 14):                                                        # the cloud of it
        for k in range(1 + r // 2):
            y = 7 + int((R.random() - .5) * r * .95)
            s.put(12 + r, y, 'white')
            if R.random() < .5:
                s.put(13 + r, y, 'cream')
    s.a[:, 26:] = np.where((s.a[:, 26:] == 'white') | (s.a[:, 26:] == 'cream'), 'sky1', s.a[:, 26:])
    s.text('OFF!', 29, 12, ['white', 'white', 'white', 'cream'], 'g1', h=14, wide=2, gap=2, drop='ink')
    k = {'k': 'ink', 'w': 'cream'}
    for x, y, f in ((63, 4, False), (38, 3, True)):
        s.stamp(MOZ, x, y, k, f)
    return s.image('sky1', 'wood')


def steam():
    s = Sign(d='#0a3018', g1='#125028', g2='#1c7038', g3='#38a050', g4='#90e098', w='#f8f8f0', c='#d8d0b0', t='#988860', gold='#e8c038', gold2='#987020', m='#a8d8b0')
    cx, cy = 14, 17
    s.each(lambda x, y: 'g2' if int((math.atan2(y - cy, x - cx) + 7) * 24 / 6.2832) % 2 else 'g1')          # rays off the bottle
    for px, py, r in ((18, 5, 2.2), (22, 7, 2.6), (26, 5, 3.0), (29, 8, 2.2)):
        for y in range(-4, 5):
            for x in range(-4, 5):
                d = math.hypot(x, y)
                if d < r and s.a[py + y, px + x] != 'w':
                    s.put(px + x, py + y, 'w' if x + y < r * .35 else 'm')
    prof = [(y, 2) for y in range(4, 12)] + [(12, 3), (13, 4)] + [(y, 5) for y in range(14, 29)]
    s.turned(13, prof, lambda y, k, v: ('gold2', 'gold', 'gold', 'w')[v] if y < 6 else ('t', 'c', 'w', 'w')[v] if 17 <= y <= 25 else ('d', 'g1', 'g2', 'g4')[v])
    for x in range(10, 16):
        s.put(x, 20, 'g2')
        s.put(x, 22, 'g2')
    s.text('STEAM', 36, 4, ['w', 'w', 'c'], 'd', drop='d')
    s.text('WHISTLE', 28, 17, ['w', 'w', 'c'], 'd', drop='d')
    return s.image('g3', 'd')


def fireball():
    s = Sign(k1='#300810', k2='#580c14', k3='#881018', r='#b82018', o1='#e04818', o2='#f88020', y='#f8c030', w='#f8f0b0', dk='#200408')
    s.each(lambda x, y: 'k1' if y < 8 + (x * 7 // 9) % 3 else 'k2' if y < 17 + (x * 5 // 7) % 4 else 'k3')
    F = ['', 'r', 'o1', 'o2', 'y', 'w']
    for i, (x0, w, h, k, sd) in enumerate(((-4, 26, 27, 2, 3), (14, 22, 18, 5, 8), (30, 22, 20, 1, 4), (45, 20, 17, 6, 9), (58, 26, 28, 4, 3))):
        f = fire(w, h, k, seed=sd)
        for y in range(h):
            for x in range(w):
                if f[y, x] and f[y, x] >= F.index(s.a[30 - h + y, x0 + x]) if (0 <= x0 + x < W and s.a[30 - h + y, x0 + x] in F) else f[y, x]:
                    s.put(x0 + x, 30 - h + y, F[f[y, x]])
    for x, y in ((20, 6), (27, 4), (38, 5), (49, 4), (55, 6), (9, 4), (71, 4)):
        s.put(x, y, 'o2')
    s.text('FIREBALL', 14, 8, ['w', 'w', 'y', 'y', 'o2', 'o1'], 'dk', gap=1, drop='dk')
    return s.image('r', 'k1')


def belmont():
    s = Sign(w='#f8f8f0', c1='#ece4d4', c2='#c8b8a8', c3='#988890', n1='#101848', n2='#203880', n3='#4868b8', r1='#880c20', r2='#d02030', r3='#f86858', t1='#985020', t2='#d89048', e='#f89020')
    s.each(lambda x, y: 'r1' if y == 25 else 'r2' if 22 <= y < 25 else 'r3' if y == 21 else 'n2' if y > 25 else 'c1' if y > 5 else 'w')
    def smoke(x, y, r, ph):
        for i in range(r):
            q = x + math.sin(i * .55 + ph) * (1 + i * .12)
            s.put(q, y - i, 'c2'); s.put(q + 1, y - i, 'w')
    cells = []
    for x, y0 in ((5, 9), (9, 6), (13, 10)):
        for y in range(y0, 16):
            tip = y < y0 + 4
            cells += [(x, y, 't2' if tip else 'w'), (x + 1, y, 't2' if tip else 'w'), (x + 2, y, 't1' if tip else 'c2')]
    s.solid(cells)
    s.solid([(x, y, ('r3' if x < 5 else 'r1' if x > 14 else 'r2') if 19 <= y <= 23 else 'n3' if x < 5 or y == 14 else 'n1' if x > 14 else 'n2') for y in range(14, 30) for x in range(4, 17)])
    for x in range(7, 14):
        s.put(x, 21, 'w')
    # one lit, laid across the top corner
    s.solid([(x, y, 'e' if x < 62 else 'c2' if y == 6 else 'w' if x < 70 else 't2') for x in range(60, 76) for y in (5, 6)], 'c3')
    smoke(59, 4, 3, 0)
    s.text('BELMONTS', 21, 9, ['n3', 'n2', 'n2', 'n1'], 'w', gap=1)
    return s.image('w', 'c3')


def martin():
    s = Sign(w1='#602c10', w2='#a05820', w3='#d08838', w4='#e8a850', w5='#f8d088', hole='#241014', r1='#f0e8d0', r2='#188078', r3='#b03028', st='#f8f8f8', st2='#785028', br='#381810', p='#c8e0e0')
    R = random.Random(6)
    g = [R.random() for _ in range(40)]
    s.each(lambda x, y: 'w3' if g[(y * 3 + int(math.sin(x * .07 + y * .3) * 1.4)) % 40] < .42 else 'w4' if g[(y * 5 + x // 26) % 40] < .85 else 'w5')
    cx, cy = 15.5, 15.5                                          # the sound hole, its rosette, the strings
    def ring(x, y):
        d = math.hypot(x - cx, y - cy)
        return 'hole' if d < 7.6 else 'br' if d < 8.6 else 'r1' if d < 9.6 else 'r2' if d < 10.6 else 'r1' if d < 11.4 else 'w1' if d < 12.2 else None
    s.each(ring)
    for i in range(6):
        y = 7 + i * 3 + (i > 2)
        for x in range(2, 78):
            deep = math.hypot(x - cx, y + 1 - cy) < 7.6
            s.put(x, y, 'st2' if deep and i > 2 else 'r1' if i > 2 or x % 3 else 'w5')
            if not deep and s.a[y + 1, x] in ('w3', 'w4', 'w5'):
                s.put(x, y + 1, 'w2')
    s.text('MARTIN', 32, 4, ['st', 'r1', 'p', 'r1'], 'br', drop='w1')
    s.text('& CO', 42, 17, ['st', 'r1', 'p', 'r1'], 'br', drop='w1')
    return s.image('w5', 'w1')


def kaboom():
    s = Sign(k1='#200c40', k2='#401470', k3='#6820a0', k4='#9838c8', y1='#f8f8b0', y2='#f8d828', y3='#f89020', p1='#f860b0', p2='#f8b8e0', c1='#40d0f0', c2='#b0f0f8', w='#f8f8f8')
    s.each(lambda x, y: 'k1' if y < 9 + (y & 1) * 3 else 'k2' if y < 18 + (y & 1) * 3 else 'k3')
    for (cx, cy, r, a, b) in ((11, 13, 12, 'p1', 'p2'), (69, 12, 11, 'c1', 'c2'), (40, 28, 9, 'y3', 'y2')):
        for i in range(14):
            t = i * math.pi / 7 + .1
            L = r if i % 2 == 0 else r * .72
            q = 1.5
            while q < L:
                s.put(round(cx + q * math.cos(t)), round(cy + q * math.sin(t) + q * q * .012), 'w' if q < r * .25 else b if q < r * .55 else a)
                q += .8 if q < r * .7 else 2
        for y in range(-2, 3):
            for x in range(-2, 3):
                if math.hypot(x, y) < 2.2:
                    s.put(cx + x, cy + y, 'w')
    s.text('KABOOM', 19, 10, ['y1', 'y1', 'y2', 'y2', 'y3'], 'k1', gap=1, drop='k1', hop=(0, -2, 1, -1, 1, -2))
    return s.image('k4', 'k1')


def reynolds():
    s = Sign(f1='#485878', f2='#7888a8', f3='#a0b0c8', f4='#c8d4e0', f5='#e8f0f8', w='#ffffff', n1='#101c58', n2='#2040a0', n3='#5080d8', r='#c02030')
    R = random.Random(11)
    P = [(R.uniform(0, 80), R.uniform(0, 32), R.uniform(-1, 1), R.uniform(-1, 1)) for _ in range(46)]
    F = ['f1', 'f2', 'f3', 'f4', 'f5', 'w']
    def foil(x, y):                                              # flat facets, each tilted its own way, creases between
        d = sorted((((p[0] - x) * .8) ** 2 + (p[1] - y) ** 2, i) for i, p in enumerate(P))
        q = P[d[0][1]]
        v = 2.6 + q[2] * 1.7 + ((x - q[0]) * q[3] + (y - q[1]) * q[2]) * .16
        if math.sqrt(d[1][0]) - math.sqrt(d[0][0]) < .8:
            v += 1.6 if q[2] < 0 else -1.4
        return F[max(0, min(5, int(round(v))))]
    s.each(foil)
    s.each(lambda x, y: 'n1' if y in (5, 26) else 'n3' if y == 6 else 'n2' if 6 < y < 26 and (y < 8 or y > 23) else None)
    s.text('REYNOLDS', 13, 11, ['w', 'w', 'f5', 'f4'], 'n1', gap=1, drop='n1')
    return s.image('w', 'f1')


PEANUT = ['..1111....', '.144332...', '14433232..', '14332321..', '.1332211..', '..133221..', '..1433221.', '.144332321', '.143323321', '.133232321', '..1323221.', '...11111..']
ALMOND = ['...11..', '..1321.', '.143231', '1432321', '1323231', '.13221.', '..111..']
CASHEW = ['..1111..', '.144431.', '1443331.', '1431111.', '14311...', '1443111.', '.1433331', '..11111.']


def nuts():
    s = Sign(b1='#c08840', b2='#d8a458', b3='#e8c080', b4='#f8e0b0', k='#401c10', s1='#683010', s2='#a05c20', s3='#c88838', s4='#f0c070', a2='#8c4018', a3='#b86028', a4='#e09050', c3='#e8c890', c4='#f8f0d0')
    s.each(lambda x, y: 'b1' if (x * 5 + y * 3) % 31 == 0 else 'b3' if (x + y * 2) % 23 == 0 else 'b2')                      # kraft paper
    pe = {'1': 'k', '2': 's2', '3': 's3', '4': 's4'}
    al = {'1': 'k', '2': 'a2', '3': 'a3', '4': 'a4'}
    ca = {'1': 'k', '2': 's3', '3': 'c3', '4': 'c4'}
    R = random.Random(8)
    heap = [(x, y, q) for x, y, q in ((3, 7, 'p'), (12, 4, 'a'), (15, 10, 'c'), (4, 18, 'c'), (11, 16, 'p'), (20, 19, 'a'), (67, 19, 'p'), (61, 23, 'a'), (71, 14, 'a'), (52, 24, 'c'), (28, 24, 'c'), (36, 25, 'a'), (43, 24, 'p'))]
    for x, y, q in heap:
        rows, key = {'p': (PEANUT, pe), 'a': (ALMOND, al), 'c': (CASHEW, ca)}[q]
        s.stamp(rows, x, y, key, R.random() < .5)
    s.text('NUTS.COM', 24, 8, ['c4', 'c4', 'b4', 's4'], 'k', gap=1, drop='s1')
    return s.image('b4', 's1')


BULL = ['.w..............', '.ww....rrr......', '..rrr.rrrrrrrr..', '.rrrrrrrrrrrrrr.', '.rrrrrrrrrrrrrrr', 'rrrrrrrrrrrrrr.r',
        'rr.ddrrrrrrrrr.r', '.....ddrrddrrrr.', '....dd.....d.rr.', '...dd.......d.d.']


def redbull():
    s = Sign(n1='#0c1448', n2='#1c3494', n3='#3860d0', s1='#7080a0', s2='#a8b4cc', s3='#d8e0ec', w='#ffffff', y1='#f0a020', y2='#f8d828', y3='#f8f090', r1='#900c20', r2='#e02030', r3='#f87060')
    def halves(x, y):
        a, b = x < 40 + (16 - y) * .5, y < 16 - (x - 40) * .0
        sil = a != b
        if sil:
            return 's1' if (y in (27, 28)) else 's3' if (x + y) % 17 < 4 else 's2'
        return 'n1' if y > 26 and not sil else 'n3' if (x + y) % 17 < 4 else 'n2'
    s.each(halves)
    for y in range(3, 30):
        for x in range(20, 60):
            d = math.hypot(x - 41.5, y - 10.5)
            if d < 9.6:
                s.put(x, y, 'ink' if d > 8.7 else 'y1' if d > 7.4 else 'y3' if d < 4 else 'y2')
    k = {'r': 'r2', 'w': 'w', 'd': 'r1'}
    s.solid([(30 + gx, 5 + gy, k[c]) for gy, r in enumerate(BULL) for gx, c in enumerate(r) if c in k])
    for gx in range(6, 14):
        s.put(30 + gx, 7 if gx < 12 else 8, 'r3')
    s.text('RED BULL', 16, 17, ['r3', 'r2', 'r2', 'r1'], 'w', gap=1, drop='n1')
    return s.image('w', 'n1')


ALL = [off, steam, fireball, belmont, martin, kaboom, reynolds, nuts, redbull]
if __name__ == '__main__':
    import os, sys
    o = Image.new('RGBA', (240, 108), (18, 48, 40, 255))
    for i, f in enumerate(ALL):
        o.alpha_composite(f(), (i % 3 * 80, i // 3 * 36 + 2))
    o.convert('RGB').resize((1680, 756), 0).save(sys.argv[1])
