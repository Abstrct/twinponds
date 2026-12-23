"""Meadow Archery: the dandelion field by the pond (mood and light from
art/src/archers.png and target.png, drawn from scratch as pixel art). BG2 the
meadow, BG1 the lime foam targets, sprites for the archer, the gang, the ATV and
everything you shouldn't shoot."""
import math
import os
import random
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from snes import (TileSet, convert_bg, map_bytes, pal_bytes, hexrgb, snap, out, preview, tile_bytes)
from paint import reduce_tiles, convert, render as render_bg
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'art', 'photos'))
from brush import Brush    # noqa: E402
import heads as people    # noqa: E402

# geometry shared with src/ev_arch.s (written to arch_art.inc)
SHORE, BANK = 104, 122          # far shore line, near bank (the water between ripples)
BUILD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build')
BGMAX = 760                     # tiles the scene may use


def rgb(h):
    return snap(hexrgb(h)) + (255,)


# ------------------------------------------------------------------ backdrop
# ---- the meadow at Twin Ponds on a May afternoon, after the photos in property/ref (the archers in the dandelions, the
# field going up to the red house, the plank dock) and in the light of the event's own picture (art/photos/drawn_ev_arch.py).
# Everything is drawn in these inks; five palettes of them cover every tile (SCENE).
INKS = dict(
    # the sky, combed
    k0='#3870c8', k1='#5090e0', k2='#78b0f0', k3='#a8d0f8', k4='#d0e8f8', W='#f8f8f8', w1='#d8e0f0', w2='#a8c0e0',
    # far firs (blue), near firs, round trees, cedars gone gold, bare maples
    f1='#90b8c8', c1='#386058', c2='#588070', c3='#80a088',
    t0='#182c2c', t1='#284838', t2='#486838', t3='#709830', t4='#a8c048', y1='#a89038', y2='#d8c850',
    b1='#b0a0a0', b2='#887078', b3='#584850', d1='#803840', d2='#b06050',
    # the pond
    p3='#5888b0', p4='#a0d0e8',
    # the field
    g0='#205030', g1='#388030', g2='#58a030', g3='#80c038', g4='#b0d850', g5='#d8f078',
    Y1='#f8f060', Y2='#f0b828', Y3='#a87018',
    # the farm
    R0='#702030', R1='#a02830', R2='#d04838', R3='#f07850', H0='#282038', H1='#483c58', H2='#706888', V1='#b8b8d0', V2='#f8f0e8',
    # wood
    l0='#281c28', l1='#503838', l2='#886048', l3='#c09868', l4='#e8d8a8',
)


def meadow():
    H, W = 224, 256
    o = np.zeros((H, W, 3))
    b = Brush(o, INKS)
    F, L = b.fill, b.line
    xx, yy = b.xx, b.yy
    X = np.arange(257)
    # ---- the sky: high cloud combed across it, quiet and deep where the words go, white low on the right
    a = np.radians(-27)
    u, v = xx * np.cos(a) + yy * np.sin(a) * 1.3, -xx * np.sin(a) * .8 + yy * np.cos(a) * 1.3
    n = np.sin(v * .105 + 1.1 * np.sin(u * .021 + 1) + 2.2) + .55 * np.sin(v * .23 + 1.3 * np.sin(u * .031) + .6) + .3 * np.sin(v * .5 + 1.5 * np.sin(u * .05 + 2))
    s = n * (.10 + .24 * np.clip((yy - 18) / 26, 0, 1)) + (xx - 128) / 300 + (yy - 26) / 34
    b.tones(yy < 110, s, (-.52, .10, .74, 1.36, 2.6), ('k0', 'k1', 'k2', 'k3', 'k4', 'W'))

    # ---- the far wood
    q = np.random.default_rng(3)
    x = -4
    while x < 200:
        t = 74 + 5 * np.sin(x * .045 + .6) + q.uniform(-4, 4)
        w = q.uniform(5, 8)
        F('f1', (x, t), (x + w * .6, t + 9), (x + w, 106), (x - w, 106), (x - w * .6, t + 9))
        x += q.uniform(4, 7)
    b.box('f1', 0, 88, 200, 106)

    # ---- the hill, and what stands along the top of it
    top = np.interp(X, [0, 96, 112, 130, 150, 170, 190, 206, 226, 256], [112, 106, 101, 95.5, 90, 85.6, 82, 80, 79.4, 80])
    for x0, y1, w, k in ((118, 78, 15, 1), (131, 70, 18, 2), (145, 71, 15, 3), (156, 62, 20, 4), (170, 65, 15, 5), (182, 60, 16, 6)):
        maple(b, x0, top[x0] + 1, y1, w, k)
    for x0, y1, w in ((139, 80, 8), (149, 77, 9), (161, 73, 9), ):
        b.spruce(x0, top[x0] + 1, y1, w, ('c1', 'c2', 'c3'), x0)
    b.spruce(177, top[177] + 1, 72, 8, ('f1', 'f1', 'k3'), 180)
    b.spruce(193, top[193] + 1, 71, 9, ('f1', 'f1', 'k3'), 194)
    hill = (yy >= top[xx]) & (yy < 104)
    b.put(hill, 'g3')
    d = yy - top[xx]
    b.tones(hill, d + b.noise(5, (.05, .16, 2.6), (.13, .3, 1.5)), (2.2, 8, 13, 18), ('g4', 'g3', 'g2', 'g3', 'g2'))
    b.dabs(hill & (d < 7), 'g5', .10, (3, 8), 6).dabs(hill, 'g4', .07, (3, 9), 7).dabs(hill & (d > 6), 'g1', .05, (2, 6), 8)

    # ---- the near wood on the far bank: firs that have seen a few long weekends, cedars gone gold, round trees in new leaf
    q = np.random.default_rng(12)

    def fir(x, tip, foot, w, cols, seed):
        """boughs in tiers, each one hanging past the next: dark under, lit along the upper left"""
        r = np.random.default_rng(seed)
        dark, mid, lit = cols
        y, k = tip + 1.0, 0
        L(mid, (x, tip - 2), (x, tip + 2))
        while y < foot:
            t = (y - tip) / (foot - tip)
            hw = max(1.4, w * t ** .72)
            st = 2.4 + 2.5 * t
            for e in (1, -1):
                h = hw * r.uniform(.74, 1.12)
                F(dark if e > 0 else mid, (x - e * .6, y - st * .8), (x + e * h * .62, y + st * .55), (x + e * h, y + st * 1.15), (x + e * h * .5, y + st * 1.05), (x - e * .6, y + st * 1.5))
                L(dark, (x + e * h * .2, y + st * 1.2), (x + e * h * .72, y + st * 1.0))
            h = hw * r.uniform(.6, .9)
            L(lit, (x - h * .30, y + st * .15), (x - h * .86, y + st * .80))
            if hw > 4:
                L(lit, (x - 1, y - .3), (x + h * .18, y + st * .3))
            if hw > 6 and k % 2 == 0:
                L(mid, (x + h * .25, y + st * .4), (x + h * .62, y + st * .8))
            y += st; k += 1
        b.box(dark, int(x), int(foot) - 2, int(x) + 1, int(foot))

    LEAF = (('.##..', '#####', '.###.'), ('##...', '.####', '..##.'), ('..##', '####', '.##.'), ('.###.', '#####', '..##.'), ('.##', '###', '##.'))

    def put(c, x, y, r):
        for j, row in enumerate(LEAF[r.integers(len(LEAF))]):
            for i, ch in enumerate(row):
                if ch == '#':
                    b.dot(c, (round(x) + i - 2, round(y) + j - 1))

    def round_tree(x, y, rx, ry, cols, seed, n=1.):
        r = np.random.default_rng(seed)
        dark, mid, lit, hi = cols
        b.oval(mid, x, y, rx, ry)
        for t in np.linspace(0, 6.1, int(rx * 1.3)):
            put(mid, x + np.cos(t) * rx * .95, y + np.sin(t) * ry * .95, r)
        for c, cx, cy, sx, sy, k in ((dark, .3, .45, .75, .5, 1.5), (lit, -.2, -.25, .75, .6, 1.5), (dark, .1, .1, .8, .7, .3), (hi, -.34, -.45, .46, .36, .7)):
            for _ in range(int(rx * k * n)):
                t, e = r.uniform(0, 6.28), r.uniform(0, 1) ** .5
                put(c, x + (cx + np.cos(t) * e * sx) * rx, y + (cy + np.sin(t) * e * sy) * ry, r)

    def cedar(x, y0, y1, w, seed):
        T = np.clip((yy + .5 - y1) / (y0 - y1), 0, 1)
        half = w / 2 * np.where(T < .72, (T / .72) ** .62, 1 - (T - .72) * .6) * (1 + .10 * np.sin(yy * 1.9 + seed) + .06 * np.sin(yy * 3.3 + seed * 2))
        m = (np.abs(xx + .5 - x) < half) & (yy + .5 >= y1) & (yy + .5 < y0)
        e = (xx + .5 - x) / np.maximum(half, 1)
        b.tones(m, -e * .62 + (.42 - T) * .7 + b.noise(seed, (.8, .55, .24), (.33, .9, .26)), (-.40, .04, .46, .86), ('t0', 't2', 't3', 'y1', 'y2'))
        b.dabs(m & (T > .35), 't0', .08, (1, 3), seed)

    far, near = ('c1', 'c2', 'c3'), ('t0', 't1', 't2')
    for x, t, w in ((4, 67, 9), (23, 66, 10), (44, 67, 9), (57, 65, 10), (74, 70, 9), (88, 68, 9), (100, 76, 8), (112, 80, 7)):
        fir(x, t, 103, w, far, x)
    for x, t, w in ((-1, 58, 11), (13, 51, 12), (33, 55, 12), (66, 64, 10), (81, 72, 9), (95, 79, 8)):
        fir(x, t, 103, w, near, x + 1)
    F('t0', (0, 97), (60, 97), (96, 99), (122, 102), (122, 105), (0, 105))
    A, Bc, C = ('t1', 't2', 't3', 't4'), ('t0', 't1', 't2', 't3'), ('t1', 't2', 't3', 't3')
    for i, (x, y, rx, ry, c) in enumerate(((0, 92, 10, 10, A), (24, 94, 9, 8, Bc), (74, 92, 10, 10, A), (91, 95, 9, 8, C), (104, 97, 9, 7, A), (118, 99, 8, 5, Bc), (60, 97, 7, 6, C))):
        round_tree(x, y, rx, ry, c, 40 + i)
    for i, (x, y0, y1, w) in enumerate(((44, 104, 72, 17), (54, 104, 84, 12), (13, 104, 82, 13), (83, 104, 86, 12), (110, 104, 90, 10))):
        cedar(x, y0, y1, w, 50 + i)
    # dogwood along the water, red as anything, and last year's reeds
    for cx, cy, rx, ry in ((30, 103, 9, 6), (66, 103, 8, 5), (98, 103, 7, 4), (2, 103, 6, 5)):
        for i in range(int(rx * 3)):
            an = -2.7 + 2.3 * i / (rx * 3)
            e = q.uniform(.6, 1)
            L(('d1', 'd2', 'b3')[i % 3], (cx + np.cos(an) * rx * .3, cy), (cx + np.cos(an) * rx * e, cy + np.sin(an) * ry * e))
    farm(b, top)
    # the far shore: a line of bright turf, its own dark edge
    shore = 103.4 + .9 * np.sin(xx * .05 + 2) + .5 * np.sin(xx * .13)
    b.put((yy > shore - 2) & (yy < 107), 'g3'); b.put((yy > shore - 2) & (yy < shore - 1), 'g4'); b.dabs((yy > shore - 2) & (yy < shore), 'g5', .2, (4, 12), 14)
    b.put((yy >= shore) & (yy < shore + 1.2), 'l0')
    for x0, w, h in ((126, 7, 5), (137, 5, 7), (181, 4, 4), (221, 5, 5), (229, 7, 7), (243, 4, 4), (253, 6, 6)):   # last year's reeds, in stands
        for i in range(int(w * 1.1)):
            u = (i + .5) / (w * 1.1) * 2 - 1
            hh = h * (1 - .7 * abs(u) ** 1.5) * q.uniform(.55, 1.1)
            v = x0 + u * w * .7
            L(('l3', 'l2', 'l3')[i % 3], (v, 104), (v + u * 1.6 + q.uniform(-.8, .8), 104 - hh))
            if i % 2:
                b.dot('l4', (v + u * 1.6, 104 - hh))
        L('l2', (x0 - w * .7, 103.5), (x0 + w * .7, 103.5))
    pond(b, shore)
    field(b)
    for y in range(40, 88, 8):                                        # (one blue is enough beside the house: its palette is full)
        for x in range(192, 256, 8):
            t = o[y:y + 8, x:x + 8]
            if any((np.abs(t - b.ink[c]).sum(-1) < .01).any() for c in ('R1', 'R2', 'H0')):
                for c in ('k1', 'k2'):
                    t[np.abs(t - b.ink[c]).sum(-1) < .01] = b.ink['k3']
    return b


def maple(b, x, y0, y1, w, seed):
    """not out yet: a trunk, five limbs, their twigs, and the sky through all of it"""
    r = np.random.default_rng(seed * 7)
    h = y0 - y1
    f = y0 - h * .34
    for i, a in enumerate((-.95, -.5, -.06, .42, .9)):
        a += r.uniform(-.1, .1)
        ty = y1 + h * .30 * abs(a) ** 1.6 + r.uniform(0, h * .06)
        tx, sy = x + a * w / 2, f - h * .16 * (1 - abs(a))
        mx, my = x + a * w * .30, sy - (sy - ty) * .5
        b.line('b2', (x, sy), (mx, my)); b.line('b1', (mx, my), (tx, ty))
        s = -1 if a < 0 else 1
        b.line('b1', (mx, my), (mx - s * w * .05, my - h * .20))
        if i % 2 == 0:
            b.line('b1', (mx + (tx - mx) * .5, my + (ty - my) * .5), (tx + s * w * .09, my + (ty - my) * .62))
    b.line('b2', (x, y0), (x, f - h * .16)); b.line('b3', (x, y0), (x, y0 - h * .22))


