"""The mayor, drawn whole over the photo in print pixels: evening behind the hill,
the long grass, the mown green, and the table he governs from. Back to front."""
import numpy as np

import roto as R
from faces import Head, rgb

INK = {
    # evening sky
    's1': '#74acd8', 's2': '#94c4e4', 's3': '#b8d8ec', 's4': '#dce8e8', 's5': '#fcecd0', 's6': '#f4cc9c',
    # bare trees and pines, mauve with distance
    'v0': '#b0a8b4', 'v1': '#8c808c', 'v2': '#6c6074', 'v3': '#4c465c', 'v4': '#343248', 'v5': '#241f32',
    # hill and long grass
    'g1': '#243434', 'g2': '#38503c', 'g3': '#547044', 'g4': '#76924c', 'g5': '#a0b460', 'g6': '#c8cc84',
    # the green
    'l1': '#64882c', 'l2': '#84a834', 'l3': '#a0c040', 'l4': '#c4d85c', 'y1': '#ccb080', 'y2': '#94805c',
    # weathered boards, cut ends
    'w1': '#ece8ec', 'w2': '#c4c0d0', 'w3': '#9c98b0', 'w4': '#74708c', 'w5': '#4c465c',
    'b1': '#d8ac90', 'b2': '#ac7c60', 'b3': '#785044', 'b4': '#442830', 'K': '#16101a',
    # his coat
    'd0': '#fcecd0', 'd1': '#f4cc9c', 'd2': '#e0a870', 'd3': '#c0804c', 'd4': '#945834', 'd5': '#683a2c', 'd6': '#442830',
    'e1': '#d4b8a8', 'e2': '#a48884', 'k1': '#241f32', 'k2': '#4c465c', 'k3': '#74708c',
    # what the office comes with
    'c1': '#a4e4f4', 'c2': '#5cb4d4', 'c3': '#ece8ec', 'c4': '#b0a8b4', 'R': '#b84460', 'p1': '#f48ca0', 'p2': '#b84460', 'p3': '#683a2c',
}

LEG = {'0': 'd0', '1': 'd1', '2': 'd2', '3': 'd3', '4': 'd4', '5': 'd5', '6': 'd6', 'K': 'K', 'k': 'k1', 'm': 'k2', 'n': 'k3', 'e': 'e1', 'E': 'e2',
       'W': 'c3', 'w': 'c4', 'C': 'c1', 'c': 'c2', 'R': 'R', 'p': 'p1', 'q': 'p2', 'Q': 'p3', 'H': 'w1'}
