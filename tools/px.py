"""A pixel painter that thinks in materials and light, not colours.

A Canvas holds a material and a light level per pixel; a palette gives each
material a hue-shifted ramp (dark to light). So a cast shadow is "two levels
down" whatever it falls on, and the same drawing under another palette is
another time of day. Foliage, boughs and grass are built from hand-drawn
stamps (clusters), never per-pixel noise.
"""
import math
import random
import numpy as np
from PIL import Image, ImageDraw

LEAF = [  # clumps: 0 deep gap, 1 shade, 2 body, 3 lit, 4 catch-light
    ['..33.2..', '.3443322', '33432221', '.3222211', '..21110.', '...1.0..'],
    ['.33.3...', '34433.2.', '.3332221', '3222211.', '.221110.', '..1.0...'],
    ['...33...', '.344332.', '33332221', '.2322110', '2.21110.', '...10...'],
    ['.3.33.', '344332', '.33221', '322110', '.2110.', '..0...'],
    ['..33.', '.3432', '33221', '.2110', '.10..'],
]
LEAF_S = [['.3.', '332', '221', '.1.'], ['33.', '321', '.10'], ['.32', '321', '10.'], ['33', '21']]
TUFT = [
    ['..3....', '3.3..3.', '323.32.', '.22321.', '.12211.'],
    ['.3...', '.32.3', '3223.', '.121.'],
    ['...3.', '3.32.', '.323.', '.211.'],
    ['.3.', '32.', '.21'],
]


class Canvas:
    def __init__(self, w, h, mats):
        self.w, self.h = w, h
        self.names = list(mats)
        self.mat = np.zeros((h, w), np.uint8)
        self.lev = np.zeros((h, w), np.int8)

    def m(self, name):
        return self.names.index(name)

    def poly(self, pts):
        im = Image.new('L', (self.w, self.h))
        ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=1)
        return np.asarray(im, bool)

    def rect(self, x0, y0, x1, y1):
        k = np.zeros((self.h, self.w), bool)
        k[max(0, y0):max(0, y1 + 1), max(0, x0):max(0, x1 + 1)] = True
        return k

    def line(self, x0, y0, x1, y1, w=1):
        im = Image.new('L', (self.w, self.h))
        ImageDraw.Draw(im).line([x0, y0, x1, y1], fill=1, width=w)
        return np.asarray(im, bool)

    def fill(self, mask, name, lev):
        self.mat[mask] = self.m(name)
        self.lev[mask] = lev

    def shade(self, mask, n, only=None):
        if only:
            mask = mask & np.isin(self.mat, [self.m(o) for o in only])
        self.lev[mask] = self.lev[mask] + n

    def dot(self, x, y, name, lev):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.mat[int(y), int(x)] = self.m(name)
            self.lev[int(y), int(x)] = lev

    def stamp(self, rows, x, y, name, off=0, lo=0, hi=9, flip=False):
        for j, r in enumerate(rows):
            for i, c in enumerate(r[::-1] if flip else r):
                if c not in '. ':
                    self.dot(x + i, y + j, name, max(lo, min(hi, int(c) + off)))

    def image(self, pal):
        n = max(len(v) for v in pal.values())
        t = np.zeros((len(self.names), n, 3), np.uint8)
        for i, k in enumerate(self.names):
            r = [tuple(int(c[j:j + 2], 16) for j in (1, 3, 5)) for c in pal[k]]
            t[i] = [r[min(j, len(r) - 1)] for j in range(n)]
        return Image.fromarray(t[self.mat, np.clip(self.lev, 0, n - 1)])


def spread(R, inside, box, gap, tries=1400):
    """points at least `gap` apart inside a test function"""
    pts = []
    x0, y0, x1, y1 = box
    for _ in range(tries):
        x, y = R.uniform(x0, x1), R.uniform(y0, y1)
        if inside(x, y) and all((x - a) ** 2 + (y - b) ** 2 * 1.5 > gap * gap for a, b in pts):
            pts.append((x, y))
    return pts


def leaves(c, R, name, lobes, sun=(-.7, -.7), base=1, span=3, gap=4.6, small=False, hi=9, lo=0):
    """A leaf mass from overlapping lobes (x, y, rx, ry): each a rounded form
    lit from the sun's side, painted as leaf clumps from the shade side up."""
    for lx, ly, rx, ry in lobes:
        def inside(x, y):
            return ((x - lx) / rx) ** 2 + ((y - ly) / ry) ** 2 < 1
        pts = spread(R, inside, (lx - rx, ly - ry, lx + rx, ly + ry), gap)
        key = [((x - lx) / rx * sun[0] + (y - ly) / ry * sun[1], x, y) for x, y in pts]
        for k, x, y in sorted(key):
            s = R.choice(LEAF_S if small else LEAF)
            off = base - 2 + round((k + .9) / 1.8 * span)
            c.stamp(s, int(x - len(s[0]) / 2), int(y - len(s) / 2), name, off, lo, hi, R.random() < .3)


