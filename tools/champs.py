"""The champions on the podium: three characters, four keys of cheering each,
drawn as flat shapes at 8x and voted down to pixels, so every colour is one of
the athlete palette's (player_palette swaps jersey, trim, skin and hair).
    1 outline  2 skin  3 skin shade  4 hair  5 jersey  6 jersey shade  7 trim
    8 trousers  9 their shade  10 white  11 shoes  12/13 yellow  14/15 grey"""
import math

import numpy as np
from PIL import Image, ImageDraw

K = 8
W, H = 32, 48


class Fig:
    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.im = Image.new('L', (w * K, h * K), 0)
        self.d = ImageDraw.Draw(self.im)

    def ell(self, x, y, rx, ry, c):
        self.d.ellipse([(x - rx) * K, (y - ry) * K, (x + rx) * K, (y + ry) * K], fill=c)

    def poly(self, pts, c):
        self.d.polygon([(x * K, y * K) for x, y in pts], fill=c)

    def limb(self, pts, r, c):
        """r: one radius or one per point"""
        r = [r] * len(pts) if isinstance(r, (int, float)) else r
        for (a, b), ra, rb in zip(zip(pts, pts[1:]), r, r[1:]):
            n = int(max(abs(a[0] - b[0]), abs(a[1] - b[1])) * 4) + 1
            for i in range(n + 1):
                u = i / n
                q = ra + (rb - ra) * u
                self.ell(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, q, q, c)

    def pixels(self, line=True):
        if BIG:
            return self.pixels_big(line)
        a = np.asarray(self.im).reshape(self.h, K, self.w, K).swapaxes(1, 2).reshape(self.h, self.w, K * K)
        n = np.stack([(a == c).sum(-1) for c in range(16)], -1).astype(float)
        n[..., 0] *= .9
        n[..., 1] *= 1.7                                 # eyes and folds hold
        o = n.argmax(-1)
        if hasattr(self, 'face'):
            put_face(o, self.face)
        return outline(o) if line else o


    def pixels_big(self, line):
        """the same figure half as big again (48x72), its face and medal drawn for that size"""
        w, h, n = self.w * 3 // 2, self.h * 3 // 2, 8
        a = np.asarray(self.im.resize((w * n, h * n), 0)).reshape(h, n, w, n).swapaxes(1, 2).reshape(h, w, n * n)
        c = np.stack([(a == v).sum(-1) for v in range(16)], -1).astype(float)
        c[..., 0] *= .9
        c[..., 1] *= 1.7
        o = c.argmax(-1)
        x, y, joy, kind = self.face
        x, y = round(self.fxy[0] * 1.5), round(self.fxy[1] * 1.5)
        stamp(o, BIG_JOY[0 if joy < .35 else 1 if joy < .9 else 2], x - 6, y - 1)
        if hasattr(self, 'chest'):
            stamp(o, BIG_MEDAL, round(self.chest[0] * 1.5) - 7, round(self.chest[1] * 1.5))
        if hasattr(self, 'can'):
            stamp(o, BIG_CAN, round(self.can[0] * 1.5), round(self.can[1] * 1.5))
        return outline(o)


BIG = False
BIG_JOY = [
    ['.111....111.', '1...1..1...1', '............', '............', '..1......1..', '...111111...'],
    ['.111....111.', '1...1..1...1', '............', '.1111111111.', '.1wwwwwwww1.', '..1wwwwww1..', '...111111...'],
    ['.111....111.', '1...1..1...1', '............', '.1111111111.', '.1wwwwwwww1.', '.1111111111.', '..13333331..', '...133331...', '....1111....']]
BIG_MEDAL = ['1w1........1w1', '1ww1......1ww1', '.1ww1....1ww1.', '..1ww1..1ww1..', '...1ww11ww1...', '....1wwww1....', '....111111....',
             '...1yyyyyy1...', '..1ywwyyyyY1..', '..1ywyyyyyY1..', '..1yyyyyyyY1..', '..1yyyyyyYY1..', '..1yyyyyYYY1..', '...1YYYYYY1...', '....111111....']