# row, first column, pixels
HIM = """
19 118 10000001
20 111 00111111111111111000
21 109 01444444444311111111100
22 108 04445555555553111111113100
23 108 045555555556321111111122110
24 108 024555555566211111111122210
25 109 145555556632111112666322210
26 110 2555555663211126KKKK632220
27 110 15555556632113KKKCKKK3223K0
28 111 255555663211236KKKKK522230
29 111 125555642111123456654322210
30 111 3255564211111122333444332210
31 110 233255642111111122334444443210
32 109 234436632111111111233444555kk4210
33 108 234554321111110000012344555kkkknwW
34 107 2235554321111100000001234555kkkknnnW
35 107 12355554321111112kKk6323456kkkkkkKKnW
36 106 21235555443211113kKKKKk5456kkkkkkkKKK
37 106 1235555544322124kkKKKKKKkkkkkkkkkkK
38 105 21245555554323322kkKKKKKKKKkkkkkkkk0
39 105 21244555555432221kkKKKKKKKKKkkkkkk
40 105 2123w555555432221kKKKKWKqqqKKWK
41 105 3223wW555555432212kKKKKWKqpqqQW
42 105 3323wWw45555443212kKKKKKKQqpqKpW
43 105 4333wwwC45555433212kKKKKKKKqqWppWp
44 104 245533wwCC44554432112kKKKKKKKKWKppq
45 104 255653wWcCCC4454432112kkKKKKKKKWqq
46 104 256654WWcccCC44444321112kkkKKKKKKW
47 104 246654WWWcccCC4444432111102
48 105 35554wWWWcccCCWw443211001
49 106 3w55kwWWWcccCWk433010012
50 104 233ww66kwWWWWWWwk421213323
51 103 2343wC6wwkwWWWwwk43WW32342
52 102 23244wCkwwwkkwwkk4WWWWWw432
53 102 223345CkkwwwkkkkkkWWWWWW5422
54 101 2324456C6kkwwkRRRRkWWWWWW65322
55 101 2234356W66kwwkkRRkkwWWWWw65421
56 101 1233456k656kwkkkkk5wwwww665321
57 101 23234456655665544w5w5556654321
58 101 22333445665565444w5w4556543322
59 101 k32333445545544434w4445543223k
60 101 kk3223344454443444W43443223kkk
61 101 kkkk22334444433444KW443323kkkk
62 101 kkkkkk233433444434KW43223kkkkk2
63 101 kkkkkkkk3344443444K43323kkkkk52
64 101 kkkkkkkkk33444444343323kkkkk521
65 101 6kkkkkkkkk34444434332345kk53221
66 101 35kkkkkkkk534443433223345432211
67 100 2235kkkkkkkk54443332222333222211
68 100 222346kkkk6544433322222222222211
69 100 22222345543334433222111222222111
70 100 22112233333333432211112221122211
71 100 22111222233321001211222211012211k
72 100 21111222222210000212222221002211k
73 100 21111222222100000122222222101211kk
74 100 2111122222210WW00022222222101211km
75 100 2111122222200WWW0022222222101211km
76 100 2211122222200WWW0022232222101111km
77 100 2211122222310WWW0032333322101112km
78 100 22211222333100WW0133343332201112km
79 100 32211223344310000234444332211122kkm
80 100 32221233444320004444444433221122kkm
81 100 32221234454430015544544432321123kkm
82 100 3322123455543100554445443123212kkkm
83 101 332123445444200555444432132112kkkm
84 102 33212344333210555443442322112kkm
85 102 43212233333210555433434221111kkm
86 103 3211223333310555434445221110kkm
87 101 003211235333320555444453221110kkm
88 100 0ee3211235433320455444553211110kkm
89 100 eee3211245443331455445553211110kkm
90 99 0eee3211246544332455555563211110kkm
91 99 eeeE3211246544433455555563211110kk
92 98 1eeEE3211246443443355555563211110kk
93 98 eeeEE3211246433343345555463211110kkk
94 98 eeEEE321124643333334555446321110kkkm
95 98 eeEEE321124643333334554436321110ee113
96 97 3eeEEEE21124643333334554335322110eee13
97 97 3eeEEEE21124633333334544335322110eeee3
98 97 3eeeEEE31124633332334543335432110eeee1
99 97 33eeEEE32124633323334543333532111Eeee1
100 97 43eeEEEE3124633333335544334532111Eeeee3
101 97 43eeEEEE3124643333345544344532111Eeeee3
102 97 43eeeEEE3123654433345544445532111EEeee3
103 98 33eeeEE3123555544445544555532111EEeee3
104 98 43eeeEE31135E555555555555E532111EEee33
105 98 43eeeEE31135EE5555555555EE532111EEee3
106 98 433eeEE31135EEE5555555EEEe532111EEe34
107 98 533eeEEE2135eEEEE555EEEEee532111EE334
108 98 543eeEEE2135eeEEEEEEEEEeee432111EE344
109 98 5433eeEE2134eeeEeEEEEeEeee432111E344
110 99 543eeEE2124eeeeeEeEeeEeee432111E345
111 100 54eeeE2124ee0eeEeEe0eEee432111E455
112 100 53eee521234e0eeEeee0eeEe432211145
113 101 33ee521234e00eEeee0eeEe432211145
114 100 22335211234e00eEe0e00eEe43222113334
115 99 223352112334e0eeEe0ee0eeE43322114322WW
116 97 21233421122334eeeEeee0eeEee43322114332WWw
117 96 11223321122334EeEeEeeEeEeEeE53322114333WwWw
118 91 WWWW1122332112233455E5E5EE5E5E5E553322211544WwWw
119 90 wWWwWW1233211223345
119 125 3322211KKWKWKwK
120 90 wWWwWW233211223345
120 125 4322221
121 89 KwWEWWe34211222334K
121 125 32121222
122 90 KWEWw452111212234K
122 124 211411412
123 91 KKEK
123 97 20114114235
123 124 20W4W1412
124 97 1014104124
124 123 K1W4W0401K
125 97 K004004035
125 123 KKWKWWK1KK
126 97 KK4KK3KK
126 126 KK
"""

