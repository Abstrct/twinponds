"""Landscapes for the album, painted with tools/px.py: material + light, leaf
clumps, boughs and streaks. Every picture picks a palette (its hour) and a sun."""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools'))
from px import LEAF, LEAF_S, TUFT, Canvas, bands, conifer, leaves, spread  # noqa: E402,F401

DAY = {
    'sky': ['#3060b8', '#4478cc', '#5c94dc', '#80b4e8', '#a8d0f0', '#d0e8f0', '#f0f0d8'],
    'cloud': ['#90a4d4', '#b8c8e8', '#e0e8f4', '#fffcf0'],
    'far': ['#6c98b8', '#80a8b8', '#98b8b0'],
    'mid': ['#2c5464', '#386c60', '#4c885c', '#78a85c'],
    'pine': ['#102038', '#143440', '#1c5040', '#347440', '#649c44', '#a8c850'],
    'leaf': ['#18403c', '#286038', '#4c8838', '#80b038', '#b4d44c', '#e8f088'],
    'grass': ['#184840', '#246840', '#3c8840', '#64a83c', '#94c444', '#c4dc58', '#f0f090'],
    'water': ['#142c50', '#1c4468', '#286080', '#3c8098', '#64a4b0', '#a0d0d0', '#f0f8e8'],
    'earth': ['#483848', '#705850', '#987c60', '#c0a078', '#e4c898', '#f8e8c0'],
    'wood': ['#281828', '#483040', '#745058', '#a07c70', '#c8a890', '#e8d0b0', '#f8ecd0'],
    'bark': ['#302038', '#503c4c', '#7c6460', '#a89080', '#d8c4a0'],
    'flower': ['#b87820', '#f0c028', '#fff080'],
    'white': ['#8898c0', '#c0cce0', '#f8f8f0'],
    'red': ['#500c28', '#901830', '#d02c38', '#f05848', '#f8a078'],
    'reed': ['#304830', '#5c7034', '#98983c', '#d0c060', '#f0e8a0'],
    'brick': ['#381c30', '#603040', '#8c4848', '#b86c58', '#e09c78'],
    'roof': ['#181828', '#282c48', '#3c4468', '#5c6890', '#8c98b8'],
    'glass': ['#283858', '#5080a8', '#98c8d8', '#f0f8e8'],
}
STORM = dict(DAY, **{     # the sun comes back under a slate sky
    'sky': ['#38406c', '#485480', '#606c98', '#8488a8', '#b0a0a8', '#e0bc98', '#f8d890', '#f8e8a8'],
    'cloud': ['#404870', '#586490', '#7c84a8', '#b0a8b8'],
    'far': ['#786c80', '#a88870', '#c8a060'],
    'mid': ['#503c48', '#885c40', '#c09038', '#f0c850'],
    'pine': ['#101c34', '#183438', '#285038', '#4c7434', '#90982c', '#e0c848'],
    'grass': ['#183438', '#2c5038', '#507434', '#849830', '#c0b83c', '#f0d860', '#f8f0a0'],
    'water': ['#202c50', '#303c64', '#48547c', '#6c7090', '#a08c98', '#d8b098', '#f8dca0'],
    'reed': ['#383038', '#685038', '#a07838', '#d8a848', '#f8e088'],
})
DUSK = dict(DAY, **{
    'sky': ['#141c4c', '#1c2c68', '#284488', '#3c60a8', '#6080c0', '#98a0cc', '#d8b8c0', '#f8d0a8'],
    'far': ['#384878', '#485480', '#585c84'],
    'mid': ['#18284c', '#203458', '#2c4464', '#3c5870'],
    'pine': ['#080c20', '#0c182c', '#142838', '#1c3c44', '#30544c', '#587454'],
    'grass': ['#102030', '#183438', '#28483c', '#406040', '#647c40', '#989c50', '#e0c070'],
    'earth': ['#20182c', '#382838', '#583c44', '#7c5850', '#a87c60', '#d8b080'],
    'reed': ['#182430', '#303c38', '#50583c', '#807848', '#b8a058'],
})
NIGHT = dict(DAY, **{
    'sky': ['#080818', '#0c1028', '#101838', '#182048', '#202c58', '#2c3868', '#384878', '#485888'],
    'cloud': ['#141838', '#1c2448', '#28305c', '#384070'],
    'far': ['#182448', '#1c2850', '#243058'],
    'mid': ['#0c1430', '#101c3c', '#182848', '#203454'],
    'pine': ['#040814', '#080f20', '#0c182c', '#142438', '#1c3444', '#304c50'],
    'leaf': ['#081020', '#0c1c2c', '#142c38', '#204040', '#345448', '#506c50'],
    'grass': ['#080c1c', '#0c1828', '#142830', '#203a38', '#34503c', '#546c44', '#808c50'],
    'water': ['#080c20', '#0c1430', '#142040', '#1c3054', '#2c4468', '#48608c', '#90a0c0'],
    'earth': ['#180c1c', '#2c1828', '#482830', '#6c3c38', '#985840', '#d08850', '#f8c078'],
    'bark': ['#100814', '#201424', '#382430', '#583840', '#805448', '#b87c50'],
    'wood': ['#100c1c', '#201828', '#382838', '#543c44', '#785450', '#a07058', '#d09868'],
    'reed': ['#081018', '#142028', '#243434', '#3c4c3c', '#586848'],
})
SHADE = dict(DAY, **{      # the swim pond, down among the cedars
    'mid': ['#183844', '#204c44', '#306044', '#4c7c48'],
    'pine': ['#0c1c30', '#103038', '#184838', '#2c643c', '#548c40', '#90b448'],
})
WOOD = dict(DAY, **{
    'air': ['#406848', '#6c9450', '#98bc58', '#c4d870', '#ecf0a0'],
    'leaf': ['#204838', '#347038', '#5c9838', '#90c040', '#c4dc58', '#f0f8a0'],
    'wood': ['#482c38', '#6c4444', '#986458', '#c08c68', '#dcb080', '#f0d0a0', '#f8e8c8'],
})
STORM['bow'] = ['#f07068', '#f8a868', '#f8e078', '#90d888', '#70b8e8', '#a090d8']


