"""TWIN PONDS, all of it, from up where the kite goes: the A-frame in the middle, a pond on either side,
the drive down between them, and everybody already at it."""
import numpy as np
from brush import Brush

INK = dict(
    s0='#2c74d0', s1='#4490e0', s2='#68acec', s3='#94c8f4', s4='#c4e4fc', s5='#fcf0cc',
    c1='#8cacdc', c2='#b8d0f0', c3='#e4f0fc', c4='#ffffff',
    r1='#6c94b4', r2='#5c8494', r3='#507c78',                                               # ridges, blue with distance
    f1='#7ca848', f2='#98c050', f3='#bcd86c', f4='#d8c078', f5='#c0a060', hd='#446c44',     # farm country
    d0='#10242c', d1='#143030', d2='#24503c', d3='#3c7448', d4='#5c9850',                   # spruce
    k1='#2c3820', k2='#505c20', k3='#808424', k4='#b4ac34', k5='#dcd05c',                    # cedar
    m1='#1c4c30', m2='#2c7034', m3='#4c983c', m4='#84c448', m5='#c0e464',                    # maple, new leaf
    g0='#245028', g1='#347028', g2='#4c9030', g3='#70b034', g4='#9cd044', g5='#d0ec74',      # grass
    p0='#5c4c3c', p1='#8c7458', p2='#b89c74', p3='#dcc49c', p4='#f4e4c0',                    # gravel, sand
    a0='#0c2c40', a1='#14444c', a2='#1c5c54', b0='#184c88', b1='#1c64ac', b2='#2c84c8', b3='#48a4dc', b4='#78c4ec', b5='#b4e4fc', b6='#f4fcff',
    n0='#241820', n1='#442820', n2='#6c3c28', n3='#945838', n4='#c08048', n5='#e4b06c',      # boards
    w1='#8c7c78', w2='#ccc0b0', w3='#fcf4e0', y1='#fcd860', y2='#fc9c34',
    e1='#8c1c28', e2='#d83830', e3='#fc7850', q1='#f0b088', q2='#c07850', h1='#2850a8', h2='#58a0f0')

PONDS = (dict(x=48, y=147, rx=46, ry=24, s=2.6), dict(x=208, y=147, rx=46, ry=24, s=.2))


def radius(b, p):
    """< 1 is water: an oval with a wandering shore"""
    a = np.arctan2((b.yy + .5 - p['y']) / p['ry'], (b.xx + .5 - p['x']) / p['rx'])
    return np.hypot((b.xx + .5 - p['x']) / p['rx'], (b.yy + .5 - p['y']) / p['ry']) / (1 + .045 * np.sin(a * 3 + p['s']) + .03 * np.sin(a * 5 + p['s'] * 2))


def water(a):
    """where it is open water on the finished picture: not on the raft, nor the loon"""
    m = np.zeros(a.shape[:2], bool)
    for k in ('b1', 'b2', 'b3', 'b4', 'b5'):
        m |= (np.abs(a - [int(INK[k][i:i + 2], 16) / 255 for i in (1, 3, 5)]) < .01).all(-1)
    m &= np.mgrid[0:a.shape[0], 0:a.shape[1]][0] > 118
    n = m.copy()
    for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1), (1, 2), (1, -2)):
        n &= np.roll(m, d, ax)
    return n


