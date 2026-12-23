"""GO FLY A KITE. The far bank on the one perfect afternoon: big clouds, cedars gone gold, wind on the water."""
import numpy as np
from brush import Brush

INK = dict(
    s0='#1c5cbc', s1='#2c74d0', s2='#4490e0', s3='#68acec', s4='#94c8f4', s5='#c4e4fc',
    c1='#8cacdc', c2='#b8d0f0', c3='#e4f0fc', c4='#ffffff',
    m1='#1c4c30', m2='#2c7034', m3='#4c983c', m4='#84c448', m5='#c0e464',                    # maples on the ridge, new leaf
    h1='#5c4c34', h2='#70603c', h3='#887448', h4='#a48c58',                                  # the bare hill, budding
    d1='#142c2c', d2='#24483c', d3='#3c6848',                                                # spruce
    k1='#2c3820', k2='#505c20', k3='#808424', k4='#b4ac34', k5='#dcd05c',                    # cedar, gold end of the day
    w1='#5c5458', w2='#8c8484', w3='#c4bcb8',                                                # dead spruce, silver
    g1='#2c5c24', g2='#488428', g3='#6cac30', g4='#9cd044', g5='#d0ec74', r1='#8c6c40', r2='#c0a064', p1='#6c343c', p2='#a05848',
    a0='#0c2834', a1='#143c40', a2='#1c5048', a3='#386438', a4='#5c7c34', b1='#1c5ca4', b2='#2c78c0', b3='#4898d8', b4='#74b8e8', b5='#b0dcf8', b6='#f0fcff')


def shore(x):
    return 141.5 + x * .050 + 1.2 * np.sin(x * .045 + .6)