def canvas(w, h, pal):
    return Canvas(w, h, pal)


# ---------------------------------------------------------------- sky
def puff(c, x, y, w, h, R, lo=0, hi=3):
    """A fair-weather cloud: flat blue belly, heaped top, lit from the upper
    left. Heaps are overlapping lobes of falling size, never a row of circles."""
    yy, xx = np.mgrid[0:c.h, 0:c.w]
    lobes = []
    n = max(3, int(w / 9))
    for i in range(n):
        u = (i + .5) / n * 2 - 1 + R.uniform(-.1, .1)
        r = h * (.42 + .5 * (1 - abs(u) ** 1.7)) * R.uniform(.82, 1.12)
        lobes.append((x + u * w / 2 * .84, y - r * .62, r * R.uniform(1.0, 1.3), r))
    lobes += [(x + R.uniform(-.25, .2) * w, y - h * .9, h * .5, h * .42)]
    flat = yy <= y + 1
    body = np.zeros((c.h, c.w), bool)
    for lx, ly, rx, ry in lobes:
        body |= ((xx - lx) / rx) ** 2 + ((yy - ly) / ry) ** 2 < 1
    body &= flat
    c.fill(body, 'cloud', lo + 1)
    lit = np.zeros_like(body)
    top = np.zeros_like(body)
    for lx, ly, rx, ry in lobes:
        lit |= ((xx - lx + rx * .16) / rx / .86) ** 2 + ((yy - ly + ry * .26) / ry / .84) ** 2 < 1
        top |= ((xx - lx + rx * .3) / rx / .62) ** 2 + ((yy - ly + ry * .42) / ry / .54) ** 2 < 1
    c.fill(body & lit, 'cloud', min(hi, lo + 2))
    c.fill(body & top, 'cloud', min(hi, lo + 3))
    # the belly: long flat strokes
    for k in range(3):
        a = x - w * (.44 - .10 * k) + R.uniform(-3, 3)
        b = x + w * (.46 - .06 * k) + R.uniform(-3, 3)
        c.fill(body & c.rect(int(a), int(y - k), int(b), int(y - k)), 'cloud', lo)
    for _ in range(3):
        a = x + R.uniform(-.35, .2) * w
        c.fill(body & c.rect(int(a), int(y - h * .28), int(a + w * .2), int(y - h * .28)), 'cloud', lo)


