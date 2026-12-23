"""POLAR DIVE: the raft at Twin Ponds, seven on a cold bright morning in May.

BG2   the far shore, drawn pixel by pixel, its sky carried 96 px higher for
      the camera to follow a good dive into; its reflection, the mist on it;
      the judges' bank, their log and their one blanket
BG1   the near water: half see-through (colour maths), so legs kick in it
OBJ   everything that moves. Big actors (diver, raft, judges) stream their
      frames out of RAM, unpacked there while the screen is dark; the rest
      straight out of ROM.

The diver is a body built from lit forms (class Man) and the head of whoever's
playing (tools/heads.py), a sprite of its own; the light is low on the right."""
import math
import random
import numpy as np
from PIL import Image, ImageDraw
import heads
from snes import TileSet, tile_bytes, map_bytes, pal_bytes, hexrgb, snap, out, preview, BUILD
from figure import Figure, ATHLETE, _pimg, rgba
import os

UP = 96                 # sky above the resting screen (ev_dive.s SKY_UP)
SHORE = 136             # far shore line, resting screen
WATER = 178             # the near water's edge (ev_dive.s WATER_Y)
FAR_TILES = 912         # distinct 8x8s in the backdrop
DECK = 158              # where feet stand (ev_dive.s DECK_Y)
WX = 16                 # the raft's world sits this far left of the screen's (ev_dive.s WX)


# ---------------------------------------------------------------- backdrop
def bank_y(x):
    """top of the judges' bank at screen x"""
    t = (x - 158) / 98
    if t < 0:
        return 400
    return 226 - 36 * min(1, t * 1.9) ** .8 - 2.5 * math.sin(t * 8)


# One light: low on the right, the sun just about to clear the hill. Everything is
# drawn at 1:1 in named colours (HUE), in planes: sky, far hill, the maples on the
# near one, spruces, cedars, the shore, their reflection, the judges' bank.
HUE = dict(
    s0='#1840a0', s1='#2058c0', s2='#2c78d8', s3='#4898e8', s4='#78bcf0', s5='#a8d8f8', s6='#d8f0f0', s7='#f8f0c8', s8='#f8d8a0', c0='#f8f8f8',
    h0='#98bcd0', h1='#b8d4d8', b0='#284858', b1='#4c6238', b2='#888838', b3='#c8b040', b4='#f8f0c8',
    t0='#081c30', t1='#103838', t2='#185838', t3='#387c30', t4='#78a830', t5='#c0d840', t6='#f8f490',
    g1='#4c6238', g2='#888838', g3='#c8b040', g4='#f0e070',
    w0='#381c38', w1='#704048', w2='#a86848', w3='#e0a068', w4='#f8e0b0', wm='#885048', q0='#d84038', q1='#28a8a8',
    r0='#58183c', r1='#982c38', r2='#d05038', r3='#f89058',
    m0='#88b4c4', m1='#b8d8dc', m2='#e8f4e8',
    d0='#d0ac84', d1='#c09c80', d2='#98786c', l0='#a0b0cc', l1='#6078a0', k0='#283850',
    a0='#0c2444', a1='#104454', a2='#186470', a3='#308c98', a4='#60b4c4', a5='#a0dce4', a6='#f0f4d8',
    p0='#186070', p1='#186074', p2='#186078', p3='#186474', p4='#186478', p5='#18687c',
    # the judges' blanket: wool, its four stripes in the light and in the folds, the line round it, the
    # near water as it looks right beside it
    b_0='#f8f8f0', b_1='#dce4ec', b_2='#acb8d4', b_r='#d83838', b_R='#98203c', b_y='#f0b83c', b_Y='#b87038',
    b_n='#30489c', b_k='#281838', b_w='#4094c0', b_W='#1c70a4')
NAMES = list(HUE)
IDX = {n: i + 1 for i, n in enumerate(NAMES)}
RGB = np.array([(0, 0, 0)] + [snap(hexrgb(HUE[n])) for n in NAMES], np.uint8)


BLANKCOL = 'b_0 b_1 b_2 a5 t3 t2 b_r b_R b_y b_Y b_n b_k b_w b_W w1'.split()          # its own palette, 15 of them
NEWCOL = [IDX[n] for n in NAMES if n.startswith('b_')]
WOOL = [IDX[n] for n in NAMES if n.startswith('b_') and n not in ('b_w', 'b_W')]


def ramp(names):
    return [IDX[n] for n in names.split()]


STAMPS = dict(
    # leaf masses: 0 the shade underneath .. 5 where the sun lands
    c1=""".....3344....
..23334455...
.2233344554..
122233444543.
1122233344332
.11222233332.
.0112222221..
..001112210..
....0000.....""",
    c2="""...3445...
.23344554.
1223344543
1122333432
.11222232.
..0112210.
....00....""",
    c3="""..344..
2334454
1223343
.112232
..0110.""",
    c4=""".......334445....
...22333445555...
..1223344.45554..
.112223334444543.
11122.33333444433
.111222223333332.
..0112222.222321.
....01111221110..
......00000......""",
    # cedar: flames licking upward
    f1="""....4...
...344..
..23445.
..23344.
.1223445
.1223344
11222334
1122233.
.112223.
..1122..
...00...""",
    f2="""...4..
..345.
.2344.
.23345
122334
12233.
.1122.
..11..""",
    # fir: short stiff boughs, tips down
    f3="""...33...
..23344.
.1223344
01122334
0.112.34
0..1...4""",
    f4="""...34..
..2344.
.122334
011.223
0..1..3""",
    # spruce: drooping skirts
    s1="""....4....
...344...
..23445..
.1223444.
1.12.34.4""",
    s2="""......34.......
....233445.....
..1223344455...
.112223334445..
1121.2233.34454
1..1..12...3..4""",
    s3=""".........344.........
......22334455.......
...112223334444555...
..11222233334444455..
.1112.22233.33444.55.
11.1..122...234..4455
1.....1......3....4.5""",
    s4="""............3344...........
........112233444555.......
....11122223333444445555...
..1112222233333344444445...
.111.12222.333.33444.4455..
1.11..122...33...344..4.55.
1..1...1.....3....4....4..5""")
STAMPS.update(
    # four crowns: how a conifer ends is how you know it
    # a balsam fir: a spire, boughs in steps
    top_fir="""......3.....
......3.....
......34....
.....23.....
.....2334...
....0123....
.....12344..
....1123....
...01.2234..
.....122344.
....011233..
...0111223..
..01.1223345
.0..11222344
...00112233.
..0.111223344
.0.011122334.""",
    # a white cedar: one fat flame, blown a little to the right
    top_ced=""".......4....
......34....
......344...
.....2334...
.....23445..
....12334...
....123344..
...0122345..
...01123344.
...01122345.
..001122334.
..0111223344
..0011122334
.00111222334""",
    # a hemlock: the leader always nods
    top_hem=""".......233....
......23..4...
.....123...4..
.....1234.....
....01233.....
....011234....
...0.11223.4..
..0..112233...
....01112334..
...001122.344.
..0.01112233..
....0111223344
...00111222334""",
    # an old spruce that lost its top to the ice, and grew another
    top_old=""".....3......4...
.....3.....34...
....123....23...
.....124..1234..
...0.12344.123..
....011233.1234.
...0.1122.12334.
..0..111223334..
....0011122234..
...0.01112233344
..0..00111223.44
.....0011122233.
....000111222344""",
    # on the hill across the way: five clumps, none like another
    k1="""......2233.......
...12222333......
..1111222.2333...
.111.11112222233.
11.....11.111122.
""",
    k2="""....223....
..1122233..
.111122233.
..1.111122.""",
    k3=""".........2233.......
....223..12223......
..11222331122233....
.1111222231112223...
11.11111222.111222..
....11...111...11...""",
    k4="""..223..
1122233
.11122.""",
    k5="""....2233.....223..
..1122233..1122233
.111112222.11.1122
11..11.111....11..""")
STAMPS = {k: v.strip('\n').split('\n') for k, v in STAMPS.items()}


class Scene:
    def __init__(self, w, h):
        self.a = np.zeros((h, w), np.uint8)
        self.h, self.w = h, w

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x] = IDX[c] if isinstance(c, str) else c

    def hline(self, x0, x1, y, c):
        if 0 <= y < self.h and x1 > max(0, x0):
            self.a[y, max(0, x0):x1] = IDX[c] if isinstance(c, str) else c

    def stamp(self, name, x, y, rmp, mind=0):
        """top left at x, y; digits index the ramp"""
        for yy, r in enumerate(STAMPS[name]):
            for xx, ch in enumerate(r):
                if ch != '.':
                    self.px(x + xx, y + yy, rmp[max(mind, int(ch))])

    def poly(self, pts, c):
        im = Image.new('1', (self.w, self.h))
        ImageDraw.Draw(im).polygon([(round(x), round(y)) for x, y in pts], fill=1)
        self.a[np.asarray(im)] = IDX[c] if isinstance(c, str) else c


def declutter(a, least=3, keep=()):
    """clusters, never confetti: any same-colour patch (8-connected) under
    `least` pixels joins its commonest neighbour"""
    h, w = a.shape
    seen = np.zeros_like(a, bool)
    for y in range(h):
        for x in range(w):
            if seen[y, x]:
                continue
            v = a[y, x]
            st, comp = [(y, x)], []
            seen[y, x] = True
            while st:
                cy, cx = st.pop()
                comp.append((cy, cx))
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w and not seen[ny, nx] and a[ny, nx] == v:
                            seen[ny, nx] = True
                            st.append((ny, nx))
            if len(comp) < least and v not in keep:
                cnt = {}
                for cy, cx in comp:
                    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w and a[ny, nx] != v:
                            cnt[a[ny, nx]] = cnt.get(a[ny, nx], 0) + 1
                if cnt:
                    m = max(cnt, key=cnt.get)
                    for cy, cx in comp:
                        a[cy, cx] = m
    return a


GLOW = (222, 74)        # where the sun is about to clear the hill (resting screen)


def tones(sc, m, f, cuts, cols):
    """a field cut into flat tones; crumbs under 3 px wide are swallowed"""
    k = np.digitize(f, cuts)
    for _ in range(2):
        p = np.pad(k, 1, 'edge')
        same = sum((p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx] == k).astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) - 1
        k = np.where(same < 3, p[1:-1, :-2], k)
    for i, c in enumerate(cols):
        if c:
            sc.a[m & (k == i)] = IDX[c]


def wander(sc, seed, *waves):
    q = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:sc.h, 0:sc.w]
    n = np.zeros((sc.h, sc.w))
    for fx, fy, a in waves:
        p = q.uniform(0, 6.28, 4)
        n += a * np.sin(xx * fx + p[0] + 1.6 * np.sin(yy * fy * 1.7 + p[1])) * np.cos(yy * fy + p[2] + 1.3 * np.sin(xx * fx * .7 + p[3]))
    return n


def sky(sc, sh):
    """deep and cold overhead, the last of the dawn low on the right"""
    yy, xx = np.mgrid[0:sc.h, 0:sc.w]
    gx, gy = GLOW[0], GLOW[1] + UP
    d = np.hypot((xx - gx) * .50, (yy - gy) * .95)
    f = np.minimum(yy * .50, 200) + np.maximum(0, 74 - d) * .86 + 1.2 * np.sin(xx * .045 + yy * .02)
    tones(sc, yy < sh, f, (24, 48, 70, 90, 106, 124, 142, 158), 's0 s1 s2 s3 s4 s5 s6 s7 s8'.split())


def cirrus(sc, x, y, ln, w, tilt, seed, up=2):
    """mares' tails: one combed-out feather, fine strands across its length"""
    yy, xx = np.mgrid[0:sc.h, 0:sc.w]
    c, s = math.cos(tilt), math.sin(tilt)
    u = ((xx - x) * c + (yy - y) * s) / ln
    v = (-(xx - x) * s + (yy - y) * c) / w
    v = v + .35 * np.sin(u * 5 + seed)
    grain = .5 + .5 * np.sin((yy * 1.15 - xx * .20) * 1.35 + 2.2 * np.sin(xx * .05 + seed) + seed * 1.7)
    env = np.exp(-v * v * 2.2) * np.clip(np.sin(np.clip(u + .5, 0, 1) * math.pi), 0, 1) ** .7
    f = env * (.45 + .75 * grain) * (.75 + .4 * np.sin(u * 9 + seed * 2))
    lum = 's0 s1 s2 s3 s4 s5 s6 c0'.split()
    at = {IDX[n]: i for i, n in enumerate(lum)}
    lift = np.digitize(f, (.30, .50, .74))
    k = lift.copy()
    p = np.pad(k, 1, 'edge')
    same = sum((p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx] == k).astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) - 1
    k = np.where(same < 3, p[1:-1, :-2], k)
    for j, i in zip(*np.nonzero(k)):
        if sc.a[j, i] in at:
            sc.a[j, i] = IDX[lum[min(7, at[sc.a[j, i]] + int(k[j, i]) * (1 if k[j, i] < 3 else 1) + (1 if k[j, i] == 3 else 0))]]