def draw(o):
    b = Brush(o, INK); F, L, D = b.fill, b.line, b.dot
    xx, yy = b.xx, b.yy
    q = np.random.default_rng(24)
    X = np.arange(256)
    # ---- the sky, and the country going on for ever
    b.tones(yy < 70, yy + b.noise(3, (.028, .05, 2.6), (.07, .09, 1.2)), (12, 26, 38, 48), ('s0', 's1', 's2', 's3', 's4'))
    C = ('c1', 'c2', 'c3', 'c4')
    b.cloud([(18, 44, 14, 8), (32, 38, 12, 9), (46, 45, 12, 6), (4, 47, 10, 5)], C, base=50, seed=11)
    b.cloud([(150, 46, 10, 4), (162, 42, 10, 6), (174, 47, 9, 4)], C, base=50, seed=13)
    b.cloud([(98, 48, 8, 3), (106, 46, 7, 4)], C, base=51, seed=15)
    for c, y, a, k in (('r1', 53, 2.2, .045), ('r2', 56, 1.8, .07), ('r3', 59, 1.2, .11)):
        b.put(yy >= y + a * np.sin(xx * k + y) + .8 * np.sin(xx * k * 2.7 + y * 2), c)
    b.put(yy >= 61, 'f1')
    for pts, c in ((((0, 61), (38, 61), (22, 68), (0, 68)), 'f3'), (((40, 61), (80, 61), (70, 68), (25, 68)), 'f4'), (((82, 61), (112, 61), (106, 68), (73, 68)), 'f2'),
                   (((146, 61), (186, 61), (196, 68), (150, 68)), 'f4'), (((188, 61), (222, 61), (240, 68), (199, 68)), 'f3'), (((224, 61), (256, 61), (256, 68), (244, 68)), 'f2'),
                   (((0, 69), (20, 69), (4, 76), (0, 76)), 'f5'), (((22, 69), (69, 69), (58, 77), (7, 77)), 'f2'), (((198, 69), (242, 69), (256, 75), (256, 77), (212, 77)), 'f3')):
        F(c, *pts)
    b.dabs((yy > 61) & (yy < 77), 'f1', .06, (4, 10), 3)
    for x in range(256):
        if (x * 7 + x // 6) % 11 > 1:
            D('hd', (x, 61), (x, 68 + (x // 9) % 2))
    b.put(((xx - 128) / 34.) ** 2 + ((yy - 80) / 20.) ** 2 < 1, 'f3')                       # the farm on its hill, end of the lane
    b.put((((xx - 128) / 34.) ** 2 + ((yy - 80) / 20.) ** 2 < 1) & (xx > 140 + (yy - 62) * .4), 'f2')
    b.art(150, 60, ['...rrrrr...', '..rrrrrrr..', '.rrrrrrrrr.', '.wkwwkwwkw.', '.wkwwkwwkw.', '.wwwwwwwww.'], dict(r='n1', w='w3', k='h1'))
    b.art(94, 63, ['..eee..', '.eeeee.', 'eeeeeee', 'nnknknn', 'nnknknn'], dict(e='e1', n='e2', k='n1'))

    # ---- the wood, back to front, and what's been cut out of it
    lane = lambda y: 128 + 5 * np.sin((y - 60) * .09)
    yard = lambda x, y: ((x - 128) / 52) ** 2 + ((y - 128) / 17) ** 2 < 1
    mead = lambda x, y: ((x - 43) / 37) ** 2 + ((y - 107) / 11) ** 2 < 1
    b.put(yy >= 77, 'd1')
    b.put((yy >= 76) & (np.abs(xx - lane(yy)) < 3 + (yy - 76) * .12) & (yy < 118), 'g3')
    P = [radius(b, p) for p in PONDS]
    lawn = yard(xx, yy) | mead(xx, yy) | (np.minimum(*P) < np.where(yy < 146, 1.36, 1.16)) | ((np.abs(xx - 128) < 33 + 2.4 * np.sin(yy * .5) + 1.6 * np.sin(yy * 1.1)) & (yy > 120) & (yy < 178 + 3 * np.sin(xx * .4) + 2 * np.sin(xx * .9)))
    b.tones(lawn, yy + b.noise(5, (.06, .2, 2.4), (.15, .4, 1.4)), (104, 118, 134, 158, 178), ('g5', 'g4', 'g3', 'g2', 'g2', 'g1'))
    b.dabs(lawn, 'g4', .07, (2, 5), 31).dabs(lawn & (yy > 124), 'g1', .06, (2, 4), 32).dabs(lawn & (yy < 150), 'g5', .035, (1, 3), 33)

    def cedar(x, y0, h, w, s):
        y1 = y0 - h
        T = np.clip((yy + .5 - y1) / h, 0, 1)
        half = w / 2 * np.where(T < .74, (T / .74) ** .66, 1 - (T - .74) * .8) * (1 + .12 * np.sin(yy * 1.9 + s) + .07 * np.sin(yy * 3.3 + s * 2))
        m = (np.abs(xx + .5 - x) < half) & (yy + .5 >= y1) & (yy + .5 < y0)
        u = (xx + .5 - x) / np.maximum(half, 1)
        b.tones(m, -u * .62 + (.42 - T) * .7 + b.noise(s, (.8, .55, .24), (.33, .9, .22)), (-.40, .04, .46, .84), ('k1', 'k2', 'k3', 'k4', 'k5'))

    def maple(x, y0, h, w, s):
        L('p0', (x, y0), (x, y0 - h * .5))
        m = b.ell(x, y0 - h * .6, w * .5, h * .4) | b.ell(x - w * .25, y0 - h * .45, w * .32, h * .26) | b.ell(x + w * .25, y0 - h * .45, w * .32, h * .26)
        b.leafy(m, ('m1', 'm2', 'm3', 'm4'), int(w * h / 9), (1.4, 2.6), s)

    def tree(x, y, h):
        k, s = q.random(), int(q.integers(1, 9999))
        if k < .46:
            cedar(x, y, h, h * .62, s)
        elif k < .86:
            b.spruce(x, y, y - h * 1.18, h * .62, ('d1', 'd2', 'd3', 'd4')[:3], s)
        else:
            maple(x, y, h * .9, h * .95, s)
    clear = lambda x, y, m=0: yard(x, y - 1) or mead(x, y - 1) or abs(x - lane(y)) < 5 + m + (y - 76) * .10
    for y, h, step in ((80, 7, 4), (84, 8, 5), (89, 10, 6), (95, 12, 7), (102, 14, 8), (110, 16, 9), (118, 18, 10)):
        for i, x in enumerate(np.arange(-4 + (y % 3) * 2, 262, step)):
            x += q.uniform(-1.4, 1.4)
            yj = y + q.uniform(-1.4, 1.4)
            hid = any(abs(x - u) < 36 and y - h * 1.1 < 116 and yj > 98 for u in (43,)) or (abs(x - 196) < 17 and yj > 104)
            wet = hid or any(((x - p['x']) / (p['rx'] * 1.10)) ** 2 + ((yj - p['y']) / (p['ry'] * 1.14)) ** 2 < 1 for p in PONDS)
            if not clear(x, yj, 2) and not wet:
                tree(x, yj, h * q.uniform(.85, 1.15))

    # ---- the two ponds
    for p, d in zip(PONDS, P):
        b.put((d < 1.055) & (d >= 1) & (yy < p['y'] - 5), 'p1'); b.put((d < 1.04) & (d >= 1) & (yy < p['y'] - 9), 'p2')
        b.put((d < 1.06) & (d >= 1) & (yy >= p['y'] - 5), 'g1')
        w = d < 1
        b.tones(w, yy + b.noise(int(p['x']), (.05, .4, 2.2), (.11, .8, 1.2)), (p['y'] - 11, p['y'] - 2, p['y'] + 9, p['y'] + 17), ('b1', 'b2', 'b3', 'b4', 'b4'))
        top = np.array([np.where(w[:, x])[0].min() if w[:, x].any() else 999 for x in X])
        hang = 7 + 3 * np.sin(X * .55 + p['s']) + 2.4 * np.sin(X * 1.3 + p['s'] * 3)
        dy = yy - top[xx]
        ref = w & (dy >= 0) & (dy < hang[xx]) & ~((dy > 4) & ((xx * 3 + yy * 7) % 9 < 2))
        b.tones(ref, dy + 2 * np.sin(xx * .7), (1.5, 5, 8), ('a0', 'a1', 'a2', 'b0'))
        b.dabs(w & ~ref, 'b5', .07, (4, 11), int(p['x']) + 1).dabs(w & ~ref & (yy > p['y']), 'b2', .07, (4, 12), int(p['x']) + 2).dabs(w & ~ref & (yy > p['y'] + 2), 'b6', .02, (3, 7), int(p['x']) + 3)
        b.put(w & np.roll(~w, -1, 0) & (yy > p['y']), 'b0')

    # ---- the drive, down between them
    c = np.interp(np.arange(224), [126, 136, 150, 164, 182, 224], [128, 128, 126, 129, 131, 124]); hw = np.interp(np.arange(224), [126, 134, 150, 182, 224], [16, 8, 9, 13, 18])
    u = (xx + .5 - c[yy]) / hw[yy]
    road = (np.abs(u) < 1) & (yy >= 127)
    b.tones(road, u + b.noise(9, (.3, .5, .16)) + np.clip((yy - 170) / 14, 0, 2), (-.82, -.2, .45, .85, 1.7), ('p2', 'p4', 'p3', 'p2', 'p1', 'p0'))
    b.dabs(road, 'p2', .08, (1, 3), 41).dabs(road, 'p4', .05, (1, 3), 42)
    b.put(((xx - 134) / 34.) ** 2 + ((yy - 129.5) / 4.6) ** 2 < 1, 'p3'); b.dabs(((xx - 134) / 34.) ** 2 + ((yy - 129.5) / 4.6) ** 2 < 1, 'p2', .2, (2, 5), 43)

    cabin(b)
    folk(b)

    # ---- the tops of the trees you're looking over, and dark enough to write on
    foot = lambda x: max([p['y'] + p['ry'] * 1.10 * np.sqrt(max(0, 1 - ((x - p['x']) / (p['rx'] * 1.12)) ** 2)) for p in PONDS])
    b.put(yy > 196, 'd0')
    ROWS = ((178, 12, 7), (185, 14, 8), (193, 17, 9), (202, 19, 10), (212, 22, 12), (223, 24, 13))
    for k, (y, h, step) in enumerate(ROWS):
        for x in np.arange(-6 + y % 7, 264, step):
            x += q.uniform(-2.2, 2.2); yj = y + q.uniform(-1.5, 1.5); hh = min(h * q.uniform(.85, 1.2), yj - foot(x) - 1); s = int(q.integers(1, 9999))
            if hh < 6 or abs(x - c[min(223, y)]) < (25, 23, 17, 0, 0, 0)[k]:
                continue
            z = q.random()
            if z < (.55, .5, .35, 0, 0, 0)[k]:
                cedar(x, yj, hh, hh * .66, s)
            elif z < (.7, .65, .5, 0, 0, 0)[k]:
                maple(x, yj, hh * .9, hh, s)
            else:
                b.spruce(x, yj + 3, yj - hh, hh * .7, (('d1', 'd3', 'd4'), ('d1', 'd3', 'd4'), ('d1', 'd2', 'd3'), ('d0', 'd2', 'd3'), ('d0', 'd1', 'd2'), ('d0', 'd1', 'd1'))[k], s)
    b.put(yy >= 215, 'd0')
    return o


def cabin(b):
    """the A-frame from the front, its long low wing to the left"""
    F, L, D = b.fill, b.line, b.dot
    xx, yy = b.xx, b.yy
    # its shade
    F('g1', (86, 128), (176, 128), (170, 131), (92, 131))
    # the wing: shingles, boards, a lit window
    F('n1', (80, 112), (86, 103), (114, 103), (114, 113)); 
    for y in range(103, 113):
        for x in range(80, 114):
            if b.o[y, x].tolist() == b.ink['n1'].tolist() and (x + (y // 2) * 3) % 6 and y % 2:
                D('n2', (x, y))
    L('n4', (86, 103), (112, 103)); L('n0', (80, 113), (112, 113))
    b.box('n2', 82, 114, 112, 127)
    for x in range(82, 112, 3):
        L('n1', (x, 114), (x, 126))
    for x in (86, 98):
        b.box('n0', x, 116, x + 8, 123); b.box('y1', x + 1, 117, x + 7, 122); L('n0', (x + 4, 117), (x + 4, 121)); L('y2', (x + 1, 121), (x + 3, 121)); L('y2', (x + 5, 121), (x + 6, 121))
    # the shed end on the right
    F('w1', (148, 112), (166, 114), (166, 127), (148, 127))
    for x in range(150, 166, 3):
        L('p0', (x, 113), (x, 126))
    L('n0', (146, 111), (167, 113))
    # the A
    F('n0', (128, 72), (156, 128), (100, 128))
    F('n4', (128, 74), (133, 85), (107, 127.5), (102, 127.5))
    F('n2', (128, 74), (154, 127.5), (149, 127.5), (127, 84))
    F('n5', (128, 74), (129, 77), (104.5, 127.5), (102, 127.5))
    F('n3', (128, 84), (148, 127.5), (108, 127.5))
    for x in range(109, 148, 3):
        L('n2', (x, max(86, 84 + abs(x - 128) * 2.2)), (x, 126))
    F('n0', (128, 88), (135, 104), (121, 104)); F('y1', (128, 90.5), (133, 103), (123, 103)); L('n0', (128, 90), (128, 103)); L('n0', (123, 98), (133, 98)); D('y2', (124, 102), (125, 102), (130, 102), (131, 102), (132, 102))
    b.box('n0', 116, 106, 141, 112); b.box('w3', 117, 107, 140, 111); L('p1', (119, 108), (125, 108)); L('p1', (128, 108), (137, 108)); L('p1', (120, 109), (136, 109))   # ANOTHER WORLD
    b.box('n0', 124, 113, 133, 128); b.box('w3', 125, 114, 132, 128); b.box('w2', 130, 114, 132, 128); b.box('w2', 126, 116, 130, 120); D('n1', (130, 122))
    for x in (113, 136):
        b.box('n0', x, 115, x + 8, 123); b.box('y1', x + 1, 116, x + 7, 122); L('n0', (x + 4, 116), (x + 4, 121)); L('y2', (x + 1, 121), (x + 6, 121))
    # the deck, the rail and the steps
    b.box('n4', 88, 127, 122, 129); b.box('n4', 135, 127, 160, 129); b.box('n1', 88, 129, 122, 130); b.box('n1', 135, 129, 160, 130)
    for x in list(range(89, 122, 3)) + list(range(136, 160, 3)):
        L('n5', (x, 122), (x, 126))
    L('n5', (88, 121), (121, 121)); L('n5', (135, 121), (159, 121))
    for i, c in enumerate(('n5', 'n4', 'n4', 'n3')):
        b.box(c, 122 - i, 128 + i, 135 + i, 129 + i)
    # the stovepipe
    b.box('n0', 144, 92, 148, 108); b.box('w2', 145, 93, 146, 108); b.box('w1', 146, 93, 147, 108); b.box('n0', 143, 90, 149, 92)


def head(b, x, y, hair, skin='q1', shade='q2', hat=None):
    """five across, five down, (x, y) under the chin"""
    b.box(skin, x - 2, y - 4, x + 2, y); b.box(shade, x + 1, y - 4, x + 2, y); b.box(hair, x - 2, y - 6, x + 3, y - 4); b.dot(hair, (x + 2, y - 4), (x + 2, y - 3))
    b.dot('n0', (x - 1, y - 3), (x, y - 3))
    if hat:
        b.box(hat, x - 2, y - 7, x + 2, y - 4); b.line(hat, (x - 4, y - 5), (x + 2, y - 5))


def body(b, x, y, shirt, legs, hair='n1', skin='q1', arms=(), hat=None):
    """somebody, thirteen pixels of them: (x, y) between the feet"""
    b.oval('g1', x + 1, y + 1, 4, 1.2)
    b.box(legs, x - 2, y - 3, x, y + 1); b.box(legs, x + 1, y - 3, x + 3, y + 1); b.dot('n0', (x - 2, y), (x - 1, y), (x + 1, y), (x + 2, y))
    b.box(shirt, x - 2, y - 7, x + 3, y - 2); b.line('n1' if shirt != 'q1' else 'q2', (x + 2, y - 7), (x + 2, y - 3))
    head(b, x, y - 7, hair, skin, hat=hat)
    for p in arms:
        b.line(skin, *p)


def folk(b):
    F, L, D = b.fill, b.line, b.dot
    # MEADOW ARCHERY: the butt, and someone at full draw
    b.oval('g1', 24, 112, 9, 2)
    L('p1', (18, 112), (21, 104)); L('p1', (30, 112), (27, 104)); b.box('n0', 16, 95, 33, 110); b.box('w3', 17, 96, 32, 109)
    for r, c in ((6, 'n0'), (5, 'h2'), (3.6, 'e2'), (2, 'y1')):
        b.oval(c, 24.5, 102.5, r, r)
    b.oval('g1', 66, 114, 6, 1.6)
    body(b, 66, 113, 'h1', 'p1', 'p0', arms=[((63, 107), (58, 106)), ((69, 107), (70, 105))])
    L('n1', (58, 99), (56, 103), (56, 109), (58, 113)); L('w3', (58, 99), (66, 106), (58, 113)); L('w3', (49, 105), (62, 106)); D('e2', (49, 105))
    # the gazebo on its point
    b.oval('g1', 196, 124, 17, 3)
    b.box('n1', 184, 111, 209, 121)
    for x in (184, 190, 196, 202, 207):
        b.box('n5', x, 110, x + 2, 123)
    b.box('w3', 184, 117, 209, 118); 
    for x in range(185, 209, 2):
        L('w3', (x, 118), (x, 121))
    b.box('n4', 183, 122, 210, 124)
    F('n0', (196.5, 97), (214, 111), (179, 111)); F('n4', (196.5, 98.5), (211, 110), (182, 110)); F('n5', (196.5, 98.5), (194, 110), (182, 110)); F('n3', (196.5, 98.5), (211, 110), (202, 110))
    L('n1', (196, 99), (194, 109)); L('n1', (197, 99), (202, 109)); b.box('n0', 195, 93, 198, 98); b.box('e2', 196, 94, 197, 97)
    # POLAR DIVE and GO FLY A KITE: the raft, one at the end of a string, one at the end of a run
    b.box('a0', 204, 158, 240, 160); F('n5', (207, 149), (237, 149), (241, 155), (203, 155))
    for x in range(208, 240, 4):
        L('n4', (x, 149), (x - 1, 154))
    b.box('w3', 203, 155, 241, 158); b.box('w1', 203, 157, 241, 158)
    L('w3', (206, 144), (206, 152)); L('w3', (209, 144), (209, 152)); L('w1', (206, 147), (209, 147))
    body(b, 231, 153, 'q1', 'e2', 'y1', arms=[((234, 147), (237, 143)), ((234, 148), (237, 144))])
    for x, y in ((196, 148), (198, 145), (193, 145), (190, 148), (200, 148), (195, 143), (199, 150), (188, 150)):       # there goes one now
        D('b6', (x, y), (x + 1, y))
    L('q1', (193, 149), (192, 143)); L('q1', (196, 149), (197, 142)); L('n0', (192, 142), (193, 142)); L('n0', (197, 141), (198, 141)); b.oval('b6', 195, 151, 7, 1.6); b.oval('b3', 195, 151.4, 4, .9)
    # the duck
    b.oval('b0', 181, 158, 8, 2.2); b.oval('y1', 181, 155.4, 7, 3); b.oval('y2', 182, 157, 6, 1.4); b.oval('y1', 175, 150.6, 2.8, 2.8); D('n0', (174, 149)); b.box('y2', 170, 150, 173, 152)
    b.box('q1', 180, 149, 184, 154); b.box('n1', 180, 147, 184, 149); D('n0', (181, 150), (183, 150)); L('q1', (184, 152), (188, 150))
    # the quiet pond: a canoe, a loon, a dock nobody's fixed
    b.box('b0', 26, 156, 58, 158); F('n0', (22, 149), (27, 152), (55, 152), (60, 149), (57, 157), (26, 157)); F('e2', (24, 151), (28, 153), (54, 153), (58, 151), (55.5, 156), (27, 156)); L('e3', (28, 153), (54, 153))
    for x, t, h in ((33, 'h1', 'n1'), (48, 'g4', 'e1')):
        b.box(t, x - 2, 146, x + 3, 153); L('n1', (x + 2, 146), (x + 2, 152)); head(b, x, 146, h)
    L('n5', (36, 144), (41, 158)); L('n5', (45, 147), (39, 143)); b.box('n5', 40, 157, 43, 160)
    b.art(64, 161, ['.nn....', 'nnnn...', '..n....', '..wnwnwn', '...wwwww'], dict(n='n0', w='w3'))
    F('n0', (76, 145), (97, 139), (99, 143), (78, 150)); F('p2', (77, 146), (97, 140), (98, 142), (78, 148.5))
    for i in range(6):
        L('n2', (79 + i * 3, 145.5 - i), (80 + i * 3, 147.6 - i))
    for x, y in ((12, 160), (17, 163), (9, 156), (83, 160), (79, 164)):
        b.oval('m3', x, y, 2.6, 1.2); D('m5', (x - 1, y - 1))
    # BACKYARD BADMINTON, on the drive
    body(b, 121, 157, 'q1', 'h2', 'n1', arms=[((124, 151), (127, 147))], hat='p3'); L('n0', (127, 147), (129, 145)); b.oval('w3', 131, 143, 2.4, 2.6); D('w1', (131, 143), (130, 142))
    L('w3', (111, 160), (111, 173)); L('w3', (146, 160), (146, 173))
    for y in range(161, 167):
        for x in range(112, 146):
            if y == 161 or (x + y) % 2 == 0:
                D('w3' if y == 161 else 'w2', (x, y))
    body(b, 137, 181, 'w3', 'h1', 'h2', arms=[((134, 175), (131, 172))]); L('n0', (131, 172), (129, 170)); b.oval('w3', 127, 168, 2.6, 2.8); D('w1', (127, 168), (126, 167))
    # SMOKE FOLLOWS YOU: the ring of stones, the red chairs
    b.oval('n0', 160, 137.5, 8.5, 3.6); b.oval('w1', 160, 137, 7.6, 3); b.oval('n1', 160, 136.6, 5.6, 2)
    for x in (152, 155, 159, 163, 167):
        D('w2', (x, 139 if 153 < x < 166 else 137))
    F('y2', (156, 137), (158, 130), (160, 133), (161, 127), (163, 132), (164, 137)); F('y1', (158, 137), (160, 132), (162, 137)); D('w3', (160, 136))
    for x, s in ((146, 1), (174, -1)):
        F('e1', (x - 4 * s, 129), (x - 1 * s, 129), (x + 1 * s, 137), (x - 3 * s, 137)); F('e2', (x - 3 * s, 129), (x - 1 * s, 129), (x + 1 * s, 136), (x - 1 * s, 136)); L('e2', (x - 1 * s, 137), (x + 4 * s, 137)); L('e1', (x - 2 * s, 141), (x - 2 * s, 138)); L('e1', (x + 4 * s, 141), (x + 4 * s, 138))
    # PENNY VS BLACK FLIES
    b.oval('g1', 150, 154.4, 7, 1.4)
    b.art(143, 144, ['n..........', 'n......n.n.', '.n.....nnn.', '.n.....nnyt', '.nnnnnnnntt', '.nnnnnnnnn.', '.nnntttnt..', '.nt.....nt.', '.t.......t.', '.n.......n.'], dict(n='n0', t='n4', y='w3'))
    D('n0', (157, 143), (159, 147), (154, 141), (156, 139), (151, 140))
    # SPF COLIN: a red chair, a very white face, and here it comes
    b.oval('g1', 107, 153.4, 9, 1.8)
    F('e1', (108, 139), (113, 139), (114, 150), (107, 150)); b.box('e2', 103, 149, 114, 151); L('e1', (103, 151), (103, 153)); L('e1', (113, 151), (113, 153)); L('e2', (109, 139), (109, 149)); L('e2', (111, 139), (111, 149))
    b.box('h1', 106, 145, 111, 150); b.box('p1', 102, 148, 108, 150); b.box('p1', 102, 150, 104, 153)
    b.box('w3', 105, 138, 110, 145); b.box('w2', 109, 139, 110, 145); b.box('n4', 105, 137, 110, 139); D('n0', (106, 140), (108, 140)); b.box('e1', 106, 142, 108, 144)
    body(b, 97, 152, 'g4', 'h1', 'n1', arms=[((100, 146), (101, 143))]); b.box('y2', 100, 139, 103, 143); D('e2', (103, 140)); D('w3', (104, 140), (104, 141))



def move(p, t):
    """what never sits still: light on the water, the stovepipe, a shuttle, somebody's feet, the kite"""
    import math
    w = 2 * math.pi * t
    p.glints(water(p.a) * 1.0, t, 34, col='#f4fcff', dim='#b4e4fc')
    # smoke: from the pipe and off the fire, leaning the way it always leans
    for x0, y0, n, lean, rise in ((146, 88, 5, 13, 26), (160, 126, 4, -9, 22)):
        for k in range(n):
            u = (k + t) / n
            x, y, r = x0 + lean * u ** 1.3 + 1.6 * math.sin(u * 9), y0 - rise * u, 1.2 + 2.6 * u
            for dy in range(-3, 4):
                for dx in range(-4, 5):
                    d = (dx / r) ** 2 + (dy / (r * .8)) ** 2
                    if d < 1 and (u < .62 or (int(x) + dx + int(y) + dy) % 2):
                        p.px(x + dx, y + dy, '#fcf4e8' if dx + dy < -r * .3 else '#ccd0d4')
    # over the net and back
    a = t * 2 if t < .5 else 2 - t * 2
    x, y = 131 - 4 * a, 141 + 25 * a - 26 * math.sin(math.pi * a)
    p.px(x, y, '#ffffff'); p.px(x + 1, y, '#ffffff'); p.px(x, y + 1, '#e83848' if t < .5 else '#fcd860')
    # flies
    for k, (cx, cy) in enumerate(((158, 142), (152, 139), (162, 146))):
        p.px(cx + 3 * math.sin(w * (1 + k % 2) + k * 2), cy + 2 * math.sin(2 * w + k), '#241820')
    # the kite, on a string that sags: up in the sky where you can see it grinning
    kx, ky, a = 225 + 3 * math.sin(w), 55 + 2 * math.sin(w + 1.2), .20 + .10 * math.sin(w + .6)
    for n in range(140):
        u = n / 139
        p.px(kx + (237 - kx) * u, ky + 4 + (139 - ky) * u + 7 * math.sin(math.pi * u), '#fcf4e0')
    q = lambda u, v: (kx + u * math.cos(a) - v * math.sin(a), ky + u * math.sin(a) + v * math.cos(a))
    for n in range(17):
        x, y = q(0, 11); x += -.5 * n + 2 * math.sin(w - n * .6) * n / 13; y += n
        p.px(x, y, '#2850a8')
        if n % 5 == 4:
            for d in (-2, -1, 1, 2):
                p.px(x + d, y + (abs(d) == 2) * (1 if d > 0 else -1), '#58a0f0')
    T, B, L, Q = (0, -11), (0, 12.5), (-9.5, -2), (9.5, -2)
    m = lambda k, *pts: p.mask([q(u * k, v * k) for u, v in pts]) > .5
    p.a[m(1.13, T, Q, B, L)] = _c('#30141c')
    for c, pts in (('#e83c30', (T, (0, -2), L)), ('#fcd860', (T, Q, (0, -2))), ('#f0a028', (L, (0, -2), B)), ('#d02c34', (Q, B, (0, -2)))):
        p.a[m(1.0, *pts)] = _c(c)
    for u in (-3, 3):
        x, y = q(u, -3)
        p.px(x, y, '#fffdf0'); p.px(x + 1, y, '#241820'); p.px(x, y + 1, '#fffdf0'); p.px(x + 1, y + 1, '#241820')
    for u in range(-3, 4):
        x, y = q(u, 3 - abs(u) * .5)
        p.px(x, y, '#fffdf0')


def _c(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