def farm(b, top):
    F, L, xx, yy = b.fill, b.line, b.xx, b.yy
    # the log shed, silver-brown, its back to the hill
    F('l0', (146, 102), (170, 101), (170, 103.4), (148, 104))
    F('l1', (147, 94), (155, 94), (155, 103), (147, 103)); F('l3', (155, 94), (168, 94), (168, 102), (155, 103))
    for y in (97, 100):
        L('l0', (147, y), (154, y)); L('l1', (155, y), (167, y - .4))
    L('l2', (155, 96), (167, 96)); L('l2', (155, 99), (167, 98.6)); L('l2', (155, 102), (167, 101.4))
    F('l0', (149, 97), (153, 97), (153, 103), (149, 103))
    F('l1', (151, 88), (165, 88), (170, 95), (157, 95)); F('l1', (147, 95), (151, 89), (155, 95))
    for y in (90, 92):
        L('l0', (153 + (y - 88) * .6, y), (166 + (y - 88) * .7, y))
    L('l2', (155, 91), (161, 91)); L('l2', (160, 93), (166, 93)); L('l4', (151, 88), (164, 88)); L('l0', (146, 95), (151, 88)); L('l0', (156, 95), (169, 95)); L('l3', (152, 89), (156, 94))
    # ---- the red house
    b.put(b.poly((221, 86), (247, 86), (256, 90), (256, 94), (226, 90)), 'g1')
    F('R1', (219, 66), (246, 66), (246, 86), (219, 86))
    for y in range(68, 86, 3):
        L('R0', (219, y), (245, y))
    F('H1', (209, 49), (241, 49), (249, 67), (220, 67))
    for k, y in enumerate((52, 55, 58, 61, 64)):
        x0, x1 = 211 + int((y - 49) * .62), 241 + int((y - 49) * .46)
        L('H0', (x0, y), (x1, y))
        for i in range(x0 + (k * 5) % 7, x1 - 3, 8):
            L('H2', (i, y - 1), (i + 3, y - 1))
    L('H2', (210, 49), (240, 49)); L('H0', (221, 66), (248, 66))
    F('R2', (199, 67), (209.5, 50), (220, 67), (220, 86), (199, 86))
    for y in range(56, 86, 3):
        h = min(10, int((y - 49) * .62))
        L('R1', (209 - h, y), (209 + h, y))
    b.box('R3', 199, 66, 201, 86)
    for i in range(12):
        y = 49 + int(i * 1.5)
        b.box('V2', 209 - i, y, 210 - i, y + 2); b.box('V1', 209 + i, y, 210 + i, y + 2)
        if 2 < i < 11:
            b.dot('R0', (209 - i + 1, y + 3), (209 + i - 1, y + 3))
    b.box('V1', 219, 67, 221, 86)
    # the dormer
    F('R1', (228, 57), (237, 57), (237, 64), (228, 64)); F('H0', (226, 58), (232, 51.6), (239, 58), (237, 58), (232, 54), (228, 58))
    L('V2', (227, 57), (232, 52)); L('V1', (232, 52), (238, 58)); b.box('V2', 230, 57, 236, 63); b.box('H0', 231, 58, 235, 62); b.box('k3', 231, 58, 233, 60); b.box('V1', 233, 58, 234, 62)
    for x, y, w, h, l in ((206, 58, 5, 6, 1), (202, 71, 5, 8, 1), (224, 71, 5, 7, 0), (232, 71, 5, 7, 0), (240, 71, 4, 7, 0)):
        b.box('V2' if l else 'V1', x - 1, y - 1, x + w + 1, y + h + 1)
        b.box('H0', x, y, x + w, y + h); b.box('k3', x, y, x + 2, y + 2)
        if w > 4:
            b.box('V2' if l else 'V1', x + w // 2, y, x + w // 2 + 1, y + h)
        b.box('R0', x - 1, y + h + 1, x + w + 1, y + h + 2)
    b.box('V2', 210, 72, 217, 86); b.box('H0', 211, 73, 216, 86); b.box('H2', 212, 74, 215, 78); b.dot('V2', (214, 81)); b.box('V2', 209, 86, 218, 87)
    b.box('R1', 237, 44, 242, 51); b.box('R2', 237, 44, 239, 51); b.box('H0', 236, 43, 243, 44)
    for x in range(222, 246, 3):                                       # tulips under the windows
        b.dot('g1', (x, 86), (x + 1, 86)); b.dot(('V2', 'R3', 'k3')[x // 3 % 3], (x, 85), (x + 1, 85)); b.dot(('V1', 'R2', 'f1')[x // 3 % 3], (x + 1, 85))
    # the path down to the water
    for y in range(88, 103):
        f = (y - 87) / 17.
        x = 213 - 7 * np.sin(f * 2.6) + 4 * f
        w = 1.8 + 3.2 * f
        L('l4', (x - w, y), (x + w, y)); b.dot('l3', (x + w, y), (x + w - 1, y))
    # the washing, strung between two posts
    b.box('H1', 196, 76, 197, 91); b.dot('V1', (196, 76)); b.box('H1', 171, 83, 172, 98); b.dot('V1', (171, 83))
    for i in range(27):
        b.dot('V1', (171 + i, 84 - int(i * 7 / 25.) + int(3.4 * np.sin(i / 26. * np.pi))))
    for x, y, w, h, c, c2 in ((174, 86, 4, 6, 'V2', 'V1'), (180, 86, 4, 5, 'R3', 'R2'), (185, 85, 4, 6, 'H2', 'H1'), (190, 82, 4, 5, 'k3', 'f1')):
        b.box(c, x, y, x + w, y + h); b.box(c2, x + w - 1, y, x + w, y + h); b.box(c2, x + 1, y + h, x + 3, y + h + 1)


def pond(b, shore):
    """the far bank upside down in it: firs hang to a point, crowns stay round, the hill is a low green
    band with the sky under it. Broken along level lines, never up and down"""
    xx, yy, o = b.xx, b.yy, b.o
    q = np.random.default_rng(9)
    water = (yy >= shore + 1.2) & (yy < 126)
    b.tones(water, (yy - 104) * .055 + (xx - 128) * .0016 + b.noise(21, (.03, .5, .16)), (.62,), ('p3', 'p4'))
    inks = np.array([b.ink[c] for c in ('k0', 'k1', 'k2', 'k3', 'k4', 'W')])
    sky = (np.abs(o[:, :, None] - inks[None, None]).sum(-1).min(-1) < .01)
    top = np.array([next((y for y in range(48, 104) if not sky[y, x]), 103) for x in range(256)])
    haze = np.array([next((y for y in range(48, 104) if not sky[y, x] and abs(o[y, x] - b.ink['f1']).sum() > .01), 103) for x in range(256)])
    K = 2.5
    slip = np.round(1.1 * np.sin(yy[:, 0] * 1.7) + .7 * np.sin(yy[:, 0] * .9 + 1)).astype(int)
    for y in range(104, 126):
        for x in range(256):
            if not water[y, x]:
                continue
            u = min(255, max(0, x + slip[y]))
            d = (y - shore[y, x]) * K
            if d < 104 - haze[u]:
                src = o[int(max(48, 103 - d)), u]
                l = src @ np.array([.3, .6, .1])
                c = 't0' if l < .30 else 't1' if l < .47 or x < 118 else 't2'
                if x < 118 and l > .42:
                    c = 't2'
                o[y, x] = b.ink[c]
            elif d < 104 - top[u]:
                o[y, x] = b.ink['p3']
    # long tones: swallow what is narrower than a ripple
    for _ in range(2):
        for y in range(105, 124):
            x = 0
            while x < 256:
                e = x
                while e < 256 and (o[y, e] == o[y, x]).all():
                    e += 1
                if e - x < 4 and x and water[y, x:e].all():
                    o[y, x:e] = o[y, x - 1]
                x = e
    # ripples: a few level lines that cross from one tone into the next
    for y, x, k, c in ((107, 20, 14, 't1'), (109, 66, 16, 't0'), (111, 2, 20, 't2'), (112, 44, 12, 'p3'), (113, 100, 26, 't1'), (115, 22, 18, 'p3'), (116, 62, 24, 't1'), (117, 128, 30, 'p4'), (118, 4, 16, 'p3'), (119, 40, 26, 't2'), (120, 84, 22, 'p4'),
                       (121, 10, 22, 'p4'), (110, 150, 22, 't2'), (113, 184, 28, 't1'), (115, 160, 18, 't2'), (116, 226, 26, 't2'), (118, 190, 30, 'p3'), (119, 244, 12, 'p4'), (120, 150, 26, 'p3'), (108, 226, 20, 't2'), (112, 238, 14, 't1')):
        for v in range(x, min(256, x + k)):
            if water[y, v]:
                o[y, v] = b.ink[c]
    for y, x, k in ((112, 47, 5), (115, 27, 7), (118, 8, 6), (117, 136, 9), (114, 206, 6), (119, 170, 8), (121, 60, 8), (110, 170, 5)):
        b.line('k4', (x, y), (x + k, y))
    # the old plank dock, straight out from this side: boards across it, nearer ones wider, on four posts
    F, L = b.fill, b.line
    F('t0', (207, 112), (217, 110), (212, 126), (199, 126))                                   # its shade on the water
    y = 110
    for k, h in enumerate((1, 1, 1, 2, 2, 2)):
        f = (y - 110) / 14.
        xl, xr = round(212 - 8 * f), round(230 + 8 * f)
        b.box('l3' if k % 2 else 'l4', xl, y, xr, y + h)
        b.box('l4', xl + 1, y, xl + 5 + k * 5 % 9, y + 1); b.box('l3', xr - 7 + k * 3 % 5, y, xr, y + h)
        b.box('l1' if k < 3 else 'l2', xl, y + h, xr, y + h + 1)
        b.box('l0', xl - 2, y + 1, xl, y + h + 2); b.box('l2', xl - 1, y, xl, y + h)
        y += h + 1
    for x, y0, y1 in ((210, 106, 114), (231, 106, 113), (205, 113, 125), (237, 113, 124)):
        b.box('l3', x, y0, x + 1, y1); b.box('l1', x + 1, y0 + 1, x + 2, y1); b.dot('l4', (x, y0), (x + 1, y0))


BLOOM = [      # nearest first. Y sun, y gold, z its shade, letters a-e grass dark to light
    ['..YYY..', '.YYYYY.', 'YYYyYYy', 'YYyyyyy', '.yyyzz.', '...cb..', '...c...', '...c...', '.d.c...', '..dc.d.', 'c..cdc.', '.cbcb..'],
    ['.YYY.', 'YYYYy', 'YyyyY', '.yzz.', '..c..', '..c..', 'd.cd.', '.cbc.'],
    ['.YY.', 'YYyy', '.zz.', '.cb.', '.c..', 'dcb.'],
]
BLOOM_M = [['.YY.', 'YYyy', '.zz.', '.b..'], ['YYy', 'yyz', '.b.'], ['.Y.', 'Yyy', '.z.']]
BLOOM_S = [['YY', 'yz'], ['YYy', '.b.'], ['Yy']]
BK = {'Y': 'Y1', 'y': 'Y2', 'z': 'Y3', 'a': 'g0', 'b': 'g1', 'c': 'g2', 'd': 'g3', 'e': 'g4', 'f': 'g5'}


def field(b):
    """near and far are busy, the middle is quiet: long swells of ground with the light lying along their backs, each a
    flat tone with a fringe of blades where it changes. What detail there is stands at the targets' feet and up front"""
    F, L, xx, yy, o = b.fill, b.line, b.xx, b.yy, b.o
    q = np.random.default_rng(31)
    bank = 122.8 + .6 * np.sin(xx * .043) + .45 * np.sin(xx * .13 + 1)
    ground = yy >= bank
    G = ('g0', 'g1', 'g2', 'g3', 'g4', 'g5')
    # the lie of the land, by perspective: the swells are wider the nearer they come
    blade = q.uniform(-1, 1, 256)
    blade = (np.roll(blade, 1) * .3 + blade)[None]                    # a ragged edge, a blade a pixel
    k = np.clip((yy - 124) / 100, 0, 1)
    y_ = yy + blade * (.5 + 1.7 * k)
    ph = 9.6 * np.log(np.maximum(y_ - 92, 6) / 30) + 1.25 * np.sin(xx * .0165 + .5) + .5 * np.sin(xx * .041 + y_ * .014 + 2)
    t = .62 * np.sin(ph + .55) + .16 * np.sin(ph * 2.1 + xx * .020) + (172 - yy) / 78
    t = np.where(yy < 194 + 3 * blade, np.maximum(t, -.8), t - .12)         # (no black pools out there)
    cuts = (-.90, -.34, .30, 1.0)
    b.tones(ground, t, cuts, G[:5])
    tone = np.digitize(t, cuts)
    # far off, level flecks along the edges of the tones
    ys, xs = np.where(ground & (yy > 124) & (yy < 143))
    for i in q.permutation(len(ys))[:300]:
        x, y = xs[i], ys[i]
        if tone[y + 2, x] != tone[max(124, y - 2), x]:
            L(G[min(5, tone[y, x] + 1)] if q.random() < .6 else G[max(0, tone[y, x] - 1)], (x, y), (min(255, x + int(q.integers(3, 8))), y))
    b.put(ground & (yy < bank + 1.4), 'g5'); b.put(ground & (yy >= bank + 1.4) & (yy < bank + 2.4), 'g4')
    b.put((yy < bank) & (yy >= bank - 1.6), 't0')

    def tuft(x, y, h, c, n=5):
        for d in range(n):
            u = x + (d - n / 2) * 1.7 + q.uniform(-.3, .3)
            hh = h * (1 - .45 * abs(d - n / 2) / n) * q.uniform(.75, 1.1)
            L(c, (u, y), (u + (d - n / 2) * .3, y - hh))

    # the middle: where the light turns, families of blades stand across the edge of it, one tone reaching into the
    # next; the flats between are left alone but for a few marks a tone off
    def edges(y0, y1, gx, gy, n0, n1):
        seen = []
        ys, xs = np.where((yy > y0) & (yy < y1) & (tone != np.roll(tone, -1, 0)))
        for i in q.permutation(len(ys)):
            x, y = xs[i], ys[i]
            if any(abs(x - u) < gx and abs(y - v) < gy for u, v in seen):
                continue
            seen.append((x, y))
            kk = (y - 124) / 100
            hi, lo = tone[y, x], tone[min(223, y + 1), x]
            if hi > lo:                                               # dark below: its blades stand up into the light
                tuft(x, y + 1, 2.2 + 5.4 * kk, G[lo], int(q.integers(n0, n1)))
            else:                                                     # light below: the lit ones do
                tuft(x, y + 1, 2.0 + 5.0 * kk, G[lo], int(q.integers(n0, n1)))
    edges(140, 200, 11, 5, 4, 8)
    seen = []
    ys, xs = np.where((yy > 146) & (yy < 198))
    for i in q.permutation(len(ys)):
        x, y = xs[i], ys[i]
        c = tone[y, x]
        if any(abs(x - u) < 27 and abs(y - v) < 10 for u, v in seen) or tone[y - 5, x] != c or tone[min(223, y + 4), x] != c:
            continue
        seen.append((x, y))
        tuft(x, y, 1.6 + 3 * (y - 124) / 100, G[min(4, c + 1)] if c < 3 else G[c - 1], int(q.integers(2, 5)))
    # up front: families of blades, everywhere
    edges(197, 222, 9, 5, 4, 8)
    seen = []
    ys, xs = np.where((yy > 199) & (yy < 222))
    for i in q.permutation(len(ys)):
        x, y = xs[i], ys[i]
        if any(abs(x - u) < 12 and abs(y - v) < 6 for u, v in seen):
            continue
        seen.append((x, y))
        up = q.random() < .62
        tuft(x, y, q.uniform(5, 7.5), G[min(4, tone[y, x] + 1)] if up else G[max(0, tone[y, x] - 1)], int(q.integers(4, 8)))
    # and where the targets stand: the near one's feet, the far one's, the line the trailer runs along
    for x, y, h, n in ((63, 171, 5, 5), (70, 173, 6, 6), (78, 172, 4, 4), (140, 172, 4, 5), (147, 173, 6, 6), (154, 171, 4, 4), (93, 151, 3, 4), (99, 152, 3, 5), (133, 152, 3, 5), (139, 151, 3, 4)):
        tuft(x, y, h, G[max(0, tone[y, x] - 1)], n)
    props(b)
    # dandelions gather in drifts: specks far off, blooms close to. In between there's room
    pts = []

    def drift(x, y, rx, ry, k, set_, gap):
        got = []
        for _ in range(400):
            an, r = q.uniform(0, 6.283), q.uniform(0, 1) ** .6
            u, v = x + np.cos(an) * r * rx, y + np.sin(an) * r * ry
            if all((u - i) ** 2 + ((v - j) * 1.6) ** 2 > gap * gap for i, j in got):
                got.append((u, v))
            if len(got) == k:
                break
        for u, v in got:
            pts.append((v, u, set_[q.integers(len(set_))]))
    for x, y, rx, ry, k in ((14, 130, 22, 3, 12), (100, 129, 30, 3, 13), (172, 129, 26, 3, 12), (226, 131, 16, 4, 8), (76, 138, 24, 3, 9), (170, 139, 20, 3, 7)):
        drift(x, y, rx, ry, k, BLOOM_S, 6)
    for x, y, rx, ry, k in ((14, 160, 15, 6, 7), (84, 158, 15, 4, 5), (220, 163, 24, 5, 8), (150, 176, 15, 4, 5)):
        drift(x, y, rx, ry, k, BLOOM_M, 9)
    for x, y, rx, ry, k in ((74, 200, 22, 6, 6), (120, 206, 24, 7, 7), (60, 212, 16, 8, 5), (246, 203, 12, 12, 6), (150, 214, 14, 6, 3), (246, 214, 10, 5, 2)):
        drift(x, y, rx, ry, k, BLOOM, 12)
    for v, u, s in sorted(pts, key=lambda p: p[0]):
        x, y = int(u), int(v)
        if y + len(s) > 226 or (24 < x < 66 and 116 < y < 150) or (232 < x < 250 and 120 < y < 156):
            continue
        fl = q.random() < .5
        for j, r in enumerate(s):
            for i, ch in enumerate(r[::-1] if fl else r):
                if ch in BK:
                    b.dot(BK[ch], (x + i, y + j))
    # the front edge: long dark grass with the sun in its tips
    for x in range(-3, 258, 7):
        hh = 9 + 5 * abs(np.sin(x * .7)) + (4 if x < 60 or x > 210 else 0)
        b.clump(x + int(q.integers(0, 4)), 226, hh, ('g0', 'g1', 'g3'), seed=x, n=7, lean=int(q.integers(-1, 3)))


def props(b):
    F, L, xx, yy, o = b.fill, b.line, b.xx, b.yy, b.o

    def cast(x, y, rx, ry):
        """a shadow lying on the grass, broken along the blades"""
        q = np.random.default_rng(int(x))
        for d in range(-ry, ry + 1):
            w = rx * np.sqrt(max(0, 1 - (d / (ry + .5)) ** 2))
            for v in range(max(0, int(x - w - q.integers(0, 4))), min(256, int(x + w + q.integers(0, 5)))):
                o[y + d, v] = b.ink['g0' if abs(d) < ry else 'g1']

    # flag pole
    cast(200, 150, 9, 1)
    b.box('Y1', 190, 107, 191, 150); b.box('Y3', 191, 107, 192, 150)
    b.box('Y2', 189, 104, 193, 107); b.box('Y1', 189, 104, 191, 105)
    # the can's post: split cedar
    cast(249, 154, 11, 2)
    for x, c in zip(range(239, 247), ('l3', 'l4', 'l3', 'l3', 'l2', 'l2', 'l1', 'l0')):
        b.box(c, x, 126, x + 1, 154)
    b.box('l4', 240, 124, 246, 126); b.box('l3', 239, 126, 247, 127); b.box('l0', 239, 133, 247, 134); b.box('l1', 245, 126, 247, 154)
    for x, y, n in ((241, 129, 9), (243, 136, 12), (241, 143, 7), (244, 127, 5)):
        b.box('l1', x, y, x + 1, y + n)
    # the pie's stump
    cast(58, 147, 19, 2)
    cast(56, 146, 14, 2)
    for x in range(33, 62):
        f = (x - 33) / 28.
        c = 'l3' if f < .16 else 'l2' if f < .55 else 'l1' if f < .85 else 'l0'
        y1 = 146 + round(2.4 * np.sin(f * np.pi))
        b.box(c, x, 132, x + 1, y1 + 1)
        if (x * 5) % 7 < 2:
            b.box({'l3': 'l2', 'l2': 'l1', 'l1': 'l0', 'l0': 'l0'}[c], x, 136 + x % 3, x + 1, y1 - x % 2 + 1)
    b.oval('l1', 47.5, 132, 14.6, 4.6); b.oval('l4', 47.5, 131.2, 14.2, 4.2)
    for rx, ry in ((11, 3), (7, 1.8)):
        b.put(b.ell(47.5, 131.2, rx, ry) & ~b.ell(47.5, 131.2, rx - 1.3, ry - .75), 'l3')
    for x, y, h, s in ((31, 149, 8, 1), (36, 150, 6, 2), (55, 151, 6, 3), (81, 150, 5, 4), (237, 155, 7, 5), (247, 155, 8, 6), (188, 151, 6, 7), (193, 151, 5, 8)):
        b.clump(x, y, h, ('g1', 'g2', 'g4'), seed=s, n=5)


F35 = {'H': '101101111101101', 'U': '101101101101111', 'R': '110101110101101', 'I': '111010010010111',
       'C': '111100100100111', 'A': '010101111101101', 'N': '111101101101101', 'E': '111100110100111'}
F34 = {'H': '101101111101', 'U': '101101101111', 'R': '110101110101', 'I': '111010010111',        # for the small board
       'C': '111100100111', 'A': '010101111101', 'N': '110101101101', 'E': '111110100111'}

LIME, LIME2, LIME3 = '#b8f020', '#dcff70', '#7cb010'
WHITE, PAPER = '#f8f8f8', '#d0d4e0'
INK, BLUE, RED, GOLD, GOLD2 = '#181820', '#38a8f0', '#e83030', '#f8d820', '#d89810'
WOOD, WOOD2, OUT, SHAD, TYRE = '#d89040', '#8c5420', '#101018', '#3c701c', '#505868'


TC = {'ink': '#201830', 'ink2': '#504868', 'blue': '#38a8f0', 'blue2': '#2070c8', 'red': '#e83838', 'red2': '#a01838',
      'gold': '#f8d830', 'gold2': '#d89020', 'wood': '#885020', 'white': '#f8f8f0', 'paper': '#c0c8e0',
      'lime2': '#e0f868', 'lime': '#a8e020', 'lime3': '#68a818', 'shade': '#185840'}


def target(rw, cols, rows, cy, foam, trailer=False):
    """Lime foam block with a paper face. rw = ring width; the bullseye is at
    (cols*4, cy); foam = (half width, above, below the bullseye)."""
    W, H = cols * 8, rows * 8
    cx = W // 2
    hw, up, dn = foam
    big = rw > 4
    o = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    op = o.load()
    C = {k: rgb(v) for k, v in TC.items()}

    def box(x0, y0, x1, y1, c):
        for y in range(max(0, int(y0)), min(H, int(y1) + 1)):
            for x in range(max(0, int(x0)), min(W, int(x1) + 1)):
                op[x, y] = C[c]

    def dot(x, y, c, only=None):
        if 0 <= x < W and 0 <= y < H and (only is None or op[x, y] in [C[k] for k in only]):
            op[x, y] = C[c]
    rr = random.Random(int(rw * 10))
    dep = 6 if big else 3
    x0, x1, y0, y1 = cx - hw, cx + hw - 1, cy - up, cy + dn - 1
    # cast shadow on the grass: to the right and a little forward, broken at the ends
    for k, y in enumerate(range(H - (6 if big else 5), H)):
        q = [.72, .9, 1, 1, .92, .7][k + (0 if big else 1)]
        for x in range(int(cx + 5 - q * (W / 2 - 6)) - k % 2, min(W, int(cx + 4 + q * (W / 2 - 5)) + k % 2)):
            dot(x, y, 'shade')
    if trailer:
        wy = H - 7
        box(1, wy - 5, W - 2, wy - 2, 'ink'); box(2, wy - 4, W - 3, wy - 4, 'paper'); box(2, wy - 3, W - 3, wy - 3, 'ink2')      # draw bar, both ends
        box(x0 - 4, y1 + 1, x1 + 10, wy - 1, 'ink')
        box(x0 - 3, y1 + 2, x1 + 9, y1 + 2, 'gold'); box(x0 - 3, y1 + 3, x1 + 9, wy - 4, 'gold2'); box(x0 - 3, wy - 3, x1 + 9, wy - 2, 'wood')
        for x in range(x0 + 6, x1 + 8, 11):                          # planks
            box(x, y1 + 2, x, wy - 3, 'wood')
        for wx in (x0 + 7, x1 - 2):
            for y in range(-6, 7):
                for x in range(-6, 7):
                    d = math.hypot(x, y)
                    if d < 6.4:
                        dot(wx + x, wy + y, 'ink' if d > 4.6 and not (x + y < -5 and d < 5.8) else 'ink2' if d > 2.6 else 'white' if x + y < -1 else 'paper' if d > 1 else 'ink')
    else:
        w = 4 if big else 3
        n = H - 3 - (y1 - 4)
        for sx in (-1, 1):                                           # splayed legs, lit from the left
            for k in range(n):
                f = k / n
                lx = int(cx + sx * (hw - 6 + (9 if big else 6) * f)) - (w // 2 if sx < 0 else w // 2 - (dep // 2))
                y = y1 - 4 + k
                box(lx - 1, y, lx + w, y, 'ink')
                box(lx, y, lx + w - 1, y, 'gold2')
                dot(lx, y, 'gold')
                box(lx + w - 1 - (w > 3), y, lx + w - 1, y, 'wood')
                if k < 9:
                    box(lx, y, lx + w - 1, y, 'wood')                # the block's shadow on them
            box(lx - 1, H - 3, lx + w, H - 3, 'ink')
    # the block: front, and its right side in shade, built of glued sheets
    box(x0 - 1, y0 - 1, x1 + dep + 1, y1 + 1, 'ink')
    box(x1 + 1, y0, x1 + dep, y1, 'lime3')
    box(x1 + dep - 1, y0 + 2, x1 + dep, y1, 'shade')
    box(x0, y0, x1, y1, 'lime')
    box(x0, y0, x1 + dep, y0 + 1, 'lime2')
    box(x0, y0, x0 + (1 if big else 0), y1 - 1, 'lime2')
    box(x0, y1 - 1, x1, y1, 'lime3')
    seam = 9 if big else 7
    for k, y in enumerate(range(y0 + seam + (5 if big else 2), y1 - 3, seam)):
        a = x0 + 1
        while a < x1:
            ln = rr.randrange(7, 17)
            box(a, y, min(x1, a + ln), y, 'lime3')
            a += ln + rr.randrange(2, 6)
        box(x1 + 1, y, x1 + dep, y, 'shade')
    # the paper face, with its shadow on the foam
    ph = int(rw * 4 + (2 if big else 1))                          # (the small board needs the room round it)
    box(cx - ph + 1, cy - ph + 1, cx + ph, cy + ph, 'lime3')
    box(cx - ph, cy - ph, cx + ph - 1, cy + ph - 1, 'white')
    box(cx - ph, cy + ph - 1, cx + ph - 1, cy + ph - 1, 'paper'); box(cx + ph - 1, cy - ph, cx + ph - 1, cy + ph - 1, 'paper')
    # rings, each with its scoring line; the sunny edge of every line left clean
    for y in range(H):
        for x in range(W):
            d = math.hypot(x + .5 - cx, y + .5 - cy)
            for k, c, c2 in ((1, 'gold', 'gold2'), (2, 'red', 'red2'), (3, 'blue', 'blue2'), (4, 'ink', 'ink2')):
                if d < rw * k:
                    op[x, y] = C[c]
                    if big and k > 1 and abs(d - rw * (k - .5)) < .5:
                        op[x, y] = C[c2]
                    if big and k == 1 and 2.2 < d < 3.3:
                        op[x, y] = C[c2]
                    break
    if big:
        op[cx, cy] = op[cx - 1, cy] = op[cx, cy - 1] = op[cx - 1, cy - 1] = C['gold2']
        # a corner of the paper has come loose, tape on the other three
        for k in range(6):
            for i in range(6 - k):
                dot(cx + ph - 1 - i, cy + ph - 1 - k, 'lime' if i + k < 4 else 'paper')
        for k in range(5):
            dot(cx + ph - 5 + k, cy + ph - 1 - k, 'ink2')
        for sx, sy in ((-1, -1), (1, -1), (-1, 1)):
            for k in range(-2, 3):
                for j in (0, 1):
                    dot(cx + sx * (ph - 1) + (k if sx * sy > 0 else k) - (1 if sx > 0 else 0), cy + sy * (ph - 1) - sy * 0 + (-k if sx * sy > 0 else k) + j - (1 if sy > 0 else 0), 'gold' if j == 0 else 'gold2')
    # old arrow holes: a dark nick, a lit lip
    n = 13 if big else 5
    while n:
        a, r = rr.random() * 6.3, rr.gauss(rw * 2.2, rw * 1.4)
        x, y = int(cx + math.cos(a) * r), int(cy + math.sin(a) * r)
        if abs(r) < rw * 1.3 or not (x0 + 3 < x < x1 - 3 and y0 + 12 < y < y1 - 3):
            continue
        under = [k for k in C if C[k] == op[x, y]][0]
        dot(x, y, 'ink2' if under == 'ink' else 'ink')
        dot(x + 1, y + 1, {'ink': 'ink2', 'blue': 'blue2', 'red': 'red2', 'white': 'paper', 'lime': 'lime2'}.get(under, under))
        n -= 1
    # HURRICANE along the top edge
    word = 'HURRICANE'
    tx, ty = cx - len(word) * 2, y0 + max(3, (up - ph - 5) // 2 + 1)
    for i, ch in enumerate(word):
        for b, v in enumerate((F35 if big else F34)[ch]):
            if v == '1':
                op[tx + i * 4 + b % 3, ty + b // 3] = C['ink']
    return o


# name -> ring width, map tiles (w, h), bullseye y in the block, foam box
TARGETS = {'near': (7, 12, 13, 46, (36, 42, 36), False),
           'far': (4, 8, 8, 27, (20, 26, 21), False),
           'tow': (5.5, 12, 10, 36, (28, 34, 28), True)}



# ------------------------------------------------------------------ the archer, from behind
from figure import Figure, ATHLETE, SS, _pimg    # noqa: E402

HERO = ATHLETE[:8] + ['#5078b0', '#304878', '#f8f8f0', '#402038', '#f8c830', '#a85c28', '#f87850', '#601028']

AW, AH = 104, 112                   # cell: right-handed, seen over the shoulder, bow to the left


class Big(Figure):
    """Helpers in final pixels on the 4x canvas."""

    def __init__(self, w=AW, h=AH):
        super().__init__(w, h, 1.0)

    def seg(self, p, q, w0, w1, col):
        (x0, y0), (x1, y1) = p, q
        L = math.hypot(x1 - x0, y1 - y0) or 1
        nx, ny = -(y1 - y0) / L, (x1 - x0) / L
        a, b = w0 / 2, w1 / 2
        self.poly([(x0 + nx * a, y0 + ny * a), (x1 + nx * b, y1 + ny * b),
                   (x1 - nx * b, y1 - ny * b), (x0 - nx * a, y0 - ny * a)], col)
        self.ell(x0, y0, a, a, col)
        self.ell(x1, y1, b, b, col)

    def poly(self, pts, col):
        self.d.polygon([(x * SS, y * SS) for x, y in pts], fill=col)

    def ell(self, x, y, rx, ry, col):
        self.d.ellipse([(x - rx) * SS, (y - ry) * SS, (x + rx) * SS, (y + ry) * SS], fill=col)

    def line(self, pts, col, w=1.0):
        self.d.line([(x * SS, y * SS) for x, y in pts], fill=col, width=max(1, int(w * SS)), joint='curve')


def curve(pts, n=10):
    """Catmull-Rom through pts"""
    P = [pts[0]] + list(pts) + [pts[-1]]
    o = []
    for i in range(1, len(P) - 2):
        for k in range(n):
            t = k / n
            o.append(tuple(.5 * ((2 * P[i][c]) + (-P[i - 1][c] + P[i + 1][c]) * t
                                 + (2 * P[i - 1][c] - 5 * P[i][c] + 4 * P[i + 1][c] - P[i + 2][c]) * t * t
                                 + (-P[i - 1][c] + 3 * P[i][c] - 3 * P[i + 1][c] + P[i + 2][c]) * t ** 3) for c in (0, 1)))
    return o + [pts[-1]]


def rot(p, o, a):
    a = math.radians(a)
    x, y = p[0] - o[0], p[1] - o[1]
    return o[0] + x * math.cos(a) - y * math.sin(a), o[1] + x * math.sin(a) + y * math.cos(a)


HIP = (66, 96)
PIN = (2, 8)                        # the top of the neck, off the middle of the head


# ---- the archer as lit forms: every part has a surface, the sun does the shading, hands and head are drawn by hand
# palette 0: 1 outline 2 skin 3 skin shade 4 hair 5 jersey 6 jersey shade 7 accent 8 jeans 9 jeans shade 10 white
#            11 plum dark 12 gold 13 leather / wood 14 jersey light 15 jersey deep (14, 15 mixed from 5, 6 in ev_arch.s)
MATS = {'top': (15, 6, 5, 14), 'band': (15, 15, 7, 7), 'skin': (3, 3, 2, 2), 'jean': (11, 9, 8, 8), 'hide': (11, 11, 13, 13), 'wood': (11, 13, 12, 10),
        'dark': (1, 11, 11, 9), 'acc': (9, 10, 7, 7), 'gold': (13, 12, 12, 10), 'white': (9, 7, 10, 10), 'hair': (4, 4, 4, 4)}
RIM = {'top': 15, 'band': 15, 'skin': 4, 'jean': 11, 'hide': 11, 'wood': 11, 'dark': 1, 'acc': 11, 'gold': 13, 'white': 9, 'hair': 1}
SUN = np.array([-.62, -.60, .50])

FISTS = '''
.OOOO..
OSSSSO.
OsssSSO
OSSSSsO
OsssSsO
OSSSSsO
.OsssO.
..OOO..'''
FIST = '''
..OOOO..
.OSSSsO.
OSSSSssO
OsssSSsO
OSSSSssO
OsssSSsO
OSSSSssO
.OsssSO.
..OOOO..'''
DRAWH = '''
...OOOO..
..OSSSSO.
OOKKSSSsO
KKKBKSSsO
OKKKKKSsO
KKKBKSssO
OOKKKSsO.
..OSSsO..
...OOO...'''
OPENH = '''
.O..O.O..
OSOOSOSO.
OSSOSOSO.
OSSSSSSOO
.OSSSSSSO
.OSSSSssO
..OSSssO.
...Ssss..'''
HIPH = '''
...OOOO..
..OSSSSO.
.OSSSSssO
OSSSSSssO
OSsSsSssO
OsOsOssO.
.O.O.OO..'''
HCH = {'O': 1, 'L': 14, 'T': 5, 'D': 6, 'X': 15, 'A': 7, 'H': 4, 's': 3, 'S': 2, 'K': 13, 'B': 11, 'W': 10, 'G': 12, 'J': 8, 'j': 9}


class Lit:
    def __init__(self, w=AW, h=AH):
        self.w, self.h = w, h
        self.a = np.zeros((h, w), np.uint8)          # colours
        self.m = np.full((h, w), '', dtype=object)   # material
        self.v = np.zeros((h, w), np.int8)           # light level
        self.y, self.x = np.mgrid[0:h, 0:w] + .5

    def put(self, mask, mat, val, lo=0, hi=3, rim=True, bias=0.):
        """paint a form; an outline goes round it, thin and coloured on the sunny side"""
        lv = np.digitize(val + bias, (-.36, .16, .66)).astype(np.int8)
        lv = np.clip(lv, lo, hi)
        if rim:
            g = np.zeros_like(mask)
            g[1:] |= mask[:-1]; g[:-1] |= mask[1:]; g[:, 1:] |= mask[:, :-1]; g[:, :-1] |= mask[:, 1:]
            sunny = np.zeros_like(mask)                 # the ring's upper-left half
            sunny[:-1] |= mask[1:]
            sunny[:, :-1] |= mask[:, 1:]
            dark = np.zeros_like(mask)
            dark[1:] |= mask[:-1]; dark[:, 1:] |= mask[:, :-1]
            ring = g & ~mask
            self.a[ring] = 1
            self.m[ring] = 'line'
            s = ring & sunny & ~dark
            self.a[s] = RIM[mat]
        self.m[mask] = mat
        self.v[mask] = lv[mask]
        self.a[mask] = np.array(MATS[mat], np.uint8)[lv[mask]]

    def cap(self, p, q, r0, r1):
        """a limb: mask and how squarely each point faces the sun"""
        (x0, y0), (x1, y1) = p, q
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy or 1
        t = np.clip(((self.x - x0) * dx + (self.y - y0) * dy) / L2, 0, 1)
        ex, ey = self.x - x0 - t * dx, self.y - y0 - t * dy
        r = r0 + (r1 - r0) * t
        d = np.hypot(ex, ey)
        nx, ny = ex / r, ey / r
        nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
        return d < r, nx * SUN[0] + ny * SUN[1] + nz * SUN[2]

    def limb(self, p, q, r0, r1, mat, **k):
        m, v = self.cap(p, q, r0, r1)
        self.put(m, mat, v, **k)
        return m

    def poly(self, pts):
        im = Image.new('L', (self.w * 4, self.h * 4))
        ImageDraw.Draw(im).polygon([(x * 4, y * 4) for x, y in pts], fill=1)
        return np.asarray(im).reshape(self.h, 4, self.w, 4).sum((1, 3)) >= 8

    def shade(self, mask, n=1, only=None):
        for mt, cols in MATS.items():
            if only and mt not in only:
                continue
            k = mask & (self.m == mt)
            self.v[k] = np.maximum(0, self.v[k] - n)
            self.a[k] = np.array(cols, np.uint8)[self.v[k]]

    def line(self, pts, col, only=None):
        im = Image.new('L', (self.w, self.h))
        ImageDraw.Draw(im).line([(int(x), int(y)) for x, y in pts], fill=1)
        k = np.asarray(im, bool)
        if only:
            k = k & (self.m == only)
        self.a[k] = col
        self.m[k] = 'line'

    def stamp(self, rows, x, y, flip=False):
        for j, r in enumerate(rows.strip('\n').split('\n')):
            for i, ch in enumerate(r[::-1] if flip else r):
                if ch != '.' and 0 <= int(y) + j < self.h and 0 <= int(x) + i < self.w:
                    self.a[int(y) + j, int(x) + i] = HCH[ch]
                    self.m[int(y) + j, int(x) + i] = 'line'

    def tidy(self):
        """no orphan pixels: a shade that touches none of its own joins its neighbours"""
        for _ in range(2):
            a = np.pad(self.a, 1)
            nb = np.stack([a[:-2, 1:-1], a[2:, 1:-1], a[1:-1, :-2], a[1:-1, 2:]])
            lone = (nb != self.a).all(0) & (self.a > 0) & np.isin(self.m, list(MATS))
            for y, x in zip(*np.nonzero(lone)):
                c = [v for v in nb[:, y, x] if v > 1]
                if c:
                    self.a[y, x] = max(set(c), key=c.count)


def lower(b):
    """belt and jeans: the same in every frame"""
    hx, hy = HIP
    for sx, x0, x1 in ((-1, hx - 8.5, hx - 10), (1, hx + 8.5, hx + 10)):
        m, v = b.cap((x0, hy + 2), (x1, AH + 14), 9.5, 9.5)
        b.put(m, 'jean', v, lo=0)
    b.line([(hx, hy + 5), (hx, AH)], 11)
    b.line([(hx + 1, hy + 7), (hx + 1, AH)], 1)
    for x in (-14, 4):                                           # back pockets, stitched
        P = [(hx + x, hy + 5), (hx + x + 9, hy + 5), (hx + x + 9, hy + 11), (hx + x + 4, hy + 14), (hx + x, hy + 11), (hx + x, hy + 5)]
        b.line(P, 9)
        b.line([(hx + x + 1, hy + 6), (hx + x + 8, hy + 6)], 13)
    b.line([(hx - 17, hy + 13), (hx - 11, hy + 15)], 9)
    b.line([(hx + 13, hy + 12), (hx + 17, hy + 14)], 11)


# (three arrows in the quiver, over the right shoulder: how the vanes stand up from the shafts, and the shafts going in)
FEATHERS = """
......OOO.......
.OOO.OLLO.......
OPPPOOLgLO.OOO..
OPqPPOLgLLOPPPO.
OPqPPOLLgLOPqPO.
OPPqPOLLgLOPqPPO
.OPqPPOLgLOPPqPO
.OPqPPOLLgOPPqPO
.OPPqPOLLgLOPqPO
..OPqPPOLgLOPqPO
..OPPqPOLgLOPqPO
...OPqPOLgLOPqPO
...OOPqOOLgOPqPO
....OOwOOLgOOqO.
.....OwOOOwOOwO.
.....OwOOOwOOwO.
.....OOwOOwOOwO.
......OwOOwOOwO.
......OwOOOwOwO.
......OOwOOwOwO.
.......OwOOwOwO.
.......OsOOsOsO.
.......OOsOsOsO.
.......OOOOOOOO."""
FCOL = {'O': 1, 'P': 4, 'q': 8, 'L': 3, 'g': 12, 'w': 10, 's': 7}
FSIZE = 16, 24
FPIN = 11, 24                        # the middle of the quiver's mouth


def rows8(t, key, w=8, h=8):
    a = np.zeros((h, w), np.uint8)
    for j, r in enumerate(t.split()):
        for i, ch in enumerate(r):
            if ch != '.':
                a[j, i] = key[ch]
    return a


def nocked(a, nock, tip):
    """an arrow on the string, going away: big loud vanes by the hand, a steel point out past the bow"""
    (x0, y0), (x1, y1) = nock, tip
    n = int(abs(x1 - x0))
    d = -1 if x1 < x0 else 1
    ys = [int(math.floor(y0 + (y1 - y0) * i / n + .5)) for i in range(n + 1)]

    def dot(x, y, c):
        if 0 <= x < a.shape[1] and 0 <= y < a.shape[0]:
            a[y, x] = c
    for i in range(n + 1):
        x = int(x0) + d * i
        dot(x, ys[i], 10 if i % 9 < 6 else 7)
        dot(x, ys[i] + 1, 6)
        if i < 13:                                               # (only by the vanes: a thin dark top edge)
            dot(x, ys[i] - 1, 1)
    up, dn = (0, 2, 4, 5, 5, 4, 4, 3, 2, 1), (0, 2, 3, 4, 4, 4, 3, 2, 1, 0)
    for k in range(10):
        x, y = int(x0) + d * (k + 2), ys[k + 2]
        for h, sgn, c, c2, o in ((up[k], -1, 4, 8, 0), (dn[k], 1, 3, 12, 1)):
            for q in range(1, h + 1):
                dot(x, y + o + sgn * q, c if q > 1 or k % 3 else c2)
            if h:
                dot(x, y + o + sgn * (h + 1), 1)
    for h in range(1, 4):
        dot(int(x0) + d * 2, ys[2] - h, 1)
    for i in (0, 1):
        dot(int(x0) + d * i, ys[i], 5); dot(int(x0) + d * i, ys[i] + 1, 8)
    for i in range(n - 3, n + 1):                                # the point
        x = int(x0) + d * i
        dot(x, ys[i], 2 if i < n else 10); dot(x, ys[i] + 1, 10 if i < n - 1 else 6)
        dot(x, ys[i] - 1, 6 if i > n - 3 else 1)
        dot(x, ys[i] + 2, 6 if i < n - 1 else 0) if i < n - 1 else None
    dot(int(x1) + d, ys[n], 6)


def archer(lh=(17, 52), rh=(34, 58), rel=None, bow_a=0, draw=None, lean=0, head=(0, 0), look=0,
           arrow=None, string=1, lbow=0, over=False, cheer=False, bow=True, back=False, tense=0, aim=False, hand=None,
           bend=1., scale=.96, nock=0, tip=None):
    """lh / rh: left (bow) hand and right hand; rel: right elbow; draw: string
    pulled to the right hand (True) or hanging straight; bow_a: bow tilt; arrow:
    (nock, tip) of the one on the string; aim: turned to the target, up the field
    and a little left, so the bow arm and the bow are foreshortened."""
    b = Lit()
    b.n = np.zeros((b.h, b.w), np.uint8)                         # the arrow: palette 3, in front
    turn = 3 if aim else 0
    hx, hy = HIP

    def sh(x, y):
        return rot((x, y), (hx, hy), lean)
    ls, rs = sh(49 + turn, 58), sh(84 + turn * .4, 58)                              # shoulders
    neck = sh(66, 50)
    hd = (neck[0] - 2 + head[0], neck[1] - 16 + head[1])

    fold = bend if draw else 0.
    sx, sy = (.98, .84) if aim else (scale, scale)               # end on: narrow, and further off

    def on_bow(x, y):
        return rot((lh[0] + x * sx, lh[1] + y * sy), lh, bow_a)
    # a recurve, braced: the limbs lean back to the archer and flick away again past the nocks; drawn, they fold
    limb = [((7.4, 47), (15.4, 40.5)), ((10., 43.5), (17.6, 37)), ((9.4, 37), (15.2, 31)), ((6., 27), (9., 23)), ((1.6, 15), (2.6, 14)), ((-1, 6), (-1, 6))]
    limb = [(p[0] + (q[0] - p[0]) * fold, p[1] + (q[1] - p[1]) * fold) for p, q in limb]
    tips = on_bow(limb[1][0] + .8, -limb[1][1]), on_bow(limb[1][0] + .8, limb[1][1])
    if arrow == 'nocked':                                        # on the braced string, the fingers round it
        arrow = on_bow(limb[1][0] + .8, nock), tip
        rh = arrow[0][0] + 4, arrow[0][1]
    b.tips = tips

    def draw_bow():
        P = [on_bow(x, -y) for x, y in limb] + [on_bow(x, y) for x, y in limb[::-1]]
        c = curve(P, 8)
        n = len(c)
        mask = np.zeros((b.h, b.w), bool)
        val = np.full((b.h, b.w), -2.)
        for i in range(n - 1):                                   # limbs taper to the tips
            f = abs(i / (n - 1) * 2 - 1)
            r = 2.35 - 1.05 * f ** 1.4
            m, v = b.cap(c[i], c[i + 1], r, r)
            val = np.where(m & ~mask, v, np.where(m, np.maximum(v, val), val))
            mask |= m
        b.put(mask, 'wood', val, lo=0, hi=2, bias=-.34)
        g = [on_bow(-1, -9), on_bow(-1, 9)]
        b.limb(g[0], g[1], 2.9, 2.9, 'dark', lo=1, hi=2)
        for f in (.24, .28, .72, .76):                           # wraps on the limbs
            x, y = c[int(f * (n - 1))]
            b.a[min(b.h - 1, int(y)), max(0, int(x) - 1):int(x) + 2] = 11
        # the string, nock to nock, on our side of the limbs; back to the fingers when it's drawn
        if draw:
            b.line([tips[0], arrow[0], tips[1]], 10)
        elif string:
            b.line([tips[0], tips[1]], 10)
        else:                                                    # (humming: the middle of it is sprites, see twang)
            for p, q in (tips, tips[::-1]):
                b.line([p, (p[0] + (q[0] - p[0]) * .13, p[1] + (q[1] - p[1]) * .13)], 10)
        for x, y in tips:                                        # its loops
            if y < b.h:
                b.a[int(y), max(0, int(x) - 1):int(x) + 1] = 10

    def left_arm():
        ex = ((ls[0] + lh[0]) / 2, (ls[1] + lh[1]) / 2 + 3 + lbow)
        b.limb(ls, ex, 5.4, 4.5, 'skin')
        b.limb(ex, lh, 4.5, 2.8 if aim else 3.0, 'skin')
        w = (ex[0] + (lh[0] - ex[0]) * .24, ex[1] + (lh[1] - ex[1]) * .24)      # leather bracer
        v = (ex[0] + (lh[0] - ex[0]) * .8, ex[1] + (lh[1] - ex[1]) * .8)
        b.limb(w, v, 4.7, 3.7, 'hide', lo=0, hi=2)
        for f in (.3, .68):
            q = (w[0] + (v[0] - w[0]) * f, w[1] + (v[1] - w[1]) * f)
            nx, ny = -(v[1] - w[1]), v[0] - w[0]
            L = math.hypot(nx, ny) or 1
            b.line([(q[0] + nx / L * 3.6, q[1] + ny / L * 3.6), (q[0] - nx / L * 3.6, q[1] - ny / L * 3.6)], 11, 'hide')
        sl = (ls[0] + (ex[0] - ls[0]) * .66, ls[1] + (ex[1] - ls[1]) * .66)
        m = b.limb(ls, sl, 7.2, 6.6, 'top')
        # the sleeve's hem, and two folds dragging to the shoulder
        nx, ny = -(sl[1] - ls[1]), sl[0] - ls[0]
        L = math.hypot(nx, ny) or 1
        nx, ny = nx / L, ny / L
        b.line([(sl[0] + nx * 2, sl[1] + ny * 2), ((sl[0] + ls[0]) / 2 + nx, (sl[1] + ls[1]) / 2 + ny)], 6, 'top')
        b.line([(sl[0] - nx * 3, sl[1] - ny * 3), ((sl[0] + ls[0]) / 2 - nx, (sl[1] + ls[1]) / 2 - ny)], 6, 'top')
        b.stamp(FISTS if aim else FIST, lh[0] - (3 if aim else 4), lh[1] - 4)

    def right_arm(hand=None):
        el = rel or ((rs[0] + rh[0]) / 2 + 12, (rs[1] + rh[1]) / 2 + 9)
        b.limb(rs, el, 5.6, 4.7, 'skin', bias=-.1)
        b.limb(el, rh, 4.8, 3.1, 'skin', bias=-.05)
        sl = (rs[0] + (el[0] - rs[0]) * .66, rs[1] + (el[1] - rs[1]) * .66)
        b.limb(rs, sl, 7.4, 6.8, 'top', bias=-.12)
        nx, ny = -(sl[1] - rs[1]), sl[0] - rs[0]
        L = math.hypot(nx, ny) or 1
        nx, ny = nx / L, ny / L
        b.line([(sl[0] + nx * 1, sl[1] + ny * 1), ((sl[0] + rs[0]) / 2 + nx * 2, (sl[1] + rs[1]) / 2 + ny * 2)], 15, 'top')
        b.line([(sl[0] - nx * 4, sl[1] - ny * 4), ((sl[0] + rs[0]) / 2 - nx * 2, (sl[1] + rs[1]) / 2 - ny * 2)], 6, 'top')
        if hand != 'later':
            b.stamp(hand or DRAWH, rh[0] - 4, rh[1] - 4)

    if bow:
        draw_bow()
    if not over:
        left_arm()
    if back:                                                    # hands meet in front of the chest
        right_arm()
    # torso: a broad back in the sponsor's jersey, lit as a surface
    edge = [sh(46 + turn, 53), sh(54 + turn * .6, 48.5), sh(66, 47), sh(78, 48.5), sh(88, 53), sh(88.5, 66), sh(83, 82), (hx + 15, hy + 1),
            (hx - 15, hy + 1), sh(51 + turn * .4, 82), sh(45.5 + turn, 66)]
    T = b.poly(edge)
    c0, c1 = sh(66.5, 48), (hx, hy)
    f = np.clip((b.y - c0[1]) / (c1[1] - c0[1]), 0, 1)
    mid = c0[0] + (c1[0] - c0[0]) * f
    half = 22 - 7 * np.clip((f - .25) / .75, 0, 1) ** .9
    s = np.clip((b.x - mid) / half, -1, 1)
    Z = 15 * np.sqrt(1 - .92 * s * s)

    def bump(p, rx, ry, h, a=0.):
        q = math.radians(a)
        u, w = b.x - p[0], b.y - p[1]
        return h * np.exp(-((u * math.cos(q) + w * math.sin(q)) / rx) ** 2 - ((-u * math.sin(q) + w * math.cos(q)) / ry) ** 2)
    Z = Z - bump(sh(66.5, 70), 3.2, 16, 1.0) + bump(sh(66, 50), 16, 4, 1.4)               # the spine, the yoke
    pull = sh(83, 59) if draw or tense else sh(80, 62)
    for a_, ln, h in ((154, 27, 1.15),):                   # cloth pulled to the drawing shoulder
        e = (pull[0] + math.cos(math.radians(a_)) * ln, pull[1] + math.sin(math.radians(a_)) * ln)
        t = np.clip(((b.x - pull[0]) * (e[0] - pull[0]) + (b.y - pull[1]) * (e[1] - pull[1])) / ln ** 2, 0, 1)
        d = np.hypot(b.x - pull[0] - t * (e[0] - pull[0]), b.y - pull[1] - t * (e[1] - pull[1]))
        Z = Z + h * np.exp(-(d / 1.9) ** 2) * (1 - .6 * t)
    gy, gx = np.gradient(Z)
    n = np.sqrt(gx * gx + gy * gy + 1)
    val = (-gx * SUN[0] - gy * SUN[1] + SUN[2]) / n
    b.put(T, 'top', val, bias=.06)
    # the stripe across the back, bent by the body
    st = b.poly([sh(46, 66.5), sh(66, 68), sh(88, 66.5), sh(87, 71), sh(66, 72.8), sh(47, 71)]) & T
    v0 = b.v.copy()
    b.m[st] = 'band'
    b.v[st] = np.clip(v0[st] + 1, 2, 3)
    b.a[st] = 7
    # belt
    m, v = b.cap((hx - 14, hy - 1.5), (hx + 14, hy - 1.5), 2.2, 2.2)
    b.put(m, 'dark', v, lo=1, hi=2)
    for x in (-1, -13):                                          # the loops it goes through
        b.a[int(hy - 3):int(hy + 1), int(hx + x - 1):int(hx + x + 3)] = 1, 8, 9, 1
    if draw:                                                     # the drawing arm: elbow high, forearm past the throat
        el = rel
        b.shade(b.cap((rs[0] - 2, rs[1] + 5), (el[0] - 2, el[1] + 8), 6.5, 5)[0], 1, ('top', 'band'))
        b.limb(rs, el, 5.6, 5.0, 'skin', bias=-.1)
        b.limb(el, rh, 5.0, 3.1, 'skin', bias=.05)
        sl = (rs[0] + (el[0] - rs[0]) * .62, rs[1] + (el[1] - rs[1]) * .62)
        b.limb(rs, sl, 7.6, 7.0, 'top', bias=-.1)
        nx, ny = -(sl[1] - rs[1]), sl[0] - rs[0]
        L = math.hypot(nx, ny) or 1
        nx, ny = nx / L, ny / L
        b.line([(sl[0] + nx * 1, sl[1] + ny * 1), ((sl[0] + rs[0]) / 2 + nx * 2, (sl[1] + rs[1]) / 2 + ny * 2)], 15, 'top')
    # neck, and the head's shadow on the shoulders
    was = [q.copy() for q in (b.a, b.m, b.v)]
    b.limb(neck, (hd[0] + 1, hd[1] + 8), 4.6, 4.4, 'skin', hi=1)
    cx = (neck[0] + hd[0] + 1) / 2 + .5
    under = b.y > neck[1] - 2 + 3.2 * ((b.x - cx) / 8) ** 2
    for q, o in zip((b.a, b.m, b.v), was):
        q[under] = o[under]
    b.shade(b.poly([(hd[0] - 6, neck[1] - 4), (hd[0] + 11, neck[1] - 4), (hd[0] + 15, neck[1] + 5), (hd[0] + 6, neck[1] + 8), (hd[0] - 4, neck[1] + 3)]) & T, 1, ('top',))
    # the collar, closed: from behind it's highest in the middle and goes away round the neck
    for x in range(int(cx) - 7, int(cx) + 8):
        t = (x + .5 - cx) / 8
        y = int(neck[1] - 3 + 3.2 * t * t)
        b.a[y, x], b.a[y + 1, x], b.a[y + 2, x] = (1, 7, 7) if abs(t) < .8 else (b.a[y, x], 1, 1)
        b.a[y + 3, x] = 15
        b.m[y:y + 4, x] = 'line'
    # quiver: strap, its shadow, the tube over the right hip, three loud fletchings
    q0, q1 = sh(80, 68), sh(87, 95)
    t0, t1 = sh(50, 53), sh(79, 90)
    b.shade(b.cap((t0[0] + 1, t0[1] + 3), (t1[0] + 1, t1[1] + 3), 1.6, 1.6)[0], 1, ('top', 'band'))
    b.shade(b.cap((q0[0] - 1, q0[1] + 4), (q1[0] - 5, q1[1] + 1), 7.5, 6.5)[0], 1, ('top', 'band', 'jean'))
    m, v = b.cap(t0, t1, 1.7, 1.7)
    b.put(m & T, 'hide', v, lo=0, hi=2, rim=False)
    b.line([(t0[0] - 1.6, t0[1] + 1), (t1[0] - 1.6, t1[1] + 1)], 11, 'top')
    was, w_m = b.a.copy(), b.m.copy()
    fx, fy = int(round(q0[0])) - FPIN[0], int(round(q0[1])) - FPIN[1]
    b.feather = fx, fy
    hole = np.zeros((b.h, b.w), bool)
    hole[fy:fy + FSIZE[1], fx:fx + FSIZE[0]] = rows8(FEATHERS, FCOL, *FSIZE) > 0
    u = ((q1[0] - q0[0]) / 31., (q1[1] - q0[1]) / 31.)
    b.limb(q0, q1, 6.6, 5.2, 'hide', lo=0, hi=2, bias=-.08)
    lid = (b.x - q0[0]) * u[0] + (b.y - q0[1]) * u[1] < 0        # open at the top: cut it off, and look in
    b.a[lid], b.m[lid] = was[lid], w_m[lid]
    b.limb((q0[0] - 3.4, q0[1] - .6), (q0[0] + 3.4, q0[1] - 2.4), 2.4, 2.4, 'dark', lo=1, hi=1)
    b.a[hole] = 255
    b.line([(q0[0] - 3 + u[0] * 3, q0[1] + 3), (q1[0] - 3, q1[1] - 2)], 12, 'hide')       # stitching
    for i in range(5, 30, 4):
        x, y = q0[0] - 3 + u[0] * i, q0[1] + 1 + u[1] * i
        if 0 <= int(y) < b.h and b.a[int(y), int(x)] == 12:
            b.a[int(y):int(y) + 2, int(x) - 1:int(x) + 1] = 13
    b.limb((q0[0] - 4.6, q0[1] + 1.4), (q0[0] + 5, q0[1] - 1.4), 2.3, 2.3, 'acc', lo=1)
    e0 = (q0[0] + u[0] * 24, q0[1] + u[1] * 24)
    b.limb((e0[0] - 3.6, e0[1] + 1.4), (e0[0] + 4.2, e0[1] - 1.2), 1.5, 1.5, 'dark', lo=1, hi=1)
    k = T & (b.a == was) & (b.x > q0[0] + (b.y - q0[1]) * u[0] / u[1]) & (b.y > q0[1] - 4)
    b.a[k], b.m[k] = 15, 'line'                                  # (what shows of him past it is in its shade)
    quiver, q_m = np.where(b.a != was, b.a, 0), b.m.copy()       # it's on this side of his arm; the hand is on this side of it

    def on_top(el):
        k = b.cap(el, rh, 6., 4.2)[0]
        k[int(rh[1]) - 4:int(rh[1]) + 5, int(rh[0]) - 4:int(rh[0]) + 5] = True
        k = ~k & (quiver > 0)
        b.a[k], b.m[k] = quiver[k], q_m[k]
    if not cheer and not back and not draw:
        # its shadow on the back
        el = rel or rh
        b.shade(b.cap((rs[0] - 2, rs[1] + 4), (el[0] - 2, el[1] + 5), 6.5, 5)[0], 1, ('top', 'band', 'hide'))
        right_arm(HIPH if rh[1] > 70 else OPENH)
        on_top(el)
    b.m[b.a == 255] = ''
    b.a[b.a == 255] = 0
    b.tidy()
    b.pin = int(round(hd[0] + PIN[0])), int(round(hd[1] + PIN[1]))
    body, b.a, b.m = b.a, np.zeros_like(b.a), np.full_like(b.m, '')                       # the head goes here; these are nearer
    if draw:
        b.stamp(DRAWH, rh[0] - 4, rh[1] - 4)
    if cheer:
        right_arm(OPENH)
        k = (quiver > 0) & ~b.cap(rel, rh, 6., 4.2)[0]
        b.a[k], b.m[k] = 0, ''
    if over:
        left_arm()
    b.a, b.f = np.where(b.a > 0, b.a, body), b.a
    if arrow:
        nocked(b.n, *arrow)
    return b


ARCHER = {
    'idle': dict(lh=(24, 78), rel=(88, 80), back=True, bow_a=-24, lbow=4, head=(0, 1), arrow='nocked', nock=4, tip=(7, 91)),
    'raise': dict(lh=(25, 43), rel=(88, 62), back=True, aim=True, look=-1, lbow=1, arrow='nocked', nock=-1, tip=(3, 34)),
    'draw1': dict(lh=(25, 41), rh=(47, 44), rel=(93, 51), draw=True, bend=.4, aim=True, look=-1, lean=1, arrow=((43, 44), (9, 33))),
    'draw2': dict(lh=(25, 41), rh=(54, 45), rel=(96, 47), draw=True, bend=.75, aim=True, look=-1, lean=1, arrow=((50, 45), (15, 34))),
    'draw3': dict(lh=(24, 41), rh=(60, 46), rel=(95, 44), draw=True, aim=True, look=-1, lean=2, arrow=((56, 46), (18, 34))),
    'loose': dict(lh=(23, 42), rh=(83, 41), rel=(98, 51), aim=True, look=-1, lean=2, string=0),
    'loose2': dict(lh=(22, 43), rh=(90, 37), rel=(99, 53), aim=True, look=-1, lean=3, string=0),
    'lower': dict(lh=(21, 54), rh=(93, 78), rel=(98, 66), aim=True, look=-1, lean=1, bow_a=-11, lbow=2),
    'watch': dict(lh=(18, 60), rh=(84, 84), rel=(97, 74), bow_a=-12, lbow=3, lean=-3, head=(-3, 0), look=-1),
    'nock': dict(lh=(24, 74), rh=(82, 42), rel=(100, 50), bow_a=-20, lbow=4),
    'cheer': dict(lh=(34, 38), rh=(86, 20), rel=(94, 41), bow_a=40, lbow=6, cheer=True, over=True, head=(0, -1), scale=.84),
    'cheer2': dict(lh=(31, 41), rh=(88, 26), rel=(95, 45), bow_a=33, lbow=6, cheer=True, over=True, head=(0, 1), scale=.84),
    'sad': dict(lh=(30, 88), rh=(76, 33), rel=(98, 48), bow_a=-38, lbow=2, cheer=True, head=(-1, 5), lean=-2),
}


# ---- the heads: whoever is up, their own sprite in their own colours (palette 7), pinned to the top of the neck.
# From behind for the shooting, round to us for everything they feel about it
_H = dict(s=11.5, sun=(-.62, .60, .50))
LOOKS = {'back': people.Pose(yaw=172, nape=True, **_H), 'aim': people.Pose(yaw=150, left=True, nape=True, **_H), 'turn': people.Pose(yaw=104, **_H),
         'look': people.Pose(yaw=44, **_H), 'laugh': people.Pose(yaw=42, pitch=2, face='laugh', **_H),
         'yell': people.Pose(yaw=36, pitch=-8, face='yell', **_H), 'ow': people.Pose(yaw=66, pitch=-12, face='ow', **_H)}
LOOK_OF = {'idle': 'back', 'nock': 'back', 'cheer': 'laugh', 'cheer2': 'yell', 'sad': 'ow'}          # the rest: aim
HEAD_AT = 480                       # OBJ tiles: eight blocks of 16x16


def archer_cells():
    """frames as layers: the body, then what goes in front of the head (the drawing hand, a raised arm), then the arrow"""
    legs = Lit()
    lower(legs)
    legs.tidy()
    r = {n: archer(**kw) for n, kw in ARCHER.items()}
    faces = people.render([(i, p) for i in range(people.N) for p in LOOKS.values()])
    cells = {}
    for n, b in r.items():
        look = LOOK_OF.get(n, 'aim')
        any_, all_ = np.zeros((2, AH + 64, AW + 64), bool)       # where anybody's head might be, where everybody's is
        h = np.array([faces[i, LOOKS[l]] > 0 for l in ((look, 'turn', 'look') if n == 'idle' else (look,)) for i in range(people.N)])
        box = slice(b.pin[1], b.pin[1] + 64), slice(b.pin[0], b.pin[0] + 64)
        any_[box], all_[box] = h.any(0), h.all(0)
        any_, all_ = any_[32:-32, 32:-32], all_[32:-32, 32:-32]
        f = np.where(any_, b.f, 0)
        a = np.where((f > 0) | all_, 0, b.a)
        for x, y, sz in cut(f) if f.any() else ():               # those pieces bring along whatever else is in them that no head comes near
            k = np.zeros(f.shape, bool)
            k[max(0, y):y + sz, max(0, x):x + sz] = True
            k &= ~any_ & (a > 0)
            f[k], a[k] = a[k], 0
        cells[n] = a, f, b.n
    return cells, legs.a, [b.feather for b in r.values()], {n: b.tips for n, b in r.items()}, {n: b.pin for n, b in r.items()}, faces


def pack_heads(faces, room):
    """everybody's heads as blocks, wherever there's room: how many, where each goes (off the pin), the top halves, the bottoms"""
    from art_dive import cover
    blobs = []
    for i in range(people.N):
        for k, p in enumerate(LOOKS.values()):
            a = faces[i, p]
            at = cover(Image.fromarray(a))
            # (a chin's block reaches up from the chin, not down over the shoulders: there's enough on those lines)
            at = [(x, 32 if 32 < y and not a[48:, max(0, x):x + 16].any() else y) for x, y in at]
            assert len(at) <= 8, (i, k, len(at))
            bl = [grab(a, x, y, 16) for x, y in at]
            blobs.append((bytes([len(at)]) + bytes(v & 255 for x, y in at for v in (x - 32, y - 32))
                          + b''.join(tb(q[r * 8:r * 8 + 8, c * 8:c * 8 + 8]) for r in (0, 1) for q in bl for c in (0, 1)), i * len(LOOKS) + k))
    bins, where = [b''] * len(room), {}
    for d, k in sorted(blobs, key=lambda q: -len(q[0])):
        j = next(j for j in range(len(room)) if len(bins[j]) + len(d) <= room[j])
        where[k] = j, len(bins[j])
        bins[j] += d
    for j, d in enumerate(bins):
        out('arch_heads%d.bin' % j, d or b'\0')
    return ['ar_heads: .faraddr ' + ', '.join('arch_heads%d+%d' % where[k] for k in sorted(where))], [r - len(b) for r, b in zip(room, bins)]



# ------------------------------------------------------------------ sprites
OPAL = {
    1: ['#000000', '#281828', '#f8c890', '#c87858', '#a84820', '#f8f8f0', '#a8b0d8', '#d83030', '#f87858', '#901c38',
        '#38b0b0', '#583048', '#f8d848', '#c88828', '#186880', '#7078a0'],
    2: ['#000000', '#201828', '#f8c890', '#c87850', '#482830', '#40a8f0', '#2058b0', '#f8f8f0', '#d0a470', '#704038',
        '#f8f0a8', '#403050', '#f8d030', '#c87820', '#d0d8e8', '#7078a0'],
    # arrows, reticle, digits, sparks: 13 = the reticle (recoloured as it locks)
    3: ['#000000', '#101018', '#f8f8f8', '#b8f020', '#f850a0', '#f88820', '#383860', '#8890c8', '#e83030', '#f8d820',
        '#c0c8d8', '#50d0f8', '#407020', '#f8f8f8', '#d89810', '#a07048'],
    # the inset face, balloon, can, pie
    4: ['#000000', '#181820', '#f8f8f8', '#f8d820', '#d89810', '#e83030', '#a01828', '#38a8f0', '#1868b8', '#c8a878',
        '#e8a850', '#a86828', '#c8d0dc', '#788090', '#f898a8', '#f8ecc8'],
    # goose, cloud
    5: ['#000000', '#201820', '#403440', '#f8f8f8', '#a07850', '#705038', '#d8c098', '#f8a020', '#e83030', '#d8e4f4',
        '#a8bcdc', '#687898', '#f8b0b8', '#48a0e8', '#f8f0d8', '#907060'],
    # flag, fluff, dust, splash, leaves, clocks
    6: ['#000000', '#282838', '#f8f8f8', '#f04030', '#a82020', '#f8c020', '#d0d0f0', '#88b8e8', '#185840', '#c8b080',
        '#907850', '#80b838', '#307030', '#a85820', '#a098d8', '#f8f0c0'],
}
OPAL = {k: [hexrgb(c) if isinstance(c, str) else tuple(c) for c in v] for k, v in OPAL.items()}


class Art(Big):
    def out(self, outline=True):
        return np.asarray(self.cell(outline))


def arrow_cell(w, h, tip, tail, vr, tw=0, sw=1.0):
    """An arrow seen from behind: shaft from tip to tail, three vanes round the nock."""
    b = Art(w, h)
    b.line([tip, tail], 6, sw + .5)
    b.line([(tip[0] + .3, tip[1] - .3), (tail[0] + .3, tail[1] - .3)], 7, max(.6, sw * .5))
    dx, dy = tail[0] - tip[0], tail[1] - tip[1]
    L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L
    fl = min(L * .42, vr * 1.7)
    for k, c in ((210 + tw, 4), (330 + tw, 4), (90 + tw, 3)):
        a = math.radians(k)
        vx, vy = math.cos(a) * vr, -math.sin(a) * vr
        t0 = (tail[0] - ux * fl, tail[1] - uy * fl)
        t1 = (tail[0] - ux * .4, tail[1] - uy * .4)
        b.poly([t0, (t0[0] + vx * .75, t0[1] + vy * .75), (t1[0] + vx, t1[1] + vy), t1], c)
    b.ell(tail[0], tail[1], max(.8, vr * .24), max(.8, vr * .24), 5)
    return b.out()


class Small(Art):
    """the same drawing at another size (still drawn on the 4x canvas, not resampled)"""
    k = 1.

    def poly(self, pts, col):
        super().poly([(x * self.k, y * self.k) for x, y in pts], col)

    def ell(self, x, y, rx, ry, col):
        k = self.k
        super().ell(x * k, y * k, rx * k, ry * k, col)

    def line(self, pts, col, w=1.0):
        super().line([(x * self.k, y * self.k) for x, y in pts], col, w * self.k)


def goose(kind):
    b = Small(32, 32)
    b.k = .8
    g, w, br, br2, tan = 2, 3, 4, 5, 6
    y = 25
    st = {'walk1': 3, 'walk2': -3, 'honk': 0}[kind]
    for sx, o in ((17, st), (22, -st)):                       # big silly feet
        b.line([(sx, y + 6), (sx + o * .6, 36.5)], 7, 1.7)
        b.poly([(sx + o * .6 - 1.5, 38), (sx + o * .6 + 4.6, 38), (sx + o * .6 + 1, 35.6)], 7)
    b.poly([(5, y - 5), (12, y - 6), (12, y + 5)], g)          # tail
    b.poly([(6, y - 1), (13, y - 1), (12, y + 5)], w)
    b.ell(18, y, 10.4, 7.6, br)
    b.ell(24.5, y + 1.0, 5.4, 6.2, tan)
    b.ell(16, y + 4.4, 7, 2.8, 14)
    if kind == 'honk':
        for a, l in ((-62, 17), (-84, 18), (-106, 16), (-128, 13)):       # wings up: MAXIMUM GOOSE
            q = math.radians(a)
            b.seg((15, y - 3), (15 + math.cos(q) * l, y - 3 + math.sin(q) * l), 7, 4, br2)
        b.seg((15, y - 3), (13, y - 13), 6, 5, br)
        nk = [(25, y - 2), (28, y - 7), (31, y - 10)]
        hd = (32.5, y - 11.5)
    else:
        b.ell(16, y - 1.4, 8.4, 4.8, br2)
        b.line([(9, y - 1), (22, y - 1)], br, 1)
        b.line([(9, y + 1.4), (20, y + 1.4)], br, 1)
        nk = [(25, y - 2), (27.5, y - 8), (26.5, y - 15)]
        hd = (28, y - 17)
    b.line(curve(nk, 6), g, 5)
    b.ell(hd[0], hd[1], 4.2, 3.6, g)
    b.ell(hd[0] - .8, hd[1] + 1.6, 2.4, 2.4, w)
    if kind == 'honk':
        b.poly([(hd[0] + 3, hd[1] - 2.4), (hd[0] + 7.4, hd[1] - 5), (hd[0] + 4, hd[1] + .4)], 7)
        b.poly([(hd[0] + 3, hd[1] + .8), (hd[0] + 7.0, hd[1] + 4), (hd[0] + 2.6, hd[1] + 3)], 7)
        b.poly([(hd[0] + 3, hd[1] - .8), (hd[0] + 6, hd[1] + .2), (hd[0] + 3, hd[1] + 1.4)], 8)
        b.line([(hd[0] - 1.4, hd[1] - 3.2), (hd[0] + 2.4, hd[1] - 1.2)], 8, 1.4)       # the brow of fury
        b.ell(hd[0] + 1.4, hd[1] - .4, 1.0, 1.0, w)
    else:
        b.poly([(hd[0] + 3, hd[1] - 1.4), (hd[0] + 8, hd[1] + .8), (hd[0] + 3, hd[1] + 2)], 7)
        b.ell(hd[0] + 1.4, hd[1] - 1.0, 1.1, 1.1, w)
    return b.out()


def cloud():
    b = Art(56, 28)
    for c, o in ((10, 0), (9, -1.3), (3, -2.8)):
        for x, y, r in ((12, 18, 7), (23, 13, 10), (36, 14, 9), (45, 19, 6)):
            b.ell(x - (0 if c == 10 else .8), y + o, r * (1 if c != 3 else .86), r * (1 if c != 3 else .8), c)
        b.poly([(9, 17 + o), (48, 17 + o), (47, 25 + o), (10, 25 + o)], c)
    return b.out()


def face(kind):
    b = Art(24, 16)
    if kind == 'nap':
        for x in (6, 17):
            b.d.arc([(x - 3) * SS, 1 * SS, (x + 3) * SS, 6 * SS], 10, 170, fill=11, width=5)
        b.d.arc([8.5 * SS, 5 * SS, 14.5 * SS, 11 * SS], 10, 170, fill=11, width=5)
        b.ell(2.5, 8, 2, 1.3, 12)
        b.ell(20.5, 8, 2, 1.3, 12)
    else:
        for x in (6, 17):
            b.line([(x - 2.4, 1.5), (x + 2.4, 6.5)], 1, 1.3)
            b.line([(x + 2.4, 1.5), (x - 2.4, 6.5)], 1, 1.3)
        b.ell(11.5, 11, 3, 3.4, 1)
        b.ell(11.5, 12, 1.6, 1.8, 8)
    return b.out(False)


F35X = dict(F35, O='111101101101111', K='101101110101101', W='101101101111101', Y='101101010010010',
            P='110101110100100', S='111100111001111')
F35X['!'] = '010010010000010'
F35X['?'] = '110001010000010'


def bubble(txt, col=8):
    w = len(txt) * 4 + 7
    W = (w + 7) // 8 * 8
    b = np.zeros((16, W), np.uint8)
    b[1:11, 1:w - 1] = 3
    b[0, 2:w - 2] = b[11, 2:w - 2] = 1
    b[2:10, 0] = b[2:10, w - 1] = 1
    b[1, 1] = b[1, w - 2] = b[10, 1] = b[10, w - 2] = 1
    for i, k in enumerate((4, 3, 2, 1)):
        b[11 + i, 5:5 + k] = 3
        b[11 + i, 4] = b[11 + i, 5 + k] = 1
    b[15, 5] = 1
    for i, ch in enumerate(txt):
        for q, v in enumerate(F35X[ch]):
            if v == '1':
                b[3 + q // 3, 4 + i * 4 + q % 3] = col
    return b


DIG = {'0': ['.###.', '##.##', '##.##', '##.##', '##.##', '.###.'], '1': ['.##..', '###..', '.##..', '.##..', '.##..', '####.'],
       '2': ['####.', '...##', '.###.', '##...', '##...', '#####'], '3': ['####.', '...##', '.###.', '...##', '...##', '####.'],
       '4': ['##.##', '##.##', '#####', '...##', '...##', '...##'], '5': ['#####', '##...', '####.', '...##', '...##', '####.'],
       '6': ['.###.', '##...', '####.', '##.##', '##.##', '.###.'], '7': ['#####', '...##', '..##.', '..##.', '.##..', '.##..'],
       '8': ['.###.', '##.##', '.###.', '##.##', '##.##', '.###.'], '9': ['.###.', '##.##', '##.##', '.####', '...##', '.###.'],
       '+': ['.....', '..#..', '..#..', '#####', '..#..', '..#..'], '-': ['.....', '.....', '.....', '#####', '.....', '.....']}


def digit(ch, col=2):
    a = np.zeros((8, 8), np.uint8)
    for y, r in enumerate(DIG[ch]):
        for x, c in enumerate(r):
            if c == '#':
                a[y + 1, x + 1] = col
    m = a > 0
    n = np.zeros_like(m)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            n |= np.roll(np.roll(m, dy, 0), dx, 1)
    a[n & ~m] = 1
    return a


def lost(n):
    """-N on a red tab: a figure a tile (so -25 and -125 share theirs), the '-' its left end, the 5 its right"""
    a = np.zeros((8, 8 * (len(n) + 1)), np.uint8)
    a[0:7] = 8
    a[7] = 1
    a[3:5, 3:7] = 2
    for i, ch in enumerate(n):
        for y, r in enumerate(DIG[ch]):
            for x, c in enumerate(r):
                if c == '#':
                    a[y + 1, 8 * i + 9 + x] = 2
    a[:, 0] = a[:, -1] = 0
    a[1:7, 0] = a[1:7, -1] = 1
    return a


def ring(r):
    n = int(math.ceil((r + 2) / 8.)) * 16
    c = (n - 1) / 2.
    y, x = np.mgrid[0:n, 0:n]
    d = np.hypot(x - c, y - c)
    a = np.zeros((n, n), np.uint8)
    a[(d > r - 1.55) & (d < r + 1.55)] = 1
    a[(d > r - .62) & (d <= r + .62)] = 13
    return a


def cross():
    a = np.zeros((16, 16), np.uint8)
    for i in range(1, 6):
        for j, c in ((6, 1), (7, 13), (8, 13), (9, 1)):
            for yy, xx in ((i, j), (15 - i, j), (j, i), (j, 15 - i)):
                a[yy, xx] = c
    for yy, xx in ((0, 7), (0, 8), (15, 7), (15, 8), (7, 0), (8, 0), (7, 15), (8, 15)):
        a[yy, xx] = 1
    a[7:9, 7:9] = 8
    return a


def inset():
    """48x48: the scorer's paper card, gold and red with 9 px rings. The same four
    ways up, so it costs nine sprites and four blocks"""
    n = 48
    y, x = np.mgrid[0:n, 0:n]
    x, y = np.minimum(x, 47 - x), np.minimum(y, 47 - y)
    d = np.hypot(x - 23.5, y - 23.5)
    e = np.minimum(x, y)
    a = np.full((n, n), 15, np.uint8)
    face = e >= 5
    for r, c in ((40, 7), (18, 5), (9, 3)):
        a[face & (d < r)] = c
    a[(d > 3.0) & (d < 4.0)] = 4
    a[(d > 13) & (d < 14)] = 6                       # scoring lines, like the real face
    a[face & (d > 22) & (d < 23)] = 8
    a[(e == 4)] = 9                                  # the edge of the print
    a[e == 0] = 1
    a[x + y == 2] = 1                                # thumbed corners
    a[x + y < 2] = 0
    a[(x + y == 3) | (x + y == 4)] = 9
    return a


# ---- the friends and their machines: small lit forms, faces drawn by hand
# palette 1 the lawn chair, 2 the blue shirt crew and the ATVs (letters below -> colours)
FM = {1: {'skin': (3, 3, 2, 2), 'top': (15, 6, 5, 5), 'short': (14, 14, 10, 10)},
      2: {'skin': (3, 3, 2, 2), 'top': (6, 6, 5, 5), 'short': (9, 9, 8, 8), 'steel': (11, 15, 14, 7), 'body': (13, 13, 12, 10), 'tyre': (1, 11, 11, 15), 'shoe': (1, 11, 11, 11)}}
FR = {1: {'skin': 4, 'top': 15, 'short': 14}, 2: {'skin': 9, 'top': 1, 'short': 11, 'steel': 1, 'body': 9, 'tyre': 1, 'shoe': 1}}
PC = {1: {'O': 1, 'y': 12, 'Y': 13, 'S': 2, 's': 3, 'H': 4, 'W': 5, 'w': 6, 'D': 11, 'R': 7, 'T': 10, 'A': 6, 'a': 15, 'q': 9},
      2: {'O': 1, 'B': 5, 'b': 6, 'S': 2, 's': 3, 'H': 4, 'W': 7, 'D': 1, 'Y': 12, 'y': 13, 'A': 14, 'a': 15, 'K': 11, 'L': 10, 'p': 8, 'P': 9}}

STRAW = '''
.....OOOOO......
....OyyyyYO.....
...OyyyyyYYO....
...ORRRRRRRO....
OOOOyyyyyYYOOOO.
OyyyyyyyyyyYYYYO
.OOOYYYYYYYOOOO.
..OHHsSSSSSSO...
..OHsSDDDSDDO...
..OHSSDDDSDDSO..
..OHsSSSSSSSSO..
...OsSSWWWWSO...
....OsSSSSSO....
.....OOOOOO.....'''
STRAW_YELL = STRAW.replace('...OsSSWWWWSO...', '...OsSSWWWWSO...').replace('..OHsSSSSSSSSO..\n', '..OHsSSOOOOSSO..\n').replace('....OsSSSSSO....', '....OsSRRRSO....')
BEARD = '''
...OOOOOO.....
..OBBBBBbO....
.OBBBBBBbbO...
.OBBBBBBbbOOO.
.OWWBBBBBBBBBO
.OHHHSSSOOOOO.
.OHHsSDSSDO...
.OHsSSSSSSSO..
.OHHHSSHHSO...
..OHHHHHHHO...
..OOHHHHHO....
....OOOOO.....'''
BEARD_DOWN = '''
.....OOOOO....
...OOBBBBBO...
..OBBBBBBBbO..
.OBBBBBBBbbO..
.OBBBWWBBbbO..
.OHHHBBBBBBOO.
.OHHsSSOBBBBBO
.OHHsSDSSOOOO.
.OHHHSSSSO....
..OHHHHHSO....
...OHHHHO.....
....OOOO......'''
WILD = '''
.....OOOOOO....
....OBBBBBbO...
...OBBBBBBBbO..
..OObbWWWWBBO..
OOHHOOSSSSSSO..
OHHHHOSDDDDDO..
.OHHHHSDDSDDSO.
OHHHHOsSSSSSSO.
.OHHHOsSWWWSO..
OHHOOOOsSSSO...
.OO....OOOO....'''
WILD_WOO = '''
.....OOOOOO....
....OBBBBBbO...
.OOOBBBBBBBbO..
OHHObbWWWWBBO..
OHHHOOSSSSSSO..
.OHHHOSDDDDDO..
OHHHHHSDDSDDSO.
OHHHHOsSSSSSSO.
.OHHOOsSOOOSO..
..OO..OsOWOO...
.......OOOO....'''
WILD_BIG = '''
......OOOOOOOO.....
.....OBBBBBBBbO....
....OBBBBBBBBBbO...
...OBBBBBBBBBBbO...
..OObbWWWWWWBBBO...
.OHHOOOSSSSSSSSO...
OHHHHHOSSSSSSSSO...
.OHHHHODDDDDDDDO...
OHHHHHSDDDSDDDSSO..
OHHHHHHODDSSDDSSSO.
.OHHHHsSSSSSSSSSO..
OHHOHHOSSWWWWSSO...
OHO.OHOsSSWWSSO....
.O...OOsSSSSSO.....
.......OOOOOO......'''
WILD_FAR = '''
...OOOOO...
..OBBBBbO..
.OObWWBBO..
OHHOSSSSO..
.OHHDDDDO..
OHHHsSSSSO.
.OOOsSWSO..
....OOOO...'''
CAN = '''
OAAO
OWWO
OYYO
OWWO
OaaO'''
CANP = '''
OAAO
OWWO
ORRO
OWWO
OaaO'''


class Fig(Lit):
    def __init__(self, w, h, pal):
        super().__init__(w, h)
        self.pal = pal
        self.M, self.Rm = FM[pal], FR[pal]

    def put(self, mask, mat, val, lo=0, hi=3, rim=True, bias=0.):
        MATS['_'], RIM['_'] = self.M[mat], self.Rm[mat]
        super().put(mask, '_', val, lo, hi, rim, bias)

    def pic(self, rows, x, y, flip=False):
        for j, r in enumerate(rows.strip('\n').split('\n')):
            for i, ch in enumerate(r[::-1] if flip else r):
                if ch != '.' and 0 <= int(y) + j < self.h and 0 <= int(x) + i < self.w:
                    self.a[int(y) + j, int(x) + i] = PC[self.pal][ch]

    def ln(self, pts, col):
        im = Image.new('L', (self.w, self.h))
        ImageDraw.Draw(im).line([(int(x), int(y)) for x, y in pts], fill=1)
        self.a[np.asarray(im, bool)] = col

    def arm(self, s, e, h, sleeve=.55):
        self.limb(s, e, 2.1, 1.8, 'skin')
        self.limb(e, h, 1.8, 1.5, 'skin')
        self.limb(s, (s[0] + (e[0] - s[0]) * sleeve, s[1] + (e[1] - s[1]) * sleeve), 2.8, 2.6, 'top')
        self.limb(h, (h[0] + .5, h[1]), 2.0, 2.0, 'skin', lo=2)

    def leg(self, hip, knee, foot, r=3.0, bare=.0):
        self.limb(knee, foot, r * .72, r * .6, 'skin' if bare else 'short')
        self.limb(hip, knee, r, r * .85, 'short')
        self.limb((foot[0], foot[1] + .6), (foot[0] + 3.4, foot[1] + 1), 1.7, 1.4, 'shoe')


STRAW_BIG = '''
.........OOOOOOO........
.......OOyyyyyYYO.......
......OyyyyyyyyYYO......
......OyyyyyyyyYYO......
.....OyyyyyyyyyYYYO.....
.....ORRRRRRRRRRqqO.....
.....ORRRRRRRRRqqqO.....
.OOOOyyyyyyyyyYYYYOOOO..
OyyyyyyyyyyyyyyYYYYYYYO.
OYYyyyyyyyyyyYYYYYYYYYYO
.OOOYYYYYYYYYYYYYYYYOOO.
...OOHHsssssssssssOO....
...OHHHDDDDDDDDDDDO.....
..OHHssSDwDDDSDwDDO.....
..OHsSsSDDDDDSDDDDSO....
..OHsSsSSDDDSSSDDSSSO...
...OHssSSSSSSSSSSsSSO...
...OHsSSSSWWWWWWWSSO....
....OHsSSSSWWWWWSSO.....
.....OHssSSSSSSSSO......
......OOssssssSOO.......
........OOOOOOO.........'''
STRAW_BIG_YELL = STRAW_BIG.replace('...OHsSSSSWWWWWWWSSO....', '...OHsSSSOWWWWWWOSSO....').replace('....OHsSSSSWWWWWSSO.....', '....OHsSSOORRRROOSO.....').replace('.....OHssSSSSSSSSO......', '.....OHssSOqRRqOSO......')
CAN_BIG = '''
.OOOO.
OAAAaO
OWWWwO
OWWWwO
ORRRqO
ORRRqO
OWWWwO
OaaaaO
.OOOO.'''


def friend(kind):
    """in one of the red Adirondack chairs from round the fire, near corner; the bottom of the picture across the shins"""
    b = Fig(56, 52, 1)
    up = kind == 'cheer'

    def arm(s, e, h):
        b.limb(s, e, 3.0, 2.7, 'skin')
        b.limb(e, h, 2.7, 2.1, 'skin')
        b.limb(s, (s[0] + (e[0] - s[0]) * .6, s[1] + (e[1] - s[1]) * .6), 4.0, 3.7, 'top')
        b.limb(h, (h[0] + .8, h[1]), 2.7, 2.7, 'skin', lo=2)

    def board(pts, col, lit=None, dark=None):
        """a plank: outlined, sun on its upper-left edge, shade along the other"""
        m = b.poly(pts)
        g = np.zeros_like(m)
        g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
        b.a[g & ~m] = 1
        b.a[m] = col
        if lit:
            e = m.copy(); e[:, 1:] &= ~m[:, :-1]
            b.a[e] = lit
        if dark:
            e = m.copy(); e[:, :-1] &= ~m[:, 1:]
            b.a[e] = dark
    dy = -1 if up else 0
    # the chair's back: a fan of slats with round tops, leaning away
    for k, (x, y) in enumerate(((1.6, 24.4), (4.6, 20.4), (8.4, 18.2), (13, 18))):
        fx = 11.5 + k * 3.4
        board([(x, y + 2), (x + .8, y + .4), (x + 2.6, y), (x + 3.7, y + 1.6), (fx + 3.4, 52), (fx, 52)], 7, 8, 9)
    if up:
        arm((14, 29), (7, 22), (6, 12))
    # far leg, body, near leg
    b.limb((26, 44), (43, 41.5), 4.6, 4.2, 'short', bias=-.4)
    b.limb((44, 43), (46, 54), 2.9, 2.4, 'skin', bias=-.3)
    b.limb((18, 31 + dy), (21, 44 + dy), 6.6, 7.2, 'top')
    b.ln([(17, 36 + dy), (19, 42 + dy)], 6)
    b.limb((22, 45), (39, 44.5), 5.0, 4.6, 'short')
    b.limb((40, 46), (40, 56), 3.1, 2.6, 'skin')
    b.limb((39, 44.5), (39.4, 45), 4.4, 4.4, 'short', rim=False)
    # its front leg, and the wide flat arm you stand a can on
    board([(29.5, 42), (34, 42), (33.4, 52), (29.8, 52)], 7, 8, 9)
    board([(9.4, 39.4), (12, 38), (36, 37.4), (38.6, 39), (38.6, 42), (9.8, 42)], 7)
    b.ln([(10, 39), (12, 38), (36, 38)], 8)
    b.ln([(10, 41), (38, 41)], 9)
    b.pic(STRAW_BIG_YELL if up else STRAW_BIG, 8, {'sit': 5, 'sip': 5, 'cheer': 3}[kind])
    if kind == 'sit':
        arm((18, 31), (19.6, 36.8), (29, 35.6))
        b.pic(CAN_BIG, 30, 28)
        b.limb((31, 34.6), (33.2, 34.6), 1.7, 1.6, 'skin', lo=2)
    elif kind == 'sip':
        arm((18, 31), (29, 35.4), (31.5, 27))
        b.pic(CAN_BIG, 29, 16)
        b.limb((32, 25), (33, 25), 2.0, 2.0, 'skin', lo=2)
    else:
        arm((22, 31), (34, 27), (38, 15))
        b.pic(CAN_BIG, 36, 4)
        b.limb((38.4, 13), (39.6, 13), 2.0, 2.0, 'skin', lo=2)
        b.a[2, 37] = b.a[1, 40] = b.a[3, 43] = b.a[0, 38] = 5
    return b.a


def walker(kind):
    b = Fig(32, 40, 2)
    if kind == 'look':                                       # bent double, one hand shading the eyes
        b.leg((12, 25), (10, 31), (8, 37), 2.9)
        b.leg((13, 25), (15, 31), (14, 37), 2.9)
        b.limb((19, 19), (13, 24), 4.0, 4.0, 'top')
        b.arm((18, 20), (20, 26), (24, 27))
        b.pic(CAN, 23, 24)
        b.pic(BEARD_DOWN, 15, 9)
        b.arm((19, 19), (24, 21), (26, 17))
    else:
        k = {'walk1': 1, 'walk2': -1, 'shrug': 0}[kind]
        dy = 1 if kind == 'walk2' else 0
        if k:
            b.leg((14, 26 + dy), (14 - 2 * k, 31), (12 - 4 * k, 36.6 - (k < 0)), 2.8)
            b.leg((15, 26 + dy), (16 + 2 * k, 31), (15 + 4 * k, 36.6 - (k > 0) * 0), 2.9)
        else:
            b.leg((13, 26), (12.4, 31), (11, 37), 2.8)
            b.leg((16, 26), (17, 31), (17, 37), 2.9)
        if k:
            b.arm((13, 18 + dy), (10 - k, 23 + dy), (10 - 3 * k, 27 + dy))
        else:
            b.arm((11, 18), (6, 21), (3, 15))
        b.limb((15, 18 + dy), (15, 25 + dy), 4.4, 4.8, 'top')
        b.ln([(11, 28 + dy), (18, 28 + dy)], 9)
        b.pic(BEARD, 8, 2 + dy + (1 if not k else 0))
        if k:
            b.arm((15, 19 + dy), (17, 24 + dy), (22, 22 + dy))
            b.pic(CAN, 21, 18 + dy)
        else:
            b.arm((18, 19), (23, 21), (26, 15))
            b.pic(CAN, 25, 10)
    return b.a


def wheel(b, x, y, r, hub=.52):
    d = np.hypot(b.x - x, b.y - y)
    a = np.arctan2(b.y - y, b.x - x)
    tread = r + .9 * (np.cos(a * 9) > -.1)
    b.a[d < tread + .9] = 1
    b.a[d < tread - .1] = 11
    lit = (b.x - x) * SUN[0] + (b.y - y) * SUN[1]
    b.a[(d < tread - .1) & (d > r - 1.4) & (lit > r * .62)] = 15           # sun on the knobs
    b.a[d < r * hub + .8] = 1
    b.a[d < r * hub] = 15
    b.a[(d < r * hub) & (lit > .3)] = 14
    b.a[d < r * hub * .45] = 1
    b.a[(d < 1.0)] = 14


def atv():
    b = Fig(56, 32, 2)
    # frame and springs, then the bodywork: big soft fenders catching the sun
    m, v = b.cap((14, 18), (42, 18), 4, 4)
    b.put(m, 'steel', v, lo=0, hi=1)
    b.ln([(17, 21), (39, 21)], 14)
    for x in (22, 33):
        for i in range(4):
            b.ln([(x, 14 + i * 2), (x + 3, 15 + i * 2)], 14 if i % 2 else 15)
    wheel(b, 12, 22, 8.2)
    wheel(b, 43, 22, 8.2)
    yy = b.y
    for pts, bias in (([(3, 15), (4, 9), (9, 7), (19, 7), (25, 13), (36, 13), (36, 18), (21, 18), (16, 12), (8, 12)], 0),
                      ([(34, 13), (39, 7), (50, 6), (54, 11), (53, 15), (47, 11.5), (40, 12), (36, 18), (31, 18)], .1)):
        m = b.poly(pts)
        top = np.zeros_like(m)
        top[1:] = m[1:] & ~m[:-1]
        top2 = np.zeros_like(m)
        top2[2:] = m[2:] & ~m[:-2]
        val = np.where(top, .8, np.where(top2 | (yy < 13), .3, -.1))
        b.put(m, 'body', val, bias=bias)
    b.ln([(22, 16), (35, 16)], 13)
    b.pic('OOOOO\nWWWWO\nOWWOO', 26, 13) if False else None
    # seat, racks, bars, lamp
    m, v = b.cap((14, 6), (28, 6.5), 2.4, 2.8)
    b.put(m, 'tyre', v)
    for a, z in (((1, 7), (12, 7)), ((41, 5), (54, 5))):
        b.limb(a, z, .8, .8, 'steel', lo=2)
    b.ln([(4, 8), (4, 10)], 15); b.ln([(51, 6), (51, 8)], 15)
    b.limb((38, 9), (34, 2), 1.1, 1.0, 'steel')
    b.limb((33, 1.6), (36, 1.6), 1.2, 1.2, 'tyre')
    m, v = b.cap((52, 10), (52.4, 10), 2.2, 2.2)
    b.put(m, 'steel', v, lo=3)
    b.a[9:11, 52:54] = 10
    return b.a


def driver(kind):
    b = Fig(40, 44, 2)
    if kind == 'sit':
        b.limb((16, 21), (15, 28), 4.2, 4.4, 'top')
        b.leg((15, 31), (23, 31), (24, 40), 3.4)
        b.pic(WILD, 8, 7)
        b.arm((17, 22), (22, 27), (28, 25))
    elif kind == 'woo':                                      # up on the pegs, one fist in the air
        b.leg((15, 29), (20, 34), (18, 41), 3.2)
        b.arm((13, 19), (7, 14), (8, 6))
        b.limb((16, 18), (15, 25), 4.2, 4.4, 'top')
        b.leg((15, 28), (20, 34), (18, 41), 3.3)
        b.pic(WILD_WOO, 9, 4)
        b.arm((18, 19), (23, 24), (28, 25))
    else:                                                    # flat along the tank, hands over the cap
        b.limb((21, 27), (13, 31), 4.0, 4.2, 'top')
        b.leg((13, 33), (22, 33), (22, 40), 3.2)
        b.pic(BEARD_DOWN.replace('H', 'S') if False else WILD_WOO, 18, 18)
        b.arm((19, 26), (17, 20), (24, 18))
        b.arm((21, 28), (30, 28), (31, 21))
    return b.a


def quad(s, k):
    """the same ATV and the same friend nearer (s 1.3) and further off (s .75), drawn afresh at that size;
    the free hand waves in two frames"""
    W, H = (80, 72) if s > 1 else (48, 40)
    b = Fig(W, H, 2)
    ox, oy = W / 2 - 28 * s, H - 2 - 31 * s

    def P(x, y):
        return ox + x * s, oy + y * s

    def lb(p, q, r0, r1, mat, **kw):
        b.limb(P(*p), P(*q), max(.7, r0 * s), max(.7, r1 * s), mat, **kw)
    m, v = b.cap(P(14, 18), P(42, 18), 4 * s, 4 * s)
    b.put(m, 'steel', v, lo=0, hi=1)
    b.ln([P(17, 21), P(39, 21)], 14)
    if s > 1:
        for x in (22, 33):                                       # springs
            for i in range(5):
                x0, y0 = P(x, 14 + i * 1.6)
                b.ln([(x0, y0), (x0 + 4, y0 + 1)], 14 if i % 2 else 15)
    for x in (12, 43):
        wheel(b, *P(x, 22), 8.2 * s if s > 1 else 6.4)
    yy = b.y
    for pts, bias in (([(3, 15), (4, 9), (9, 7), (19, 7), (25, 13), (36, 13), (36, 18), (21, 18), (16, 12), (8, 12)], 0),
                      ([(34, 13), (39, 7), (50, 6), (54, 11), (53, 15), (47, 11.5), (40, 12), (36, 18), (31, 18)], .1)):
        m = b.poly([P(*q) for q in pts])
        top = np.zeros_like(m)
        top[1:] = m[1:] & ~m[:-1]
        top2 = np.zeros_like(m)
        top2[2:] = m[2:] & ~m[:-2]
        val = np.where(top, .8, np.where(top2 | (yy < oy + 13 * s), .3, -.1))
        b.put(m, 'body', val, bias=bias)
    b.ln([P(22, 16), P(35, 16)], 13)
    m, v = b.cap(P(14, 6), P(28, 6.5), 2.4 * s, 2.8 * s)         # seat, racks, bars, lamp
    b.put(m, 'tyre', v)
    for a, z in (((1, 7), (12, 7)), ((41, 5), (54, 5))):
        b.limb(P(*a), P(*z), .8 * s, .8 * s, 'steel', lo=2)
    b.ln([P(4, 8), P(4, 10)], 15); b.ln([P(51, 6), P(51, 8)], 15)
    lb((38, 9), (34, 2), 1.1, 1.0, 'steel')
    m, v = b.cap(P(52, 10), P(52.4, 10), 2.2 * s, 2.2 * s)
    b.put(m, 'steel', v, lo=3)
    if s > 1:
        x, y = P(52.4, 10)
        b.a[int(y) - 1:int(y) + 2, int(x):int(x) + 2] = 10
    # the friend: sat back, near knee up, one hand on the bars, the other saying hello
    oy += 3 * s
    hand = (6, -16) if k else (9, -17.5)
    lb((17, -7), (10.5, -10), 2.1, 1.9, 'skin'); lb((10.5, -10), hand, 1.9, 1.6, 'skin')
    lb((17, -7), (12.5, -9), 2.9, 2.7, 'top')
    lb(hand, (hand[0] + .6, hand[1] - .4), 2.3, 2.2, 'skin', lo=2)
    lb((20, -5), (19, 3), 4.3, 4.6, 'top')
    lb((29, 5.5), (30, 13), 2.6, 2.2, 'short', bias=.1)
    lb((20, 5), (29, 5), 3.5, 3.1, 'short', bias=.15)
    lb((30, 15), (34, 15.4), 1.9, 1.6, 'shoe')
    pic, dx, dy = (WILD_BIG, 14.5, -20) if s > 1 else (WILD_FAR, 14.5, -19)
    x, y = P(dx, dy)
    b.pic(pic, x, y)
    lb((21, -5), (26, -.5), 2.1, 1.9, 'skin'); lb((26, -.5), (33, 0), 1.9, 1.6, 'skin')
    lb((21, -5), (24, -2.4), 2.9, 2.7, 'top')
    lb((33.4, 0), (34, 0), 2.1, 2.1, 'skin', lo=2)
    return b.a


SPLAT = '''
..........R......R............
....R....RRR..R.RR.....R......
....RR.R.RRRRRRRRR..R.RR......
..R..RRRRRRpRRRRRRRRRRR...R...
...RRRRppRRRRRRRRRRRRRRRRR....
.RRRRRRRRRRRCCcRRRRRRRRRRRRR..
RRRRpRRRRRRCCCCcRRRRCcRRRRRR..
.rRRRRRRRRCCcccRRRRCCCcRRRRRr.
..rRRRCcRRRccRRRRRRCccRRRRrr..
...rrRCCcRRRRRpRRRRRRRRRrr....
.r..rrrcrrRRRRRRRRRRrrrr..r...
.r.....rr..rrrrrrrrr.rr...r...
........r....rr...rr..r.......
........r.........r...........'''


def splat():
    a = np.zeros((24, 32), np.uint8)
    for j, r in enumerate(SPLAT.strip('\n').split('\n')):
        for i, ch in enumerate(r):
            if ch != '.':
                a[j + 5, i + 1] = {'R': 5, 'r': 6, 'p': 14, 'C': 10, 'c': 11}[ch]
    return edge(a)


def edge(a, c=1):
    m = a > 0
    n = np.zeros_like(m)
    n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]
    a[n & ~m] = c
    return a


PUFF = ['''
.........LLLL...........
.....LLLLLLLLLTT........
..TTLLLLTTTLLLLLLTT.....
LLLLTTTTTTTTTTLLLLLLTT..
.TTTTTDDDTTTTTTTTTTTTTT.
...DDTTTTTDDDDTTTTTDD...''', '''
......LLL....LL.........
..LLLL....TLLLLL...TT...
.....TTTTT....TTTTT..LL.
LLL....TTTTTT.....TTTT..
...TTT......DTTT........
.......DDD........DD....''', '''
........................
....LL.......L..........
..........TT......LL....
.LL....T........TT......
......TT.....T..........
...........D............''']


def puff(k):
    a = np.zeros((8, 24), np.uint8)
    for j, r in enumerate(PUFF[k].strip('\n').split('\n')):
        for i, ch in enumerate(r):
            if ch != '.':
                a[j + 1, i] = {'L': 15, 'T': 9, 'D': 10}[ch]
    return a


def small(w, h, f, outline=True):
    b = Art(w, h)
    f(b)
    return b.out(outline)


def _balloon(b):
    b.line([(8, 18), (9, 22), (7, 25), (8.4, 30)], 12, .8)
    b.poly([(6.4, 18.6), (9.6, 18.6), (8, 15)], 6)
    b.ell(8, 8.6, 6.8, 7.8, 5)
    b.d.arc([1.6 * SS, 1.4 * SS, 14.2 * SS, 16 * SS], 10, 110, fill=6, width=7)
    b.ell(5.6, 5.4, 1.6, 2.4, 14)
    b.ell(5.4, 4.8, .8, 1.2, 2)


def burst(cols, R, n, seed):
    def f(b):
        r = random.Random(seed)
        c = b.w / 2
        for i in range(n):
            a = i * math.tau / n + r.uniform(-.2, .2)
            q = R * r.uniform(.6, 1)
            b.seg((c + math.cos(a) * q * .55, c + math.sin(a) * q * .55), (c + math.cos(a) * q, c + math.sin(a) * q), 1.2, 2.6, cols[i % len(cols)])
    return f


def _can(a):
    def f(b):
        c = (b.w / 2, b.h / 2)

        def R(x, y):
            return rot((c[0] + x, c[1] + y), c, a)
        b.poly([R(-2.9, -5.5), R(2.9, -5.5), R(2.9, 5.5), R(-2.9, 5.5)], 7)
        b.poly([R(1.0, -5.5), R(2.9, -5.5), R(2.9, 5.5), R(1.0, 5.5)], 8)
        b.poly([R(-2.9, -1.8), R(2.9, -1.8), R(2.9, 1.8), R(-2.9, 1.8)], 2)
        b.poly([R(-2.4, -6.4), R(2.4, -6.4), R(2.4, -5), R(-2.4, -5)], 12)
        b.poly([R(-2.4, 5), R(2.4, 5), R(2.4, 6.2), R(-2.4, 6.2)], 13)
    return f


def _pie(b):
    b.poly([(3, 10), (21, 10), (18, 15.4), (6, 15.4)], 12)
    b.poly([(3, 10), (21, 10), (20, 12), (4, 12)], 13)
    b.ell(12, 9, 10.6, 3.6, 11)
    b.ell(12, 7.8, 9.6, 3.6, 10)
    for x, y in ((7, 7), (12, 6), (17, 7), (9.6, 9.6), (14.6, 9.6)):
        b.ell(x, y, 1.5, 1.0, 6)
    b.line([(5, 9), (13, 5)], 3, .9)
    b.line([(11, 11), (19, 6.4)], 3, .9)


def flag(wind, k):
    """the wind flag, a red burgee with a gold band, flying right from its pole at x = 0: column by column, so the
    folds run out along it. wind 0 hangs, 1 stirs, 2 stands straight out; k quarters of a wave"""
    H, W = 24, 24
    a = np.zeros((H, W), np.uint8)
    ph = k * np.pi / 2
    n = 23 if wind else 7
    for i in range(n * 4):
        t = i / (n * 4 - 1.)
        if wind == 2:
            x = 21 * t
            y = 2.6 + 1.5 * t + (.5 + 2.1 * t) * np.sin(t * 6.4 - ph)
            sl = np.cos(t * 6.4 - ph)
            h = 11 * (1 - .58 * t)
            y += 11 * .22 * t
        elif wind == 1:
            x = 16.4 * t ** .94
            y = 2.6 + 6.6 * t ** 1.25 + (.3 + 2.0 * t) * np.sin(t * 5.6 - ph)
            sl = np.cos(t * 5.6 - ph)
            h = 11 * (1 - .42 * t)
        else:                                                    # it hangs in two folds
            x = 7 * t
            y = 2.6 + 3.6 * t
            sl = np.cos(t * 9 + .6 + .5 * (k & 1))
            h = 13.4 + 3 * np.sin(t * 5 + .6 + .4 * (k & 1)) - 4.6 * t
        for j in range(int(h * 2)):
            v = j / (h * 2)
            u = t if wind else (t * .35 + v * .8)                # (the band runs across it when it hangs)
            gold = .34 < u < .56
            lv = sl + .35 - .9 * v * (.4 if wind == 2 else .7)
            c = (15 if lv > 1.05 else 5 if lv > -.35 else 13) if gold else (3 if lv > -.2 else 4)
            a[min(H - 1, int(y + j / 2)), min(W - 1, 1 + int(x))] = c
    m = a > 0
    g = np.zeros_like(m)
    g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
    a[g & ~m] = 1
    a[:, 0] = np.where(np.isin(np.arange(H), (3, 4, 12, 13)) & (a[:, 1] > 0), 2, 0)      # tied on at two corners
    return a


TIPS, HUM = 73, 56              # rows of string from nock to nock at arm's length; how many of them hum


def hum(amp):
    """the middle of the bowstring after the shot, amp pixels off straight: seven tiles (x, y, 8 x 8), snug against one side
    so that left and right are the same tiles mirrored"""
    xs = [int(round(abs(amp) * math.sin((y + .5 + (TIPS - HUM) / 2) / TIPS * math.pi))) for y in range(HUM // 2)]
    xs += xs[::-1]
    r = []
    for j in range(0, HUM, 8):
        t = np.zeros((8, 8), np.uint8)
        x0 = min(xs[j:j + 8])
        for i in range(8):
            t[i, xs[j + i] - x0] = 2
        r.append((x0, j, t) if amp >= 0 else (-x0 - 7, j, t[:, ::-1]))
    return r


CLOCK = """
.....W..W..W.....
..W..WW.W.WW..W..
...WWwWWWWWwWW...
..WWWWwWWWwWWWWw.
W.WwWWWwWwWWWwW.W
.WWWwWWwWwWWwWWw.
.WWWWWwdddwWWWWw.
W.wwwwddDddwwwww.
.WWWWWwdDdwWWwWw.
.WWWwWwwdwwWwWww.
W.WwWWwWwWwWWww.w
..WWWwWWwWWwWww..
...wWWwwwwwWww...
..w..ww.w.ww..w..
.....w..w..w.....
........G........
........Gg.......
........Gg.......
.......Gg........
.......Gg........
..G....Gg....g...
.GGg...Gg..gGg...
..GGGg.Gg.gGGg...
...ggGgGggGGg....
.....ggGgGgg.....
......gggg......."""


BLOWN = """
.................
...........w.....
.....W...........
...W.W.W......w..
..W.WwWw.........
.W.WwWWwW...w....
...WWwWWw........
.WwWWWwdd........
W.wwwwddDd....w..
.WWWWWwdDd.w.....
..WWwWwddw.......
.W.WWwWwW........
...WwWWw.w.......
....W.wW.........
......w..........
........G........
........Gg.......
.......Gg........
.......Gg........
.......Gg........
......Gg.....g...
.GG...Gg...gGg...
..GGg.Gg..gGg....
...ggGGggGGg.....
.....gGgGgg......
......gggg......."""


def clock(k):
    """dandelion gone to seed, up close: a ball of stars on a stem; 1 = the wind has had half of it"""
    a = np.zeros((32, 24), np.uint8)
    for j, r in enumerate((BLOWN if k else CLOCK).strip('\n').split('\n')):
        for i, ch in enumerate(r):
            if ch != '.':
                c = {'W': 6, 'w': 14, 'd': 10, 'D': 13, 'G': 11, 'g': 12}[ch]
                a[j + 6, i + 4] = 2 if c == 6 and i + j * 1.3 < 11 else c           # the sunny shoulder
    return a


FLUFF = ["""
.w.w.w..
..WwW...
w..W..w.
...g....
...g....
...D....""", """
..w.w.w.
...WwW..
.w..W.w.
...g....
...g....
..D....."""]


def fluff(k):
    a = np.zeros((8, 8), np.uint8)
    for j, r in enumerate(FLUFF[k].strip('\n').split('\n')):
        for i, ch in enumerate(r):
            if ch != '.':
                a[j + 1, i] = {'W': 2, 'w': 14, 'g': 15, 'D': 13}[ch]
    return a


SPLASH = ["""
...........W............
.......W...WW...........
...........WL....W......
....W.....WWL...........
......W...WWLb...WL.....
......WL.WWWLb..WLb.....
.......WWWWLLb.WWb......
......LWWWLLLbWLb.......
...LLWWWWLLLbbLbbLL.....
..LWWLLLLbbbbbbbLLLLb...
...bbLLLLLLLLLLLLbbb....""", """
...W..........W.........
.........W..............
.W....W............W....
...........L......W.....
....L..........L........
........................
..........b..b..........
.....LLLLLb..bLLLLL.....
..LLWWb..........bWWLL..
.LWWb....LLLLLL....bWLL.
..LLLLbbb......bbbLLLL.."""]


def splash(k):
    a = np.zeros((16, 24), np.uint8)
    for j, r in enumerate(SPLASH[k].strip('\n').split('\n')):
        for i, ch in enumerate(r):
            if ch != '.':
                a[j + 5, i] = {'W': 2, 'L': 6, 'b': 7}[ch]
    return a


def _spark(b):
    b.poly([(4, 0), (5, 3), (8, 4), (5, 5), (4, 8), (3, 5), (0, 4), (3, 3)], 9)
    b.ell(4, 4, 1, 1, 2)


def _splint(b):
    b.line([(1.5, 6.5), (6.5, 1.5)], 15, 1.6)


def _leaf(b):
    b.poly([(1, 4), (4, 1.6), (7, 4), (4, 6.4)], 11)
    b.line([(1.5, 4), (6.5, 4)], 12, .8)


def _drop(b):
    b.poly([(4, .8), (6, 5), (2, 5)], 13)
    b.ell(4, 5, 2.1, 2.1, 13)
    b.ell(3.4, 4.8, .7, .8, 3)


def cast(n, rows=(5, 1, 0, 2, 7)):
    """a shadow on the grass, n px long"""
    a = np.zeros((8, n), np.uint8)
    for j, q in enumerate(rows):
        a[1 + j, q:n - q] = 8
    return a


def ticks():
    """the far pin: four ticks clear of the little face, and a dot"""
    a = np.zeros((32, 32), np.uint8)
    for i in range(4, 11):
        for j, c in ((14, 1), (15, 13), (16, 13), (17, 1)):
            c = 1 if i in (4, 10) else c
            for yy, xx in ((i, j), (31 - i, j), (j, i), (j, 31 - i)):
                a[yy, xx] = c
    a[14:18, 15:17] = 1
    a[15:17, 14:18] = 1
    a[15:17, 15:17] = 2
    return a


CRACK = """.W.k..W.
..WkkW..
.kWWkkW.
WWWkkWWW
.kWkkWk.
..WWWWk.
.W.k.W..
W..k..W."""
LUG = """........
..DD....
.DDD....
.DD.....
........
......L.
.....L..
........"""


def rope():
    a = np.zeros((8, 16), np.uint8)
    for x in range(16):
        y = 2 + round(2.6 * math.sin(x / 15. * math.pi))
        a[y, x] = 10 if x % 3 else 8
        a[y + 1, x] = 1
    return a


def objects():
    """name -> (cell, anchor x, anchor y, OBJ palette, group)"""
    o = {}

    def add(n, c, ax, ay, pal, grp='C'):
        o[n] = (np.asarray(c), ax, ay, pal, grp)
    # flight, biggest first: anchored on the tip
    for i, (L, vr, sw) in enumerate(((23, 6.6, 1.8), (18, 5.6, 1.5), (14, 4.4, 1.3), (9.5, 3.2, 1.0), (6.5, 2.2, .8), (4, 1.4, .8))):
        an = math.radians((27, 34, 42, 49, 52, 52)[i])           # off the bow it lies as it was nocked, then noses in
        dx, dy = L * math.cos(an), L * math.sin(an)
        w = int(math.ceil((dx + vr + 3) / 8.)) * 8
        h = int(math.ceil((dy + vr + 3) / 8.)) * 8
        add('fly%d' % i, arrow_cell(w, h, (1.6, 1.6), (1.6 + dx, 1.6 + dy), vr, 0, sw), 1, 1, 3, 'K')
    for n, L, vr, sw in (('stn', 11.5, 3.8, 1.2), ('stf', 7.5, 2.5, .9), ('zoom', 17, 5.0, 1.4)):
        for k, a in enumerate((0,) if n == 'zoom' else (0, 13, -13)):                 # at rest, and the quiver either way
            q = math.atan2(.78, .62) + math.radians(a)
            x, y = math.cos(q) * L * .9964, math.sin(q) * L * .9964
            m = int(math.ceil((L * .9 + vr + 3) / 8.)) * 8
            add('%s%d' % (n, k), arrow_cell(m, m, (1.6, 1.6), (1.6 + x, 1.6 + y), vr, a * 2 if k else 0, sw), 1, 1, 3, 'K' if n == 'zoom' else 'C')
    add('gst', arrow_cell(16, 16, (3, 15), (8, 4), 3.2, 20, 1.0), 3, 14, 3)
    for i, r in enumerate((22, 18, 14, 11, 8)):
        c = ring(r)
        add('ring%d' % i, c, c.shape[0] // 2, c.shape[0] // 2, 3, 'K')
    add('cross', cross(), 8, 8, 3, 'K')
    add('ticks', ticks(), 16, 16, 3, 'K')
    add('shad', cast(48), 24, 5, 6)
    add('shadm', cast(32), 16, 5, 6)
    c = np.zeros((16, 72), np.uint8)
    c[:8] = cast(72)
    add('shadn', c, 36, 5, 6, 'N')
    add('shadg', cast(24, (0, 3)), 12, 3, 6)
    add('feather', rows8(FEATHERS, FCOL, *FSIZE), 0, 0, 3)
    add('crack', rows8(CRACK, {'W': 2, 'k': 1}), 0, 0, 4)
    add('lug', rows8(LUG, {'D': 11, 'L': 7}), 4, 4, 2)
    add('rope', rope(), 0, 4, 2, 'A')
    for i, ch in enumerate('0123456789+-'):
        add('dig%d' % i, digit(ch), 4, 4, 3)
    for n in ('25', '125'):                                      # lost: white on a red tab, whatever's behind it
        c = lost(n)
        add('oops' + n, c, c.shape[1] // 2, 4, 3)
    add('spark', small(8, 8, _spark), 4, 4, 3)
    add('splint', small(8, 8, _splint), 4, 4, 3)
    add('inset', inset(), 24, 24, 4, 'K')
    add('balloon', small(16, 32, _balloon), 8, 9, 4, 'A')
    add('bpop', small(24, 24, burst((5, 14, 5, 6), 10, 9, 2)), 12, 12, 4, 'A')
    add('can', small(8, 16, _can(0)), 4, 15, 4)
    add('canf', small(16, 16, _can(50)), 8, 8, 4)
    add('pie', small(24, 16, _pie), 12, 15, 4)
    add('splat', splat(), 16, 13, 4)
    for k in ('walk1', 'walk2', 'honk'):
        add('goose_' + k, goose(k), 15, 31, 5, 'A')
    add('cloud', cloud(), 28, 14, 5, 'W')
    add('nap', face('nap'), 12, 8, 5, 'W')
    add('ouch', face('ouch'), 12, 8, 5, 'W')
    add('drop', small(8, 8, _drop), 4, 4, 5, 'W')
    add('honk', bubble('HONK!'), 4, 16, 5, 'A')
    add('woo', bubble('WOO!', 8), 4, 16, 5, 'B')
    add('hey', bubble('HEY!', 1), 4, 16, 5)
    add('huh', bubble('HUH?', 1), 4, 16, 5)
    for k in (0, 1):
        add('clock%d' % k, clock(k), 12, 31, 6)
        add('fluff%d' % k, fluff(k), 4, 4, 6)
        add('splash%d' % k, splash(k), 12, 14, 6)
    for k in (0, 1, 2):
        add('dust%d' % k, puff(k), 12, 7, 6)
    add('leaf', small(8, 8, _leaf), 4, 4, 6)
    for k in ('sit', 'sip', 'cheer'):
        add('pal_' + k, friend(k), 0, 52, 1, 'S')
    for k in ('walk1', 'walk2', 'look', 'shrug'):
        add('find_' + k, walker(k), 16, 39, 2, 'S')
    add('atv', atv(), 28, 31, 2, 'B')
    for k in ('sit', 'woo', 'duck'):
        add('drv_' + k, driver(k), 20, 43, 2, 'B')
    for k in (0, 1):
        add('mini%d' % k, quad(.75, k), 24, 37, 2, 'A')
        add('near%d' % k, quad(1.3, k), 40, 69, 2, 'N')
    return o



# ------------------------------------------------------------------ metasprites
# OBJ tiles: rows 0-6 the archer's frame, streamed; rows 8-9 the friend in the lawn
# chair (columns 0-7) and the one who looks for arrows (8-15), streamed too
AR_ROWS = 6
MEN1 = 32000
SLOT_PAL, SLOT_FIND = (112, 128, 144, 160, 120), (136, 152)      # (first tile of each row of eight)
SLOT_FLAG = 96                                                   # nine tiles
FLAGS = [(0, 0), (0, 1)] + [(1, k) for k in range(4)] + [(2, k) for k in range(4)]
FIRST = 168


def cut(c, only16=False):
    """cell -> pieces (x, y, size) covering every pixel, on the cheapest 16-grid"""
    h, w = c.shape
    best = None
    for oy in range(16):
        for ox in range(16):
            ps, cost, uniq = [], 0, set()

            def price(a):
                k = min(v.tobytes() for v in (a, a[:, ::-1], a[::-1], a[::-1, ::-1]))
                if k in uniq:
                    return .4
                uniq.add(k)
                return a.size / 64 + .4
            for y in range(-oy, h, 16):
                for x in range(-ox, w, 16):
                    q = c[max(0, y):max(0, y + 16), max(0, x):max(0, x + 16)]
                    if not q.any():
                        continue
                    sub = [(x + i * 8, y + j * 8) for j in (0, 1) for i in (0, 1)
                           if c[max(0, y + j * 8):max(0, y + j * 8 + 8), max(0, x + i * 8):max(0, x + i * 8 + 8)].any()]
                    if only16 or len(sub) > 2:
                        ps.append((x, y, 16))
                        cost += price(grab(c, x, y, 16))
                    else:
                        ps += [(a, b, 8) for a, b in sub]
                        cost += sum(price(grab(c, a, b, 8)) for a, b in sub)
            if best is None or cost < best[0]:
                best = (cost, ps)
    return best[1]


def grab(c, x, y, n):
    a = np.zeros((n, n), np.uint8)
    h, w = c.shape
    x0, y0, x1, y1 = max(0, x), max(0, y), min(w, x + n), min(h, y + n)
    a[y0 - y:y1 - y, x0 - x:x1 - x] = c[y0:y1, x0:x1]
    return a


def tb(a):
    return tile_bytes(a.reshape(-1).tolist(), 4)


class Vram:
    """512 OBJ tiles; 16x16 blocks at even cells, 8x8s fill opened blocks."""

    def __init__(self):
        self.t = np.zeros((512, 8, 8), np.uint8)
        self.seen = {}
        self.at = 0
        self.free8 = []

    def region(self, first):
        self.at = first
        self.free8 = list(range(SLOT_FLAG + 9, 112)) if first == FIRST else []
        self.seen = dict(getattr(self, 'common', {}))
        return first

    def block(self):
        n = self.at
        assert n < 512, 'OBJ tiles full'
        self.at += 2
        if self.at % 16 == 0:
            self.at += 16
        return n

    def add(self, a):
        n = a.shape[0]
        for fl, v in ((0, a), (0x40, a[:, ::-1]), (0x80, a[::-1]), (0xC0, a[::-1, ::-1])):
            k = (n, v.tobytes())
            if k in self.seen:
                return self.seen[k], fl
        if n == 16:
            t = self.block()
            for j in (0, 1):
                for i in (0, 1):
                    self.t[t + j * 16 + i] = a[j * 8:j * 8 + 8, i * 8:i * 8 + 8]
        else:
            if not self.free8:
                b = self.block()
                self.free8 = [b, b + 1, b + 16, b + 17]
            t = self.free8.pop(0)
            self.t[t] = a
        self.seen[(n, a.tobytes())] = t
        return t, 0

    def end(self):
        """first tile of the next free pair of rows"""
        assert self.at <= 512, self.at
        r = self.at // 32 * 32
        return r + 32 if self.at % 32 else r

    def data(self, a, b):
        return b''.join(tb(self.t[i]) for i in range(a, b))


def meta(name, pieces):
    L = ['ms_%s:' % name, '    .word %d' % len(pieces)]
    for dx, dy, t, at, sz in pieces:
        assert -128 <= dx < 128 and -128 <= dy < 128, name
        L.append('    .word $%04X, $%04X, $%04X\n    .byte %d' % (dx & 0xFFFF, dy & 0xFFFF, t & 255 | (at | (t >> 8)) << 8, sz))
    return L


def pack(cells, cols, rows):
    """stream frames: pieces laid into a cols x rows tile box, 16x16s first; a frame may have a front layer"""
    r = {}
    for n, c in cells.items():
        cs = c if isinstance(c, tuple) else (c,)
        ps = sorted([p + (k,) for k, c in enumerate(cs) if c.any() for p in cut(c)], key=lambda q: -q[2])
        t = np.zeros((rows * cols, 8, 8), np.uint8)
        used = np.zeros((rows, cols), bool)
        q = []
        for x, y, sz, lay in ps:
            c = cs[lay]
            k = sz // 8
            spot = next(((j, i) for j in range(0, rows - k + 1, k) for i in range(0, cols, k) if not used[j:j + k, i:i + k].any()), None)
            assert spot, (n, 'does not fit', len(ps))
            j, i = spot
            used[j:j + k, i:i + k] = True
            a = grab(c, x, y, sz)
            for v in range(k):
                for u in range(k):
                    t[(j + v) * cols + i + u] = a[v * 8:v * 8 + 8, u * 8:u * 8 + 8]
            q.append((x, y, j * 16 + i, 2 if sz == 16 else 0, lay))
        q = [p[:4] + ((p[4],) if len(cs) > 1 else ()) for p in sorted(q, key=lambda p: -p[4])]
        r[n] = (q, t, int(np.flatnonzero(used.any(1))[-1]) + 1)
    return r


BEHIND = ('shad', 'crack', 'gst', 'can', 'pie', 'splat', 'cloud', 'nap', 'ouch', 'balloon', 'bpop')


def build_sprites():
    objs = objects()
    v = Vram()
    v.region(FIRST)
    L = []
    metas = {}

    def put(n):
        c, ax, ay, pal, g = objs[n]
        ps = []
        twin = {'mini0': 'mini1', 'mini1': 'mini0', 'near0': 'near1', 'near1': 'near0', 'goose_walk1': 'goose_walk2', 'goose_walk2': 'goose_walk1'}.get(n)
        for x, y, sz in cut(np.maximum(c, objs[twin][0]) if twin else c) if n not in ('inset', 'shadn') else [(x, y, 16 if x + 16 <= c.shape[1] else 8) for y in range(0, c.shape[0], 16) for x in range(0, c.shape[1], 16)]:       # (twins share a grid, and so most tiles)
            if not grab(c, x, y, sz).any():
                continue
            t, fl = v.add(grab(c, x, y, sz))
            ps.append((x - ax, y - ay, t, (0x20 if n.startswith(BEHIND) else 0x30) | pal << 1 | fl, 2 if sz == 16 else 0))
        metas[n] = ps
    # the archer's legs, always the same
    cells, lo, fea, tips, pins, faces = archer_cells()
    objs['legs'] = (lo, 0, 0, 0, 'C')
    order = sorted((n for n in objs if objs[n][4] != 'S'), key=lambda n: -objs[n][0].size)
    def group(g):
        for n in order:
            if objs[n][4] == g:
                put(n)
        return v.at
    group('C')
    for n, a in (('hum0', 0), ('hum1', 2), ('hum2', -2), ('hum3', 3), ('hum4', -3)):
        metas[n] = []
        for x, y, t in hum(a):
            t, fl = v.add(t)
            metas[n].append((x, y, t, 0x30 | 3 << 1 | fl, 0))
    v.common = dict(v.seen)
    k0, f8 = v.at, list(v.free8)
    group('K')
    f8k = list(v.free8)
    v.seen = dict(v.common)
    w0 = v.at
    group('W')
    v.seen = dict(v.common)
    a0 = v.at
    group('A')
    enda = v.end()
    base = v.t.copy()
    # the near ATV borrows the aiming kit's and the cloud's tiles while it tows
    v.region(k0)
    endn = group('N')
    assert endn <= a0, ('near ATV', endn, a0)
    NEAR = k0 // 32 * 32, v.end()
    out('arch_sprN.bin', v.data(*NEAR))
    # end 3 has no cloud, goose or balloon: the big ATV goes there
    v.t = base.copy()
    v.region(w0)
    endb = group('B')
    SWAP = w0 // 32 * 32, v.end()
    out('arch_sprB.bin', v.data(*SWAP))
    v.t = base
    out('arch_spr.bin', v.data(96, 112) + v.data(FIRST, enda))
    for n in metas:
        L += meta(n, metas[n])
    men, men2 = b'', b''
    who = []
    for n, (q, t, rows) in pack(cells, 16, AR_ROWS).items():
        for pre, ls in (('ar_', (0,)), ('af_', (1, 2))):          # behind the head, in front of it
            L += meta(pre + n, [(x, y, k, 0x36 if lay == 2 else 0x30, sz) for x, y, k, sz, lay in q if lay in ls])
        d = b''.join(tb(x) for x in t[:rows * 16])
        b2 = len(men) + len(d) > MEN1                             # (they fill one bank and spill into the next)
        who.append(('ar_' + n, 'ar', len(men2 if b2 else men), len(d), b2))
        if b2:
            men2 += d
        else:
            men += d
    out('arch_men.bin', men)
    out('arch_men2.bin', men2)
    L += ['ar_bank: .word ' + ', '.join(str(int(w[4])) for w in who)]
    # the flag, a frame at a time
    fl = b''
    for i, (w, k) in enumerate(FLAGS):
        c = flag(w, k)
        t = [grab(c, x, y, 8) for y in (0, 8, 16) for x in (0, 8, 16)]
        fl += b''.join(tb(q) for q in t)
        L += meta('flag%d' % i, [(j % 3 * 8, j // 3 * 8, SLOT_FLAG + j, 0x20 | 6 << 1, 0) for j, q in enumerate(t) if q.any()])
    out('arch_flag.bin', fl)
    L += ['flag_metas: .addr ' + ', '.join('ms_flag%d' % i for i in range(len(FLAGS)))]
    crew = b''
    for pre, slot in (('pal_', SLOT_PAL), ('find_', SLOT_FIND)):
        nr = len(slot)
        cs = {n: o[0] for n, o in objs.items() if n.startswith(pre)}
        for n, (q, t, rows) in pack(cs, 8, nr).items():
            _, ax, ay, pal, _ = objs[n]
            L += meta(n, [(x - ax, y - ay, slot[k // 16] + k % 16, 0x30 | pal << 1, sz) for x, y, k, sz in q])
            who.append((n, pre, len(crew), nr * 256))
            crew += b''.join(tb(x) for r in ((0, 4, 1, 2, 3) if nr == 5 else range(nr)) for x in t[r * 8:r * 8 + 8])
    out('arch_crew.bin', crew)
    for pre in ('ar', 'pal_', 'find_'):
        w = [x for x in who if x[1] == pre]
        k = pre.strip('_')
        L += ['%s_metas: .addr %s' % (k, ', '.join('ms_' + x[0] for x in w)),
              '%s_ofs: .word %s' % (k, ', '.join(str(x[2]) for x in w)),
              '%s_lens: .word %s' % (k, ', '.join(str(x[3]) for x in w))]
        L += ['%s = %d' % (x[0].upper(), i) for i, x in enumerate(w)]
    looks = list(LOOKS)
    L += ['af_metas: .addr ' + ', '.join('ms_af_' + n if cells[n][1].any() or cells[n][2].any() else '0' for n in cells),
          'ar_look: .byte ' + ', '.join(str(looks.index(LOOK_OF.get(n, 'aim'))) for n in cells),
          'ar_px: .byte ' + ', '.join(str(pins[n][0]) for n in cells), 'ar_py: .byte ' + ', '.join(str(pins[n][1]) for n in cells),
          'HEAD_AT = %d' % HEAD_AT, 'LOOKS = %d' % len(looks)] + ['LK_%s = %d' % (n.upper(), i) for i, n in enumerate(looks)]
    # (three banks of their own, then the ends of three others)
    kept = sum(os.path.getsize(os.path.join(BUILD, f)) for f in ('arch_sprN.bin', 'arch_sprB.bin', 'arch_spr.bin', 'arch_flag.bin')) + 2048
    H, free = pack_heads(faces, (32768, 32768, 32768, 32768 - kept - len(men2), 32768 - len(men) - 1300, 3000))
    L += H
    for n in ('loose', 'loose2'):                                # where the string hums: x of the straight string, top of the humming part
        (x, y), (x2, y2) = tips[n]
        assert int(x) == int(x2) and abs(y2 - y - TIPS) < 1.5, (n, tips[n])
        L += ['HUM_X%d = %d' % (len(n) - 4, int(x)), 'HUM_Y%d = %d' % (len(n) - 4, round((y + y2 - HUM) / 2))]
    L += ['ar_fx: .word ' + ', '.join(str(f[0]) for f in fea), 'ar_fy: .word ' + ', '.join(str(f[1]) for f in fea)]
    L += ['OBJ_SWAP = %d' % SWAP[0], 'SWAP_KB = %d' % -(-(SWAP[1] - SWAP[0]) // 32), 'OBJ_NEAR = %d' % NEAR[0], 'NEAR_KB = %d' % -(-(NEAR[1] - NEAR[0]) // 32),
          'OBJ_END = %d' % enda]
    pal = pal_bytes([hexrgb(c) for c in HERO], 16)
    for k in range(1, 7):
        pal += pal_bytes(OPAL[k], 16)
    out('arch_spr_pal.bin', pal)
    return L, metas, cells, lo, 'obj: common to %d, kit to %d, cloud to %d, ends 1-2 to %d, near ATV %d-%d, end 3 to %d, men %d B, crew %d B, room left by the heads %s' % (k0, w0, a0, enda, NEAR[0], endn, endb, len(men) + len(men2), len(crew), free)


# five palettes that between them hold every tile of the picture (found by search, then fixed): woods, sky and clouds, field and
# pond, bank and timber, the farm
SCENE = ['k2 k3 k4 f1 c1 c2 c3 t0 t1 t2 t3 t4 y1 b1 b2',
         'k0 k1 k2 W w1 w2 t0 t1 t2 t3 b3 d1 d2 g3 g4',
         'k4 t0 t2 p3 p4 g0 g1 g2 g3 g4 g5 Y1 Y2 Y3 l3',
         't0 t1 t2 p3 p4 g1 g2 g3 g4 g5 l0 l1 l2 l3 l4',
         'k3 f1 g1 g2 g3 g4 R0 R1 R2 R3 H0 H1 H2 V1 V2']


def by_ink(o, pals=SCENE):
    """a picture in INKS -> indices, palette of each tile, the palettes: each tile takes the one that has its colours"""
    names = list(INKS)
    C = np.array([hexrgb(INKS[k]) for k in names], float)
    ink = np.abs(np.round(o * 255)[:, :, None] - C[None, None]).sum(-1).argmin(-1)
    D = (((C[:, None] - C[None]) * [.55, .8, .4]) ** 2).sum(-1)
    P = [[names.index(k) for k in p.split()] for p in pals]
    h, w = ink.shape
    ix, lab, off = np.zeros((h, w), np.uint8), np.zeros((h // 8, w // 8), int), []
    for ty in range(h // 8):
        for tx in range(w // 8):
            t = ink[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            e = [D[t][:, :, p].min(-1).sum() for p in P]
            k = int(np.argmin(e))
            if e[k] > 64 * 40:
                off.append((ty, tx, round((e[k] / 64) ** .5, 1)))
            lab[ty, tx] = k
            ix[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = D[t][:, :, P[k]].argmin(-1) + 1
    if __name__ == '__main__':
        print('tiles a little off:', off)
    return ix, lab, [[(0, 0, 0)] + [snap(hexrgb(INKS[k])) for k in p.split()] for p in pals]


# the clouds sail on BG1, over the sky and behind nothing: foot and puffs (dx, dy, r) of each, then where they are in a strip
# 512 wide, y 24-47 (the same cloud again, a whole number of tiles off, costs none)
PUFFS = [(43, ((-20, -2, 4.6), (-11, -5, 6.6), (1, -7, 8), (13, -4.4, 6.2), (22, -1.6, 4))),
         (36, ((-9, -2, 4), (-2, -4, 5), (6, -2.4, 4))),
         (42, ((-15, -2, 4.6), (-6, -5, 6.4), (5, -4.4, 5.8), (14, -1.6, 3.8))),
         (43, ((-25, -1.8, 4), (-15, -4.8, 6), (-2, -7.4, 8), (11, -5, 7), (23, -2, 4.6)))]
CLOUDS = [(0, 34, 0), (1, 118, 0), (2, 196, 0), (1, 262, 7), (3, 338, 0), (1, 398, 0), (2, 460, 0)]


def clouds():
    """fair-weather puffs with flat feet: white, a breath of shade, a blue sole. -> indices into the sky's palette (0 = clear)"""
    pal = [c + 1 for c in (SCENE[1].split().index('W'), SCENE[1].split().index('w1'), SCENE[1].split().index('w2'))]
    a = np.zeros((48, 512), np.uint8)
    yy, xx = np.mgrid[0:48, -40:40] + .5
    for n, at, drop in CLOUDS:
        foot, puffs = PUFFS[n]
        body = np.zeros(yy.shape, bool)
        lit = np.zeros(yy.shape, bool)
        for dx, dy, r in puffs:
            body |= ((xx - dx) / (r * 1.18)) ** 2 + ((yy - foot - dy + 1) / r) ** 2 < 1
            lit |= ((xx - dx + r * .22) / (r * 1.02)) ** 2 + ((yy - foot - dy + 1 + r * .30) / (r * .86)) ** 2 < 1
        flat = foot + .6 * np.sin(xx * .31 + n)
        body &= yy < flat
        c = np.where(body, np.where(lit, pal[0], pal[1]), 0)
        c[body & (yy > flat - 3.2) & (yy <= flat - 1.6) & ((xx * .11 + n) % 1 < .62)] = pal[1]
        c[body & (yy > flat - 1.6 - .7 * np.sin(xx * .19 + n * 2))] = pal[2]
        c = np.roll(c, drop, 0)
        x = (np.arange(at - 40, at + 40)) % 512
        a[:, x] = np.where(c, c, a[:, x])
    assert not a[:26].any() and not a[44:].any()                 # (clear of the second line of text, and of the chimney)
    return a


def build_bg():
    img = meadow().o
    ix = np.zeros((256, 256), np.uint8)
    lab = np.zeros((32, 32), int)
    ix[:224], lab[:28], pals2 = by_ink(img)
    ix[224:] = 1
    lab[28:] = lab[27, 0]
    if __name__ == '__main__':
        print('unique tiles before merging', len({(min(f.tobytes() for f in (b, b[:, ::-1], b[::-1], b[::-1, ::-1]))) for b in (ix[y:y + 8, x:x + 8] for y in range(0, 224, 8) for x in range(0, 256, 8))}))
    ix = reduce_tiles(ix, lab, pals2, BGMAX)
    tg = {n: target(*a) for n, a in TARGETS.items()}
    cols = sorted({c[:3] for t in tg.values() for c in list(t.get_flattened_data()) if c[3]})
    assert len(cols) <= 15, len(cols)
    tpal = [(0, 0, 0)] + cols
    ts = TileSet(4)
    L = ['T_%s = %d' % (n.upper(), i) for i, n in enumerate(TARGETS)]
    maps = b''
    rows = []
    for n, t in tg.items():
        m = convert_bg(t, [tpal], 2, ts)
        rows.append((len(m[0]), len(m), len(maps), TARGETS[n][3]))
        maps += b''.join(bytes((w & 255, w >> 8 | 0x20)) for r in m for w in r)
    m2 = convert(ix, lab, 3, ts)
    n2 = len(ts)
    cl = clouds()
    mc = convert(cl[24:], np.ones((3, 64), int), 3, ts)
    out('arch_tgt.bin', maps)
    # the clouds' three rows: a 64-wide map is two screens side by side
    out('arch_cloud.bin', b''.join(bytes((w & 255, w >> 8)) for k in (0, 32) for r in mc for w in r[k:k + 32]))
    L += ['tg_w: .word ' + ', '.join(str(r[0]) for r in rows), 'tg_h: .word ' + ', '.join(str(r[1]) for r in rows),
          'tg_o: .word ' + ', '.join(str(r[2]) for r in rows), 'tg_cy: .word ' + ', '.join(str(r[3]) for r in rows)]
    # the map is 64 wide so the water can slide: repeat it
    out('arch_bg2.bin', map_bytes(m2)[:2048])
    assert len(ts) <= 1024, len(ts)
    out('arch_tiles.bin', ts.data())
    pal = pal_bytes(tpal, 16)
    for p in pals2:
        pal += pal_bytes(p, 16)
    out('arch_pal.bin', pal)
    v = render_bg(ix, lab, pals2)
    P = np.array(pals2[1], np.uint8)
    c = np.zeros((48, 512, 4), np.uint8)
    c[..., :3] = P[cl]
    c[..., 3] = (cl > 0) * 255
    v.alpha_composite(Image.fromarray(c).crop((0, 0, 256, 48)))
    return L, v, tg, '%d bg tiles (%d of them clouds)' % (len(ts), len(ts) - n2)


def shade():
    """the shadow a cloud throws on the field: where each two lines of it start and end, off its middle"""
    lo, hi = [], []
    for i in range(24):
        t = (i - 11.5) / 12.2
        w = 78 * math.sqrt(1 - t * t)
        lo.append(round(-w + 14 * t + 6 * math.sin(i * 1.1) + 4 * math.sin(i * 2.3 + 1)))
        hi.append(round(w * .92 - 10 * t + 7 * math.sin(i * .9 + 2) + 4 * math.sin(i * 2.7)))
    return ['sh_%s: .word %s' % (n, ', '.join('.loword(%d)' % v for v in a)) for n, a in (('l', lo), ('r', hi))]


def tables():
    """the arrow's flight by 64ths of the way: perspective, wind / drop, arc, size"""
    P, W, A, Z = [], [], [], []
    for i in range(65):
        u = i / 64.
        z = 1 + 5 * u
        P.append(min(255, round((1 - 1 / z) / (1 - 1 / 6.) * 255)))
        W.append(min(255, round(u ** 2 * 255)))
        A.append(round(16 * 13 * 4 * u * (1 - u) * (.35 + .65 / z * 1.6)))
        Z.append(0 if u < .07 else 1 if u < .2 else 2 if u < .38 else 3 if u < .62 else 4 if u < .86 else 5)
    return ['%s: .%s %s' % (n, k, ', '.join(map(str, v))) for n, k, v in
            (('fl_p', 'byte', P), ('fl_w', 'byte', W), ('fl_a', 'word', A), ('fl_z', 'byte', Z))]


def build():
    L1, bg, tg, r1 = build_bg()
    L2, metas, cells, lo, r2 = build_sprites()
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build', 'arch_art.inc'), 'w') as f:
        f.write('; made by tools/art_arch.py\n' + '\n'.join(L1 + tables() + shade() + L2) + '\n')
    if os.environ.get('S') and __name__ == '__main__':
        shots(bg, tg)
    return r1 + ', ' + r2


def shots(b, tg, who=11):
    """previews for the artist"""
    cells, lo, _, _, pins, faces = archer_cells()
    from figure import rgba
    v = b.crop((0, 0, 256, 224))
    P = [hexrgb(c) for c in HERO]

    def comp(n):                                    # legs, body, head, what's in front of it
        a, f, _ = cells[n]
        im = rgba(_pimg(np.where(a > 0, a, lo)), P)
        q = Image.new('RGBA', im.size)
        q.paste(rgba(_pimg(faces[who, LOOKS[LOOK_OF.get(n, 'aim')]]), people.colours(who).tolist()), (pins[n][0] - 32, pins[n][1] - 32))
        im.alpha_composite(q)
        im.alpha_composite(rgba(_pimg(f), P))
        return im
    t = tg['near']
    v.alpha_composite(t, (108 - t.width // 2, 118 - TARGETS['near'][3]))
    v.alpha_composite(comp('draw3'), (146, 224 - AH))
    v.resize((1024, 896), Image.NEAREST).save(os.environ['S'] + '/bg.png')
    sh = Image.new('RGBA', (AW * 5, AH * 3), (96, 150, 60, 255))
    for i, n in enumerate(cells):
        sh.alpha_composite(comp(n), (i % 5 * AW, i // 5 * AH))
    sh.resize((sh.width * 3, sh.height * 3), Image.NEAREST).save(os.environ['S'] + '/archer.png')
    sh = Image.new('RGBA', (384, 330), (96, 150, 60, 255))
    x = y = rowh = 0
    for n, (c, ax, ay, pal, g) in objects().items():
        if x + c.shape[1] > 384:
            x, y, rowh = 0, y + rowh + 2, 0
        sh.alpha_composite(rgba(_pimg(c), OPAL[pal]), (x, y))
        x += c.shape[1] + 2
        rowh = max(rowh, c.shape[0])
    sh.resize((sh.width * 4, sh.height * 4), Image.NEAREST).save(os.environ['S'] + '/objs.png')


if __name__ == '__main__':
    print(build())