BIG_CAN = ['.1gggg1.', '1dwggdd1', '1ttttTT1', '1twttTT1', '1twttTT1', '1wwwwgg1', '1ttttTT1', '1twttTT1', '.1ggdd1.']


def stamp(o, rows, x, y):
    code = {'1': 1, 'w': 10, '3': 3, 'y': 12, 'Y': 13, 'g': 14, 'd': 15, 't': 7, 'T': 6}
    for j, r in enumerate(rows):
        for i, c in enumerate(r):
            if c != '.' and 0 <= y + j < o.shape[0] and 0 <= x + i < o.shape[1]:
                o[y + j, x + i] = code[c]


def outline(o):
    on = o > 0
    pad = np.pad(on, 1)
    near = pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]
    o[~on & near] = 1
    return o


def head(f, x, y, kind, joy):
    """a face turned a touch to the fire: eyes shut with joy, mouth wide open"""
    f.ell(x - 5.3, y + .8, 1.2, 1.7, 3)
    f.ell(x + 5.3, y + .8, 1.2, 1.7, 3)
    f.ell(x, y, 5.2, 5.9, 2)
    f.poly([(x + 2.4, y - 4), (x + 5.2, y - 1), (x + 4.9, y + 2.6), (x + 2.6, y + 5.4), (x + 3.4, y + 1)], 3)
    if kind == 'cap':
        f.ell(x, y - 2.8, 5.2, 3.9, 5)
        f.poly([(x + 2.2, y - 6), (x + 5.2, y - 3.6), (x + 5.2, y - 2), (x + 3, y - 2)], 6)
        f.poly([(x - 2, y - 6.6), (x + 2, y - 6.6), (x + 2, y - 3), (x - 2, y - 3)], 7)
        f.poly([(x - 6.4, y - 1.9), (x - 4.6, y - 3.1), (x + 4.6, y - 3.1), (x + 6.4, y - 1.9), (x + 5.4, y - .9), (x - 5.4, y - .9)], 6)
    elif kind == 'toque':
        f.ell(x, y - 3.1, 5.8, 4.8, 5)
        f.poly([(x + 1.6, y - 7), (x + 5.6, y - 4), (x + 5.6, y - 2), (x + 2.4, y - 2)], 6)
        f.poly([(x - 6, y - 3), (x + 6, y - 3), (x + 6, y - .8), (x - 6, y - .8)], 7)
        f.ell(x, y - 8.4, 1.9, 1.7, 10)
    else:                                                # loose hair, both sides of the face
        f.ell(x, y - 3.4, 5.9, 4.0, 4)
        f.limb([(x - 5.2, y - 2.6), (x - 6.0, y + 2.4), (x - 5.4, y + 6.2 - joy)], [1.8, 1.7, 1.0], 4)
        f.limb([(x + 5.2, y - 2.6), (x + 6.0, y + 2.4), (x + 5.4, y + 6.2 - joy)], [1.8, 1.7, 1.0], 4)
        f.poly([(x - 4.4, y - 2), (x + 1.4, y - 3.4), (x + 4.6, y - 1.6), (x + 4.6, y - 4), (x - 4.4, y - 4)], 4)
    if kind == 'toque':                                  # a beard, and the grin in it
        f.poly([(x - 5.2, y + 1.2), (x - 3.4, y + 2.2), (x + 3.4, y + 2.2), (x + 5.2, y + 1.2), (x + 4.4, y + 5), (x, y + 7.2), (x - 4.4, y + 5)], 4)
    f.poly([(x - 4.7, y - .8), (x + 3.2, y - .8), (x + 3.2, y + 1.6), (x - 4.9, y + 1.6)], 2)
    f.poly([(x + 3.0, y - .8), (x + 4.8, y - .8), (x + 5.0, y + 1.6), (x + 3.2, y + 1.6)], 3)
    if kind == 'hair':
        f.poly([(x - 5.4, y - 1), (x - 3.6, y - 1), (x - 4.2, y + 2), (x - 5.4, y + 2)], 4)
        f.poly([(x + 3.6, y - 1), (x + 5.4, y - 1), (x + 5.4, y + 2), (x + 4.2, y + 2)], 4)
    f.face = (int(round(x)), int(round(y)), joy, kind)
    f.fxy = x, y


