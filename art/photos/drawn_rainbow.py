"""Ten minutes later, drawn whole over the photo in print pixels: the storm going off
over the far hill, the sun on it, dark spruces round the pond, and the swim raft.
Both arcs, the geese and the last drops are laid on top by prints.py. Its bow() also
tints the pond, so the water is drawn as it should look and then worked back (see `under`)."""
import numpy as np

import roto as R
from faces import Head, rgb

INK = {
    # the storm, top to bottom
    's0': '#2c3460', 's1': '#3c4476', 's2': '#50508c', 's3': '#6c6298', 's4': '#8c74a0', 's5': '#b08a9c', 's6': '#d4a494', 's7': '#ecbc94', 's8': '#fcd8a4',
    # the far hill, sun on it
    'h1': '#54403c', 'h2': '#8c5c3c', 'h3': '#bc8038', 'h4': '#dca840',
    # spruce and cedar
    't0': '#0c101c', 't1': '#14222a', 't2': '#203634', 't3': '#34503c', 't4': '#54703c', 't5': '#8c983c',
    # brush, bank, lawn
    'r1': '#34182a', 'r2': '#5c2834', 'r3': '#844038', 'r4': '#ac6c44', 'b1': '#34503c', 'b2': '#60802c', 'b3': '#8c983c',
    # pond
    'p0': '#101828', 'p1': '#1c2238', 'p2': '#2c2c4c', 'p3': '#483f68', 'p4': '#78688c', 'p5': '#8c78a4', 'p6': '#c89c9c',
    # raft, board, poles
    'f0': '#fcf0d4', 'f1': '#dccca8', 'f2': '#b09c80', 'f3': '#7c6c60', 'f4': '#54403c', 'm1': '#e8ecf4', 'm2': '#a0a4b8', 'a1': '#1c5c6c', 'a2': '#3c8c98', 'o1': '#f07430',
    'w1': '#bc8038', 'w2': '#8c5c3c', 'w3': '#54403c', 'K': '#0c101c',
}

LEG = {'0': 'f0', '1': 'f1', '2': 'f2', '3': 'f3', '4': 'f4', 'W': 'm1', 'w': 'm2', 'A': 'a1', 'a': 'a2', 'O': 'o1'}
# row, first column, pixels: the deck, the rails lying on it, then the two hoops
RAFT = """
211 246 00000000
212 236 000000000011aaaaaaaa
213 226 00000000001111111aaaAAAAAAAAAA
214 216 0000000000111111111111111112222222221111
215 212 0000111111111111111111111111111111111111aaaa
216 211 0111111111111111111111111111111111111111AAAAA
217 211 011111111111111111111111122222222222211111111
218 211 3O0000111111111111111111111111111111111110000
219 213 3333000011111111111111111111100000000002222
220 214 444333300001111111000000000022222222223333
221 217 444433330000000222222222233333333333333
222 221 44443O322222OOO33333333333333333333
223 225 44433333OOO44444444444444444444
216 223 wwwwwwwwwwwww
217 225 44
217 230 44
217 234 44
218 223 wwwwwwwwwwwww
219 226 222222222
211 216 wwww
212 215 w
212 220 w
213 215 w
213 220 w
214 215 w
214 220 w
215 215 w
215 221 w
216 215 w
216 221 w
217 215 w
217 221 w
218 216 w
219 216 w
220 216 w
212 220 WWWW
213 219 W
213 224 W
214 219 W
214 224 W
215 219 W
215 224 W
216 219 W
216 225 W
217 219 W
217 225 W
218 219 W
218 225 W
219 220 W
220 220 W
221 220 W
"""
SHORE = [(-2, 199.1), (0, 199), (60, 196), (176, 189), (186, 191), (196, 195.4), (204, 200), (212, 204), (224, 206.4), (240, 209), (258, 211)]      # (as far as 176: the edge prints.bow() tints from)

POND = [(0, 199), (60, 196), (176, 189), (190, 224), (0, 224)]


def shore(x):
    return np.interp(x, *zip(*SHORE))


def under(o):
    """what has to lie on the pond for prints.bow() to turn it into what is drawn here"""
    H, W = o.shape[:2]
    lum = np.array([.3, .6, .1])
    w = R.soft(W, H, [POND], 0, 1) > .5
    y = np.mgrid[0:H, 0:W][0]
    sky = R.ramp(1 - ((y - 190) / 34.).clip(0, 1), ['#584c84', '#8c78a4', '#c89c9c', '#f0c08c'])
    deep = np.array([.05, .05, .10])
    a, b = np.zeros((H, W)), np.ones((H, W)) * .98
    for _ in range(30):                                                    # how much sky shows (0..1), by halves
        k = (a + b) / 2
        L = (.3 * (.20 + .34 * k) + deep @ lum) * (1 - k) + (sky @ lum) * k
        lo = L < o @ lum
        a, b = np.where(lo, k, a), np.where(lo, b, k)
    k = a[..., None]
    r = ((o - deep * (1 - k) - sky * k) / (.3 * (1 - k))).clip(0, 1)
    o[w] = r[w]
    return o


