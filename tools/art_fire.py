"""SMOKE FOLLOWS YOU: the fire pit after dark.

BG2   the A-frame, the chairs and the gravel. Every pixel has two colours: what
      the dusk gives it and what the fire adds. Tiles are fitted on both at
      once, so one tilemap plus a row of ready-made palettes (fire at 16
      heights) makes real firelight that flickers over everything, and goes out.
BG1   (subscreen, half and half) the smoke: billows drawn here, 22 of them at four
      2-pixel steps, that fire_smoke.inc paints one over another into 32 strips of
      WRAM, a column of the screen each, and sends up two bitplanes at a time.
OBJ   the gang (figure.py) at three sizes, streamed from WRAM; the fire,
      marshmallows, sticks, sparks, bubbles, a white rabbit.
"""
import copy
import math
import random
import numpy as np
from PIL import Image, ImageDraw
from snes import (TileSet, map_bytes, pal_bytes, hexrgb, snap, out, preview,
                  tile_bytes, bgr555)
from paint import convert, BAYER, reduce_tiles
from scene import NIGHT
from px import Canvas, spread
from sprites import Sheet, render
import figure as F
import cast as C
import headkit as HK

# ---- the ring (ev_fire.s reads these from fire_geo.inc) --------------------
CX, CY = 128, 160              # the fire, on the ground
WALK_RX, WALK_RY = 82, 33      # where you walk
SEAT_RX, SEAT_RY = 108, 46     # where the friends sit
BACK_RY = 26                   # both, behind the fire
NPAL = 5                       # scene palettes (BG 2-5 and 7); smoke is 6
LEVELS = 16                    # fire heights in fire_pal.bin
AMB_FIRE = 0.10                # the fire's share of the light when it's out