# the face goes in by hand, pixel by pixel, once everything else has settled
JOY = {0: ['.11..11.', '........', '........', '..1111..'],
       1: ['.11..11.', '1..11..1', '.wwwwww.', '.111111.', '..1111..'],
       2: ['.11..11.', '1..11..1', '1wwwwww1', '11111111', '.133331.', '..1111..']}
JOY[1][1] = JOY[2][1] = '........'


OH_WELL = ['.1....1.', '..1..1..', '..1..1..', '........', '..111...', '.....1..']


def put_face(o, face):
    x, y, joy, kind = face
    rows = OH_WELL if joy < 0 else JOY[0 if joy < .35 else 1 if joy < .9 else 2]
    y -= joy < 0
    for j, r in enumerate(rows):
        for i, c in enumerate(r):
            if c != '.':
                o[y - (0 if kind == 'toque' else 0) + j, x - 4 + i] = {'1': 1, 'w': 10, '3': 3}[c]


def body(f, cx, hip, top, lean=0.0, wide=6.0, belly=0.0):
    """jersey from the shoulders (top) to the hem (hip)"""
    s = cx + lean
    f.poly([(s - wide - .6, top + 1.4), (s - wide + 1.6, top - .4), (s + wide - 1.6, top - .4), (s + wide + .6, top + 1.4),
            (cx + wide - .4 + belly, hip - 3), (cx + wide - .8 + belly * .6, hip + 1), (cx - wide + .8 - belly * .6, hip + 1), (cx - wide + .4 - belly, hip - 3)], 5)
    f.poly([(s + wide - 2.6, top + .4), (s + wide + .6, top + 1.4), (cx + wide - .4 + belly, hip - 3), (cx + wide - .8, hip + 1), (cx + 1, hip + 1), (cx + wide - 3.2, hip - 3)], 6)
    f.poly([(cx - wide + .4 - belly * .6, hip - .6), (cx + wide - .4 + belly * .6, hip - .6), (cx + wide - .8, hip + 1.2), (cx - wide + .8, hip + 1.2)], 7)
    f.poly([(s - 2.2, top - .6), (s + 2.2, top - .6), (s, top + 1.8)], 3)
    f.chest = s, top - .4


def legs(f, cx, hip, L, R, shorts=False):
    """L, R: knee and foot of each leg; the far-from-fire side is the darker"""
    for (k, a), c, c2, sx in ((L, 8, 9, -1), (R, 9, 9, 1)):
        h = (cx + sx * 2.6, hip + 1.0)
        f.limb([h, k, a], [2.9, 2.3, 1.9], c)
        if sx < 0:
            f.limb([(h[0] + 1.5, h[1]), (k[0] + 1.2, k[1])], [1.1, .8], c2)
        if shorts:
            f.limb([(k[0], k[1] + .6), a], [1.8, 1.5], 2 if sx < 0 else 3)
            f.limb([(a[0], a[1] - 1.6), a], 1.7, 10)
        f.ell(a[0] + sx * .9, a[1] + 1.3, 2.9, 1.5, 11)
        f.poly([(a[0] + sx * .9 - 2.8, a[1] + 1.9), (a[0] + sx * .9 + 2.8, a[1] + 1.9), (a[0] + sx * .9 + 2.8, a[1] + 2.8), (a[0] + sx * .9 - 2.8, a[1] + 2.8)], 11)