def draw(o):
    H, W = o.shape[:2]
    h = Head(o, (0, 0), 0, 0, INK, 1)
    F, L = h.fill, h.line
    yy, xx = np.mgrid[0:H, 0:W].astype(float)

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

    def puffs(poly, cols, r, n, seed, squash=.7, lit=.8, side=-1):
        """leaves by the handful, the near ones over the far; the sun is behind us, low on the left"""
        q = np.random.default_rng(seed)
        ys, xs = np.where(inside(*poly))
        for i in sorted(q.integers(0, len(ys), n), key=lambda i: ys[i]):
            x, y, k = xs[i], ys[i], r * q.uniform(.7, 1.25)
            h.oval(cols[0], x - side * .3, y + .8, k, k * squash)
            h.oval(cols[1], x + side * .3, y - .2, k * .86, k * squash * .7)
            if len(cols) > 2 and q.random() < lit:
                h.oval(cols[2], x + side * .8, y - k * squash * .4, k * .5, k * squash * .36)

    def spruce(x, y0, y1, half, cols, seed, tier=4.0, thin=.9):
        """drooping skirts, the upper over the lower: ragged hem, sun on the left, night underneath"""
        q = np.random.default_rng(seed)
        dark, body, lit = cols
        T, y = [], y0
        while y < y1 - tier * .6:
            t = (y - y0) / (y1 - y0)
            T.append((y, tier * (.75 + .5 * t), max(.7, half * (t + .015) ** thin * q.uniform(.88, 1.14))))
            y += tier * (.62 + .38 * t)
        for y, d, w in T[::-1]:
            hem = [(u, q.uniform(1.15, 1.5) if k % 2 else q.uniform(.85, 1.0)) for k, u in enumerate(np.linspace(.12, .82, max(2, int(w / 1.8))))]
            wl, wr = w * q.uniform(.9, 1.1), w * q.uniform(.9, 1.1)
            left = [(x + .5 - wl * u, y + d * v) for u, v in hem]
            right = [(x + .5 + wr * u, y + d * v) for u, v in hem]
            F(dark, (x + .5, y - .5), (x + 1 + wr, y + d * 1.3 + 1.2), *[(a, b + 1.6) for a, b in right[::-1]], *[(a, b + 1.6) for a, b in left], (x - wl, y + d * 1.3 + 1.2))
            F(body, (x + .7, y - .6), (x + .9, y + d * .9), *left, (x + .5 - wl, y + d * 1.35), (x + .4 - wl * .5, y + d * .55))
            F(body, (x + .5, y - .6), (x + .5 + wr * .5, y + d * .6), (x + .5 + wr, y + d * 1.3), (x + .5 + wr * .6, y + d * .95), (x + .5, y + d * .7))
            if w > 2:
                L(lit, (x - wl * .22, y + d * .34), (x - wl * .62, y + d * .82))
                if w > 4:
                    L(lit, (x - wl * .66, y + d * .72), (x - wl * .92, y + d * 1.12)).line(lit, (x - wl * .1, y + d * .75), (x - wl * .34, y + d * 1.05))
        L(body, (x, y0 - 1), (x, y0 + 2))

    def giant(x, y0, y1, half, cols, seed, n):
        """the near spruce: bough by bough, each a hand hanging down, the lower ones first"""
        q = np.random.default_rng(seed)
        gap, dark, body, lit = cols
        B = []
        for i in range(n):
            t = (i + q.random()) / n
            s = -1 if i % 2 else 1
            B.append((y0 + (y1 - y0) * t * .93, s, half * (t + .05) ** .62 * q.uniform(.62, 1.06) * (1 if t < .8 else 1.12 - (t - .8) * .9)))
            if t > .3:
                B.append((y0 + (y1 - y0) * t * .93 + 2, s * q.choice((-1, 1)), B[-1][2] * q.uniform(.3, .6)))
        F(gap, (x, y0), (x + half * .5, y0 + (y1 - y0) * .3), (x + half * .8, y0 + (y1 - y0) * .7), (x + half * .6, y1), (x - half * .6, y1), (x - half * .8, y0 + (y1 - y0) * .7), (x - half * .5, y0 + (y1 - y0) * .3))
        for y, s, w in sorted(B, key=lambda b: (-b[0], b[2])):
            sag = w * .30 + 1.5
            P = lambda u, d=0: (x + s * w * u, y + sag * u ** 1.4 + d)
            F(gap, P(0, -.5), P(.5, 0), P(1.02, .4), P(.94, 3.4), P(.6, 5.8), P(.25, 5.4), P(0, 4))
            F(dark if s > 0 else body, P(0, -1.6), P(.5, -1.6), P(1, -.4), P(.96, 1.4), P(.84, 2.6), P(.76, 1.6), P(.66, 4), P(.52, 2.2), P(.38, 4.2), P(.26, 2), P(.1, 3.4), P(0, 1.8))
            if s > 0:
                F(body, P(.1, -1.5), P(.5, -1.5), P(.98, -.3), P(.9, .8), P(.66, .4), P(.6, 2), P(.48, .5), P(.2, .4))
            elif w > 5:
                F(lit, P(.34, -1.5), P(.6, -1.4), P(.98, -.2), P(.9, 1.2), P(.74, .5), P(.68, 2.2), P(.56, .5), P(.46, 1.6), P(.4, .2))
        L(body, (x, y0 - 3), (x, y0 + 3))

    def cedar(x, y0, y1, half, cols, seed, blunt=.55):
        """a cedar is a flame of small upright tufts"""
        q = np.random.default_rng(seed)
        edge = lambda t: half * min(1, (t + .02) ** blunt * 1.12) * (1 if t < .85 else 1 - (t - .85) * 1.4)
        F(cols[0], (x, y0), *[(x + edge(t), y0 + (y1 - y0) * t) for t in np.linspace(.04, 1, 14)], *[(x - edge(t), y0 + (y1 - y0) * t) for t in np.linspace(1, .04, 14)])
        n = int((y1 - y0) * half * .20)
        for t in sorted(q.random(n)):
            w = edge(t)
            u = q.uniform(-1, 1)
            X, Y = x + u * w * .92, y0 + (y1 - y0) * t
            c = cols[1] if u > .25 or q.random() < .35 else cols[2] if u > -.7 or len(cols) < 4 or q.random() < .5 else cols[3]
            r = q.uniform(1.1, 2.0)
            F(cols[0], (X - r - .6, Y + 2.6), (X, Y - 2), (X + r + .8, Y + 2.8))
            F(c, (X - r, Y + 1.6), (X - .2, Y - 2.2), (X + r, Y + 1.6), (X, Y + 2.6))

    # ---- the storm, in long flat shelves
    v = (yy / 147) ** 1.12 * 8.7 + swell(5, .012, .055) * .62 + swell(9, .030, .16) * .20 - (xx - 128) / 420
    P = np.array([(0, 5, 1), (77, 26, 1), (119, 56, 1), (154, 93, 1), (182, 141, 1)], float)          # the bow itself, as prints.bow() has it
    c = np.linalg.lstsq(P, (P[:, :2] ** 2).sum(1), rcond=None)[0]
    cx, cy = c[0] / 2, c[1] / 2
    v += (np.hypot(xx + .5 - cx, yy + .5 - cy) < np.sqrt(c[2] + cx ** 2 + cy ** 2)) * .55 - .15       # the sky is always lighter inside it
    sky = np.array([rgb(INK['s%d' % i]) for i in range(9)])
    top = v.clip(0, 8.99).astype(int)
    o[:156] = sky[top][:156]
    m = yy > 139                                                           # clear gold along the hill
    o[m & (yy < 156)] = rgb(INK['s8'])

    # ---- the far hill
    ridge = lambda x: np.interp(x, (0, 14, 30, 52, 70, 92, 110, 128, 150, 172, 186, 200, 256), (147, 145.6, 146.4, 147, 145.6, 146, 144.6, 146.8, 148.4, 145, 143, 145, 143))
    F('h3', *[(x, ridge(x)) for x in range(-2, 259, 4)], (258, 196), (-2, 196))
    q = np.random.default_rng(3)
    for x in range(-1, 258, 3):                                            # the crowns along the top
        h.oval('h4' if q.random() < .7 else 'h3', x + q.uniform(-1, 1), ridge(x) + .4, 2, q.uniform(1.4, 2.4))
    puffs([(-2, 149), (64, 150), (120, 149), (188, 149), (188, 176), (-2, 190)], ('h2', 'h3', 'h4'), 2.5, 620, 4, .95, .62)
    puffs([(68, 150), (92, 150), (128, 151), (180, 150), (180, 160), (72, 160)], ('h1', 'h2', 'h3'), 2.3, 70, 6, .95, .7)
    puffs([(-2, 172), (24, 168), (60, 170), (100, 168), (100, 186), (-2, 190)], ('t2', 'h1', 'h2'), 2.6, 90, 7, .95, .5)

    # ---- the woods: sunny ones out on the hill, then darker and nearer
    far, mid, near = ('t3', 't4', 't5'), ('t1', 't2', 't3'), ('t1', 't3', 't4')
    for i, (x, y0, y1, w) in enumerate(((94, 144, 172, 6), (103, 140, 172, 6.4), (98, 138, 172, 7), (112, 150, 172, 5), (126, 138, 172, 6.6), (146, 142, 170, 6.4), (155, 140, 170, 7), (150, 139, 170, 7))):
        spruce(x, y0, y1, w, far, 20 + i, 3.4)
    F('t1', (72, 178), (84, 172), (100, 166), (118, 164), (134, 164), (150, 160), (176, 156), (200, 152), (258, 150), (258, 200), (170, 192), (100, 188), (72, 188))
    for i, (x, y0, y1, w) in enumerate(((88, 148, 176, 7), (81, 155, 182, 7.4), (118, 144, 178, 8.4), (124, 153, 186, 8), (141, 146, 180, 7), (158, 143, 184, 8.4), (166, 153, 186, 8), (171, 146, 184, 7), (175, 139, 188, 8.4), (181, 140, 192, 9), (194, 134, 184, 9), (204, 140, 184, 9), (235, 126, 174, 9.4), (229, 125, 172, 9), (250, 122, 184, 12), (243, 121, 182, 12))):
        spruce(x, y0, y1, w, mid, 40 + i, 3.8)
    for i, (x, y0, y1, w) in enumerate(((107, 157, 186, 8), (115, 159, 184, 7), (138, 158, 182, 7), (133, 164, 184, 6), (159, 157, 184, 7), (211, 136, 184, 8), (218, 136, 184, 8.6), (188, 146, 192, 8), (150, 161, 184, 8), (98, 166, 185, 6), (200, 150, 197, 9), (240, 150, 186, 9), (252, 152, 184, 9), (193, 162, 197, 8), (207, 160, 204, 10), (246, 168, 190, 9))):
        cedar(x, y0, y1, w, mid, 70 + i)
    for i, (x, y0, y1, w) in enumerate(((3, 172, 196, 8), (90, 165, 185, 8), (80, 169, 186, 6), (36, 154, 190, 16), (64, 143, 192, 13.5), (182, 158, 192, 8))):
        cedar(x, y0, y1, w, near + ('t5',), 90 + i, .5)

    # ---- red osier, last year's reeds, and the grass along the far side
    bank = [(x, shore(x) + .4) for x in range(-2, 179, 4)]
    F('b2', (-2, 197), (30, 195.6), (64, 190.4), (90, 187.4), (128, 185.6), (178, 187), *bank[::-1])
    for poly, n, sd in (([(4, 198), (8, 188), (20, 185), (26, 190), (26, 198)], 26, 1), ([(24, 196), (28, 184), (44, 183), (66, 185), (69, 191), (50, 196)], 44, 2), ([(80, 188), (86, 181), (100, 181), (106, 187), (98, 190)], 26, 3), ([(104, 187), (112, 176), (126, 175), (132, 186), (118, 187)], 34, 4), ([(128, 188), (134, 178), (150, 174), (172, 175), (178, 188), (150, 189)], 70, 5)):
        puffs(poly, ('r1', 'r2', 'r3'), 2.8, n, 100 + sd, .9, .7)
        q = np.random.default_rng(120 + sd)
        ys, xs = np.where(inside(*poly))
        for i in q.integers(0, len(ys), n // 2):                           # canes
            L('r4' if q.random() < .5 else 'r3', (xs[i], ys[i] + 1), (xs[i] + q.uniform(-1.5, 1.5), ys[i] - q.uniform(3, 6)))
    q = np.random.default_rng(8)
    for x in np.arange(-1, 178, 1.7):                                      # the edge, in tufts
        y = shore(x)
        if x > 66 or x < 6:
            c = 'b3' if q.random() < .45 else 'b2'
            L('b1', (x, y), (x + .6, y - 1.6)).line(c, (x + .5, y - 1), (x + 1, y - q.uniform(2, 4.4)))
        else:
            L('r1' if q.random() < .5 else 'b1', (x, y), (x + .5, y - q.uniform(1, 3)))

    # ---- the pond: still, dark, holding the trees upside down and a little of the sky
    tint = R.soft(W, H, [POND], 0, 1) > .5
    water = (yy > shore(xx)) | tint
    o[water] = rgb(INK['p0'])
    q = np.random.default_rng(14)
    wob = np.repeat(q.uniform(-1, 1, 60), 2)[:H - 180]                     # each pair of rows slides a little: that is the ripple
    def patch(c, pts, amp):
        """a shape of sky on the water; pts: (y, left, right)"""
        for y in range(pts[0][0], H):
            a = np.interp(y, [p[0] for p in pts], [p[1] for p in pts]); b = np.interp(y, [p[0] for p in pts], [p[2] for p in pts])
            s = wob[y - 180] * amp
            for x in range(int(round(a + s)), int(round(b + s * .6))):
                if 0 <= x < W and water[y, x] and y > shore(x) + 1:
                    o[y, x] = rgb(INK[c])
    patch('p1', [(202, 0, 22), (214, 0, 24), (224, 0, 28)], 1.5)
    patch('p1', [(204, 50, 52), (212, 46, 58), (224, 42, 64)], 1.5)
    patch('p1', [(194, 92, 172), (200, 80, 178), (210, 76, 182), (224, 72, 190)], 2)
    patch('p2', [(206, 2, 15), (224, 0, 18)], 1.5)
    patch('p2', [(203, 88, 96), (210, 82, 106), (224, 80, 112)], 2)
    patch('p2', [(200, 112, 120), (206, 110, 128), (224, 108, 132)], 2)
    patch('p2', [(197, 136, 146), (205, 134, 152), (224, 132, 154)], 2)
    patch('p2', [(193, 164, 172), (200, 162, 177), (212, 160, 181), (224, 156, 186)], 2)
    for x, y, n, c in ((166, 194, 5, 'p4'), (170, 197, 4, 'p3'), (138, 197, 6, 'p3'), (114, 199, 5, 'p3'), (164, 201, 8, 'p3'), (92, 201, 5, 'p3'), (142, 203, 5, 'p3'), (6, 208, 6, 'p3'), (52, 207, 4, 'p2'), (100, 206, 6, 'p3'), (30, 206, 9, 'p1'), (68, 210, 6, 'p1'), (196, 206, 10, 'p1'), (190, 213, 12, 'p1'), (200, 219, 9, 'p1'), (34, 216, 8, 'p1')):
        L(c, (x, y), (x + n, y))
    # the evening on the water: peach in long broken strokes, wider and further apart as they come nearer
    q = np.random.default_rng(23)
    for y in range(200, 224):
        t = (y - 200) / 24.
        for _ in range(3 + int(4 * t)):
            x = q.normal(118, 52); n = q.uniform(5, 13) * (.6 + t)
            if q.random() < .30 + .5 * t:
                c = 'p6' if q.random() < .30 + .4 * t else 'p5' if q.random() < .7 else 'p4'
                for i in range(int(x), int(x + n)):
                    if 0 <= i < W and water[y, i] and y > shore(i) + 2:
                        o[y, i] = rgb(INK[c])
    for x in range(0, 178, 1):                                             # where the bank meets it
        h.dot('K', x, int(np.argmax(water[:, x])))

    # ---- our side: the lawn, the big spruce
    F('t0', (205, 200), (212, 184), (230, 176), (258, 184), (258, 212), (240, 210), (224, 207), (212, 204.6))
    F('b1', (226, 207.6), (234, 200), (241, 188), (245, 182.6), (258, 181.6), (258, 212), (240, 210)).fill('b2', (243, 190), (247, 183.6), (258, 182.6), (258, 189), (250, 190.6))
    q = np.random.default_rng(17)
    for _ in range(46):
        x, y = q.uniform(232, 256), q.uniform(186, 208)
        if y > 182 + (246 - x) * 1.3:
            L('b2' if q.random() < .6 else 'b3' if y < 194 else 't2', (x, y), (x + .8, y - 2))
    for x in range(226, 258, 2):
        L('r1', (x, shore(x) + .6), (x, shore(x) - 1.6))
    giant(222, 144, 204, 24, ('t1', 't2', 't3', 't4'), 5, 26)

    # ---- the swim raft, its ladder up and dripping
    F('K', (209, 218), (214, 220), (221, 223), (224, 224), (256, 224), (256, 212), (214, 215))
    for r in RAFT.split('\n')[1:-1]:
        y, x, t = r.split()
        for j, c in enumerate(t):
            h.dot(LEG[c], int(x) + j, int(y))
    return under(o)