def ridge(sc, top, bottom, c, seed, crowns):
    rnd = random.Random(seed)
    x = -3
    while x < 256:
        w = rnd.choice(crowns)
        up = 0 if rnd.random() < .3 else 1 if w < 6 else 2
        y = int(round(top(min(255, max(0, x + w / 2)))))
        for i in range(w):
            e = min(i, w - 1 - i)
            for yy in range(y - min(up, (e + 1) // 2 + (e > 2)), bottom):
                sc.px(x + i, yy, c)
        x += w


CROWN = [""".223..
122334
112233
.11122
..11..""", """..234...
.1223344
11122334
.1112223
...111..""", """..34.
12234
11223
.112."""]
CROWN = [c.split('\n') for c in CROWN]


def budding(sc, top, sh):
    """the maples on the hill across the way, a week before the leaves: rows of
    small round heads, copper and gold where the low sun gets at them"""
    rnd = random.Random(41)
    rows = []
    for x0 in range(96, 262, 5):
        t = top(min(255, x0))
        y = t
        k = 0
        while y < sh - 14:
            rows.append((y + rnd.uniform(-1.4, 1.4), x0 + rnd.uniform(-2, 2) + (k % 2) * 2.5, k))
            y += 4.6 + k * .25
            k += 1
    R = [ramp('b0 b0 b1 b2 b3'), ramp('b0 b1 b2 b3 b4'), ramp('b0 b0 b1 b1 b2'), ramp('b0 t2 g1 g2 g3')]
    for y, x, k in sorted(rows):
        lit = (x - 96) / 160 + rnd.uniform(-.3, .3) - k * .10
        r = R[1] if lit > .42 else R[0] if lit > .02 else R[2]
        if rnd.random() < .14:
            r = R[3]
        for yy, row in enumerate(rnd.choice(CROWN)):
            for xx, ch in enumerate(row):
                if ch != '.':
                    sc.px(int(x) + xx - 3, int(y) + yy, r[int(ch)])
    for x, h in ((140, 9), (166, 11), (214, 10), (240, 12), (190, 8)):     # spruces among them, dark
        y = int(top(x)) + 6
        for k in range(h + 5):
            hw = k * .30 + (k % 3 == 0) * .8
            sc.hline(round(x - hw), round(x + hw) + 1, y - h + k, 't1' if k % 3 else 'b0')


def cedar(sc, x, base, h, w, rmp, seed):
    """the pond's own tree: a white cedar, one fat upright flame. Sprays drawn by
    hand (f1, f2) climb it, shaded side first"""
    rnd = random.Random(seed)
    y = base - 5
    lean = rnd.uniform(-.04, .04)
    while y > base - h + 7:
        t = (base - y) / h
        half = w / 2 * (min(1, .72 + t * 1.6) if t < .2 else (1 - ((t - .2) / .8) ** 2.1)) + .8
        cx = x + lean * (base - y) + rnd.uniform(-.6, .6)
        n = max(1, round(half * 2 / 4.4))
        for i in range(n):
            u = 0 if n == 1 else (i / (n - 1)) * 2 - 1
            nm = 'f1' if rnd.random() < .55 else 'f2'
            sw = len(STAMPS[nm][0])
            r = [rmp[0], rmp[0], rmp[1], rmp[1], rmp[2], rmp[2]] if u < -.4 else rmp if u > .25 else [rmp[0], rmp[1], rmp[1], rmp[2], rmp[3], rmp[4]]
            sc.stamp(nm, int(round(cx + u * max(0, half - 3) - sw / 2)), int(y - 5 + abs(u) * 2 + rnd.randrange(-1, 2)), r)
        y -= 4
    sc.stamp('top_ced', int(round(x + lean * h - 6)), base - h, rmp)


def spire(sc, x, base, h, w, rmp, seed):
    """a black spruce: skirt over skirt, each drooping at its tips and caught by
    the sun along the right-hand shoulder only"""
    rnd = random.Random(seed)
    y1 = base - h
    for k in range(-3, 3):
        sc.px(x, y1 + k, rmp[1 if k < 0 else 2])
    y = y1 + 1
    n = 0
    while y < base:
        t = (y - y1) / h
        r = max(1.2, w / 2 * t ** .78)
        step = 3 + (t > .3) + (t > .7)
        rl, rr = r * rnd.uniform(.78, 1.1), r * rnd.uniform(.78, 1.1)
        lit = rnd.random() < .72
        for u in range(-round(rl), round(rr) + 1):
            a = abs(u) / max(1, rl if u < 0 else rr)
            top = y + round(a * a * step * .9)
            deep = round((step + 1.5) * (1 - a * .55)) + (1 if (u * 7 + n * 3) % 4 == 0 else 0)
            for k in range(deep):
                v = rmp[0]
                if u >= 0 and k < deep - 1:
                    v = rmp[1]
                    if lit and .25 < a and k <= 1:
                        v = rmp[3] if a > .55 and k == 0 else rmp[2]
                elif u < 0 and k == 0 and a < .6:
                    v = rmp[1]
                sc.px(x + u, top + k, v)
        y += step
        n += 1


def birch(sc, x, base, h, seed):
    """white stems and a haze of new leaf"""
    rnd = random.Random(seed)
    for k in range(h):
        xx = x + round(1.5 * math.sin(k / h * 2 + seed))
        sc.px(xx, base - k, 'm2' if k % 5 else 'w0')
        if k < h * .6:
            sc.px(xx - 1, base - k, 'm0' if k % 5 else 'w0')
    for i in range(13):
        a, r = rnd.uniform(0, 6.28), rnd.uniform(.2, 1)
        bx, by = x + 1 + math.cos(a) * 8 * r, base - h * .80 + math.sin(a) * h * .30 * r
        sc.stamp('c3', int(bx) - 3, int(by) - 2, ramp('g1 g1 g2 g3 g4 t6') if math.cos(a) > -.2 else ramp('t2 g1 g1 g2 g3 g3'))


CH3 = 'r3', 'r2'               # the third chair, in colours the rail in front of it has


def gazebo(sc, x, base):
    """on its knoll at the left: hipped roof in worn red shingles, pale turned
    balusters, somebody's bright chairs left out all winter"""
    H, L = sc.hline, sc.px
    eave, top = base - 29, base - 53
    for y in range(eave, base - 3):                          # the shade inside
        H(x + 8, x + 57, y, 't0')
    for y in range(base - 25, base - 13):                    # and the wood beyond, seen through it
        H(x + 14, x + 52, y, 't1' if y < base - 21 else 't2')
    for xx, yy, w in ((15, 19, 6), (22, 17, 8), (33, 20, 7), (43, 18, 8), (30, 15, 5), (17, 15, 4), (40, 14, 8)):
        H(x + xx, x + xx + w, base - yy, 't3'); H(x + xx + 2, x + xx + w + 1, base - yy + 1, 't4')
    # chairs: a lime one, a red one, a teal one
    for cx, c, d_ in ((17, 't5', 't4'), (30, 'r2', 'r1'), (43, CH3[0], CH3[1])):
        for k, (l, r) in enumerate(((1, 5), (0, 6), (0, 6), (0, 6), (0, 6), (0, 6), (-1, 7))):
            H(x + cx + l, x + cx + r, base - 19 + k, c)
        for xx in (1, 3):
            for k in range(1, 6):
                L(x + cx + xx, base - 19 + k, d_)
    # roof: a hip, the near slope and the sunny one round the corner. Shingles in courses
    rnd = random.Random(77)
    n = eave - top
    for i in range(n):
        y = top + i
        l, r = x + 32 - 2 - round(i * 32 / n), x + 32 + 3 + round(i * 32 / n)
        hip = x + 34 + round(i * 14 / n)
        for xx in range(l, r):
            sun = xx >= hip
            course = i % 4
            c = ('r3' if course == 0 else 'r2') if sun else ('r2' if course == 0 else 'r1')
            if course == 3:
                c = 'r1' if sun else 'r0'
            L(xx, y, c)
        if i % 4 != 3:                                       # joints, staggered
            off = (i // 4) * 3
            for xx in range(l + 2 + off % 5, r - 1, 7):
                L(xx + (i % 4 == 2), y, 'r1' if xx >= hip else 'r0')
        L(hip, y, 'r3'); L(hip - 1, y, 'r2')
        L(l, y, 'r0'); L(r - 1, y, 'w4' if i % 4 == 0 else 'r3')
    for k in range(7):                                       # moss, and a few courses the sun has bleached
        i = rnd.choice((8, 12, 16, 20))
        a = rnd.uniform(.25, .9)
        xx = int(x + 34 + i * 14 / n + a * i * 16 / n)
        H(xx, xx + 3, top + i, 'w4')
    H(x + 29, x + 36, top - 1, 'r1'); H(x + 30, x + 35, top - 2, 'w3'); H(x + 31, x + 34, top - 3, 'wm')
    H(x - 1, x + 67, eave, 'w4'); H(x - 1, x + 30, eave, 'w3'); H(x, x + 66, eave + 1, 'wm'); H(x + 2, x + 64, eave + 2, 'r0')
    for px_ in (8, 23, 40, 55):                              # posts, lit down the right
        for y in range(eave + 3, base - 2):
            L(x + px_, y, 'wm'); L(x + px_ + 1, y, 'wm'); L(x + px_ + 2, y, 'w3')
        for s in (-1, 1):                                    # knee braces
            for k in range(3):
                L(x + px_ + 1 + s * (4 - k), eave + 3 + k, 'wm')
    # the rail: two bars and a picket fence of pale spindles
    H(x + 8, x + 58, base - 13, 'w4'); H(x + 8, x + 58, base - 12, 'wm')
    for xx in range(12, 55, 3):
        if xx not in (24, 41, 42):
            for y in range(base - 11, base - 5):
                L(x + xx, y, 'w4')
                L(x + xx + 1, y, 'wm')
    H(x + 8, x + 58, base - 5, 'w3')
    H(x + 5, x + 62, base - 4, 'w4'); H(x + 5, x + 62, base - 3, 'wm'); H(x + 5, x + 62, base - 2, 'r0')
    for px_ in (8, 30, 54):                                  # it stands on short legs over the grass
        for y in (base - 1, base):
            H(x + px_, x + px_ + 3, y, 'wm')


def lip_at(x):
    """height of the far bank over the water: a knoll for the gazebo, then low"""
    k = 7.5 / (1 + math.exp((x - 78) / 6))
    return 4 + k + 1.4 * math.sin(x * .05 + 1) + .9 * math.sin(x * .13)


def shore(sc, y0):
    """grass with the sun on it, cut away underneath; last year's reeds; dogwood"""
    rnd = random.Random(11)
    for x in range(256):
        t = int(round(lip_at(x)))
        cut = 1 + (rnd.random() < .5)
        for k in range(t):
            c = 't5' if k == t - 1 else 't4' if k >= t - 3 else 't3'
            if k < 2:
                c = 'r0' if k == 0 else 'wm' if (x // 5) % 3 else 't2'
            sc.px(x, y0 - 1 - k, c)
    x = 3
    while x < 254:
        for i in range(rnd.randrange(2, 5)):
            t = int(round(lip_at(min(255, x)))); hh = rnd.choice((2, 3, 4))
            for k in range(hh):
                sc.px(x + (k == hh - 1), y0 - t - k, 't5' if k else 't4')
            x += 2
        x += rnd.randrange(8, 24)
    def dogwood(cx, w, h, sd):
        r = random.Random(sd)
        for i in range(w):
            x = cx - w // 2 + i
            hh = h * (1 - abs(i - w / 2) / (w / 2) * .6) * r.uniform(.6, 1.1)
            ln = r.uniform(-.35, .35)
            for k in range(int(hh)):
                sc.px(round(x + ln * k), y0 - 2 - k, 'r0' if k < 2 else 'r1' if (i % 3) else 'r2')
            if i % 3 == 0:
                sc.px(round(x + ln * hh), y0 - 2 - int(hh), 'g3')
    def reeds(cx, w, h, sd):
        r = random.Random(sd)
        for i in range(w):
            hh = h * r.uniform(.6, 1.1); ln = r.uniform(-.2, .3)
            for k in range(int(hh)):
                sc.px(round(cx + i * 1.5 + ln * k), y0 + 1 - k, 'wm' if k < hh * .5 else 'w3' if k < hh - 2 else 'w4')
    for a in ((84, 15, 11, 1), (150, 17, 10, 2), (205, 13, 9, 3), (243, 13, 11, 4)):
        dogwood(*a)
    for a in ((72, 5, 10, 5), (118, 7, 11, 6), (172, 5, 9, 7), (224, 7, 10, 8)):
        reeds(*a)
    for x, w in ((103, 7), (111, 4), (188, 8)):
        sc.hline(x + 1, x + w - 1, y0 - 3, 'w4'); sc.hline(x, x + w, y0 - 2, 'w3'); sc.hline(x, x + w, y0 - 1, 'wm')


def dash(row, x, ln, ph, first, only=None):
    """one glint, ln long, in the six cycling colours: they light in turn from
    the middle outward and go out the same way, so it opens, breaks and leaves"""
    for k in range(ln):
        u = abs(k + .5 - ln / 2) / (ln / 2)
        if 0 <= x + k < 256 and (only is None or row[x + k] in only):
            row[x + k] = first + (int(u * 3.99) + ph) % 6


def far_water(sc, sh, h):
    """still water at seven in the morning: the trees hang in it upside down,
    combed sideways; beyond their tips it holds the sky"""
    lum = RGB.astype(float) @ np.array([.28, .57, .15])
    src = lum[sc.a]
    rnd = random.Random(8)
    wr = ramp('a0 a1 a2 a3 a4 a5')
    ph = 0.
    for i in range(h):
        sy = sh - 3 - i * (1.60 + i * .004)
        sy = int(max(0, sy))
        band = src[max(0, sy - 1):sy + 2].mean(0)
        amp = .6 + i * .085
        ph += 1.1 - i * .006
        off = amp * math.sin(ph) + rnd.uniform(-.5, .5) * amp
        l = band[np.clip((np.arange(256) + round(off)), 0, 255)]
        kw = 2 + i // 8
        l = np.convolve(np.pad(l, kw, 'edge'), np.ones(2 * kw + 1) / (2 * kw + 1), 'valid')
        l = l + 7 * math.sin(ph * 1.7) - 10 - i * .10
        v = np.digitize(l, (42, 66, 98, 146, 190))
        # runs, never crumbs
        out_, x = v.copy(), 0
        least = 4 + i // 7
        while x < 256:
            e = x
            while e < 256 and v[e] == v[x]:
                e += 1
            if e - x < least and x:
                out_[x:e] = out_[x - 1]
            x = e
        for x in range(256):
            sc.a[sh + i, x] = wr[out_[x]]
    # wind: strokes one tone up or down, longer towards us
    for i in range(5, h, 2):
        x = rnd.randrange(-30, 20)
        while x < 256:
            ln = rnd.randrange(7, 14) + i // 4
            y = sh + i
            mid = min(255, max(0, x + ln // 2))
            c = sc.a[y, mid]
            if c in wr:
                k = wr.index(c)
                k2 = min(5, k + 1) if rnd.random() < .62 else max(0, k - 1)
                for xx in range(max(0, x), min(256, x + ln)):
                    if sc.a[y, xx] == c:
                        sc.a[y, xx] = wr[k2]
            x += ln + rnd.randrange(14, 46)
    # light: dashes that open from the middle, split and go (palette cycling: see dash)
    for i in range(6, h, 3):
        x = rnd.randrange(-24, 24)
        while x < 256:
            ln = rnd.randrange(9, 15) + i // 5
            y = sh + i + rnd.randrange(2)
            if y < sc.h:
                dash(sc.a[y], x, ln, rnd.randrange(6), IDX['p0'], only=(IDX['a2'],))
            x += ln + rnd.randrange(8, 40)
    for x in range(256):
        sc.px(x, sh, 'a0')


def mist(sc, sh):
    """its breath: three flat sheets lying on the far water, and one rag further out"""
    n = wander(sc, 12, (.045, .35, 1.0), (.11, .7, .6))
    yy, xx = np.mgrid[0:sc.h, 0:sc.w]
    y = yy - sh
    for y0, y1, c, k in ((-4, 8, 'm0', .52), (-1, 7, 'm1', .92)):
        t = 1 - np.abs((y - (y0 + y1) / 2) / ((y1 - y0) / 2))
        m = (t > 0) & (t + n * .55 > k + .25) & (y >= 0)
        sc.a[m] = IDX[c]
    for x0, x1, yy_, h in ((96, 168, 14, 1.5), (176, 256, 19, 1.8), (-20, 50, 17, 1.6), (120, 196, 27, 1.2)):
        u = np.clip((xx - x0) / (x1 - x0), 0, 1)
        w = np.abs(y + .5 - yy_ - .8 * np.sin(xx * .13 + yy_)) < h * np.sin(u * np.pi) ** .7
        sc.a[w & (u > 0) & (u < 1)] = IDX['m0']
        sc.a[w & (u > .28) & (u < .74) & (y < yy_)] = IDX['m1']


def bank(sc, oy):
    """the judges' bank: nearest plane, so biggest shapes and strongest darks;
    long wet grass with the sun coming through it from the right"""
    rnd = random.Random(2)
    g = ramp('t0 t1 t2 t3 t4 t5')
    for x in range(156, 256):
        t = bank_y(x)
        if t >= 224:
            continue
        for y in range(int(t), 224):
            k = y - t
            sc.px(x, y + oy, g[4] if k < 8 else g[3] if k < 20 else g[2])
    TUFT = [""".....4...
..4..5.4.
..5.45.5.
4.54455.5
45.445545
.44334433""", """...5....5..
.5.5..5.5..
.45.4.54.5.
..4544455.4
5.34444344.
.3333.3333.""", """....4......4....
.4..5..4..45..4.
.45.45.54.5..45.
..44.44454445.4.
3.344344434434.3
.333233323333233"""]
    TUFT = [t.split('\n') for t in TUFT]
    rows = []
    for y in range(190, 226, 7):
        x = 150 + rnd.randrange(8)
        while x < 256:
            if y > bank_y(min(255, max(159, x + 5))) + 1:
                rows.append((y, x))
            x += rnd.randrange(11, 19)
    for y, x in sorted(rows):
        k = y - bank_y(min(255, x + 4))
        st = TUFT[2] if k > 20 else TUFT[rnd.randrange(2)]
        sh_ = 0 if k < 10 else 1 if k < 22 else 2
        for yy, r in enumerate(st):
            for xx, ch in enumerate(r):
                if ch != '.':
                    sc.px(x + xx, y + yy - 5 + oy, g[max(0, int(ch) - sh_)])
    x = 162
    while x < 256:
        t = int(bank_y(x))
        if t < 222:
            hh = rnd.choice((2, 3, 4, 3))
            for k in range(hh):
                sc.px(x + (k > 1), t - k + oy, 't5' if k else 't4')
        x += rnd.choice((2, 2, 3, 5))
    for x in range(156, 208):                            # cut away underneath, roots hanging out of it
        t = bank_y(x)
        if t < 224:
            for k, c in ((0, 'w2'), (1, 'w1'), (2, 'w0'), (3, 't0')):
                sc.px(x - 3, int(t) + k + 1 + oy, c)
            if x % 7 == 3:
                sc.px(x - 4, int(t) + 4 + oy, 'w1'); sc.px(x - 4, int(t) + 5 + oy, 'w0')
    for x, top_, lean, c, e in ((255, 158, 3, 't2', 't4'), (252, 163, 5, 't1', 't3'), (253, 171, 1, 't3', 't5'), (255, 176, 0, 't3', 't5')):
        for y in range(top_, 194):
            u = (y - top_) / (194 - top_)
            xx = round(x - lean * (1 - u) ** 2)
            sc.px(xx, y + oy, c)
            if u > .18:
                sc.px(xx + 1, y + oy, e)
    for x, y in ((252, 156),):
        for k in range(7):
            sc.hline(x, x + 2, y + k + oy, 'w1'); sc.px(x + 1, y + k + oy, 'w2')
    for x, y in ((172, 221), (252, 219), (244, 221)):
        for dx, dy, c in ((0, 0, 't6'), (1, 0, 't6'), (0, 1, 'w3'), (1, 1, 'w3'), (-1, 0, 'w4'), (2, 1, 'w3'), (0, -1, 't6')):
            sc.px(x + dx, y + dy + oy, c)


BLANKET = (160, 172, 256, 220)          # what of the screen the blanket may touch


def jury_bg(sc, oy, who=True):
    """one log, one blanket, three judges in it. who: with everybody's shoulders
    under it; without, it's all the goose's"""
    yy, xx = np.mgrid[0:sc.h, 0:sc.w].astype(float)
    y, x = yy + .5 - oy, xx + .5
    put = lambda m, c: sc.a.__setitem__(m, IDX[c])
    # the log
    put((x > 166) & (x < 248) & (y > 207) & (y < 216), 'b_k')
    put((x > 167) & (x < 247) & (y > 208) & (y < 211), 'b_Y')
    put((x > 167) & (x < 247) & (y > 210.5) & (y < 215), 'w1')
    put((x > 170) & (x < 246) & (y > 211) & (y < 212.5) & (np.sin(x * .31) > .2), 'b_Y')
    put((((x - 167.5) / 3.6) ** 2 + ((y - 211.5) / 4.6) ** 2) < 1, 'b_k')
    put((((x - 167.5) / 2.7) ** 2 + ((y - 211.5) / 3.7) ** 2) < 1, 'b_Y')
    put((((x - 167.5) / 1.4) ** 2 + ((y - 211.5) / 2.0) ** 2) < 1, 'w1')
    # its shade on the grass
    put((x > 158) & (x < 250) & (y > 216) & (y < 218.5) & (np.sin(x * 1.1) > -.7), 't2')
    # who's in there: a soft union of shoulders
    if who:
        lumps = ((182, 199, 16.5, 21), (190, 204, 13, 19), (207, 204, 14, 20), (229, 205, 15.5, 21), (218, 208, 14, 17), (238, 209, 10, 14))
        x0, x1 = 168, 247
    else:
        lumps = ((229, 205, 15.5, 21), (217, 210, 15, 14), (202, 214, 17, 9), (189, 215, 13, 7), (238, 209, 10, 14))
        x0, x1 = 178, 248
    h = np.zeros_like(x)
    for cx, cy, rx, ry in lumps:
        v = np.maximum(0, 1.0 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2)
        h = np.maximum(h, 0) + 0
        h = np.log(np.exp(6 * h) + np.exp(6 * np.sqrt(v)) - 1) / 6
    # folds hang from between the shoulders, (x at the top, y, x at the hem, how wide there); it dips to the ground at each
    # (and here and there a short crease, that hardly shows in the hem)
    folds = ((172.5, 196, 171, 1.3), (184, 201, 181.5, 1.2), (196.5, 189, 197, 3.2), (210, 203, 208.5, 1.1), (217, 190, 218, 3.0), (227.5, 200, 226, 1.3), (239, 193, 241, 2.4)) if who \
        else ((190, 204, 188, 1.4), (203, 202, 200.5, 2.2), (217, 199, 214, 2.6), (227.5, 200, 226, 1.3), (239, 193, 241, 2.4))
    hem = np.full_like(x, 211.2)
    for cx, rx, up in ((187, 12, 2.7), (206, 9, 2.0), (231, 13, 3.0)):       # and is held up a little between them
        hem -= up * np.maximum(0, 1 - ((x - cx) / rx) ** 2)
    for fx, fy, bx, w in folds:
        hem += (.1 + .5 * w) * np.exp(-((x - bx) / (2.2 + .8 * w)) ** 2)
    hem = np.floor(hem + .5)
    body = ((h > .10) | ((y > 200) & (x > x0 + 4) & (x < x1 - 4))) & (y < hem) & (x > x0) & (x < x1)
    gy, gx = np.gradient(np.sqrt(np.maximum(h, 0)) * 13)
    lit = (gx * -.62 + gy * .78) / np.sqrt(1 + gx * gx + gy * gy)
    # flat tones: the sun's low on the right, so every shoulder is turned from it on its left
    tones(sc, body, lit, (-.40, .20), ('b_2', 'b_1', 'b_0'))
    # the stripes, one of each, following the hem
    up_ = hem - np.floor(y)
    top = np.full(sc.w, 999.)
    for c in range(sc.w):
        r = np.flatnonzero(body[:, c])
        if len(r):
            top[c] = r[0] - oy
    dark = dict(b_0='b_2', b_1='b_2', b_2='b_2')
    for lo, c, d_ in ((3, 'b_n', 'b_k'), (7, 'b_y', 'b_Y'), (11, 'b_r', 'b_R'), (15, 't3', 't2')):
        q = body & (up_ >= lo) & (up_ < lo + 3) & (y > top[xx.astype(int)] + 2)
        put(q, c)
        dark[c] = d_
    # and down each fold everything on it goes into the shade; on its far lip the wool catches the light
    look = {IDX[k_]: IDX[v] for k_, v in dark.items()}
    for fx, fy, bx, w in folds:
        k = np.clip((y - fy) / (211 - fy), 0, 1)
        mid = fx + (bx - fx) * k
        half = .55 + (w / 2 - .55) * k
        q = body & (y > fy) & (np.abs(x - mid) < half)
        was = sc.a.copy()
        for k_, v in look.items():
            sc.a[q & (was == k_)] = v
        q = body & (y > fy + 3) & (x - mid >= half) & (x - mid < half + 1) & np.isin(sc.a, [IDX['b_1'], IDX['b_2']])
        put(q, 'b_0')
    edge = body & ~(np.roll(body, 1, 0) & np.roll(body, -1, 0) & np.roll(body, 1, 1) & np.roll(body, -1, 1))
    put(edge, 'b_k')
    e2 = edge & (np.roll(body, -1, 0)) & ~np.roll(body, 1, 0) & (gx < .4)          # the sun gets round its right-hand sides
    put(e2 & (x > 170), 'b_Y')
    # feet
    def art(x0, y0, rows, key):
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch in key:
                    sc.px(x0 + i, y0 + j + oy, key[ch])
    BOOT = [".OrrRO.", ".OrrRO.", ".OrrRRO", "OrrrRRR", "OOOOOOO"]
    PAW = ["OttttO.", "OttTTTO", "OTOTOTO", ".OOOOO."]
    WEB = ["..OO...", "..OO...", ".OOgO..", "OgOgOgO", "OO.O.OO"]
    if who:
        for x0 in (177, 187):
            art(x0, 211, BOOT, dict(O='b_k', r='b_R', R='b_r'))
        for x0 in (201, 210):
            art(x0, 212, PAW, dict(O='b_k', t='w1', T='b_Y'))
    for x0 in (225, 235):
        art(x0, 211, WEB, dict(O='b_k', g='b_2'))


def scenery():
    sc = Scene(256, UP + 224)
    sh = UP + SHORE
    sky(sc, sh)
    for a in ((60, 26, 130, 11, .16, 1), (204, 60, 110, 8, .10, 2), (40, 141, 110, 8, .12, 3), (176, 150, 120, 6, .06, 4), (-6, 62, 90, 7, .2, 5)):
        cirrus(sc, *a)
    far = lambda x: sh - 40 - 22 * math.sin(min(1, max(0, (x - 30) / 210)) * 1.7) - 2 * math.sin(x * .06) - 1.4 * math.sin(x * .023 + 1)
    near = lambda x: sh - 30 - 34 * min(1, max(0, (x - 104) / 150)) ** .85 - 2.5 * math.sin(x * .05 + 2)
    ridge(sc, far, sh - 14, 'h0', 5, (4, 5, 7, 7, 9, 12))
    ridge(sc, near, sh, 'b0', 6, (3, 4, 5, 6, 8))
    budding(sc, near, sh)
    dark = ramp('t0 t0 t1 t1 t2 t2')
    spr = ramp('t0 t1 t2 t3')
    gold = ramp('t0 t1 g1 g2 g3 g4')
    green = ramp('t0 t1 t2 t3 t4 t5')
    cool = ramp('t0 t0 t1 t2 t3 t4')
    # the back row: spikes
    for x, h, w, s in ((-3, 60, 26, 1), (12, 73, 30, 2), (33, 62, 26, 3), (53, 77, 31, 4), (71, 58, 25, 5), (87, 68, 28, 6), (103, 54, 24, 7), (120, 47, 21, 8), (137, 40, 19, 9),
                       (177, 62, 27, 10), (212, 42, 18, 12), (238, 47, 20, 11), (253, 54, 23, 13)):
        spire(sc, x, sh - 3, h, w, spr, s)
    # and the cedars in front, shoulder to shoulder, the sun coming round their right-hand sides
    for x, h, w, r, s in ((0, 44, 24, green, 21), (80, 50, 24, green, 22), (111, 38, 20, cool, 24), (96, 44, 23, gold, 23), (143, 35, 19, cool, 26), (125, 43, 22, gold, 25), (156, 40, 21, green, 27),
                          (194, 36, 20, cool, 29), (206, 41, 22, gold, 30), (222, 34, 19, green, 31), (236, 39, 21, gold, 32), (254, 41, 22, green, 34)):
        cedar(sc, x, sh - 3, h, w, r, s)
    shore(sc, sh)
    gazebo(sc, 7, sh - 9)
    declutter(sc.a[:sh], 3, keep=ramp('t6 r3 w4 m2'))
    far_water(sc, sh, 224 - SHORE)
    mist(sc, sh)
    bank(sc, UP)
    return sc


# near water: 0 clear, 1-2 foam, 3 crest, 4 body, 5-6 deeper, 7-12 cycling glints
WATERPAL = ['#000000', '#f8f8f8', '#b0f0f8', '#58d0f0', '#1870c0', '#0848a0', '#082878'] + ['#1870c0'] * 6
FARPAL = 'a0 a1 a2 a3 a4 a5 a6 b_w p0 p1 p2 p3 p4 p5 b_W'.split()


SWAY = 3                # the near water sits this far left of its map, give or take 2 (dive_draw.inc rip_near)


def beside(sc, dry):
    """the near water can't be cut out to fit the blanket: it sways, a pixel each way. So there's none for a pixel either
    side, and what always shows next to it is painted as it would look through it"""
    y = np.arange(sc.h)[:, None] - UP
    r = np.zeros_like(dry)
    for d in range(-1, 2):
        r |= np.roll(dry, d, 1)
    r &= (y >= WATER) & ~sc.solid & (y < np.array([bank_y(x) - 1 for x in range(sc.w)])[None])
    look = np.full(len(RGB), IDX['b_W'], np.uint8)
    look[IDX['a5']], look[IDX['a6']], look[IDX['a4']] = IDX['a4'], IDX['a5'], IDX['b_w']
    sc.a[r] = look[sc.a][r]


def near_water(dry):
    """BG1: index image 256x512 (map rows for a 32x64 map). Wraps sideways."""
    a = np.zeros((512, 256), np.uint8)
    rnd = random.Random(9)
    edge = [WATER + round(1.2 * math.sin(x * math.tau / 64) + .9 * math.sin(x * math.tau / 128 + 1)) for x in range(256)]
    for x in range(256):
        a[edge[x]:248, x] = 4
    # swells: long lenses, bigger towards us, each with a dark belly
    y = WATER + 7
    row = 0
    while y < 246:
        d = y - WATER
        x = rnd.randrange(128)
        end = x + 128
        while x < end - 14:
            ln = rnd.randrange(26, 42) + d // 3
            ln = min(ln, end - x)
            th = 2 + d // 16
            for k in range(ln):
                u = abs(k + .5 - ln / 2) / (ln / 2)
                n = int(round(th * (1 - u * u) + .3))
                for j in range(n):
                    if y + j < 248:
                        a[y + j, (x + k) % 128] = 5 if j < n - 1 or d < 24 else 6
            for k in range(ln // 5, ln * 3 // 5):          # its lit lip
                if a[y - 1, (x + k) % 128] == 4 and d < 40:
                    a[y - 1, (x + k) % 128] = 3
            x += ln + rnd.randrange(12, 34)
        y += 6 + d // 14
        row += 1
    # the edge: a bright lip that breaks up
    x = 0
    while x < 128:
        ln = rnd.randrange(10, 30)
        gp = rnd.randrange(3, 8)
        for k in range(ln + gp):
            if x + k < 128:
                e = edge[x + k]
                a[e, x + k] = 1 if k < ln else 2
                if 2 < k < ln - 3:
                    a[e + 1, x + k] = 2
                a[e + 2, x + k] = 3 if k > ln // 2 else a[e + 2, x + k]
        x += ln + gp
    # glints
    for y in range(WATER + 6, 246, 4):
        x = rnd.randrange(30)
        while x < 124:
            ln = rnd.randrange(9, 17) + (y - WATER) // 5
            yy = y + rnd.randrange(2)
            if x + ln < 128:
                dash(a[yy], x, ln, rnd.randrange(6), 7, only=(4,))
            x += ln + rnd.randrange(14, 46)
    a[:, 128:] = a[:, :128]
    # not over the judges' bank; foam where it laps
    for x in range(158, 256):
        t = int(bank_y(x)) - 1
        a[max(0, t):, min(255, x + SWAY)] = 0
        for k, v in ((0, 1), (1, 2)):
            if WATER < t - k < 248 and x < 246:
                a[t - k, x - 1 + SWAY] = v
    for d in range(2, 5):                                # nor over the blanket, however it sways (beside)
        a[:224, d:][dry[:, :-d]] = 0
    return Image.fromarray(a, 'P')


def merge_tiles(ix, lab, pals_, want, keep=None, leave=None):
    """fewer distinct tiles: the pairs that look most alike (either way round)
    become one, never across palettes. leave: tiles that aren't touched"""
    lab_ = RGB.astype(float) * np.array([.55, .77, .45])
    keys, use = {}, []
    for i, q in enumerate(ix):
        t = q.reshape(8, 8)
        k = min(f.tobytes() for f in (t, t[:, ::-1], t[::-1], t[::-1, ::-1])) + bytes([int(lab[i])])
        keys.setdefault(k, []).append(i)
    reps = [v[0] for v in keys.values()]
    n = len(keys)
    groups = list(keys.values())
    col = np.stack([lab_[np.array(pals_[lab[i]])[ix[i] - 1]] for i in reps]).reshape(n, 8, 8, 3)
    size = np.array([len(g) for g in groups])
    if keep is not None:
        size = size * np.array([6 if keep[g].any() else 1 for g in groups])
    if leave is not None:
        size = size * np.array([1e6 if leave[g].any() else 1 for g in groups])
    L = np.array([lab[i] for i in reps])
    pairs = []
    for f, op in enumerate((lambda c: c, lambda c: c[:, :, ::-1], lambda c: c[:, ::-1], lambda c: c[:, ::-1, ::-1])):
        o = op(col).reshape(n, -1)
        me = col.reshape(n, -1)
        d = (me ** 2).sum(1)[:, None] + (o ** 2).sum(1)[None] - 2 * me @ o.T
        d[L[:, None] != L[None]] = 1e12
        np.fill_diagonal(d, 1e12)
        for i in range(n):
            for j in np.argsort(d[i])[:12]:
                pairs.append((d[i, j] * size[i], i, int(j), f))
    pairs.sort()
    gone, kept = set(), set()
    for c, i, j, f in pairs:                             # i is redrawn as j
        if n - len(gone) <= want:
            break
        if i in gone or i in kept or j in gone:
            continue
        t = ix[reps[j]].reshape(8, 8)
        t = (t, t[:, ::-1], t[::-1], t[::-1, ::-1])[f]
        base = ix[reps[i]].reshape(8, 8).copy()
        for g in groups[i]:
            me = ix[g].reshape(8, 8)
            for fl in (lambda q: q, lambda q: q[:, ::-1], lambda q: q[::-1], lambda q: q[::-1, ::-1]):
                if (fl(base) == me).all():
                    ix[g] = fl(t).reshape(-1)
                    break
        gone.add(i)
        kept.add(j)
    merge_tiles.worst = c
    return ix


GREENS = (19, 24), (20, 24), (20, 25), (20, 26), (0, 23), (8, 23)         # the sun on the green cedar in front of the hill: tiles that must keep it


def pack_pals(a, n, fixed, forced=None, own=None, scr=None):
    """exact colours, no dither: give every 8x8 tile one of n palettes of 15 by
    local search; what won't fit goes to the nearest colour that does.
    fixed: {(ty) -> bool} rows that belong to the far water's own palette.
    own: (tiles, colours) that get a palette to themselves (the last one): it takes over
    one of the others part way down the screen (HDMA 7), so that one, pack_pals.lent,
    isn't used from there on, nor on the lines where it's put back. scr: each row's
    line on the resting screen"""
    lab_ = RGB.astype(float) * np.array([.55, .77, .45])
    H, W = a.shape[0] // 8, a.shape[1] // 8
    t = a.reshape(H, 8, W, 8).swapaxes(1, 2).reshape(-1, 64)
    N = len(RGB)
    cnt = np.stack([np.bincount(q, minlength=N) for q in t]) * (np.arange(len(t))[:, None] // W < (UP + 92) // 8) * 5 + np.stack([np.bincount(q, minlength=N) for q in t])
    for tx, ty in GREENS:
        cnt[ty * W + tx] *= 5
    D = np.sqrt(((lab_[:, None] - lab_[None]) ** 2).sum(-1))
    water = [IDX[c] for c in FARPAL]
    lab = np.full(H * W, -1)
    wt = np.array([i // W >= fixed and not np.isin(np.flatnonzero(cnt[i]), water, invert=True).any() for i in range(H * W)])
    # the tiles with the raft in them share one palette, given
    given, fset = forced if forced else (np.zeros(H * W, bool), [])
    given &= ~wt
    mine = own[0].reshape(-1) & ~given if own else np.zeros(H * W, bool)
    wt &= ~mine
    land = np.flatnonzero(~wt & ~mine)
    pin = given[land]
    fset = set(IDX[c] for c in fset)
    best = None
    for seed in range(40):
        rnd = np.random.RandomState(seed)
        pals_ = [set(np.flatnonzero(cnt[land[rnd.randint(len(land))]])) for _ in range(n)]
        if fset:
            pals_[0] = set(fset)
        for it in range(14):
            cost = np.stack([cnt[land] @ D[:, sorted(p)].min(1) if p else np.full(len(land), 1e9) for p in pals_])
            who = np.where(pin, 0, cost.argmin(0))
            newp = []
            for k in range(n):
                if fset and k == 0:
                    newp.append(set(fset))
                    continue
                use = cnt[land[who == k]].sum(0).astype(float)
                ch = []
                have = np.full(N, 60.)
                for _ in range(15):                      # greedy: the colour that saves most
                    gain = (use[:, None] * np.maximum(0, have[:, None] - D)).sum(0)
                    gain[NEWCOL] = 0
                    c = int(gain.argmax())
                    if gain[c] <= 0:
                        break
                    ch.append(c)
                    have = np.minimum(have, D[:, c])
                newp.append(set(ch))
            if newp == pals_:
                break
            pals_ = newp
        cost = np.stack([cnt[land] @ D[:, sorted(p)].min(1) if p else np.full(len(land), 1e9) for p in pals_])
        tot = cost.min(0).sum()
        if best is None or tot < best[0]:
            best = (tot, [sorted(p) for p in pals_], np.where(pin, 0, cost.argmin(0)))
    tot, pals_, who = best
    E = D.copy()                                        # (the numbers make little of it, but a chink of sky in the far hill is a hole)
    E[IDX['h0'], IDX['s4']] *= 3
    cost = np.stack([cnt[land] @ E[:, p].min(1) for p in pals_])
    lab[land] = np.where(pin, 0, cost.argmin(0)) + 1
    lab[wt] = 0
    pals_ = [water] + pals_
    if own:
        y = np.repeat(scr, W)
        no = (y >= SWAP_Y - 8) | (y < 16 - UP + 92 + 8)     # (the camera brings line -92 to the top)
        cost = np.stack([cnt @ D[:, sorted(p)].min(1) for p in pals_])
        best = None
        for k in range(2 if fset else 1, n + 1):
            alt = [q for q in range(1, n + 1) if q != k]
            bad = (lab == k) & no
            c = cost[alt][:, bad].min(0).sum() - cost[k][bad].sum()
            if best is None or c < best[0]:
                best = (c, k, bad, alt)
        c, k, bad, alt = best
        lab[bad] = np.array(alt)[cost[alt][:, bad].argmin(0)]
        pack_pals.lent, pack_pals.note = k, 'palette %d is lent out: %d tiles moved, cost %d' % (k, bad.sum(), c)
        pals_ = pals_ + [[IDX[c] for c in own[1]]]
        cand = [0] + alt + [n + 1]
        cost = np.stack([cnt @ D[:, pals_[q]].min(1) for q in cand])
        cost[:-1][:, (np.isin(t, WOOL)).sum(1) > 3] = 1e9             # (any of the blanket at all: its own)
        lab[mine] = np.array(cand)[cost[:, mine].argmin(0)]
    ix = np.zeros_like(t)
    for i in range(H * W):
        p = pals_[lab[i]]
        lut = D[:, p].argmin(1) + 1
        ix[i] = lut[t[i]]
    return ix, lab.reshape(H, W), pals_, tot


SWAP_Y = 176            # by here the blanket has its palette (the 15 lines above are when it gets it)
RAFT_R0, RAFT_RN = (UP + 136) // 8, 8          # map rows the raft is drawn in
RAFTCOL = 'a0 c0 w4 d0 d1 d2 m1 l0 l1 k0 q0 r1 a2 a3 a4'.split()          # (the last few: the water behind it)
JURY = (UP + 176) // 8, 20, 5, 11                # map rows and columns the blanket is in: from, from, how many, how many


def raft_in(a):
    """the raft lying level, its ladder and the cooler, as part of the picture
    (sprites only while it tips: 34 tiles a line is not many)"""
    b = a.copy()
    lab_ = RGB.astype(float)
    RAFTSET = np.array([IDX[c] - 1 for c in RAFTCOL])

    def lay(im, palette, x, y):
        q = np.asarray(im)
        lut = [0] + [1 + int(((lab_[1:] - np.array(hexrgb(c) if isinstance(c, str) else c)) ** 2)[:, :].sum(1)[RAFTSET].argmin()) for c in palette[1:]]
        for j, i in zip(*np.nonzero(q)):
            if x + i >= 0:
                b[UP + y + j, x + i] = IDX[RAFTCOL[lut[q[j, i]] - 1]]
    lay(raft(0), PAL_RAFT, 62 - 48 - WX, DECK - 10 - RAFT_FEET)
    sheet = small()
    for n, x, y, pal_ in (('cooler', 18 - WX, DECK - 15, PAL_FX), ('ladder', 100 - WX, DECK - 22, PAL_RAFT)):
        t, w, h = SMALL[n]
        lay(sheet.crop((t % 16 * 8, t // 16 * 8, t % 16 * 8 + w, t // 16 * 8 + h)), pal_, x, y)
    return b


def build_bg():
    sc = scenery()
    alone = Scene(sc.w, sc.h)
    alone.a = sc.a.copy()
    scenery_bare = sc.a.copy()
    jury_bg(sc, UP)
    jury_bg(alone, UP, False)                           # everybody at the rope but the goose
    for q in (sc, alone):
        q.solid = q.a != scenery_bare
    dry = sc.solid | alone.solid
    for q in (sc, alone):
        beside(q, dry)
    dry = dry[UP:]
    y0, y1 = RAFT_R0 * 8, (RAFT_R0 + RAFT_RN) * 8
    withr = raft_in(sc.a)
    jr, jc, jh, jw = JURY
    off = (sc.a != alone.a)
    off[jr * 8:(jr + jh) * 8, jc * 8:(jc + jw) * 8] = False
    assert not off.any(), 'the blanket hangs out of its tiles: %s' % (np.argwhere(off)[:4] - (UP, 0))
    n0 = len(sc.a)
    withr[jr * 8:(jr + jh) * 8, jc * 8:(jc + jw) * 8] = IDX['a5']           # (the blanket's cells come from the other picture)
    sc.a = np.vstack([sc.a, withr[y0:y1], alone.a[jr * 8:(jr + jh) * 8]])
    has = np.zeros_like(sc.a, bool)
    has[n0:n0 + y1 - y0] = sc.a[n0:n0 + y1 - y0] != sc.a[y0:y1]
    has = has.reshape(has.shape[0] // 8, 8, 32, 8).any((1, 3)).reshape(-1)
    scr = np.r_[np.arange(n0 // 8), np.arange(RAFT_R0, RAFT_R0 + RAFT_RN), np.arange(jr, jr + jh)] * 8 - UP
    mine = np.zeros((len(scr), 32), bool)
    mine[jr:jr + jh, jc:jc + jw] = mine[-jh:, jc:jc + jw] = True
    ix, lab, pals_, tot = pack_pals(sc.a, 4, (UP + SHORE) // 8, (has, RAFTCOL), (mine, BLANKCOL), scr)
    pn = lambda q: 3 + (pack_pals.lent if q == 5 else int(q))
    clean = np.arange(len(ix)) // 32 < (UP + 80) // 8          # nothing hides a slip in a clear sky
    ix = merge_tiles(ix, lab.reshape(-1), pals_, FAR_TILES, has | clean, mine.reshape(-1))
    ts = TileSet(4)
    H, W = lab.shape
    m2 = []
    seen = np.zeros_like(sc.a)
    # the blanket's tiles come first and are nobody else's: the rescue draws over them
    own = {}
    alt = []
    for k in range(jh * jw):
        ty, tx = jr + k // jw, jc + k % jw
        own[ty, tx] = len(ts)
        ts.tiles.append(tuple(ix[ty * W + tx].tolist()))
        alt.append(((H - jh + k // jw), tx))
    build_bg.jury = [b''.join(tile_bytes(t, 4) for t in ts.tiles[1:]), b''.join(tile_bytes(ix[ty * W + tx].tolist(), 4) for ty, tx in alt)]
    build_bg.jmap = [b''.join((1 + k * jw + i | pn(lab[r0 + k, jc + i]) << 10).to_bytes(2, 'little') for k in range(jh) for i in range(jw)) for r0 in (jr, H - jh)]
    for ty in range(H):
        row = []
        for tx in range(W):
            q = ix[ty * W + tx]
            i, hf, vf = (own[ty, tx], 0, 0) if (ty, tx) in own else ts.add(q.tolist()) if ty < H - jh else (0, 0, 0)
            row.append(i | pn(lab[ty, tx]) << 10 | (0x4000 if hf else 0) | (0x8000 if vf else 0))
            seen[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = np.array(pals_[lab[ty, tx]])[q - 1].reshape(8, 8)
        m2.append(row)
    far = len(ts)
    m2 = m2[:-jh]
    level, m2 = m2[-RAFT_RN:], m2[:-RAFT_RN]
    for ty in range(jr, min(jr + jh, RAFT_R0 + RAFT_RN)):
        level[ty - RAFT_R0][jc:jc + jw] = m2[ty][jc:jc + jw]
    build_bg.rows = b''.join(bytes(map_bytes(r, 1))[:RAFT_RN * 64] for r in (level, m2[RAFT_R0:RAFT_R0 + RAFT_RN]))
    assert len(build_bg.rows) == RAFT_RN * 128
    m2[RAFT_R0:RAFT_R0 + RAFT_RN] = level
    build_bg.alone = seen[-jh * 8:].copy()
    seen[n0:n0 + y1 - y0][jr * 8 - y0:, jc * 8:(jc + jw) * 8] = seen[jr * 8:y1, jc * 8:(jc + jw) * 8]
    seen[y0:y1] = seen[n0:n0 + y1 - y0]
    seen = seen[:n0]
    nw = near_water(dry)
    m1 = []
    p = nw.load()
    for ty in range(64):
        row = []
        for tx in range(32):
            pix = [p[tx * 8 + x, ty * 8 + y] for y in range(8) for x in range(8)]
            i, hf, vf = ts.add(pix)
            row.append(i | 2 << 10 | 0x2000 | (0x4000 if hf else 0) | (0x8000 if vf else 0))
        m1.append(row)
    build_bg.note = pack_pals.note + '; far %d near %d, pal error %d' % (far, len(ts) - far, tot) + ' worst merge %d' % merge_tiles.worst
    print(build_bg.note)
    assert len(ts) <= 1024, build_bg.note
    data = bytearray()
    for pl in [[hexrgb(c) for c in WATERPAL]] + [[(0, 0, 0)] + [tuple(int(v) for v in RGB[c]) for c in p_] for p_ in pals_[:5]]:
        pl = list(pl) + [(0, 0, 0)] * (16 - len(pl))
        data += pal_bytes(pl, 16)
    # the palette that's lent out, put back at the top, and what takes its place lower down: HDMA 7's
    build_bg.swap = b''.join(bytes([(pn(0) + pack_pals.lent) * 16 + 1 + i] * 2) + pal_bytes([tuple(int(v) for v in RGB[c])], 1)
                             for p_ in (pals_[pack_pals.lent], pals_[5]) for i, c in enumerate((p_ + [p_[-1]] * 15)[:15]))
    # composite preview
    fa = RGB[seen.astype(int)].copy()
    wa = np.asarray(rgba(nw, WATERPAL))[:224]
    m = wa[..., 3] > 0
    v = fa[UP:UP + 224]
    v[m] = (v[m].astype(int) + wa[..., :3][m].astype(int)) // 2
    return ts, m1, m2, data, Image.fromarray(fa)


# ------------------------------------------------------------- actor frames
# An actor frame is an index image cut into as few 16x16 blocks as will cover
# it (any pixel position), packed for two DMAs a strip of 8. FRAMES keeps
# (name, blocks, pieces); pieces are (dx, dy) from the frame's origin.
FRAMES = []


def cover(im):
    """as few 16x16 blocks as will do: bands of 16 rows (or columns), each wherever
    it pays best (they may overlap), each covered greedily along"""
    a = np.asarray(im) > 0

    def bands(a):
        h, w = a.shape
        full = a.any(1)
        inf = 10 ** 6
        best = [inf] * (h + 32); how = [None] * (h + 32)
        for y in range(h, h + 32):
            best[y], how[y] = 0, None

        def strip(s, y):                                     # rows y.. of the band that starts at s
            cols = a[max(0, y):s + 16].any(0)
            r, x = [], 0
            while x < w:
                if cols[x]:
                    r.append(x); x += 16
                else:
                    x += 1
            return r
        for y in range(h - 1, -1, -1):
            if not full[y]:
                best[y], how[y] = best[y + 1], (None, None)
                continue
            for s in range(y, y - 16, -1):                    # (rather side by side than overlapping: a line only holds so many)
                r = strip(s, y)
                if len(r) + best[s + 16] < best[y]:
                    best[y], how[y] = len(r) + best[s + 16], (s, r)
        res, y = [], 0
        while y < h:
            s, r = how[y]
            if s is None:
                y += 1
            else:
                res += [(x, s) for x in r]
                y = s + 16
        return res
    r = bands(a)
    c = [(x, y) for y, x in bands(a.T)]
    return r if len(r) <= len(c) else c


HEADS = {}                      # frame -> where the head goes: x, y from the origin, turn, what it's doing, facing left; blocks in front of it


_heads = {}


def heads_at(shape, hd):
    """where on a frame somebody's head might be, where everybody's is, and where most people's are"""
    b = head_byte(*hd[2:])
    k = b & 63
    if not _heads:
        art = heads.render([(i, p) for i in range(heads.N) for p in PO_])
        for j, p in enumerate(PO_):
            q = np.array([art[i, p] > 0 for i in range(heads.N)])
            _heads[j] = q.any(0), q.all(0), q.mean(0) > .5
    r = []
    for m in _heads[k if k < KEPT else k - KEPT + TURNED]:
        m = np.rot90(m, -1) if k >= KEPT else m
        m = m[:, ::-1] if b & 0x40 else m
        m = m[::-1] if b & 0x80 else m
        z = np.zeros((shape[0] + 128, shape[1] + 128), bool)
        x, y = hd[0] + 32, hd[1] + 32
        z[y:y + 64, x:x + 64] = m
        r.append(z[64:-64, 64:-64])
    return r


def loose(im, front, most):
    """`cover` for a picture that lies across the lines: no rows, no columns, up to `most` blocks wherever they stack up
    least on each other and on those in front of the head (that many tries, and the best of them)"""
    a, r, best = np.asarray(im) > 0, np.random.RandomState(5), None
    a = np.pad(a, 16)
    base = np.zeros(a.shape[0], int)
    for _, y in front:
        base[y + 16:y + 32] += 1
    for _ in range(6000):
        m, n, bl = a.copy(), base.copy(), []
        while m.any() and len(bl) < most:
            ys, xs = np.nonzero(m)
            k = r.choice((np.argmin(ys), np.argmax(ys), np.argmin(xs), np.argmax(xs)))
            y, x, e = ys[k], xs[k], r.randint(16)
            y, x = (y if k == np.argmin(ys) else y - 15 if k == np.argmax(ys) else y - e), (x if k == np.argmin(xs) else x - 15 if k == np.argmax(xs) else x - e)
            y, x = min(max(y, 0), a.shape[0] - 16), min(max(x, 0), a.shape[1] - 16)
            m[y:y + 16, x:x + 16] = False
            n[y:y + 16] += 1
            bl.append((x - 16, y - 16))
        cost = (n.max(), len(bl), (n ** 2).sum())
        if not m.any() and (best is None or cost < best[0]):
            best = cost, bl
    return best[1]


def cut(im, ox, oy, at=None):
    a = np.zeros((im.height + 64, im.width + 64), np.uint8)
    a[32:32 + im.height, 32:32 + im.width] = np.asarray(im)
    blocks, pcs = [], []
    for x, y in at or cover(im):
        b = a[32 + y:48 + y, 32 + x:48 + x].copy()
        a[32 + y:48 + y, 32 + x:48 + x] = 0
        blocks.append(b)
        pcs.append((int(x) - ox, int(y) - oy))
    return blocks, pcs


def settle(blocks, pcs, head):
    """most blocks have a few empty rows: let each slide up or down over them to where the lines (`head`: those with a
    head on them) are least crowded"""
    q = [np.asarray(b) for b in blocks]
    row = [np.nonzero(b.any(1))[0] for b in q]
    n = np.zeros(400, int)
    n[head + 200] = 2
    at = [y + 200 for _, y in pcs]
    for y in at:
        n[y:y + 16] += 1
    for _ in range(3):
        for i, r in enumerate(row):
            n[at[i]:at[i] + 16] -= 1
            y0 = pcs[i][1] + 200
            at[i] = min(range(y0 + r[-1] - 15, y0 + r[0] + 1), key=lambda y: ((n[y:y + 16] ** 2 * (n[y:y + 16] + 1)).sum(), abs(y - y0)))
            n[at[i]:at[i] + 16] += 1
    for i, y in enumerate(at):
        d = y - 200 - pcs[i][1]
        if d:
            a = np.roll(q[i], -d, 0)
            blocks[i] = a if isinstance(blocks[i], np.ndarray) else _pimg(a)
            pcs[i] = (pcs[i][0], y - 200)


def frame(name, im, ox, oy, hd=None, front=None):
    """add a frame: im = index image, (ox, oy) = its origin in the image. hd: it wants a head (Man.head), and what's
    in `front` goes over it"""
    blocks, pcs = [], []
    if hd:
        im = np.asarray(im).copy()
        some, every, most = heads_at(im.shape, hd)
        im[every] = 0                                           # nobody will see it
        if front is not None and np.asarray(front).any():
            # a block in front of the head may as well bring whatever else is in it that no head comes near
            f = np.asarray(front).copy()
            for x, y in cover(_pimg(f)):
                box = np.zeros(im.shape, bool)
                box[max(0, y):y + 16, max(0, x):x + 16] = True
                k = box & ~some & (im > 0)
                if name != 'splat' or k.sum() > 8:              # (there, a corner of an outline: let it go)
                    f[k] = im[k]
                im[k] = 0
            # and a few fingertips past somebody's hat brim aren't worth a block of their own behind it
            rest, n = im.copy(), len(cover(_pimg(f)))
            for x, y in cover(_pimg(im)):
                k = np.zeros(im.shape, bool)
                k[max(0, y):y + 16, max(0, x):x + 16] = True
                k &= rest > 0
                rest[k] = 0
                tip = k & ~most
                if (k.sum() < 48 and (k & most).sum() <= 3 or k.sum() < 30 and name.startswith('lay') or k.sum() < 48 and name == 'splat') and len(cover(_pimg(np.where(tip, im, f)))) <= n:
                    f[tip], im[k] = im[tip], 0
            blocks, pcs = cut(_pimg(f), ox, oy)
        im = _pimg(im)
        HEADS[name] = (hd[0] - ox, hd[1] - oy, *hd[2:], len(blocks))
    b, p = cut(im, ox, oy, loose(im, [(x + ox, y + oy) for x, y in pcs], 6) if name == 'splat' else None)
    blocks, pcs = blocks + b, pcs + p
    if hd:
        settle(blocks, pcs, np.nonzero(some.any(1))[0] - oy)
    assert len(blocks) <= (8 if name[:3] in ('fri', 'dog', 'goo') else 16) or name == 'raft0', (name, len(blocks))        # its slot of VRAM
    FRAMES.append((name, blocks, pcs, im, (ox, oy)))


def frame_bytes(blocks):
    data = bytearray()
    for s in range(0, len(blocks), 8):
        for half in (0, 8):
            for b in blocks[s:s + 8]:
                for tx in (0, 8):
                    data += tile_bytes(b[half:half + 8, tx:tx + 8].reshape(-1).tolist(), 4)
    return bytes(data)


# ---------------------------------------------------------------- the diver
# Bodies only: whose head it is, is up to who's playing. A frame says where the neck's pin is, which way up the head
# goes and what it's doing (HEADS); an arm that passes in front of the face is a layer of its own, over it
SUN = np.array([.40, -.74, .54])
SKIN = (8, 3, 2, 12)
CHEST = (9, 4, 13, 14)          # the torso's own four: skin again, or a tank top (ev_dive.s body_colours)
FOLD = 10                       # what's drawn on it: a belly button, a fold. (Cloth hasn't any)
MATS = dict(skin=SKIN, chest=CHEST, trunk=(6, 6, 5, 15), towel=(6, 6, 5, 15), acc=(7, 7, 7, 7))
LIT = dict(skin=11, chest=11, trunk=6, towel=6, acc=1)          # the outline where the sun gets round
SEAM = dict(skin=8, chest=8, trunk=6, towel=6, acc=1)          # the line between two forms of one body
FLESH = ('skin', 'chest')

def soften(v, m, n=1):
    """light, averaged with its neighbours inside the form: clusters, not crumbs"""
    for _ in range(n):
        s = np.zeros_like(v); k = np.zeros_like(v)
        V = np.pad(np.where(m, v, 0), 1); M = np.pad(m.astype(float), 1)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                w = (2 - abs(dx)) * (2 - abs(dy))
                s += w * V[1 + dy:V.shape[0] - 1 + dy, 1 + dx:V.shape[1] - 1 + dx]
                k += w * M[1 + dy:M.shape[0] - 1 + dy, 1 + dx:M.shape[1] - 1 + dx]
        v = np.where(m, s / np.maximum(k, 1), v)
    return v

def scale2(a):
    h, w = a.shape
    P = np.pad(a, 1)
    U, D, L, R = P[:-2, 1:-1], P[2:, 1:-1], P[1:-1, :-2], P[1:-1, 2:]
    o = np.zeros((h * 2, w * 2), a.dtype)
    ne = (U != D) & (L != R)
    o[::2, ::2] = np.where(ne & (L == U), L, a)
    o[::2, 1::2] = np.where(ne & (R == U), R, a)
    o[1::2, ::2] = np.where(ne & (L == D), L, a)
    o[1::2, 1::2] = np.where(ne & (R == D), R, a)
    return o

def turn(a, ang, piv):
    """a stamp turned `ang` clockwise about piv, by growing it 8x first; -> cell (big enough), its pivot"""
    a90 = int(round(ang / 90.)) * 90
    if abs(ang - a90) < 1e-6:
        k = (a90 // 90) % 4
        h, w = a.shape
        x, y = piv
        for _ in range(k):
            a = np.rot90(a, -1)
            x, y = a.shape[1] - 1 - y + 0., x           # (x, y) -> (h - 1 - y, x)
        return a, (x, y)
    big = scale2(scale2(scale2(a)))
    n = 2 * int(max(a.shape) * .8) + 3
    t = math.radians(ang)
    c = n / 2
    yy, xx = np.mgrid[0:n, 0:n] + .5
    dx, dy = xx - c, yy - c
    sx = (piv[0] + .5 + dx * math.cos(t) + dy * math.sin(t)) * 8
    sy = (piv[1] + .5 - dx * math.sin(t) + dy * math.cos(t)) * 8
    ix, iy = np.floor(sx).astype(int), np.floor(sy).astype(int)
    ok = (ix >= 0) & (iy >= 0) & (ix < big.shape[1]) & (iy < big.shape[0])
    o = np.where(ok, big[np.clip(iy, 0, big.shape[0] - 1), np.clip(ix, 0, big.shape[1] - 1)], 0).astype(np.uint8)
    return o, (c - .5, c - .5)


def turn(a, ang, piv):
    """a stamp turned `ang` clockwise about piv, by growing it 8x first; -> cell (big enough), its pivot"""
    a90 = int(round(ang / 90.)) * 90
    if abs(ang - a90) < 1e-6:
        k = (a90 // 90) % 4
        h, w = a.shape
        x, y = piv
        for _ in range(k):
            a = np.rot90(a, -1)
            x, y = a.shape[1] - 1 - y + 0., x           # (x, y) -> (h - 1 - y, x)
        return a, (x, y)
    big = scale2(scale2(scale2(a)))
    n = 2 * int(max(a.shape) * .8) + 3
    t = math.radians(ang)
    c = n / 2
    yy, xx = np.mgrid[0:n, 0:n] + .5
    dx, dy = xx - c, yy - c
    sx = (piv[0] + .5 + dx * math.cos(t) + dy * math.sin(t)) * 8
    sy = (piv[1] + .5 - dx * math.sin(t) + dy * math.cos(t)) * 8
    ix, iy = np.floor(sx).astype(int), np.floor(sy).astype(int)
    ok = (ix >= 0) & (iy >= 0) & (ix < big.shape[1]) & (iy < big.shape[0])
    o = np.where(ok, big[np.clip(iy, 0, big.shape[0] - 1), np.clip(ix, 0, big.shape[1] - 1)], 0).astype(np.uint8)
    return o, (c - .5, c - .5)


class Cell:
    def __init__(self, w=72, h=72, mats=MATS, lit=LIT, seam=SEAM, sun=SUN):
        self.w, self.h, self.mats, self.lit, self.seam, self.sun = w, h, mats, lit, seam, sun
        self.a = np.zeros((h, w), np.uint8)
        self.m = np.full((h, w), '', dtype=object)
        self.v = np.zeros((h, w), np.int8)
        self.y, self.x = np.mgrid[0:h, 0:w] + .5
        self.trace = None                                   # (a mask: what gets painted from here on)
        self.hd, self.front = None, np.zeros((h, w), np.uint8)

    def form(self, parts):
        z = np.zeros((self.h, self.w)); val = np.full((self.h, self.w), -1.)
        for x0, y0, x1, y1, r0, r1 in parts:
            dx, dy = x1 - x0, y1 - y0
            t = np.clip(((self.x - x0) * dx + (self.y - y0) * dy) / (dx * dx + dy * dy or 1), 0, 1)
            ex, ey = self.x - x0 - t * dx, self.y - y0 - t * dy
            r = r0 + (r1 - r0) * t
            q = r * r - ex * ex - ey * ey
            zz = np.sqrt(np.clip(q, 0, None))
            k = (q > 0) & (zz > z)
            z[k] = zz[k]
            val[k] = ((ex * self.sun[0] + ey * self.sun[1] + zz * self.sun[2]) / r)[k]
        return z > 0, val

    def put(self, mask, val, mat, lo=0, hi=3, bias=0., th=(-.42, .12, .80), line=True, seamless=()):
        val = soften(val, mask)
        lv = np.clip(np.digitize(val + bias, th), lo, hi).astype(np.int8)
        if line:
            M = np.pad(mask, 1)
            up, dn, lf, rt = M[:-2, 1:-1], M[2:, 1:-1], M[1:-1, :-2], M[1:-1, 2:]
            ring = (up | dn | lf | rt) & ~mask
            sunny = ring & (dn | lf) & ~up & ~rt
            was = self.a.copy()
            if seamless:
                ring = ring & ~np.isin(self.m, seamless)
            self.a[ring & (was == 0)] = 1
            over = ring & (was != 0)
            same = (self.m[over] == mat) | (np.isin(self.m[over], FLESH) & (mat in FLESH))
            self.a[over] = np.where(same, self.seam[mat], 1)
            self.a[sunny & ring & (was == 0)] = self.lit[mat]
            self.m[ring] = 'line'
            if self.trace is not None:
                self.trace |= ring
        self.a[mask] = np.array(self.mats[mat], np.uint8)[lv[mask]]
        self.m[mask] = mat
        self.v[mask] = lv[mask]
        if self.trace is not None:
            self.trace |= mask
        return mask

    def paint(self, parts, mat, **k):
        m, v = self.form(parts)
        return self.put(m, v, mat, **k)

    def ink(self, mask, c, name='line'):
        self.a[mask] = c
        self.m[mask] = name

    def seg(self, x0, y0, x1, y1, r=.5):
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((self.x - x0) * dx + (self.y - y0) * dy) / (dx * dx + dy * dy or 1), 0, 1)
        return np.hypot(self.x - x0 - t * dx, self.y - y0 - t * dy) < r

    def shade(self, mask, n=1, only=FLESH):
        for mt in only:
            k = mask & (self.m == mt)
            self.v[k] = np.maximum(0, self.v[k] - n)
            self.a[k] = np.array(self.mats[mt], np.uint8)[self.v[k]]

    def stamp(self, a, x, y, flip=False):
        """top left at x, y"""
        if flip:
            a = a[:, ::-1]
        x, y = int(round(x)), int(round(y))
        for j, i in zip(*np.nonzero(a)):
            if 0 <= y + j < self.h and 0 <= x + i < self.w:
                self.a[y + j, x + i] = a[j, i]
                self.m[y + j, x + i] = 'stamp'

    def tidy(self, least=3):
        """no crumbs: a patch of one tone under `least` pixels joins what is round it"""
        ok = [k for k in self.mats if k not in ('white', 'acc')]
        seen = np.zeros((self.h, self.w), bool)
        for y in range(self.h):
            for x in range(self.w):
                if seen[y, x] or self.m[y, x] not in ok:
                    continue
                v, st_, comp = self.a[y, x], [(y, x)], []
                seen[y, x] = True
                while st_:
                    q = st_.pop(); comp.append(q)
                    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                        n = q[0] + dy, q[1] + dx
                        if 0 <= n[0] < self.h and 0 <= n[1] < self.w and not seen[n] and self.a[n] == v and self.m[n] in ok:
                            seen[n] = True; st_.append(n)
                if len(comp) < least:
                    c = [self.a[n] for q in comp for n in ((q[0], q[1] + 1), (q[0], q[1] - 1), (q[0] + 1, q[1]), (q[0] - 1, q[1]))
                         if 0 <= n[0] < self.h and 0 <= n[1] < self.w and n not in comp and self.m[n] in ok]
                    if c:
                        w = max(set(c), key=c.count)
                        for q in comp:
                            self.a[q] = w


TH, SH = 8.6, 8.4               # thigh, shin
UA, FA = 7.8, 7.4               # upper arm, forearm


class Man(Cell):
    """hips at (cx, cy); body turned `ang` clockwise. Own coordinates: x the way he faces, y down the spine"""

    def __init__(self, cx, cy, ang=0, flip=1, **k):
        super().__init__(**k)
        self.cx, self.cy, self.ang, self.f = cx, cy, ang * flip, flip

    def at(self, x, y):
        t = math.radians(self.ang)
        x *= self.f
        return self.cx + x * math.cos(t) - y * math.sin(t), self.cy + x * math.sin(t) + y * math.cos(t)

    def cap(self, p, q, r0, r1=None):
        return (*self.at(*p), *self.at(*q), r0, r0 if r1 is None else r1)

    @staticmethod
    def reach(p, a, n):
        """from p, n long, at angle a (0 down, 90 forward, 180 up)"""
        t = math.radians(a)
        return p[0] + math.sin(t) * n, p[1] + math.cos(t) * n

    @staticmethod
    def bend(hip, ankle, way=1):
        dx, dy = ankle[0] - hip[0], ankle[1] - hip[1]
        d = max(3., min(math.hypot(dx, dy), TH + SH - .05))
        base = math.degrees(math.atan2(dx, dy))
        a = math.degrees(math.acos(max(-1, min(1, (TH * TH + d * d - SH * SH) / (2 * TH * d)))))
        k = math.degrees(math.acos(max(-1, min(1, (SH * SH + d * d - TH * TH) / (2 * SH * d)))))
        return base + a * way, base - k * way

    def foot(self, an, k, fa, b, hi):
        toe = self.reach(an, fa, 5.6)
        heel = self.reach(an, fa - 180, 1.3)
        dn = self.reach((0, 0), fa - 90, 1.2)
        return [self.cap((heel[0] + dn[0] * .7, heel[1] + dn[1] * .7), (toe[0] + dn[0], toe[1] + dn[1]), 2.3, 1.75), self.cap(an, toe, 2.2, 1.5)]

    def leg(self, hip, a, k, far=False, foot=None, short=1.):
        kn = self.reach(hip, a, TH); an = self.reach(kn, k, SH)
        b, hi = (-.42, 2) if far else (0, 3)
        fa = k + 84 if foot is None else foot
        self.paint([self.cap(hip, kn, 4.4, 3.3), self.cap(kn, an, 3.2, 2.1), self.cap(self.reach(kn, k, 1.6), self.reach(kn, k, 3.4), 3.3, 3.0)] + self.foot(an, k, fa, b, hi), 'skin', bias=b, hi=hi)
        # the shorts: wide in the leg, cut square, a stripe at the hem
        h = self.reach(hip, a, TH * short)
        m, v = self.form([self.cap(hip, h, 5.7, 5.5)])
        n = self.reach((0, 0), a, 1.)
        p = self.at(*self.reach(hip, a, TH * short + .6))
        t = math.radians(self.ang); d = (n[0] * self.f * math.cos(t) - n[1] * math.sin(t), n[0] * self.f * math.sin(t) + n[1] * math.cos(t))
        cut = (self.x - p[0]) * d[0] + (self.y - p[1]) * d[1]
        self.put(m & (cut < 0), v, 'trunk', bias=b - .05, hi=hi)
        return kn, an

    def arm(self, sh, a, e, far=False, hand='fist', n=(UA, FA)):
        el = self.reach(sh, a, n[0]); wr = self.reach(el, e, n[1])
        b, hi = (-.42, 2) if far else (.04, 3)
        P = [self.cap(sh, el, 3.5, 2.7), self.cap(el, wr, 2.8, 2.1)]
        if not far:                                 # what it hides from the sun
            q, _ = self.form([(x0 - 1.6, y0 + 2.6, x1 - 1.6, y1 + 2.6, r0, r1) for x0, y0, x1, y1, r0, r1 in P])
            self.shade(q, 1, FLESH + ('trunk',))
        if hand == 'fist':
            P.append(self.cap(self.reach(wr, e, .9), self.reach(wr, e, 1.5), 2.75))
        elif hand == 'flat':
            P.append(self.cap(wr, self.reach(wr, e, 4.4), 2.0, 1.2))
        else:
            P.append(self.cap(self.reach(wr, e, .8), self.reach(wr, e, 1.4), 2.4))
            for d, ln in ((-46, 3.6), (-14, 5.0), (12, 5.0), (62, 3.2)):
                P.append(self.cap(self.reach(wr, e, .8), self.reach(self.reach(wr, e, .8), e + d, ln), 1.3, .8))
        self.paint(P, 'skin', bias=b, hi=hi)
        if hand == 'fist' and not far:              # the thumb
            q, r = self.at(*self.reach(wr, e, 1.0)), self.at(*self.reach(self.reach(wr, e, 1.0), e + 60, 1.8))
            self.ink(self.seg(*q, *r, .55), 3, 'skin')
        return wr

    def torso(self, belly=(0, 0), bend=0, squash=0.):
        c = self.reach((0, -2), 180 - bend, 11.6)
        bx, by = .6, -5.4
        m = self.paint([self.cap((-.4, -3.4), (c[0] - .6, c[1] + .2), 5.7, 5.6), self.cap((1.0 + belly[0] * .3, -5), (c[0] + 1.0, c[1] + 2.6), 5.5, 5.2)], 'chest')
        p, q = self.at(bx + 4.0, by + 2.0), self.at(bx + 4.0, by + 3.0)
        self.ink(self.seg(*p, *q, .62) & m, FOLD, 'chest')                    # belly button
        p, q = self.at(c[0] + 1.6, c[1] + 4.9), self.at(c[0] + 5.0, c[1] + 4.3)
        self.ink(self.seg(*p, *q, .55) & m, FOLD, 'chest')                    # the chest, one soft fold
        return (c[0] - 1.0, c[1] + .2), self.reach(c, 180 - bend * 1.1, 5.2)

    def seat(self):
        self.paint([self.cap((-.9, -1.6), (-.6, .9), 6.0, 6.0), self.cap((1.4, -.8), (1.6, .8), 5.6)], 'trunk', seamless=('trunk',))

    def band(self, belly, bend):
        """the waistband, where the shirt (or the stomach) lets go of it"""
        m, _ = self.form([self.cap((1.2, -5.2), (1.0, -8), 7.5, 7.4), self.cap((-.6, -3.4), (-.6, -8), 7.4)])
        k = m & (self.m == 'trunk')
        self.ink(k, 7, 'acc')

    def head(self, neck, look, tilt=0, dx=0, dy=0):
        """the neck's pin, on the corner between pixels nearest it; how far round the head is, clockwise; what it's up to"""
        x, y = self.at(neck[0] + dx, neck[1] + dy)
        self.hd = (int(round(x)), int(round(y)), (self.ang + tilt * self.f) % 360, look, self.f < 0)

    def over_head(self):
        """what's been painted since `trace` began, where a head might be: that goes in front of it"""
        x, y, t = self.hd[0], self.hd[1], math.radians(self.hd[2])
        k = self.trace & (np.hypot(self.x - x - 7 * math.sin(t), self.y - y + 7 * math.cos(t)) < 20)
        self.front = np.where(k, self.a, 0).astype(np.uint8)
        self.a = np.where(k, 0, self.a).astype(np.uint8)


def man(cx, cy, ang=0, legs=((4, 0), (-6, -6)), arms=((20, 40), (-14, 10)), bend=0, tilt=0, face='look', belly=(0, 0), hands=('fist', 'fist'), feet=(None, None),
        stand=None, over=True, knees=False, left=False, n=(UA, FA), hd=(0, 0), kit=None, short=1., headover=False, size=72, noarms=False):
    b = Man(size - cx if left else cx, cy, ang, -1 if left else 1, w=size, h=size)
    if stand:
        legs = [b.bend((hx, 2.0), (p[0] - cx, p[1] - cy)) for hx, p in zip((-.6, 1.4), stand)]
    c = b.reach((0, -2), 180 - bend, 11.6)
    if not noarms:
        b.arm((c[0] + 2.2, c[1] + .6), *arms[1], far=True, hand=hands[1], n=n)
    b.leg((1.4, 2.0), *legs[1], far=True, foot=feet[1], short=short)
    if not knees:
        b.leg((-.6, 2.0), *legs[0], foot=feet[0], short=short)
    b.seat()
    sh, nk = b.torso(belly, bend)
    b.band(belly, bend)
    if knees:
        b.leg((-.2, 1.4), *legs[0], foot=feet[0], short=short)
    if not over and not noarms:
        b.arm(sh, *arms[0], hand=hands[0], n=n)
    # his neck, in the shade of his chin
    b.paint([b.cap((nk[0] - .6, nk[1] + 3), (nk[0] - .2, nk[1] - 3), 3.4, 3.2)], 'skin', hi=1, bias=-.3, seamless=FLESH)
    b.tidy()
    if headover:
        b.arm(sh, *arms[0], hand=hands[0], n=n)
        b.tidy()
    b.head(nk, face, tilt, *hd)
    if kit:
        kit(b, sh, nk)
    if over and not headover:
        b.trace = np.zeros((b.h, b.w), bool)
        b.arm(sh, *arms[0], hand=hands[0], n=n)
        b.tidy()
        b.over_head()
    return b


GY = 65.0                       # an ankle, standing on the deck: (36, 68) is the origin


def run(i):
    """8 frames, 5 px each: contact, down, pass, up, twice. The planted foot goes back exactly as far as he goes on"""
    path = [(10, .4, 116), (5, 0, 90), (0, 0, 90), (-5, .8, 80), (-10.5, 3.4, 40), (-13, 9, 14), (-5, 12, 40), (7, 7.5, 92)]
    n, f = path[i % 8], path[(i + 4) % 8]
    j = i % 4
    hip = (48.6, 50.4, 48.4, 46.2)[j]
    wob = ((.0, -1.4), (.5, .4), (.4, 1.9), (-.3, .8))[j]
    sw = (-50, -62, -40, 2, 46, 60, 40, -8)
    el = (88, 74, 84, 92, 100, 104, 96, 90)
    a, z = sw[i % 8], sw[(i + 4) % 8]
    return man(35, hip, stand=((35 + n[0], GY - n[1]), (35 + f[0], GY - f[1])), feet=(n[2], f[2]), bend=13, belly=wob,
               arms=((a, a + el[i % 8]), (z, z + el[(i + 4) % 8])), face='look', hd=(0, (0, .8, .6, -.6)[j]))


def G(hip, near, far, **k):
    """on the raft: hips at (36 + x, y), feet (x, lift) from the origin"""
    return man(36 + hip[0], hip[1], stand=((36 + near[0], GY - near[1]), (36 + far[0], GY - far[1])), **k)


def ground():
    return {
        # cold feet: hugging himself, up on his toes, down again
        'stand0': G((-.5, 48.4), (-3, 0), (4, 0), feet=(90, 90), arms=((12, 122), (30, 150)), hands=('flat', 'fist'), belly=(0, 0)),
        'stand1': G((-.5, 49.6), (-3, 0), (4, 0), feet=(90, 90), arms=((6, 116), (24, 146)), hands=('flat', 'fist'), belly=(.4, .8), hd=(0, .8)),
        'crouch': G((-7, 55.6), (-3, 0), (4, 0), bend=44, face='puff', arms=((-78, -50), (-94, -70)), belly=(-.4, .6), feet=(90, 90), hd=(1.5, 1)),
        'spring': man(36, 43, legs=((-6, -12), (22, -44)), feet=(8, 6), arms=((196, 186), (170, 172)), n=(11, 10.4), hands=('open', 'open'), bend=4, belly=(.2, -2.2), face='yell'),
        'topple0': G((-2, 48), (-5, 0), (8, 8), feet=(90, 66), bend=16, arms=((-124, -100), (124, 96)), face='yell', hands=('open', 'open'), belly=(0, -1)),
        'topple1': G((1, 48.6), (-7, 1), (11, 4), bend=30, arms=((-170, -150), (80, 58)), face='yell', feet=(62, 112), hands=('open', 'open'), belly=(.6, 1)),
    }


NOON = np.array([.12, -.80, .58])


def front(cx, cy, ang=0, arms=None, legs=((5, 2), (-5, -2)), face='cool', back=False, size=84, behind_=None, n=(UA, FA)):
    b = Man(cx, cy, ang, 1, w=size, h=size, sun=NOON)
    if behind_:
        behind_(b)
    for s, (a, k) in zip((1, -1), legs):
        hip = (s * 3.4, 1.4)
        kn = b.reach(hip, a, TH); an = b.reach(kn, k, SH)
        b.paint([b.cap(hip, kn, 4.4, 3.4), b.cap(kn, an, 3.2, 2.3), b.cap(b.reach(kn, k, 1.6), b.reach(kn, k, 3.4), 3.4, 3.1),
                 b.cap(an, b.reach(an, a + s * 24, 4.0), 2.5, 2.2)], 'skin')
        h = b.reach(hip, a, TH)
        m, v = b.form([b.cap(hip, h, 5.8, 5.6)])
        p, q = b.at(*b.reach(hip, a, TH + .4)), b.at(*hip)
        L = math.hypot(p[0] - q[0], p[1] - q[1])
        cut = ((b.x - p[0]) * (p[0] - q[0]) + (b.y - p[1]) * (p[1] - q[1])) / L
        b.put(m & (cut < 0), v, 'trunk')
    w = .86
    b.paint([b.cap((-2.4 * w, -1.0), (2.4 * w, -1.0), 6.4 * w), b.cap((-2.2, 1.0), (2.2, 1.0), 6.0 * w)], 'trunk', seamless=('trunk',))
    c = -14.2
    behind = arms is not None
    if behind:
        for s, (a, e) in zip((1, -1), arms):
            b.arm((s * 6.6, c + .4), a, e, hand='open', n=n)
    if back:
        b.paint([b.cap((-2.2, c), (2.2, c), 6.6 * w), b.cap((0, c + 2), (0, -5), 7.8 * w, 7.2 * w)], 'chest')
        b.ink(b.seg(*b.at(0, c - 1), *b.at(0, -5), .55), FOLD, 'chest')
        hang, _ = b.form([b.cap((0, -5.4), (0, -7), 8.6 * (w + .04))])
    else:
        b.paint([b.cap((-2.8, c), (2.8, c), 5.9), b.cap((0, -11), (0, -6.2), 6.7, 6.6)], 'chest')
        b.ink(b.seg(*b.at(0, -2.4), *b.at(0, -1.6), .7), FOLD, 'chest')
        for s in (-1, 1):
            b.ink(b.seg(*b.at(s * 5.2, c + 4.6), *b.at(s * 1.8, c + 5.2), .5), FOLD, 'chest')
        hang, _ = b.form([b.cap((0, -6.2), (0, -7), 8.2)])
    b.ink(hang & (b.m == 'trunk'), 7, 'acc')
    if not behind:                                         # arms folded; or a hand on each hip
        for s in (-1, 1):
            sh, el = (s * 7.2, c + .6), (s * 11.2, c + 8.2)
            if back:
                b.paint([b.cap(sh, el, 3.4, 2.7), b.cap(el, (s * 6.6, -1.6), 2.7, 2.1)], 'skin')
            else:
                b.paint([b.cap(sh, (s * 9.6, c + 6.2), 3.4, 3.0)], 'skin')
        if not back:
            q, _ = b.form([b.cap((-9, c + 9.4), (9, c + 9.4), 3.0)])
            b.shade(q, 1)
            b.paint([b.cap((-9.4, c + 6.6), (5.4, c + 5.2), 2.8, 2.3)], 'skin', bias=-.1)
            b.paint([b.cap((9.4, c + 6.8), (-4.6, c + 7.2), 2.8, 2.3), b.cap((-4.6, c + 7.2), (-5.8, c + 5.6), 2.4, 1.9)], 'skin')
    b.paint([b.cap((0, c - 2), (0, c - 6), 3.6, 3.4)], 'skin', hi=1, bias=-.3, seamless=FLESH)          # neck
    b.tidy()
    b.head((0, c - 5.0), face)
    return b


POSE = dict(
    lay=dict(arms=((190, 182), (176, 171)), legs=((3, 1), (-4, -7)), feet=(12, 8), hands=('flat', 'flat'), face='yell', n=(12.4, 12.6), belly=(-1.4, -.6)),
    tuck=dict(knees=True, legs=((138, 2), (146, 8)), arms=((36, 52), (44, 56)), bend=52, face='puff', belly=(-3.4, .2), hd=(0, 2.2), short=.78, feet=(66, 60), n=(7.8, 6.6)),
    pike=dict(knees=True, n=(9.4, 9.0), legs=((94, 96), (99, 101)), feet=(118, 116), arms=((66, 84), (58, 82)), bend=34, face='yell', hands=('open', 'open'), belly=(-2, .4), hd=(0, 1)),
)
OFF = dict(lay=(0, 8.6), tuck=(-4, 3.4), pike=(-6, 3.4))


def air(n, ang):
    if n == 'star':
        return spin(ang, face='star', arms=((116, 130), (-116, -130)), legs=((40, 34), (-40, -34)))
    if n in ('front', 'back'):
        return spin(ang, back=n == 'back', face='back' if n == 'back' else 'cool')
    ox, off = OFF[n]
    t = math.radians(ang)
    return man(42 + ox * math.cos(t) - off * math.sin(t), 42 + ox * math.sin(t) + off * math.cos(t), ang=ang, size=84, **POSE[n])


def spin(ang, **k):
    t = math.radians(ang)
    return front(42 - 9 * math.sin(t), 42 + 9 * math.cos(t), ang, **k)


def wet():
    M = lambda **k: man(left=True, size=72, **k)
    return {
        # up like a cork; origin (36, 38) is the water line, at the chest
        'gasp0': man(left=True, size=84, cx=34, cy=52, legs=((30, -24), (-24, -66)), arms=((-128, -158), (118, 160)), hands=('open', 'open'), face='ow', belly=(0, -1.2)),
        'gasp1': man(left=True, size=84, cx=34, cy=53, legs=((-14, -62), (34, 0)), arms=((-104, -136), (98, 142)), hands=('open', 'open'), face='ow', belly=(0, .6), hd=(0, .8)),
        'flail0': M(cx=27, cy=47, ang=52, legs=((14, -22), (-26, -44)), arms=((206, 176), (20, -14)), hands=('open', 'open'), tilt=-52, face='ow'),
        'flail1': M(cx=27, cy=48, ang=56, legs=((-4, -40), (0, -26)), arms=((112, 76), (-60, -110)), hands=('open', 'open'), tilt=-56, face='yellw'),
        'flail2': M(cx=27, cy=47, ang=52, legs=((-26, -44), (14, -22)), arms=((20, -14), (176, 150)), hands=('open', 'open'), tilt=-52, face='ow'),
        'flail3': M(cx=27, cy=48, ang=56, legs=((0, -26), (-4, -40)), arms=((-66, -122), (112, 76)), hands=('open', 'open'), tilt=-56, face='yellw'),
        'splat': man(36, 40, ang=88, legs=((-30, -56), (24, 6)), arms=((214, 236), (140, 118)), hands=('open', 'open'), tilt=-30, face='yell', belly=(-3, -1), size=84),
    }


RAIL = 32.6, 30.                # where the rail is on a climber's frame (from the left: he faces it), and the higher hand on it
RUNG = 9.                       # from one rung to the next (dive_play.inc rung_y)


def grab(cx, cy, bend, near, far, n=(UA, FA)):
    """the angles that put both fists on (x, y) of the frame, as man(left=True) has it; elbows down"""
    r = []
    c = Man.reach((0, -2), 180 - bend, 11.6)
    for (sx, sy), (x, y) in zip(((c[0] - 1., c[1] + .2), (c[0] + 2.2, c[1] + .6)), (near, far)):
        dx, dy = 72 - x - cx - sx, y - cy - sy
        u, f = n[0], n[1] + 1.2                             # (to the middle of the fist)
        d = min(math.hypot(dx, dy), u + f - .05)
        b = math.degrees(math.atan2(dx, dy))
        k = math.degrees(math.acos(max(-1., min(1., (u * u + d * d - f * f) / (2 * u * d)))))
        a = b - k
        e = Man.reach((0, 0), a, u)
        r.append((a, math.degrees(math.atan2(dx - e[0], dy - e[1]))))
    return tuple(r)


def climb():
    """up the ladder, hand over hand: 0 and 2 hang on it, 1 and 3 heave (the hand that has it stays where it is while the
    rest of him goes up a rung), 4 is the last rung, over the top of the hoops, 5 both palms on the deck"""
    x, up = RAIL
    lo, feet = up + RUNG, ((31, 64.4), (31.5, 55.6))

    def C(cx, cy, bend, near, far, stand, n=(9.2, 8.8), **k):
        return man(cx=cx, cy=cy, bend=bend, left=True, stand=stand, arms=grab(cx, cy, bend, near, far, n), n=n, face=k.pop('face', 'ow'), **k)
    return {
        'climb0': C(20, 52, 16, (x, up), (x, lo), feet, feet=(90, 84)),
        'climb1': C(22, 49, 24, (x, lo), (x, up + 3), ((31, 60), (31, 64.4)), feet=(80, 90), belly=(-.6, 1.2), face='puff'),
        'climb2': C(20, 52, 16, (x, lo), (x, up), feet[::-1], feet=(84, 90)),
        'climb3': C(22, 49, 24, (x, up + 3), (x, lo), ((31, 64.4), (31, 60)), feet=(90, 80), belly=(-.6, 1.2), face='puff'),
        'climb4': C(24, 48.5, 26, (x - 3, lo), (x + 4, lo - 1), feet, feet=(90, 84)),
        'climb5': man(cx=33, cy=54.4, ang=54, left=True, size=84, legs=((44, 34), (92, 26)), arms=((50, 47), (68, 60)), hands=('flat', 'flat'), n=(8.4, 8.0), tilt=-46, bend=4, face='puff', belly=(-.8, .4), feet=(110, 104)),
        'slip': man(face='yellw', left=True, cx=22, cy=48, legs=((58, 88), (-34, -20)), arms=((-120, -154), (118, 124)), bend=-14, hands=('open', 'fist'), belly=(.4, 1.6), feet=(150, 70)),
    }


def towel(d=0., hem=9.5, lag=0., k_=0, open_=False):
    """wrapped to the ears, held shut at the chin; lag: how far the hem trails behind him"""
    def wrap(b, sh, n):
        x, y, f = b.cx, b.cy, b.f
        X = lambda u: x + u * f
        m, v = b.form([(X(-1.6), y - 14.6, X(-2.2 - lag * .6), y + 7, 7.4, 8.8), (X(2.4), y - 11, X(4.2 - lag), y + 6, 6.6, 7.8), (X(-1), y - 15, X(3), y - 13, 6.8, 6.0)])
        u = (b.x - x) * f
        cut = b.y < y + hem + 1.1 * np.sin(b.x * .75 + k_ * 1.7) - .16 * lag * u
        k = m & cut & (b.y > y - 21)
        b.put(k, v, 'towel', th=(-.42, -.02, .74))
        for yy in (y + hem - 4.2, y - 3.6):                  # stripes, following the round of him
            q = k & (np.abs(b.y - yy - .022 * (u - 1) ** 2 + .16 * lag * u) < 1.3)
            b.ink(q, 7, 'acc')
        for u0, y0, u1, y1 in ((-4.4, y - 11, -5.6 - lag * .5, y + hem - 2), (3.2, y - 7, 1.4 - lag * .4, y + hem - 1)):      # folds
            q = b.seg(X(u0), y0, X(u1), y1, .85) & k
            b.shade(q, 1, ('towel',))
        b.ink(b.seg(X(7.6), y - 13, X(6.0 - lag * .4), y + hem - 1, .6) & k, 6, 'towel')     # where it closes
        b.paint([(X(6.4 + d * .5), y - 14.6 + d, X(8.2 + d * .5), y - 15.6 + d, 2.7, 2.5)], 'skin')
        b.ink(b.seg(X(6.4 + d * .5), y - 14.4 + d, X(8.4 + d * .5), y - 13.6 + d, .55), 3, 'skin')
    return wrap


def dry():
    T = lambda hip, near, far, **k: man(size=72, cx=36 + hip[0], cy=hip[1], stand=((36 + near[0], GY - near[1]), (36 + far[0], GY - far[1])), noarms=True, over=False, left=True, **k)
    r = {}
    for i in range(2):                                      # beached: the seal shuffle, feet to the right
        b = man(cx=33 + i, cy=56.4 - i * .8, ang=80 + i * 5, legs=((-12 - 16 * i, -26 - 44 * i), (-26 + 22 * i, -66 + 44 * i)), arms=((150 - i * 70, 80 - i * 40), (112, 118)),
                hands=('flat', 'flat'), tilt=-66 - i * 8, bend=-12, face='ow' if i == 0 else 'puff', belly=(-1.6, 0), feet=(-20, -20), left=True, size=84)
        r['seal%d' % i] = b
    # back to the start with the towel on: contact and passing (one side's enough, in a towel)
    for i, (hip, n, f, fn, ff, d, lag) in enumerate((((0, 49.6), (8, .4), (-8, 3), 112, 50, 0, 2.4), ((0, 47.6), (0, 0), (-3, 8), 90, 50, .8, 3.2))):
        r['trot%d' % i] = T(hip, n, f, feet=(fn, ff), bend=8, face='calm', kit=towel(d, 8.5, lag, i), hd=(0, d * .5))
    for i in range(2):                                      # ...and there, shaking
        r['shiver%d' % i] = T((.7 if i else -.7, 48.6), (-3, 0), (4, 0), feet=(90, 90), face='ow', kit=towel(.6 * i, 10, 0, i), hd=(0, .5 * i))
    # warm again: off with it (`flung` is the towel; then he turns round, by way of front0)
    r['doff0'] = man(size=72, cx=36, cy=48.2, stand=((33, GY), (40, GY)), feet=(90, 90), left=True, bend=6, arms=((112, 104), (92, 84)), hands=('open', 'open'), face='calm', belly=(.2, -.6))
    return r


ICE_PIN = (26, 43)               # where the neck is, in the block


def ice_cube():
    """palette 6: a diver, best before the May long weekend. A clear block, sawn square by nobody. The head's their
    own (ev_dive.s puts it in, tinted), and `glare` goes over that"""
    f = wet()['gasp0']
    b = f.a
    tone = {1: 8, 2: 12, 3: 13, 4: 9, 5: 10, 6: 11, 7: 2, 8: 9, 9: 9, 10: 9, 11: 9, 12: 14, 13: 12, 14: 14, 15: 10}
    W, H = 60, 64
    im = Image.new('P', (W, H), 0)
    d = ImageDraw.Draw(im)
    body = [(3, 13), (13, 5), (55, 4), (57, 9), (56, 54), (47, 62), (6, 62), (2, 57)]
    d.polygon(body, fill=5, outline=8)
    px = im.load()
    def quad(pts, c):
        d.polygon(pts, fill=c)
    quad([(4, 14), (13, 6), (54, 5), (46, 13)], 3)                     # the top, frosted
    quad([(47, 14), (56, 7), (55, 53), (47, 61)], 6)                   # the side away from the light
    quad([(47, 14), (56, 7), (56, 22), (47, 32)], 4)
    x0, y0 = ICE_PIN[0] - f.hd[0], ICE_PIN[1] - f.hd[1]
    for y in range(b.shape[0]):
        for x in range(b.shape[1]):
            v = int(b[y, x])
            X, Y = x0 + x, y0 + y
            if v and 4 <= X < 47 and 14 <= Y < 61:
                px[X, Y] = tone[v]
    for x, y, n, c in ((30, 60, 12, 2), (31, 60, 13, 1), (36, 60, 9, 2)):     # light sliding down the front
        for k in range(n):
            if 4 < x + k < 46 and 14 < y - k < 61:
                px[x + k, y - k] = c
    d.line([(4, 14), (46, 13)], fill=1); d.line([(4, 15), (30, 15)], fill=2)
    d.line([(46, 14), (46, 60)], fill=2); d.line([(4, 16), (4, 56)], fill=2)
    d.line([(47, 13), (56, 6)], fill=1)
    d.line([(6, 61), (46, 61)], fill=6)
    for x, y, n in ((16, 8, 9), (30, 7, 12), (12, 11, 14), (34, 10, 8)):
        d.line([(x, y), (x + n, y)], fill=1)
    for (x, y), pts in (((50, 30), ((0, 0), (3, 5), (1, 9))),):      # cracks
        d.line([(x + i, y + j) for i, j in pts], fill=1)
    for x, n in ((7, 4), (42, 5)):                  # icicles off the top edge
        for k in range(n):
            px[x, 15 + k] = 1; px[x + 1, 15 + k] = 2 if k < n - 1 else px[x + 1, 15 + k]
    return im


GLARE = 2                        # blocks, never side by side: with everybody hauling, a line has room for one


def glare():
    """what's on the front of the ice, over whoever's inside: light sliding down it, a crack, icicles"""
    im = Image.new('P', (60, 64), 0)
    px = im.load()
    for x, y, n, c in ((7, 45, 14, 2), (8, 45, 15, 1), (9, 45, 14, 2), (14, 46, 6, 1)):
        for k in range(n):
            px[x + k, y - k] = c
    d = ImageDraw.Draw(im)
    d.line([(39, 20), (42, 23), (41, 26), (44, 30)], fill=1)
    d.line([(42, 23), (44, 22)], fill=1)
    for x, n in ((38, 5), (42, 3)):
        for k in range(n):
            px[x, 15 + k] = 1; px[x + 1, 15 + k] = 2 if k < n - 1 else 0
    return im


# ---------------------------------------------------------------- the raft (goes into art_dive.py)
PAL_RAFT = ['#000000', '#101c34', '#f8f8f8', '#f0d8b0', '#d0ac84', '#98786c', '#d8e0f0', '#a0b0cc', '#6078a0', '#283850', '#485c80', '#d84038', '#982c38', '#c09c80', '#f8f0c8', '#7c90b4']
R_TOP, R_LIP = 10, 26            # deck: back edge and front edge, rows of the 96 x 44 cell; feet stand on row 20
RAFT_FEET = 20


def raft(tilt):
    """the swimming raft, seen a little from above: beige plastic deck panels full of
    slots, an aluminium truss with rounded three-cornered holes, bolted plates,
    black floats. Red paint marks where to jump. Sheared `tilt` px down at the
    right for when somebody has just left"""
    W, H = 96, 44
    a = np.zeros((H, W), np.uint8)
    n = R_LIP - R_TOP
    rowe = [0, 4, 9, 16]                                      # panel rows, closer together further off
    for i in range(n):
        y = R_TOP + i
        t = i / (n - 1)
        k = .88 + .12 * t                                    # everything leans in towards the back
        r = max(j for j in range(3) if rowe[j] <= i)
        inrow = i - rowe[r]
        deep = rowe[r + 1] - rowe[r]
        for x in range(W):
            f = 48 + (x + .5 - 48) / k                        # where this is on the front edge
            if not 0 <= f < 96:
                continue
            col, u = int(f // 12), f % 12
            c = 3
            if u < 1.02 / k:
                c = 5 if col % 4 == 0 else 13                 # seams between panels
            elif inrow == deep - 1:
                c = 13
            elif inrow % 2 == 1 and 2.2 < u < 11.2:
                c = 4 if int(u - 2.2) % 3 < 2 else 3          # the slots
            elif u < 2.2 / k:
                c = 14
            if 80 <= f < 92:                                  # the paint: red and white, worn by feet
                w = int((f - 80 + i * .9) // 4) % 2
                c = (12 if inrow == deep - 1 else 11) if w == 0 else (4 if inrow == deep - 1 else 2)
            elif c == 3 and f + (n - i) * 1.6 > 66 and inrow == 0:
                c = 14                                       # sun along the edges
            a[y, x] = c
        xs = np.flatnonzero(a[y])
        a[y, xs[0]], a[y, xs[-1]] = 1, 1
    xs = np.flatnonzero(a[R_TOP])
    a[R_TOP - 1, xs[0] + 1:xs[-1]] = 1
    a[R_TOP, xs[0] + 1:xs[-1]] = 14
    y = R_LIP
    a[y, 0:96] = 1; a[y, 1:95] = 14; a[y, 60:95] = 2                  # the front lip, in the sun
    a[y + 1, 0:96] = 1; a[y + 1, 1:95] = 6
    for j in range(2, 10):
        a[y + j, 1:95] = 7; a[y + j, 0] = a[y + j, 95] = 1
    a[y + 2, 1:95] = 8                                       # lip's shade
    a[y + 9, 1:95] = 8
    a[y + 10, 0:96] = 1
    HOLE = [".1111111.", "111111111", ".1111111.", "..11111..", "...111...", "...111..."]
    for i in range(8):                                       # triangles, turn about; plates where two are bolted up
        x = 3 + i * 12
        if i in (2, 5):
            a[y + 2:y + 9, x - 1:x + 9] = 15
            a[y + 2, x - 1:x + 9] = 6; a[y + 8, x - 1:x + 9] = 8
            a[y + 2:y + 9, x - 1] = 6; a[y + 2:y + 9, x + 8] = 8
            for bx, by in ((1, 3), (6, 3), (1, 7), (6, 7)):
                a[y + by, x + bx] = 1
            continue
        rows = HOLE if i % 2 else HOLE[::-1]
        for yy, r in enumerate(rows):
            for xx, ch in enumerate(r):
                if ch == '1':
                    a[y + 3 + yy, x + xx] = 9 if yy > 2 else 1
                elif 0 < xx < 8 and yy in (0, 5):
                    a[y + 3 + yy, x + xx] = 7
        for xx in range(9):                                  # light on the lower lip of each hole
            ys = [yy for yy in range(6) if rows[yy][xx] == '1']
            if ys and y + 3 + ys[-1] + 1 < y + 9:
                a[y + 3 + ys[-1] + 1, x + xx] = 6
    y0 = y + 11
    for i, (x0, x1) in enumerate(((4, 27), (32, 58), (64, 91))):      # floats
        for j in range(44 - y0):
            l, r = x0 + (j == 0) , x1 - (j == 0)
            a[y0 + j, l:r] = 9
            a[y0 + j, l] = a[y0 + j, r - 1] = 1
            if j == 1:
                a[y0 + j, l + 2:r - 2] = 10
            if j in (3, 4):
                a[y0 + j, r - 5:r - 3] = 10
            for xx in range(l + 5, r - 3, 6):
                a[y0 + j, xx] = 1
    if tilt:                                                 # (two blocks tall is all a tipping one can have)
        a[y0 + 2:] = 0
    out_ = np.zeros((H + 20, W), np.uint8)
    for x in range(W):
        s = 10 + round(tilt * (x - W / 2) / (W / 2))
        out_[s:s + H, x] = a[:, x]
    return _pimg(out_)


# ---------------------------------------------------------------- the jury
PAL_FRIEND = ['#000000', '#301438', '#f4bc8c', '#c07c50', '#a84c1c', '#e04038', '#9c1c3c', '#4888d0', '#28508c', '#6c2820', '#f8f8f0', '#904838', '#d8ccb0', '#e08840', '#a0acc8', '#fce0b4']
PAL_ZOO = ['#000000', '#100c18', '#302838', '#504860', '#d88438', '#8c6c50', '#b09070', '#e83048', '#ff7080', '#785030', '#f8f8f8', '#d8ccb8', '#f0c078', '#7078a8', '#a0a0a8', '#f8d848']
FK = {'.': 0, 'O': 1, 'S': 2, 's': 3, 'H': 4, 'R': 5, 'r': 6, 'B': 7, 'G': 8, 'h': 9, 'W': 10, 'l': 11, 'c': 12, 'y': 13, 'g': 14, 'L': 15}
ZK = {'.': 0, 'O': 1, 'D': 2, 'd': 3, 'T': 4, 'b': 5, 'B': 6, 'R': 7, 'P': 8, 'w': 9, 'W': 10, 'c': 11, 't': 12, 'v': 13, 'g': 14, 'Y': 15}


def jst(t, k):
    r = t.strip('\n').split('\n')
    w = max(map(len, r))
    return np.array([[k[c] for c in x.ljust(w, '.')] for x in r], np.uint8)
FR_IDLE = '''
.........OOOO.............
........OWWWWO............
.......OWWWWcWO...........
.......OWWWccgO...........
.......OOccggOOO..........
......OORRRRRROOOO........
.....ORRRRrRRRRRrrOO......
....ORRRRrRRRRRrRRRrO.....
....ORRRrRRRRRrRRRrrrO....
...ORRRrRRRRRrRRRRrrrO....
...ORRrRRRRRrRRRRrrrrrO...
..OOOOOOOOOOOOOOOOOOOOOO..
.OWWcWWcWWcWWcWWcggcggggO.
.OWWcWWcWWcWWcWWcggcggggO.
.OWccWccWccWccWccggcggggO.
..OOOOOOOOOOOOOOOOOOOOOO..
...OLHHHLSSLHHHHSSssHHO...
...OSSSSSSSSSSSSSSssHOOO..
..lSOWWOSSSOWWWOSSsHOSSSO.
.OOOOOWOSSSOOOWOSSsHOSbsO.
OLLLSOOSSSSSOOOSSSsHOSssO.
OLLSSSSSSSSSSSSSSshHHOOO..
OssSSSSSSSSSSSSSsHHHHO....
.OOssOHHHHHHHHHSsHHHHO....
...OOHyyyHHHHHHHHHHHHO....
...OHyyHHHHHHHHHHHHHHO....
...OHHOOOOOOHHHHHHHhhO....
...OHHHSSSSHHHHHHHhhhO....
...OHyHHHHHHHHHHHHhhhO....
....OHyyHHHHHHHHHhhhO.....
.....OHHHHHHHHHhhhhO......
......OOHHHHhhhhhOO.......
........OOOOOOOOO.........
'''.replace('b', 's')
DOG = '''
...OOO..................OOO...
..OvDDO................ODDdO..
..OvDDDO..............ODDDdO..
..OvTDDDO...OOOOOO...ODDDTdO..
..OvTTDDDOOODDDDDDOOODDDTTdO..
..OvTTDDDDDDDDDDDDDDDDDDTTdO..
...OvTDDDDDDDDDDDDDDDDDDTdO...
...OvDDDDDDDDDDDDDDDDDDDDDO...
....OvDDTTtDDDDDDDDtTTDDDO....
....OvDDTTTDDDDDDDDTTTDDdO....
....OvDDDDDDDDDDDDDDDDDDdO....
....ODDOOOOODDDDDDOOOOODdO....
....ODDOWOODDDDDDDDOOWODDO....
....ODDDWWDDDttttDDDWWDDdO....
.....ODTTDDttttttttDDTTDO.....
.....OTTTTttttttttttTTTTO.....
.....OTTTtttOOOOOOtttTTTO.....
......OTTttOOvvOOOOttTTO......
......OTTTttOOOOOOttTTTO......
.......OTTTtttOOtttTTTO.......
wwOOwwwwwwTTTTOOTTTTwwwwwOOwww
BBBBwBBBBBBTOOTTOOTBBBBBwBBBBB
bbbbbbbbbwOOTTTTTTOObbbbbbbbbb
OOOOOOOOOO.OTTttTTO.OOOOOOOOOO
............OTTTTO............
.............OOOO.............
'''
GOOSE = '''
.............OOOOOO...
...........OOOvvOOOO..
..........OOvvOOOOOOO.
.........OOOOOOOOOOOO.
....OOOOOOOWOOOOOOOOO.
..OOOvvOOOOOOOWWWOOOO.
.OOOOOOOOOOOOWWWWWOOO.
OOOOOOOOOOOOWWWWWWOOO.
.OOggOOOOOOOWWWWWgOOO.
...OOOOOOOOOWWWWgOOO..
........OOOOOWWgOOOO..
..........OOOOOOOOOO..
...........OOvOOOOO...
...........OOvOOOOO...
...........OOvOOOO....
..........OOvOOOOO....
..........OOvOOOO.....
..........OOvOOOO.....
..........OOvOOOO.....
..........OOvOOOO.....
..........OOvOOOOO....
..........OOvvOOOO....
...........OOvOOOOO...
...........OOvvOOOO...
............OOvOOOOO..
............OOvvOOOO..
...........OOWcOOOOOO.
..........OWWWccOOOOO.
.........OWWWWccccOOO.
'''


def rows(t):
    r = t.strip('\n').split('\n'); w = max(map(len, r))
    return [x.ljust(w, '.') for x in r]


def swap(t, at, new):
    """rows from `at` on, redrawn"""
    r = rows(t); w = len(r[0])
    for i, x in enumerate(new.strip('\n').split('\n')):
        x = x.ljust(w, '.')
        if at + i < len(r):
            r[at + i] = x
        else:
            r.append(x)
    return '\n'.join(r)


DOG = '\n'.join(rows(DOG))
DOG = swap(DOG, 19, '''
......DOTTTtttOOtttTTTOD......
''')
D_IDLE = swap(DOG, 19, '''
......DOTTTtttOOtttTTTOD......
.....DDDOTTTTOOTTTTOODDDD.....
.....DDDDOTTOTTOTTODDDDDD.....
......DDDDOTTTTTTODDDDDD......
........DDDOOOOOODDDDD........
''')
D_IDLE = '\n'.join(r for r in rows(D_IDLE)[:24])
D_PANT = swap(D_IDLE, 19, '''
......DOTTTtttOOtttTTTOD......
.....DDDOTTTOOOOOOTTTODDD.....
.....DDDDOTOPPPPPPOTODDDD.....
......DDDDOOPPRRPPOODDDD......
........DDDOPPRRPPODDD........
...........DOPPRPPOD..........
.............OPPPPO...........
..............OOOO............
''')
D_WOW = swap(D_IDLE, 0, '''
..OOO....................OOO..
..OvDO..................ODdO..
..OvDDO................ODDdO..
..OvTDDO..............ODDTdO..
..OvTTDDO...OOOOOO...ODDTTdO..
..OvTTDDDOOODDDDDDOOODDDTTdO..
...OvTDDDDDDDDDDDDDDDDDDTdO...
...OvDDDDDDDDDDDDDDDDDDDDDO...
....OvDTTTDDDDDDDDDDTTTDDO....
....OvDTTDOOOODDOOOODTTDdO....
....OvDDDOWWWWOOWWWWODDDdO....
....ODDDOWWWWWOOWWWWWODDdO....
....ODDDOWWOOWOOWOOWWODDDO....
....ODDDOWWOOWttWOOWWODDdO....
.....ODTTOWWWttttWWWOTTDO.....
''')
D_WOW = swap(D_WOW, 19, '''
......DOTTTtttOOtttTTTOD......
.....DDDOTTTOOOOOOTTTODDD.....
.....DDDDOTOwwwwwwOTODDDD.....
......DDDDOOwRRRRwOODDDD......
........DDDDOOOOOODDDD........
''')
D_STICK = DOG
D_STICK2 = swap(DOG, 0, '''
...OOO........................
..OvDDO.................OOOOO.
..OvDDDO..............OODDDDDO
..OvTDDDO...OOOOOO...ODDDDTTdO
..OvTTDDDOOODDDDDDOOODDDDTTOO.
..OvTTDDDDDDDDDDDDDDDDDDDOO...
''')
F_SIP = swap(FR_IDLE, 17, '''
...OSSSSSSSSSSSSSSssHOOO..
..lSOOOOSSSOOOOOSSsHOSSSO.
.OSSSSSSSSSSSSSSSSsHOSsO..
OLLLSSSSSSSSSSSSSSsHOSssO.
OLLSOOOOOOOOSSSSSshHHOOO..
OsSOgWWWcccgOSSSSsHHHHO...
.OOOgWWWcccgOOOHHsHHHHO...
...OgWWWcccgOggOHHHHHHO...
...OggggggggO.OgOHHHhhO...
...OORRRRROOO.OgOHHhhhO...
...ORRRRRRRrOOgOHHHhhhO...
...ORRRRRRRrrOOHHHhhhO....
....ORRRRRRrrOHHHhhhO.....
.....ORRRRrrrOHhhhOO......
......OOOOOOOOOOOO........
''')
F_CHEER = swap(FR_IDLE, 15, '''
..OOOOOOOOOOOOOOOOOOOOOO..
...OLOHHSLSSHHOSSSssHHO...
...OSSOOOSSSOOOSSSssHOOO..
..lSOWWWWOSOWWWWOSsHOSSSO.
.OLLOWOOWOSOWOOWOSsHOSsO..
OLLLOWOOWOSOWOOWOSsHOSssO.
OLLSSOOOOSSSOOOOSshHHOOO..
OssSSrrSSSSSSSrrSsHHHHO...
.OOsOHHHHHHHHHHHHHHHHHO...
...OHHOOOOOOOOOHHHHHHHO...
...OHHOWWWWWWWOHHHHHhhO...
...OHHOrrrrrrrOHHHHhhhO...
...OHHOrRRRRRrOHHHHhhhO...
....OHHOrRRRrOHHHHhhhO....
.....OHHOOOOOHHHHhhhO.....
......OOHHHHHhhhhhOO......
........OOOOOOOOOO........
''')
F_WET = swap(FR_IDLE, 0, '''
..........................
..........................
..........................
........OOOOOOO...........
......OORRrRRRrOOOOO......
.....ORRRrRRRRrRRrrOWWO...
....ORRRRrRRRRrRRRrOWWWO..
....ORRRrRRRRRrRRRrrOcgO..
...ORRRrRRRRRrRRRRrrrOgO..
...ORRRrRRRRRrRRRRrrrOO...
...ORRrRRRRRrRRRRrrrrrO...
..OOOOOOOOOOOOOOOOOOOOOO..
.OWWcWWcWWcWWcWWcggcggggO.
.OWWcWWcWWcWWcWWcggcggggO.
.OgccWccWccWccWccggcggggO.
.gOOOOOOOOOOOOOOOOOOOOOOg.
.g.OHHHHSLLSHHHHSSssHHO.W.
.W.OSSSSSSSSSSSSSSssHOOO..
..lSOOOOSSSOOOOOSSsHOSSSO.
.OLLSSSSSSSSSSSSSSsHOSsO..
OLLLSSSSSSSSSSSSSSsHOSssO.
OLLSSSSSSSSSSSSSSshHHOOO..
Oss'SSSSSSSSSSSSSsHHHHO...
.OWsOHHHHHHHHHSsHHHHHHO...
.W.OHHyHHHHHHHHHHHHHHHO...
...OHHHHOOOOOHHHHHHHhhO...
...OHHHOSSSSSOHHHHHhhhO...
...OHyHHHHHHHHHHHHHhhhO...
...OHWHyHHHHHWHHHHhhhO....
....OWHHWHHHHWHhhhhhO.....
....OWOHWHHHhWhhhOO.......
......O.OWOOOWOO..........
.........W...W............
'''.replace("'", 's'))
G_IDLE = GOOSE
G_HONK = '''
...............OOOOOO...
.............OOOvvOOOO..
............OOvvOOOOOOO.
.OO........OOOOOOOOOOOO.
OOvOO....OOOWOOOOOOOOOO.
.OOvvOOOOOOOOOOWWWOOOOO.
...OOOOOOOOOOOWWWWWOOOO.
....RRPPPRROOWWWWWWOOO..
...RPPPRRROOOWWWWWgOOO..
..OOORROOOOOOOWWWgOOO...
.OOOOOOOOO.OOOOWgOOOO...
..OOOO......OOOOOOOO....
............OOvOOOOO....
...........OOOvOOOO.....
...........OOvOOOOO.....
...........OOvOOOO......
..........OOvOOOOO......
..........OOvOOOOO......
..........OOvOOOO.......
..........OOvOOOO.......
..........OOvOOOOO......
..........OOvvOOOO......
...........OOvOOOOO.....
...........OOvvOOOO.....
............OOvOOOOO....
............OOvvOOOO....
...........OOWcOOOOOO...
..........OWWWccOOOOO...
.........OWWWWccccOOO...
'''
G_SNUB = '''
...................OO...
.................OOvOO..
........OOOOO..OOvvOOO..
......OOOvvOOOOOvOOOO...
.....OOvvOOOOOOOOOOO....
.....OOOOOOOOOOOOO......
....OOOOOOOWWWOOO.......
....OOOOOOWWWWWO........
....OOOOOWWWWWWO........
....OOOOOWWWWWO.........
.....OOOOWWWWOO.........
.....OOOOOWWOO..........
......OOOOOOOO..........
.......OOOOOOO..........
.......OOvOOOOO.........
........OOvOOOO.........
........OOvOOOO.........
.........OOvOOOO........
.........OOvOOOO........
.........OOvOOOO........
..........OOvOOOO.......
..........OOvvOOO.......
...........OOvOOOO......
...........OOvvOOO......
............OOvOOOO.....
............OOvvOOO.....
...........OOWcOOOOO....
..........OWWWccOOOO....
.........OWWWWccccOO....
'''

F_HEAVE = swap(FR_IDLE, 15, '''
..OOOOOOOOOOOOOOOOOOOOOO..
...OSHHOSLSOHHHSSSssHHO...
...OSSSSSLLSSSSSSSssHOOO..
..lSOOSSSSSSSOOSSSsHOSSSO.
.OOSSSOOSSOOOSSSSSsHOSsO..
OLLSOOSSSSSSSOOSSSsHOSssO.
OLLSSSSSSSSSSSSSSshHHOOO..
OssSSrrSSSSSrrrSSsHHHHO...
.OOsOHHHHHHHHHHHHHHHHHO...
...OHOOOOOOOOOOHHHHHHHO...
...OHOWOWWOWWOWOHHHHhhO...
...OHOWOWWOWWOWOHHHhhhO...
...OHHOOOOOOOOOHHHHhhhO...
....OHyyHHHHHHHHHHhhhO....
''')
# the dog from the side, hauling: teeth in the rope, ears flat with effort, eye on the job
D_HAUL = '''
...............OOOO.....
..............OvvDDOO...
........OOOOOOOTTDDDDO..
......OODDDDDDDOTDDDDO..
.....OvDDDDDDDDDOODDO...
.....OTTDDDDDDDDDDOO....
....ODDOODDDDDDDDDDDO...
OOOODDDWOODDDDDDDDDDDO..
OOvOttDDDDDDDDDDDDDDDDO.
OOOttttDDTTDDDDDDDDDDDO.
OOttttTTTTTTDDDDDDDDDDDO
.OWOWOWOTTTTDDDDDDDDDDDO
.OOOOOOOOTTDDDDDDDDDDDDO
.OtTTTTTTTDDDDDDDDDDDDDO
..OOTTTTTODDDDDDDDDDDDDO
....OOOOOODDDDDDDDDDDDO.
'''


def friend_pull(i):
    """0: everything he has, lying back on it, heels dug in. 1: reaching for the next armful"""
    M = dict(skin=(3, 3, 2, 15), wool=(6, 6, 5, 5), jean=(8, 8, 7, 7), boot=(9, 9, 4, 4), white=(14, 12, 10, 10))
    L = dict(skin=11, wool=6, jean=1, boot=1, white=14)
    m = lambda cx, cy, ang: Man(cx, cy, ang, -1, w=72, h=64, mats=M, lit=L, seam=dict(skin=3, wool=9, jean=1, boot=1, white=14))
    if i == 0:
        b = m(45, 48, -42)
        feet, arms, tilt, hd = ((27, 59.6), (22, 58.4)), ((36, 44), (40, 46)), 26, (0, -1.5)
    else:
        b = m(38, 42, 6)
        feet, arms, tilt, hd = ((36, 59.4), (24, 58.6)), ((58, 84), (74, 92)), 0, (1.5, .5)
    G = 59
    t = math.radians(b.ang)
    def own(px, py):                              # screen -> his own coordinates
        dx, dy = px - b.cx, py - b.cy
        return (dx * math.cos(t) + dy * math.sin(t)) * b.f, -dx * math.sin(t) + dy * math.cos(t)
    c = (0, -13)
    def arm(a, e, far):
        el = b.reach((c[0] + (1.5 if far else 0), c[1] + .4), a, 8.6); wr = b.reach(el, e, 8.4)
        k = dict(bias=-.4, hi=2) if far else {}
        b.paint([b.cap(c, el, 4.4, 3.6), b.cap(el, wr, 3.6, 2.9)], 'wool', **k)
        plaid(b)
        b.paint([b.cap(b.reach(wr, e, .8), b.reach(wr, e, 2.0), 3.0)], 'skin', **k)
        return b.at(*b.reach(wr, e, 2.0))
    def leg(px, py, far):
        f = own(px, py - 3.4)
        hip = (1.2 if far else -.4, 1.6)
        a, k_ = b.bend(hip, f)
        kn = b.reach(hip, a, 8.6); an = b.reach(kn, k_, 8.4)
        k = dict(bias=-.4, hi=2) if far else {}
        b.paint([b.cap(hip, kn, 5.0, 4.0), b.cap(kn, an, 3.9, 3.3)], 'jean', **k)
        q = b.at(*an)
        lean = 1.0 if i == 0 else 0.
        b.paint([(q[0], q[1], q[0] + .6, q[1] + 1.6, 3.6, 3.4), (q[0] + .6, q[1] + 1.6 , q[0] - 4.6, q[1] + 1.6 - 2.6 * lean, 2.9, 2.5)], 'boot', **k)
    def plaid(b):
        w = b.m == 'wool'
        yy, xx = np.mgrid[0:b.h, 0:b.w]
        u = (xx - b.cx) * math.cos(t) + (yy - b.cy) * math.sin(t); v = -(xx - b.cx) * math.sin(t) + (yy - b.cy) * math.cos(t)
        a_, b_ = np.floor(u / 2.6) % 3 == 0, np.floor(v / 2.6) % 3 == 0
        b.a[w & (a_ ^ b_)] = 6; b.a[w & a_ & b_] = 9
        b.a[w & ~a_ & ~b_] = 5
    far = arm(*arms[1], True)
    leg(*feet[1], True)
    leg(*feet[0], False)
    b.paint([b.cap((-.6, -2.0), (-.6, 1.0), 6.2)], 'jean', seamless=('jean',))
    b.paint([b.cap((-1.4, -4), (-.6, -13), 7.0, 6.4), b.cap((3.2, -5), (1.6, -9), 6.8, 6.0)], 'wool')
    plaid(b)
    near = arm(*arms[0], False) if i else None
    a = jst(F_HEAVE if i == 0 else FR_IDLE, FK)
    r, (qx, qy) = turn(a, -tilt * 0 + b.ang * .45 if i == 0 else 0, (14, 29))
    x, y = b.at(c[0] + hd[0], c[1] - 3.6)
    b.stamp(r, math.floor(x - qx), math.floor(y - qy))
    if i == 0:                                    # (his arms are straight out past his beard)
        near = arm(*arms[0], False)
    return b.a, near, far


def dog_pull(i):
    M = dict(fur=(2, 2, 2, 3), tan=(4, 4, 4, 12), dim=(1, 2, 2, 2))
    b = Cell(56, 40, mats=M, lit=dict(fur=13, tan=5, dim=1), seam=dict(fur=1, tan=5, dim=1))
    G = 36.5
    if i == 0:          # sat back on it, front legs out straight, backside nearly on the grass
        sh, hp = (28, 19), (42, 27)
        fr = ((20, G), (15, G - .8)); bk = ((34, G), (38, G)); head = (3, 6)
    else:               # up on all fours, coming forward for more
        sh, hp = (27, 17), (43, 17)
        fr = ((25, G), (18, G - 2)); bk = ((44, G), (39, G - 1.4)); head = (1, 6)
    def leg(p, q, kx, far, back=False):
        m = 'dim' if far else 'fur'
        mid = ((p[0] + q[0]) / 2 + kx, (p[1] + q[1]) / 2 + (1 if back else 0))
        b.paint([(p[0], p[1], mid[0], mid[1], 4.6 if back else 3.4, 2.4)], m)
        b.paint([(mid[0], mid[1], q[0], q[1] - 1.4, 2.0, 1.6), (q[0] + .4, q[1] - 1, q[0] - 2.4, q[1] - .8, 1.7, 1.4)], 'tan', bias=-.6 if far else 0, hi=2 if far else 3)
    leg(hp, bk[1], 5 if i == 0 else 3, True, True)
    leg(sh, fr[1], -1, True)
    # tail: up and hard at work
    tx, ty = hp[0] + 5, hp[1] - 2
    b.paint([(tx, ty, tx + 5, ty - (4 if i == 0 else 6), 2.0, 1.5), (tx + 5, ty - (4 if i == 0 else 6), tx + 4 + i * 1, ty - (9 if i == 0 else 8), 1.5, .9)], 'fur')
    b.paint([(sh[0], sh[1], hp[0], hp[1], 7.0, 6.6), (sh[0] - 1, sh[1] + 1, sh[0] - 1, sh[1] + 3, 6.6, 6.2)], 'fur')
    b.paint([(sh[0] - 4.6, sh[1] + 4, sh[0] - 3.4, sh[1] + 6.4, 2.4, 1.8)], 'tan', line=False)
    leg((hp[0], hp[1] + 1), bk[0], 5 if i == 0 else 3, False, True)
    leg((sh[0] - .5, sh[1] + 2), fr[0], -.6, False)
    b.tidy()
    a = jst(D_HAUL, ZK)
    b.stamp(a, head[0], head[1] - (0 if i == 0 else 1))
    return b.a, (head[0] + 1, head[1] + 12)


def rope(a, pts, light, dark, behind=True):
    """laid rope, 2 px thick, its twist showing"""
    n = 0
    last = None
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        k = max(1, int(abs(x1 - x0) * 2 + abs(y1 - y0) * 2))
        for j in range(k):
            t = j / k
            x, y = int(math.floor(x0 + (x1 - x0) * t)), int(math.floor(y0 + (y1 - y0) * t))
            if (x, y) == last:
                continue
            last = (x, y)
            n += 1
            for dy, c in ((-1, 1), (0, light if n % 3 else dark), (1, dark if n % 3 else light), (2, 1)):
                if 0 <= y + dy < a.shape[0] and 0 <= x < a.shape[1] and (a[y + dy, x] == 0 or (not behind and dy in (0, 1)) or (a[y + dy, x] == 1 and dy in (0, 1) and behind == 2)):
                    a[y + dy, x] = c


def sag(p, q, d, n=9):
    """from p to q, hanging d below the line in the middle"""
    return [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n + d * 4 * (i / n) * (1 - i / n)) for i in range(n + 1)]


# where they stand, on the screen: the ends of the rope have to meet
FEET_F, FEET_D = (212, 214), (180, 217)          # friend's 72 x 64 cell sits with (30, 62) there; the dog's with (30, 38)
ICE_END = (132, 190)


def rescue():
    """-> name -> (index image, its origin), friends hauling. Rope and all"""
    out = {}
    for i in range(2):
        f, near, far = friend_pull(i)
        d, mouth = dog_pull(i)
        F = np.zeros((72, 120), np.uint8); D = np.zeros((56, 120), np.uint8)
        F[4:68, 40:112] = f                       # 40 px of room for rope on the left
        D[4:44, 52:108] = d
        fo, do = (40 + 30, 4 + 62), (52 + 30, 4 + 38)
        M = (mouth[0] + 52 - do[0] + FEET_D[0], mouth[1] + 4 - do[1] + FEET_D[1])          # on the screen
        H = (near[0] + 40 - fo[0] + FEET_F[0], near[1] + 4 - fo[1] + FEET_F[1])
        fr = lambda p: (p[0] - FEET_F[0] + fo[0], p[1] - FEET_F[1] + fo[1])
        dr = lambda p: (p[0] - FEET_D[0] + do[0], p[1] - FEET_D[1] + do[1])
        if i == 0:
            rope(F, sag(fr((M[0] + 8, M[1])), fr(H), .6), 12, 11)
            rope(F, sag(fr(H), fr((H[0] + 7, H[1] + 13)), 1, 5) + [fr((H[0] + 3, H[1] + 17)), fr((H[0] - 4, H[1] + 18))], 12, 11)
            rope(D, sag(dr(ICE_END), dr(M), .4), 11, 5)
        else:
            rope(F, sag(fr((M[0] + 8, M[1])), fr(H), 8), 12, 11)
            rope(F, sag(fr(H), fr((H[0] + 5, H[1] + 16)), 1, 5) + [fr((H[0] - 1, H[1] + 21)), fr((H[0] - 7, H[1] + 20))], 12, 11)
            rope(D, sag(dr(ICE_END), dr(M), 11), 11, 5)
        out['haul%d' % i] = (F, fo)
        out['tug%d' % i] = (D, do)
    return out


PAL_FX = ['#000000', '#101030', '#ffffff', '#c8f4fc', '#80d8ec', '#3c98c4', '#206890', '#58f070', '#f8e840', '#f84830',
          '#981820', '#a0a8b8', '#785030', '#202030', '#f8e8c0', '#f8a030']
PAL_FAR = '#000000 #381838 #e0a478 #a86048 #402028 #e858a8 #a83880 #f8e8b0 #f890c8 #885038 #f8f8f8 #000000 #e8c060 #000000 #000000 #000000'.split()
PAL_ICE = ['#000000', '#ffffff', '#d8f8ff', '#a8e8f8', '#80ccec', '#64b4e0', '#4894cc', '#3878b0', '#183868', '#284878',
           '#c06078', '#884868', '#a8d8f0', '#6ca0d0', '#d8f4ff', '#a0a8b8']


# frames to a turn of each pose in the air (ev_dive.s pose_n); HALF: the other half are mirror images
AIR_N = dict(lay=24, tuck=12, pike=12, star=12, front=12, back=12)
HALF = ('star', 'front', 'back')


def build_diver():
    f = lambda n, b, x, y: frame(n, _pimg(b.a), x, y, b.hd, _pimg(b.front))
    for n, k in AIR_N.items():
        for i in range(k // 2 + 1 if n in HALF else k):
            f('%s%d' % (n, i), air(n, i * 360 / k), 42, 42)
    for i in range(8):
        f('run%d' % i, run(i), 36, 68)
    for n, b in ground().items():
        f(n, b, 36, 42 if n.startswith('topple') else 68)      # (tripping, he is already flying: held by the middle)
    for n, b in wet().items():                             # in the pond: origin on the water line, at the chest
        f(n, b, *((48, 38) if n.startswith('gasp') else (42, 42) if n == 'splat' else (36, 39)))
    for n, b in climb().items():
        f(n, b, 36, 68)
    for n, b in dry().items():
        f(n, b, b.w // 2, int(np.nonzero(b.a.any(1))[0].max()) + 1 if n.startswith('seal') else 68)
    frame('ice', ice_cube(), 30, 36)


def build_cast():
    for i, t in enumerate((0, 4, 8)):
        frame('raft%d' % i, raft(t), 48, 10 + RAFT_FEET)
    # heads over the blanket's edge: origins are where the blanket meets the neck
    for i, t in enumerate((FR_IDLE, F_SIP, F_CHEER, F_WET)):
        frame('friend%d' % i, _pimg(jst(t, FK)), 13, 32)
    for n, t in (('dog0', D_IDLE), ('dog1', D_PANT), ('dog2', D_WOW), ('dogup0', D_STICK), ('dogup1', D_STICK2)):
        frame(n, _pimg(jst(t, ZK)), 15, 24)
    for n, t in (('idle', G_IDLE), ('honk', G_HONK), ('snub', G_SNUB)):
        frame('goose_' + n, _pimg(jst(t, ZK)), 16, 29)
    for n, (a, o) in rescue().items():
        frame(n, _pimg(a), *o)


# the old brush, for water and the close-up
#        deep shade, shade, body, light
DIVER_M = dict(skin=(8, 3, 2, 12), trunk=(6, 6, 5, 15), hair=(4, 4, 4, 13), white=(14, 14, 10, 10), towel=(6, 6, 5, 15))
DIVER_R = dict(skin=11, trunk=6, hair=4, white=14, towel=6)


class Lit:
    """a cell of colour indices, with what each pixel is made of"""

    def __init__(self, w, h, mats=DIVER_M, rims=DIVER_R):
        self.w, self.h, self.mats, self.rims, self.deep = w, h, mats, rims, 8
        self.a = np.zeros((h, w), np.uint8)
        self.m = np.full((h, w), '', dtype=object)
        self.v = np.zeros((h, w), np.int8)
        self.y, self.x = np.mgrid[0:h, 0:w] + .5
        self.sun = SUN
        self.line, self.inner = 1, None         # outline colour; and between two forms

    def form(self, parts):
        """parts: (x0, y0, x1, y1, r0, r1) capsules melted together. Where two
        meet the nearer surface wins. -> mask, light"""
        z = np.zeros((self.h, self.w))
        val = np.full((self.h, self.w), -1.)
        for x0, y0, x1, y1, r0, r1 in parts:
            dx, dy = x1 - x0, y1 - y0
            t = np.clip(((self.x - x0) * dx + (self.y - y0) * dy) / (dx * dx + dy * dy or 1), 0, 1)
            ex, ey = self.x - x0 - t * dx, self.y - y0 - t * dy
            r = r0 + (r1 - r0) * t
            q = r * r - ex * ex - ey * ey
            zz = np.sqrt(np.clip(q, 0, None))
            k = (q > 0) & (zz > z)
            z[k] = zz[k]
            val[k] = ((ex * self.sun[0] + ey * self.sun[1] + zz * self.sun[2]) / r)[k]
        return z > 0, val

    def put(self, mask, val, mat, lo=0, hi=3, bias=0., rim=True, soft=()):
        lv = np.clip(np.digitize(val + bias, (-.30, .20, .80)), lo, hi).astype(np.int8)
        if rim:
            M = np.pad(mask, 1)
            up, dn, lf, rt = M[:-2, 1:-1], M[2:, 1:-1], M[1:-1, :-2], M[1:-1, 2:]
            ring = (up | dn | lf | rt) & ~mask
            sunny = ring & (dn | (lf if self.sun[0] else False)) & ~up & (~rt if self.sun[0] else True)          # above it, or to its right
            if soft:                                      # (hair grows out of skin: no line there)
                ring = ring & ~np.isin(self.m, soft)
                sunny = sunny & ring
            self.a[ring] = np.where(self.a[ring] == 0, self.line, self.inner or self.line)
            self.a[sunny] = self.rims[mat]
            self.m[ring] = 'line'
        self.a[mask] = np.array(self.mats[mat], np.uint8)[lv[mask]]
        self.m[mask] = mat
        self.v[mask] = lv[mask]

    def paint(self, parts, mat, **k):
        m, v = self.form(parts)
        self.put(m, v, mat, **k)
        return m

    def shade(self, mask, n=1, only=('skin',)):
        for mt in only:
            k = mask & (self.m == mt)
            self.v[k] = np.maximum(0, self.v[k] - n)
            self.a[k] = np.array(self.mats[mt], np.uint8)[self.v[k]]

    def ink(self, mask, c):
        self.a[mask] = c
        self.m[mask] = 'line'

    def seg(self, x0, y0, x1, y1, r=.5):
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((self.x - x0) * dx + (self.y - y0) * dy) / (dx * dx + dy * dy or 1), 0, 1)
        return np.hypot(self.x - x0 - t * dx, self.y - y0 - t * dy) < r

    def tidy(self):
        """a pixel that touches none of its own colour joins its neighbours"""
        for _ in range(2):
            a = np.pad(self.a, 1)
            nb = np.stack([a[:-2, 1:-1], a[2:, 1:-1], a[1:-1, :-2], a[1:-1, 2:]])
            lone = (nb != self.a).all(0) & np.isin(self.m, [k for k in self.mats if k != 'white'])
            for y, x in zip(*np.nonzero(lone)):
                c = [v for v in nb[:, y, x] if v > 1]
                if c:
                    self.a[y, x] = max(set(c), key=c.count)

    def unthread(self, c=7, n=5):
        """what an arm or a knee leaves of the waistband: under n pixels of it is only a twinkle"""
        seen = set()
        for y0, x0 in zip(*np.nonzero(self.a == c)):
            if (y0, x0) in seen:
                continue
            seen.add((y0, x0))
            part = [(y0, x0)]
            for y, x in part:
                for q in ((y + j, x + i) for j in (-1, 0, 1) for i in (-1, 0, 1)):
                    if q not in seen and 0 <= q[0] < self.h and 0 <= q[1] < self.w and self.a[q] == c:
                        seen.add(q)
                        part.append(q)
            if len(part) < n:
                for q in part:
                    self.a[q] = self.mats['trunk'][1]

    def cell(self):
        return _pimg(self.a)


# ------------------------------------------------------------------ splashes
# Drawn as whole bodies of water, light from the right: a wall with a lip hung
# between its peaks, tongues off the peaks, a bead on each. Nothing smaller than
# a bead comes loose, so a splash is one 64 x 64 thing and never a cloud of dots
N64 = 64
YY, XX = np.mgrid[0:64, 0:64] + .5
class Water:
    def __init__(s): s.a=np.zeros((N64,N64),int)
    def finger(s,x0,x1,h,r0,r1,tip=0,curl=0.,cols=(6,5,4,3,2),y0=63.5):
        """a tongue of water from (x0,y0) up h to x1, thick r0 to r1, a bead of radius tip on it; curl: the end bends over"""
        n=96; best=np.full((N64,N64),1e9); side=np.zeros((N64,N64)); rad=np.ones((N64,N64))
        for i in range(n+1):
            u=i/n
            px=x0+(x1-x0)*(u**1.7)+curl*max(0,u-.7)**2*11
            py=y0-h*(1-(1-u)**1.35)+abs(curl)*max(0,u-.78)**2*22
            r=r0+(r1-r0)*u**.5
            if tip and i==n: r=tip
            d=np.hypot(XX-px,(YY-py)*(1 if i==n else .8))/r
            m=d<best
            best[m]=d[m]; side[m]=((XX-px)*.86-(YY-py)*.5)[m]/r
        k=np.digitize(side,(-.62,-.15,.35,.74))
        c=np.array(cols)[k]
        s.a[best<1]=c[best<1]
    def blob(s,x,y,r,cols=(6,5,4,3,2),tall=1.):
        d=np.hypot(XX-x,(YY-y)/tall)/r
        side=((XX-x)*.7-(YY-y)*.8/tall)/r
        k=np.digitize(side,(-.6,-.1,.4,.8))
        c=np.array(cols)[k]
        s.a[d<1]=c[d<1]
    def wall(s,xs,ys,cols,streak=0,lip=(2,3),base=63.):
        """water standing up between the lip (a line through xs, ys) and the pond"""
        top=np.interp(XX[0],xs,ys)
        rnd=np.random.RandomState(streak)
        inn=(XX>=xs[0])&(XX<=xs[-1])&(YY>top[None,:])&(YY<base)
        v=np.interp(np.arange(N64),np.arange(0,N64+3,3),np.convolve(rnd.rand(N64//3+4),(.25,.5,.25),'same')[:len(np.arange(0,N64+3,3))])
        t=(YY-top[None,:])/np.maximum(1,base-top[None,:])
        k=np.digitize(v[None,:]*1.5-.1-t*.35,(.32,.55,.78))
        c=np.array(cols)[np.clip(k,0,len(cols)-1)]
        s.a[inn]=c[inn]
        for i,q in enumerate(lip):
            m=inn&(YY-top[None,:]<(1.1,2.3)[i])&(YY-top[None,:]>=(0,1.1)[i])
            s.a[m]=q
    def foam(s,x0,x1,r,seed,gap=None,cols=(4,3,2)):
        rnd=np.random.RandomState(seed); x=x0; L=[]
        while x<x1:
            u=(x-x0)/(x1-x0); rr=r*(.55+.55*math.sin(u*math.pi)**.7)*rnd.uniform(.8,1.2)
            if not(gap and gap[0]<x<gap[1]): L.append((x,rr))
            x+=max(1.8,rr*rnd.uniform(1.1,1.6))
        for x,rr in L:
            d=np.hypot(XX-x,(YY-(63.5-rr*.35))/.85); m=(d<rr)&(YY<64)
            side=((XX-x)*.45-(YY-(63.5-rr*.35)))/rr
            k=np.digitize(side,(-.25,.2)); c=np.array(cols)[k]; s.a[m]=c[m]
    def line(s,c=6):
        """an edge round what isn't white"""
        a=s.a; o=a==0
        n=np.zeros_like(o)
        for dy,dx in((0,1),(0,-1),(1,0),(-1,0)):
            b=np.roll(a,(dy,dx),(0,1)); 
            if dy==1:b[0]=0
            if dy==-1:b[-1]=0
            if dx==1:b[:,0]=0
            if dx==-1:b[:,-1]=0
            n|=(b>0)
        a[o&n]=c
        return s
def crown(w,pk,cols,seed,lip,ends,deep=.62,base=63.):
    """a wall of water with a lip hung between its peaks (x, y); ends = where it meets the pond"""
    P=[(ends[0],62)]+list(pk)+[(ends[1],62)]
    xs=[];ys=[]
    for (xa,ya),(xb,yb) in zip(P,P[1:]):
        lo=max(ya,yb); val=lo+(62-lo)*deep*.5 if lo<61 else 62
        for i in range(13):
            t=i/12
            if ya>=62: y=62-(62-yb)*t**2.4
            elif yb>=62: y=62-(62-ya)*(1-t)**2.4
            else:
                q=abs(2*t-1)**2.3; y=val+((ya if t<.5 else yb)-val)*q
            xs.append(xa+(xb-xa)*t+i*1e-4); ys.append(y)
    w.wall(xs,ys,cols,seed,lip,base)
W_BACK = (6,6,5,5)
W_FRONT = (5,4,4,3)
def spl0():
    w=Water()
    crown(w,[(22,50),(33,48),(43,49)], W_BACK, 1,(4,5),(15,50))
    w.finger(14,6,15,3.4,.9,1.7,y0=60); w.finger(50,60,17,3.4,.9,1.9,y0=60)
    w.finger(22,19,14,2.4,.8,1.5,y0=52); w.finger(43,47,16,2.4,.8,1.6,y0=51)
    crown(w,[(17,55),(27,54),(38,53),(48,55)], W_FRONT, 2,(2,3),(9,56))
    w.foam(9,57,3.4,1)
    return w.line()
def spl1():
    w=Water()
    crown(w,[(17,36),(26,31),(37,30),(47,35)], W_BACK, 3,(4,5),(12,52))
    w.finger(26,23,16,2.6,.8,1.7,y0=34); w.finger(37,40,18,2.6,.8,1.9,y0=33)
    w.finger(16,8,17,3.2,.9,2.0,y0=40); w.finger(48,57,19,3.4,.9,2.2,y0=39)
    crown(w,[(13,45),(23,42),(33,44),(43,41),(53,46)], W_FRONT, 4,(2,3),(6,60))
    w.finger(13,4,14,2.6,.8,1.9,-.3,y0=48); w.finger(23,20,13,2.4,.8,1.6,y0=45); w.finger(43,45,15,2.6,.8,1.7,y0=44); w.finger(53,60,12,2.6,.8,1.8,.2,y0=49)
    w.foam(5,60,4.0,2)
    return w.line()
def spl2():
    w=Water()
    crown(w,[(14,28),(25,22),(38,21),(50,27)], W_BACK, 5,(4,5),(8,56),.5)
    w.finger(25,20,16,2.8,.8,1.7,y0=26); w.finger(38,42,18,2.8,.8,2.0,y0=25)
    w.finger(14,7,15,3.2,.9,2.2,y0=32); w.finger(50,57,17,3.4,.9,2.3,y0=31)
    crown(w,[(9,40),(21,36),(33,39),(45,35),(56,41)], W_FRONT, 6,(2,3),(3,62),.5)
    w.finger(21,18,14,2.6,.8,1.8,y0=40); w.finger(45,48,16,2.6,.8,1.9,y0=39)
    w.blob(3.6,30,2.4,tall=1.2); w.blob(60,28,2.5,tall=1.2)
    w.blob(12,8,1.9,tall=1.2); w.blob(51,5,2.2,tall=1.2); w.blob(31,13,1.6,tall=1.2)
    w.foam(2,62,4.6,3)
    return w.line()
def spl3():
    w=Water()
    crown(w,[(12,44),(24,40),(42,39),(54,43)], W_BACK, 7,(4,5),(5,60),.5)
    w.finger(33,34,53,9,1.5,3.4)
    w.blob(4.5,36,2.4,tall=1.2); w.blob(60,33,2.6,tall=1.2)
    w.blob(13,24,2.2,tall=1.25); w.blob(54,20,2.4,tall=1.25); w.blob(24,9,2.0,tall=1.25); w.blob(45,8,1.8,tall=1.25)
    crown(w,[(9,52),(20,49),(32,51),(45,48),(57,52)], W_FRONT, 8,(2,3),(2,62),.5)
    w.foam(1,63,4.6,4)
    return w.line()
def spl4():
    w=Water()
    w.finger(33,35,41,9.5,1.7,0); w.blob(35.6,8,4.2,tall=1.2); w.blob(34.8,17,1.8,tall=1.4)
    w.blob(12,45,2.2,tall=1.2); w.blob(54,41,2.4,tall=1.2); w.blob(23,31,1.8,tall=1.2)
    crown(w,[(15,57),(27,55),(42,54),(53,57)], W_FRONT, 9,(2,3),(2,62),.6)
    w.foam(1,63,4.2,5)
    return w.line()
def spl5():
    w=Water()
    w.finger(33,34.5,22,9,1.6,0); w.blob(36.5,25,3.8,tall=1.2); w.blob(35.3,35,1.8,tall=1.4)
    w.blob(49,52,1.8,tall=1.2)
    w.foam(1,63,3.8,6)
    w.foam(22,46,4.4,9)
    return w.line()
def spl6():
    w=Water()
    w.finger(35,36,9,7,1.4,0); w.blob(36.8,47,2.6,tall=1.2)
    w.foam(0,63,2.9,7,gap=(18,27)); w.foam(26,46,3.2,8)
    return w.line()
def rip0():
    w=Water(); w.finger(32,33.4,30,4.6,.8,1.6); w.finger(28,22,11,2.8,.8,1.3); w.finger(37,43,15,2.8,.8,1.5); w.foam(22,43,2.6,1); return w.line()
def rip1():
    w=Water(); w.finger(32,33,20,4.4,.9,0); w.blob(33.8,33,2.1,tall=1.35); w.finger(38,43,7,2.8,.9,1.3); w.blob(20,52,1.5); w.foam(19,46,2.4,2); return w.line()
def rip2():
    w=Water(); w.finger(32,33,8,4.4,1,0); w.blob(33.5,48,1.8,tall=1.2); w.foam(16,49,2,3,gap=(22,27)); return w.line()
SPL = (spl0, spl1, spl2, spl3, spl4, spl5, spl6)          # a crown, its collapse, the column that comes back up the middle
RIP = (rip0, rip1, rip2)                                  # a clean entry: a needle and two slivers


# ------------------------------------------------------------ whose head it is
# tools/heads.py draws them, everybody in every pose. On the raft and at the ladder the sun's where it is for the rest
# of him. In the air a head is lit from in front: a hat keeps its colours upside down, and a quarter turn of the picture
# is a quarter turn of the head, so only 0-75 degrees are kept (ev_dive.s turns those for 90-165; the rest are flips).
AIR = dict(sun=(0., .16, 1.), ambient=-.22)
SQUARE = (0., -.84, 0.)                                   # facing us, the neck's pin is dead under the head
PO_, WHERE = [], {}


def _poses():
    P = heads.Pose
    for n, v in (('ow', [P(face='ow', left=True)]), ('look', [P()]), ('calm', [P(left=True)]), ('yellw', [P(face='yell', left=True)]), ('puffw', [P(face='puff', left=True)]),
                 ('yell', [P(turn=t, face='yell', **AIR) for t in range(0, 90, 15)]),
                 ('puff', [P(turn=t, face='puff', **AIR) for t in range(0, 90, 30)]),
                 ('star', [P(turn=t, face='yell', yaw=0, pin=SQUARE, **AIR) for t in range(0, 90, 30)]),
                 ('cool', [P(turn=t, yaw=0, pin=SQUARE, **AIR) for t in range(0, 90, 30)]),
                 ('back', [P(turn=t, yaw=180, pin=SQUARE, **AIR) for t in range(0, 90, 30)])):
        WHERE[n] = len(PO_), 90 // len(v)
        PO_.extend(v)


_poses()
KEPT = len(PO_)                                           # drawn; and from TURNED on they have a quarter-turned twin
TURNED = WHERE['yell'][0]
FACES = 3                                                 # reaction cards


def head_byte(turn, look, left):
    """what ev_dive.s wants to know: the pose, + $40 mirrored + $80 upside down"""
    if left or look == 'look':
        return WHERE[look + 'w' if left and look in ('yell', 'puff') else look][0]
    k, step = WHERE[look]
    q, r = divmod(int(round(turn / step)) * step % 360, 90)
    return k + r // step + (KEPT - TURNED if q & 1 else 0) | (0xC0 if q >= 2 else 0)


def person(i, art, cards):
    """one player's own data: three reaction cards; for each kept pose how many blocks and where; the blocks"""
    head, body, at = bytearray(), bytearray(), []
    for k, p in enumerate(PO_):
        b, pc = cut(_pimg(art[i, p]), 32, 32)
        assert len(b) <= 5, (heads.C.CAST[i].name, k, len(b))
        head += bytes([len(b)]) + bytes(v & 255 for xy in pc for v in xy).ljust(10, b'\0')
        body += frame_bytes(b)
        at.append(len(b))
    c = b''.join(frame_bytes([cards[i, n][y:y + 16, x:x + 16] for y in range(0, 64, 16) for x in range(0, 64, 16)]) for n in range(FACES))
    return bytes(c + head + b'\0' * (HEAD_LEN - len(head)) + body), len(body), sum(at[TURNED:]) * 128


HEAD_LEN = 256
assert KEPT * 11 <= HEAD_LEN


FAR = {}
#   O outline  P robe  p robe shade  L robe light  A sash  S skin  s skin shade  H hair  h hair light  W white  C can
FAR['a0'] = '''
......OOOO......
.....OHhhHO.....
....OHHHhHHO....
....OHHOOOHO....
...OHHSSSSHO....
...OHOSOSOSO....
...OHHSSSSSO....
...OHHOSsSO.....
...OHHOOOOO.....
...OHOPPLLPO....
...OOPPPLLLPO...
...OpPPAPLLPPO..
...OpPPPAPLPPO..
...OpPOPAPPOPPOO
...OpPOPAPPOPPSO
...OpPOPPPPPOOCO
...OOOAAAAAAOOCO
.....OpPPPLPOOO.
.....OpPPPLLO...
.....OpPPPLLO...
....OpPPPPLLPO..
....OpPPpPLLPO..
....OpPPpPPLPO..
....OpPPpPPLPO..
...OpPPPpPPLLPO.
...OpPPPpPPPLPO.
...OAAAAAAAAAAO.
...OOOOOOOOOOOO.
.....OsOOSSO....
.....OsO.OSO....
....OssO.OSSO...
....OOOO.OOOO...'''
FAR['a1'] = '''
..............OO
......OOOO...OCO
.....OHhhHO..OCO
....OHHHhHHO.OSO
....OHHOOOHOOPSO
...OHHSSSSHOPPO.
...OHOSOSOSOPPO.
...OHHSSSSSOPLO.
...OHHSOOSOPPLO.
...OHHOSSOPPLO..
...OHOPPLLPPO...
...OOPPPLLLO....
...OpPPAPLLO....
...OpPPPAPLO....
...OpPOPAPPO....
...OpPOPPPPO....
...OSOOAAAAAO...
...OOOpPPPLPO...
.....OpPPPLLO...
.....OpPPPLLO...
....OpPPPPLLPO..
....OpPPpPLLPO..
....OpPPpPPLPO..
....OpPPpPPLPO..
...OpPPPpPPLLPO.
...OpPPPpPPPLPO.
...OAAAAAAAAAAO.
...OOOOOOOOOOOO.
.....OsOOSSO....
.....OsO.OSO....
....OssO.OSSO...
....OOOO.OOOO...'''
FAR['b0'] = '''
................
.....OOOOOO.....
....OYYYYyYO....
...OYYYYYYyYO...
.OOOOAAAAAAOOOO.
OYYYYYYYYYYYYYYO
.OOOOOOOOOOOOOO.
....OSOSOSSHO...
....OSSSSSSHO...
.....OSOOSHO....
.....OOSSOO.....
....OPPLLPPO....
...OPPPLLLPPO...
..OPpPPLLLPPPO..
..OPpPPPLLPOPPO.
.OSPOpPAPLPOPPO.
OCOOOpPPAPPOPPO.
OCO.OpPPAPPOPPO.
OCO.OAAAAAAOSO..
.O..OpPPPLLOO...
....OpPPPLLPO...
....OpPPPLLPO...
....OpPPpPLPO...
....OpPPpPLPO...
...OpPPPpPLLPO..
...OpPPPpPPLPO..
...OAAAAAAAAAO..
...OOOOOOOOOOO..
.....OsO.OSO....
.....OsO.OSO....
....OssO.OSSO...
....OOOO.OOOO...'''
FAR['b1'] = '''
OO..............
OCO..OOOOOO.....
OCO.OYYYYyYO..O.
OSOOYYYYYYyYOOSO
OSOOOAAAAAAOOOSO
OPYYYYYYYYYYYYPO
OPOOOOOOOOOOOOPO
OPPOOSOSOSSHOPPO
.OPPOSSSSSSHOPLO
.OPPOSOOOSHOPPO.
..OPPOSOSOOPPLO.
..OPPPOOOPPPPO..
...OPPPLLLPPO...
....OpPLLLPO....
....OpPPLLPO....
....OpPAPLPO....
....OpPPAPPO....
....OpPPAPPO....
....OAAAAAAO....
....OpPPPLLO....
....OpPPPLLPO...
....OpPPPLLPO...
....OpPPpPLPO...
....OpPPpPLPO...
...OpPPPpPLLPO..
...OpPPPpPPLPO..
...OAAAAAAAAAO..
...OOOOOOOOOOO..
.....OsO.OSO....
.....OsO.OSO....
....OssO.OSSO...
....OOOO.OOOO...'''
FARCH = dict(O=1, S=2, s=3, H=4, P=5, p=6, A=7, L=8, h=9, W=10, C=10, Y=12, y=7)


# ---------------------------------------------------------------- small stuff
DIG = {'0': '.####. ##..## ##..## ##..## ##..## ##..## ##..## ##..## .####.',
       '1': '..##.. .###.. ..##.. ..##.. ..##.. ..##.. ..##.. ..##.. .####.',
       '2': '.####. ##..## ....## ....## ...##. ..##.. .##... ##.... ######',
       '3': '.####. ##..## ....## ....## ..###. ....## ....## ##..## .####.',
       '4': '...##. ..###. .####. ##.##. ##.##. ###### ...##. ...##. ...##.',
       '5': '###### ##.... ##.... #####. ....## ....## ....## ##..## .####.',
       '6': '.####. ##..## ##.... ##.... #####. ##..## ##..## ##..## .####.',
       '7': '###### ....## ....## ...##. ...##. ..##.. ..##.. ..##.. ..##..',
       '8': '.####. ##..## ##..## ##..## .####. ##..## ##..## ##..## .####.',
       '9': '.####. ##..## ##..## ##..## .##### ....## ....## ##..## .####.'}
ARM = '''
....OOOO........
...OBBBBO.......
..OBcBBBBO......
..OBcBBBBBO.....
..OBBBBOOBO.....
..OGBBBBOBO.....
...OWWcWWcO.....
...OWWcWWcgO....
....OrRRrRRO....
....OrrrrrrrrO..
.....ORRrRRrRRO.
.....ORRrRRrRRrO
......OrrrrrrrrO
.......ORRrRRrRO
........OORRrRRO
..........OOOOO.'''
WING = '''
.....OO.OO.OO...
....ObBObBObBO..
....ObBObBObBO..
....ObBObBObBO..
....OwbBwbBwbO..
....OwbbBbbBbO..
....OwbbbbBbBO..
....OOwbbbbbBcO.
.....OwwbbbbBBcO
.....OOwwbbbbBcO
......OOwwbbbBBO
.......OOwwbbbBO
........OOOwwbBO
..........OOOOO.'''
def flung(k):
    """the towel on its way out of the picture, hem first: 0 streaming, 1 crumpling. In the diver's own colours"""
    w = (32, 16)[k]
    y, x = np.mgrid[0:16, 0:w] + .5
    if k == 0:
        mid, half = 7.6 + 2.0 * np.sin(x * .27 + .5), 5.0 - 3.2 * np.clip((x - 21) / 11, 0, 1) ** 1.6 - 1.2 * np.clip((3 - x) / 3, 0, 1)
        fold = np.sin(x * .62 - (y - mid) * .34 + .4)
        band = (np.abs(x + (y - mid) * .22 - 6) < 1.3) | (np.abs(x + (y - mid) * .22 - 14.5) < 1.3)
        m = (np.abs(y - mid) < half) & (x > 1.2) & (x < w - 1)
    else:
        a, r = np.arctan2(y - 8, x - 8), np.hypot((x - 8) / 1.12, y - 8)
        m = r < 5.3 + .9 * np.sin(a * 3 + 1.1)
        fold = np.sin(x * .8 + y * .55 + 1.2)
        band = np.abs(x * .72 + y * .7 - 11.6 + .06 * (x - 8) ** 2) < 1.3
    o = np.where(fold > .62, 15, np.where(fold < -.55, 5, 6))
    o = np.where(band & (fold > -.55), 7, o)
    M = np.pad(m, 1)
    edge = m & ~(M[:-2, 1:-1] & M[2:, 1:-1] & M[1:-1, :-2] & M[1:-1, 2:])
    return np.where(edge, 1, np.where(m, o, 0)).astype(np.uint8)


SMALL = {}          # name -> (tile from the sheet's first, w, h)
SHEET_H = 112


def small():
    im = Image.new('P', (128, SHEET_H), 0)
    d = ImageDraw.Draw(im)

    def at(name, x, y, w, h):
        SMALL[name] = ((y // 8) * 16 + x // 8, w, h)
        return x, y

    def art(name, x, y, rows, key):
        at(name, x, y, 8, 8)
        for yy, r in enumerate(rows.split()):
            for xx, c in enumerate(r):
                if c in key:
                    im.putpixel((x + xx, y + yy), key[c])
    for i in range(10):
        x, y = at('dig%d' % i, i * 8, 0, 8, 16)
        for yy, r in enumerate(DIG[str(i)].split()):
            for xx, c in enumerate(r):
                if c == '#':
                    im.putpixel((x + 1 + xx, y + 3 + yy), 9)
        a = np.asarray(im)[y:y + 16, x:x + 8]
        for yy in range(3, 13):                     # a drop shade on the red
            for xx in range(1, 8):
                if a[yy - 1, xx - 1] == 9 and a[yy, xx] == 0 and yy < 13:
                    im.putpixel((x + xx, y + yy), 10)
    # half a score card; the whole card half turned; and edge on
    x, y = at('card', 80, 0, 16, 16)
    d.rectangle([x, y, x + 11, y + 15], fill=1)
    d.rectangle([x, y + 1, x + 10, y + 14], fill=14)
    d.rectangle([x, y + 1, x + 10, y + 11], fill=2)
    im.putpixel((x + 11, y), 0)
    im.putpixel((x + 11, y + 15), 0)
    x, y = at('card2', 96, 80, 16, 16)
    d.polygon([(x + 2, y + 1), (x + 13, y), (x + 13, y + 15), (x + 2, y + 14)], fill=1)
    d.polygon([(x + 3, y + 2), (x + 12, y + 1), (x + 12, y + 14), (x + 3, y + 13)], fill=14)
    d.polygon([(x + 3, y + 2), (x + 12, y + 1), (x + 12, y + 11), (x + 3, y + 10)], fill=2)
    d.rectangle([x + 7, y + 4, x + 8, y + 9], fill=9)
    d.line([x + 9, y + 5, x + 9, y + 9], fill=10)
    x, y = at('card3', 112, 80, 8, 16)
    d.rectangle([x + 1, y, x + 6, y + 15], fill=1)
    d.rectangle([x + 2, y + 1, x + 4, y + 14], fill=2)
    d.rectangle([x + 5, y + 1, x + 5, y + 14], fill=14)
    x, y = at('stick', 96, 0, 8, 8)
    d.rectangle([x + 2, y, x + 5, y + 7], fill=1)
    d.rectangle([x + 3, y, x + 4, y + 7], fill=12)
    x, y = at('can', 104, 0, 8, 16)                 # one can of lager
    d.rectangle([x + 1, y + 2, x + 6, y + 12], fill=1)
    d.rectangle([x + 2, y + 3, x + 5, y + 11], fill=8)
    d.rectangle([x + 2, y + 2, x + 5, y + 3], fill=11)
    d.rectangle([x + 2, y + 6, x + 5, y + 8], fill=2)
    d.line([x + 5, y + 4, x + 5, y + 11], fill=15)
    x, y = at('cooler', 112, 0, 16, 16)
    d.rectangle([x, y + 4, x + 15, y + 15], fill=1)
    d.rectangle([x + 1, y + 8, x + 14, y + 14], fill=9)
    d.line([x + 1, y + 14, x + 14, y + 14], fill=10)
    d.rectangle([x + 1, y + 5, x + 14, y + 7], fill=2)
    d.rectangle([x + 6, y + 9, x + 9, y + 12], fill=2)
    d.line([x + 3, y + 3, x + 12, y + 3], fill=11)
    # buttons: arrows and A, lit and waiting
    for i, lit in enumerate((1, 0)):
        for j, kind in enumerate(('arrow', 'abut')):
            x, y = at('%s%d' % (kind, lit), i * 16 + j * 32, 16, 16, 16)
            d.ellipse([x, y, x + 15, y + 15], fill=1)
            d.ellipse([x + 1, y + 1, x + 14, y + 13], fill=(8 if kind == 'arrow' else 9) if lit else 6)
            d.arc([x + 1, y + 1, x + 14, y + 13], 190, 330, fill=2 if lit else 5)
            c = (1 if kind == 'arrow' else 2) if lit else 4
            if kind == 'arrow':
                d.polygon([(x + 5, y + 3), (x + 11, y + 7), (x + 5, y + 11)], fill=c)
            else:
                for yy, r in enumerate('..##.. .####. ##..## ##..## ###### ##..## ##..## ##..##'.split()):
                    for xx, ch in enumerate(r):
                        if ch == '#':
                            im.putpixel((x + 5 + xx, y + 3 + yy), c)
    x, y = at('flash', 64, 16, 16, 16)
    d.polygon([(x + 7, y), (x + 9, y + 6), (x + 15, y + 8), (x + 9, y + 9), (x + 8, y + 15), (x + 6, y + 9), (x, y + 7), (x + 6, y + 6)], fill=2)
    d.rectangle([x + 6, y + 6, x + 9, y + 9], fill=2)
    K = {'w': 2, 'c': 3, 'b': 4, 'm': 5, 'd': 6, 'k': 1, 'g': 7, 'y': 8, 'r': 9, 'R': 10, 's': 11, 'B': 12, 'o': 15}
    y0 = 32
    items = [('drop3', '...d.... ..dcd... ..dwcd.. .dwccbd. .dwccbd. .dccbbd. ..dbbd.. ...dd...'),
             ('drop2', '........ ...d.... ..dwd... ..dcbd.. ..dcbd.. ...dd... ........ ........'),
             ('drop1', '........ ........ ........ ...ww... ...cb... ........ ........ ........'),
             ('spark', '...w.... ...w.... ..wcw... wwcwcww. ..wcw... ...w.... ...w.... ........'),
             ('bubble', '........ ..bbb... .b...b.. .bw..b.. .b...b.. ..bbb... ........ ........'),
             ('bubbles', '........ ........ ...bb... ..bw.b.. ..b..b.. ...bb... ........ ........'),
             ('puffs', '........ ........ ...ww... ..wwwc.. ..wwcc.. ...cc... ........ ........'),
             ('shard', '...k.... ..kwk... .kwck... kwccbk.. .kcbbk.. ..kbk... ...k.... ........'),
             ('good', '...kk... ..kggk.. .kgwggk. kgwggggk kggggggk .kggggk. ..kggk.. ...kk...'),
             ('okay', '........ ..kkkk.. .kywyyk. .kwyyyk. .kyyyyk. .kyyyyk. ..kkkk.. ........'),
             ('bad', 'kk....kk krkkkkrk .krrrrk. ..krrk.. ..krrk.. .krrrrk. krkkkkrk kk....kk'),
             ('fly0', '........ .w...w.. ..w.w... ...k.... ..kkk... ...k.... ........ ........'),
             ('fly1', '........ ........ ........ .wwkww.. ..kkk... ...k.... ........ ........'),
             ('brr', '.w...... w....... .w...... ..w..... .w...... w....... .w...... ..w.....'),
             ('foam', '........ ........ ........ ..wwww.. wwccccww cc....cc ........ ........')]
    for i, (n, rows) in enumerate(items):
        art(n, (i % 16) * 8, y0, rows, K)
    big = lambda n, x, y, w, h, rows: (art(n, x, y, rows, K), at(n, x, y, w, h))
    # a crest running outward, young and old
    big('loon', 80, 16, 16, 16, '................ ................ ..........mmm... .........mkkkm.. .........kkrkkss. .........kkkkk... .........wkwkm... ....mmmm.kkkkm... '
        '..mmkwkkmwwwkm.. .mkwkkwkkwwwk... mkkwkwkwkkwwk... kwkkwkkwkwwwm... .kkwkkwkkwwm.... cwwccwwwcccwwc.. ..c.wwc..cw.c... ................')
    big('wave0', 96, 16, 16, 16, '................ '*8 + '......www....... ....wwcccww..... ..wwccbbbccww... .wccbbbmbbbbcww. wccbbmmmmmbbbccw cbbmm..mmm..mbbc bmm........mmbb ................')
    big('wave1', 112, 16, 16, 16, '................ '*11 + '.....wwww....... ...wccbbccww.... .wccbmmmmbbcw... cbmm......mmbcww ................')
    # the foam ring a splash leaves: its ends and its long sides, whole and breaking up
    for i, (n, rows) in enumerate((('ring0', '...cwwww .cwwccb. cwwb.... wwb..... cwb..... .cwwb... ..cwwwcb ....ccww'),
                                   ('ring1', 'wwwwcwww bccbbccb ........ ........ ........ ........ ........ ........'),
                                   ('ring4', '.wwcww.. bccb.cb. ........ ........ ........ ........ ........ ........'),
                                   ('ring2', '....cw.. ..cw.... .cb..... cw...... cb...... ........ ..cwb... ....cc.w'),
                                   ('ring5', 'ww..cww. .bb..cb. ........ ........ ........ ........ ........ ........'),
                                   ('ring3', '.w...cw. ........ ........ ........ ........ ........ ........ ........'))):
        art(n, i * 8, 40, rows, K)
    # letting go: a bar that goes green, with gold in the middle of the green (ev_dive.s GREEN_1...: x = 48 - frames / 1.5)
    at('gauge', 48, 40, 48, 8)
    bar = np.zeros((8, 48), int)
    bar[0:8, 0:48] = 1
    bar[1:7, 1:47] = 6
    bar[2:6, 2:46] = 13
    for x in range(4, 24, 4):                       # ticks, closer to it all the time
        bar[3:5, x] = 6
    for x0, x1, c, hi in ((25, 40, 7, 3), (31, 35, 8, 2)):
        bar[1:7, x0:x1] = c
        bar[1, x0:x1] = hi
        bar[6, x0:x1] = 5 if c == 7 else 15
    bar[1:7, (24, 40)] = 1
    bar[2:6, 41:46] = 10                            # and too late
    bar[(0, 0, 7, 7), (0, 47, 0, 47)] = 0
    for yy in range(8):
        for xx in range(48):
            im.putpixel((48 + xx, 40 + yy), int(bar[yy, xx]))
    art('needle', 96, 40, '.kkkkk.. kwwwwyk. .kwwyk.. .kwwyk.. ..kwk... ..kwk... ..kwk... ...k....', K)
    art('down', 104, 40, '.kkkkkk. .kwwwwk. kkwwwwkk kwwwwwwk .kwwwwk. ..kwwk.. ...kk... ........', K)
    big('ripple', 112, 96, 16, 16, '................ ................ ................ ................ ................ ................ ................ ................ '
        '................ ................ ................ ........wwc..... wwwwwwwwcccww... ccccwwwb....bcw. bbbbbb.....bcwc. .....ccwwwwcb...')
    # the judges' grips
    def typed(name, x, y, w, h, t, k):
        at(name, x, y, w, h)
        for yy, r in enumerate(t.strip('\n').split('\n')):
            for xx, c in enumerate(r):
                if c != '.':
                    im.putpixel((x + xx, y + yy), k[c])
    typed('arm', 32, 80, 16, 16, ARM, FK)
    typed('wing', 96, 48, 16, 16, WING, ZK)
    for i, (x, w) in enumerate(((32, 32), (64, 16))):
        at('flung%d' % i, x, 96, w, 16)
        for (yy, xx), c in np.ndenumerate(flung(i)):
            if c:
                im.putpixel((x + xx, 96 + yy), int(c))
    # the chrome ladder: two hoops and what's under the water, 24 x 64
    x, y = at('ladder', 0, 48, 24, 64)
    big = Image.new('P', (24 * 4, 64 * 4), 0)
    b = ImageDraw.Draw(big)
    for ox, c, c2 in ((8, 8, 15), (0, 7, 2)):              # (in the raft's colours: the far hoop in shade)
        for wdt, col, sh in ((15, 1, 0), (8, c, 0), (3, c2, 2)):
            b.arc([(ox + 1) * 4 + sh, 3 * 4, (ox + 14) * 4 + sh, 17 * 4], 180, 360, fill=col, width=wdt if col != 1 else 16)
            b.line([(ox + 2.6) * 4 + sh, 10 * 4, (ox + 2.6) * 4 + sh, 28 * 4], fill=col, width=wdt)
            b.line([(ox + 12.4) * 4 + sh, 10 * 4, (ox + 12.4) * 4 + sh, 62 * 4], fill=col, width=wdt)
    for yy in (36, 45, 54):
        b.line([12.4 * 4, yy * 4, 20.4 * 4, (yy - 1) * 4], fill=1, width=14)
        b.line([12.4 * 4, yy * 4, 20.4 * 4, (yy - 1) * 4], fill=6, width=7)
    f = Figure(24, 64)
    f.img = big
    im.paste(f.cell(outline=False), (x, y))
    # friends on the far bank, in towels, with a drink: 16 x 24, two frames each
    for i in range(4):
        x, y = at('far%d' % i, 32 + i * 16, 48, 16, 32)
        for yy, r in enumerate(FAR[('a0', 'a1', 'b0', 'b1')[i]].split()):
            for xx, c in enumerate(r):
                if c != '.':
                    d.point((x + xx, y + yy), FARCH[c])
    return im


# ---------------------------------------------------------------- packing
def lz(data):
    """LZ4-shaped, for ev_dive.s lz_unpack: token (literals:4, match-4:4), 15 =
    more bytes follow (255 = and more); literals; 16-bit distance, 0 = the end.
    Parsed backwards from the end, so every match is the one that pays"""
    data = bytes(data)
    n = len(data)
    table = {}
    long_, far = [0] * n, [0] * n
    for i in range(n):
        k = data[i:i + 4]
        if len(k) < 4:
            break
        c = table.setdefault(k, [])
        best = dist = 0
        for j in reversed(c[-600:]):
            if best and data[i + best:i + best + 1] != data[j + best:j + best + 1]:
                continue
            m = 4
            while i + m < n and data[j + m] == data[i + m] and m < 4000:
                m += 1
            if m > best:
                best, dist = m, i - j
                if m >= 200:
                    break
        long_[i], far[i] = best, dist
        c.append(i)
    cost, step = [0] * (n + 1), [0] * n
    for i in range(n - 1, -1, -1):
        b, s = cost[i + 1] + 1.004, 1
        for m in range(4, long_[i] + 1) if long_[i] < 64 else (long_[i], *range(4, 40)):
            v = cost[i + m] + 3 + (0 if m < 19 else 1 + (m - 19) // 255)
            if v < b:
                b, s = v, m
        cost[i], step[i] = b, s
    out_ = bytearray()

    def ext(v):
        while v >= 255:
            out_.append(255)
            v -= 255
        out_.append(v)

    def emit(lits, m, dist):
        a, b = len(lits), max(0, m - 4)
        out_.append(min(a, 15) << 4 | min(b, 15))
        if a >= 15:
            ext(a - 15)
        out_.extend(lits)
        out_.extend((dist & 255, dist >> 8))
        if dist and b >= 15:
            ext(b - 15)
    i = lit = 0
    while i < n:
        if step[i] == 1:
            i += 1
        else:
            emit(data[lit:i], step[i], far[i])
            i += step[i]
            lit = i
    emit(data[lit:], 4, 0)
    return bytes(out_)


def unlz(p):
    o = bytearray()
    i = 0
    while True:
        t = p[i]
        i += 1

        def num(v):
            nonlocal i
            if v == 15:
                while True:
                    e = p[i]
                    i += 1
                    v += e
                    if e != 255:
                        break
            return v
        a = num(t >> 4)
        o += p[i:i + a]
        i += a
        dist = p[i] | p[i + 1] << 8
        i += 2
        if not dist:
            return bytes(o)
        for _ in range(num(t & 15) + 4):
            o.append(o[-dist])


# Where the frames go. ev_dive.s has two pieces of RAM to unpack into: all of $7F from $3000, and $7E from $2800, which
# starts with its tables, a corner for the ice, one player's three cards, and their heads, kept and turned
RAM_A, ROOM_A = 0x7F3000, 0xD000
HX = 0x7E2800                   # tables
ICEHD = HX + 0x500
CARDS = ICEHD + 1024            # one player's data, as person() has it: cards,
HEAD0 = CARDS + FACES * 2048    # HEAD_LEN bytes of where the blocks go, then the blocks
RAW = ('spl', 'rip', 'ice', 'raft', 'friend', 'dog', 'dogup', 'goose_idle', 'goose_honk', 'goose_snub', 'haul', 'tug',
       'gasp', 'flail', 'slip', 'seal', 'trot', 'shiver', 'splat', 'front', 'topple', 'crouch', 'spring')        # not unpacked: sent as they are, out of ROM
STATIC = 288                            # first small-stuff tile
BINS = ('GFX_DIVE', 'GFX2_DIVE', 'GFX3_DIVE', 'HEAD0_DIVE', 'HEAD1_DIVE', 'HEAD2_DIVE', 'HEAD3_DIVE', 'HEAD4_DIVE')


def pack_banks(items):
    """name -> bytes, biggest first into the 32 KB banks -> name: (bank, offset); writes dive_0.bin..."""
    bins, at = [bytearray() for _ in BINS], {}
    if os.environ.get('SIZES'):
        import collections
        c = collections.Counter()
        for n, d in items.items():
            c[n.rstrip('0123456789')] += len(d)
        print(sum(c.values()), 'of', 0x8000 * len(BINS), dict(c))
    for n, d in sorted(items.items(), key=lambda q: -len(q[1])):
        k = next((k for k, b in enumerate(bins) if len(b) + len(d) <= 0x8000), None)
        assert k is not None, 'POLAR DIVE: no bank has room for %s (%d bytes); free: %s' % (n, len(d), [0x8000 - len(b) for b in bins])
        at[n] = k, len(bins[k])
        bins[k] += d
    for k, b in enumerate(bins):
        out('dive_%d.bin' % k, bytes(b))
    return at, [0x8000 - len(b) for b in bins]


def build():
    FRAMES.clear()
    HEADS.clear()
    SMALL.clear()
    ts, m1, m2, bgpal, scene = build_bg()
    build_diver()
    build_cast()
    for i, f in enumerate(SPL):
        frame('spl%d' % i, _pimg(f().a), 32, 64)
    for i, f in enumerate(RIP):
        frame('rip%d' % i, _pimg(f().a), 32, 64)
    sm = small()
    every = range(heads.N)
    art = heads.render([(i, p) for i in every for p in PO_])
    cards = heads.snapshots(FACES)
    items = {}
    folk = [person(i, art, cards) for i in every]
    for i, (d, *_ ) in enumerate(folk):
        items['who%d' % i] = lz(d)
        assert unlz(items['who%d' % i]) == d
    ram_b = HEAD0 + HEAD_LEN + max(a + b for _, a, b in folk)           # from here up there's room for bodies again
    room = (ROOM_A, 0x7F0000 - ram_b)
    ram = [bytearray(), bytearray()]
    lines, tab = [], []
    for n, blocks, pcs, im, o in FRAMES:
        b = frame_bytes(blocks)
        fam = n.rstrip('0123456789')
        if n == 'raft0':                                      # level, it's in the backdrop: only the map changes
            tab.append((n, '0', '0', 8))
        elif fam in RAW:
            items['f_' + n] = b
            tab.append((n, '.loword(dv_f_%s)' % n, '^dv_f_' + n, len(blocks)))
        else:
            w = 0 if len(ram[0]) + len(b) <= room[0] else 1
            tab.append((n, '$%04X' % ((RAM_A, ram_b)[w] + len(ram[w]) & 0xFFFF), '$%02X' % ((RAM_A, ram_b)[w] >> 16), len(blocks)))
            ram[w] += b
        lines.append('pc_%s: .word %s' % (n, ', '.join('%d,%d' % (x & 0xFFFF, y & 0xFFFF) for x, y in pcs)))
    build.note = 'RAM %d of %d + %d of %d' % (len(ram[0]), room[0], len(ram[1]), room[1])
    assert len(ram[1]) <= room[1], build.note
    square = 'pc_square: .word ' + ', '.join('%d,%d' % (x - 32 & 0xFFFF, y - 32 & 0xFFFF) for y in range(0, 64, 16) for x in range(0, 64, 16))
    lines.append(square)
    for i in range(FACES):
        tab.append(('face%d' % i, '$%04X' % (CARDS + i * 2048 & 0xFFFF), '$7E', 16))
    tab.append(('icehd', '$%04X' % (ICEHD & 0xFFFF), '$7E', 8))                   # the head in the ice, and the light on it
    gl, gpc = cut(glare(), 30, 36)
    assert len(gl) == GLARE, len(gl)
    items['glare'] = frame_bytes(gl)
    inc = ['; made by tools/art_dive.py']
    for i, (n, *_ ) in enumerate(tab):
        inc.append('FR_%s = %d' % (n.upper(), i))
    for k in range(0, len(tab), 8):
        inc.append(('fr_src:  ' if not k else '         ') + '.word ' + ', '.join(t[1] for t in tab[k:k + 8]))
    for k in range(0, len(tab), 8):
        inc.append(('fr_bank: ' if not k else '         ') + '.byte ' + ', '.join(t[2] for t in tab[k:k + 8]))
    inc.append('fr_n:    .byte ' + ', '.join('%d' % c for *_, c in tab))
    inc.append('fr_pc:   .addr ' + ', '.join('pc_square' if n.startswith('face') else 'pc_glare' if n == 'icehd' else 'pc_' + n for n, *_ in tab))
    inc.append('pc_glare: .word ' + ', '.join('%d,%d' % (x & 0xFFFF, y & 0xFFFF) for x, y in gpc))
    inc += lines
    # whose frames want a head: where, which, and how many of the body's blocks go over it
    withs = [n for n, *_ in tab if n in HEADS]
    assert withs == [n for n, *_ in tab[:len(withs)]] and tab[len(withs)][0] == 'ice'
    for k, f in (('hd_x', lambda h: h[0] & 255), ('hd_y', lambda h: h[1] & 255), ('hd_k', lambda h: head_byte(*h[2:5])), ('hd_nf', lambda h: h[5])):
        for q in range(0, len(withs), 24):
            inc.append((k + ':' if not q else '').ljust(8) + '.byte ' + ', '.join('%d' % f(HEADS[n]) for n in withs[q:q + 24]))
    inc += ['HD_KEPT = %d' % KEPT, 'HD_TURNED = %d' % TURNED, 'HD_ALL = %d' % (KEPT * 2 - TURNED), 'HX = $%06X' % HX, 'CARDS = $%06X' % CARDS, 'ICEHD = $%06X' % ICEHD,
            'HEAD0 = $%06X' % HEAD0, 'HEADB = $%06X' % (HEAD0 + HEAD_LEN), 'RAM_B = $%06X' % ram_b, 'N_GLARE = %d' % GLARE, 'ICE_HX = %d' % (ICE_PIN[0] - 30), 'ICE_HY = %d' % (ICE_PIN[1] - 36 & 0xFFFF)]
    # what the six cycling glint colours run through (twice over, backwards)
    for n, (lo, mid, hi) in (('near', (WATERPAL[4], WATERPAL[3], WATERPAL[2])), ('far', (HUE['a2'], HUE['a3'], HUE['a4']))):
        lv = [mid, hi, hi, mid, lo, lo]
        w = [int.from_bytes(pal_bytes([hexrgb(lv[-j % 6])], 1), 'little') for j in range(6)]
        inc.append('glint_%s: .word ' % n + ', '.join('$%04X' % v for v in w + w))
    for n, (t, w, h) in SMALL.items():
        inc.append('T_%s = %d' % (n.upper(), STATIC + t))
    px = sm.load()
    st = bytearray()
    for ty in range(SHEET_H // 8):
        for tx in range(16):
            st += tile_bytes([px[tx * 8 + x, ty * 8 + y] for y in range(8) for x in range(8)], 4)
    sprpal = bytearray()
    for p in (PAL_RAFT, PAL_FRIEND, PAL_ZOO, PAL_FX, PAL_FAR, PAL_ICE):
        sprpal += pal_bytes([hexrgb(c) if isinstance(c, str) else c for c in p], 16)
    packs = dict(a=ram[0], b=ram[1], t=ts.data(), m=map_bytes(m1, 1) + map_bytes(m2 + [m2[-1]] * 24, 1), s=st)
    inc.append('LEN_T = %d' % len(ts.data()))
    inc.append('LEN_S = %d' % len(st))
    sizes = []
    for n, dat in packs.items():
        items[n] = z = lz(dat)
        assert unlz(z) == bytes(dat)
        sizes.append('%s %d>%d' % (n, len(dat), len(z)))
    out('dive_s.bin', items.pop('s'))                     # (these live with the program)
    out('dive_j1.bin', build_bg.jury[1])
    items['pal'] = bgpal + sprpal
    items['raft'] = build_bg.rows
    out('dive_j0.bin', build_bg.jury[0])
    out('dive_jm.bin', build_bg.jmap[0] + build_bg.jmap[1])
    out('dive_swap.bin', build_bg.swap)
    at, free = pack_banks(items)
    for n, (k, o) in at.items():
        inc.append('dv_%s = dv_bank%d + %d' % (n, k, o))
    inc.append('who_src:  .word ' + ', '.join('.loword(dv_who%d)' % i for i in every))
    inc.append('who_bank: .byte ' + ', '.join('^dv_who%d' % i for i in every))
    inc.append('JURY_ROW = %d\nJURY_COL = %d\nJURY_ROWS = %d\nJURY_COLS = %d' % JURY)
    inc.append('SWAP_Y = %d' % SWAP_Y)
    inc.append('RAFT_ROW = %d' % RAFT_R0)
    inc.append('RAFT_LEN = %d' % (RAFT_RN * 64))
    with open(os.path.join(BUILD, 'dive_meta.inc'), 'w') as f:
        f.write('\n'.join(inc) + '\n')
    build.scene, build.small = scene, sm
    who = [len(items['who%d' % i]) for i in every]
    return '%d tiles, %d frames, %s; %s; people %d-%d bytes each, %d in all; %d free in ROM' % (len(ts), len(FRAMES), ', '.join(sizes), build.note, min(who), max(who), sum(who), sum(free))


if __name__ == '__main__':
    print(build())
    W = 12
    sheet = Image.new('RGB', (W * 84, 84 * ((len(FRAMES) + W - 1) // W)), (72, 136, 176))
    for i, (n, b, p, im, o) in enumerate(FRAMES):
        pl = list(ATHLETE)
        for k_, c_ in ((1, '#281430'), (8, '#885048'), (9, '#e87058'), (11, '#885040'), (12, '#fce0b0'), (13, '#886038'), (14, '#b8c8e8'), (15, '#f87860')):
            pl[k_] = c_
        for key, v in (('raft', PAL_RAFT), ('friend', PAL_FRIEND), ('dog', PAL_ZOO), ('goose', PAL_ZOO), ('haul', PAL_FRIEND), ('tug', PAL_ZOO), ('ice', PAL_ICE), ('spl', PAL_FX), ('rip', PAL_FX)):
            if n.startswith(key):
                pl = v
        r = rgba(im, pl)
        sheet.paste(r, (i % W * 84, i // W * 84), r)
    preview(sheet, 'dive_frames.png', 2)
    preview(build.scene, 'dive_bg.png', 3)
    r = Image.new('RGB', build.small.size, (72, 136, 176))
    q = rgba(build.small, PAL_FX)
    r.paste(q, (0, 0), q)
    q = rgba(build.small, PAL_FAR).crop((32, 48, 96, 80))
    r.paste((72, 136, 176), [32, 48, 96, 80])
    r.paste(q, (32, 48), q)
    preview(r, 'dive_small.png', 6)
