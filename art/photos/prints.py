"""The traced prints, brought to life. A plate (art/photos/plates/NAME.png) is
the still picture; here fire, smoke, water, sky and black flies are painted over
it, a few pixels at a time, on loops that close. Nobody's face or pose moves."""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import roto as R
from paint import few_colours
from plates import HEADS

HERE = os.path.dirname(os.path.abspath(__file__))
CARD, FULL = (240, 168), (256, 224)
_plates = {}


def hexc(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


class Print:
    """a picture in final pixels (h, w, 3 in 0..1); .done() like draw.Pic"""
    def __init__(self, name):
        if name not in _plates:
            _plates[name] = np.asarray(Image.open(os.path.join(HERE, 'plates', name + '.png')).convert('RGB')).astype(float) / 255
        self.a = _plates[name].copy()
        self.h, self.w = self.a.shape[:2]
        self.y, self.x = np.mgrid[0:self.h, 0:self.w]

    def done(self):
        return Image.fromarray((self.a.clip(0, 1) * 255).round().astype(np.uint8))

    def mask(self, *shapes, feather=0):
        return R.soft(self.w, self.h, list(shapes), feather, 1)

    def px(self, x, y, c):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x] = hexc(c) if isinstance(c, str) else c

    # ---- fire
    def fire(self, tongues, t, keep=None, seed=3, cols=R.FLAME, body=1.0):
        q, m = R.blaze((self.h, self.w), tongues, t, seed, len(cols), body)
        if keep is not None:
            m = m & (keep < .5)
        c = np.array([hexc(k) for k in cols])
        self.a[m] = c[np.clip((q * (len(cols) - 1)).round().astype(int), 0, len(cols) - 1)][m]
        return m

    def sparks(self, x, y, w, h, t, n=14, seed=2, keep=None, cols=('#fff0a0', '#fcb838', '#e85010', '#8c2010')):
        rr = np.random.default_rng(seed)
        for i in range(n):
            ph, u, s = rr.random(), rr.uniform(-.5, .5), rr.uniform(.6, 1.6)
            k = (t + ph) % 1
            ex = x + u * w * (1 + k * .8) + math.sin(k * 7 * s + ph * 9) * w * .10
            ey = y - (k ** .85) * h * rr.uniform(.6, 1)
            if keep is not None and 0 <= int(ey) < self.h and 0 <= int(ex) < self.w and keep[int(ey), int(ex)] > .5:
                continue
            c = cols[min(3, int(k * 4.2))]
            self.px(ex, ey, c)
            if k < .35 and i % 3 == 0:
                self.px(ex, ey + 1, cols[2])

    def logs(self, L):
        """burning logs across the foot of a fire: bark, a lit edge, ember cracks.
        L: (x0, y0, x1, y1, thickness)"""
        for i, (x0, y0, x1, y1, r) in enumerate(L):
            n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
            for k in range(n + 1):
                u = k / n
                x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
                for j in range(-r, r + 1):
                    c = '#fcb838' if j == -r else '#a83c18' if j == 1 - r else '#2c1420' if j < r else '#160c18'
                    if -r + 1 < j < r:                  # cracks run along the grain and glow in patches
                        g = math.sin(k * .55 + i * 2.1) + math.sin(k * .21 + j * 1.9 + i)
                        c = '#e85010' if g > 1.25 else '#7c2418' if g > .75 else c
                    self.px(x, y + j, c)
            for ex, ey in ((x0, y0), (x1, y1)):            # sawn ends glow
                for j in range(-r + 1, r):
                    self.px(ex, ey + j, '#f88c18' if j < 1 else '#b02812')

    def dither_sky(self, x0, x1, y0, y1):
        """flat night bands -> the same colours, stepped with a 4x4 pattern"""
        B = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16
        rows, cols = [], []
        for y in range(y0, y1):
            u, c = np.unique((self.a[y, x0:x1] * 255).round().astype(int), axis=0, return_counts=True)
            rows.append(u[c.argmax()] / 255)
        rows = np.array(rows)
        bands = [0] + [i for i in range(1, len(rows)) if np.abs(rows[i] - rows[i - 1]).max() > .004]
        mid = [(bands[i] + (bands[i + 1] if i + 1 < len(bands) else len(rows))) / 2 for i in range(len(bands))]
        src = self.a.copy()
        for i in range(len(rows)):
            m = np.abs(src[y0 + i] - rows[i]).max(-1) < .012
            j = np.searchsorted(mid, i)
            if 0 < j < len(mid):
                f = (i - mid[j - 1]) / (mid[j] - mid[j - 1])
                pick = f > B[(y0 + i) % 4][self.x[0] % 4] * .8 + .1
                self.a[y0 + i][m] = np.where(pick[:, None], rows[bands[j]], rows[bands[j - 1]])[m]

    # ---- smoke: three flat strengths of haze that climb and fold
    def haze(self, m, t, col='#d8dce4', up=48, cy=14, cx=22, seed=1, k=(.0, .16, .30, .42), lo=.42, hi=.86, drift=0):
        n = np.concatenate([R.noise(up, self.w + 40, cy, cx, seed, up)] * (self.h // up + 3))
        o = int(round(t * up)) % up
        n = n[o:o + self.h, 20:20 + self.w]
        f = np.concatenate([R.noise(up, self.w + 40, max(4, cy // 2), max(4, cx // 2), seed + 5, up)] * (self.h // up + 3))
        n = n * .7 + f[o:o + self.h, 8:8 + self.w] * .3
        v = ((n - lo) / (hi - lo)).clip(0, 1) * m
        q = np.digitize(v, (.12, .34, .58))
        al = np.array(k)[q][..., None]
        self.a = self.a * (1 - al) + hexc(col) * al

    # ---- water: the brightest ripples wink, one after another
    def glints(self, m, t, n=60, seed=4, col='#f4fcff', dim='#a8d0e8', length=(2, 5), thr=None):
        L = self.a @ np.array([.3, .6, .1])
        rr = np.random.default_rng(seed)
        ys, xs = np.where((m > .5) & (L > (thr if thr is not None else np.percentile(L[m > .5], 62))))
        got = []
        for i in rr.permutation(len(ys)):
            if all(abs(ys[i] - b) > 2 or abs(xs[i] - a) > 7 for a, b in got):
                got.append((xs[i], ys[i]))
                if len(got) == n:
                    break
        for x, y in got:
            ph = rr.integers(0, 8) / 8
            l = int(rr.integers(*length))
            k = (t + ph) % 1
            if k < .125:
                for d in range(-l // 2, l - l // 2):
                    self.px(x + d, y, dim)
                self.px(x, y, col)
            elif k < .375:
                for d in range(-l, l + 1):
                    if m[y, min(self.w - 1, max(0, x + d))] > .5:
                        self.px(x + d, y, col if abs(d) < l - 1 else dim)
            elif k < .5:
                self.px(x - 1, y, dim)
                self.px(x + 1, y, dim)

    def fly(self, x, y, t, k=0, big=0):
        """one black fly: a body, two flickering wings"""
        d, w, l = '#140c1c', '#c8d4e8', '#5c5470'
        if big:
            for dx, dy in ((0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (3, 1)):
                self.px(x + dx, y + dy, d)
            self.px(x + 3, y, l)
            up = int(t * 16 + k) % 2
            for dx, dy in (((-1, -2), (0, -1), (2, -1), (3, -2)) if up else ((-2, 0), (-1, 0), (0, -1), (2, -1))):
                self.px(x + dx, y + dy, w)
        else:
            self.px(x, y, d)
            self.px(x + 1, y, d)
            self.px(x + (int(t * 16 + k) % 2), y - 1, w)

    def star(self, x, y, r, c='#fffdf0', c2='#f8d878'):
        """a cartoon glint"""
        for i in range(-r, r + 1):
            self.px(x + i, y, c if abs(i) < r else c2)
            self.px(x, y + i, c if abs(i) < r else c2)
        if r > 2:
            for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                self.px(x + a, y + b, c2)

    # ---- the film camera burned the date in
    DIG = {'0': '757557', '1': '262227', '2': '717747', '3': '717117', '4': '557111', '5': '747117', '6': '747757', '7': '711222', '8': '757757', '9': '757117', "'": '220000', ' ': '000000'}

    def stamp(self, s, x=None, y=None):
        w = sum(3 if c == "'" else 4 if c == ' ' else 5 for c in s)
        x = self.w - 9 - w if x is None else x
        y = self.h - 14 if y is None else y
        F = {'0': ['0110', '1001', '1001', '1001', '1001', '1001', '0110'], '1': ['0010', '0110', '0010', '0010', '0010', '0010', '0111'],
             '2': ['0110', '1001', '0001', '0010', '0100', '1000', '1111'], '3': ['1110', '0001', '0001', '0110', '0001', '0001', '1110'],
             '4': ['0010', '0110', '1010', '1010', '1111', '0010', '0010'], '5': ['1111', '1000', '1110', '0001', '0001', '1001', '0110'],
             '6': ['0110', '1000', '1000', '1110', '1001', '1001', '0110'], '7': ['1111', '0001', '0001', '0010', '0010', '0100', '0100'],
             '8': ['0110', '1001', '1001', '0110', '1001', '1001', '0110'], '9': ['0110', '1001', '1001', '0111', '0001', '0001', '0110'],
             "'": ['01', '01', '00', '00', '00', '00', '00'], ' ': ['000'] * 7}
        on = np.zeros((self.h, self.w), bool)
        for c in s:
            for j, r in enumerate(F[c]):
                for i, b in enumerate(r):
                    if b == '1':
                        on[y + j, x + i] = True
            x += len(F[c][0]) + 1
        ys, xs = np.where(on)
        y0, y1, x0, x1 = ys.min() - 2, ys.max() + 3, xs.min() - 3, xs.max() + 4
        lum = float((self.a[y0:y1, x0:x1] @ np.array([.3, .6, .1])).mean())
        shade = min(.62, max(0, lum - .16) * 1.5)             # bright ground: the corner of the frame falls into shade
        if shade > .08:
            m = Image.new('L', (self.w, self.h))
            ImageDraw.Draw(m).rounded_rectangle([x0 + 1, y0 + 1, x1 - 2, y1 - 2], 3, fill=255)
            m = np.asarray(m.filter(ImageFilter.GaussianBlur(1.6)), float)[..., None] / 255 * shade
            self.a[:] = self.a * (1 - m) + self.a * hexc('#583038') * m
        glow = np.zeros_like(on)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                glow |= np.roll(np.roll(on, dy, 0), dx, 1)
        self.a[glow & ~on] = self.a[glow & ~on] * .2 + hexc('#38100c') * .8
        self.a[on] = hexc('#ffa440')
        return self


def circle(P):
    A = np.array([[x, y, 1] for x, y in P], float)
    c = np.linalg.lstsq(A, np.array([x * x + y * y for x, y in P], float), rcond=None)[0]
    return c[0] / 2, c[1] / 2, math.sqrt(c[2] + (c[0] / 2) ** 2 + (c[1] / 2) ** 2)


_bow = {}


def bow(p):
    """both arcs where they stood that evening, and the pond holding the sky"""
    if 'a' not in _bow:
        a = p.a.copy()
        L = a @ np.array([.3, .6, .1])
        B = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - .47
        d = B[p.y % 4, p.x % 4]
        P1 = [(0, 5), (77, 26), (119, 56), (154, 93), (182, 141)]
        cx, cy, r = circle(P1)
        rr = np.hypot(p.x + .5 - cx, p.y + .5 - cy) - r
        # what counts as sky: above the far hill and not trees
        warm = a[..., 0] - a[..., 2]
        sky = (p.y < 152) & ~((L < .42) & (p.y > 118)) & ~((L < .74) & (p.y > 138))
# (brighter inside the bow: drawn in the plate, in the sky's own nine colours)
        L = a @ np.array([.3, .6, .1])                          # flat colours, a set for each depth of sky: a 7-palette screen can keep them
        for r0, w, cols, al, cut in ((0, 9.5, ['#8c50d8', '#4878f0', '#38b8c8', '#68d868', '#f8e858', '#f8a040', '#f05058'], (.50, .64, .78, .92), (.31, .455, .635)),
                                     (52, 12, ['#f05058', '#f8c850', '#50c890', '#6470e8'], (.32, .34, .36, .42), (.31, .455, .635))):
            u = (rr - r0) / w + .5
            m = sky & (u >= 0) & (u < 1)
            q = (u * len(cols)).clip(0, len(cols) - 1).astype(int)
            c = np.array([hexc(h) for h in cols])
            lv = np.digitize(L, cut)
            for i, k in enumerate(al):
                s = m & (lv == i)
                if s.any():
                    a[s] = (a[s].mean(0) * (1 - k) + c * k)[q[s]]
        w = R.soft(p.w, p.h, [[(0, 199), (60, 196), (176, 189), (190, 224), (0, 224)]], 0, 1) > .5
        v = ((p.y - 190) / 34.).clip(0, 1)
        refl = R.ramp(1 - v, ['#584c84', '#8c78a4', '#c89c9c', '#f0c08c'])
        k = ((L - .20) / .34).clip(0, 1)[..., None]
        a[w] = (a * .30 * (1 - k) + np.array([.05, .05, .10]) * (1 - k) + refl * k)[w]
        # the bow again, upside down in the water: every pair of rows slides a little, and some have been blown away
        q = np.random.default_rng(6)
        slide = np.repeat(q.uniform(-1.8, 1.8, 20), 2)
        cols = [hexc(h) for h in ('#e05058', '#e89048', '#e0d060', '#60b868', '#4078c8', '#7848b8')]
        for y in range(196, 224):
            if y % 7 == 3 or y % 11 == 6:
                continue
            x0 = 180 - (y - 190) * .8 + slide[y - 190]
            k = .62 + .012 * (y - 196)
            for i, c in enumerate(cols):
                for d in (0, 1):
                    x = int(round(x0 - 2 * i + d))
                    if w[y, x] and y > 191.5 + (176 - x) * .06:
                        a[y, x] = a[y, x] * (1 - k) + c * k
        _bow['a'] = a
    p.a = _bow['a'].copy()


def loop(pts, t):
    """a closed wander through the points"""
    n = len(pts)
    u = (t % 1) * n
    i, f = int(u), u % 1
    p = [pts[(i + j) % n] for j in (-1, 0, 1, 2)]
    return tuple(.5 * (2 * p[1][c] + (p[2][c] - p[0][c]) * f + (2 * p[0][c] - 5 * p[1][c] + 4 * p[2][c] - p[3][c]) * f * f + (3 * p[1][c] - p[0][c] - 3 * p[2][c] + p[3][c]) * f ** 3) for c in (0, 1))


def lid(p, x, y, rx, ry, col, line):
    """a blink: the lid comes down over the eye and leaves its lash line"""
    Y, X = p.y + .5, p.x + .5
    m = ((X - x) / rx) ** 2 + ((Y - y) / ry) ** 2 <= 1
    p.a[m] = hexc(col)
    p.a[m & (np.abs(Y - y - ry * .42 + ((X - x) / rx) ** 2 * ry * .35) < .56)] = hexc(line)


# ---------------------------------------------------------------- the scenes
# ---- the event title pictures
def kite(p, x, y, a, t, k=1.45):
    """the grinning diamond from the event, painted big: (x, y) its middle, a its tilt"""
    from PIL import Image, ImageDraw
    c, s = math.cos(a), math.sin(a)
    P = lambda u, v: (x + (u * c - v * s) * k, y + (u * s + v * c) * k)
    T, B, L, Q, M = P(0, -19), P(0, 24), P(-17, -3), P(17, -3), P(0, -3)
    # the line, sagging, and the tail with its bows
    for n in range(300):
        u = n / 299
        lx, ly = M[0] + (84 - M[0]) * u, M[1] + (232 - M[1]) * u + math.sin(u * math.pi) * 22
        p.px(lx, ly, '#fffdf0' if ly < 128 else '#dce8ec')
    pts = []
    for n in range(80):
        u = n / 79
        w = math.sin(2 * math.pi * (t - u * 1.4)) * 7 * u
        pts.append((B[0] - 7 * u + w, B[1] + 56 * u))
        p.px(*pts[-1], '#2848a8')
        p.px(pts[-1][0] + 1, pts[-1][1], '#183070')
    for n in (13, 29, 45, 61, 77):
        tx, ty = pts[n]
        for d in range(1, 6):
            for e in range(-(d + 1) // 2, (d + 1) // 2 + 1):
                p.px(tx - d, ty + e, '#78b8fc' if e < -1 else '#3878e8' if e < 1 else '#2050b0')
                p.px(tx + 1 + d, ty + e, '#58a0f8' if e < -1 else '#2860d0' if e < 1 else '#183c90')
        p.px(tx, ty, '#e8f0ff')
        p.px(tx + 1, ty, '#a8c8f8')
    # the sail, eight times the size, then down to pixels
    Z = 8
    x0, y0, W = int(x) - 44, int(y) - 44, 88
    im = Image.new('RGBA', (W * Z, W * Z), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    S = lambda q: ((q[0] - x0) * Z, (q[1] - y0) * Z)
    poly = lambda qs, col: d.polygon([S(q) for q in qs], fill=col)
    grow = lambda g: [P(*q) for q in ((0, -19 - g * 1.4), (17 + g * 1.4, -3), (0, 24 + g * 1.5), (-17 - g * 1.4, -3))]
    poly(grow(1.0), '#241038')
    poly((T, M, L), '#fc6850')
    poly((T, Q, M), '#d83038')
    poly((L, M, B), '#fce058')
    poly((M, Q, B), '#f0a828')
    poly((P(-1, -17), P(-14, -4.4), P(-11, -4.4), P(-1, -14)), '#ffa888')     # light along the leading edge
    poly((P(-14.4, -1.4), P(-1, 20), P(-1, 16), P(-12, -1.4)), '#fff4a0')
    poly((P(14.8, -2), P(1, 20.5), P(1, 23), P(16.4, -3)), '#c87818')
    for q0, q1, col in ((T, B, '#8c2c30'), (L, Q, '#8c2c30')):
        d.line([S(q0), S(q1)], fill=col, width=Z)
    def oval(u, v, ru, rv, col):
        d.polygon([S(P(u + ru * math.cos(h / 24 * math.pi), v + rv * math.sin(h / 24 * math.pi))) for h in range(48)], fill=col)
    for e in (-5, 5):
        oval(e, -7.4, 4.1, 5.0, '#241038')
        oval(e, -7.4, 3.3, 4.2, '#fffdf4')
        oval(e + .9, -6.6, 1.5, 2.0, '#241038')
    grin = [P(-9 + 18 * h / 12, .6 + 1.2 * math.sin(h / 12 * math.pi)) for h in range(13)] + [P(9 - 18 * h / 16, .6 + 9.2 * math.sin(h / 16 * math.pi) ** .8) for h in range(17)]
    poly(grin, '#401028')
    poly([P(-7.4 + 14.8 * h / 8, 1.3 + 1.1 * math.sin(h / 8 * math.pi)) for h in range(9)] + [P(6.8 - 13.6 * h / 8, 3.2 + 1.2 * math.sin(h / 8 * math.pi)) for h in range(9)], '#fffdf4')
    oval(0, 7.9, 3.6, 1.6, '#f06878')
    q = np.asarray(im, float).reshape(W, Z, W, Z, 4)
    al = q[..., 3].mean((1, 3)) / 255
    rgb = (q[..., :3] * q[..., 3:]).sum((1, 3)) / np.maximum(q[..., 3].sum((1, 3)), 1)[..., None] / 255
    for r in range(W):
        for e in range(W):
            if al[r, e] > .5 and 0 <= y0 + r < p.h and 0 <= x0 + e < p.w:
                p.a[y0 + r, x0 + e] = rgb[r, e]


def sway(p, poly, base, tall, t, amp=3.2):
    """the photograph's own flames, bent and stretched a little by the draught"""
    m = p.mask(poly, feather=2)
    k = ((base - p.y) / tall).clip(0, 1)
    w = 2 * math.pi
    dx = (np.sin(w * (t - k * 1.3) + p.x * .05) * amp + np.sin(w * (2 * t - k * 2.6) + p.x * .13) * amp * .5) * k * m
    dy = (np.sin(w * (t + p.x / 31.)) * 4.5 + np.sin(w * (2 * t + p.x / 13.)) * 2) * k * m
    sy = np.clip(np.round(p.y + dy), 0, p.h - 1).astype(int)
    sx = np.clip(np.round(p.x + dx), 0, p.w - 1).astype(int)
    p.a = p.a[sy, sx]


def midge(p, x, y, t, k, left):
    """a black fly you can see coming: humped back, red eye, wings a blur"""
    s = -1 if left else 1
    up = int(t * 24 + k) % 2
    for dx, dy in (((-1, -3), (-2, -4), (-3, -4), (0, -3), (1, -4), (2, -4)) if up else ((-3, -2), (-4, -2), (-2, -2), (1, -3), (2, -3), (-5, -1))):
        p.px(x + s * dx, y + dy, '#f0f8ff' if dx % 2 else '#b8cce8')
    for dx, dy in ((-3, 0), (-2, -1), (-2, 0), (-2, 1), (-1, -2), (-1, -1), (-1, 0), (-1, 1), (0, -2), (0, -1), (0, 0), (0, 1), (1, -1), (1, 0), (1, 1), (2, 0), (2, 1)):
        p.px(x + s * dx, y + dy, '#140c1c')
    p.px(x - s, y - 2, '#645c7c')
    p.px(x + s * 2, y, '#e83838')
    for dx in (-1, 1):
        p.px(x + dx, y + 2, '#140c1c')


def shuttle(p, x, y, a):
    c, s = math.cos(a), math.sin(a)
    P = lambda u, v: (x + u * c - v * s, y + u * s + v * c)
    p.a[p.mask([P(5, -3.4), P(5, 3.4), P(-8, 7.4), P(-8, -7.4)]) > .4] = hexc('#241038')
    p.a[p.mask([P(4, -2.4), P(4, 2.4), P(-7, 6), P(-7, -6)]) > .5] = hexc('#fffdf4')
    p.a[p.mask([P(4, 0), P(4, 2.4), P(-7, 6), P(-7, 1)]) > .5] = hexc('#c8c8e4')
    for v in (-4, 0, 4):
        for k in range(8):
            q = P(-7 + k, v * (1 - k / 12))
            p.px(q[0], q[1], '#9890c0')
    p.a[p.mask((*P(6, 0), 3.6, 3.6)) > .4] = hexc('#241038')
    p.a[p.mask((*P(6, 0), 2.6, 2.6)) > .5] = hexc('#e83848')
    q = P(6, -1)
    p.px(q[0], q[1], '#ffa890')


def register_events(scene, ticks):
    @scene('ev_badm', ticks(12, 4))
    def _(t):
        p = Print('ev_badm')
        X = lambda u: 74 + 196 * u
        Y = lambda u: 91 - 30 * u * (1 - u) - 4 * u
        for k in range(1, 9):                             # where it has just been
            u = t - k * .016
            if u > .02:
                for e in (-1, 0, 1)[:3 if k < 4 else 1]:
                    p.px(X(u) - 8, Y(u) + e + 1, '#fff0c0' if k < 4 else '#f8c890')
        if t > 0:
            shuttle(p, X(t), Y(t), math.atan2(Y(t + .02) - Y(t), X(t + .02) - X(t)))
        return p

    @scene('ev_arch', ticks(8, 8))
    def _(t):
        p = Print('ev_arch')
        p.glints(p.mask([(0, 135), (92, 135), (92, 152), (0, 155)], [(114, 146), (150, 146), (150, 151), (114, 151)]), t, 14, col='#a4d0e8', dim='#5c8cb0')
        x, y = loop([(28, 178), (40, 170), (54, 176), (46, 190), (32, 188)], t)
        up = int(t * 8) % 2
        for dx in ((1, 2, 3) if up else (1, 2)):
            for s in (-1, 1):
                for dy in range(-dx, 2):
                    p.px(x + s * dx, y + dy - (1 if up else 0), '#fffdf0' if dy < 0 else '#f8d850')
        for dy in range(-1, 3):
            p.px(x, y + dy, '#2c1c30')
        return p

    @scene('ev_fire', ticks(10, 5))
    def _(t):
        p = Print('ev_fire')
        sway(p, [(50, 206), (56, 176), (66, 150), (70, 128), (78, 108), (88, 108), (96, 134), (104, 156), (118, 170), (124, 190), (120, 206)], 186, 80, t)
        p.sparks(84, 128, 60, 74, t, 22, seed=8)
        return p

    @scene('ev_kite', ticks(8, 7))
    def _(t):
        p = Print('ev_kite')
        p.glints(p.mask([(0, 150), (256, 166), (256, 224), (0, 224)]), t, 34, col='#fdffff', dim='#b8e4f8')
        w = 2 * math.pi * t
        kite(p, 202 + 4 * math.sin(w), 58 + 3 * math.sin(w + 1.2), .30 + .10 * math.sin(w + .6), t)
        return p

    @scene('ev_penny', ticks(12, 4))
    def _(t):
        p = Print('ev_penny')
        for k, (cx, cy, rx, ry, n, ph, big) in enumerate(((40, 124, 18, 8, 1, .0, 1), (56, 106, 12, 9, 1, .3, 1), (22, 146, 12, 7, 1, .15, 1), (76, 132, 12, 7, 1, .55, 1), (16, 98, 9, 12, 1, .7, 1),
                                                          (112, 73, 16, 3, 1, .2, 1), (60, 142, 6, 8, 2, .45, 0), (38, 84, 14, 6, 1, .85, 1), (146, 96, 4, 6, 1, .4, 0), (62, 74, 9, 4, 2, .6, 0))):
            w = 2 * math.pi * (t * n + ph)
            x, y = cx + rx * math.sin(w), cy + ry * math.sin(2 * w + 1)
            midge(p, x, y, t, k, math.cos(w) < 0) if big else p.fly(x, y, t, k, 1)
        return p

    @scene('ev_dive', ticks(8, 8))
    def _(t):
        p = Print('ev_dive')
        p.glints(p.mask([(0, 142), (112, 134), (112, 170), (78, 214), (0, 214)], [(142, 134), (256, 130), (256, 214), (182, 214), (162, 176), (142, 172)]), t, 46, col='#fdffff', dim='#c0dcec')
        from drawn_ev_dive import diver
        k = int(round(t * 8)) % 8
        diver(p.a, (0, 1, 0, 0, 1, 0, 1, 0)[k], k / 6)                 # it comes in fits
        return p

    @scene('ev_sun', ticks(12, 6))
    def _(t):
        import plates
        p = Print('ev_sun')
        k = int(round(t * 12)) % 12
        by = (0, 0, 1, 2, 2, 3, 3, 3, 2, 2, 1, 0)[k]
        p.a = np.asarray(plates.make_sun(0 if k in (5, 6, 7) else 1, by)).astype(float) / 255
        d = (k * 3) % 36                                  # sweat
        for x, y0 in ((74, 78), (163, 84)):
            y = y0 + d
            for dx, dy, c in ((0, -2, '#e8fcff'), (0, -1, '#a8e4fc'), (-1, 0, '#a8e4fc'), (0, 0, '#e8fcff'), (1, 0, '#58b0e8'), (-1, 1, '#58b0e8'), (0, 1, '#58b0e8'), (1, 1, '#3888c8')):
                if k < 11:
                    p.px(x + dx, y + dy, c)
        return p

    @scene('ev_map', ticks(12, 6))
    def _(t):
        import drawn_ev_map as M
        p = Print('ev_map')
        M.move(p, t)
        return p


def register(scene, ticks):
    register_events(scene, ticks)
    @scene('pond', ticks(8, 9), size=FULL)
    def _(t):
        p = Print('pond')
        m = p.mask([(254, 134), (254, 222), (34, 222), (46, 188), (62, 180), (200, 190), (208, 176), (110, 158), (150, 146)])
        p.glints(m, t, 46)
        return p.stamp("'14 5 17")

    @scene('crew', ticks(8, 9), size=FULL)
    def _(t):
        p = Print('crew')                               # somebody else's fire, off to the right; it still finds everyone
        p.haze(p.mask([(256, 92), (256, 158), (238, 158), (236, 120), (228, 112), (212, 112), (206, 100), (204, 74), (214, 60), (232, 64)], feather=9), t, '#f0ecf4', k=(0, .14, .30, .46))
        p.fly(*loop([(60, 40), (76, 34), (88, 44), (70, 50)], t), t)
        return p                                        # (the photo has no date on it)

    @scene('smoke', ticks(8, 8))
    def _(t):
        p = Print('smoke')
        p.haze(p.mask([(176, 70), (196, 30), (206, 0), (240, 0), (240, 96), (222, 100), (212, 108), (208, 126), (180, 122)], feather=5), t, '#e8ecf4', k=(0, .14, .28, .40))
        return p.stamp("'26 5 16")

    @scene('manage', [(0, 60), (1, 5), (2, 5), (3, 8), (2, 5), (1, 5), (0, 40)] + [(0, 8)])
    def _(t):
        p = Print('manage')
        if t:
            p.star(94, 48, [0, 2, 4, 6][int(t)])
        return p.stamp("'25 5 16")

    @scene('trail', ticks(8, 7))
    def _(t):
        import drawn_trail
        p = Print('trail')
        p.a[:] = drawn_trail.draw(p.a, 2.6 * math.sin(4 * math.pi * t))
        p.fly(*loop([(132, 86), (146, 78), (152, 92), (138, 100), (126, 94)], t), t)
        p.fly(*loop([(40, 86), (30, 78), (22, 90), (34, 98)], t + .3), t, 1)
        p.fly(*loop([(118, 96), (124, 88), (116, 84), (110, 92)], t + .6), t, 1)
        return p.stamp("'26 5 18")

    @scene('bag', ticks(8, 7))
    def _(t):
        p = Print('bag')
        if .6 < t < .7:
            lid(p, 88, 62.8, 4.2, 4, '#d08440', '#100c14')
            lid(p, 111, 53, 4.6, 4.2, '#d08440', '#100c14')
        p.fly(*loop([(172, 57), (188, 62), (206, 74), (194, 80), (180, 68)], t), t, 0, 1)
        return p.stamp("'25 5 18")

    @scene('target', [(0, 60), (1, 5), (2, 5), (3, 8), (2, 5), (1, 5), (0, 40)] + [(0, 8)])
    def _(t):
        p = Print('target')
        if t:
            p.star(138, 100, [0, 2, 4, 6][int(t)])
        return p.stamp("'13 5 19")

    @scene('archers')
    def _(t):
        return Print('archers').stamp("'13 5 17")

    @scene('badm', [(i, 5) for i in range(12)] + [(12, 26)])
    def _(t):
        p = Print('badm')
        k = t / 11
        if k <= 1:                                      # the birdie: up over the fir and out of the frame
            x, y = 62 + k * 190, 44 - 78 * k + 84 * k * k
            dx, dy = 190, -78 + 168 * k
            d = math.hypot(dx, dy)
            ux, uy = dx / d, dy / d
            for i in range(9):                          # skirt, widening behind the cork
                w = 1 + i * .42
                for j in np.arange(-w, w + .1, .5):
                    c = '#ffffff' if j < 0 else '#d0dcec'
                    if i % 3 == 2:
                        c = '#a8b8d4'
                    p.px(x - ux * i - uy * j, y - uy * i + ux * j, c)
            for i in range(3):
                for j in (-1, 0, 1):
                    p.px(x + ux * (i + 1) - uy * j, y + uy * (i + 1) + ux * j, '#e04838' if j < 1 else '#a02830')
            for i in (13, 16, 20):                      # speed marks
                p.px(x - ux * i, y - uy * i, '#ffffff')
                p.px(x - ux * i - 1, y - uy * i, '#ffffff')
        return p.stamp("'13 5 19")

    @scene('chop', ticks(8, 8))
    def _(t):
        p = Print('chop')
        p.haze(p.mask([(196, 156), (190, 110), (200, 84), (216, 76), (238, 84), (238, 160)], feather=6), t, '#90a8d0', k=(0, .16, .30, .44), seed=6)
        p.haze(p.mask([(203, 22), (199, 0), (222, 0), (212, 22)], feather=2), t, '#e4ecf8', k=(0, .25, .45, .6), cy=8, cx=9, up=24, seed=2, lo=.3)
        return p

    @scene('penny', ticks(12, 5))
    def _(t):
        p = Print('penny')
        if .55 < t < .63:
            lid(p, 70, 82.4, 4.2, 4, '#2c3048', '#080610')
            lid(p, 112, 81.6, 6, 4.2, '#2c3048', '#080610')
        p.fly(*loop([(112, 26), (138, 14), (150, 30), (128, 42), (104, 40)], t), t, 0, 1)
        p.fly(*loop([(26, 40), (14, 58), (21, 76), (31, 54)], t + .4), t, 1, 1)
        p.fly(*loop([(188, 88), (200, 80), (198, 98), (182, 102)], t + .7), t, 1, 1)
        p.fly(*loop([(70, 26), (82, 16), (92, 28), (78, 38)], t + .15), t)
        return p.stamp("'26 5 17")

    # one at a time, all the way round the wall
    @scene('mayor', [(0, 11), (1, 11), (0, 11), (1, 11), (0, 11), (1, 11), (0, 11), (1, 11), (0, 40), (2, 7), (0, 50)])
    def _(t):
        p = Print('mayor')
        if t == 1:                                      # it's a warm day to be in charge
            q = p.a[40:47, 128:140].copy()
            p.a[41:48, 128:140] = np.where((q[..., :1] > q[..., 2:] * 1.15) & (q[..., :1] > .5), q, p.a[41:48, 128:140])
        if t == 2:
            lid(p, 127.5, 27, 3.8, 2.4, '#d89c64', '#241c2c')
        return p.stamp("'24 5 19")

    @scene('dogs', [(0, 60), (1, 7), (0, 34), (6, 7), (0, 48), (4, 7), (0, 20), (9, 7), (0, 52), (2, 7), (0, 30), (8, 7), (0, 44), (5, 7), (0, 26), (7, 7), (0, 38), (3, 7)])
    def _(t):
        p = Print('dog0')
        a = np.zeros((168, 240, 3)) + hexc('#f0ece0')
        for i in range(9):
            q = np.asarray(Image.open(os.path.join(HERE, 'plates', 'dog%d.png' % i)).convert('RGB')).astype(float) / 255
            y, x = i // 3 * 56 + 1, i % 3 * 80 + 1
            if int(t) == i + 1 == 9:                          # Jasmine doesn't blink, she laughs
                import drawn_dogs as D
                q = np.clip(D.dog8(np.zeros((54, 78, 3)), 1), 0, 1)
            elif int(t) == i + 1:
                import drawn_dogs as D
                D.SEEN.clear()
                D.ALL[i](np.zeros((54, 78, 3)))
                eyes = D.SEEN or {1: [('big', 23, 19), ('big', 48, 25)], 2: [('sml', 26, 13)]}[i]
                tones = []
                for k, ex, ey in eyes:                                   # the lid is the fur round it, its middle tone
                    x0, y0, w = int(ex), int(ey), len(D.EYES[k][0])
                    ring = np.concatenate([q[max(0, y0 - 2):y0, x0:x0 + w].reshape(-1, 3), q[y0:y0 + 5, max(0, x0 - 2):x0].reshape(-1, 3), q[y0:y0 + 5, x0 + w:x0 + w + 2].reshape(-1, 3)])
                    tones.append(ring[np.argsort(ring @ [.3, .6, .1])[int(len(ring) * .58)]].copy())
                c = max(tones, key=lambda v: v @ [.3, .6, .1])
                for k, ex, ey in eyes:
                    rows = D.EYES[k]
                    for j, s in enumerate(rows):
                        for u, ch in enumerate(s):
                            if ch != '.':
                                q[int(ey) + j, int(ex) + u] = hexc('#141020') if j == len(rows) - 2 else c
            a[y:y + 54, x:x + 78] = q
        p.a = a
        p.h, p.w = 168, 240
        return p

    @scene('surf', ticks(8, 8))
    def _(t):
        p = Print('surf')
        body = p.mask([(28, 64), (80, 62), (82, 55), (99, 55), (99, 46), (110, 42), (146, 36), (172, 26), (192, 26), (210, 50), (233, 64), (232, 78), (204, 74), (207, 119), (172, 136), (153, 148), (140, 151), (96, 164), (36, 165), (32, 151), (68, 132), (68, 122), (100, 107), (96, 80), (28, 78)])
        p.glints(1 - body, t, 74, seed=8, col='#d8f0f8', dim='#6ca4c0', length=(3, 6))
        return p.stamp("'12 5 20")

    for nm, wat, sd in (('cold', [(160, 118), (240, 116), (240, 150), (206, 156)], 3), ('cold2', [(176, 146), (240, 146), (240, 166), (196, 160)], 5)):
        def f(t, nm=nm, wat=wat, sd=sd):
            p = Print(nm)
            p.glints(p.mask(wat), t, 16, seed=sd, col='#ffffff', dim='#c8e0e8')
            return p.stamp("'26 5 16")
        scene(nm, ticks(8, 8))(f)

    @scene('rainbow', ticks(16, 8), size=FULL)
    def _(t):
        p = Print('rainbow')
        bow(p)
        # geese heading home across the storm
        gx = 250 - t * 290
        for i, (dx, dy) in enumerate(((0, 0), (7, -3), (7, 4), (14, -6), (15, 8), (22, -9))):
            x, y = gx + dx, 74 + dy - t * 12 + math.sin(t * 25 + i) * .6
            u = int(t * 32 + i * 1.3) % 4
            wing = ((-2, -2), (-1, -1), (1, -1), (2, -2)) if u == 0 else ((-2, 1), (-1, 0), (1, 0), (2, 1)) if u == 2 else ((-2, 0), (-1, 0), (1, 0), (2, 0))
            for a, b in ((0, 0), (0, 1)) + wing:
                p.px(x + a, y + b, '#1c1838')
        for i, (x, y) in enumerate(((60, 206), (112, 214), (152, 200))):   # last drops on the pond
            k = (t * 2 + i * .37) % 1
            r = 2 + k * 12
            if k < .8:
                for a in np.linspace(0, 2 * math.pi, 56):
                    X, Y = int(round(x + r * math.cos(a))), int(round(y + r * .30 * math.sin(a)))
                    if 0 <= Y < 224:
                        p.px(X, Y, p.a[Y, X] * .72 + np.array([.24, .24, .27]))
        return p

    @scene('pals', ticks(8, 7))
    def _(t):
        p = Print('pals')
        p.fly(*loop([(196, 40), (212, 52), (222, 38), (208, 26)], t), t)
        return p

    for nm, d in (('selfie', "'24 5 19"), ('circle', "'26 5 16"), ('grin', "'26 5 15")):
        scene(nm)(lambda t, nm=nm, d=d: Print(nm).stamp(d))

    @scene('gang', size=(480, 168))
    def _(t):
        p = Print('gang')
        return p.stamp("'25 5 19")

    @scene('song', ticks(12, 6))
    def _(t):
        p = Print('song')
        body = p.mask([(16, 68), (30, 50), (68, 48), (72, 32), (98, 32), (100, 60), (136, 70), (138, 86), (104, 100), (134, 128), (40, 130)], [(140, 36), (170, 30), (182, 60), (220, 52), (240, 118), (180, 126), (172, 80), (140, 80)], [(106, 118), (166, 118), (166, 141), (106, 141)])
        p.sparks(136, 168, 90, 176, t, 26, 5, keep=body)
        return p.stamp("'12 5 21")

    @scene('dance', ticks(8, 6))
    def _(t):
        p = Print('dance')
        keep = p.mask([(68, 40), (76, 26), (130, 24), (136, 168), (76, 168), (90, 104), (82, 74)])
        hot = p.mask([(20, 108), (22, 66), (34, 58), (72, 58), (84, 74), (84, 108)])
        L = p.a @ np.array([.3, .6, .1])
        b = (hot > .5) & (L > .62) & (keep < .5)
        p.a[b] = R.ramp(((L[b] - .62) / .38)[None], ['#6c2018', '#a83018', '#e06818', '#f8a838'])[0]
        p.fire([(32, 104, 9, 40, .1), (43, 105, 11, 58, .5), (55, 105, 11, 66, .8), (67, 105, 10, 48, .3), (77, 104, 8, 34, .55), (49, 105, 26, 30, .2)], t, keep)
        p.logs([(24, 103, 58, 107, 3), (46, 108, 82, 102, 3), (18, 109, 34, 98, 2)])
        p.haze(p.mask([(30, 40), (26, 0), (84, 0), (80, 24), (66, 40)], feather=6) * (keep < .5), t, '#a8c0f0', k=(0, .14, .26, .38), seed=3)
        p.sparks(50, 70, 44, 72, t, 16, 4, keep=keep)
        return p.stamp("'14 5 17")

    @scene('ooh', ticks(12, 5))
    def _(t):
        p = Print('ooh')
        import drawn_ooh
        p.a[:] = drawn_ooh.draw(p.a, t)
        return p.stamp("'17 5 19")

    @scene('night', ticks(12, 6), size=FULL)
    def _(t):
        p = Print('night')
        p.dither_sky(70, 160, 0, 62)
        rr = np.random.default_rng(21)
        L = p.a @ np.array([.3, .6, .1])
        n = 0
        while n < 40:
            x, y = int(rr.integers(66, 168)), int(58 * rr.random() ** 1.5)
            c = p.a[y, x]
            if c[2] < c[0] * 1.9 or L[y, x] > .24 or abs(x - 133) < 3 and y > 28:
                continue
            tw = (t + rr.random()) % 1
            b = n % 5 == 0
            p.px(x, y, '#ffffff' if (b and tw < .5) else '#c8d4f8' if n % 2 or b else '#7c8cc8')
            if b and n % 10 == 0 and tw < .34:
                for a, e in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    p.px(x + a, y + e, '#6878b8')
            n += 1
        ring = p.mask((132, 139, 23, 9))
        p.a[ring > .5] = p.a[ring > .5] * .4 + hexc('#b02812') * .6
        front = p.mask([(104, 144), (108, 148), (120, 151), (134, 152), (150, 150), (160, 144), (162, 170), (100, 170)])
        p.fire([(120, 148, 8, 28, .1), (130, 149, 11, 50, .5), (141, 149, 10, 42, .85), (150, 147, 7, 24, .3), (134, 150, 15, 30, .7)], t, front, seed=5)
        p.logs([(118, 149, 138, 145, 2), (128, 146, 151, 150, 2)])
        p.sparks(135, 112, 26, 100, t, 18, 7)
        for i in range(2):                              # two moths and a porch light, same as always
            a = 2 * math.pi * (t * (1 + i) + i * .4)
            p.px(70 + (4.6 + i * 1.6) * math.cos(a), 46.5 + (3.2 + i) * math.sin(a * (1 + i % 2)), '#fff4d8' if i else '#d8c0a0')
        return p