def arm(f, sh, el, ha, dark=False, long=True, fist=True):
    f.limb([sh, el], [2.3, 1.9], 6 if dark else 5)
    if long:
        f.limb([el, ha], [1.9, 1.6], 6 if dark else 5)
        u = .74
        c = (el[0] + (ha[0] - el[0]) * u, el[1] + (ha[1] - el[1]) * u)
        f.limb([c, ha], 1.7, 7)
    else:
        f.limb([el, ha], [1.6, 1.4], 3 if dark else 2)
    x, y = round(ha[0]), round(ha[1])
    f.poly([(x - 2, y - 2), (x + 2, y - 2), (x + 2, y + 2), (x - 2, y + 2)], 3 if dark else 2)
    if fist and not dark:
        f.poly([(x, y + .5), (x + 2, y + .5), (x + 2, y + 1.5), (x, y + 1.5)], 3)


CAN = ['.gg.', 'dwgd', 'tttt', 'wttt', 'tttt', 'gwgd']


# every key: hip height, shoulder height, head, knees and feet, arms
def champ(kind, k):
    f = Fig()
    if kind == 0:                                       # cap: both fists, straight up
        d = (4, 0, -1, 1)[k]                             # crouch, spring, peak, landing
        hip, top = 32 + d, 20 + d * 1.15
        legs(f, 16, hip, *(
            (((10.6, 39.4), (11.6, 44)), ((21.4, 39.4), (20.4, 44))),
            (((12.4, 38), (12, 44)), ((19.6, 38), (20, 44))),
            (((10.4, 36.6), (8.2, 41.6)), ((21.6, 36.6), (23.8, 41.6))),
            (((11.4, 38.6), (11.4, 44)), ((20.6, 38.6), (20.6, 44))))[k])
        A = (((6.4, 26.5), (6.6, 20.6)), ((5.6, 17.6), (6.2, 9.6)), ((6.2, 13), (4.4, 4.6)), ((5.2, 17), (4.8, 8.6)))[k]
        head(f, 16, 13.6 + d * 1.25, 'cap', (0, .6, 1, .7)[k])
        body(f, 16, hip, top)
        arm(f, (10.4, top + 1.6), *A)
        arm(f, (21.6, top + 1.6), *[(32 - x, y) for x, y in A], dark=True)
    elif kind == 1:                                     # long hair: a can held high, a hand on the hip, a little dance
        s = (-1.4, 0, 1.4, 0)[k]
        d = (1, 0, 1, 0)[k]
        hip, top = 32 + d, 20.4 + d
        legs(f, 16 + s, hip, ((12 + s * .4 - (.8 if k == 0 else 0), 38.4), (12, 44)), ((20 + s * .4 + (.8 if k == 2 else 0), 38.4), (20, 44)), shorts=True)
        arm(f, (21.2 - s * .3, top + 1.7), (26.0 - s * .3, top + 6.6), (21.8 + s * .5, hip - .4), dark=True, long=False, fist=False)
        head(f, 16 - s * .5, 13.8 + d * .8, 'hair', (.3, 1, .3, .8)[k])
        body(f, 16 + s * .6, hip, top, lean=-s * .9, wide=5.4)
        y = (9.2, 6.0, 9.2, 6.6)[k]
        arm(f, (10.8 - s * .3, top + 1.7), (6.6, 16.4 + (y - 4.8) * .5), (7.2 - s * .5, y + 1), long=False)
        if BIG:
            f.can = 7.2 - s * .5 - 2.7, y - 6
            return f.pixels()
        o = f.pixels(line=False)
        X, Y = round(7.2 - s * .5) - 2, round(y) - 5
        for b, r in enumerate(CAN):                      # a tall boy in the sponsor's colours
            for a, c in enumerate(r):
                if c != '.' and Y + b >= 0:
                    o[Y + b, X + a] = {'g': 14, 'd': 15, 'w': 10, 't': 7}[c]
        return outline(o)
    else:                                               # toque and beard: claps over the head
        o = (8.4, 4.4, 1.9, 5.6)[k]                      # how far apart the hands are
        d = (1.6, .4, 0, .8)[k]
        hip, top = 32.6 + d, 20.2 + d
        legs(f, 16, hip, ((11.2, 39), (11, 44)), ((20.8, 39), (21, 44)))
        y = (10.4, 5.6, 4.0, 7.0)[k]
        E = 7.4 + (8.4 - o) * -.06
        head(f, 16, 13.8 + d, 'toque', (.2, .6, 1, .6)[k])
        body(f, 16, hip, top, wide=6.6, belly=1.1)
        arm(f, (9.8, top + 1.8), (16 - 10.6 + (1.6 if k == 2 else 0), 14.8 + d), (16 - o - (1.6 if k == 0 else 0), y), fist=False)
        arm(f, (22.2, top + 1.8), (16 + 10.6 - (1.6 if k == 2 else 0), 14.8 + d), (16 + o + (1.6 if k == 0 else 0), y), dark=True, fist=False)
        if k == 2:                                       # clap!
            for a in (-60, -90, -120):
                c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
                f.limb([(16 + c * 3.0, 3.4 + s_ * 2.0), (16 + c * 4.6, 3.4 + s_ * 3.4)], .55, 10)
    return f.pixels()