def wisps(c, R, name, lev, items):
    """thin torn streaks: (x0, x1, y)"""
    for x0, x1, y in items:
        x = x0
        while x < x1:
            ln = R.randrange(9, 34)
            c.fill(c.rect(int(x), y, int(min(x1, x + ln)), y), name, lev)
            if R.random() < .5:
                c.fill(c.rect(int(x + 5), y + 1, int(min(x1, x + ln - 3)), y + 1), name, lev)
            x += ln + R.randrange(2, 9)


def stars(c, R, y1, n=60):
    for _ in range(n):
        x, y = R.randrange(c.w), int(R.random() ** 1.3 * y1)
        c.dot(x, y, 'sky', 6 if R.random() < .6 else 7)
        if R.random() < .12:
            c.dot(x, y, 'white', 2)


# ---------------------------------------------------------------- trees
def ridge(c, R, name, y, amp, seed, lev=0, tree=2, y1=None):
    """the furthest plane: one flat shape with a toothed edge"""
    x = np.arange(c.w)
    t = y - amp * np.sin(x * .019 + seed) - amp * .45 * np.sin(x * .047 + seed * 2)
    for i in range(c.w):
        k = (i * 7 + int(seed * 10)) % 6
        c.fill(c.rect(i, int(t[i]) - (tree if k == 0 else tree - 1 if k in (1, 5) else 0), i, c.h if y1 is None else y1), name, lev)


def spruces(c, R, name, y, hs, x0=0, x1=None, gap=10, half=.24, lo=0, hi=3, lift=0, sun=-1, dy=None):
    """a stand of conifers in clumps: heights drift, spacing breathes"""
    x1 = c.w if x1 is None else x1
    x, items, ph = x0 - 4, [], R.uniform(0, 6)
    while x < x1 + 6:
        u = .5 + .5 * math.sin(x * .045 + ph)
        h = hs[0] + (hs[1] - hs[0]) * (u * .65 + R.random() * .35)
        items.append((x, h))
        x += gap * R.uniform(.5, 1.45)
    base = lambda x: int(y if dy is None else y + dy(x))
    for x, h in items:                                 # the dark between them
        b = base(x)
        c.fill(c.poly([(x - h * half * 1.5, b), (x, b - h * .62), (x + h * half * 1.5, b)]), name, lo)
    for x, h in sorted(items, key=lambda q: -q[1]):
        conifer(c, R, name, x, base(x) + 1, h, h * half, sun=sun, lo=lo, hi=hi, lift=lift)


def bush(c, R, name, x, y, w, h, base=1, hi=5, small=False, sun=(-.7, -.7), gap=4.4):
    """undergrowth: a few leaf lobes sitting on the ground, dark underneath"""
    c.fill(c.poly([(x - w * .5, y), (x - w * .36, y - h * .6), (x + w * .3, y - h * .7), (x + w * .52, y)]), name, 0)
    L = [(x - w * .24, y - h * .42, w * .30, h * .42), (x + w * .26, y - h * .36, w * .28, h * .36), (x, y - h * .62, w * .32, h * .40)]
    for l in L:
        leaves(c, R, name, [l], sun=sun, base=base, span=3, gap=gap, small=small, hi=hi)