def _val_noise(rnd, h, w, cell):
    g = rnd.normal(0, 1, (h // cell + 2, w // cell + 2))
    im = Image.fromarray(g.astype(np.float32), 'F').resize(((w // cell + 2) * cell, (h // cell + 2) * cell), Image.BICUBIC)
    return np.asarray(im)[:h, :w]


# Firelight comes in steps. Every pixel of the shared A-frame canvas has a material and a
# level; on top of that goes a zone, 0 (out of reach) to 4 (at the coals). The night gives
# a colour its ambient part, the zone says how much of its firelit one is added, and the
# fire's height (16 palettes) scales that part.
LIT = {  # what the materials look like by firelight alone, dark to light
    'yard': ['#280800', '#501800', '#903408', '#c05810', '#e07818', '#f09830', '#f8b850'],
    'stone': ['#200804', '#501c08', '#904018', '#c86828', '#f09840', '#f8c868', '#f8e898'],
    'steel': ['#180400', '#401404', '#903808', '#f07818', '#f8b848'],
    'coal': ['#180000', '#500800', '#a81800', '#e84000', '#f88810', '#f8d048', '#f8f8a0'],
    'wood': ['#180400', '#381000', '#682408', '#984010', '#c86020', '#e88838', '#f8b058'],
    'rust': ['#180400', '#301000', '#501c04', '#783010', '#a04818'],
    'roof': ['#100200', '#200800', '#301004', '#482008', '#703810'],
    'white': ['#301008', '#703010', '#b05820', '#e08838'],
    'grass': ['#080400', '#141000', '#282000', '#483800', '#705008', '#a07818'],
    'pine': ['#080200', '#100800', '#201400', '#382400', '#603c08', '#805010'],
    'gold': ['#080200', '#180c00', '#301c00', '#503008', '#805010', '#a87020'],
    'red': ['#200000', '#500400', '#980c04', '#e02c08', '#f86828'],
    'teal': ['#080400', '#101800', '#184018', '#387838', '#78b058'],
    'bark': ['#100400', '#200c00', '#381804', '#58280c', '#783c14'],
}
MORE = {  # materials the cabin's canvas hasn't got, by night
    'yard': ['#100c1c', '#181428', '#241c34', '#302440', '#3c3048', '#4c3c54', '#5c4c60'],
    'stone': ['#100e20', '#201c34', '#34304c', '#484464', '#5c587c', '#747094', '#8c88a8'],
    'coal': ['#080410', '#140814', '#240c14', '#401014', '#701808', '#a83008', '#d85810'],     # (embers: they glow on their own)
    'bulb': ['#f85048', '#58d868', '#f8d048', '#58a8f8', '#f8f0c0'],
}
GAIN = (0., .30, .56, .84, 1.12, 1.)
# ---- the night, the woods and the house -------------------------------------------
# Everything above the yard is mine: the real cabin (property/ref) from where the chairs
# are, after dark. Each ramp is written twice: by what's left of the dusk, and with the
# fire up. The fire is low, in front and at (128, 150), so its light climbs the boards.
DUSK = {
    'air':  (['#0a0b20', '#0e1230', '#141c44', '#1c2a5a', '#263c74', '#345090', '#5474ac'], None),
    'moon': (['#28406e', '#b0a888', '#f0e0a0', '#fff8d0'], None),
    'star': (['#3c5890', '#7c9ccc', '#e0ecff'], None),
    'pole': (['#070817', '#0b0f28', '#111a40', '#182752', '#24386c', '#1a1a34', '#2a2440'], ['#090815', '#0d0f27', '#131a3e', '#1a2850', '#26386a', '#4c2a30', '#8c5034']),
    'fir':  (['#050714', '#090e22', '#0f1a34', '#182a48', '#24304c'], ['#070713', '#0c0f20', '#16182c', '#4c3424', '#9c6a2c']),
    'cedar': (['#0a0814', '#120e20', '#1a142a', '#231b36', '#2d2442', '#382d4e', '#44385a', '#524668'],
              ['#120912', '#28121c', '#472026', '#6c322a', '#964a2c', '#c06a34', '#e6943e', '#ffcc78']),
    'tile': (['#090a1c', '#0f1228', '#161b36', '#1f2746', '#2c375a', '#465680'], ['#120b18', '#1c1424', '#2c1c2e', '#44283a', '#683e40', '#8c5c50']),
    'lamp': (['#50241c', '#985020', '#d88428', '#f4b440', '#fcdc7c', '#fff8d4'], None),
    'pale': (['#241e34', '#3a3250', '#544c6c', '#747090'], ['#4a2830', '#94583c', '#d89850', '#ffe0a0']),
    'pipe': (['#10122a', '#20284a', '#3c4c78', '#7488b0'], ['#181426', '#343048', '#645c70', '#a89c9c']),
    'b_am': (['#7c4420', '#ffd060'], None), 'b_rd': (['#701c30', '#ff5848'], None), 'b_gn': (['#1c5840', '#60e078'], None), 'b_bl': (['#24449c', '#68b8ff'], None),
}
FULL = 5                           # the zone that adds the whole of a ramp's firelight
# 75 colours for the lot, so nothing's allowed to be nearly something else
SAME = {('pole', 0): ('fir', 0), ('pole', 1): ('air', 0), ('pole', 2): ('air', 1), ('pole', 3): ('air', 2), ('pole', 4): ('air', 3), ('pole', 5): ('cedar', 2),
        ('pole', 6): ('cedar', 4), ('fir', 1): ('air', 1), ('fir', 2): ('air', 1), ('fir', 3): ('cedar', 2), ('fir', 4): ('cedar', 4),
        ('moon', 0): ('air', 4), ('moon', 1): ('moon', 2), ('star', 0): ('air', 5), ('star', 1): ('air', 6), ('star', 2): ('moon', 3),
        ('tile', 0): ('fir', 0), ('tile', 3): ('cedar', 2), ('lamp', 1): ('cedar', 4), ('lamp', 0): ('cedar', 2), ('lamp', 5): ('pale', 3),
        ('pale', 0): ('cedar', 2), ('pale', 1): ('cedar', 4), ('cedar', 0): ('fir', 0),
        ('b_am', 0): ('cedar', 3), ('b_rd', 0): ('cedar', 3), ('b_gn', 0): ('air', 5), ('b_bl', 0): ('air', 5), ('b_am', 1): ('lamp', 4),
        ('pipe', 0): ('tile', 1), ('pipe', 1): ('tile', 2), ('white', 0): ('stone', 1), ('white', 1): ('cedar', 3), ('white', 2): ('wood', 5)}
ZONE = {'red': (1, 2, 3, 3, 2), 'teal': (1, 2, 3, 3, 2), 'wood': (0, 1, 2, 2, 3, 2)}
for _k, (_n, _f) in DUSK.items():
    MORE[_k] = _n
    if _f:
        LIT[_k] = ['#%02x%02x%02x' % tuple(max(0, b - a) for a, b in zip(hexrgb(p), hexrgb(q))) for p, q in zip(_n, _f)]


def night(y):
    """the sky: broad quiet bands, a crescent over the shed, the Dipper, thin cloud"""
    c = y.c
    v = y.yy + 4 * np.sin(y.xx / 33. + .8) + 2.4 * np.sin(y.xx / 12. + 2) - (y.xx - 128) * .035
    y.put(y.yy < 140, 'air', 0, 0)
    for k, e in enumerate((25, 38, 50, 61, 73)):
        y.put((v >= e) & (y.yy < 140), 'air', k + 1, 0)
    mx, my = 227, 62
    q = np.hypot(y.xx - mx, (y.yy - my) * 1.04)
    rag = 1.6 * np.sin(y.yy * 1.9 + 1) + 1.1 * np.sin(y.yy * .83)          # the glow's edges lie in streaks
    sky = c.mat == c.m('air')
    for r, l in ((27 + rag * 1.6, 4), (18.5 + rag, 5)):
        y.put(sky & (q < r) & (c.lev < l), 'air', l, 0)
    for x0, x1, yy, l in ((206, 240, 75, 6), (212, 232, 76, 5), (198, 224, 79, 6), (218, 246, 53, 5), (196, 212, 57, 5), (10, 52, 47, 3), (20, 40, 48, 3), (60, 104, 58, 4), (72, 92, 59, 4)):
        m = c.rect(x0, yy, x1, yy) & sky
        y.put(m, 'air', l, 0)
    for x, yy, l in STARS:
        y.at(x, yy, 'star', l, 0)
        if l == 2 and (x, yy) in BIG:
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                y.at(x + dx, yy + dy, 'star', 0, 0)
    disc = q < 9.2
    bite = np.hypot(y.xx - mx + 4.6, y.yy - my + 3.0)
    y.put(disc, 'moon', 0, 0)
    y.put(disc & (bite >= 7.9), 'moon', 1, 0)
    y.put(disc & (bite >= 8.7), 'moon', 2, 0)
    y.put(disc & (bite >= 9.8), 'moon', 3, 0)


# the Dipper over the roof, and company that keeps clear of the words
DIPPER = [(64, 31), (75, 28), (84, 31), (93, 34), (95, 41 - 7), (110, 36), (113, 28), (98, 27)]
BIG = {(64, 31), (75, 28), (84, 31), (93, 34), (98, 26), (112, 27), (111, 36), (196, 31), (26, 30)}
STARS = [(x, yy, 2) for x, yy in sorted(BIG)] + [(95, 35, 1)] * 0 + [
    (12, 5, 1), (39, 3, 0), (58, 6, 0), (91, 4, 1), (133, 5, 0), (151, 3, 1), (178, 5, 0), (214, 4, 1), (243, 6, 0),
    (46, 27, 0), (140, 29, 1), (156, 33, 0), (171, 28, 0), (184, 36, 0), (207, 27, 1), (221, 33, 0), (236, 29, 0), (243, 38, 1), (203, 41, 0), (128, 37, 0), (78, 38, 0), (54, 40, 1), (150, 42, 0)]


class Tree:
    """a leafless maple in early May: a pole, limbs that reach up and fork, a haze of twigs"""
    def __init__(self, y, seed):
        self.y, self.R = y, random.Random(seed)

    def limb(self, x, yy, a, n, w, ink, lit=None):
        """n steps from (x, yy) at a from straight up, bending upward; forks as it goes"""
        y, R = self.y, self.R
        step = 0
        while step < n:
            x += math.sin(a)
            yy -= math.cos(a)
            a *= .985
            a += R.uniform(-.045, .045)
            for j in range(max(1, int(round(w)))):
                y.at(int(round(x)) + j, int(round(yy)), 'pole', ink, FULL)
            step += 1
            w = max(1, w - .012 * (w > 1))
            if step > 5 and step < n - 3 and R.random() < .13:
                s = R.choice((-1, 1))
                self.limb(x, yy, a + s * R.uniform(.35, .7), int((n - step) * R.uniform(.45, .8)), 1, ink)

    def grow(self, x, base, top, w, ink, lean=0, forks=5):
        y, R = self.y, self.R
        h = base - top
        xs = []
        for k in range(h):
            f = k / h
            xx = x + lean * f ** 1.6 + .8 * math.sin(f * 5 + x)
            ww = max(1, int(round(w * (1 - .7 * f ** .8))))
            xs.append((xx, base - k, ww))
            for j in range(ww):
                y.at(int(round(xx)) + j, base - k, 'pole', ink, FULL)
        for i in range(forks):
            f = R.uniform(.38, .92)
            xx, yy, ww = xs[int(f * (h - 1))]
            s = (-1) ** i
            self.limb(xx, yy, s * R.uniform(.3, .62), int(h * (1.05 - f) * R.uniform(.5, .8)) + 5, 1, ink)
        return xs


def fir(y, x, top, base, half, lo, seed, warm=None, way=0):
    """a spruce as the title picture has them: a spire, ragged boughs that dip and lift at the
    tip. warm = from this y down, the boughs' ends on the fire's side catch it"""
    c, q = y.c, np.random.default_rng(seed)
    yy = float(top)
    y.put(c.rect(x, top - 4, x, base), 'fir', lo, FULL)
    while yy < base:
        t = (yy - top) / (base - top)
        n = max(1.4, half * t ** .85)
        for s in (-1, 1):
            r = n * q.uniform(.72, 1.12)
            tip = (x + s * r, yy + 1.6 + r * .24)
            y.put(c.poly([(x, yy - 2), tip, (x + s * r * .55, yy + 3 + r * .22), (x, yy + 5.5)]), 'fir', lo, FULL)
            if r > 5:                                               # the back of the bough, a shade up; and its end
                a, b = (x + s * r * .30, yy - 2 + (3.6 + r * .24) * .30), (x + s * r * .8, yy - 2 + (3.6 + r * .24) * .8)
                y.put(c.line(*a, *b), 'fir', lo + 1, FULL)
                if warm and s == way and yy > warm:
                    k = min(1, (yy - warm) / 40)
                    y.put(c.line(x + s * r * (.86 - .3 * k), yy - 2 + (3.6 + r * .24) * (.86 - .3 * k), *tip), 'fir', 3, FULL)
                    if k > .4:
                        y.put(c.line(x + s * r * .84, yy - 2 + (3.6 + r * .24) * .84, *tip), 'fir', 4, FULL)
        yy += 3.4 + 1.6 * t


def woods(y):
    """three depths of them, and the sky coming through"""
    c = y.c
    # far: the ridge, hardly darker than the air in front of it
    x = np.arange(256)
    ridge = 80 - 5 * np.sin(x * .021 + .4) - 2.4 * np.sin(x * .07 + 1) + np.where(x > 200, 4, 0)
    q = np.random.default_rng(3)
    y.put(y.yy > ridge[None, :], 'pole', 4, 0)
    xx = -2.
    while xx < 258:
        w = q.uniform(2.4, 4.6)
        t = ridge[int(np.clip(xx, 0, 255))] - q.uniform(1, 6)
        y.put(c.poly([(xx - w, t + 11), (xx - w * .4, t + 4), (xx, t), (xx + w * .4, t + 4), (xx + w, t + 11)]), 'pole', 4, 0)
        xx += q.uniform(3, 6)
    y.put(y.yy > ridge[None, :] + 14, 'pole', 3, 0)
    # the middle stand: thin poles, their twigs a haze
    for i, (x, top, w, ln) in enumerate(((36, 40, 1, 3), (66, 38, 1, -2), (78, 33, 2, 3), (99, 38, 2, -2), (120, 36, 1, 2), (131, 32, 2, 3), (148, 38, 1, -2), (192, 40, 2, 3), (201, 46, 1, -2))):
        Tree(y, 40 + i).grow(x, 126, top, w, 3, ln, 5)
    # the near ones, black against all that; the fire gets in among them
    for i, (x, top, w, ln) in enumerate(((31, 30, 5, 4), (48, 30, 7, -5), (88, 26, 9, 5), (116, 31, 6, -4), (143, 26, 8, -5), (197, 36, 5, 4))):
        T = Tree(y, 9 + i * 7)
        for tx, ty, ww in T.grow(x, 126, top, w, 0, ln, 7):
            if ty > 50 and ww > 2:                      # the fire finds the bark in flecks, more of them lower down
                side = int(round(tx)) + (ww - 1 if x < 128 else 0)
                if (ty * 7 + x) % 11 < (ty - 44) / 3.2:
                    y.at(side, ty, 'pole', 5, FULL)
    # spruces either side: the frame
    fir(y, 27, 58, 134, 13, 1, 21)
    fir(y, 240, 74, 134, 10, 1, 23)
    fir(y, 250, 30, 134, 17, 0, 5, 78, -1)
    fir(y, 9, 26, 136, 21, 0, 8, 78, 1)


def house(y):
    """the A-frame and its bunkie, by firelight: every board takes the light to its own height"""
    c, R = y.c, random.Random(4)
    S = 129                                             # the ground at its walls
    P, box, ln = c.poly, c.rect, c.line
    climb = 1 / (1 + ((y.xx - CX) / 76.) ** 2 + ((y.yy - 128) / 50.) ** 2)
    put = lambda m, n, l: y.put(m, n, l, FULL)
    flat = lambda m, n, l: y.put(m, n, l, 0)

    def boards(mask, x0, x1, step, gain=0., k=5.6, seed=1):
        """upright cedar: a joint, a lit edge toward the fire, streaks of weather"""
        r = random.Random(seed)
        T = .7 + k * climb ** 1.25 + gain
        lev = np.zeros(mask.shape)
        x = x0
        while x <= x1:
            w = step + r.choice((-1, 0, 0, 1))
            o = r.choice((-.55, -.2, 0, .15, .4, .6))
            lev[:, max(0, x):x + w] = T[:, max(0, x):x + w] + o
            for _ in range(3):                           # weather: long upright streaks
                sx, sy, n = x + 1 + r.randrange(max(1, w - 1)), r.randrange(50, 126), r.randrange(6, 20)
                lev[sy:sy + n, max(0, sx):sx + 1] -= r.choice((.7, .7, 1, -.6))
            j = x if x < CX else x + w - 1
            lev[:, max(0, x):x + 1] = T[:, max(0, x):x + 1] - 1.5                          # the joint
            e = x - 1 if x < CX else x + 1
            if 0 <= e < 256:
                lev[:, e] += .8                          # the edge of the board that looks at the fire
            x += w
        lv = np.clip(np.floor(lev), 0, 7).astype(int)
        y.c.mat[mask] = c.m('cedar')
        y.c.lev[mask] = lv[mask]
        y.z[mask] = FULL

    def beam(m, d=0., n='cedar', k=6.6):
        lv = np.clip(np.floor(1 + k * climb ** 1.1 + d), 0, 7 if n == 'cedar' else 5).astype(int)
        y.c.mat[m] = c.m(n)
        y.c.lev[m] = lv[m]
        y.z[m] = FULL

    # ---- the lean-to, and what's stacked against it
    boards(P([(208, 92), (240, 97), (240, S), (208, S)]), 208, 240, 4, -.9, seed=3)
    put(P([(206, 85), (244, 92), (244, 96), (206, 90)]), 'tile', 1)
    put(ln(206, 85, 244, 92), 'tile', 4)
    beam(ln(208, 91, 243, 97), -.6)
    # ---- the middle, set back
    boards(P([(98, 82), (146, 82), (146, 124), (98, 124)]), 98, 146, 5, .1, seed=5)
    # its white door
    beam(box(103, 91, 114, 124), -2.4)
    pale = lambda m, d: beam_pale(m, d)

    def beam_pale(m, d=0.):
        lv = np.clip(np.floor(3.7 * climb + d), 0, 3).astype(int)
        y.c.mat[m] = c.m('pale')
        y.c.lev[m] = lv[m]
        y.z[m] = FULL
    pale(box(104, 92, 113, 124), 0)
    pale(box(106, 94, 111, 105) & ~box(107, 95, 110, 104), -1)
    pale(box(106, 109, 111, 120) & ~box(107, 110, 110, 119), -1)
    y.at(112, 108, 'cedar', 1, FULL)
    # its window, a lamp on somewhere behind the blind
    window(y, 119, 92, 14, 14, pale, blind=False)
    # ---- the brown roofs
    mid = P([(101, 66), (160, 63), (154, 82), (104, 85), (90, 81)])
    bun = P([(57, 55), (101, 66), (105, 85), (90, 81)])
    for m, sh, l0 in ((mid, 0, 2), (bun, 3, 2)):
        put(m, 'tile', l0)
        for k in range(12):                              # courses, and the odd shingle that's lifted
            yy = 63 + k * 4 + (0 if m is mid else 2)
            for xx in range(50, 162):
                e = yy + (int((xx - 57) * .25) - 8 if m is bun else int((130 - xx) * .05))
                if 0 <= e < 224 and m[e, xx]:
                    y.at(xx, e, 'tile', 1)
                    if (xx + k * 5) % 9 == 0:
                        for d in (1, 2, 3):
                            if m[e - d, xx]:
                                y.at(xx, e - d, 'tile', 1)
                    if (xx * 7 + k * 13) % 41 < 6 and m[e - 1, xx] and (xx + k * 5) % 9:
                        y.at(xx, e - 1, 'tile', 3)
        y.z[m] = FULL
    put(ln(101, 66, 160, 63), 'tile', 4)
    put(ln(57, 55, 101, 66), 'tile', 4)
    # eave of the middle, lit from below
    beam(P([(104, 84), (154, 81), (154, 83), (104, 86)]), .3)
    put(ln(104, 87, 154, 84), 'cedar', 1)
    # ---- the bunkie: its side looks straight at the fire
    put(P([(74, 72), (90, 81), (100, 85), (100, 88), (76, 88)]), 'cedar', 1)
    boards(P([(78, 84), (99, 86), (99, 125), (78, S)]), 78, 99, 4, 1.0, seed=8)
    beam(P([(90, 81), (106, 85), (106, 87), (90, 84)]), .6)
    front = P([(34, 80), (57, 56), (79, 73), (79, S), (34, S)])
    boards(front, 34, 79, 5, .1, seed=12)
    beam(box(35, 83, 78, 84) & front, -1.9)
    beam(box(35, 82, 78, 82) & front, .8)
    beam(box(78, 84, 78, S), 1.2)
    # the downspout goes down the corner with a kick at the foot
    for a, b in (((88, 84), (81, 88)), ((80, 88), (80, 122)), ((80, 122), (75, 127))):
        put(ln(*a, *b), 'cedar', 0)
        put(ln(a[0] + 1, a[1], b[0] + 1, b[1]), 'cedar', 1)
    put(ln(82, 90, 82, 121), 'cedar', 3)
    window(y, 52, 89, 14, 19, pale, blind=True)
    # its roof edge: fascia, then the dark under it
    for dx, dy in ((-29, 31), (33, 26)):
        rake = lambda o, w: P([(57, 55 + o), (57 + dx, 55 + dy + o), (57 + dx, 55 + dy + o + w - 1), (57, 55 + o + w - 1)])
        put(rake(4, 3), 'cedar', 1)
        beam(rake(1, 3), -.4)
        beam(rake(3, 1), .8)
        put(rake(0, 1), 'tile', 4)
    # ---- the A-frame
    roof = P([(170, 46), (174, 47), (197, 69), (219, 104), (233, S), (222, S)])
    put(roof, 'tile', 2)
    for k in range(20):                                  # courses run back from the rake; the moon has the far edge
        t = k / 20.
        x0, y0 = 171 + 51 * t, 47 + 82 * t
        x1, y1 = np.interp(t, (0, .28, .7, 1), (174, 197, 219, 233)), np.interp(t, (0, .28, .7, 1), (47, 69, 104, S))
        m = ln(x0, y0, x1, y1) & roof
        put(m, 'tile', 1)
        for u in ((.3, .75) if k % 2 else (.12, .5, .9)):
            xx, yy = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
            put(ln(xx, yy - 1, xx - 1, yy - 3) & roof, 'tile', 1)
    for a, b in (((174, 47), (197, 69)), ((197, 69), (219, 104)), ((219, 104), (233, S))):
        put(ln(*a, *b), 'tile', 5)                       # the far edge has the moon on it
    wall = P([(170, 52), (216, 126), (140, 126), (140, 84), (154, 84)])
    boards(wall, 140, 218, 5, -.1, seed=21)
    # under the peak it's dark; the overhang's own boards run with the rake, and glow
    put(P([(170, 50), (150, 91), (155, 91), (172, 57)]) & wall, 'cedar', 1)
    put(P([(170, 50), (222, S + 2), (212, S + 2), (168, 58)]), 'cedar', 1)
    beam(P([(169, 47), (150, 86), (154, 86), (171, 51)]), -.2)
    beam(P([(169, 47), (150, 86), (151, 86), (170, 48)]), .9)
    beam(P([(171, 51), (154, 85), (153, 85), (170, 51)]), .8)
    beam(P([(171, 50), (221, S), (218, S), (169, 51)]), .5)
    beam(P([(170, 52), (218, S), (217, S), (169, 52)]), 1.5)
    put(P([(171, 46), (223, S), (221, S), (170, 48)]), 'tile', 4)
    put(ln(172, 47, 223, S - 1), 'tile', 5)
    put(box(168, 45, 172, 47), 'tile', 4)
    # the beam across, the sign, the loft window and its little lamp
    beam(P([(156, 79), (190, 80), (190, 82), (156, 81)]), 1.0)
    beam(ln(156, 82, 191, 83), -2.2)
    window(y, 167, 64, 14, 13, pale, blind=None)
    flat(box(170, 60, 177, 60), 'cedar', 1)
    y.stamp(['.3443.', '445544'], 171, 61, {str(i): ('lamp', i, 0) for i in range(6)})
    y.stamp(['..5555555555555..', '.555555555555555.', '5551515515155155 '.strip().ljust(17, '5'), '.555155155115555.', '..5555555555555..'], 166, 84,
            {'5': ('pale', 2, FULL), '1': ('pale', 0, FULL)})
    # the door, tall and white, and a narrow window either side
    beam(box(168, 90, 183, 125), -2.6)
    put(box(170, 92, 181, 125), 'pale', 2)
    put(box(170, 92, 171, 125) | box(170, 121, 181, 125), 'pale', 3)
    for yy0, yy1 in ((94, 106), (109, 119)):
        put(box(173, yy0, 179, yy1) & ~box(174, yy0 + 1, 178, yy1 - 1), 'pale', 1)
    y.at(180, 109, 'cedar', 0, FULL)
    window(y, 156, 93, 8, 15, pale, blind=False, thin=True)
    window(y, 189, 93, 9, 12, pale, blind=False, thin=True)
    # ---- the deck: shadows of the rail first, thrown up and out along the wall
    for q in list(range(113, 150, 4)) + list(range(189, 214, 4)):
        x1 = CX + (q - CX) * 1.10 + (1 if q > CX else -1)
        m = P([(x1, 124), (x1 + 1, 124), (x1 + (q - CX) * .06 + 1, 106), (x1 + (q - CX) * .06, 106)]) & np.isin(c.mat, [c.m('cedar'), c.m('pale')])
        c.lev[m] = np.maximum(0, c.lev[m] - 2)
    beam(P([(78, 123), (216, 123), (216, 124), (78, 124)]), .3)
    put(P([(78, 125), (216, 125), (216, S + 3), (78, S + 3)]), 'cedar', 0)
    beam(ln(78, 125, 216, 125), -2.6)
    for q in (80, 96, 112, 128, 142, 190, 206):
        beam(box(q, 126, q + 1, S + 2), -1.2)

    def rail(x0, x1):
        for q in range(x0 + 1, x1, 4):
            beam(box(q, 106, q, 121), .9)
            put(box(q + (1 if q > CX else -1), 107, q + (1 if q > CX else -1), 121), 'cedar', 1)
        beam(box(x0, 104, x1, 104), 1.9)
        beam(box(x0, 105, x1, 105), -.4)
        beam(box(x0, 121, x1, 121), .6)
        for q in (x0, x1):
            beam(box(q, 102, q + 1, 124), .9)
            beam(box(q + (1 if q > CX else 0), 103, q + (1 if q > CX else 0), 124), -.8)
    rail(112, 150)
    rail(187, 213)
    for k in range(4):                                   # the steps, and their two slanting rails
        beam(P([(151 - k * 1.5, 124 + k * 2.4), (184, 124 + k * 2.4), (184, 125 + k * 2.4), (151 - k * 1.5, 125 + k * 2.4)]), 1.2 + k * .2)
        put(P([(151 - k * 1.5, 125.6 + k * 2.4), (184, 125.6 + k * 2.4), (184, 126.6 + k * 2.4), (151 - k * 1.5, 126.6 + k * 2.4)]), 'cedar', 1)
    for xa, xb in ((150, 143), (187, 184)):
        for o, d in ((0, 1.9), (1, .8), (2, -.9)):
            beam(ln(xa, 104 + o, xb, 117 + o), d)
        beam(box(xb - 1, 115, xb + 1, S + 3), 1.2)
        beam(box(xb + 1, 116, xb + 1, S + 3), -.8)
        put(box(xb - 1, 114, xb + 1, 114), 'cedar', 6)
    # ---- the stovepipe, a collar and a cap, moon down its right
    put(box(207, 55, 210, 90), 'pipe', 1)
    put(box(207, 55, 207, 90), 'pipe', 0)
    put(box(209, 55, 209, 90), 'pipe', 2)
    put(box(210, 55, 210, 90), 'pipe', 3)
    put(box(205, 52, 212, 54), 'pipe', 1)
    put(box(205, 52, 212, 52), 'pipe', 3)
    put(box(206, 54, 211, 54), 'pipe', 0)
    put(box(207, 72, 210, 72), 'pipe', 0)
    put(box(206, 87, 211, 90), 'pipe', 1)
    put(box(206, 87, 211, 87), 'pipe', 2)
    # poles and paddles somebody leaned there in 1998
    for a, b, d in (((214, 97), (224, S), 1.2), ((219, 95), (232, S), .4), ((226, 99), (221, S), .8)):
        beam(ln(*a, *b), d)
        put(ln(a[0] + 1, a[1], b[0] + 1, b[1]), 'cedar', 0)
    # what grows along the wall
    q = np.random.default_rng(2)
    for x in list(range(30, 78, 3)) + list(range(214, 244, 3)):
        h = int(q.integers(2, 6))
        for k in range(h):
            y.at(x + (k > 2), S + 1 - k, 'fir', 3 if k > h - 2 else 1, FULL)
            y.at(x + 1, S + 1 - k // 2, 'fir', 1, FULL)


def window(y, x, yy, w, h, pale, blind, thin=False):
    """a white frame, amber behind it. blind: True slats, None four panes, False a sash"""
    b = y.c.rect
    pale(b(x, yy, x + w - 1, yy + h - 1), .3 if not thin else -.9)
    g = b(x + 1 + (not thin), yy + 1 + (not thin), x + w - 2 - (not thin), yy + h - 2 - (not thin))
    y.put(g, 'lamp', 3, 0)
    y.put(g & (y.yy - yy > h * .62), 'lamp', 2, 0)
    y.put(g & (y.xx - x + (y.yy - yy) < w * .8), 'lamp', 4, 0)
    if blind:
        for k in range(yy + 3, yy + h - 2, 2):
            y.put(g & b(0, k, 255, k), 'lamp', 2, 0)
        y.put(g & b(0, yy + h - 4, 255, yy + h), 'lamp', 1, 0)
    if blind is None:
        y.put(g & b(x + w // 2 - 1, 0, x + w // 2, 223), 'pale', 0, 0)
    if not thin:
        pale(b(x, yy + h // 2, x + w - 1, yy + h // 2), .3)
        y.put(b(x - 1, yy + h, x + w, yy + h), 'cedar', 1, FULL)


BULBS = ('b_am', 'b_rd', 'b_gn', 'b_am', 'b_bl')


def party_lights(y):
    """bulbs on a wire from the big spruce to the bunkie's peak, across to the A-frame, and off
    into the trees; each lights a little of what's round it"""
    spans = [((14, 62), (57, 53), 7), ((57, 53), (161, 64), 13), ((171, 45), (207, 58), 4), ((211, 63), (246, 90), 8)]
    n = 0
    for (x0, y0), (x1, y1), sag in spans:
        L = max(abs(x1 - x0), abs(y1 - y0))
        at = lambda t: (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + sag * 4 * t * (1 - t))
        for i in range(L + 1):
            a, b = at(i / L)
            y.at(int(round(a)), int(round(b)), 'pole', 0, FULL)
        m = max(2, int(round(L / 11.)))
        for i in range(m):
            a, b = at((i + .5) / m)
            a, b = int(round(a)), int(round(b))
            k = BULBS[n % len(BULBS)]
            y.stamp(['.00.', '0110', '0110', '.00.'], a - 2, b, {'0': (k, 0, 0), '1': (k, 1, 0)})
            y.at(a - 1, b, 'pole', 0, FULL)
            y.at(a - 1, b + 1, 'star', 2, 0)
            n += 1


PIT = 34                           # the steel ring's radius; the paving goes out to 52
SQ = .43                           # how flat a circle lies


class Yard:
    """the A-frame's canvas with my materials and a firelight zone per pixel"""

    def __init__(self):
        self.P = {**NIGHT, **MORE}
        self.c = Canvas(256, 224, self.P)
        self.z = np.zeros((224, 256), np.int8)
        self.yy, self.xx = np.mgrid[0:224, 0:256]

    def el(self, r, dy=0, dx=0, sq=SQ):
        return ((self.xx - CX - dx) / r) ** 2 + ((self.yy - CY - dy) / (r * sq)) ** 2 < 1

    def put(self, mask, name, lev, z=None):
        self.c.fill(mask, name, lev)
        if z is not None:
            self.z[mask] = z

    def at(self, x, y, name, lev, z=None):
        self.c.dot(x, y, name, lev)
        if z is not None and 0 <= x < 256 and 0 <= y < 224:
            self.z[int(y), int(x)] = z

    def stamp(self, rows, x, y, key, z=None, flip=False):
        """rows of characters; key: char -> (material, level) or (material, level, zone)"""
        for j, r in enumerate(rows):
            for i, ch in enumerate(r[::-1] if flip else r):
                if ch in key:
                    k = key[ch]
                    self.at(x + i, y + j, k[0], k[1], k[2] if len(k) > 2 else z)

    def colours(self):
        """-> ambient, firelight: float 224x256x3"""
        n = 8
        mat, lev = self.c.mat.copy(), np.clip(self.c.lev, 0, n - 1)
        for (a, i), (b, j) in SAME.items():
            m = (mat == self.c.m(a)) & (lev == i)
            self.c.mat[m], self.c.lev[m], self.z[m] = self.c.m(b), j, FULL
        for k, zs in ZONE.items():
            for i, z in enumerate(zs):
                self.z[(self.c.mat == self.c.m(k)) & (self.c.lev == i)] = z
        am = np.zeros((len(self.c.names), n, 3))
        fi = np.zeros((len(self.c.names), n, 3))
        for i, k in enumerate(self.c.names):
            r = [hexrgb(q) for q in self.P[k]]
            am[i] = [r[min(j, len(r) - 1)] for j in range(n)]
            if k in LIT:
                r = [hexrgb(q) for q in LIT[k]]
                fi[i] = [r[min(j, len(r) - 1)] for j in range(n)]
        lev = np.clip(self.c.lev, 0, n - 1)
        g = np.array(GAIN)[np.clip(self.z, 0, 5)][..., None]
        return am[self.c.mat, lev], fi[self.c.mat, lev] * g


def dashes(R, w, lo=5, hi=26):
    """a row's worth of offsets in -1..1, constant over long runs"""
    o, x = np.zeros(w), 0
    while x < w:
        n = R.randrange(lo, hi)
        o[x:x + n] = R.choice([-1, -.5, 0, 0, .5, 1]) * R.uniform(.5, 1)
        x += n
    return o


STONE = [['.33.', '3221', '.10.'], ['33.', '221', '.10'], ['33', '10'], ['.33', '321', '10.'], ['32', '.0']]


def paint_scene():
    """-> (ambient, firelight): float 224x256x3"""
    y = Yard()
    c, R = y.c, random.Random(8)
    M = c.m
    night(y)
    woods(y)
    house(y)
    # ---- the yard: one flat field, its light in broken rings
    top = 131 + np.round(.9 * np.sin(np.arange(256) / 13.) + .8 * np.sin(np.arange(256) / 5.3 + 1)).astype(int)
    yard = y.yy >= top[None, :]
    y.put(yard, 'yard', 2, 0)
    d = np.hypot(y.xx - CX, (y.yy - CY) / SQ)
    for yy in range(128, 224):
        o = dashes(R, 256)
        for z, r in ((1, 138), (2, 104), (3, 74)):
            y.z[yy] = np.where(yard[yy] & (d[yy] + o * 7 < r), z, y.z[yy])
    # long scuffs, lying along the rings
    for k in range(46):
        a, r = R.uniform(0, 6.283), R.uniform(62, 150)
        ex, ey = CX + r * math.cos(a), CY + r * SQ * math.sin(a)
        ln, v = R.randrange(6, 20), R.choice([1, 3, 3])
        for q, f in enumerate((.6, 1, .5)):
            m = c.rect(int(ex - ln * f / 2), int(ey) + q, int(ex + ln * f / 2), int(ey) + q) & (c.mat == M('yard')) & (c.lev == 2)
            c.lev[m] = v
    # stones, each lit from the fire's side and dark behind
    for px_, py in spread(R, lambda a, b: b > 135, (2, 135, 252, 220), 12, 2600):
        ix, iy = int(px_), int(py)
        if math.hypot(ix - CX, (iy - CY) / SQ) < 60:
            continue
        s = R.choice(STONE)
        s = s if iy > CY - 6 else s[::-1]
        y.stamp(s, ix, iy, {'3': ('yard', 4), '2': ('yard', 3), '1': ('yard', 2), '0': ('yard', 0)}, flip=ix < CX)
    party_lights(y)
    # ---- what stands in the yard
    for x0, y0, face, col in EMPTY:
        small_chair(y, x0, y0, face, col)
    fire_ring(y, R)
    for x0, y0, face, col in SEATS:
        chair(y, x0, y0, face, col, far=col != 'teal')
    woodpile(y, 208, 214)
    cooler(y, 48, 204)
    mallow_bag(y, 190, 213)
    corners(y, R)
    global CALM
    CALM = calm = np.isin(c.mat, [M('yard'), M('stone')])
    w = np.where(calm, 4, 1)
    w[np.hypot(y.xx - CX, (y.yy - CY) / SQ) < 54] *= 3        # one ring, one set of greys
    w[(c.mat == M('coal')) | (np.hypot(y.xx - CX, (y.yy - CY) / SQ) < 26)] = 30
    w[np.isin(c.mat, [M(k) for k in ('tile', 'lamp', 'pale')])] = 5
    w[(c.mat == M('grass')) & (c.lev > 3)] = 16
    w[np.isin(c.mat, [M(k) for k in BULBS])] = 40
    w[np.isin(c.mat, [M('air'), M('moon'), M('star')])] = 6                       # a big flat field: a navy that's off by one shows
    return y.colours() + (w,)


def small_chair(y, x, by, face, col, k=.55):
    """the same chair up by the deck, for the two that nobody's in: fan, three slots, arm, legs"""
    cast(y, x, by, 9, 1.2)
    c = y.c
    P = lambda pts: c.poly([(x + face * a * k, by - b * k) for a, b in pts])
    L = lambda a, b, d, e: c.line(x + face * a * k, by - b * k, x + face * d * k, by - e * k)
    grow = lambda m: m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)

    def part(m, lv):
        y.put(grow(m), col, 0, 1)
        y.put(m, col, lv, 2)
    part(P([(11, 3), (13, 3), (13, 18), (11, 18)]), 1)
    part(P([(-5, 21), (16, 20), (16, 18), (-4, 18)]), 3)
    part(P([(-13, 0), (-10, 0), (-4, 8), (-8, 8)]), 1)
    fan = P([(-10, 5), (-25, 31), (-23, 38), (-18, 42), (-12, 43), (-6, 41), (-2.6, 35), (4, 6)])
    part(fan, 2)
    for a, b, d, e in ((-9, 14, -19, 35), (-6, 14, -13.6, 37), (-2, 14, -8, 36)):
        y.put(L(a, b, d, e) & fan, col, 0, 1)
        y.put(L(a + 2, b, d + 2, e) & fan, col, 3, 2)
    y.put(fan & ~np.roll(fan, 1, 0), col, 4, 2)
    y.put(fan & np.roll(~fan, -face, 1), col, 4, 2)
    y.put(fan & np.roll(~fan, face, 1), col, 1, 2)
    part(P([(-9, 5), (13, 11), (15, 10), (15, 6), (-7, 2)]), 2)
    part(P([(12, 0), (15, 0), (15, 12), (12, 12)]), 3)
    part(P([(-15, 15), (17, 15), (17, 12), (-14, 12)]), 3)
    y.put(L(-15, 15, 17, 15), col, 4, 2)


def cast(y, x, by, half, ln):
    """a shadow on the ground, thrown straight away from the fire"""
    dx, dy = x - CX, (by - CY) / SQ
    n = math.hypot(dx, dy) or 1
    dx, dy = dx / n, dy / n * SQ
    L = half * 2.2 * ln
    px_, py = -dy / SQ, dx * SQ
    pts = [(x + px_ * half, by + py * half), (x - px_ * half, by - py * half),
           (x - px_ * half * 1.15 + dx * L, by - py * half * 1.15 + dy * L), (x + px_ * half * 1.15 + dx * L, by + py * half * 1.15 + dy * L)]
    m = y.c.poly(pts) | (((y.xx - x - dx * L) / (half * 1.15)) ** 2 + ((y.yy - by - dy * L) / (half * .5)) ** 2 < 1)
    m |= ((y.xx - x) / half) ** 2 + ((y.yy - by) / (half * .4)) ** 2 < 1
    m &= np.isin(y.c.mat, [y.c.m('yard'), y.c.m('grass')])
    y.z[m] = np.maximum(0, y.z[m] - 2)
    y.c.lev[m] = np.maximum(0, y.c.lev[m] - 1)


def chair(y, x, by, face, col, far=True):
    """an Adirondack three-quarters on, feet on by, facing `face` (+1 right): a fan of five
    round-topped slats raked back, a seat that slopes into it, a wide arm either side. The
    near arm goes on again over whoever's sitting there (seat_arm)."""
    cast(y, x, by - 1, 16, 1.1)
    c = y.c
    P = lambda pts: c.poly([(x + face * a, by - b) for a, b in pts])
    D = lambda a, b, r: np.hypot(y.xx - (x + face * a), y.yy - (by - b)) < r
    z = 3 if math.hypot(x - CX, (by - CY) / SQ) < 105 else 2
    grow = lambda m: m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)

    def part(m, lv, zz=None):
        y.put(grow(m), col, 0, 1)
        y.put(m, col, lv, z if zz is None else zz)
    # the far side: its post, its arm
    if far:                                 # (the guitarist's is behind the neck, where it only muddled the hand)
        part(P([(11, 4), (13, 4), (13, 18), (11, 18)]), 1, z - 1)
        part(P([(-5, 21), (16, 21), (18, 19), (-4, 19)]), 3)
        y.put(P([(-5, 21.4), (16, 21.4), (16, 20.6), (-5, 20.6)]), col, 4, z)
    # back legs, then the back: one moulded fan with an arched top, slots cut down it
    part(P([(-13, 0), (-10, 0), (-4, 8), (-8, 8)]), 1, z - 1)
    arch = [(-25.4, 31), (-24.4, 35.4), (-22, 39), (-18.6, 41.8), (-14.6, 43.3), (-10.6, 43.2), (-7, 41.6), (-4.2, 38.8), (-2.6, 35)]
    lo_, hi_ = (-10, 5), (4, 6)
    m = P([lo_] + arch + [hi_])
    y.put(grow(m), col, 0, 1)
    y.put(m, col, 2, z)
    up = lambda u, v: (lo_[0] + (hi_[0] - lo_[0]) * u + (np.interp(u * 8, range(9), [q[0] for q in arch]) - lo_[0] - (hi_[0] - lo_[0]) * u) * v,
                       lo_[1] + (hi_[1] - lo_[1]) * u + (np.interp(u * 8, range(9), [q[1] for q in arch]) - lo_[1] - (hi_[1] - lo_[1]) * u) * v)
    pt = lambda u, v: (x + face * up(u, v)[0], by - up(u, v)[1])
    for i in range(1, 6):
        u, top = i / 6., (.80, .85, .88, .88, .85)[i - 1]
        s_, e_ = c.line(*pt(u, .1), *pt(u, top)), c.line(*pt(u - .055, .1), *pt(u - .055, top - .01))
        y.put(e_ & m, col, 3 if i < 4 else 4, z)                      # the edge the fire sees, and the slot
        y.put(s_ & m, col, 0, 1)
    in_ = m & ~(np.roll(m, 1, 0) & np.roll(m, 2, 0))
    y.put(in_, col, 3, z)                                            # the arch's own rim
    y.put(m & ~np.roll(m, 1, 0) & (y.yy < by - 36), col, 4, z)
    y.put(m & np.roll(~m, -face, 1), col, 4, z)
    y.put(m & np.roll(~m, face, 1), col, 1, z - 1)
    y.put(m & P([(-20, 22.6), (2, 19.6), (2, 18.2), (-20, 21.2)]), col, 1, z)      # the batten across it
    y.put(m & P([(-20, 23.6), (2, 20.6), (2, 19.6), (-20, 22.6)]), col, 3, z)
    # the seat: slats across, sloping up to the knees
    part(P([(-9, 6), (13, 11), (15, 10), (15, 6), (-7, 3)]), 2)
    for k in range(4):
        y.put(P([(-5 + k * 5, 7 + k * 1.1), (-4 + k * 5, 7.2 + k * 1.1), (-2.6 + k * 5, 4.4 + k * .9), (-3.6 + k * 5, 4.2 + k * .9)]), col, 1, z)
    y.put(P([(12.4, 11), (15.4, 10), (15.4, 6), (12.4, 6)]), col, 3, z)
    # the near side: post, arm
    part(P([(12, 0), (15, 0), (15, 11), (12, 11)]), 3)
    y.put(P([(14.2, 0), (15, 0), (15, 11), (14.2, 11)]), col, 4, z)
    part(P([(-15, 14), (15, 14), (18, 12.6), (18, 11), (-14, 11)]), 3)
    y.put(P([(-15, 14.4), (16, 14.4), (16, 13.4), (-15, 13.4)]), col, 4, z)


CHAIR_LIT, CHAIR, CHAIR_TOP = 16, 17, 18                    # (what a friend's picture has besides a Person's fifteen)


def seat_arm(a, keep):
    """the chair's near arm, over the lap of whoever sits in it"""
    for yy, x0, x1, c in ((33, 2, 31, 1), (34, 1, 31, CHAIR_TOP), (35, 1, 32, CHAIR), (36, 2, 32, CHAIR), (37, 2, 32, 1)):
        for x in range(x0, x1):
            if a[yy, x] not in (12, 13, 10) and not keep[yy, x] and not (yy in (33, 37) and a[yy, x] == 0):
                a[yy, x] = c
    a[34, 25:31] = np.where(np.isin(a[34, 25:31], (12, 13)) | keep[34, 25:31], a[34, 25:31], CHAIR_LIT)


EMPTY = [(82, 133, 1, 'red'), (186, 133, -1, 'teal')]
SEATS = [(39, 137, 1, 'teal'), (217, 137, -1, 'red'), (27, 190, 1, 'red')]
LUMPS = [['.111.', '12221', '34443', '.333.'], ['.11.', '1221', '3443', '.33.'], ['.11', '122', '344', '33.'], ['11.', '221', '443', '.33']]


def fire_ring(y, R):
    """the real thing, only more so: a steel ring in a circle of pale paving wedges"""
    c = y.c
    y.put(y.el(54, 4), 'yard', 0, 1)
    y.put(y.el(52.5, 3), 'stone', 1, 2)
    ang = np.arctan2((y.yy - CY) / SQ, y.xx - CX)
    r = np.hypot(y.xx - CX, (y.yy - CY) / SQ)
    n = 15
    sec = ((ang + math.pi) / (2 * math.pi) * n + .3) % n
    pave = y.el(51.5)
    for i in range(n):
        m = pave & (np.floor(sec) == i)
        v = 3 + [0, 1, 0, 0, 0, 1, 0, 1, 0, 0, 0, 1, 0, 0, 1][i]
        y.put(m, 'stone', v, 2)
        y.put(m & (r < 45), 'stone', v, 3)
        y.put(m & (r < 39.5), 'stone', min(5, v + 1), 3)
        f = sec - i
        edge = np.minimum(f, 1 - f) * 2 * math.pi / n * r
        y.put(m & (edge < .75), 'stone', 0, 2)                                 # joints
        for _ in range(2):                                                      # chips
            t, q = (i + R.uniform(.25, .75) - .3) / n * 2 * math.pi - math.pi, R.uniform(40, 48)
            y.stamp(R.choice([['aa.', '.b.'], ['.aa', 'bb.'], ['a.', 'ab'], ['bbb', '.a.']]), int(CX + q * math.cos(t)), int(CY + q * SQ * math.sin(t)),
                    {'a': ('stone', v - 1), 'b': ('stone', v + 1)})
    # the drum: a rim, its far wall burning bright inside
    y.put(y.el(PIT + 1.6, 1), 'steel', 0, 0)
    y.put(y.el(PIT + .6, -3), 'steel', 2, 3)
    y.put(y.el(PIT - .8, -3), 'steel', 1, 4)
    inner = y.el(PIT - 2, -2)
    y.put(inner, 'steel', 2, 4)
    y.put(inner & (y.yy > CY - 13), 'steel', 3, 3)
    bed = inner & (y.el(PIT - 3, 1.5) | (y.el(PIT - 3) & (y.yy > CY - 8)))
    y.put(bed, 'coal', 1, 3)
    # coals: lumps with a crust on top and a glowing crack below, hotter toward the middle
    for px_, py in sorted(spread(R, lambda a, b: ((a - CX) / 29) ** 2 + ((b - CY) / 11.5) ** 2 < 1, (96, 146, 160, 172), 4.6, 4000), key=lambda q: q[1]):
        hot = 1 - math.hypot((px_ - CX) / 30, (py - CY) / 12)
        for j, rr in enumerate(R.choice(LUMPS)):
            for i, ch in enumerate(rr):
                ex, ey = int(px_) + i - 2, int(py) + j - 2
                if ch != '.' and bed[ey, ex]:
                    v = int(ch)
                    y.at(ex, ey, 'coal', max(0, v - 1 + (hot > .3 and v > 2) + (hot > .55 and v > 2)), 4)
    # the logs, burnt through: the fire's sprites leap in front of them, and when it's out
    # they lie there with a glow in the cracks
    for x0, y0, x1, y1, end in ((12, 37, 36, 36, 0), (41, 44, 17, 41, 1), (7, 43, 33, 39, 1)):
        x0, y0, x1, y1 = x0 + CX - 24, y0 + CY - 42, x1 + CX - 24, y1 + CY - 42
        way, n = (1 if x1 > x0 else -1), abs(x1 - x0)
        for o, k in ((-4, None), (-3, ('coal', 0, 1)), (-2, ('stone', 4, 1)), (-1, ('stone', 3, 1)), (0, ('stone', 3, 1)), (1, ('stone', 2, 1)), (2, ('stone', 1, 1)), (3, ('coal', 0, 1))):
            q = (abs(o) + 1) // 2 if o > -4 else 1
            for i in range(q, n - q + 1):
                x, yy = x0 + i * way, int(round(y0 + (y1 - y0) * i / n)) + o
                if k is None:                                                       # dark round it, so it stands off the coals
                    y.at(x, yy, 'coal', 0, 2)
                elif o == -2 and i % 9 in (2, 3, 4):                                # ash, flaking off
                    y.at(x, yy, 'stone', 5, 1)
                elif o == 2 and i % 8 < 5:                                          # still red underneath
                    y.at(x, yy, 'coal', 4, 3)
                else:
                    y.at(x, yy, *k)
        for i in range(6, n - 3, 8):                                                # cracks across the grain
            x, yy = x0 + i * way, int(round(y0 + (y1 - y0) * i / n))
            for dx, dy, k in ((0, -1, ('coal', 0, 1)), (0, 0, ('coal', 5, 4)), (way, 1, ('coal', 4, 4))):
                y.at(x + dx, yy + dy, *k)
        if end:                                                                     # the sawn end
            y.stamp(['.000.', '04440', '04340', '03530', '04340', '04440', '.000.'], x0 - 2, y0 - 3,
                    {'0': ('coal', 0, 1), '3': ('stone', 2, 1), '4': ('stone', 4, 1), '5': ('coal', 5, 4)})
    # the drum's near lip stands in front of it all
    for dx in range(-PIT, PIT + 1):
        e = max(0., 1 - (dx / (PIT + .6)) ** 2) ** .5
        y1 = int(round(CY - 3 + (PIT + .6) * SQ * e))
        h = 1 + int(round(4 * min(1, e + .15)))
        for k in range(h):
            v = (3 if abs(dx) > PIT * .8 else 4) if k == 0 else 1 if k < h - 1 else 0
            y.at(CX + dx, y1 + k, 'steel', v, 3 if k == 0 else 1)


# firewood, end-on: 0 the line round it, 1 bark, 3 bark with the fire on it, 5 and 4 the sawn face, 3 its rings, 2 the heart and the cracks
ROUND = [['...00000...', '.003333100.', '.035555410.', '03553335410', '03535553410', '03535253410', '03535543410', '01553334410', '.014544410.', '.001111100.', '...00000...'],
         ['...00000...', '.003333100.', '.035555410.', '03553355410', '03535553410', '03535253410', '03535543410', '01553334410', '.014544210.', '.001111100.', '...00000...'],
         ['...00000...', '.003333100.', '.035555410.', '03553335410', '03535553410', '03525253410', '01235543410', '01553344410', '.014544410.', '.001111100.', '...00000...']]
HALF = ['....0000000...', '..0033333110..', '.033555554110.', '.035533335410.', '03553555354310', '03535525535410', '00000000000000']


def woodpile(y, x, by):
    """split and stacked under the trees: x, by = its bottom left corner"""
    y.put(((y.xx - x - 19) / 27.) ** 2 + ((y.yy - by) / 4.6) ** 2 < 1, 'yard', 0, 0)
    key = {str(i): ('wood' if i else 'yard', i, z) for i, z in ((0, 0), (1, 1), (2, 1), (3, 2), (4, 2), (5, 2))}
    dull = dict(key, **{'5': key['4'], '3': ('wood', 2, 1)})    # (round the corner from the fire)
    for rows, dx, dy, k in ((HALF, 30, 6, dull), (HALF, 28, 12, dull), (ROUND[0], 0, 10, key), (ROUND[1], 10, 10, key), (ROUND[2], 20, 10, key),
                            (HALF, 25, 18, dull), (ROUND[1], 5, 19, key), (ROUND[0], 15, 19, key), (HALF, 18, 25, key), (ROUND[2], 9, 28, key)):
        y.stamp(rows, x + dx, by - dy, k)


def cooler(y, x, by):
    """the red one with the white lid that's older than some of the friendships; a can on top"""
    c = y.c
    r = lambda x0, y0, x1, y1: c.rect(x + x0, by + y0, x + x1, by + y1)
    cast(y, x + 10, by + 9, 11, .8)
    y.put(r(-1, -5, 21, 11) & ~r(-1, -5, -1, -5) & ~r(21, -5, 21, -5), 'red', 0, 0)
    y.put(r(0, 0, 20, 10), 'red', 2, 2)                               # the tub: dark at the left, the fire on its right
    y.put(r(0, 0, 4, 10), 'red', 1, 1)
    y.put(r(16, 0, 20, 10), 'red', 3, 2)
    y.put(r(20, 1, 20, 9), 'red', 4, 2)
    y.put(r(0, 10, 20, 10), 'red', 1, 1)
    y.put(r(0, -4, 20, -1), 'pale', 2, FULL)                          # the lid
    y.put(r(0, -4, 6, -1), 'pale', 1, FULL)
    y.put(r(1, -4, 20, -4), 'pale', 3, FULL)
    y.put(r(0, 0, 20, 0), 'red', 0, 1)
    y.put(r(5, -2, 15, -2), 'pale', 1, FULL)
    y.put(r(0, 4, 20, 5), 'pale', 1, FULL)                            # a stripe round it
    y.put(r(8, 4, 19, 5), 'pale', 2, FULL)
    y.put(r(3, -13, 8, -5), 'red', 0, 0)                              # the can
    y.put(r(4, -12, 7, -5), 'pale', 2, FULL)
    y.put(r(4, -12, 4, -5), 'pale', 1, FULL)
    y.put(r(4, -12, 7, -12), 'pale', 3, FULL)
    y.put(r(4, -10, 7, -7), 'red', 2, 2)
    y.put(r(7, -10, 7, -7), 'red', 4, 2)


MALLOWS = ['...000..000...', '..0ww300ww30..', '..0w3320w330..', '.032323232320.', '.033333333320.', '.0333333333220', '0rrrrrrrrrrRR0', '0rrrwwwwwrrRR0', '0rrwwwwwssrRR0', '0rrwwwwwssrRR0', '0rrrsssssrrRR0',
           '0rrrrrrrrrrRR0', '03333333333220', '.033333333220.', '..0000000000..']
MALLOW = ['.0000.', '0www30', '0ww320', '022210', '.0000.']


def mallow_bag(y, x, by):
    """the bag of marshmallows, two that got away, and somebody's stick with one still on it"""
    c = y.c
    key = {'0': ('yard', 0, 0), '1': ('pale', 1, FULL), '2': ('pale', 2, FULL), '3': ('pale', 3, FULL), 'w': ('white', 3, 2), 's': ('pale', 2, FULL), 'r': ('red', 2, 2), 'R': ('red', 1, 1)}
    y.put(((y.xx - x - 5) / 12.) ** 2 + ((y.yy - by - 1) / 3.4) ** 2 < 1, 'yard', 0, 0)
    y.stamp(MALLOWS, x, by - 14, key)
    for k in range(17):                                         # the stick
        sx, sy = x - 25 + k, by + 3 - k // 4
        y.at(sx, sy + 1, 'yard', 0, 0)
        y.at(sx, sy, 'wood', 3 if k % 5 else 2, 1)
    for dx, dy in ((-9, -4), (-30, 1), (-14, 3)):
        y.put(c.rect(x + dx + 1, by + dy + 5, x + dx + 7, by + dy + 5), 'yard', 0, 0)
        y.stamp(MALLOW, x + dx, by + dy, key)


def corners(y, R):
    """dark grass at the bottom corners, its tips catching the fire"""
    for x in list(range(-3, 36, 4)) + list(range(224, 258, 4)):
        edge = x + 3 if x < 128 else 255 - x
        h = int(13 - edge * .22 + R.randrange(-2, 4))
        for b in range(3):
            bx, lean = x + b * 2 + R.randrange(-1, 2), R.uniform(-.5, .5)
            top = h - b * 2
            for k in range(top):
                xx, tip = int(bx + lean * (k / 3.) ** 1.3), k > top - 4
                if 128 < xx < 249:                        # (nothing in front of the woodpile)
                    continue
                y.at(xx, 223 - k, 'grass', 4 if tip else 2 if k > 4 else 1, 2 if tip else 0)
                if k < top * .6:
                    y.at(xx + 1, 223 - k, 'grass', 0, 0)


WT6 = np.array([.55, .8, .4, .55, .8, .4])


def exact_km(u, wt, k, old=None, it=8):
    """k of the colours u (6-D: by night, by the fire), accents weighted up"""
    if len(u) <= k:
        return np.vstack([u] + [u[:1]] * (k - len(u)))
    if old is None:
        c = [u[wt.argmax()]]
        while len(c) < k:
            c.append(u[(((u[:, None] - np.array(c)[None]) ** 2).sum(-1).min(1) * wt).argmax()])
        c = np.array(c)
    else:
        c = old.copy()
    for _ in range(it):
        d = ((u[:, None] - c[None]) ** 2).sum(-1)
        near, l = d.min(1), d.argmin(1)
        for j in range(k):
            m = l == j
            if m.any():
                mean = (u[m] * wt[m, None]).sum(0) / wt[m].sum()
                c[j] = u[m][((u[m] - mean) ** 2).sum(1).argmin()]
            else:
                c[j] = u[(near * wt).argmax()]
    return c


def fit2(amb, fire, weight, npal, shared=78, iters=30):
    """paint.fit_tiles(exact) on six channels: a colour is what it is by night and
    what the fire adds, and one index carries both."""
    H, W = amb.shape[:2]
    th, tw = H // 8, W // 8
    a = np.concatenate([amb + fire * .3, amb + fire], 2) * WT6
    u, inv, n = np.unique(np.round(a.reshape(-1, 6), 2), axis=0, return_inverse=True, return_counts=True)
    c = exact_km(u, n ** .5, shared, it=14)
    l = ((u[:, None] - c[None]) ** 2).sum(-1).argmin(1)
    # back to (ambient, fire) for each shared colour: that of the drawn one nearest it
    src = np.concatenate([amb, fire], 2).reshape(-1, 6)
    first = np.array([np.flatnonzero((np.abs(u - q) < 1e-9).all(1))[0] for q in c])
    rep = np.array([src[np.flatnonzero(inv.reshape(-1) == f)[0]] for f in first])
    col = l[inv.reshape(-1)].reshape(H, W)
    T = col.reshape(th, 8, tw, 8).swapaxes(1, 2).reshape(th * tw, 64)
    wd = weight.reshape(th, 8, tw, 8).swapaxes(1, 2).reshape(th * tw, 64)
    hist = np.zeros((th * tw, shared))
    for i in range(th * tw):
        hist[i] = np.bincount(T[i], wd[i], minlength=shared)
    D = ((c[:, None] - c[None]) ** 2).sum(-1)
    best = None
    mean = hist @ c / hist.sum(1)[:, None]
    for seed in range(160):                      # sets of 15 that cover the tiles best, from many starts
        rng = np.random.default_rng(seed)
        way = rng.normal(0, 1, 6)                # tiles in order along some direction, the first a fifth, ...
        o = np.argsort(mean @ way + rng.normal(0, 8, th * tw))
        lab = np.zeros(th * tw, int)
        lab[o] = np.arange(th * tw) * npal // (th * tw)
        for _ in range(iters):
            pals = []
            for k in range(npal):
                w = np.minimum(hist[lab == k], 40).sum(0) if (lab == k).any() else hist.sum(0)
                S = [int(w.argmax())]
                while len(S) < 15:
                    S.append(int((D[:, S].min(1) * w).argmax()))
                for _ in range(3):                  # swap to the better set, one at a time
                    for j in range(15):
                        rest = S[:j] + S[j + 1:]
                        base = D[:, rest].min(1)
                        gain = (np.maximum(0, base[:, None] - D) * w[:, None]).sum(0)
                        S[j] = int(gain.argmax())
                pals.append(S)
            err = np.stack([hist @ D[:, S].min(1) for S in pals], 1)
            new = err.argmin(1)
            if (new == lab).all():
                break
            lab = new
        e = err.min(1).sum()
        if best is None or e < best[0]:
            best = (e, lab.copy(), [list(S) for S in pals])
    _, lab, pals = best
    ix = np.zeros((H, W), np.uint8)
    for i in range(th * tw):
        S = pals[lab[i]]
        ty, tx = divmod(i, tw)
        ix[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = D[T[i]][:, S].argmin(1).reshape(8, 8) + 1
    return ix, lab.reshape(th, tw), [rep[S][:, :3] for S in pals], [rep[S][:, 3:] for S in pals]


def one_ground(ix, lab, amb, calm, pa, pf):
    """Five palettes each have their own idea of the gravel. By the fire's light that's grain; when it dies it's
    squares. So whatever an entry mostly stands for, if that's ground or stone, is exactly what it is in the dark
    (and what it was with the fire up it still is)"""
    big = np.repeat(np.repeat(lab, 8, 0), 8, 1)
    for p in range(len(pa)):
        pa[p], pf[p] = pa[p].copy(), pf[p].copy()
        for j in range(len(pa[p])):
            m = (big == p) & (ix == j + 1)
            if not m.any() or calm[m].mean() < .5:
                continue
            u, n = np.unique(np.round(amb[m & calm]), axis=0, return_counts=True)
            full = pa[p][j] + pf[p][j]
            pa[p][j] = u[n.argmax()]
            pf[p][j] = full - pa[p][j]
    return pa, pf


def pals_at(pa, pf, k):
    """the scene's palettes with the fire at height k (0..1.3)"""
    r = []
    for a, f in zip(pa, pf):
        c = np.clip(a + f * k, 0, 255)
        c = np.minimum(np.round(c / 255 * 31), 31).astype(int) << 3
        r.append([(0, 0, 0)] + [tuple(int(v) for v in q) for q in c])
    return r


def render_ix(ix, lab, pals):
    o = np.zeros(ix.shape + (3,), np.uint8)
    for ty in range(lab.shape[0]):
        for tx in range(lab.shape[1]):
            s = np.s_[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            o[s] = np.array(pals[lab[ty, tx]], np.uint8)[ix[s]]
    return Image.fromarray(o).convert('RGBA')


# ---- smoke ------------------------------------------------------------------
# Eleven drawings to a puff's life, two puffs that take turns. Three tones: lit along the
# top, body, shade underneath; the screen shows half of them over half of what's behind.
SMOKE = ['#000000', '#fff0dc', '#9284aa', '#3e3468']
# What colour it is depends on what it's over: moonlit up in the dark, and down by the coals
# lit from underneath, so that half of it over half of a flame's glow is amber, never pink.
# (line, lit, body, shade), blowing off; and the same blowing at us, over warm ground and pale stones
SMOKE_AT = [(0, '#c8d4f4', '#6c7cb0', '#28305c'), (56, '#d8dcf4', '#7c84b0', '#303464'), (92, '#fff0dc', '#9488a4', '#403660'),
            (116, '#ffe8c0', '#a88c80', '#543c4c'), (140, '#ffd898', '#bc8c5c', '#6c4030'), (224, '#ffcc88', '#b48458', '#643c30')]
SMOKE_AT_US = [(0, '#c8d4f4', '#6c7cb0', '#28305c'), (56, '#dce0f4', '#8890b8', '#383c6c'), (92, '#fff4e4', '#a89cb4', '#4c4270'),
               (116, '#fff0d8', '#c0a8a0', '#64505c'), (140, '#ffecc8', '#d0ac84', '#7c5840'), (224, '#ffe8c4', '#c8a888', '#745448')]
BANDS = [0] + list(range(20, 224, 12))
VEIL = (0., .07, .14, .21, .27)    # how much of the fire's colour the smoke in front of it takes
LIGHT = np.array([-.50, -.72, .48]) / np.linalg.norm([-.50, -.72, .48])
# (radius, wear). What's painted is what chokes (smoke_on in fire_smoke.inc counts these very pixels), so these sizes
# are the difficulty: change a puff's shape and its radius has to put back the room it had for a face to be in it.
AGES = [(8.2, 0), (11.8, 0), (14.6, 0), (17.8, 0), (20.4, 0), (22.5, .08), (23.8, .22), (24, .38), (22.5, .56), (20.4, .78), (20.4, .86)]
PUFFS = 2


def smoke_pal():
    return [hexrgb(c) for c in SMOKE] + [(0, 0, 0)] * 12


def tidy(t):
    """no pixel stands alone in a drawing of tones"""
    o = t.copy()
    for y in range(1, t.shape[0] - 1):
        for x in range(1, t.shape[1] - 1):
            c = [t[y - 1, x], t[y + 1, x], t[y, x - 1], t[y, x + 1]]
            if c.count(t[y, x]) == 0:
                o[y, x] = max(sorted(set(c)), key=c.count)
    return o


def ragged(h, w, seed):
    """level strokes, 0-1: what frays the underside of a puff"""
    r, a = random.Random(seed), np.zeros((h, w))
    for y in range(h):
        x = -r.randrange(6)
        while x < w:
            n = r.randrange(2, 7)
            a[y, max(0, x):x + n] = r.random()
            x += n
    return a


def billow(R, rot, seed, wear=0.0, n=6):
    """round lobes one in front of another, all turning with rot: one big form in one light,
    the lobes up at its sunny side brightest and those underneath in shade. As it wears out
    (0-1) they shrink and spread sideways, and fray from below in level strokes.
    -> tones 0-3, y by x, the middle in the middle"""
    rnd = random.Random(seed)
    lobes = []
    for i in range(n):
        a = rot + i * 2 * math.pi / n + rnd.uniform(-.25, .25)
        d, r = R * rnd.uniform(.50, .62) * (1 + .26 * wear), R * rnd.uniform(.40, .54)
        lobes.append((d * math.cos(a), d * math.sin(a) * .84, r, rnd.uniform(.75, 1.2)))
    a = rot * 1.4 + rnd.uniform(0, 6)
    for i in range(2):
        b = a + i * 2.6
        lobes.append((R * .36 * math.cos(b) * (1 + .5 * wear), (R * .16 + R * .24 * math.sin(b)) * (1 + .3 * wear), R * rnd.uniform(.32, .38), 1.0))
    core = (R * .08 * math.cos(rot * 2), R * .10 + R * .06 * math.sin(rot * 2), R * .58, 1.0)
    H = int(math.ceil(R * 1.2)) + 2
    ys, xs = np.mgrid[-H:H + 1, -H:H + 1].astype(float)
    N = ragged(2 * H + 1, 2 * H + 1, seed)
    tone = np.zeros(ys.shape, int)
    for x, y, r, life in [*sorted(lobes[:n], key=lambda l: l[1]), core, *lobes[n:]]:
        w = min(1, wear * life)
        r *= 1 - .66 * w ** 1.25
        if w > .90 or r < 2.4 + 3.0 * wear:
            continue
        dx, dy = (xs - x) / (r * (1 + .42 * w)), (ys - y) / r
        q = dx * dx + dy * dy
        lit = dx * LIGHT[0] + dy * LIGHT[1] + np.sqrt(np.clip(1 - q, 0, 1)) * LIGHT[2]
        top = -(x * .45 + y * .9) / R                     # how near the sunny side of the whole puff it is
        hi, lo = .74 - .30 * top + 1.3 * max(0, wear - .06), .08 - .42 * top - .10 * wear + 1.5 * max(0, wear - .6)
        t = np.where(lit > hi, 1, np.where(lit > lo, 2, 3))
        fray = np.clip(dy * .9 + .1, 0, 1) * (.16 + .84 * w) + np.clip(dx * .5, 0, 1) * .2 * w
        m = (q <= 1) & (q < 1.02 - fray * N * 1.1) & ~((dy > .45) & (N < w * .9 * np.clip(dy, 0, 1)))
        tone[m] = t[m]
    tone = tidy(tidy(tone))
    ring = lambda m: m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    if wear > .05:                                        # a worn one's rim is dull, and half in shade already where it's turned from the light;
        rim, odd = ring(tone > 0), (xs + ys) % 2 > 0
        tone[rim & (tone == 1)] = 2
        if wear < .5:
            tone[rim & odd & ((np.roll(tone, -1, 0) == 0) | (np.roll(tone, -1, 1) == 0))] = 3
        for _ in range(int(wear * 20 - 10.2) if wear > .5 else 0):   # the last of them come apart from there inwards
            tone[ring(tone > 0) & odd] = 0
    return tone


def smoke_runs(t, shift):
    """a drawing moved right 0-7 pixels, cut into upright runs a byte wide: [(column, y,
    solid, [(mask, tones as two planes)])]; a gap of clear rows ends a run"""
    h, w = t.shape
    a = np.zeros((h, (w + shift + 7) // 8 * 8), int)
    a[:, shift:shift + w] = t
    out_, bit = [], 1 << np.arange(7, -1, -1)
    for c in range(a.shape[1] // 8):
        b = a[:, c * 8:c * 8 + 8]
        rows = [(int(m), int(p)) for m, p in zip(((b == 0) * bit).sum(1), ((b & 1) * bit).sum(1) + 256 * ((b >> 1) * bit).sum(1))]
        kind = [2 if m == 255 else 1 if m == 0 else 0 for m, _ in rows]
        for want, least in ((2, 3), (1, 6)):       # short gaps and short solids are cheaper masked
            j = 0
            while j < h:
                k = j
                while k < h and kind[k] == want:
                    k += 1
                if 0 < k - j < least:
                    kind[j:k] = [0] * (k - j)
                j = max(k, j + 1)
        j = 0
        while j < h:
            k = j
            while k < h and kind[k] == kind[j]:
                k += 1
            if kind[j] != 2:
                out_.append((c, j, kind[j], rows[j:k]))
            j = k
    return out_


# strips of VRAM behind the screen's 32 columns: 16 rows of 8 in the middle, 12 at the sides
# (BG1's characters start at $3000, so the first are tiles 0-255, the others 512-703)
STRIP_A, STRIP_B = 0x3000, 0x5000
NO_SMOKE = (0x5FC0 - 0x3000) // 16                # a tile nobody draws in: BG2's map, below the screen


def strip(c):
    """(VRAM address, rows, top row to start with) of screen column c"""
    return (STRIP_A + (c - 8) * 16, 16, 8) if 8 <= c < 24 else (STRIP_B + (c & 7 | c >> 1 & 8) * 16, 12, 10)


def smoke_data():
    """-> every drawing's runs at its four shifts; and writes fire_puff.inc's tables"""
    draw = []
    for v in range(PUFFS):
        for k, (R, wear) in enumerate(AGES):
            t = billow(R, k * .30 + v * 1.1, 11 + v * 30, wear)
            ys, xs = np.nonzero(t)
            c = t.shape[0] // 2
            draw.append((t[ys.min():ys.max() + 1, xs.min():xs.max() + 1], c - xs.min(), c - ys.min()))
    enc = [[smoke_runs(t, s) for s in (0, 2, 4, 6)] for t, _, _ in draw]
    longest = [max(len(r[3]) for e in enc for q in e for r in q if r[2] == kind) for kind in (0, 1)]
    parts, ptrs, cost, at = [], [], [], 0
    for e in enc:
        d, c = bytearray(), 0
        for q in e:
            ptrs.append(at + len(d))
            for col, y, solid, rows in q:
                # column x2, y; where to jump into the unrolled painters; how far to the next
                n = len(rows)
                j = longest[0] * 12 + 3 + (longest[1] - n) * 6 if solid else (longest[0] - n) * 12
                d += bytes((col * 2, y)) + words((j, 6 + n * (2 if solid else 4)))
                for m, p in rows:
                    d += words((p,) if solid else (m * 257, p))
                c += 76 + n * (13 if solid else 24)
            d += b'\xff\xff'
        cost.append(c // 4)
        parts.append(bytes(d))
        at += len(d)
    w = lambda name, v: name + ': .word ' + ','.join(str(int(q)) for q in v)
    out('fire_painter.inc', '\n'.join(['; made by tools/art_fire.py', 'PF_AGES = %d' % len(AGES), 'PF_MASKED = %d' % longest[0], 'PF_SOLID = %d' % longest[1],
         'PF_SIZE = %d' % at, '']).encode())
    t = ['; made by tools/art_fire.py', w('pf_ptr', ptrs).replace('.word ', '.word PUFFS+').replace(',', ',PUFFS+'),
          w('pf_ax', [d[1] for d in draw]), w('pf_ay', [d[2] for d in draw]),
          w('pf_w', [d[0].shape[1] for d in draw]), w('pf_h', [d[0].shape[0] for d in draw]), w('pf_cost', [c * 7 // 1364 + 2 for c in cost]),
          w('st_px', [strip(c)[1] * 8 for c in range(32)]),
          w('st_top', [strip(c)[2] * 8 for c in range(32)])]
    # how far up off its place in the wind a puff is drawn: it climbs out of the flames
    # before it bends, and comes down to your face as it reaches you
    lift = [3 + 23 * (1 - (1 - a / 18) ** 2) if a < 18 else 26 - 22 * min(1, (a - 18) / 24) for a in range(len(AGES) * 8)]
    t.append(w('pf_lift', [round(v) for v in lift]))
    out('fire_puff.inc', '\n'.join(t + ['']).encode())
    # its three tones down the screen, five steps from blowing off to blowing at us: HDMA to
    # CGADD and CGDATA, a colour a line, three lines to a band
    mix = lambda a, b, k: tuple(p + (q - p) * k for p, q in zip(a, b))
    d = bytearray()
    for k in range(5):
        for i, y in enumerate(BANDS):
            at = lambda T, c: tuple(np.interp(y, [q[0] for q in T], [hexrgb(q[1 + c])[j] for q in T]) for j in range(3))
            for c in range(3):
                col = tuple(int(round(v)) for v in mix(at(SMOKE_AT, c), at(SMOKE_AT_US, c), k / 4))
                rest = (BANDS[i + 1] if i + 1 < len(BANDS) else 224) - y - 2
                d += bytes((rest if c == 2 else 1, 97 + c, 97 + c)) + bytes(pal_bytes([col], 1))
        d.append(0)
    out('fire_tone.bin', d)
    # the fire seen through none, some, more of it
    haze = hexrgb('#c89468')
    out('fire_veil.bin', b''.join(bytes(pal_bytes([tuple(int(round(v)) for v in mix(hexrgb(c), haze, k)) for c in (FIRE_PAL[j] for j in FIRE_OLD)], 16)) for k in VEIL))
    # a column's map, 28 rows that slide over its strip: blanks, the strip, blanks
    cols = b''.join(words([0x1800 | NO_SMOKE] * 28 + [0x1800 | (a - 0x3000) // 16 + r * 16 for r in range(n)] + [0x1800 | NO_SMOKE] * (44 - n))
                    for a, n, _ in map(strip, range(32)))
    out('fire_cols.bin', cols)
    m = [[0x1800 | NO_SMOKE] * 32 for _ in range(32)]
    for c in range(32):
        a, n, top = strip(c)
        for r in range(n):
            m[top + r][c] = 0x1800 | (a - 0x3000) // 16 + r * 16
    out('fire_gap.bin', words(q for r in m for q in r))     # (cards.s puts this at $4C00 when the sign comes down)
    return parts


# ---- the gang ----------------------------------------------------------------
# figure.py's skeleton; everything on it is mine. Bodies go down in layers (far arm, far
# leg, trunk, near leg, head, near arm), each boiled to pixels on its own, so a near limb
# can cut a line of local shade into what's behind it. Heads are drawn by hand. Then the
# fire: whatever faces it (right) gets a warm rim and a warm outline, the back goes dark.
# Someone between us and the fire is lit from behind: a second rim down the other side and
# over the top (12, its outline 13), and fire_smoke.inc turns their front down.
# 1 dark outline 2 skin 3 its shade 4 hair 5 top 6 its shade 7 accent 8 pants 9 their shade
# 10 white 11 shoes 12 yellow 13 dark yellow 14 the rim of light 15 the outline it warms
SHADE = {2: 3, 5: 6, 7: 6, 8: 9, 10: 3, 12: 13, 4: 1, 11: 1, 14: 13, 13: 1, 3: 3, 6: 6, 9: 9}
HKEY = {'o': 1, 'e': 1, 's': 2, 'd': 3, 'h': 4, 't': 5, 'u': 6, 'a': 7, 'w': 10, 'y': 12, 'z': 13, 'p': 8, 'q': 9}

# ---- everybody's heads, round the fire -----------------------------------------------
# You are one of tools/cast.py's two dozen, 14 pixels from chin to crown. headkit models the head and the hat and lights
# them from the fire (it's in front of them, a little up); the kit's own eyes and mouth don't survive this size, so
# those are put in here by hand, a pixel at a time, and so are spectacles.
# Colours: the kit's fifteen, but its glint (15) goes in with the white, and 15 is the light the fire puts round the
# back of them.
FIRELIGHT = (.66, .34, .66)
HS = (6.3, 5.8)                    # pixels to a unit: near the front; beside and behind the fire
HRIM = 15
WINCE = {'cough0', 'cough1', 'cough2'}
HEADS = {  # yaw, pitch, roll (+ leans back), eyes, mouth
    'own': (30, 0, 2, None, None),
    'blink': (30, 2, 2, 'blink', None),
    'down': (32, 7, -5, 'down', None),
    'bite': (30, -12, 10, 'happy', 'bite'),
    'chew': (30, 2, 3, 'happy', 'chew'),
    'yum': (26, -12, 5, 'happy', 'laugh'),
    'cough0': (30, 5, -17, 'shut', 'cough'),
    'cough1': (30, 8, -28, 'shut', 'yell'),
    'cough2': (26, -10, 10, 'shut', 'yell'),
    'breath': (30, -10, 12, 'shut', 'hold'),
    'shout': (31, -2, -10, 'shut', 'yell'),
    'blow': (33, 5, -8, 'down', 'puff'),
    'nap': (28, 16, -16, 'blink', 'nap'),
    # (the friends)
    'offer': (30, 0, 2, None, 'grin'),
    'sing': (28, -12, 10, 'happy', 'yell'),
    'loll': (30, -2, 10, None, None),
    'sip': (30, -10, 14, 'blink', 'hold'),
    'howl': (26, -14, 18, 'happy', 'laugh'),
}
HEAD_AT = list(HEADS)
# what an eye is, from the pixel it's at: near one, far one
EYE = {
    'open': ('#/#', '#/#'),
    'wide': ('w#/w#', 'w#/w#'),
    'blink': ('.../###', '.../##.'),
    'happy': ('.#./#.#', '#./.#'),
    'shut': ('#../.##', '.#/#.'),
    'down': ('.../#', '.../#'),
}
# mouths: k ink, w teeth, r red, d the lip's shadow, l whatever lip shows on a dark beard; @ is the middle
GOB = {
    'smile': ['k..k', '.@k.'],
    'grin': ['kwww', '.@k.'],
    'smirk': ['...k', 'k@k.'],
    'flat': ['....', 'k@k.'],
    'laugh': ['kwww', 'kr@r', '.kk.'],
    'gulp': ['.@k.', 'k..k'],
    'bite': ['.kkk', 'kr@r', 'krrr', '.kkk'],
    'chew': ['...k', '.@k.'],
    'cough': ['.kk', '.@k'],
    'yell': ['kwww', 'kr@r', 'krrr', '.kk.'],
    'hold': ['...k', '.@kk'],
    'puff': ['...k', '..@k', '....'],
    'nap': ['....', '.@k.'],
}
BARE = dict(eyes=.01, brow=0., neck=-1.)
SHADED = ('sport', 'big', 'visor', 'shades')


def bare(w):
    """somebody with no neck and nothing on their face yet"""
    w = copy.copy(w)
    w.__dict__.update(BARE)
    if w.specs not in SHADED and w.specs != 'up':
        w.specs = None
    return w


NECK = 2.4                         # how far up from the chest the neck's pin is


def fire_head(i, pose, s, W=40, H=40, at=(20, 27), rim=False):
    """person i in a pose, the neck's pin at `at` -> slots (rim: with the light round the back of them)"""
    yaw, pitch, roll, eyes, mouth = HEADS[pose]
    who = C.CAST[i]
    w = bare(who)
    cx, cy = HK.place(at, s, yaw, pitch, roll)
    a = HK.head(w, s=s, yaw=yaw, pitch=pitch, roll=roll, face='none', W=W, H=H, cx=cx, cy=cy, sun=FIRELIGHT).copy()
    a[a == HK.GLINT] = HK.C1 if who.specs == 'up' else HK.WHITE        # (nobody with a visor has a hat)
    q = HK._rot(yaw, pitch, roll)

    def see(x, y, z):
        v = q @ np.array((x, y, z))
        return int(math.floor(cx + v[0] * s)), int(math.floor(cy - v[1] * s))
    skin = (HK.S1, HK.S2, HK.S3, HK.S4)

    def dot(x, y, c, on=None):
        if 0 <= x < W and 0 <= y < H and a[y, x] and (on is None or a[y, x] in on):
            a[y, x] = c
    # eyes
    near, far = see(-.34, .06, .88), see(.36, .06, .86)
    if who.specs not in SHADED:
        e = eyes or 'open'
        for (x, y), rows in zip((near, far), EYE[e]):
            for j, r in enumerate(rows.split('/')):
                for k, ch in enumerate(r):
                    if ch != '.':
                        dot(x + k - (len(r) == 3) - (ch in 'w#' and len(r) == 2 and 'w' in r), y - 1 + j, dict(zip('#w', (1, 14)))[ch], skin + (HK.H1, HK.H2, HK.H3))
    if who.specs in ('wire', 'frames'):                         # rims round them, a bridge, an arm to the ear
        on = skin + (HK.H1, HK.H2, HK.H3)
        for (x, y), r in ((near, 1), (far, 1)):
            for dx in range(-1, 2):
                for dy in (-2, 1):
                    dot(x + dx, y + dy, HK.LENS, on)
            for dy in (-1, 0):
                dot(x - 1, y + dy, HK.LENS, on)
                dot(x + 1, y + dy, HK.LENS, on)
        for x in range(near[0] + 2, far[0] - 1):
            dot(x, near[1] - 1, HK.LENS, on)
        for x in range(near[0] - 4, near[0] - 1):
            dot(x, near[1] - 1, HK.LENS, on)
    # mouth
    m = mouth or who.look
    rows = GOB[m]
    mx, my = see(.05, -.52, .92)
    ay = next(j for j, r in enumerate(rows) if '@' in r)
    ax = rows[ay].index('@')
    dark = who.beard and HK._dark(who.hairc[0])
    cr, sr = (math.cos(math.radians(roll)), math.sin(math.radians(roll))) if abs(roll) > 15 else (1., 0.)
    for j, r in enumerate(rows):
        for k, ch in enumerate(r):
            ch = 'k' if ch == '@' and rows[ay][ax + 1:ax + 2] == 'k' else 'r' if ch == '@' else ch
            if ch == '.':
                continue
            dx, dy = k - ax, j - ay
            x, y = int(round(mx + dx * cr + dy * sr)), int(round(my - dx * sr + dy * cr))
            c = {'k': HK.S3 if dark and m in ('smile', 'smirk', 'flat', 'gulp') else 1, 'w': 14, 'r': HK.S4, 'd': HK.S3}[ch]
            dot(x, y, c, skin + (HK.H1, HK.H2, HK.H3))
    if rim:                                                      # down the back of the hat, and over it; or the hair
        on = np.isin(a, (HK.C1, HK.C2, HK.C3) if who.hat else (HK.H1, HK.H2, HK.H3))
        o = np.pad(a, 2)
        out_ = lambda dx, dy: (o[2 + dy:2 + dy + H, 2 + dx:2 + dx + W] <= 1) & (o[2 + 2 * dy:2 + 2 * dy + H, 2 + 2 * dx:2 + 2 * dx + W] == 0)
        mid = np.nonzero(a)[1].mean()
        a[on & (out_(-1, 0) | out_(0, -1) & (np.arange(W) < mid + 2))] = HRIM
    return a


class Person:
    def __init__(self, scale, pose, look):
        self.k = scale
        self.p = dict(lean=0, bob=0, head=0)
        self.p.update(pose)
        self.look = look
        self.out = np.zeros((48, 32), np.uint8)
        self.hand = (16, 24)
        self.build()

    def layer(self):
        return F.Figure(32, 48, self.k)

    def lay(self, a, seam=True):
        """a layer of pixels over the rest, with a shaded seam below and behind it"""
        m = a > 0
        if seam and self.out.any():
            n = np.zeros_like(m)
            n[1:] |= m[:-1]
            n[:, :-1] |= m[:, 1:]
            n &= ~m & (self.out > 0)
            sh = np.arange(16)
            for q, v in SHADE.items():
                sh[q] = v
            self.out[n] = sh[self.out[n]]
        self.out[m] = a[m]

    def boil(self, f, dark=False):
        """4x canvas -> pixels; the third of each run that faces away from the fire is in shade"""
        a = np.asarray(f.cell(outline=False), np.uint8).copy()
        for y in range(48):
            x = 0
            while x < 32:
                c, x0 = a[y, x], x
                while x < 32 and a[y, x] == c:
                    x += 1
                if c in (2, 5, 8, 12) and x - x0 >= 2:
                    n = x - x0 if dark else max(1, round((x - x0) * .34))
                    a[y, x0:x0 + n] = SHADE[c]
        return a

    def knit(self, a):
        """the player's vest: slate, whoever's name is on the sleeves and the toque, or he'd be the colour of the
        fire he's standing in front of"""
        if self.look.get('knit'):
            a = np.where(a == 5, 13, np.where(a == 6, 15, a)).astype(np.uint8)
        return a

    def build(self):
        p, L = self.p, self.look
        SS = F.SS
        f = self.layer()
        k = f.k
        lean = p['lean']
        hipx = 16 * SS - math.sin(math.radians(lean)) * 3 * k + p.get('dx', 0) * SS
        hipy = 48 * SS - (17.5 - p['bob']) * k
        chx = hipx + math.sin(math.radians(lean)) * 11.5 * k
        chy = hipy - math.cos(math.radians(lean)) * 11.5 * k

        def leg(i):
            f = self.layer()
            up, lo = p['legs'][i]
            kx, ky = f.limb(hipx + (.8 if i == 0 else -.6) * k, hipy, up, 8, 6.0, 8)
            fx, fy = f.limb(kx, ky, lo, 6.4, 4.4, 8)
            fa = math.radians(max(-60, min(60, lo * .6)))
            r = 1.9 * k
            tx, ty = fx + math.cos(fa) * 3.4 * k, fy + 1.0 * k - math.sin(fa) * 3.4 * k
            f.d.line([fx, fy + 1.0 * k, tx, ty], fill=11, width=int(r * 2))
            for cx, cy in ((fx, fy + 1.0 * k), (tx, ty)):
                f.d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=11)
            f.d.line([fx - r, fy + r + .5 * k, tx + r * .8, ty + r - .5 * k], fill=10, width=int(.9 * k)) if L.get('soles') else None
            self.lay(self.boil(f, dark=i == 1))

        def arm(i):
            f = self.layer()
            up, lo = p['arms'][i]
            sx, sy = chx + (.6 if i == 0 else -.8) * k, chy + 1.4 * k
            sl = L.get('sleeve', 'long')
            ex, ey = f.limb(sx, sy, up, 6.4, 4.6, 2 if sl == 'none' else 5)
            if sl == 'short':
                f.limb(sx + (ex - sx) * .7, sy + (ey - sy) * .7, up, 2.4, 4.4, 2)
            hx, hy = f.limb(ex, ey, lo, 5.4, 4.0 if sl == 'long' else 3.6, 5 if sl == 'long' else 2)
            f.limb(hx, hy, lo, 1.0, 3.8 if sl == 'long' else 3.4, 7 if sl == 'long' else 2)      # cuff
            hx, hy = hx + math.sin(math.radians(lo)) * 2.4 * k, hy + math.cos(math.radians(lo)) * 2.4 * k
            f.blob(hx, hy, 2.0, 2.0, 2)
            it = p.get('item' if i == 0 else 'item2', L.get('item') if i == 0 else None)
            it = None if it == 'guitar' else it
            if i == 0:
                self.hand = (hx / SS, hy / SS)
            if it:
                PROPS_[it](f, hx, hy, lo)
                g = self.layer()
                g.blob(hx, hy, 1.7, 1.8, 2)
                self.lay(self.boil(f, dark=i == 1))
                self.lay(self.boil(g), seam=False)
            else:
                self.lay(self.boil(f, dark=i == 1))
        gtr = L.get('item') == 'guitar' or p.get('item') == 'guitar'
        if not gtr:
            arm(1)
        leg(1)
        f = self.layer()
        a = math.radians(lean)
        nx, ny = math.cos(a), math.sin(a)
        belly = L.get('belly', 0)
        sw, hw = 5.4 * k, (4.9 + belly * .4) * k
        f.d.polygon([(chx - nx * sw, chy - ny * sw), (chx + nx * sw, chy + ny * sw), (hipx + nx * hw, hipy + ny * hw), (hipx - nx * hw, hipy - ny * hw)], fill=5)
        for cx, cy, r in ((chx, chy, sw), (hipx, hipy, hw)):
            f.d.ellipse([cx - r, cy - r * .75, cx + r, cy + r * .75], fill=5)
        if belly:
            f.blob((chx + hipx * 1.6) / 2.6 + 1.6 * k, (chy + hipy * 1.6) / 2.6, 4.2 + belly, 4 + belly * .5, 5)
        self.lay(self.knit(self.boil(f)))
        # the hem, and the hood lying on your back
        hx0, hy0 = hipx / SS, hipy / SS + 2.2 * self.k
        for q in range(-5, 6):
            x, yy = int(round(hx0 + q * nx * self.k)), int(round(hy0 + q * ny * self.k))
            if 0 <= x < 32 and 0 <= yy < 48 and self.out[yy, x] in (5, 6, 13, 15):
                self.out[yy, x] = 15 if L.get('knit') else 6
        leg(0)
        ha = math.radians(lean * .5 + p['head'])            # where somebody's neck goes in (see fire_head)
        self.pin = (chx + math.sin(ha) * NECK * k) / SS, (chy - math.cos(ha) * NECK * k) / SS
        n = self.layer()                                    # a neck in shade, a collar round it
        n.limb(chx, chy, 180 - math.degrees(ha), 4.2, 4.2, 3)
        self.lay(self.boil(n), seam=False)
        n = self.layer()
        n.blob(chx - 1.2 * k, chy - 1.6 * k, 4.6, 2.3, 7 if L.get('collar') else 5)
        self.lay(self.boil(n))
        if gtr:                                             # a hat brim is nearer than a hand
            self.play(chx / SS, chy / SS, hipx / SS, hipy / SS)
        self.front = np.zeros((48, 32), np.uint8)           # the near arm, on its own: it goes over the face
        if not gtr or p.get('strum') is None:
            was, self.out = self.out, self.front
            arm(0)
            self.front, self.out = self.out, was
            arm(0)
            m = self.front > 0
            n = np.zeros_like(m)
            n[1:] |= m[:-1]
            n[:-1] |= m[1:]
            n[:, 1:] |= m[:, :-1]
            n[:, :-1] |= m[:, 1:]
            self.front[n & ~m] = 1
        self.light()

    def play(self, cx, cy, hx, hy):
        """the guitar and both hands, back to front: the fretting arm up from under the neck,
        the guitar on the thigh, the strumming forearm over its top edge, fingertips over the
        fingerboard. A right-hander: body toward the belly, neck off toward the fire, 20 up."""
        SS, k, p = F.SS, self.k, self.p
        s_, ang = 5.5 * k, math.radians(-20)
        gx, gy = hx + .1, hy - 3.2 * k
        ux, uy = math.cos(ang), math.sin(ang)
        G = lambda al, sd=0.: (gx + (ux * al - uy * sd) * s_, gy + (uy * al + ux * sd) * s_)
        self.held = np.zeros((48, 32), bool)

        def stroke(f, pts, w, col):
            q = [(x * SS, y * SS) for x, y in pts]
            f.d.line(q, fill=col, width=int(w * SS))
            for x, y in q:
                f.d.ellipse([x - w * SS / 2, y - w * SS / 2, x + w * SS / 2, y + w * SS / 2], fill=col)

        def disc(f, c, rad, col):
            f.d.ellipse([(c[0] - rad) * SS, (c[1] - rad) * SS, (c[0] + rad) * SS, (c[1] + rad) * SS], fill=col)

        def put(f, seam=True, dark=False):
            a = self.boil(f, dark) if dark is not None else np.asarray(f.cell(outline=False), np.uint8)
            self.lay(a, seam)
            self.held |= a > 0
        fret = 2.68 + p.get('slide', 0.)
        sl = self.look.get('sleeve', 'long')
        SLEEVE = 5 if sl == 'long' else 2
        # 1 the fretting arm: sleeve to the elbow, forearm up behind the neck, the palm
        f = self.layer()
        el, ha = G(2.1, 1.25), G(fret, .34)
        stroke(f, [(cx + 2.5, cy + 3), el, (ha[0] - .2, ha[1] + 1.0)], 3.4 * k, SLEEVE)
        put(f, dark=True)
        f = self.layer()
        disc(f, G(fret, .42), 1.9 * k, 2)
        put(f)
        # 2 the guitar
        f = self.layer()
        stroke(f, [G(1.2), G(3.1)], 1.9, 3)
        stroke(f, [G(3.16), G(3.44)], 3.4, 4)
        stroke(f, [G(3.16), G(3.44)], 1.9, 13)
        disc(f, G(0), s_ + .3, 13)
        disc(f, G(1.0), s_ * .68 + .3, 13)
        disc(f, G(.02, -.12), s_ - .45, 12)
        disc(f, G(1.0, -.12), s_ * .68 - .45, 12)
        disc(f, G(.80), 1.5, 1)
        stroke(f, [G(-.46, -.3), G(-.46, .3)], .9, 3)
        put(f, dark=None)
        # 3 the strumming arm: elbow out behind, forearm down over the top edge to the strings
        if p.get('strum') is not None:
            f = self.layer()
            hand, el = G(.24, p['strum']), (cx - 6.2 * k, cy + 2.6 * k)
            stroke(f, [(cx - .4, cy + 1.2), el], 3.8 * k, SLEEVE)
            if sl == 'short':
                stroke(f, [(cx - .4, cy + 1.2), (cx - .4 + (el[0] - cx) * .6, cy + 1.2 + (el[1] - cy) * .5)], 3.9 * k, 5)
            t = .74
            stroke(f, [el, (el[0] + (hand[0] - el[0]) * t, el[1] + (hand[1] - el[1]) * t)], 2.7 * k, SLEEVE)
            put(f)
            f = self.layer()
            disc(f, hand, 1.6 * k, 2)
            put(f)
        # 4 fingertips, one by one, on the fingerboard
        for i in range(3):
            x, y = G(fret + (i - 1) * .42, -.10)
            x, y = int(x), int(y)
            for yy, c in ((y, 2), (y + 1, 2)):
                if 0 <= x < 32:
                    self.out[yy, x] = c

    def light(self):
        o = self.out
        m = o > 0
        E = np.zeros((48, 1), bool)
        right = np.hstack([m[:, 1:], E])                    # is there more of me toward the fire?
        right2 = np.hstack([m[:, 2:], E, E])
        left = np.hstack([E, m[:, :-1]])
        rim = m & ~right & left & np.isin(o, [2, 4, 5, 7, 8, 10, 11, 12] + [13] * bool(self.look.get('knit')))
        rim &= np.vstack([m[1:], np.zeros((1, 32), bool)])  # not underneath
        # lone lit pixels are noise: keep runs of two rows and more
        up_, dn = np.vstack([np.zeros((1, 32), bool), rim[:-1]]), np.vstack([rim[1:], np.zeros((1, 32), bool)])
        near = up_ | dn
        for s in (1, -1):
            near |= np.roll(up_, s, 1) | np.roll(dn, s, 1)
        o[rim & near] = 14
        if self.look.get('front'):
            above = np.vstack([np.zeros((1, 32), bool), m[:-1]])
            q = m & np.isin(o, [2, 3, 4, 5, 6, 7, 8, 9, 10, 11] + [13, 15] * bool(self.look.get('knit'))) & (~left & right | ~above)
            q &= np.vstack([m[1:], np.zeros((1, 32), bool)])
            o[q] = 12
        n = np.zeros_like(m)
        n[1:] |= m[:-1]
        n[:-1] |= m[1:]
        n[:, 1:] |= m[:, :-1]
        n[:, :-1] |= m[:, 1:]
        n &= ~m
        fire_side = np.hstack([np.zeros((48, 1), bool), m[:, :-1]]) & ~right
        o[n] = 1
        if self.look.get('knit'):                           # (dark all round, whatever the light does)
            return
        o[n & fire_side] = 15
        if self.look.get('front'):
            below = np.vstack([m[1:], np.zeros((1, 32), bool)])
            o[n & ~fire_side & (right | below)] = 13


def _hook(f, x, y, a):
    pass


def _can(f, x, y, a):
    k = f.k
    f.d.rectangle([x - 2.0 * k, y - 4.8 * k, x + 2.2 * k, y + 2.0 * k], fill=12)
    f.d.rectangle([x - 2.0 * k, y - 5.6 * k, x + 2.2 * k, y - 4.6 * k], fill=10)
    f.d.rectangle([x - 2.0 * k, y - 2.8 * k, x + 2.2 * k, y - 1.0 * k], fill=10)


def _crackers(f, x, y, a):
    k = f.k
    f.d.rectangle([x - 4.4 * k, y - 11.0 * k, x + 4.6 * k, y + .4 * k], fill=12)
    f.d.rectangle([x - 4.4 * k, y - 8.0 * k, x + 4.6 * k, y - 4.4 * k], fill=10)
    f.d.rectangle([x - 2.4 * k, y - 7.2 * k, x + 2.6 * k, y - 5.2 * k], fill=13)
    f.d.rectangle([x - 2.4 * k, y - 13.4 * k, x + 2.6 * k, y - 11.0 * k], fill=13)


PROPS_ = dict(can=_can, crackers=_crackers)

# legs/arms: ((upper, lower) near, (upper, lower) far), degrees from straight down
ME = [  # the player: name, how they hold their head, pose
    ('walk0', 'own', dict(legs=((32, 10), (-26, -46)), arms=((-24, 20), (30, 74)), lean=7)),
    ('walk1', 'own', dict(legs=((8, -12), (6, -66)), arms=((-4, 40), (8, 50)), lean=6, bob=-1)),
    ('walk2', 'own', dict(legs=((-26, -46), (32, 10)), arms=((30, 74), (-24, 20)), lean=7)),
    ('walk3', 'own', dict(legs=((6, -66), (8, -12)), arms=((8, 50), (-4, 40)), lean=6, bob=-1)),
    ('idle0', 'own', dict(legs=((8, 4), (-8, -8)), arms=((34, 86), (-12, 10)))),
    ('idle1', 'blink', dict(legs=((8, 4), (-8, -8)), arms=((36, 90), (-13, 12)), bob=1)),
    ('roast0', 'down', dict(legs=((26, 2), (-20, -32)), arms=((60, 80), (34, 84)), lean=13, bob=1)),
    ('roast1', 'down', dict(legs=((26, 2), (-20, -32)), arms=((62, 84), (36, 88)), lean=15, bob=1)),
    ('eat0', 'bite', dict(legs=((8, 4), (-10, -12)), arms=((58, 158), (-14, 20)), lean=-6, head=-6)),
    ('eat1', 'chew', dict(legs=((8, 4), (-10, -12)), arms=((46, 150), (-18, 34)), lean=-2, bob=1)),
    ('yum', 'yum', dict(legs=((16, 6), (-16, -8)), arms=((122, 158), (-122, -158)), lean=-4)),
    ('cough0', 'cough0', dict(legs=((18, -4), (-14, -28)), arms=((52, 150), (-20, 10)), lean=24, head=14, bob=2)),
    ('cough1', 'cough1', dict(legs=((26, -14), (-18, -38)), arms=((56, 140), (24, 40)), lean=42, head=14, bob=4)),
    ('cough2', 'cough2', dict(legs=((30, 6), (-28, -30)), arms=((112, 150), (-96, -128)), lean=-10, head=4, bob=2)),
    ('shout0', 'breath', dict(legs=((10, 4), (-12, -16)), arms=((36, 140), (24, 130)), lean=-13, head=-8, bob=2)),
    ('shout1', 'shout', dict(legs=((34, 6), (-28, -42)), arms=((82, 140), (72, 134)), lean=16, bob=1)),
    ('blow', 'blow', dict(legs=((20, 2), (-18, -28)), arms=((60, 82), (-20, 14)), lean=16, bob=1)),
    ('nap', 'nap', dict(legs=((96, 4), (88, -4)), arms=((40, 82), (26, 74)), lean=8, head=12, bob=11, dx=-3)),
]
SIZES = (.98, .89, .8)
SITL = ((88, 6), (80, -2))
PLACES = [  # friend frames: where, name, how they hold their head, pose
    ('g', 'strum0', 'own', dict(legs=SITL, arms=((0, 0), (0, 0)), lean=-7, bob=9, dx=-4, item='guitar', strum=-.34)),
    ('g', 'strum1', 'blink', dict(legs=SITL, arms=((0, 0), (0, 0)), lean=-7, bob=9, dx=-4, item='guitar', strum=.22)),
    ('g', 'cough', 'cough0', dict(legs=SITL, arms=((50, 150), (0, 0)), lean=12, head=10, bob=9, dx=-6, item='guitar')),
    ('g', 'sing', 'sing', dict(legs=SITL, arms=((0, 0), (0, 0)), lean=-11, head=-6, bob=9, dx=-3, item='guitar', strum=-.08, slide=-.3)),
    ('c', 'sit', 'own', dict(legs=SITL, arms=((34, 80), (26, 74)), lean=-9, bob=9, dx=-3)),
    ('c', 'offer', 'offer', dict(legs=SITL, arms=((66, 104), (26, 74)), lean=-4, bob=9, dx=-4, item='crackers')),
    ('c', 'cough', 'cough0', dict(legs=SITL, arms=((50, 150), (20, 70)), lean=14, head=10, bob=9, dx=-4)),
    ('c', 'happy', 'yum', dict(legs=SITL, arms=((124, 158), (-118, -152)), lean=-7, bob=9, dx=-2)),
    ('l', 'sit', 'loll', dict(legs=((80, 26), (72, 18)), arms=((30, 84), (20, 60)), lean=-22, head=6, bob=9, dx=-2, item='can')),
    ('l', 'sip', 'sip', dict(legs=((80, 26), (72, 18)), arms=((62, 146), (20, 60)), lean=-22, head=-4, bob=9, dx=-2, item='can')),
    ('l', 'cough', 'cough0', dict(legs=SITL, arms=((50, 150), (20, 70)), lean=8, head=10, bob=9, dx=-3)),
    ('l', 'laugh', 'howl', dict(legs=((80, 26), (72, 18)), arms=((36, 100), (20, 60)), lean=-28, head=-8, bob=9, dx=-1, item='can')),
    ('k', 'walk0', 'own', dict(legs=((28, 8), (-22, -46)), arms=((36, 84), (-24, 12)), lean=4, item='can')),
    ('k', 'walk1', 'own', dict(legs=((8, -12), (6, -62)), arms=((32, 84), (-6, 26)), lean=4, bob=-1, item='can')),
    ('k', 'walk2', 'own', dict(legs=((-22, -46), (28, 8)), arms=((28, 84), (22, 60)), lean=4, item='can')),
    ('k', 'walk3', 'own', dict(legs=((6, -62), (8, -12)), arms=((32, 84), (4, 40)), lean=4, bob=-1, item='can')),
    ('k', 'stand', 'own', dict(legs=((6, 4), (-8, -9)), arms=((26, 86), (-13, 12)), item='can')),
    ('k', 'offer', 'offer', dict(legs=((10, 4), (-10, -12)), arms=((74, 98), (-14, 14)), lean=6, item='can')),
    ('k', 'cough', 'cough0', dict(legs=((16, -4), (-12, -26)), arms=((50, 150), (-10, 30)), lean=26, head=12, bob=2, dx=-2)),
    ('k', 'cheer', 'yum', dict(legs=((14, 8), (-14, -10)), arms=((122, 162), (-120, -152)), bob=1, item='can')),
]
WHO = {  # how big, how they're built, how big the head, the chair
    'g': dict(scale=.94, hs=6.1, chair=('#a8f8d0', '#30a078', '#60e4a8')),
    'c': dict(scale=.94, hs=6.1, chair=('#f8c078', '#e02c30', '#f86048')),
    'l': dict(scale=.98, hs=6.3, belly=1.4, chair=('#f8c078', '#e02c30', '#f86048')),
    'k': dict(scale=.90, hs=5.9),
}
# Whoever isn't playing tonight sits round the fire: for each place six who suit it, no one in two of them. (A place's
# first is there on more nights than the rest: see gang_pick.)
CREW = dict(g=(2, 8, 16, 5, 20, 10), c=(22, 15, 23, 12, 11, 4), l=(1, 13, 3, 17, 9, 19), k=(18, 14, 21, 0, 7, 6))
assert sorted(sum(CREW.values(), ())) == list(range(24))
ROLES = 'gclk'
JEANS = [('#5870a8', '#2c3868'), ('#a88c64', '#64503c'), ('#605c74', '#343044'), ('#68784c', '#38442c'), ('#7c5848', '#46302c'), ('#48787c', '#264448')]
RIM, WARM_LINE = '#ffd088', '#782810'
SLEEVES = dict(tee='short', tank='none', towel='none')          # what they've on, as in their portraits (else long)
HOODS = ('plainhood', 'hoodie', 'zip', 'shell', 'fleece', 'vest', 'open')
PATTERN, PATTERN2 = 19, 20


def printed(a, i, pin):
    """what's on what they've on: checks, stripes, two halves, or a dab of whatever's printed on the front"""
    who = C.CAST[i]
    yy, xx = np.mgrid[:48, :32]
    px, py = pin
    on = np.isin(a, (5, 6))
    if who.wear == 'shirt':
        if i == 18:                                      # (big checks)
            a[on & ((xx - px + 40) // 2 % 2 == 0) & ((yy - py + 40) // 2 % 2 == 0)] = PATTERN
        else:
            a[on & (((xx - px + 40) % 4 == 1) | ((yy - py + 40) % 4 == 0))] = PATTERN
    elif who.wear == 'towel':
        a[on & ((yy - py + 40) % 4 < 2)] = PATTERN
    elif i == 1:
        half = on & (xx > px + 1)
        a[half & (a == 5)] = PATTERN
        a[half & (a == 6)] = PATTERN2
    elif i in (0, 9, 12, 13, 17, 19):
        for x, y in ((3, 5), (4, 5), (3, 6), (4, 6)) if i else ((3, 6),):
            if 0 <= py + y < 48 and 0 <= px + x < 32 and a[py + y, px + x] == 5:
                a[py + y, px + x] = PATTERN
    return a


def rgb5(c):
    return tuple(min(31, int(v / 8 + .35)) for v in c)


def friend(i, role):
    """person i in a place by the fire: that place's frames, 48x32 of real colours (-1 nothing), and where the head is"""
    w, who = WHO[role], C.CAST[i]
    pal = who.palette()
    glow = lambda c, m=(1.02, .92, .80): tuple(min(255, v * k) for v, k in zip(hexrgb(c)[:3] if isinstance(c, str) else c, m))
    cloth = who.cloth2 if i == 6 else who.cloth
    cl = [glow(c, (.95, .84, .74)) for c in cloth]
    if sum(hexrgb(who.cloth[1])[:3]) < 200:                  # black at night is a hole: a dark grey
        cl = [glow('#706c84'), glow('#44405c'), glow('#28243c')]
    jean = i * 5 + ROLES.index(role)
    pants = JEANS[jean % len(JEANS)]
    if np.abs(np.subtract(hexrgb(pants[0])[:3], cl[1])).sum() < 120:
        pants = JEANS[(jean + 2) % len(JEANS)]
    ink = hexrgb('#140c1c')[:3]
    col = {0: None, 1: ink, 2: glow(who.skin[1]), 3: glow(who.skin[2]), 4: (60, 36, 36), 5: cl[0], 6: cl[1], 7: cl[1], 8: glow(pants[0]), 9: glow(pants[1]),
           10: (248, 228, 200), 11: (72, 44, 44), 12: (248, 184, 24), 13: (176, 104, 8), 14: hexrgb(RIM)[:3], 15: hexrgb(WARM_LINE)[:3]}
    mark = {1: who.cloth2[0], 6: who.cloth[0], 16: who.cloth2[0], 18: who.cloth[2], 11: who.dab}.get(i, who.dab)
    col.update({PATTERN: glow(mark, (.95, .84, .74)), PATTERN2: glow(who.cloth2[1], (.95, .84, .74))})
    if 'chair' in w:
        col.update(zip((CHAIR_LIT, CHAIR, CHAIR_TOP), (hexrgb(c)[:3] for c in w['chair'])))
    hc = {k: glow(c, (1.04, .95, .84)) for k, c in enumerate(pal[:16])}
    hc[1] = ink

    def lut(d):
        v = np.array([rgb5(d.get(k) or (0, 0, 0)) for k in range(21)])
        return v[:, 0] << 10 | v[:, 1] << 5 | v[:, 2]
    B, H = lut(col), lut(hc)
    o = []
    for r, name, look, pose in PLACES:
        if r != role:
            continue
        q = Person(w['scale'], pose, dict(collar=who.wear in HOODS, sleeve=SLEEVES.get(who.wear, 'long'), belly=w.get('belly', 0), item=pose.get('item')))
        px, py = (int(math.floor(v)) for v in q.pin)
        a = printed(q.out, i, (px, py))
        arm = printed(q.front, i, (px, py))
        if role != 'k':
            seat_arm(a, getattr(q, 'held', np.zeros((48, 32), bool)))
        h = fire_head(i, look, w['hs'], 72, 72, (px + 20, py + 12))
        assert not h[:12].any(), ('a hat out of the top', i, role, name)
        h = h[12:60, 20:52]
        p = np.where(a > 0, B[a], -1)
        p = np.where(h > 0, H[h], p)
        if arm.any() and name not in ('cheer', 'happy'):
            p = np.where((h > 0) & (arm > 0), B[arm], p)
        o.append((p, h > 0))
    return o


def few_colours(pics, n=15, keep=()):
    """a friend's own palette: ink, and the fourteen more that lose least -> palette, index pictures
    (keep = colours to have the last places as they are)"""
    from collections import Counter
    c = Counter()
    for p, h in pics:
        for v, k in zip(p[p >= 0], h[p >= 0]):
            c[int(v)] += 3. if k else 1.
    ink = rgb5(hexrgb('#140c1c')[:3])
    ink = ink[0] << 10 | ink[1] << 5 | ink[2]
    un = lambda v: np.array((v >> 10 & 31, v >> 5 & 31, v & 31), float)
    keep = [q[0] << 10 | q[1] << 5 | q[2] for q in (rgb5(hexrgb(k)[:3]) for k in keep)]
    n -= len(keep)
    grp = {v: [w, un(v), [v]] for v, w in c.items() if v != ink and v not in keep}
    grp[ink] = [1e9, un(ink), [ink]]
    W = np.array((1.0, 1.35, .75))
    while len(grp) > n:
        ks, best = list(grp), None
        for x in range(len(ks)):
            for y in range(x + 1, len(ks)):
                a, b = grp[ks[x]], grp[ks[y]]
                d = (((a[1] - b[1]) * W) ** 2).sum() * a[0] * b[0] / (a[0] + b[0])
                if best is None or d < best[0]:
                    best = d, ks[x], ks[y]
        _, x, y = best
        if y == ink:
            x, y = y, x
        a, b = grp[x], grp.pop(y)
        if x != ink:
            a[1] = (a[1] * a[0] + b[1] * b[0]) / (a[0] + b[0])
        a[0] += b[0]
        a[2] += b[2]
    order = [ink] + [k for k in grp if k != ink]
    order += [None] * (n - len(order)) + keep
    grp.update({k: [0, un(k), [k]] for k in keep})
    grp[None] = [0, np.zeros(3), []]
    pal = [(0, 0, 0)] + [tuple(int(v * 8 + .5) for v in grp[k][1]) for k in order]
    to = {v: j + 1 for j, k in enumerate(order) for v in grp[k][2]}
    return pal + [(0, 0, 0)] * (16 - len(pal)), [np.vectorize(lambda v: to.get(int(v), 0))(p).astype(np.uint8) for p, _ in pics]


def _friend(a):
    return few_colours(friend(*a), keep=(RIM, WARM_LINE) if a[1] == 'k' else ())


HEAD_POSES = []                    # the ones the player has
for _n, _h, _p in ME:
    if _h not in HEAD_POSES:
        HEAD_POSES.append(_h)
OVER = {'eat0', 'eat1', 'cough0', 'cough1', 'shout0', 'shout1'}     # an arm goes across the face


def me_frames():
    """the player's body: a dict a frame, 3 sizes"""
    o = []
    for k, sc in enumerate(SIZES):
        for name, look, pose in ME:
            if name == 'nap' and k:                     # one size of nap does for everywhere
                continue
            q = Person(sc, pose, dict(collar=True, knit=True, front=name != 'nap'))
            o.append(dict(name=name, look=look, size=min(k, 1), pic=q.out, front=q.front if name in OVER else None, pin=tuple(int(math.floor(v)) for v in q.pin),
                          hand=(int(round(q.hand[0])) - 16, int(round(q.hand[1])) - 48)))
    return o


def _head(a):
    return fire_head(*a, rim=True)


def crown(i):
    """what the light round the back of person i's head is when there isn't any: whichever slot's mostly next to it"""
    n = np.zeros(16)
    for look in HEAD_POSES:
        a = HEADSHOTS[i, look, 0]
        for y, x in zip(*np.nonzero(a[:, :-1] == HRIM)):
            n[a[y, x + 1]] += 1
    return int(np.argmax(n[6:12])) + 6


def in_blocks(a, most=9):
    """the fewest 16x16 blocks a picture goes in -> [(x, y)]"""
    h, w = a.shape
    p = np.pad(a > 0, 16)
    best = None
    ys, xs = np.nonzero(p)
    for oy in range(16):
        for ox in range(16):
            c = {(int(x), int(y)) for x, y in zip((xs - ox) // 16, (ys - oy) // 16)}
            if best is None or len(c) < len(best[0]):
                best = c, ox, oy
    c, ox, oy = best
    assert len(c) <= most, len(c)
    return [(x * 16 + ox - 16, y * 16 + oy - 16) for x, y in sorted(c, key=lambda q: (q[1], q[0]))]


def cut(a, x, y):
    """a 16x16 out of a picture, whatever sticks out of it blank"""
    p = np.pad(a, 16)
    return p[y + 16:y + 32, x + 16:x + 32]


# The party (art_ceremony.py: company) has the first of each place over, as it always has: GANG says which picture's
# which, and all of FRIEND_PAL is one long palette with the four of them in it
GANG = [(r, name, pose) for r, name, _, pose in PLACES]
FRIEND_PAL = [[(0, 0, 0)] * 64] * 3


def frames():
    """-> None, None, the friends' pictures, in FRIEND_PAL's colours"""
    o = []
    for n, r in enumerate(ROLES):
        pal, pics = _friend((CREW[r][0], r))
        FRIEND_PAL[0][n * 16:n * 16 + 16] = [tuple(c[:3]) for c in pal]
        o += [np.where(a, a.astype(int) + n * 16, 0) for a in pics]
    return None, None, o


def frame_tiles(a):
    d = bytearray()
    for half in (0, 8):
        for band in range(3):
            for tx in range(4):
                b = a[band * 16 + half:band * 16 + half + 8, tx * 8:tx * 8 + 8]
                d += tile_bytes(b.reshape(-1).tolist(), 4)
    return bytes(d)


def ix_rgba(a, pal):
    p = np.array([c[:3] for c in pal], np.uint8)
    return Image.fromarray(np.dstack([p[a], np.where(a, 255, 0).astype(np.uint8)]))


# ---- the prop sheet ------------------------------------------------------------
FIRE_PAL = ['#000000', '#380808', '#a01008', '#e02c08', '#f86010', '#f89020', '#f8c038', '#f8e868', '#fffcd8',
            '#28140c', '#5c3418', '#905828', '#f84818', '#c82010', '#784020', '#f8f8f8']
PROP_PAL = ['#000000', '#181018', '#f8f8f0', '#d8c8b8', '#f0d090', '#d0a060', '#f8b030', '#d07818', '#905020',
            '#583010', '#302028', '#f8e048', '#f03030', '#48c860', '#a0a0b0', '#68c8f8']

# Points that go are white on a small red tab, and share the fire's palette: its colours stand in the order that makes the
# digits (1 their outline, 2 and 4 their faces) come out so. What's drawn in FIRE_PAL is put in that order at the end.
FIRE_AS = {13: 1, 15: 2, 8: 4, 1: 13, 2: 15, 4: 8}
FIRE_OLD = [{v: k for k, v in FIRE_AS.items()}.get(i, i) for i in range(16)]    # new place -> old


def flames(n=6, w=48, h=48, tall=40, wide=16, seed=2, base=7, foot=0, ragged=0,
           tongues=((0, .74, 1, 0, 1), (-.62, .5, .62, 2.1, 2), (.66, .48, .7, 4.0, 1), (.2, .42, .84, 1.0, 2))):
    """n looping frames of a cel-shaded bonfire: noise scrolled up through a
    teardrop, cut into flat bands"""
    rnd = np.random.default_rng(seed)
    per = 48
    c = 6
    g = rnd.uniform(0, 1, (per // c, 12))
    g2 = rnd.uniform(0, 1, (per // 4, 16))

    def noise(tab, x, y, cx, cy):
        u, v = x / cx, y / cy
        x0, y0 = np.floor(u).astype(int), np.floor(v).astype(int)
        fu, fv = u - x0, v - y0
        fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
        H, W = tab.shape
        q = lambda a, b: tab[a % H, b % W]
        return (q(y0, x0) * (1 - fu) + q(y0, x0 + 1) * fu) * (1 - fv) + (q(y0 + 1, x0) * (1 - fu) + q(y0 + 1, x0 + 1) * fu) * fv
    res = []
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    for k in range(n):
        up = (h - base - yy) + foot * (1 - ((xx - w / 2 + .5) / (wide * 1.3)) ** 2)      # height over the coals
        nz = noise(g, xx + 40, yy + k * per / n, 5.5, c) * .62 + noise(g2, xx + 80, yy + 2 * k * per / n, 3.4, 4) * .38
        heat = np.zeros((h, w))
        for tx, tw_, th_, ph, sp in tongues:                 # each tongue leaps and licks in its own time
            th2 = tall * th_ * (1 + .13 * math.sin(2 * math.pi * (k * sp / n) + ph))
            t = np.clip(up / th2, 0, 1.4)
            sway = np.sin(2 * math.pi * k / n + up / 8. + ph) * 3.2 * t ** 1.3
            half = wide * tw_ * np.clip(1 - t, 0, 1) ** .62 * (1 + .25 * np.sin(np.clip(t, 0, 1) * 3.1416)) + .01
            dx = np.abs(xx - w / 2 + .5 - tx * wide - sway) / half
            q = 1.22 - .92 * dx ** 1.5 - t * .55 + (nz - .5) * (.3 + .9 * t)
            heat = np.maximum(heat, np.where((t < 1) & (dx < 1.25), q, 0))
        side = np.abs(xx - w / 2 + .5) / wide
        heat = heat - .45 * np.clip(side - .35, 0, 1) * np.clip(1 - up / (tall * .4), 0, 1)
        up = up + ragged * (np.sin(xx * .95 + 1) + .6 * np.sin(xx * 1.9 + seed))
        heat = np.where(up < 0, heat * np.clip(1 + up * .3, 0, 1), heat)
        ix = np.zeros((h, w), np.uint8)
        for lim, col in ((.30, 2), (.42, 3), (.56, 4), (.70, 5), (.84, 6), (.99, 7), (1.16, 8)):
            ix[heat > lim] = col
        # tidy lone pixels
        m = ix > 0
        nb = sum(np.roll(np.roll(m, a, 0), b, 1).astype(int) for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0)))
        ix[m & (nb == 0)] = 0
        ix[:1] = 0
        res.append(ix)
    return res


def log(d, x0, y0, x1, y1, end=None):
    """a split log, charred on top, alight underneath"""
    for o, c in ((-3, 9), (-2, 10), (-1, 14), (0, 10), (1, 9), (2, 13), (3, 9)):
        q = (abs(o) + 1) // 2 * (1 if x1 > x0 else -1)          # rounded off, not sawn square
        d.line([x0 + q, y0 + o, x1 - q, y1 + o], fill=c)
    n = max(abs(x1 - x0), 1)
    for i in range(3, n, 6):                    # cracks, glowing
        t = i / n
        x, y = int(round(x0 + (x1 - x0) * t)), int(round(y0 + (y1 - y0) * t))
        d.point([(x, y), (x + 1, y + 1)], fill=12)
        d.point([(x, y + 1)], fill=5)
    if end:
        ex, ey = (x0, y0) if end < 0 else (x1, y1)
        d.ellipse([ex - 2, ey - 3, ex + 2, ey + 3], fill=11, outline=9)
        d.point((ex, ey), fill=9)


def logs(d, ox, oy, front):
    if front:
        log(d, ox + 7, oy + 43, ox + 33, oy + 39, -1)
        log(d, ox + 41, oy + 44, ox + 17, oy + 41, -1)
    else:
        log(d, ox + 12, oy + 37, ox + 36, oy + 36)


DIG = {'0': '.##. #..# #..# #..# #..# .##.', '1': '.#.. ##.. .#.. .#.. .#.. ###.', '2': '###. ...# .##. #... #... ####',
       '3': '###. ...# .##. ...# ...# ###.', '4': '#..# #..# #### ...# ...# ...#', '5': '#### #... ###. ...# ...# ###.',
       '6': '.### #... ###. #..# #..# .##.', '7': '#### ...# ..#. ..#. .#.. .#..', '8': '.##. #..# .##. #..# #..# .##.',
       '9': '.##. #..# .### ...# ...# ###.', '-': '.... .... .... ###. .... ....', '+': '..... ..#.. ..#.. ##### ..#.. ..#..'}

ICON = {
    'can': ['.gggg.', '.yyyy.', '.yyyy.', '.wwww.', '.yyyy.', '.yyyy.'],
    'smore': ['.bbbb.', 'bbbbbb', 'wwwwww', 'nnnnnn', 'bbbbbb', '.bbbb.'],
    'note': ['..kkkk', '..k..k', '..k..k', '..k..k', 'kkk.kk', 'kkk.kk'],
'grr': ['k......k', '.kk..kk.', 'k......k', '........', '..kkkk..', '.k....k.'],
    'heart': ['rr..rr', 'rrrrrr', 'rrrrrr', '.rrrr.', '..rr..', '......'],
    'zzz': ['kkk...', '..k...', '.k.kkk', 'kkk..k', '....k.', '...kkk'],
}
TAB = ['..kkkkkkkkkkkkkk', '.khhhhhhhhhhhhhh', 'khaaaaaaaaaaaaaa'] + ['kaaaaaaaaaaaaaaa'] * 6 + ['kdaaaaaaaaaaaaaa', '.kdddddddddddddd', '..kkkkkkkkkkkkkk']
ICOL = dict(r=12, g=14, y=11, w=3, b=5, n=9, k=1)


def bubble(sh, x, y, rows):
    d = sh.draw()
    d.rounded_rectangle([x, y, x + 15, y + 11], 3, fill=2, outline=1)
    d.polygon([(x + 5, y + 11), (x + 9, y + 11), (x + 6, y + 15)], fill=1)
    d.polygon([(x + 6, y + 10), (x + 8, y + 10), (x + 6, y + 13)], fill=2)
    for j, r in enumerate(rows):
        for i, c in enumerate(r):
            if c != '.':
                sh.px(x + 8 - len(r) // 2 + i, y + 3 + j, ICOL[c])


def mallow(sh, x, y, body, shade, hi, spots=()):
    """a fat marshmallow, 13x12"""
    d = sh.draw()
    d.rounded_rectangle([x + 1, y + 2, x + 14, y + 13], 4, fill=1)
    d.rounded_rectangle([x + 2, y + 3, x + 13, y + 12], 3, fill=body)
    if body == 10:                           # charred: only its rim still glows
        d.rounded_rectangle([x + 1, y + 2, x + 14, y + 13], 4, outline=7)
        d.rounded_rectangle([x + 2, y + 3, x + 13, y + 12], 3, fill=body, outline=1)
        for px, py, c in spots:
            d.rectangle([x + px, y + py, x + px + 1, y + py], fill=c)
        return
    d.line([x + 4, y + 12, x + 11, y + 12], fill=shade)
    d.line([x + 13, y + 6, x + 13, y + 10], fill=shade)
    d.line([x + 3, y + 11, x + 12, y + 11], fill=shade)
    d.line([x + 4, y + 4, x + 8, y + 4], fill=hi)
    d.line([x + 3, y + 5, x + 4, y + 5], fill=hi)
    for px, py, c in spots:
        d.rectangle([x + px, y + py, x + px + 1, y + py], fill=c)


RABBIT = [
    ['................', '..........ww....', '..........www...', '..........wpw...', '...........wpw..', '...........www..',
     '...ww....wwwww..', '..wwwwwwwwwkwww.', '.wwwwwwwwwwwwwp.', '.wwwwwwwwwwwww..', 'wwwwwwwwwwwww...', '.sswwwwwwwss....',
     '..sss.....ss....', '.ww........ww...', '................', '................'],
    ['................', '................', '.......www......', '......wppww.....', '.......wwwww....', '.........wwwww..',
     '..ww....wwwkwww.', '.wwwwwwwwwwwwwp.', 'wwwwwwwwwwwwww..', '.wwwwwwwwwwww...', '.swwwwwwwwws....', 'sss......sss....',
     'ww.........ww...', '................', '................', '................'],
]


def build_props():
    sh = Sheet(256)
    d = sh.draw()
    cells = [(96 + 16 * (i % 2), 16 * (i // 2)) for i in range(28)] + [(16 * (i % 8), 224 + 16 * (i // 8)) for i in range(4, 16)]    # (0-63, 224 is your head's)
    it = iter(cells)
    names = {}

    def cell(name):
        names[name] = next(it)
        return names[name]
    # the bonfire
    fr = flames(base=9, foot=2)
    for k, a in enumerate(fr):
        ox, oy = (k % 2) * 48, 80 + (k // 2) * 48
        logs(d, ox, oy, False)
        for y in range(48):
            for x in range(48):
                if a[y, x]:
                    sh.px(ox + x, oy + y, int(a[y, x]))
        logs(d, ox, oy, True)
        sh.obj('flame%d' % k, ox, oy, 48, 48, 24, 46)
    # marshmallow, five ways
    mallow(sh, *cell('mal0'), 2, 3, 2)
    mallow(sh, *cell('mal1'), 4, 5, 2, [(6, 7, 5), (10, 9, 5)])
    mallow(sh, *cell('mal2'), 6, 7, 11, [(5, 8, 7), (10, 7, 7)])
    mallow(sh, *cell('mal3'), 8, 9, 7, [(5, 7, 9), (9, 9, 9), (10, 6, 9)])
    mallow(sh, *cell('mal4'), 10, 1, 8, [(5, 7, 12), (9, 9, 7), (10, 6, 12)])
    # the moment itself: it shines
    x, y = cell('malp')
    mallow(sh, x, y, 11, 6, 2, [(5, 8, 6), (10, 7, 6), (5, 6, 2), (7, 6, 2)])
    # burning sugar: blue, so it shows against the bonfire
    small = flames(4, 16, 16, 15, 7.4, seed=5, base=1)
    blue = {2: 9, 3: 15, 4: 15, 5: 15, 6: 2, 7: 2, 8: 11}
    for k in range(1):                       # (the other one is this one flipped)
        x, y = cell('burn%d' % k)
        a = small[k * 2]
        for yy in range(16):
            for xx in range(16):
                if a[yy, xx] > 2:
                    sh.px(x + xx, y + yy, blue[int(a[yy, xx])])
        sh.outline(x, y, 16, 16)
    for n in ICON:
        bubble(sh, *cell(n), ICON[n])
    x, y = cell('tab')                       # half of the tab points are lost on (in the fire's colours, as they'll be)
    for j, row in enumerate(TAB):
        sh.ascii(x, y + 2 + j, [row], dict(k=13, h=12, a=1, d=15))
    for k, rows in enumerate(RABBIT):
        x, y = cell('rab%d' % k)
        sh.ascii(x, y, rows, dict(w=2, p=12, k=1, s=3))
        sh.outline(x, y, 16, 16)
    # a finished s'more
    x, y = cell('smorebig')
    d.rounded_rectangle([x + 1, y + 2, x + 14, y + 6], 1, fill=5, outline=1)
    d.rectangle([x + 1, y + 6, x + 14, y + 8], fill=2)
    d.rectangle([x + 2, y + 8, x + 13, y + 9], fill=9)
    d.rounded_rectangle([x + 1, y + 9, x + 14, y + 13], 1, fill=5, outline=1)
    for i in range(3):
        d.point((x + 4 + i * 4, y + 4), fill=9)
        d.point((x + 4 + i * 4, y + 11), fill=9)
    # dropped in the dirt
    x, y = cell('splat')
    d.ellipse([x + 1, y + 7, x + 14, y + 14], fill=1)
    d.ellipse([x + 2, y + 8, x + 13, y + 13], fill=3)
    d.ellipse([x + 4, y + 8, x + 10, y + 11], fill=2)
    for px, py in ((3, 11), (7, 10), (11, 11), (8, 12), (5, 9)):
        d.point((x + px, y + py), fill=9)
    # a cough
    for k, bl in enumerate((((4, 10, 2.2), (8, 7, 1.6), (9, 11, 1.2)), ((3, 11, 2.0), (8, 6, 3.0), (12, 11, 2.0), (13, 3, 1.2)))):
        x, y = cell('puff%d' % k)
        for bx, by, br in bl:
            d.ellipse([x + bx - br, y + by - br, x + bx + br, y + by + br], fill=14 if k else 3)
            d.ellipse([x + bx - br, y + by - br, x + bx + br - 1, y + by + br - 1], fill=3 if k else 2)
    # a hot spot: the coals flaring at the ring's edge, 32 wide
    flare = flames(4, 32, 16, 12.5, 10, seed=11, base=4, foot=2, ragged=1.4,
                   tongues=((-.2, .5, 1, 0, 1), (-.95, .36, .62, 2.1, 1), (.55, .42, .8, 4.0, 1), (1.05, .3, .5, 1.0, 1)))
    for k in range(2):
        for q in range(2):
            x, y = cell('hot%d_%d' % (k, q))
            for j in range(16):
                for i in range(16):
                    if flare[k * 2][j, i + q * 16]:
                        sh.px(x + i, y + j, int(flare[k * 2][j, i + q * 16]))
    # a shadow, thrown to the right: feet at column 8
    for q in range(2):
        x, y = cell('shade%d' % q)
        for j in range(9):
            for i in range(16):
                u = i + q * 16
                w_ = 3.4 - max(0, u - 9) * .06
                if ((u - 9) / 8.) ** 2 + ((j - 4) / 3.4) ** 2 < 1 or (8 < u < 30 - abs(j - 4) * 1.6 and abs(j - 4) < w_ + .4):
                    sh.px(x + i, y + j, 1)
    # the last of the fire
    low = flames(2, 32, 32, 18, 9, seed=9, base=8, foot=2)
    lowc = [cell('low0_%d' % q) for q in range(4)]
    for k in range(1):                       # (the other one is this one flipped)
        t = Image.new('P', (48, 48), 0)                # it leaps from behind the logs in the picture
        logs(ImageDraw.Draw(t), 0, 0, True)
        body = np.array(t)[16:48, 8:40] > 0
        body = body | body[:, ::-1]
        im = Image.fromarray(np.where(body, 0, low[k]).astype(np.uint8), 'P')
        for q in range(4):
            sh.img.paste(im.crop((q % 2 * 16, q // 2 * 16, q % 2 * 16 + 16, q // 2 * 16 + 16)), lowc[k * 4 + q])
    # 8x8 bits
    bits = []
    for n in range(10):
        x, y = cell('bits%d' % n)
        bits += [(x, y), (x + 8, y), (x, y + 8), (x + 8, y + 8)]
    bi = iter(bits)
    tiles = {}

    def bit(name):
        x, y = next(bi)
        tiles[name] = (y // 8) * 16 + x // 8
        return x, y
    for ch in '0123456789+-':
        x, y = bit('dig' + ch)
        for j, r in enumerate(DIG[ch].split()):
            for i, c in enumerate(r):
                if c == '#':
                    sh.px(x + 1 + i, y + 1 + j, 2 if j < 5 else 4)
        sh.outline(x, y, 8, 8)
    for k, pts in enumerate(([(3, 3, 8), (4, 3, 7), (3, 4, 7), (4, 4, 5)], [(3, 3, 6), (4, 4, 4)], [(3, 3, 3)])):
        x, y = bit('spark%d' % k)
        for px, py, c in pts:
            sh.px(x + px, y + py, c)
    x, y = bit('tear')
    for px, py, c in ((3, 1, 15), (3, 2, 15), (2, 3, 15), (3, 3, 2), (4, 3, 15), (2, 4, 15), (3, 4, 15), (4, 4, 15), (3, 5, 15)):
        sh.px(x + px, y + py, c)
    x, y = bit('drop')
    for px, py, c in ((3, 3, 15), (4, 3, 2), (3, 4, 15), (4, 4, 15)):
        sh.px(x + px, y + py, c)
    for k in range(17):                      # eight along, k down; then k = 16-n across, eight down
        x, y = bit('stk%d' % k)
        for t in range(8):
            o = int((t + .5) * min(k, 16 - k) / 8)
            for e, c in ((1, 9), (0, 5)):
                px, py = (t, o + e) if k <= 8 else (o + e, t)
                if px < 8 and py < 8:
                    sh.px(x + px, y + py, c)
    # the coals' flare on its way up or down: two sizes of single lick
    for k, rows in enumerate((['...3....', '...43...', '..354...', '.346533.', '.4568543', '35788654', '35788653', '.366653.'],
                              ['........', '........', '........', '...3....', '..354...', '..3653..', '.367643.', '..3663..'])):
        x, y = bit('lick%d' % k)
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != '.':
                    sh.px(x + i, y + j, int(ch))
    for k, r in enumerate((3, 2)):            # sparkles, with an edge so they show against the fire
        x, y = bit('twk%d' % k)
        for q in range(-r, r + 1):
            sh.px(x + 3 + q, y + 3, 11 if abs(q) > 1 else 2)
            sh.px(x + 3, y + 3 + q, 11 if abs(q) > 1 else 2)
        sh.outline(x, y, 8, 8)
    # the fire's own things, in the order its palette stands in
    to = np.array([FIRE_AS.get(i, i) for i in range(16)], np.uint8)
    a = np.array(sh.img)
    a[80:224, :96] = to[a[80:224, :96]]
    for n, (x, y) in names.items():
        if n[:3] in ('hot', 'low'):
            a[y:y + 16, x:x + 16] = to[a[y:y + 16, x:x + 16]]
    for n, t in tiles.items():
        if n[:5] == 'spark' or n[:4] == 'lick':
            x, y = t % 16 * 8, t // 16 * 8
            a[y:y + 8, x:x + 8] = to[a[y:y + 8, x:x + 8]]
    sh.img.putdata(a.reshape(-1).tolist())
    inc = ['T_%s = %d' % (k.upper().replace('+', 'P').replace('-', 'M'), v) for k, v in tiles.items()]
    inc += ['T_%s = %d' % (k.upper(), (y // 8) * 16 + x // 8) for k, (x, y) in names.items()]
    return sh, inc


# ---- packing -------------------------------------------------------------------
def lz(data):
    """bytes -> token stream for ev_fire.s's lz_*: 1-127 = that many literals,
    128+n = copy n+3 from a 16-bit distance back, 0 = end"""
    data = bytes(data)
    n = len(data)
    head, prev = {}, [0] * n
    o, lit, i = bytearray(), bytearray(), 0

    def flush():
        for k in range(0, len(lit), 127):
            c = lit[k:k + 127]
            o.append(len(c))
            o.extend(c)
        lit.clear()

    def best(i):
        bl, bd, j, tries = 0, 0, head.get(data[i:i + 3], -1), 0
        while j >= 0 and tries < 96:
            m = 0
            while m < 130 and i + m < n and data[j + m] == data[i + m]:
                m += 1
            if m > bl:
                bl, bd = m, i - j
            j = prev[j]
            tries += 1
        return bl, bd

    def put(i):
        k = data[i:i + 3]
        prev[i] = head.get(k, -1)
        head[k] = i
    while i < n:
        bl, bd = best(i)
        if bl >= 4 and i + 1 < n:
            put(i)
            b2, _ = best(i + 1)
            if b2 > bl + 1:
                lit.append(data[i])
                i += 1
                continue
            flush()
            o.append(128 + bl - 3)
            o += bytes((bd & 255, bd >> 8))
            for q in range(i + 1, i + bl):
                put(q)
            i += bl
        else:
            put(i)
            lit.append(data[i])
            i += 1
    flush()
    o.append(0)
    return bytes(o)


# ---- numbers the code needs ------------------------------------------------------
def words(v):
    d = bytearray()
    for q in v:
        q = int(q) & 0xFFFF
        d += bytes((q & 255, q >> 8))
    return bytes(d)


def geometry(hands):
    # the walk, 1024 steps round (screen x, y bytes); 0 = right, 256 = front
    xs = bytes(int(round(CX + WALK_RX * math.cos(i * math.pi / 512))) for i in range(1024))
    # (the far half is flatter: nobody walks up the house)
    fl = lambda ry, a: CY + (ry if math.sin(a) > 0 else BACK_RY) * math.sin(a)
    ys = bytes(int(round(fl(WALK_RY, i * math.pi / 512))) for i in range(1024))
    # the friends' round, 256 steps
    ox = bytes(int(round(CX + SEAT_RX * math.cos(i * math.pi / 128))) for i in range(256))
    oy = bytes(int(round(fl(SEAT_RY, i * math.pi / 128))) for i in range(256))
    # where a marshmallow hangs, over the rim nearest you; and its nudge toward your good arm
    mx = bytes(int(round(CX + 33 * math.cos(i * math.pi / 128))) for i in range(256))
    my = bytes(int(round(CY - 15 + 12 * math.sin(i * math.pi / 128))) for i in range(256))
    mn = bytes(int(round(14 * abs(math.sin(i * math.pi / 128)))) for i in range(256))
    hx_ = bytes(int(round(CX - 16 + 20 * math.cos(i * math.pi / 128))) for i in range(256))
    hy_ = bytes(int(round(CY - 14 + 8 * math.sin(i * math.pi / 128))) for i in range(256))
    # wind: a puff leaves the flames so that it goes through your head
    vx, vy = [], []
    for i in range(256):
        a = i * math.pi / 128
        s = .98 if math.sin(a) > .35 else .89 if math.sin(a) > -.35 else .8
        tx, ty = CX + WALK_RX * math.cos(a), fl(WALK_RY, a) - 35 * s
        dx, dy = tx - CX, ty - 128
        t = max(24., min(46., math.hypot(dx, dy) / 1.05))
        vx.append(round(dx / t * 64))
        vy.append(round(dy / t * 64))
    out('fire_geo.bin', xs + ys + ox + oy + mx + my + mn + words(vx) + words(vy) + hx_ + hy_)
    out('fire_ripple.bin', words(round(1.5 * math.sin(i * math.pi / 32) + .9 * math.sin(i * math.pi * 3 / 64 + 1)) & 0x3FF for i in range(128 + 230)))
    lines = ['; made by tools/art_fire.py', 'FI_ME = %d' % len(ME)]
    lines += ['F_%s = %d' % (n.upper(), i) for i, (n, _, _) in enumerate(ME)]
    lines += ['G_%s_%s = %d' % (w.upper(), n.upper(), i) for i, (w, n, _, _) in enumerate(PLACES)]
    seats = ['SEAT%d_X = %d\nSEAT%d_Y = %d' % (i, c[0], i, c[1]) for i, c in enumerate(SEATS)]
    lines += seats + ['PIT_X = %d' % CX, 'PIT_Y = %d' % CY]
    out('fire_geo.inc', '\n'.join(lines + ['']).encode())
    t = ['hand_x: .byte ' + ','.join(str(h[0] & 255) for h in hands), 'hand_y: .byte ' + ','.join(str(h[1] & 255) for h in hands)]
    out('fire_tab.inc', '\n'.join(t + ['']).encode())


def blocks_of(f):
    """a frame of you -> [(x, y, 16x16)], what goes over your face first, and how many of those there are"""
    o = []
    if f['front'] is not None:
        px, py = f['pin']
        z = np.zeros((48, 32), bool)
        for i in range(len(C.CAST)):                     # (as much of the arm as anybody's head could cover)
            h = np.pad(HEADSHOTS[i, f['look'], f['size']] > 0, 48)
            z |= h[48 + 27 - py:, 48 + 20 - px:][:48, :32]
        a = np.where(z, f['front'], 0).astype(np.uint8)
        o += [(x, y, cut(a, x, y)) for x, y in in_blocks(a, 1)]
    n = len(o)
    return o + [(x, y, cut(f['pic'], x, y)) for x, y in in_blocks(f['pic'], 6 - n)], n


HEADSHOTS = {}


def me_data(me):
    """your body: its 16x16s (each frame's top halves, then its bottom ones), and where they go"""
    raw, src, num, xy, yx, pin = bytearray(), [], [], [], [], []
    for f in me:
        bl, n = blocks_of(f)
        src.append(len(raw))
        num.append(len(bl) * 256 + n)
        for half in (0, 8):
            for _, _, b in bl:
                for q in (0, 8):
                    raw += tile_bytes(b[half:half + 8, q:q + 8].reshape(-1).tolist(), 4)
        at = [((y - 48) * 256 + x - 16, (y - 48) * 256 - (x - 16) - 16) for x, y, _ in bl] + [(0, 0)] * (6 - len(bl))
        xy += [q[0] for q in at]
        yx += [q[1] for q in at]
        px, py = f['pin']
        k = f['size'] * len(HEAD_POSES) + HEAD_POSES.index(f['look'])
        pin.append(((py - 48) * 256 + px - 16, (py - 48) * 256 - (px - 16), k))
    w = lambda name, v: '%s: .word %s' % (name, ', '.join('$%04X' % (int(q) & 0xFFFF) for q in v))
    out('fire_me.inc', '\n'.join(['; made by tools/art_fire.py: you, frame by frame', 'ME_BYTES = %d' % len(raw), 'NHEADS = %d' % NHEADS, w('me_src', src), w('me_num', num), w('me_xy', xy), w('me_yx', yx),
                                  w('me_pin', [p[0] for p in pin]), w('me_nip', [p[1] for p in pin]), w('me_look_', [p[2] for p in pin]), '']).encode())
    return bytes(raw)


def head_data(i):
    """person i's head, every way they hold it by the fire: where it goes, and tiles (24 rows' worth: the fourth 8 are blank)"""
    tab, raw = [], bytearray()
    for size in range(2):
        for look in HEAD_POSES:
            if (i, look, size) not in HEADSHOTS:
                continue
            a = HEADSHOTS[i, look, size]
            ys, xs = np.nonzero(a)
            x, y = int(xs.min()), int(ys.min())
            w, h = int(xs.max()) + 1 - x, int(ys.max()) + 1 - y
            assert w <= 32 and h <= 24, (i, look, w, h)
            a = np.pad(a[y:y + h, x:x + w], ((0, 24 - h), (0, 32 - w)))
            t = [[tile_bytes(a[r * 8:r * 8 + 8, c * 8:c * 8 + 8].reshape(-1).tolist(), 4) for c in range(4)] for r in range(3)]
            raw += b''.join(t[0] + t[2] + t[1])
            tab += [(y - 27) * 256 + x - 20, (y - 27) * 256 - (x - 20) - 16, (w > 16) * 1]
    assert len(tab) == 3 * NHEADS
    return words(tab) + bytes(raw)


NHEADS = 2 * len(HEAD_POSES) - 1


def people():
    """everybody: you, a body and 24 heads for it; and round the fire, 24 friends each in the place that suits them"""
    from concurrent.futures import ProcessPoolExecutor
    keys = [(i, look, size) for i in range(len(C.CAST)) for look in HEAD_POSES for size in range(2) if not (size and look == 'nap')]
    crew = [(i, r) for i in range(len(C.CAST)) for r in ROLES if i in CREW[r]]
    with ProcessPoolExecutor() as ex:
        HEADSHOTS.update(zip(keys, ex.map(_head, [(i, look, HS[size]) for i, look, size in keys], chunksize=16)))
        crew = list(ex.map(_friend, crew))
    me = me_frames()
    raw = me_data(me)
    assert len(raw) + 20 * 768 + NHEADS * 390 <= 0xD800, len(raw)
    blobs = [('heads', i, lz(head_data(i))) for i in range(24)] + [('crew', i, lz(b''.join(frame_tiles(a) for a in crew[i][1]))) for i in range(24)]
    bank, at = [bytearray() for _ in range(4)], {}
    for k, i, z in sorted(blobs, key=lambda b: -len(b[2])):
        b = next(n for n in range(4) if len(bank[n]) + len(z) <= 32768)
        at[k, i] = b, len(bank[b])
        bank[b] += z
    for n in range(4):
        out('fire_heads%d.bin' % n, bytes(bank[n]))
    t = ['; made by tools/art_fire.py: whose is where']
    for k in ('heads', 'crew'):
        t += ['at_%s: .word %s' % (k, ', '.join('$%04X' % (0x8000 + at[k, i][1]) for i in range(24))), 'in_%s: .byte %s' % (k, ', '.join(str(at[k, i][0]) for i in range(24)))]
    t += ['crown: .byte ' + ', '.join(str(crown(i) * 2) for i in range(24))]
    t += ['crew_who: .byte ' + ', '.join(str(i) for r in ROLES for i in CREW[r])]
    out('fire_who.inc', '\n'.join(t + ['']).encode())
    out('fire_crew_pal.bin', b''.join(bytes(pal_bytes(p, 16)) for p, _ in crew))
    return me, raw, 'heads %s' % '+'.join(str(len(b)) for b in bank)


def build():
    me, raw, said = people()
    sh, inc = build_props()
    sp = lz(raw)
    out('fire_frames.lz', sp)
    pr = lz(sh.tiles())
    out('fire_props.lz', pr)
    out('fire_meta.inc', ('\n'.join(inc) + '\n' + sh.meta_inc()).encode())
    pal = [hexrgb(FIRE_PAL[FIRE_OLD[i]]) for i in range(16)], [hexrgb(c) for c in PROP_PAL]
    out('fire_spr_pal.bin', b''.join(bytes(pal_bytes(p, 16)) for p in pal))
    # the scene
    amb, fire, weight = paint_scene()
    ix, lab, pa, pf = fit2(amb, fire, weight, NPAL)
    pa, pf = one_ground(ix, lab, amb, CALM, pa, pf)
    # the scene has the 768 tiles below $3000; the smoke's strips have the rest
    ix = reduce_tiles(ix, lab, pals_at(pa, pf, .8), 764)
    ts = TileSet(4)
    rows = convert(ix, np.where(lab == 4, 5, lab), 2, ts)
    sd = ts.data()
    first = len(sd) // 32
    assert first <= 768, first
    bg = lz(sd)
    out('fire_tiles.lz', bg)
    # line 223 comes from a 29th row (BG lines start at 1): the last one again, upside down
    mp = b''.join(words(r) for r in rows) + words(w ^ 0x8000 for w in rows[27]) + bytes(3 * 64)
    mz = lz(mp)
    out('fire_map.lz', mz)
    draws, room = smoke_data(), 32768 - len(sp) - 16       # as much as fits after the people, the rest after the scene
    n = next(n for n in range(len(draws) - 1, 0, -1) if len(lz(b''.join(draws[:n]))) <= room)
    pz = [lz(b''.join(draws[:n])), lz(b''.join(draws[n:]))]
    for v, z in enumerate(pz):
        out('fire_puff%d.lz' % v, z)
    assert len(bg) + len(pr) <= 32768
    # palettes, the fire at 16 heights: 5 of the scene each; then the smoke's
    d = bytearray()
    for i in range(LEVELS):
        k = AMB_FIRE + (1.18 - AMB_FIRE) * i / (LEVELS - 1)
        for p in pals_at(pa, pf, k):
            d += pal_bytes(p, 16)
    d += pal_bytes(smoke_pal(), 16)
    out('fire_pal.bin', d)
    geometry([f['hand'] for f in me])
    out('fire_vram.inc', ('SCENE_BYTES = %d\n' % (first * 32)).encode())
    for k in (0.1, 1.1):
        preview(render_ix(ix, lab, pals_at(pa, pf, k)), 'fire_scene_%d.png' % (k * 10), 3)
    pv = Image.new('RGBA', (256, 256), (96, 56, 40, 255))
    pv.alpha_composite(render(sh, (0, 80, 96, 144), [FIRE_PAL[j] for j in FIRE_OLD]), (0, 80))
    for y in range(0, 256, 8):
        for x in range(0, 128, 8):
            if not (x < 96 and y < 224):
                pv.alpha_composite(render(sh, (x, y, 8, 8), PROP_PAL), (x, y))
                pv.alpha_composite(render(sh, (x, y, 8, 8), [FIRE_PAL[j] for j in FIRE_OLD]), (x + 128, y))
    preview(pv, 'fire_props.png', 4)
    return '%d tiles, lz: tiles %d map %d props %d you %d/%d, smoke %s, ' % (first, len(bg), len(mz), len(pr), len(sp), len(raw), '+'.join(str(len(z)) for z in pz)) + said


if __name__ == '__main__':
    print(build())