def conifer(c, R, name, x, base, h, half, sun=-1, lo=0, hi=5, lift=0):
    """Spruce or cedar: tiers of drooping boughs, bottom to top, each with a
    lit upper edge on the sun's side and a dark fringe under it."""
    tiers = max(5, int(h / 7))
    c.fill(c.rect(int(x), base - 4, int(x) + max(1, int(half / 7)), base), name, lo)
    for t in range(tiers):
        f = t / (tiers - 1)                       # 0 bottom .. 1 top
        y = base - 5 - f * (h - 9)
        L = half * (1 - f) ** .8 * R.uniform(.82, 1.1) + 1.5
        for side in (-sun, sun):                  # the shaded side first
            LL = L * R.uniform(.8, 1.12)
            lit = 2 if side == sun else 0
            nb = 2 if L > 7 else 1
            for b in range(nb):
                yy0 = y + b * 3 - 1
                l2 = LL * (1 - .28 * b)
                for i in range(int(l2) + 1):
                    q = i / max(1, l2)
                    yy = yy0 + (q ** 1.4) * L * .42 - (q > .82) * 1
                    th = max(2, int((1 - q) * 4 + 2 + ((i * 5 + t * 3) % 4 < 2)))
                    for k in range(th):
                        v = 1 + lit - (k >= th - 2) - (k >= th - 1) + (k == 0 and side == sun) + (q > .55 and k < 2 and side == sun)
                        v -= (q < .2)
                        c.dot(x + side * i, yy + k, name, max(lo, min(hi, v + lift)))
        # a bough or two coming toward us
        for _ in range(1 + (L > 9)):
            ox = R.uniform(-.45, .35) * L
            s = R.choice([['.23.', '2332', '1221', '.10.'], ['.32..', '33221', '12110', '.0.0.'], ['.3.', '232', '110']])
            c.stamp(s, int(x + ox), int(y + 2), name, lift + (1 if ox * sun > 0 else 0), lo, hi)
    c.fill(c.rect(int(x), int(base - h), int(x), int(base - h + 5)), name, min(hi, 2 + lift))


def bands(c, R, name, y0, y1, levels, x0=0, x1=None):
    """A sky or water field: bands of colour whose edges break up in long dashes."""
    x1 = c.w if x1 is None else x1
    n = len(levels)
    edge = [y0 + (y1 - y0) * i / n for i in range(n + 1)]
    for i, l in enumerate(levels):
        c.fill(c.rect(x0, int(edge[i]), x1 - 1, int(edge[i + 1])), name, l)
    for i in range(1, n):
        e = int(edge[i])
        hh = max(2, int((edge[i + 1] - edge[i]) * .34))
        for d in range(-hh, hh + 1):
            if d == 0:
                continue
            cover = .55 * (1 - abs(d) / (hh + 1)) ** 1.3
            want, got, guard = cover * (x1 - x0), 0, 0
            while got < want and guard < 40:
                guard += 1
                ln = int(R.triangular(5, 46, 16) * (1 - .5 * abs(d) / hh))
                xx = R.randrange(x0 - 8, x1)
                c.fill(c.rect(xx, e + d, min(x1 - 1, xx + ln), e + d), name, levels[i - 1] if d > 0 else levels[i])
                got += ln


def cloud(c, name, x, y, puffs, lo=0):
    """puffs: (dx, dy, r) back to front; three tones each, lit from upper left"""
    for dx, dy, r in puffs:
        cx, cy = x + dx, y + dy
        yy, xx = np.mgrid[0:c.h, 0:c.w]
        d = np.hypot(xx - cx, (yy - cy) * 1.12)
        c.fill(d < r, name, lo)
        c.fill(np.hypot(xx - cx + r * .16, (yy - cy + r * .2) * 1.12) < r * .84, name, lo + 1)
        c.fill(np.hypot(xx - cx + r * .34, (yy - cy + r * .38) * 1.12) < r * .56, name, lo + 2)


def fire(w, h, k, n=8, seed=3, power=1.0):
    """Frame k of an n-frame seamless fire: levels 0 (clear), 1 deep red ..
    5 white-hot. Tongues that lean, stretch, pinch off as licks and vanish."""
    R = random.Random(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    cx, base = (w - 1) / 2, h - 1
    heat = np.zeros((h, w))
    # standing tongues: tall in the middle, each swaying on its own beat
    for bx, tall, wid, ph in ((0, .84, .17, 0), (-.17, .62, .13, .38), (.18, .68, .13, .7), (-.27, .34, .11, .15), (.28, .40, .11, .55), (-.07, .5, .2, .8), (.08, .46, .2, .3)):
        beat = math.sin((k / n + ph) * 6.283)
        beat2 = math.sin((k / n * 2 + ph * 3) * 6.283)
        H_ = h * tall * power * (1 + .13 * beat + .05 * beat2)
        t = np.clip((base - yy) / H_, 0, 1.2)                      # 0 root .. 1 tip
        lean = (np.sin((t * .9 - k / n + ph) * 6.283) * .075 * t + bx * (1 - .55 * t)) * w
        half = wid * w * np.where(t < .22, .74 + 1.2 * t, 1.0) * np.clip(1 - np.clip((t - .16) / .84, 0, 1) ** 1.35, 0, 1) + .01
        u = np.abs(xx - cx - lean) / half
        heat += np.where(t <= 1, np.clip(1 - u, 0, 1) ** .8 * (1.06 - t * .8), 0).clip(0) ** 3
    heat = heat ** (1 / 3)
    # licks that have broken away
    for i in range(3):
        t = (k / n + i / 3 + .1) % 1
        x = cx + R.uniform(-.2, .2) * w + math.sin((t + i * .4) * 6.283) * 1.8
        y = base - h * (.55 + .42 * t)
        r = w * .055 * (1 - t) ** .6
        if t < .8:
            heat = np.maximum(heat, np.clip(1 - np.hypot(xx - x, (yy - y) * .5) / max(.6, r * 1.5), 0, 1) * .42)
    out = np.zeros((h, w), int)
    foot = np.clip((base - yy) / (h * .13), 0, 1)                   # rounded in at the logs
    heat = heat * np.where(np.abs(xx - cx) > w * (.26 + .2 * foot), .0, 1)
    for lv, th in ((1, .12), (2, .28), (3, .50), (4, .74), (5, .98)):
        out[heat > th] = lv
    return out