EDGE = [(-2, 120.5), (30, 116.5), (60, 113), (95, 107), (118, 100.5), (135, 95), (165, 84.5), (190, 73.5), (210, 62.5), (225, 51.5), (234, 41), (242, 30)]     # where the mower stopped


def edge(x):
    return np.interp(x, *zip(*EDGE))


def draw(o):
    H, W = o.shape[:2]
    h = Head(o, (0, 0), 0, 0, INK, 1)
    F, L = h.fill, h.line
    yy, xx = np.mgrid[0:H, 0:W].astype(float)

    def box(c, x0, y0, x1, y1):
        o[max(0, y0):y1, max(0, x0):x1] = rgb(INK[c])

    def swell(seed, fx, fy):
        """a slow field of light and shade, about -1..1"""
        q = np.random.default_rng(seed)
        n = np.zeros((H, W))
        for k, a in ((1, 1), (2.1, .55), (4.3, .3)):
            p = q.uniform(0, 6.28, 4)
            n += a * np.sin(xx * fx * k + p[0] + 1.6 * np.sin(yy * fy * k * .8 + p[1])) * np.cos(yy * fy * k + p[2] + 1.3 * np.sin(xx * fx * k * .7 + p[3]))
        return n / 1.4

    def inside(*pts):
        was = o.copy()
        F('K', *pts)
        o[~(o != was).any(-1)] = -1
        m = o[..., 0] >= 0
        o[:] = was
        return m

    def puffs(poly, cols, r, n, seed, squash=.7):
        """leaves by the handful: every bunch its own small shadow, body and lit top; the near ones over the far"""
        q = np.random.default_rng(seed)
        m = inside(*poly)
        ys, xs = np.where(m)
        pick = sorted(q.integers(0, len(ys), n), key=lambda i: ys[i])
        for i in pick:
            x, y, k = xs[i], ys[i], r * q.uniform(.7, 1.25)
            h.oval(cols[0], x - .3, y + .8, k, k * squash)
            h.oval(cols[1], x + .3, y - .2, k * .86, k * squash * .7)
            if len(cols) > 2 and q.random() < .8:
                h.oval(cols[2], x + .7, y - k * squash * .45, k * .52, k * squash * .34)

    # ---- sky
    v = yy / 34 + (xx - 60) / 260 + swell(3, .016, .05) * .10
    sky = np.array([rgb(INK[c]) for c in ('s1', 's2', 's3', 's4', 's5', 's6')])
    o[:60] = sky[np.digitize(v, (-.05, .22, .46, .68, .92))][:60]

    # ---- the hill, and what grows on it
    def tree(x, y0, y1, w, lean, body, lit, seed, twigs, spread=1.0, fine=None):
        """bare wood: a trunk, limbs, twigs"""
        q = np.random.default_rng(seed)
        ph, path = q.uniform(0, 6.28), []
        for i, y in enumerate(range(y0, y1 - 1, -1)):
            t = i / max(1, y0 - y1)
            cx = x + lean * i + .8 * np.sin(t * 5 + ph)
            ww = max(1, round(w * (1 - .6 * t)))
            path.append((cx, y, ww))
            for k in range(ww):
                h.dot(body, round(cx) + k, y)
            if ww > 1 and lit:
                h.dot(lit, round(cx) + ww - 1, y)

        def limb(px, py, dx, n, c, deep):
            for i in range(n):
                px += dx * (1 - .35 * i / n)
                py -= .85
                h.dot(c, round(px), round(py))
                if deep and q.random() < .26:
                    limb(px, py, dx * q.uniform(-.9, 1.4), int(n * .55), fine or c, deep - 1)
        for _ in range(twigs):
            px, py, ww = path[int(len(path) * q.uniform(.25, .97))]
            s = 1 if q.random() < .5 else -1
            limb(px, py, s * q.uniform(.35, 1) * spread, int(q.integers(7, 16)), body, 2)

    def pine(x, y0, y1, half, cols, seed, bare=6):
        """an old one: boughs in tiers, dark beneath and lit along the top, a bare foot of trunk"""
        q = np.random.default_rng(seed)
        dark, body, lit = cols
        box(dark, x, max(0, y0), x + 2, y1 + bare)
        B = []
        for s in (-1, 1):
            y = y0 + (1.6 if s > 0 else 0)
            while y < y1:
                t = (y - y0) / (y1 - y0)
                B.append((y, s, max(2.4, half * (.16 + .95 * t ** .8) * q.uniform(.6, 1.15) * (1 if t < .85 else .75)), q.uniform(1.5, 4) * (.5 + t)))
                y += q.uniform(3.0, 4.4)
        for y, s, w, up in sorted(B):                                      # needles in bunches, each bough sweeping up to its tip
            n = max(2, int(w / 2.6) + 1)
            P = [(x + 1 + s * w * u, y - up * u ** 1.8 + q.uniform(-.4, .4), 2.5 - .9 * u) for u in np.linspace(.05, 1, n)]
            for px, py, r in P:
                h.oval(dark, px, py + 1.5, r + .3, 1.5)
            for px, py, r in P:
                h.oval(body, px, py - .2, r, 1.05)
            for px, py, r in P[1:]:
                if q.random() < .55:
                    L(lit, (px - r * .4, py - 1), (px + r * .5, py - 1.2))

    for x, s in ((3, 11), (9, 12)):
        tree(x, 37, 24, 1, 0, 'v0', None, 40 + s, 6, .9)
    F('g2', (0, 37), (22, 35), (50, 32), (82, 30), (120, 25), (160, 24), (240, 24), (240, 124), (0, 124))
    for x, s in ((68, 1), (72, 2), (76, 3), (28, 4)):
        tree(x, 34, 26, 1, 0, 'v0', None, 40 + s, 3, .8)
    puffs([(82, 24), (92, 15), (104, 11), (118, 10), (122, 26), (84, 31)], ('g2', 'g3', 'g4'), 4.2, 38, 3)
    puffs([(118, 12), (126, 3), (138, 2), (150, 5), (156, 22), (150, 28), (118, 28)], ('v5', 'g1', 'g2'), 4, 44, 4)
    puffs([(156, 2), (172, 0), (176, 14), (160, 18)], ('g1', 'g2', 'g3'), 4, 18, 5)
    box('v4', 229, 0, 240, 24)
    # the hillside, in broad strokes
    n = swell(8, .035, .09)
    m = inside((0, 37), (22, 35), (50, 32), (82, 30), (120, 27), (156, 27), (240, 27), (240, 124), (0, 124))
    v = n * .55 + (yy - 52) / 26 - 1.6 * np.exp(-((xx - 122) / 24) ** 2 - ((yy - 44) / 16) ** 2)      # plain and dark behind his head
    hill = np.array([rgb(INK[c]) for c in ('g2', 'g3')])
    o[m] = hill[np.digitize(v, (.02,))][m]
    for x, y, r, k in ((74, 34, 6, 1), (88, 34, 6, 2), (62, 46, 6, 4), (84, 48, 7, 5), (152, 47, 6, 7), (72, 58, 6, 9)):
        puffs([(x - r, y), (x - r * .6, y - 4), (x + r * .5, y - 5), (x + r, y), (x + r * .6, y + 2), (x - r * .7, y + 2)], ('g1', 'g2', 'g3') if y < 44 else ('g2', 'g3', 'g4'), 3, 9, 200 + k)
    # pines
    for x, y0, y1, hf, sd in ((236, -8, 32, 13, 2), (203, -14, 30, 15, 3), (222, -6, 38, 13, 8)):
        pine(x, y0, y1, hf, ('v5', 'v4', 'v3'), sd)
    for x, y0, y1, hf, sd in ((164, 13, 40, 11, 1), (186, 1, 42, 15, 4), (214, 4, 42, 15, 5), (173, 27, 45, 13, 6), (200, 22, 46, 13, 7)):
        pine(x, y0, y1, hf, ('v5', 'v3', 'v2') if sd in (4, 5) else ('v4', 'v2', 'v1'), sd)
    # the red tree on the left, bare still
    tree(46, 80, 14, 2, .01, 'v3', 'v2', 71, 22, .9, 'v1')
    tree(44, 58, 22, 1, -.1, 'v3', None, 72, 12, .9, 'v2')
    tree(48, 54, 14, 1, .1, 'v2', None, 73, 12, .9, 'v1')
    puffs([(0, 62), (8, 48), (18, 45), (28, 50), (32, 62), (28, 72), (4, 74)], ('g1', 'g2', 'g3'), 5, 26, 10)
    puffs([(156, 58), (164, 50), (174, 51), (178, 60), (172, 67), (158, 67)], ('g2', 'g4', 'g5'), 4, 16, 11)
    puffs([(182, 60), (194, 50), (204, 50), (212, 56), (206, 62), (186, 66)], ('g2', 'g4', 'g5'), 3.8, 16, 12)

    # ---- the long grass, then the green
    rise = lambda x: np.where(x < 120, np.maximum(66, edge(x) - 40), edge(x) - 27 + (x - 120) * .13)
    q = np.random.default_rng(31)
    comb = q.uniform(-1, 1, W)                               # every column its own blade: tones meet in points, not lines
    t = (yy + comb[None] * 2.6 - rise(xx)) / (edge(xx) + 1 - rise(xx))
    v = t + swell(81, .05, .07) * .16
    m = t >= 0
    long = np.array([rgb(INK[c]) for c in ('g4', 'g3', 'g2', 'g1')])
    o[m] = long[np.digitize(v, (.24, .52, .80))][m]
    T = sorted((q.random(), q.uniform(0, W)) for _ in range(150))
    for k, x in T:                                                         # tufts that stand out of it
        y = float(rise(x) + (edge(x) - rise(x)) * k)
        a, z = (('g4', 'g5') if k < .34 else ('g3', 'g4') if k < .66 else ('g2', 'g3'))
        ln = 4 + 4 * k
        for dx, up in ((-1.5, .7), (0, 1), (1.6, .8), (3, .55))[:int(q.integers(2, 5))]:
            L(a, (x + dx * .5, y), (x + dx, y - ln * up)).line(z, (x + dx, y - ln * up), (x + dx, y - ln * up + 1))
    lawn = yy >= edge(xx) + 1
    d = yy - edge(xx)
    n = swell(20, .045, .13) * .5 + np.sin(d * .20 + 1.2) * .5
    turf = np.array([rgb(INK[c]) for c in ('l1', 'l2', 'l3')])
    o[lawn] = turf[np.digitize(n, (-.95, .25))][lawn]
    q = np.random.default_rng(77)
    for _ in range(26):                                                    # its fringe, over the cut edge
        x = q.uniform(0, 236); y = edge(x) + 2
        L('g1', (x, y), (x + 1, y - 4)).line('g2', (x + 2, y), (x + 2, y - 3))
    for _ in range(170):                                                   # turf: small dabs far off, tufts close to
        x, y = q.uniform(0, 240), q.uniform(40, 168)
        dd = y - edge(x)
        if dd < 3:
            continue
        c = 'l4' if q.random() < .5 else 'l1'
        if y < 112:
            L(c if q.random() < .5 else 'l3', (x, y), (x + q.uniform(2, 5), y))
        else:
            x, y = int(x), int(y)
            for dx, dy in ((0, 0), (1, -1), (3, 0), (4, -1), (2, -1), (2, -2)) if y > 136 else ((0, 0), (1, -1), (3, 0)):
                h.dot(c, x + dx, y + dy)
    for i, (x, y) in enumerate(((184, 128), (214, 117), (226, 138), (203, 152), (222, 160), (32, 122), (50, 118), (206, 104), (16, 127), (190, 163), (234, 126))):     # hay the mower left
        for dy, (x0, x1) in enumerate((((2, 5), (1, 8), (0, 9)), ((3, 8), (0, 6), (2, 10)), ((1, 4), (0, 7), (3, 6)))[i % 3]):
            L('y1' if dy < 2 else 'y2', (x + x0, y + dy), (x + x1, y + dy))
        L('y2', (x + 3, y + 1), (x + 5, y + 1))

    # ---- the roof next door, its post, dry stalks
    F('w4', (0, 45), (15, 49), (14, 58), (0, 55.6)).fill('w3', (0, 47), (13.8, 50.5), (13.4, 53), (0, 50)).line('w5', (0, 55), (14, 57.6))
    F('w5', (0, 37), (6, 40), (15.8, 48), (15.4, 49.6), (0, 45.6)).line('w3', (0, 37), (6, 40), (15, 47.4)).line('w4', (0, 40), (9, 46)).line('w4', (0, 43), (5, 46)).line('K', (0, 46), (15, 50))
    F('w4', (0, 92), (1, 98), (3, 130), (5, 160), (5, 168), (0, 168)).line('K', (1.4, 98), (3.4, 130), (5, 160), (5, 168)).line('w2', (0, 100), (1, 130), (2, 168))
    for a, bb, c in (((5, 167), (22, 150), (39, 142)), ((6, 168), (24, 156), (38, 148)), ((8, 168), (26, 164), (40, 161)), ((5, 166), (12, 150), (24, 134)), ((6, 166), (9, 150), (14, 141)), ((9, 168), (22, 159), (33, 156)), ((7, 168), (17, 158), (30, 146))):
        L('y2', (a[0], a[1] + 1), (bb[0], bb[1] + 1), c).line('y1', a, bb, c)
    # a plank and its bit of rope
    F('b1', (55, 155.4), (71.5, 155.2), (74, 161), (67.5, 168), (38.6, 168)).fill('b2', (71, 156), (74, 161), (67.5, 168), (62.6, 168)).line('b3', (62, 156), (48, 168)).line('b3', (69.6, 156), (59, 168)).line('w1', (55, 155.4), (71, 155.2)).line('b3', (71.5, 155.6), (74, 161), (67, 168)).line('b3', (55, 156), (39, 168))
    F('y1', (45, 160.6), (48, 158), (53, 158.4), (59, 161), (64, 164), (66, 168), (63.4, 168), (62, 165.4), (57, 163), (52, 160.4), (48.6, 160.4), (46, 162)).line('d0', (46, 160), (48, 158.4), (53, 158.8), (59, 161.4), (64, 164.8)).spot('y2', (50, 160), (54, 161), (58, 163), (62, 165))

    # ---- the table
    F('l1', (68, 158), (180, 157), (186, 168), (64, 168))                  # its own shade
    for x in range(66, 184, 5):
        L('g3', (x, 168), (x + 1, 164)); L('l2', (x + 2, 162), (x + 3, 159))
    def leg(x0, x1, y0, c, s):
        box(c[1], x0, y0, x1, 168); box(c[0], x0, y0, x0 + 2, 168); box(c[2], x1 - 2, y0, x1, 168)
        q = np.random.default_rng(s)
        for x in range(x0 + 4, x1 - 3, 3):
            y = y0 + q.integers(3, 8)
            L(c[2], (x, y), (x + (s % 2), 168))
    leg(102, 116, 156, ('b3', 'b4', 'K'), 1); leg(143, 150, 155, ('b4', 'K', 'K'), 2)
    leg(80, 100, 157, ('b1', 'b2', 'b3'), 3); leg(149, 170, 156, ('b1', 'b2', 'b3'), 4)
    box('K', 80, 157, 116, 158); box('K', 143, 156, 170, 157)
    top = [(71.4, 130.6), (96.4, 112), (169.6, 109.4), (178.3, 128.5)]
    F('w2', *top)
    # five boards; the ones he keeps warm are browner
    F('b1', (91.7, 130.4), (107, 117), (140, 114), (134.4, 129.4))
    F('w3', (71.4, 130.6), (96.4, 112), (104, 112), (107, 117), (91.7, 130.6)).fill('w2', (80, 126), (96, 113.6), (103, 114), (99, 120), (90, 127))
    for a, c, t in (((91.7, 130), (107, 117), 0), ((112.9, 130), (120.4, 119.4), 0), ((134.4, 129), (139.8, 110.4), 0), ((156.4, 129), (154.9, 110), 0)):
        L('w5', a, c)
    q = np.random.default_rng(12)
    seams = [((71.4, 130.6), (96.4, 112)), ((91.7, 130.6), (110, 114)), ((112.9, 130), (123, 114)), ((134.4, 129.4), (139.8, 110.4)), ((156.4, 128.7), (154.9, 109.7)), ((178.3, 128.5), (169.6, 109.4))]
    for j, (s0, s1) in enumerate(zip(seams, seams[1:])):                    # grain runs with the board
        for _ in range((9, 6, 6, 9, 9)[j]):
            u, t = q.uniform(.12, .88), q.uniform(.02, .75)
            t2 = t + q.uniform(.12, .3)
            p = lambda t: tuple((s0[0][i] + (s0[1][i] - s0[0][i]) * t) * (1 - u) + (s1[0][i] + (s1[1][i] - s1[0][i]) * t) * u for i in (0, 1))
            L((('w1', 'w4'), ('b2', 'w2'), ('b2', 'w2'), ('w1', 'w3'), ('w1', 'w3'))[j][int(q.random() < .5)], p(t), p(t2))
    L('w1', (72, 130), (92, 129.6)).line('w1', (136, 128.6), (155, 128)).line('w1', (158, 128), (177.6, 127.8)).line('w2', (94, 129.6), (112, 129.4)).line('w2', (115, 129.2), (133, 129))
    F('K', (70.8, 131), (178.4, 128.6), (178.4, 134), (70.8, 136.4))
    for x0, x1, y in ((72, 91, 131), (93, 112, 130.7), (114, 133, 130.3), (135.4, 155.4, 130), (158, 177.4, 129.6)):
        F('k1', (x0, y + .4), (x1, y), (x1, y + 4), (x0, y + 4.4)).line('w5', (x0, y), (x1, y - .4))
    F('K', (76, 134), (171, 132), (171, 138), (76, 139))
    F('w3', (76.7, 136.7), (170.2, 134.4), (170.4, 155.4), (77.8, 157))
    L('w5', (77, 137), (170, 134.6)).line('w4', (77, 138), (170, 135.6)).line('w5', (78, 156.6), (170, 155))
    for pts in (((78, 146), (90, 147), (100, 144), (112, 141), (126, 142.4), (140, 139), (158, 138), (169, 138.6)), ((100, 146.6), (108, 143.6), (118, 143.4), (128, 145), (140, 142), (150, 141.4)), ((131, 146.4), (140, 144), (152, 143.6), (169, 145)), ((131, 146.4), (142, 147.6), (156, 147), (169, 148)),
                ((78, 149), (88, 149), (100, 151), (107, 148.6), (116, 148.6), (126, 150.4), (140, 151), (150, 150.4)), ((104, 153), (112, 150.6), (122, 151.6), (134, 153.6), (158, 154), (169, 152)), ((79, 153.6), (90, 153.6), (104, 155))):
        L('w4', *pts)
    for pts in (((79, 140), (96, 140), (108, 138.4), (124, 138)), ((136, 137), (150, 136.4)), ((120, 147), (128, 147.6)), ((82, 147.6), (96, 148.6)), ((143, 149), (152, 149)), ((114, 154.6), (128, 155))):
        L('w2', *pts)
    for x, y in ((111, 146), (110, 152.6)):
        h.oval('w4', x + .5, y + .5, 2.4, 2); box('K', x, y.__int__(), x + 2, int(y) + 2)
    for x, y in ((81, 141), (84, 150), (154, 138), (164, 140), (153, 149), (162, 151)):
        box('w5', x - 1, y, x + 3, y + 2); box('w5', x, y - 1, x + 2, y + 3); box('w2', x, y, x + 2, y + 2); h.spot('w1', (x, y))
    for x, y in ((93, 141), (92, 150)):
        box('b4', x - 1, y, x + 3, y + 2); box('b4', x, y - 1, x + 2, y + 3); box('b3', x, y, x + 2, y + 2)
    F('b3', (71.4, 136.4), (76.7, 136.4), (77.6, 156.7), (71.9, 156.4)).fill('b3', (170.3, 134.6), (176.4, 134.2), (176.7, 155.3), (170.6, 155.3)).line('K', (77, 137), (77.6, 156)).line('K', (170, 135), (170.4, 155)).line('b4', (71.6, 136.8), (76, 136.8)).line('b4', (171, 135), (176, 134.6))
    for x in (72, 171):
        for y in (140, 144, 149, 153):
            L('b4', (x, y), (x + 2, y - 1), (x + 4, y)); L('b2', (x, y + 1), (x + 3, y))

    # ---- him, a pixel at a time, and the shade he throws
    DIM = {'w1': 'w3', 'w2': 'w4', 'w3': 'w4', 'w4': 'w5', 'b1': 'b2', 'b2': 'b3'}
    m = inside((88, 122), (96, 119), (112, 117), (126, 117), (140, 118), (140, 120.4), (133, 122), (134, 126.6), (126, 127.6), (120, 124), (110, 123), (106, 127.6), (97, 128.4), (90, 126))
    was = o.copy()
    for a, z in DIM.items():
        o[m & (np.abs(was - np.array(rgb(INK[a]))).max(-1) < .004)] = rgb(INK[z])
    for r in HIM.split('\n')[1:-1]:
        y, x, t = r.split()
        for j, c in enumerate(t):
            h.dot(LEG[c], int(x) + j, int(y))
    return o