def broadleaf(c, R, name, x, y, h, w, base=2, hi=5, trunk='bark', tl=2, sun=(-.7, -.7), gap=4.6):
    """a full tree: trunk with a lit edge, crown of six boughs, sky showing through"""
    for k in range(int(h * .62)):
        ww = 3 if k < h * .2 else 2
        for j in range(ww):
            c.dot(x + j - 1, y - k, trunk, max(0, tl + (1 if j == 0 else 0) - (1 if j == ww - 1 else 0)))
    for dx, dy, rx, ry, b in ((.26, .52, .22, .13, -1), (-.28, .50, .22, .13, 0), (.18, .74, .24, .16, 0), (-.16, .72, .26, .17, 0), (.03, .88, .20, .12, 1), (0, .60, .24, .12, 0)):
        leaves(c, R, name, [(x + dx * w, y - dy * h, rx * w, ry * h)], sun=sun, base=base + b, span=3, gap=gap, hi=hi)


# ---------------------------------------------------------------- ground
def meadow(c, R, y0, y1=None, base=3, flowers=0, edge=None, sun=-1, dapple=1.0, name='grass', x0=0, x1=None, fl='flower', tall=0):
    """Grass seen from standing height. Light lies on it in long bands that widen
    toward us; blades appear as tufts, small far off and full size near."""
    y1 = c.h if y1 is None else y1
    x1 = c.w if x1 is None else x1
    top = (lambda x: y0) if edge is None else edge
    m = np.zeros((c.h, c.w), bool)
    for x in range(x0, x1):
        m[max(0, int(top(x))):y1, x] = True
    c.fill(m, name, base)
    H = y1 - y0
    # broad light and shade
    n = int(H * .55 * dapple)
    for i in range(n):
        v = (i + .5) / n
        v = v ** 1.5
        yy = y0 + 1 + v * (H - 2)
        ln = (16 + 66 * v) * R.uniform(.7, 1.4)
        xx = R.uniform(x0 - 20, x1)
        th = max(1, int(1 + v * 4.5))
        d = 1 if (i * 5) % 8 < 5 else -1
        for k in range(th):
            f = 1 - abs(k - (th - 1) / 2) / max(1, th) * 1.1
            a = xx + ln * (1 - f) * .5 + R.uniform(-3, 3)
            c.fill(m & c.rect(int(a), int(yy + k), int(a + ln * f), int(yy + k)), name, base + d)
    # the far edge is lighter and hazier
    for k in range(3):
        for x in range(x0, x1):
            yy = int(top(x)) + k
            if yy < y1 and (k < 2 or (x // 7) % 3):
                c.dot(x, yy, name, base + 1)
    # tufts
    pts = []
    for v0, v1, gap in ((0, .18, 5), (.18, .45, 7.5), (.45, 1, 10.5)):
        pts += spread(R, lambda a, b: True, (x0, y0 + H * v0, x1, y0 + H * v1), gap, 1500)
    for px_, py in sorted(pts, key=lambda q: q[1]):
        v = (py - y0) / H
        ix, iy = int(px_), int(py)
        if iy < top(min(c.w - 1, max(0, ix))) + 2 or iy >= y1 - 1:
            continue
        s = TUFT[3] if v < .22 else R.choice(TUFT[1:3] + [TUFT[3]]) if v < .5 else R.choice(TUFT)
        here = int(c.lev[min(c.h - 1, iy), min(c.w - 1, max(0, ix))])
        for j, row in enumerate(s):                       # keep inside the meadow
            for i, ch in enumerate(row):
                yy, xx = iy - 2 + j, ix + i
                if ch != '.' and 0 <= yy < y1 and x0 <= xx < x1 and m[min(c.h - 1, yy), xx]:
                    c.dot(xx, yy, name, max(0, min(6, here - 2 + int(ch))))
    # flowers in drifts, not evenly
    if flowers:
        dr = [(R.uniform(x0, x1), y0 + H * R.uniform(.12, .95), R.uniform(14, 34)) for _ in range(max(2, flowers // 14))]
        for _ in range(flowers):
            a, b, r = R.choice(dr)
            t, q = R.uniform(0, 6.28), R.random() ** .6 * r
            xx, yy = int(a + math.cos(t) * q * 1.6), int(b + math.sin(t) * q * .55)
            if not (x0 <= xx < x1 - 2 and y0 + 3 < yy < y1 - 2) or not m[yy, xx]:
                continue
            v = (yy - y0) / H
            if v < .3:
                c.dot(xx, yy, fl, 1)
            elif v < .62:
                c.stamp(['12', '.0'], xx, yy, fl)
            else:
                c.stamp(['.12.', '1122', '.01.'], xx, yy, fl)
                c.dot(xx + 1, yy + 3, name, 1)
    return m


def fringe(c, R, y, name='grass', x0=0, x1=None, h=(6, 13), gap=4, lo=0, hi=4, lean=.25, dens=1.0):
    """tall foreground blades, in clumps, dark at the root: frames the picture"""
    x1 = c.w if x1 is None else x1
    x = x0
    while x < x1:
        n = R.randrange(3, 7)
        H = R.uniform(*h)
        for i in range(n):
            hh = H * R.uniform(.6, 1.05)
            l = (i - n / 2) * lean + R.uniform(-.15, .15)
            bx = x + i * 1.3
            for k in range(int(hh)):
                f = k / hh
                v = lo + (hi - lo) * f * (1 if i < n * .6 else .6)
                c.dot(bx + l * f * f * hh, y - k, name, int(round(v)))
                if f < .45:
                    c.dot(bx + 1 + l * f * f * hh, y - k, name, max(0, int(round(v)) - 1))
        x += R.uniform(.7, 1.6) * gap * n / 4 / dens


def cattails(c, R, items, name='reed'):
    for x, y, h in items:
        l = R.uniform(-.12, .16)
        for k in range(int(h)):
            f = k / h
            c.dot(x + l * f * h, y - k, name, 1 if f < .3 else 2 if f < .7 else 3)
        tx, ty = int(x + l * h), int(y - h)
        c.stamp(['.3.', '.2.', '21.', '21.', '21.', '21.', '10.'], tx - 1, ty - 5, 'bark')
        for s in (-1, 1):
            hh = h * R.uniform(.55, .85)
            for k in range(int(hh)):
                f = k / hh
                c.dot(x + s * (2 + 6 * f * f), y - k, name, 1 if f < .4 else 2 if f < .8 else 3)


def stones(c, R, y0, y1, n, name='earth', x0=0, x1=None):
    x1 = c.w if x1 is None else x1
    S = [['34', '21', '10'], ['.43', '321', '.10'], ['33', '11'], ['1.', '.1'], ['.1.1', '1...'], ['.443.', '43321', '.2110'], ['.44.', '4332', '2211', '.00.']]
    for px_, py in spread(R, lambda a, b: True, (x0, y0, x1, y1), 8, n * 6)[:n]:
        v = (py - y0) / max(1, y1 - y0)
        s = R.choice(S[:5] if v < .45 else S)
        if c.mat[min(c.h - 1, int(py)), min(c.w - 1, int(px_))] == c.m(name):
            c.stamp(s, int(px_), int(py), name)


def earth(c, R, y0, y1=None, base=2, edge=None, dapple=1.0, n=60, name='earth'):
    """packed dirt and gravel: flat tone, long dapples, stones in clusters"""
    y1 = c.h if y1 is None else y1
    top = (lambda x: y0) if edge is None else edge
    m = np.zeros((c.h, c.w), bool)
    for x in range(c.w):
        m[max(0, int(top(x))):y1, x] = True
    c.fill(m, name, base)
    H = y1 - y0
    for i in range(int(H * .5 * dapple)):
        v = R.random() ** .8
        yy = y0 + 1 + v * (H - 3)
        ln = (14 + 50 * v) * R.uniform(.7, 1.4)
        xx = R.uniform(-20, c.w)
        th = max(1, int(1 + v * 3))
        d = 1 if i % 3 else -1
        for k in range(th):
            f = 1 - abs(k - (th - 1) / 2) / max(1, th)
            c.fill(m & c.rect(int(xx + ln * (1 - f) * .5), int(yy + k), int(xx + ln * (1 + f) * .5), int(yy + k)), name, base + d)
    stones(c, R, y0 + 1, y1, n, name)
    return m


# ---------------------------------------------------------------- water
def pond(c, R, pal, y0, y1=None, x0=0, x1=None, dark=1, depth=1.0, ripple=1.0, glint=10, top=None, near=0, lum=None):
    """Still water: the picture above, upside down, squashed, a little darker
    and torn sideways row by row; then ripples as dashes, wider toward us."""
    y1 = c.h if y1 is None else y1
    x1 = c.w if x1 is None else x1
    im = np.asarray(c.image(pal)).astype(float) @ np.array([.3, .59, .11])
    ramp = np.array([int(q[1:3], 16) * .3 + int(q[3:5], 16) * .59 + int(q[5:7], 16) * .11 for q in pal['water']])
    H = y1 - y0
    pad = np.pad(im, ((1, 1), (4, 4)), mode='edge')            # water smears detail sideways
    calm = np.median(np.stack([pad[1 + j:1 + j + im.shape[0], 4 + i:4 + i + im.shape[1]] for i in range(-4, 5) for j in (-1, 0, 1)]), 0)
    shift = 0
    for y in range(y0, y1):
        v = (y - y0) / H
        sy = int(y0 - 1 - (y - y0) * depth)
        if sy < 0:
            sy = 0
        if (y - y0) % 2 == 0 or v > .5:
            shift = R.choice([-1, 0, 0, 1]) * (1 + int(v * 3 * ripple))
        for x in range(x0, x1):
            if top is not None and y < top(x):
                continue
            sx = min(c.w - 1, max(0, x + shift))
            l = calm[sy, sx] * (.86 - .10 * dark)
            k = int(np.abs(ramp - l).argmin())
            c.dot(x, y, 'water', max(0, min(5, k - (1 if v > .72 and near else 0))))
    # ripples: long dashes that cross the reflection
    for i in range(int(H * 1.5 * ripple)):
        v = R.random() ** .75
        yy = int(y0 + 1 + v * (H - 2))
        ln = int((4 + 26 * v) * R.uniform(.6, 1.5))
        xx = R.randrange(x0 - 8, x1)
        if top is not None and yy < top(min(c.w - 1, max(0, xx))) + 2:
            continue
        a, b = max(x0, xx), min(x1 - 1, xx + ln)
        if a >= b:
            continue
        ref = int(np.median(c.lev[yy, a:b + 1]))
        c.fill(c.rect(a, yy, b, yy), 'water', max(0, min(5, ref + (1 if i % 3 else -1))))
    for _ in range(glint):
        v = R.random()
        yy, xx = int(y0 + 2 + v * (H - 4)), R.randrange(x0, x1 - 6)
        if top is not None and yy < top(xx) + 2:
            continue
        ln = 2 + int(v * 7)
        c.fill(c.rect(xx, yy, min(x1 - 1, xx + ln), yy), 'water', 5)
        c.fill(c.rect(xx + 1, yy, min(x1 - 1, xx + ln - 1), yy), 'water', 6)


def cast(c, pts, n=1, only=('grass', 'earth', 'wood')):
    """a shadow on whatever is there"""
    c.shade(c.poly(pts), -n, [o for o in only if o in c.names])


def blob(c, x, y, rx, ry, n=1, only=('grass', 'earth', 'wood')):
    yy, xx = np.mgrid[0:c.h, 0:c.w]
    c.shade(((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2 < 1, -n, [o for o in only if o in c.names])


def firepool(c, x, y, r, ry=.36, n=3, only=('earth', 'grass', 'gravel')):
    """the light a fire lays on the ground: stepped ovals with dashed edges"""
    R = random.Random(9)
    yy, xx = np.mgrid[0:c.h, 0:c.w]
    off = np.zeros((c.h, c.w))
    for i in range(c.h):
        j = 0
        while j < c.w:
            k = R.randrange(5, 22)
            off[i, j:j + k] = R.uniform(-.07, .07)
            j += k
    d = np.hypot(xx - x, (yy - y) / ry) / r + off
    for k in range(n):
        c.shade(d < 1 - k / n, 1, [o for o in only if o in c.names])


def put(p, c, pal):
    """hand the painted land to a figure canvas"""
    p.low(np.asarray(c.image(pal)).astype(float))