def draw(o):
    b = Brush(o, INK); F, L = b.fill, b.line
    xx, yy = b.xx, b.yy
    b.tones(yy < 160, yy + b.noise(3, (.028, .05, 3.4), (.07, .09, 1.6)), (14, 32, 52, 72, 90), ('s0', 's1', 's2', 's3', 's4', 's5'))
    C = ('c1', 'c2', 'c3', 'c4')
    b.cloud([(4, 58, 16, 12), (20, 48, 15, 13), (36, 56, 15, 11), (12, 40, 11, 10), (50, 64, 12, 7), (26, 64, 20, 9), (0, 66, 16, 8), (62, 68, 9, 4)], C, base=71, seed=11)
    b.cloud([(232, 22, 14, 9), (246, 14, 13, 11), (256, 24, 14, 11), (222, 27, 9, 5), (240, 29, 16, 6)], C, base=33, seed=12)
    b.cloud([(96, 74, 11, 6), (108, 68, 10, 8), (120, 73, 11, 6), (132, 76, 7, 3), (86, 78, 7, 3)], C, base=79, seed=13)
    b.cloud([(24, 90, 13, 5), (8, 88, 12, 6), (40, 93, 9, 3), (56, 92, 6, 2.4)], C, base=95, seed=14)
    b.cloud([(36, 14, 10, 4), (46, 11, 9, 5), (56, 15, 8, 3)], C, base=18, seed=15)
    b.cloud([(186, 44, 7, 3), (194, 41, 7, 4), (203, 45, 6, 2.4)], C, base=48, seed=16)

    # ---- the hill
    X = np.arange(257)
    ridge = np.interp(X, [0, 14, 30, 50, 70, 90, 110, 130, 150, 176, 200, 226, 256], [110, 104, 99, 94, 92, 87, 81, 78, 74, 70, 67, 66, 65])
    ridge = ridge + 1.2 * np.sin(X * .33) + .8 * np.sin(X * .71 + 2)
    land = yy >= ridge[xx]
    land &= yy < 160
    b.leaves(land, 48, 40, ('h1', 'h2', 'h3', 'h4'), 190, (1.2, 2.6), 21)
    b.dabs(land, 'h1', .10, (1, 1), 27, 4); b.dabs(land, 'k3', .05, (1, 2), 28, 2)
    b.leafy(land & (yy < ridge[xx] + 6 + 4 * np.sin(xx * .09)) & (xx > 60), ('m1', 'm2', 'm3', 'm4'), 150, (2, 4.4), 22, over=2)
    b.leafy(b.poly((0, 108), (14, 100), (30, 97), (60, 96), (78, 96), (72, 112), (40, 116), (0, 118)), ('m1', 'm2', 'm3', 'm4'), 60, (2, 4.6), 23)
    # that one round maple on the ridge
    L('h1', (57, 104), (58, 94)); L('h1', (56, 95), (53, 91)); L('h1', (58, 95), (62, 91))
    b.leafy(b.ell(58, 89.6, 7.4, 5.6) | b.ell(54, 92, 4, 3) | b.ell(63, 92, 4, 3), ('m1', 'm2', 'm3', 'm4', 'm5')[:4], 26, (1.6, 3), 24)
    b.leafy(b.ell(74, 90, 5.4, 4.4) | b.ell(79, 91, 3.6, 3), ('m1', 'm2', 'm3', 'm4'), 18, (1.6, 3), 25)
    for x, y, r in ((103, 101, 6), (222, 92, 7), (246, 95, 6), (232, 87, 5), (140, 90, 4), (170, 96, 4)):       # birches coming out among the grey
        b.leafy(b.ell(x, y, r, r * .8), ('m2', 'm3', 'm4'), 12, (1.6, 3), x)
    D = ('d1', 'd2', 'd3')
    for x, y0, y1, w in ((38, 114, 91, 13), (32, 114, 95, 9), (21, 112, 97, 8), (85, 104, 85, 8), (101, 110, 95, 8), (140, 114, 99, 7), (158, 110, 98, 7), (179, 114, 93, 9), (189, 98, 84, 7), (200, 98, 83, 7), (211, 98, 76, 9),
                         (223, 78, 66, 8), (232, 80, 67, 7), (253, 80, 62, 11), (150, 96, 84, 6), (120, 100, 88, 6), (246, 108, 92, 8)):
        b.spruce(x, y0, y1, w, D, x)
    # the two that died standing, silver now
    q = np.random.default_rng(5)
    F('d1', (180, 112), (206, 100), (228, 104), (232, 138), (184, 134))
    b.leaves(b.poly((180, 114), (206, 102), (228, 106), (232, 138), (184, 134)), 24, 24, ('d1', 'h1', 'h2'), 22, (1.6, 3), 26)
    for x0, y0, x1, y1, n in ((198, 128, 199, 98, 15), (216, 137, 219, 90, 20), (220, 136, 224, 94, 16)):
        for i in range(n):
            t = i / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            r = (1 - t) * 8 + 2
            for e in (-1, 1):
                if q.random() < .8:
                    L('w1' if i % 3 else 'w2', (x, y), (x + e * r * .5, y - 1), (x + e * r * q.uniform(.7, 1), y + 1.4))
        L('w2', (x0, y0), (x1, y1)); L('w3', (x0 - .0, y0 - 6), (x1, y1 + 6))
    for p in (((171, 109), (176, 122)), ((134, 113), (134, 130)), ((137, 111), (136, 132)), ((139, 113), (138, 133)), ((243, 88), (242, 114)), ((186, 104), (184, 120)), ((190, 100), (187, 118)), ((246, 112), (244, 124)), ((21, 112), (21, 124))):
        L('w2', *p); L('w3', p[0], ((p[0][0] + p[1][0]) / 2, (p[0][1] + p[1][1]) / 2))

    # ---- the bank, cut grass and last year's reeds
    bank = (yy >= 128 + xx * .034 + 2 * np.sin(xx * .06 + 1)) & (yy < shore(xx))
    b.put(bank, 'g2')
    b.tones(bank, yy - (128 + xx * .034) + b.noise(8, (.09, .2, 2.4), (.21, .4, 1.4)), (2.4, 6.6, 10.6), ('g3', 'g3', 'g2', 'g1'))
    b.dabs(bank & (yy < 136 + xx * .034), 'g4', .22, (3, 8), 31).dabs(bank & (yy < 134 + xx * .034), 'g5', .07, (2, 5), 32)
    b.dabs(b.poly((64, 137), (110, 138), (112, 144), (62, 142)), 'r2', .30, (2, 4), 33); b.dabs(bank, 'g1', .07, (2, 4), 34)
    # cedars, fat at the bottom and lit down the left
    def cedar(x, y0, y1, w, s):
        T = np.clip((yy + .5 - y1) / (y0 - y1), 0, 1)
        half = w / 2 * np.where(T < .72, (T / .72) ** .62, 1 - (T - .72) * .75) * (1 + .10 * np.sin(yy * 1.9 + s) + .06 * np.sin(yy * 3.3 + s * 2))
        m = (np.abs(xx + .5 - x) < half) & (yy + .5 >= y1) & (yy + .5 < y0)
        u = (xx + .5 - x) / np.maximum(half, 1)
        lit = -u * .62 + (.42 - T) * .7 + b.noise(s, (.8, .55, .24), (.33, .9, .26))
        b.tones(m, lit, (-.42, .02, .44, .80), ('k1', 'k2', 'k3', 'k4', 'k5'))
        b.dabs(m & (T > .35), 'k1', .10, (1, 3), s); b.box('k1', int(x) - 1, int(y0) - 1, int(x) + 2, int(y0) + 1)
    for i, (x, y0, y1, w) in enumerate(((52, 129, 105, 15), (84, 130, 108, 14), (106, 131, 109, 14), (0, 134, 106, 16), (62, 130, 108, 12), (12, 134, 109, 14), (94, 131, 106, 17), (119, 132, 111, 13), (26, 133, 112, 12), (70, 133, 104, 15), (38, 133, 111, 15), (112, 132, 113, 12), (146, 134, 113, 15), (164, 134, 112, 14), (155, 136, 107, 19), (238, 138, 106, 18), (228, 137, 113, 12), (254, 139, 110, 16))):
        cedar(x, y0, y1, w, 40 + i)
    b.leafy(b.ell(178, 130, 9, 5.4), ('g1', 'g2', 'g3', 'g4'), 18, (1.6, 3), 35).leafy(b.ell(250, 137, 9, 5), ('g1', 'g2', 'g3'), 16, (1.6, 3), 36)
    for cx, cy, rx, ry, c, s in ((197, 142, 11, 7, ('p1', 'p2', 'r1'), 37), (124, 137, 9, 4, ('r1', 'r2', 'p2'), 38), (28, 137, 5, 4, ('p1', 'p2', 'r2'), 39)):   # dogwood, red as anything
        for i in range(int(rx * 3.4)):
            a = -2.6 + 2.0 * i / (rx * 3.4)
            q0 = q.uniform(.6, 1)
            L(c[i % 3], (cx + np.cos(a) * rx * .3, cy + ry * .7), (cx + np.cos(a) * rx * q0, cy + np.sin(a) * ry * q0))
    e = (yy >= shore(xx) - 1.4) & (yy < shore(xx)); b.put(e, 'k1'); b.dabs(e, 'r1', .3, (3, 6), 41)

    # ---- the pond: all of it again, upside down and a bit drunk
    water = yy >= shore(xx)
    src = o.copy()
    lum = src @ np.array([.3, .6, .1])
    ls = sum(np.roll(np.roll(lum, k, 0), j, 1) for k in (-3, -2, -1, 0, 1, 2, 3) for j in (-1, 0, 1)) / 21
    dy = yy - shore(xx)
    b.tones(water, dy + b.noise(9, (.02, .3, 5), (.05, .5, 2.4)), (10, 26, 44, 62), ('b4', 'b3', 'b3', 'b2', 'b1'))
    wob = np.round(np.sin(yy * 1.25) * (.6 + dy * .045) + np.sin(yy * .47 + 1) * (dy * .03)).astype(int)
    sy = np.clip((shore(xx) - 1 - dy * 1.45).round().astype(int), 0, 223)
    sx = np.clip(xx + wob, 0, 255)
    ref = water & (sy < shore(xx)) & (sy > ridge[sx] - 1)
    l = ls[sy, sx]
    # long tones, so it reads as water and not as a second hill
    ls = l
    b.tones(ref, ls + .04 * np.sin(yy * .9), (.25, .33, .41, .50), ('a0', 'a1', 'a2', 'a3', 'a4'))
    # ripples: lines of sky through the hill, lines of hill through the sky
    for i in range(150):
        y = int(150 + 72 * q.random() ** .8); x = int(q.uniform(-8, 256)); k = int(q.uniform(6, 16) * (.6 + (y - 150) / 60))
        for u in range(max(0, x), min(256, x + k)):
            if water[y, u] and y > shore(u) + 5:
                o[y, u] = b.ink['b3' if ref[y, u] and y > 176 else 'a3' if ref[y, u] else 'b4' if y < 190 else 'b3']
    b.dabs(water & ~ref & (dy > 14), 'b5', .012, (3, 8), 42)
    m = water & (dy < 1.2); b.put(m, 'a1'); b.dabs(water & (dy >= 1.2) & (dy < 4), 'b5', .20, (4, 10), 43)
    return o