def shrug(kind):
    """no medal this time: palms up, oh well"""
    f = Fig()
    hip, top = 32.4, 21.0
    legs(f, 16, hip, ((11.8, 38.6), (11.2, 44)), ((20.2, 38.6), (20.8, 44)), shorts=kind == 1)
    head(f, 16.8, 14.8, ('cap', 'hair', 'toque')[kind], 0)
    f.face = f.face[:2] + (-1,) + f.face[3:]
    body(f, 16, hip, top, wide=(6.0, 5.4, 6.6)[kind], belly=1.1 * (kind == 2))
    arm(f, (10.0, top + 1.8), (6.6, 28.4), (3.0, 23.4), long=kind != 1, fist=False)
    arm(f, (22.0, top + 1.8), (25.4, 28.4), (29.0, 23.4), dark=True, long=kind != 1, fist=False)
    return f.pixels()


def hero(kind, k):
    """48x72: the winner, half as big again"""
    global BIG
    BIG = True
    try:
        return champ(kind, k)
    finally:
        BIG = False


def slim(k):
    """a mass tie: shoulder to shoulder, arms straight up (16 wide)"""
    f = Fig(16, 48)
    d = (1.6, 0)[k]
    hip, top = 33 + d, 21 + d
    legs(f, 8, hip, ((5.4, 39), (5.4, 44)), ((10.6, 39), (10.6, 44)))
    arm(f, (3.6, top + 1.6), (2.8, 14 + d), (2.8 + k * .3, 6.4 + d * 1.6))
    arm(f, (12.4, top + 1.6), (13.2, 14 + d), (13.2 - k * .3, 6.4 + d * 1.6), dark=True)
    head(f, 8, 14.6 + d, 'cap', k)
    body(f, 8, hip, top, wide=4.6)
    return f.pixels()


if __name__ == '__main__':
    import sys
    import people as P
    from snes import hexrgb
    pals = [[hexrgb(c) if isinstance(c, str) else c for c in p] for p in [P.ATHLETE] + P.CROWD]
    o = Image.new('RGB', (4 * 36 + 40, 3 * 50), (152, 84, 72))
    for kind in range(3):
        for k in range(4):
            ix = champ(kind, k)
            im = np.array(pals[kind * 1 + (kind > 0)], np.uint8)[ix]
            o.paste(Image.fromarray(im), (k * 36 + 2, kind * 50 + 1), Image.fromarray(np.where(ix > 0, 255, 0).astype(np.uint8)))
    for k in range(2):
        ix = slim(k)
        o.paste(Image.fromarray(np.array(pals[4], np.uint8)[ix]), (146 + k * 18, 2), Image.fromarray(np.where(ix > 0, 255, 0).astype(np.uint8)))
    o.resize((o.width * 8, o.height * 8), 0).save(sys.argv[1])
