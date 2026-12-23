"""SPF Colin: a huge pale face, a bright orange bottle and a lot of cream.

BG2  the lane, repainted as a cartoon afternoon (static)
BG1  Colin: head, neck and T-shirt. The skin is a block of tiles that are never
     shared (CW x CH cells, first tile CANVAS), so the game can paint on them:
     colour 2/3 = wet cream, 4 = rubbed in, 8..14 = bare skin of zone 0..6
     (their colours burn one by one). ev_sun.s keeps a copy in WRAM.
OBJ  everything that moves on the face: eyes, brows, nose, mouth, props.

Colin is made up. Nobody is this pale."""
import math
import os
import random
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from snes import TileSet, tile_bytes, map_bytes, pal_bytes, hexrgb, snap, out, BUILD
import px
from paint import fit_tiles, reduce_tiles, convert, few_colours, render as render_bg
import figure
import cast
import headkit as K_
from art_badm import eye_to_eye, smile
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'art', 'photos'))
import brush  # noqa: E402  (the title pictures' brushes)

K = 8                                   # supersampling
OUT8 = lambda v: int(round(v * K))

# ---- geometry shared with ev_sun.s (written to sun_meta.inc) ---------------
CX = 128                                # head centre in the BG1 picture
CHIN = 197                              # source row of the chin
ZN = ('forehead', 'cheek l', 'cheek r', 'chin', 'ear l', 'ear r', 'neck')
Z_FORE, Z_CHKL, Z_CHKR, Z_CHIN, Z_EARL, Z_EARR, Z_NECK = range(7)
Z_FREE, Z_HAIR, Z_OFF = 8, 9, 255
EYE_DX, EYE_Y = 27, 109                 # eye centres: CX -+ DX
NOSE_Y, MOUTH_Y, BROW_Y = 134, 167, 87

INK = '#281a34'
_rgb = lambda *c: [(0, 0, 0)] + [hexrgb(v) for v in c]
#           ink   cream              covered: light pink rose mauve            bare                                      burnt
# 2 3: wet cream goes on icy blue (white is what's been rubbed in, and pink is what's left)
FACE = _rgb(INK, '#b4ecff', '#3c94e0', '#ffffff', '#e8e4f8', '#c8c4f0', '#a098d8', '#fff0d8', '#f8ccb8', '#f0a498', '#c07c90',
            '#ffc098', '#f88468', '#e84c48', '#a82850')
BEARD = _rgb(INK, '#b4ecff', '#3c94e0', '#f8f8ff', '#d8d4f0', '#e8e0d8', '#c0a8b0', '#f8ccb8', '#f0a498', '#e0a860', '#b06c40',
             '#f88468', '#e84c48', '#e89040', '#a04028')
# (8 and 11-15 are for the A-frame, which borrows this palette: fit_backdrop)
HAIR = _rgb(INK, '#f8e0a0', '#e0a860', '#c88850', '#b06c40', '#683c50', '#140e22', '#4890e8', '#3c3a5c', '#6078a8', '#a0c0e0',
            '#ffffff', '#b0c0e8', '#185850', '#509840')


class Cell:
    """An index picture drawn at K times its size, then voted down."""

    def __init__(self, w, h, ox=0, oy=0):
        self.w, self.h, self.ox, self.oy = w, h, ox, oy
        self.im = Image.new('P', (w * K, h * K), 0)
        self.d = ImageDraw.Draw(self.im)

    def P(self, pts):
        return [((x + self.ox) * K, (y + self.oy) * K) for x, y in pts]

    def poly(self, pts, c):
        self.d.polygon(self.P(pts), fill=c)

    def ell(self, x, y, rx, ry, c, rot=0):
        n = 60
        a = math.radians(rot)
        self.poly([(x + rx * math.cos(t) * math.cos(a) - ry * math.sin(t) * math.sin(a),
                    y + rx * math.cos(t) * math.sin(a) + ry * math.sin(t) * math.cos(a))
                   for t in (2 * math.pi * i / n for i in range(n))], c)

    def line(self, pts, c, w=1.4):
        p = self.P(pts)
        self.d.line(p, fill=c, width=int(w * K), joint='curve')
        r = w * K / 2
        for x, y in (p[0], p[-1]):
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=c)

    def curve(self, pts, c, w=1.4, n=24):
        """a smooth line through the points (Catmull-Rom)"""
        self.line(smooth(pts, n), c, w)

    def blob(self, pts, c, n=12):
        """a smooth closed shape through the points"""
        self.poly(smooth(list(pts), n, True), c)

    def rect(self, x0, y0, x1, y1, c, r=0):
        a = self.P([(x0, y0), (x1, y1)])
        self.d.rounded_rectangle([a[0][0], a[0][1], a[1][0] - 1, a[1][1] - 1], int(r * K), fill=c)

    def done(self, outline=1, thin=()):
        """majority vote; `thin` colours count extra so fine lines survive"""
        a = np.asarray(self.im, np.uint8)
        b = a.reshape(self.h, K, self.w, K).swapaxes(1, 2).reshape(self.h, self.w, K * K)
        n = np.stack([(b == c).sum(-1) for c in range(16)], -1).astype(float)
        solid = n[..., 1:].sum(-1) >= K * K / 2
        n[..., 1] *= 1.35
        for c in thin:
            n[..., c] *= 1.6
        o = np.where(solid, n[..., 1:].argmax(-1) + 1, 0).astype(np.uint8)
        if outline:
            m = o > 0
            e = np.zeros_like(m)
            e[1:] |= m[:-1]
            e[:-1] |= m[1:]
            e[:, 1:] |= m[:, :-1]
            e[:, :-1] |= m[:, 1:]
            o[e & ~m] = outline
        return o


def smooth(p, n=12, closed=False):
    q = []
    N = len(p)
    for i in range(N if closed else N - 1):
        g = (lambda j: p[j % N]) if closed else (lambda j: p[max(0, min(N - 1, j))])
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for s in range(n):
            t = s / n
            q.append(tuple(.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t
                                 + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)))
    if not closed:
        q.append(tuple(p[-1]))
    return q


def mask(fn, w=256, h=256):
    c = Cell(w, h)
    fn(c)
    a = np.asarray(c.im, np.uint8).reshape(h, K, w, K).swapaxes(1, 2).reshape(h, w, K * K)
    return (a > 0).sum(-1) >= K * K / 2


def grow(m, r=1):
    o = m.copy()
    for _ in range(r):
        n = o.copy()
        n[1:] |= o[:-1]
        n[:-1] |= o[1:]
        n[:, 1:] |= o[:, :-1]
        n[:, :-1] |= o[:, 1:]
        o = n
    return o


# ---- Colin's head -----------------------------------------------------------
# One sun, upper right. Skin is a four-step ramp (cream light, pink, rose,
# mauve) held in colour bits 0-1, so the same form reads whether a pixel is bare
# (8+), burnt (12+) or covered (4+): the game only ever changes bits 2 and 3.
# Tiles with hair or beard in them use a second palette whose four steps are
# pink, rose, straw and ginger.
HL, BASE, ROSE, MAUVE, STRAW, GINGER, INKC, HAIRZ = 1, 2, 3, 4, 5, 6, 7, 8
SKIN_STEP = {HL: 0, BASE: 1, ROSE: 2, MAUVE: 3, STRAW: 2, GINGER: 3}
BEARD_STEP = {HL: 0, BASE: 0, ROSE: 1, MAUVE: 1, STRAW: 2, GINGER: 3}


def halfw(y):
    """half the width of the face at row y: a broad, sturdy rounded square"""
    if y < 104:
        return 58 * max(0, 1 - ((104 - y) / 56) ** 2.7) ** .40
    if y < 150:
        return 58 + 3.2 * math.sin((y - 104) / 46 * math.pi)          # full cheeks
    return 58 * max(0, 1 - ((y - 150) / 48) ** 2.6) ** .46


def tufts(edge, n, length, seed, w=2.2, dirx=0.0):
    """short brush strokes along an edge line -> polygons (a hair edge, not dots)"""
    r = random.Random(seed)
    p = smooth(edge, 16)
    o = []
    for i in range(n):
        x, y = p[int((i + .5) / n * (len(p) - 1))]
        L = length * r.uniform(.6, 1.25)
        x += r.uniform(-.8, .8)
        o.append([(x - w * .6, y + 1.5), (x + w * .6, y + 1.5), (x + dirx * L + r.uniform(-.6, .6), y - L)])
    return o


def head():
    """-> tone per pixel (HL..GINGER, INKC, 0 = nothing), zone per pixel, hair /
    shirt picture (HAIR palette)"""
    y, x = np.mgrid[0:256, 0:256]
    X = CX
    side = [(X + halfw(v), v) for v in np.linspace(48.4, CHIN, 70)]
    face = mask(lambda c: c.poly([(2 * X - a, b) for a, b in side] + side[::-1], 1))
    t = np.zeros((256, 256), np.uint8)
    zone = np.full((256, 256), Z_OFF)

    def lay(m, tone, where=None):
        t[m & (where if where is not None else t > 0)] = tone

    # ---- neck and the shirt's neckline
    neck = mask(lambda c: c.poly(smooth([(X - 42, 166), (X - 41, 190), (X - 45, 214), (X - 40, 234), (X + 40, 234), (X + 45, 214), (X + 41, 190), (X + 42, 166)], 8), 1))
    t[grow(neck)] = INKC
    t[neck] = BASE
    zone[neck] = Z_NECK
    lay(mask(lambda c: c.blob([(X - 46, 160), (X + 34, 160), (X + 40, 186), (X + 24, 203), (X - 6, 211), (X - 26, 219), (X - 46, 230)], 1)), ROSE, neck)
    lay(mask(lambda c: c.blob([(X - 48, 160), (X + 20, 160), (X + 18, 196), (X - 10, 204), (X - 30, 208), (X - 48, 222)], 1)), MAUVE, neck)
    lay(mask(lambda c: c.blob([(X + 22, 212), (X + 34, 200), (X + 39, 206), (X + 34, 216), (X + 24, 220)], 1)), HL, neck)
    # two strokes of throat
    lay(mask(lambda c: (c.curve([(X - 11, 210), (X - 8, 218), (X - 3, 224)], 1, 1.6), c.curve([(X + 13, 206), (X + 9, 216), (X + 4, 223)], 1, 1.6))), MAUVE, neck)

    # ---- ears: small, close to the head
    for s in (-1, 1):
        ear = mask(lambda c: c.blob([(X + s * 55, 108), (X + s * 62, 103), (X + s * 68, 106), (X + s * 69, 115), (X + s * 66, 126), (X + s * 61, 133), (X + s * 55, 131)], 1))
        t[grow(ear)] = INKC
        t[ear] = BASE if s > 0 else ROSE
        zone[ear] = Z_EARL if s < 0 else Z_EARR
        lay(mask(lambda c: c.curve([(X + s * 60, 109), (X + s * 65, 109), (X + s * 65.4, 116), (X + s * 62, 125)], 1, 1.8)), ROSE if s > 0 else MAUVE, ear)
        if s > 0:
            lay(mask(lambda c: c.curve([(X + 62, 105), (X + 66.6, 107), (X + 67.4, 113)], 1, 1.8)), HL, ear)

    # ---- the face, plane by plane
    t[grow(face)] = INKC
    zone[grow(face)] = Z_OFF
    t[face] = BASE
    B = lambda pts, tone: lay(mask(lambda c: c.blob(pts, 1)), tone, face)
    C = lambda pts, tone, w: lay(mask(lambda c: c.curve(pts, 1, w)), tone, face)
    # the side turned from the sun: rose, then mauve, widening round the cheek and jaw
    B([(X - 66, 60), (X - 44, 60), (X - 47, 80), (X - 45, 98), (X - 50, 112), (X - 44, 128), (X - 40, 146), (X - 38, 164), (X - 24, 182),
       (X - 4, 191), (X + 18, 192), (X + 40, 178), (X + 48, 184), (X + 10, 206), (X - 50, 200), (X - 70, 150)], ROSE)
    B([(X - 66, 70), (X - 51, 72), (X - 53, 90), (X - 51, 102), (X - 56, 116), (X - 51, 134), (X - 48, 152), (X - 44, 168), (X - 28, 186),
       (X - 6, 195), (X + 12, 198), (X - 40, 206), (X - 72, 150)], MAUVE)
    # brow ridge: a soft step below the forehead
    B([(X - 46, 97), (X - 30, 91), (X - 13, 95), (X - 8, 102), (X - 11, 114), (X - 16, 123), (X - 28, 128), (X - 41, 124), (X - 46, 110)], ROSE)
    B([(X + 44, 98), (X + 30, 92), (X + 13, 95), (X + 9, 101), (X + 12, 114), (X + 17, 123), (X + 28, 127), (X + 40, 123), (X + 44, 110)], ROSE)
    C([(X - 41, 121), (X - 28, 127.5), (X - 15, 122)], MAUVE, 1.7)
    C([(X + 40, 121), (X + 28, 126.5), (X + 16, 122)], MAUVE, 1.5)
    # corner of the eye socket by the bridge, away from the light
    B([(X - 24, 93.5), (X - 13, 93), (X - 7.4, 97), (X - 7, 106), (X - 9, 118), (X - 10, 124), (X - 11.4, 112), (X - 12.6, 101), (X - 17, 96)], MAUVE)
    # rosy cheeks, high and round
    B([(X - 54, 132), (X - 42, 130), (X - 29, 131.5), (X - 20, 135), (X - 18.6, 140), (X - 23, 146), (X - 28, 153), (X - 38, 160), (X - 52, 154)], ROSE)
    B([(X + 21, 135), (X + 30, 131), (X + 42, 130.4), (X + 51, 133), (X + 52.6, 138), (X + 47.6, 143), (X + 43.4, 149), (X + 37, 154.6), (X + 31, 153), (X + 26.6, 146.6), (X + 21, 141)], ROSE)
    # lights: the big forehead, the sunny cheekbone, a touch on the other one
    B([(X - 6, 74), (X + 4, 72.6), (X + 18, 67), (X + 31, 67), (X + 39, 73), (X + 41, 81), (X + 33, 82), (X + 22, 78), (X + 8, 79), (X - 2, 78.6)], HL)
    B([(X + 28, 131.5), (X + 37, 129), (X + 47, 130), (X + 51, 134), (X + 44, 135.6), (X + 35, 135)], HL)
    B([(X - 40, 131), (X - 30, 130), (X - 21, 134), (X - 25, 137), (X - 34, 135)], BASE)
    # the shadow his nose throws down his left cheek
    B([(X - 12, 138), (X - 18, 146), (X - 20, 153), (X - 8, 155), (X, 150)], MAUVE)
    # smile lines
    C([(X - 18, 146), (X - 25, 153), (X - 28, 161)], MAUVE, 1.8)
    C([(X + 18, 147), (X + 25, 154), (X + 28, 162)], ROSE, 1.8)
    # two worry lines across the forehead
    C([(X - 34, 80), (X - 20, 76), (X - 6, 78)], ROSE, 1.5)
    C([(X - 2, 70.5), (X + 8, 69), (X + 17, 70.5)], BASE, 1.4)

    # ---- beard: a short coat along the jaw, straw in the light, ginger in shade
    outer = [(X + 62, 128)] + [(X + halfw(v) + 1, v) for v in range(132, 197, 6)] + [(X, 200)] + [(X - halfw(v) - 1, v) for v in range(194, 130, -6)] + [(X - 62, 128)]
    inner_l = [(X - 54, 126), (X - 53, 140), (X - 48, 152), (X - 38, 160), (X - 30, 166), (X - 22, 172), (X - 12, 175), (X, 175.5)]
    inner_r = [(2 * X - a, b) for a, b in inner_l]
    beard = mask(lambda c: (c.poly(outer + smooth(inner_l, 8) + smooth(inner_r, 8)[::-1], 1),
                            [c.poly(q, 1) for q in tufts(inner_l[1:], 21, 3.6, 5, 2.6, .25)],
                            [c.poly(q, 1) for q in tufts(inner_r[1:], 21, 3.6, 6, 2.6, -.25)])) & face
    chin_gap = mask(lambda c: (c.blob([(X - 13, 173), (X - 4, 176), (X - 8, 181), (X - 18, 179)], 1), c.blob([(X + 13, 173), (X + 4, 176), (X + 8, 181), (X + 18, 179)], 1)))
    beard &= ~chin_gap
    lip = [(X - 34, 172), (X - 31, 163), (X - 24, 156), (X - 14, 151.5), (X - 4, 150), (X, 151.5), (X + 4, 150), (X + 14, 151.5), (X + 24, 156), (X + 31, 163), (X + 34, 172)]
    mo = mask(lambda c: (c.poly(smooth(lip, 8) + smooth([(X + 25, 176), (X + 24, 168), (X + 16, 161), (X, 159), (X - 16, 161), (X - 24, 168), (X - 25, 176)], 8), 1),
                         [c.poly(q, 1) for q in tufts(lip[1:-1], 15, 2.4, 9, 2.4)])) & face
    hair_f = beard | mo
    t[hair_f] = STRAW
    dark = mask(lambda c: (c.blob([(X - 66, 128), (X - 56, 130), (X - 53, 146), (X - 46, 160), (X - 38, 171), (X - 20, 182), (X, 188), (X + 22, 189), (X + 38, 182),
                                   (X + 46, 186), (X + 20, 206), (X - 50, 206), (X - 70, 160)], 1),
                           c.blob([(X, 153.5), (X - 13, 155), (X - 22, 161), (X - 30, 172), (X - 25, 178), (X - 21, 166), (X - 14, 161), (X, 159.5)], 1),
                           c.blob([(X + 6, 157), (X + 16, 158), (X + 24, 164), (X + 26, 178), (X + 22, 170), (X + 14, 161)], 1)))
    edge_l = [(X - 53, 134), (X - 52, 146), (X - 45, 160), (X - 37, 171), (X - 20, 181), (X, 187), (X + 22, 188), (X + 37, 181)]
    dark |= mask(lambda c: [c.poly(q, 1) for q in tufts(edge_l, 19, 6.5, 21, 4.4, .45)])
    t[hair_f & dark] = GINGER
    # locks: short tapered strokes that follow the growth, light on the shade
    # side and dark on the sunny one, in rows that fan out from the chin
    for (x0, y0, x1, y1, w) in ((-55, 142, -53, 149, 1.6), (-50, 150, -47, 158, 1.7), (-54, 156, -50, 164, 1.6), (-45, 163, -41, 170, 1.8), (-50, 170, -45, 176, 1.6),
                                (-37, 172, -32, 179, 1.8), (-40, 182, -34, 187, 1.6), (-26, 179, -21, 186, 1.8), (-27, 190, -21, 194, 1.4), (-13, 184, -10, 191, 1.8),
                                (3, 188, 4, 195, 1.8), (18, 189, 15, 195, 1.6), (31, 184, 26, 191, 1.6)):
        lay(mask(lambda c: c.poly([(X + x0 - w * .6, y0), (X + x0 + w * .6, y0), (X + x1, y1)], 1)), STRAW, hair_f & dark)
    for (x0, y0, x1, y1, w) in ((55, 140, 53, 147, 1.7), (51, 149, 48, 156, 1.8), (55, 158, 52, 165, 1.7), (46, 159, 42, 166, 1.8), (48, 170, 43, 176, 1.8), (38, 169, 33, 175, 1.8),
                                (29, 176, 25, 182, 1.8), (-34, 164, -32, 169, 1.6), (0, 177, 0, 183, 1.8), (-8, 178, -7, 183, 1.6), (9, 178, 8, 184, 1.6), (18, 178, 15, 185, 1.6)):
        lay(mask(lambda c: c.poly([(X + x0 - w * .6, y0), (X + x0 + w * .6, y0), (X + x1, y1)], 1)), GINGER, hair_f & ~dark)
    # zones
    dith = 0
    ad = np.abs(x - X)
    wy = y + 2.3 * np.sin(x * .33 + .6) + 1.5 * np.sin(x * .81 + 2)      # hand-smeared borders, not ruled ones
    wx = x + 2.4 * np.sin(y * .37 + 1) + 1.6 * np.sin(y * .9 + 2)
    z = np.where(wy < 92 + 8 * np.minimum(1, ((ad - 27) / 28.) ** 2), Z_FORE,
                 np.where(wy > 171 + 24 * (ad / 50.) ** 3, Z_CHIN, np.where(wx < X, Z_CHKL, Z_CHKR)))
    zone[face] = z[face]

    # ---- hair: tight at the sides, receding corners, a tuft that means well
    H = np.zeros((256, 256), np.uint8)
    cap = mask(lambda c: c.poly([(X + (halfw(max(49, v)) + 2.5) * s, v - 1.5) for s, vs in ((-1, range(112, 48, -4)), (1, range(50, 114, 4))) for v in vs] , 1))
    hl = [(X - 60, 112), (X - 55, 108), (X - 54, 92), (X - 52, 78), (X - 45, 66), (X - 34, 60), (X - 27, 62), (X - 22, 67), (X - 10, 66), (X + 2, 65),
          (X + 12, 63), (X + 18, 58), (X + 28, 56.5), (X + 39, 61), (X + 48, 71), (X + 53, 84), (X + 55, 98), (X + 55, 108), (X + 60, 112)]
    skin_top = mask(lambda c: c.poly(smooth(hl, 6) + [(X + 60, 200), (X - 60, 200)], 1))
    sides = (cap | face) & ~skin_top & (y < 113)
    tuft = mask(lambda c: c.poly(smooth([(X - 27, 63), (X - 31, 54), (X - 28, 45), (X - 20, 38), (X - 8, 33), (X + 4, 33), (X + 13, 37), (X + 9, 38.5), (X + 19, 42),
                                         (X + 26, 49), (X + 21, 49.5), (X + 25, 56), (X + 17, 59), (X + 11, 64), (X, 66.5), (X - 12, 67)], 10, True), 1))
    hair = sides | tuft
    return t, zone, hair, sides, tuft, face, neck, beard | mo


def hairpic(sides, tuft, face):
    """the hair and the black T-shirt, in the HAIR palette:
    1 ink 2-6 hair light..dark 7-11 cloth dark..rim"""
    y, x = np.mgrid[0:256, 0:256]
    X = CX
    h = np.zeros((256, 256), np.uint8)
    hair = sides | tuft
    h[grow(hair)] = 1
    h[sides] = 3
    lay = lambda m, c, w: h.__setitem__(m & w, c)
    B = lambda pts, c, w: lay(mask(lambda q: q.blob(pts, 1)), c, w)
    # cropped sides: darker away from the sun, short strokes, not dots
    lay(x < X - 20, 5, sides)
    B([(X + 30, 52), (X + 44, 57), (X + 54, 70), (X + 60, 90), (X + 56, 90), (X + 48, 72), (X + 38, 62)], 3, sides)
    for i, (a, b, l) in enumerate(((52, 76, 5), (56, 88, 6), (57, 100, 5), (44, 62, 4))):
        lay(mask(lambda q: q.line([(X + a, b), (X + a + 1, b + l)], 1, 1.4)), 5, sides)
        lay(mask(lambda q: q.line([(X - a - 1, b), (X - a - 2, b + l)], 1, 1.4)), 3, sides)
    # the tuft: a wave combed up and over, three locks
    h[tuft] = 4
    B([(X - 31, 60), (X - 30, 50), (X - 22, 45), (X - 17, 52), (X - 20, 60), (X - 12, 68), (X - 28, 68)], 5, tuft)
    B([(X - 14, 68), (X - 12, 58), (X - 4, 52), (X - 2, 58), (X - 5, 68)], 5, tuft)
    B([(X + 6, 67), (X + 9, 57), (X + 16, 53), (X + 16, 60), (X + 12, 66)], 5, tuft)
    B([(X - 22, 44), (X - 9, 36), (X + 4, 36), (X + 10, 41), (X, 42), (X - 10, 46), (X - 16, 54), (X - 22, 52)], 3, tuft)
    B([(X - 3, 50), (X + 7, 43), (X + 19, 45), (X + 22, 51), (X + 12, 50), (X + 5, 56), (X - 1, 60)], 3, tuft)
    B([(X - 14, 41), (X - 6, 37), (X + 4, 37), (X - 4, 40), (X - 11, 45)], 2, tuft)
    B([(X + 5, 46), (X + 13, 45), (X + 19, 48), (X + 11, 48.5), (X + 6, 52)], 2, tuft)
    for p in ([(X - 24, 64), (X - 23, 54), (X - 15, 46)], [(X - 8, 65), (X - 6, 55), (X + 2, 48)], [(X + 9, 63), (X + 11, 55), (X + 17, 51)]):
        lay(mask(lambda q: q.curve(p, 1, 1.5)), 6, tuft)

    # ---- the T-shirt: black, so its form is all cool rim light and folds
    sh = mask(lambda c: c.blob([(X - 122, 262), (X - 116, 240), (X - 98, 226), (X - 72, 217), (X - 50, 209), (X - 43, 206), (X - 36, 218), (X - 20, 229), (X, 233),
                                (X + 20, 229), (X + 36, 218), (X + 43, 206), (X + 50, 209), (X + 72, 217), (X + 98, 226), (X + 116, 240), (X + 122, 262)], 1))
    h[grow(sh) & (h == 0)] = 1
    h[sh] = 8
    B([(X + 46, 210), (X + 72, 218), (X + 98, 227), (X + 114, 240), (X + 118, 254), (X + 106, 243), (X + 88, 232), (X + 66, 224), (X + 50, 218)], 9, sh)
    B([(X + 58, 214), (X + 74, 219.5), (X + 96, 228), (X + 108, 236), (X + 94, 230.5), (X + 74, 223), (X + 60, 217.6)], 10, sh)
    B([(X - 122, 262), (X - 116, 240), (X - 104, 232), (X - 106, 246), (X - 98, 262)], 7, sh)
    B([(X - 100, 227), (X - 74, 218), (X - 58, 213), (X - 60, 217), (X - 76, 222), (X - 96, 230)], 9, sh)
    for p, c, w in (([(X - 60, 226), (X - 48, 236), (X - 42, 250)], 7, 3), ([(X - 78, 232), (X - 70, 244), (X - 70, 258)], 7, 3), ([(X + 52, 224), (X + 44, 236), (X + 40, 250)], 7, 3),
                    ([(X + 57, 226), (X + 49, 238), (X + 46, 250)], 9, 2), ([(X + 84, 236), (X + 78, 246), (X + 77, 258)], 7, 3), ([(X + 90, 238), (X + 84, 248)], 9, 2)):
        lay(mask(lambda q: q.curve(p, 1, w)), c, sh)
    # collar: a ribbed band
    col = mask(lambda c: c.line(smooth([(X - 46, 207), (X - 37, 219), (X - 20, 230), (X, 234), (X + 20, 230), (X + 37, 219), (X + 46, 207)]), 1, 6))
    h[grow(col) & (sh | col)] = 7
    h[col] = 8
    lay(mask(lambda c: c.line(smooth([(X + 2, 233), (X + 21, 229), (X + 37, 218), (X + 45, 207)]), 1, 2.2)), 10, col)
    lay(mask(lambda c: c.line(smooth([(X - 40, 215), (X - 20, 229), (X + 2, 233)]), 1, 1.8)), 9, col)
    h[h == 8] = 1                                 # (the cloth is ink: its slot in the palette goes to the scenery)
    return h, sh | col


def head_cells():
    """-> face picture (canvas colours), hair picture, zones, and per cell which
    palette: 's' skin, 'b' skin with hair on it, 'h' hair and cloth, None"""
    t, zone, hair, sides, tuft, face, neck, fuzz = head()
    h, shirt = hairpic(sides, tuft, face)
    t = t.copy()
    y, x = np.mgrid[0:256, 0:256]
    t[shirt] = INKC
    t[grow(shirt) & ~shirt & (t > 0)] = INKC
    # his hair on the skin tiles: two steps of it
    ho = grow(hair)
    t[ho] = INKC
    t[ho & grow(face & ~hair & (t != INKC) & (y < 113), 1) & (y > 50)] = GINGER
    t[hair] = np.where(np.isin(h[hair], (2, 3)), STRAW, GINGER)
    # the sunny side needs no ink: its outline is the skin's own shade
    zone = zone.copy()
    zone[ho | grow(shirt)] = Z_OFF
    zone[hair] = Z_HAIR
    zone[t == INKC] = Z_OFF
    a = np.zeros((256, 256), np.uint8)
    rows = []
    for ty in range(32):
        row = []
        for tx in range(32):
            s = (slice(ty * 8, ty * 8 + 8), slice(tx * 8, tx * 8 + 8))
            q = t[s]
            skin = (zone[s] < 8).any()
            if not (t[s].any() or h[s].any()):
                row.append(None)
                continue
            if not skin:
                row.append('h')
                continue
            fz = np.isin(q, (STRAW, GINGER)).sum()
            k = 'b' if fz > 0 else 's'
            step = BEARD_STEP if k == 'b' else SKIN_STEP
            o = np.zeros((8, 8), np.uint8)
            for tone, v in step.items():
                o[q == tone] = 8 + v
            o[q == INKC] = 1
            o[(q == 0) & (h[s] > 0)] = 1          # (cloth beside skin: the ink)
            a[s] = o
            row.append(k)
        rows.append(row)
    return a, h, zone, rows


def sheen(a, zone, rows):
    """tones 0-3 of skin with cream rubbed in: the face's own light and shade a step whiter,
    a soft gloss on everything that faces the sun, its lower edge drawn out in the streaks
    fingers leave, and a few small glints in the shade"""
    t = np.clip(a.astype(int) - 8, 0, 3)
    R = random.Random(5)
    o = t.copy()
    skin = (a >= 8) & (zone < 8)
    c = Cell(256, 256)
    X = CX
    g = lambda pts: c.blob(pts, 1)
    # gloss: brow, both cheekbones, chin, neck
    g([(X - 8, 66), (X + 14, 61), (X + 40, 63), (X + 52, 74), (X + 50, 86), (X + 30, 84), (X + 6, 78), (X - 14, 76)])
    g([(X - 44, 70), (X - 30, 66), (X - 24, 72), (X - 34, 80), (X - 46, 84), (X - 50, 78)])
    g([(X + 28, 128), (X + 44, 122), (X + 55, 126), (X + 52, 136), (X + 38, 138), (X + 28, 135)])
    g([(X - 48, 126), (X - 34, 129), (X - 24, 128), (X - 22, 134), (X - 34, 138), (X - 48, 134)])
    g([(X - 8, 176), (X + 6, 174), (X + 18, 177), (X + 14, 182), (X, 182)])
    g([(X + 10, 206), (X + 34, 202), (X + 42, 210), (X + 30, 222), (X + 14, 216)])
    # what fingers leave: strokes that hang off the gloss
    for x, y, ln, an in ((48, 88, 13, 100), (38, 88, 18, 104), (26, 84, 12, 100), (12, 79, 14, 98), (-2, 78, 9, 96),
                         (-34, 82, 12, 82), (-44, 86, 16, 86), (50, 137, 15, 108), (42, 139, 20, 110), (33, 138, 11, 104),
                         (-28, 138, 14, 74), (-38, 139, 18, 78), (-46, 135, 14, 82), (-58, 104, 9, 90), (62, 104, 9, 92),
                         (26, 222, 8, 100), (-20, 212, 12, 80), (-34, 208, 9, 80)):
        t_ = math.radians(an)
        dx, dy = math.cos(t_) * ln, math.sin(t_) * ln
        c.line([(X + x, y), (X + x + dx, y + dy)], 1, 2)
        c.line([(X + x, y - 3), (X + x + dx * .5, y + dy * .5)], 1, 3.2)
    m = c.done(outline=0) > 0
    o[m & skin & (t == 1)] = 0
    o[m & skin & (t == 2)] = 1
    o[m & skin & (t == 3)] = 2
    # glints
    for x, y in ((-52, 96), (-20, 70), (-6, 92), (-50, 118), (-22, 118), (22, 118), (54, 112), (-18, 146), (18, 146), (-54, 146), (56, 150), (-10, 100), (8, 104),
                 (-32, 104), (32, 104), (-44, 160), (46, 160), (-28, 172), (28, 170), (-14, 186), (22, 186), (-40, 214), (0, 206), (44, 98), (-62, 118), (64, 116)):
        x += X
        s = [(0, 0), (1, 0), (1, -1), (2, -1), (0, 1)]
        for i, j in s:
            if skin[y + j, x + i]:
                o[y + j, x + i] = 0
    return o


def face_rgba(a, h, rows, state=None):
    """state: None bare, or an array 0 bare 1 covered 2 burnt 3 wet"""
    im = np.zeros((256, 256, 4), np.uint8)
    P = {'s': np.array(FACE, np.uint8), 'b': np.array(BEARD, np.uint8), 'h': np.array(HAIR, np.uint8)}
    for ty in range(32):
        for tx in range(32):
            k = rows[ty][tx]
            if k:
                s = (slice(ty * 8, ty * 8 + 8), slice(tx * 8, tx * 8 + 8))
                q = (h if k == 'h' else a)[s].copy()
                if state is not None and k != 'h':
                    st, b = state[s], q >= 8
                    q[b & (st == 1)] -= 4
                    q[b & (st == 2)] += 4
                    q[b & (st == 3)] = 2
                    q[b & (st == 4)] = 3
                im[s][..., :3] = P[k][q]
                im[s][..., 3] = np.where(q > 0, 255, 0)
    return Image.fromarray(im)


# ---- backdrop ---------------------------------------------------------------
# The property from the south lawn on a blue May noon: the A-frame up on the left with
# its chairs, the gazebo and the first pond down on the right. One sun, upper right.
BG = {
    # sky, sun
    'k1': '#3078d8', 'k2': '#4890e8', 'k3': '#78b0f0', 'k4': '#a8d0f8', 'W': '#f8f8f8', 'w1': '#d8e8f8', 'w2': '#b0c0e8', 'S2': '#f8f0a0',
    # the far shore and its firs, in haze
    'h1': '#88b0d8', 'c1': '#4878a0', 'c2': '#6898a8', 'c3': '#90b8b0',
    # the near wood: cedars blue in the shade and gold in the sun, maples in new leaf
    't0': '#182850', 't1': '#184858', 't2': '#287050', 't3': '#509840', 't4': '#98c848', 't5': '#d8e878',
    'p1': '#205880',                                # the pond
    # the lawn
    'g0': '#185850', 'g1': '#288040', 'g2': '#50a838', 'g3': '#80c840', 'g4': '#b0e050', 'Y1': '#f8f060', 'Y2': '#f0a828',
    # boards, shingles, glass (Colin's hair and shirt share these), chairs and cans
    'o1': '#f8e0a0', 'o2': '#e0a860', 'o3': '#c88850', 'o4': '#b06c40', 'o5': '#683c50', 'o6': '#281a34', 's1': '#3c3a5c', 's2': '#6078a8', 's3': '#a0c0e0',
    'r1': '#f86868', 'r2': '#d82848', 'r3': '#881848',
}
GROW = {    # shade to sun
    'far': [BG[k] for k in ('c1', 'c2', 'c3', 'h1')],
    'leaf': [BG[k] for k in ('t1', 't2', 't3', 't4', 't5')],
    'pine': [BG[k] for k in ('t0', 't1', 't2', 't2', 't3', 't4')],
    'bark': [BG[k] for k in ('o5', 'c1', 'w2')],
    'grass': [BG[k] for k in ('g0', 'g1', 'g2', 'g3', 'g4')],
}


def backdrop():
    o = np.zeros((224, 256, 3))
    B = brush.Brush(o, BG)                          # (the brushes are lit from the left:
    M = brush.Brush(o[:, ::-1], BG)                 # M paints in a mirror)
    X, Y = B.xx + .5, B.yy + .5
    R = random.Random(9)

    # ---- the sky: high cloud combed away from the sun, rings of light round it
    sx, sy = 226., 46.
    a = np.radians(-24)
    u, v = X * np.cos(a) + Y * np.sin(a), -X * np.sin(a) + Y * np.cos(a)
    n = np.sin(v * .085 + 1.1 * np.sin(u * .017 + 1) + .4) + .55 * np.sin(v * .19 + 1.3 * np.sin(u * .026) + 2.6) + .3 * np.sin(v * .41 + 1.5 * np.sin(u * .04 + 2))
    s = n * .30 + (Y - 88) / 62 + .5 * np.exp(-np.hypot(X - sx, Y - sy) / 40)
    B.tones(np.ones((224, 256), bool), s, (-.62, -.02, .56, 1.1), ('k1', 'k2', 'k3', 'k4', 'w1'))
    d = np.hypot(X - sx, (Y - sy) * 1.04)
    for r, c in ((31, 'k3'), (22, 'k4'), (15.5, 'w1'), (11, 'S2'), (9.4, 'W')):
        rag = .5 * np.sin(np.arctan2(Y - sy, X - sx) * 5 + r) if r > 12 else 0
        B.put(d < r + rag, c)
    # fair-weather cumulus: flat bellies, unequal heads
    M.cloud([(256 - 20, 52, 13, 9), (256 - 34, 47, 14, 13), (256 - 47, 53, 10, 7), (256 - 8, 55, 9, 5)], ('w2', 'w1', 'W', 'W'), base=60, seed=3)
    M.cloud([(256 - 196, 86, 9, 6), (256 - 206, 82, 9, 9), (256 - 216, 87, 8, 5)], ('w2', 'w1', 'W', 'W'), base=91, seed=5)
    M.cloud([(256 - 6, 82, 8, 5), (256 - 14, 85, 7, 4)], ('w2', 'w1', 'W', 'W'), base=88, seed=8)

    # ---- everything that grows is painted in light levels (tools/px.py), then laid over the sky
    c = px.Canvas(256, 224, dict(none=['#000000'], **GROW))
    ridge = 114 - 6 * np.sin(X * .021 + .4) - 2.4 * np.sin(X * .067 + 1)
    c.fill(Y > ridge, 'far', 3)

    def far(x, foot, h, w, lv):                     # tiers cut like a saw, no two alike
        P = [(x, foot - h)]
        for side in (1, -1):
            q = []
            for i in range(1, 6):
                f = i / 5
                q += [(x + side * w * f * R.uniform(.8, 1.1), foot - h * (1 - f)), (x + side * w * f * .55, foot - h * (1 - f) + 1)]
            P = P + q if side > 0 else P + q[::-1]
        m = c.poly(P)
        c.fill(m, 'far', lv)
        c.fill(m & (X > x + 1) & (X < x + w * .5), 'far', lv + 1)
    for lv, step, hs in ((1, (6, 8, 10, 14), (24, 30, 34, 41)), (0, (7, 10, 13, 22), (17, 21, 27, 32))):
        x = -4
        while x < 262:
            h = R.choice(hs)
            far(x, 142, h, h * .17 + 3.5, lv)
            x += R.choice(step)

    def cedar(x, foot, tip, w, base=1):
        """white cedar: a full flame of leaf, gold where the sun gets it"""
        h = foot - tip
        c.fill(c.poly([(x, tip), (x + w * .34, tip + h * .3), (x + w * .5, tip + h * .72), (x + w * .36, foot), (x - w * .36, foot), (x - w * .5, tip + h * .72), (x - w * .34, tip + h * .3)]), 'leaf', max(0, base - 1))
        lob = [(x + w * .06 * math.sin(t * 9 + x), foot - h * (.12 + .8 * t), max(2.2, w * .5 * (1 - t) ** .6), h * .16) for t in (0, .22, .44, .66, .86, 1)]
        px.leaves(c, R, 'leaf', lob, sun=(.85, -.5), base=base, span=3, gap=3.6, small=True, hi=4)
        c.fill(c.rect(int(x), int(tip) - 1, int(x), int(tip) + 2), 'leaf', base + 1)
    # left: maples in new leaf behind the cabin, bare poles among them
    for x0, x1, t in ((3, 6, 92), (17, 14, 74), (41, 44, 70), (55, 52, 86), (62, 66, 80)):
        c.fill(c.line(x0, 146, x1, t), 'bark', 1)
        c.fill(c.line(x0 + 1, 146, x1 + 1, t + 5), 'bark', 2)
    for L in ((6, 96, 13, 12), (56, 92, 14, 13), (16, 80, 14, 11), (43, 76, 13, 11), (30, 90, 12, 10)):
        px.leaves(c, R, 'leaf', [L], sun=(.75, -.65), base=1, span=3, gap=4.6, hi=4)
    px.conifer(c, R, 'pine', 68, 150, 84, 15, sun=1, lo=0, hi=5)
    px.conifer(c, R, 'pine', 84, 150, 96, 17, sun=1, lo=0, hi=5)
    # right: the gazebo's cedars, and two spruces over them
    px.conifer(c, R, 'pine', 186, 140, 80, 15, sun=1, lo=0, hi=5)
    px.conifer(c, R, 'pine', 170, 140, 60, 13, sun=1, lo=0, hi=5)
    for x, f, t, w, b in ((222, 130, 90, 15, 1), (208, 130, 82, 17, 1), (238, 130, 80, 20, 1), (197, 134, 98, 14, 1), (177, 136, 102, 15, 1)):
        cedar(x, f, t, w, b)
    # ---- the lawn: mown in long level strokes, bigger as it comes toward us; clumps of
    # grass where the mower missed, dandelions everywhere
    c.fill(Y > 146 + 1.2 * np.sin(X * .13), 'grass', 2)
    G = lambda: c.mat == c.m('grass')
    wave = np.sin(X * .035 + 2.2 * np.sin(Y * .09) + 1) + .6 * np.sin(X * .021 - Y * .11 + 2)
    y = 147.
    while y < 224:
        f = (y - 146) / 78
        k = 0
        x = -R.uniform(0, 20)
        while x < 256:
            n_ = R.uniform(7, 15) * (1 + 1.5 * f)
            w = wave[min(223, int(y)), min(255, max(0, int(x + n_ / 2)))]
            lv = 3 if w > .35 else 1 if w < -.75 else 2
            if R.random() < .16:
                lv += R.choice((-1, 1))
            for t in range(1 + (f > .3) + (f > .75)):
                c.fill(c.rect(int(x + t * 2), int(y) + t, int(x + n_ - t * 3), int(y) + t) & G(), 'grass', max(1, min(4, lv)))
            x += n_ + R.uniform(0, 5)
        y += 1 + 1.1 * f
    # what stands on it throws its shade down and to the left
    for p in ([(0, 149), (74, 149), (70, 156), (34, 161), (0, 159)], [(150, 146), (178, 146), (170, 150), (146, 150)]):
        c.shade(c.poly(p), -2, ['grass'])
    c.lev[G()] = np.clip(c.lev[G()], 0, 5)
    for x, y in px.spread(R, lambda x, y: True, (0, 152, 252, 222), 10, 900):
        f = (y - 146) / 78
        c.stamp(R.choice(px.TUFT if f > .35 else px.TUFT[2:]), int(x), int(y) - 3, 'grass', R.choice((0, 0, 1)), 1, 5, R.random() < .5)
    m = c.mat > 0
    o[m] = np.asarray(c.image(dict(none=['#000000'], **GROW)), float)[m] / 255

    for x, y in px.spread(R, lambda x, y: True, (0, 151, 254, 221), 13, 700):
        x, y = int(x), int(y)                       # dandelions: a lit head, its shade, a dark foot
        if y > 184:
            B.box('Y2', x, y, x + 3, y + 2).box('Y1', x + 1, y - 1, x + 3, y + 1).dot('g0', (x, y + 2), (x + 1, y + 2))
        elif y > 164:
            B.box('Y2', x, y, x + 2, y + 1).dot('Y1', (x + 1, y - 1)).dot('g1', (x, y + 1))
        else:
            B.dot('Y1', (x, y)).dot('g1', (x, y + 1))

    # ---- the pond on the right: the wood upside down in it, sky between, a raft
    q = np.random.default_rng(4)
    bank = 146.5 - (X - 150) * .012 + .8 * np.sin(X * .2)
    water = (Y > 133.4) & (Y < bank) & (X > 146)
    B.put(water, 'p1')
    for y in range(134, 148):
        f = (y - 134) / 12
        for x, w in ((190, 10), (203, 6), (214, 8), (229, 7), (246, 8), (170, 8)):
            r = w * (.35 + .9 * f) + q.uniform(-1.2, 1.2)
            k = np.zeros_like(water)
            k[y, max(0, int(x - r)):int(x + r)] = True
            if y > 136 and y % 3 != 1:
                B.put(k & water, 'k2' if y % 2 else 'k3')
            if y > 139 and y % 4 == 2:
                k[y, :int(x - r * .4)] = False
                B.put(k & water, 'w1')
    B.put(water & (np.abs(Y - bank + .8) < .9), 'g0')
    B.fill('g2', (146, 131), (200, 130), (256, 129), (256, 134), (146, 134.6)).fill('g3', (178, 131), (210, 130.4), (256, 129.4), (256, 131.6), (200, 132))
    for x in range(148, 256, 3):                    # last year's reeds along the far side
        if q.random() < .6:
            B.line('g1' if x % 2 else 'o3', (x, 135), (x + q.uniform(-1, 1), 131 - q.uniform(0, 2)))
    B.box('o1', 184, 139, 201, 141).box('o3', 184, 141, 201, 143).box('p1', 183, 143, 200, 145).box('o5', 184, 142, 201, 143)
    B.line('W', (197, 139), (197, 136), (199, 135), (199, 139))

    # ---- the gazebo in front of its cedars
    B.fill('g0', (196, 129), (240, 129), (236, 132), (188, 132))
    B.box('t0', 206, 109, 237, 128)
    B.fill('t1', (222, 110), (236, 110), (236, 122), (224, 122))
    for x in (205, 214, 228, 236):
        B.box('o5', x, 108, x + 2, 128)
        B.box('o3', x + 1, 108, x + 2, 128)
    B.box('o4', 204, 119, 238, 120).box('o1', 204, 120, 238, 121).box('o4', 204, 127, 238, 129).box('o1', 206, 127, 238, 128)
    for x in range(205, 238, 2):
        B.box('o2', x, 121, x + 1, 127)
    B.fill('o5', (221, 95), (242, 109), (242, 111), (201, 111), (201, 109))
    B.fill('o4', (221, 95.6), (203, 109), (215, 110)).fill('o3', (221, 95), (215, 110), (231, 110)).fill('o2', (221.4, 95), (231, 110), (241, 109))
    for k in (100, 104, 107):
        r = (k - 95) * 1.45
        B.line('o5', (221 - r, k), (221 - r * .42, k)).line('o4', (221 - r * .42, k), (221 + r * .7, k)).line('o3', (221 + r * .7, k), (221 + r, k))
    B.box('o5', 220, 92, 222, 96).box('o1', 221, 92, 222, 95)

    # ---- the A-frame. The right-hand roof is in the sun; its eave throws a shadow over the front
    P = lambda x, y: (x, y)
    B.fill('g0', (0, 150), (76, 150), (70, 155), (0, 158))
    # stovepipe, the wing going off to the left
    B.box('s1', 53, 84, 56, 118).box('s2', 54, 84, 56, 118).box('s3', 55, 84, 56, 118).box('s1', 51, 81, 58, 84).box('s3', 52, 81, 58, 82)
    B.fill('o3', (0, 128), (14, 128), (14, 151), (0, 151))
    for x in range(1, 14, 4):
        B.line('o4', (x, 129), (x, 150))
    B.fill('o5', (0, 127), (16, 127), (15, 132), (0, 132))
    B.fill('o4', (0, 113), (12, 114), (18, 128), (0, 128))
    for y in (117, 121, 125):
        B.line('o5', (0, y), (17, y))
    for x, y in ((3, 114), (8, 115), (5, 118), (11, 119), (2, 122), (8, 122), (13, 123), (5, 126), (11, 126)):
        B.line('o5', (x, y), (x, y + 2))
    # the roof
    roof = B.poly((27, 84), (42, 88), (74, 152), (50, 152))
    B.put(roof, 's2')
    for k in range(1, 17):
        t = k / 17
        x0, y0, x1, y1 = 27 + 23 * t, 84 + 68 * t, 42 + 32 * t, 88 + 64 * t
        B.line('s1', (x0, y0), (x1, y1))
        for j in range(3):
            f = .16 + j * .31 + (k % 2) * .14
            if f < 1:
                B.line('s1', (x0 + (x1 - x0) * f, y0 + (y1 - y0) * f), (x0 + (x1 - x0) * f - 1.2, y0 + (y1 - y0) * f - 4))
            if (k * 5 + j * 3) % 7 < 3:
                B.line('s3', (x0 + (x1 - x0) * f + 2, y0 + (y1 - y0) * f - 2.4), (x0 + (x1 - x0) * f + 5, y0 + (y1 - y0) * f - 1.8))
    B.line('W', (28, 84), (42, 88)).line('s3', (42, 89), (74, 152))
    # the front: boards, lit low on the left, in the eave's shadow on the right
    wall = B.poly((27, 88), (47, 151), (7, 151))
    B.put(wall, 'o3')
    for i, x in enumerate(range(6, 50, 4)):
        k = wall & (B.xx == x)
        B.put(k, 'o4')
        if i % 3 == 0:
            B.put(wall & (B.xx > x) & (B.xx < x + 4), 'o2')
    B.put(wall & (X > 27 + (Y - 88) * .19 + 1), 'o4')
    B.put(wall & (X > 27 + (Y - 88) * .19 + 1) & (B.xx % 4 == 2), 'o5')
    B.put(wall & (X > 27 + (Y - 88) * .27), 'o5')
    B.box('o5', 14, 122, 40, 123).box('o1', 14, 121, 30, 122).box('o2', 30, 121, 40, 122)
    # loft window, the board over the door, the door
    B.box('W', 21, 104, 33, 116).box('w2', 32, 104, 33, 116).box('k2', 22, 105, 32, 115).fill('k4', (22, 105), (29, 105), (22, 112)).box('W', 27, 105, 28, 115)
    B.box('o5', 20, 125, 35, 128).box('o1', 20, 124, 34, 127)
    for x in (22, 24, 27, 29, 31):
        B.dot('o5', (x, 125))
    B.box('o5', 21, 129, 34, 151).box('W', 22, 130, 33, 151).box('w2', 31, 130, 33, 151).box('w1', 24, 141, 30, 148).box('k2', 24, 132, 30, 139).fill('k4', (24, 132), (29, 132), (24, 137)).dot('o5', (31, 141))
    # rakes: two planks that cross at the peak
    B.fill('o6', (26, 80), (29, 80), (6, 152), (1, 152)).fill('o4', (26, 82), (28, 83), (6, 151), (3, 151)).fill('o5', (27, 86), (28.4, 86), (7, 152), (5.4, 152))
    B.fill('o6', (25, 80), (28, 80), (53, 152), (48, 152)).fill('o2', (26, 81), (28, 81), (52, 151), (49, 151)).fill('o1', (27, 81), (28, 81), (52.4, 151), (51, 151))
    # the porch rail and steps
    for x0, x1 in ((4, 20), (35, 52)):
        B.box('o5', x0, 139, x1, 140).box('o1', x0, 138, x1, 139)
        for x in range(x0 + 1, x1, 3):
            B.box('o2', x, 140, x + 1, 150)
        B.box('o5', x0, 150, x1, 153).box('o2', x0, 150, x1, 151)
    B.box('o2', 19, 151, 36, 152).box('o5', 19, 152, 36, 153).box('o1', 18, 153, 37, 154).box('o5', 18, 154, 37, 156)
    # ---- chairs on the grass (the ones by the fire pit), facing Colin
    def chair(rows, x, y, cols, flip):
        for j, r in enumerate(rows):
            for i, v in enumerate(r[::-1] if flip else r):
                if v != '.':
                    B.dot(cols[int(v)], (x + i, y + j))
    side = ['...2344.............', '..34432.............', '..344321............', '..2344321...........',
            '...3443211..........', '...23443211.........', '....3443211.........', '....23443211........',
            '.....3443211........', '..4444444444444443..', '..333333333333333311', '...110.23432.1131...',
            '....21..2343332231..', '....21..11233332231.', '...210....11222231..', '...21.......1100231.',
            '...21..........0231.', '..210...........231.', '..21............231.', '..10............110.']
    B.fill('g0', (38, 170), (64, 170), (58, 175), (34, 174))
    chair(side, 45, 152, ('o6', 'r3', 'r2', 'r1', 'W'), False)
    B.fill('g0', (180, 179), (202, 179), (194, 184), (174, 183))
    chair(side, 180, 161, ('o6', 'p1', 'k1', 'w2', 'W'), True)

    # ---- the cooler, two cold ones on the lid
    B.fill('g0', (38, 205), (66, 205), (58, 212), (30, 211))
    B.box('o6', 38, 192, 66, 209)
    B.box('k1', 39, 193, 65, 208).box('p1', 39, 193, 45, 208).box('p1', 39, 205, 65, 208).box('p1', 47, 199, 65, 200).box('w2', 61, 195, 64, 198).box('w2', 61, 201, 64, 204)
    B.fill('o6', (38, 183), (62, 183), (68, 188), (68, 194), (36, 194), (36, 186))
    B.fill('W', (38.6, 184), (61.6, 184), (66, 187.6), (37.4, 187.6)).box('W', 37, 188, 67, 192).box('w2', 37, 188, 44, 192).box('W', 58, 188, 67, 191).box('w2', 37, 191, 67, 193).box('p1', 39, 193, 65, 194)
    B.box('o6', 49, 197, 58, 202).box('W', 50, 198, 57, 200).box('w2', 50, 200, 57, 201)
    B.box('o6', 48, 191, 56, 196).box('w2', 49, 191, 55, 195).box('W', 52, 191, 55, 194)
    for x, a, b_ in ((44, 'r2', 'r1'), (54, 'S2', 'W')):
        B.box('o6', x - 1, 175, x + 7, 187).box(a, x, 176, x + 6, 186).box('w2', x, 176, x + 6, 178).box('W', x + 3, 176, x + 6, 178).box(b_, x + 3, 179, x + 5, 186).box('r3' if a == 'r2' else 'Y2', x, 179, x + 1, 186).box('W' if a == 'r2' else 'r2', x + 1, 181, x + 6, 183)
    return Image.fromarray((np.clip(o, 0, 1) * 255).round().astype(np.uint8))


# the three palettes that are all scenery: sky and far shore, wood and water, lawn
BGPALS = ('k1 k2 k3 k4 w1 W w2 S2 h1 c1 c2 c3 t1 t2 t3', 't0 t1 t2 t3 t4 t5 k2 k3 c1 c2 p1 w1 g2 g3 c3', 'g0 g1 g2 g3 g4 Y1 Y2 o6 W w2 r1 r2 r3 p1 k1')


def fit_backdrop(img):
    """the picture in four palettes: BGPALS (BG 5-7) and Colin's hair and shirt (BG 3),
    which has the boards, the shingles and room for a few more of its colours.
    -> (indices, palette per tile counted from BG 3, five palettes)"""
    a = np.asarray(img.convert('RGB'), float)
    W = np.array([.55, .8, .4])
    T = (a * W).reshape(28, 8, 32, 8, 3).swapaxes(1, 2)
    pals = [HAIR] + [[(0, 0, 0)] + [hexrgb(BG[k]) for k in p.split()] for p in BGPALS]
    E = []
    for p in pals:                                  # error and indices, tile by tile
        d = ((T[..., None, :] - np.array(p[1:], float) * W) ** 2).sum(-1)
        E.append((d.min(-1).sum((2, 3)), d.argmin(-1) + 1))
    lab = np.array([e[0] for e in E]).argmin(0)
    ix = np.array([e[1] for e in E])[lab, np.arange(28)[:, None], np.arange(32)[None]]
    ix = ix.swapaxes(1, 2).reshape(224, 256).astype(np.uint8)
    return ix, np.where(lab, lab + 1, 0), [HAIR] + pals


def share_tiles(ix, lab, pals, budget, weight):
    """fit in `budget` different tiles: the cheapest swap first, an error counting for as
    much as it shows (weight per cell). Any flip will do."""
    W = np.array([.55, .8, .4])
    flips = (lambda t: t, lambda t: t[:, ::-1], lambda t: t[::-1], lambda t: t[::-1, ::-1])
    keys, cells = {}, []
    for ty in range(28):
        for tx in range(32):
            t = ix[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            f = min(range(4), key=lambda q: flips[q](t).tobytes())
            k = (flips[f](t).tobytes(), int(lab[ty, tx]))
            cells.append((keys.setdefault(k, len(keys)), f))
    n = len(keys)
    tiles = [np.frombuffer(k[0], np.uint8).reshape(8, 8) for k in keys]
    pid = np.array([k[1] for k in keys])
    rgb = np.array([np.array([p + (0,) if len(p) < 3 else p for p in pals[q]], float)[t] * W for t, q in zip(tiles, pid)])
    w = np.zeros(n)
    for (i, _), v in zip(cells, weight.reshape(-1)):
        w[i] += v
    A = rgb.reshape(n, -1)
    D = []
    for f in flips:
        B = np.array([f(t) for t in rgb]).reshape(n, -1)
        D.append((A ** 2).sum(1)[:, None] + (B ** 2).sum(1)[None] - 2 * A @ B.T)
    D = np.array(D)
    how, d = D.argmin(0), D.min(0)
    d[pid[:, None] != pid[None]] = np.inf
    np.fill_diagonal(d, np.inf)
    to = {}
    for _ in range(n - budget):
        c = d * w[:, None]
        i, j_ = divmod(int(c.argmin()), n)
        to[i] = (j_, int(how[i, j_]))
        w[j_] += w[i]
        d[i], d[:, i] = np.inf, np.inf
    o = ix.copy()
    for q, (i, f) in enumerate(cells):
        t = tiles[i]
        path = [f]
        while i in to:
            i, g = to[i]
            path.append(g)
            t = tiles[i]
        for g in path[::-1]:
            t = flips[g](t)
        ty, tx = divmod(q, 32)
        o[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = t
    return o


def in_view(a, h, rows):
    """how much each cell of the backdrop is seen: his head covers the middle and never
    moves far, the HUD's board covers the top"""
    m = np.asarray(face_rgba(a, h, rows))[4:228, :, 3] > 0
    m = np.roll(m, -10, 1)
    v = np.zeros((28, 32))
    for dx, dy, k in ((0, 0, 1.), (-14, 0, .5), (14, 0, .5), (-30, 4, .2), (30, 4, .2), (0, 24, .3)):
        v += k * (~np.roll(m, (dy, dx), (0, 1))).reshape(28, 8, 32, 8).mean((1, 3))
    v = v / 2.7 + .02
    v[:3] *= .12
    v[3:9, 24:32] *= 3                              # the sun keeps its shape
    v[9:19, :9] *= 1.6
    return v


# ---- things that move ------------------------------------------------------
# sprite palettes 4-7 are lit by the sunbeams, 0-3 are not
P_UI = [(0, 0, 0)] + [hexrgb(c) for c in (
    '#281828', '#c8d0e8', '#ffffff', '#f83030', '#f8a020', '#f8e040', '#90a0b8', '#303830',
    '#50c0f8', '#f87090', '#e8f4ff', '#58d850', '#a01828', '#586070', '#ff4838')]
P_BOT = _rgb('#38183c', '#f88028', '#d85030', '#ffb048', '#ffffff', '#58b4f0', '#a03048', '#f8d840',
             '#d0d8f0', '#8890c0', '#ffe8a0', '#f0a030', '#e8f0ff', '#585888', '#ffe848')
P_FACE = _rgb(INK, '#ffffff', '#b0b8e8', '#587868', '#b0d0a0', '#58102c', '#d83c60', '#f88898',
              '#f8ccb8', '#e0988c', '#e0a860', '#a86840', '#101018', '#dcd8f0', '#58b0f8')
# (2-5 are his nose, burning with the rest of him; 6 8 14 cream; 10-13 his hand)
P_NOSE = _rgb(INK, '#fff0d8', '#f8ccb8', '#f0a498', '#c07c90', '#b4ecff', '#e8e4f8', '#3c94e0',
              '#c8c4f0', '#ffe8d0', '#f8ccb8', '#f0a498', '#c07c90', '#a098d8', '#ffffff')
P_PROP = _rgb('#402038', '#fff0a0', '#e8b850', '#a86838', '#e84050', '#982048', '#ffffff', '#40c8d0',
              '#2080a8', '#f890a0', '#c04878', '#181428', '#f8d870', '#c8d0f0', '#80e0e0')

# the left half of the hat and of the towel, away from the sun: the same drawings turned
# round, and each index turns with them (what was lit is in the shade)
P_SHADE = _rgb('#402038', '#f8d870', '#e8b850', '#784038', '#d83850', '#881c48', '#d0d8f4', '#38b0c0',
               '#1c7098', '#b02850', '#a85878', '#181428', '#c08040', '#f8f8ff', '#50c8d0')


def eye(kind):
    """32x32, the left one. Lids are drawn, not outlined: heavy on top, a soft
    line below; the ball has the lid's shadow on it"""
    c = Cell(32, 32)
    if kind in ('open', 'wide', 'half', 'squint', 'low'):
        W, H = (14.6, 15.2) if kind == 'wide' else (13.6, 13.4)
        c.ell(16, 16, W + .5, H + .5, 10)
        c.ell(16, 15.4, W + .5, H + .3, 1)
        c.ell(16, 16, W - .7, H - .9, 3)
        c.ell(16.8, 17.6, W - 1.9, H - 2.3, 2)
        if kind == 'wide':                     # bloodshot with worry
            for q in ([(3, 15), (6, 16.4), (8, 15.4)], [(4.6, 22), (7, 21), (9, 22)], [(29, 14), (26, 15.6), (24, 14.6)], [(28, 21), (25, 20)]):
                c.curve(q, 8, 1.1)
        lid = {'half': 14.5, 'squint': 16.5, 'low': 9.5}.get(kind)
        if lid is not None:
            c.poly([(-1, -2), (33, -2), (33, lid - 1.5), (24, lid + .6), (8, lid + 1), (-1, lid)], 9)
            c.curve([(4, lid - 6.5), (15, lid - 9), (27, lid - 6.5)], 10, 1.5)
            c.curve([(-1, lid), (8, lid + 1), (24, lid + .6), (33, lid - 1.5)], 1, 2.3)
            if kind == 'squint':
                c.poly([(-1, 34), (33, 34), (33, 21.5), (16, 22.6), (-1, 22)], 9)
                c.curve([(-1, 22), (16, 22.8), (33, 21.5)], 10, 1.8)
            a = np.array(c.im)
            m = Cell(32, 32)
            m.ell(16, 16, W + .5, H + .5, 1)
            a[np.array(m.im) == 0] = 0
            c.im = figure._pimg(a)
            c.d = ImageDraw.Draw(c.im)
    elif kind == 'shut':                           # > screwed up tight
        c.poly(smooth([(4, 5), (14, 10), (27, 16.5)], 8) + smooth([(27, 17.5), (14, 14), (4, 9)], 8), 1)
        c.poly(smooth([(4, 28), (14, 23.4), (27, 17.5)], 8) + smooth([(27, 16.5), (14, 19.6), (4, 24)], 8), 1)
        for q in ([(28, 9.5), (31, 7)], [(29.4, 17), (32, 17)], [(28, 24.5), (31, 27)]):
            c.line(q, 10, 1.6)
        c.curve([(8, 1), (17, 4), (25, 8)], 10, 1.7)
        c.curve([(8, 31.4), (17, 29), (24, 26)], 10, 1.5)
    elif kind == 'closed':
        c.poly(smooth([(3, 15), (9, 20.4), (16, 22.4), (23, 20.4), (29, 15)], 8) + smooth([(29, 14), (23, 17.6), (16, 19.4), (9, 17.6), (3, 14)], 8), 1)
        c.curve([(5, 9), (16, 5.4), (27, 9)], 10, 1.6)
        c.curve([(8, 26), (16, 27.6), (24, 26)], 10, 1.4)
    elif kind == 'happy':
        c.poly(smooth([(3, 21), (8, 12.4), (16, 8.4), (24, 12.4), (29, 21)], 8) + smooth([(28, 21.6), (23, 15.6), (16, 12.2), (9, 15.6), (4, 21.6)], 8), 1)
        c.curve([(7, 25), (16, 28), (25, 25)], 10, 1.7)
    elif kind == 'cream':                          # bullseye, wrong eye
        c.blob([(1.5, 13), (5, 4), (12, 5), (17, 1), (23, 4.6), (30, 6), (29.4, 14), (31, 20), (26, 25), (24, 31), (20, 27),
                (14, 31), (11, 26.4), (4, 27), (5, 20)], 14)
        c.blob([(3.6, 12.4), (6.6, 5.6), (12.6, 6.6), (17.6, 2.4), (22.6, 6), (28.6, 7.4), (28, 13.6), (29.4, 18.4), (24, 21.6), (22, 27), (18.6, 22.6),
                (14, 26.6), (11.4, 21.6), (6, 22.4), (7.4, 17.4)], 2)
        c.curve([(10, 12), (15, 15.4), (22, 12)], 14, 1.7)
        c.curve([(8.6, 17), (13, 19.4)], 14, 1.4)
        c.curve([(18, 19), (23, 17)], 3, 1.4)
    return c.done(outline=1 if kind == 'cream' else 0, thin=(10,))


EYES = ('open', 'wide', 'half', 'squint', 'shut', 'closed', 'happy', 'cream', 'low')


def mouth(kind):
    """48x40, centred on (24, 18)"""
    c = Cell(48, 40)

    def hole(pts, tongue=None, teeth=None, low=None):
        p = smooth(pts, 14, True)
        big = [(24 + (x - 24) * 1.0, y) for x, y in p]
        ring = Cell(48, 40)
        ring.poly(big, 6)
        inner = np.array(ring.im)
        t = Cell(48, 40)
        t.poly(big, 6)
        if tongue:
            x, y, rx, ry = tongue
            t.ell(x, y, rx, ry, 7)
            t.ell(x - rx * .25, y - ry * .45, rx * .5, ry * .3, 8)
            t.line([(x, y - ry * .7), (x, y + ry * .5)], 6, 1)
        if teeth:
            t.rect(teeth[0], teeth[1], teeth[2], teeth[3], 2, 1.5)
            for gx in np.linspace(teeth[0], teeth[2], 5)[1:-1]:
                t.line([(gx, teeth[1]), (gx, teeth[3] - 1.5)], 14, .9)
        if low:
            t.rect(low[0], low[1], low[2], low[3], 2, 1.5)
        a = np.array(t.im)
        a[inner == 0] = 0
        c.im = figure._pimg(a)
        c.d = ImageDraw.Draw(c.im)

    ol = 1
    if kind == 'worry':
        c.poly(smooth([(12, 21), (18, 20), (24, 21.6), (30, 20), (36, 21.6)], 8) + smooth([(32, 25), (24, 26.6), (16, 25)], 8), 8)
        c.curve([(16, 25), (24, 26.6), (32, 25)], 10, 1.5)
        c.curve([(9.4, 22.4), (14, 18.4), (19, 20.4), (24.4, 17.6), (29.6, 20.6), (34.4, 18.2), (39, 21.6)], 1, 2.1)
        ol = 0
    elif kind == 'flat':
        c.poly([(14, 19), (24, 18), (35, 19.6), (32, 22.6), (24, 24), (16, 22.4)], 8)
        c.curve([(16.4, 22.6), (24, 24), (32, 22.8)], 10, 1.4)
        c.curve([(11.4, 19.4), (24, 17.6), (37, 19.8)], 1, 2.1)
        c.line([(36.4, 17.6), (38.6, 22.2)], 1, 1.6)
        ol = 0
    elif kind == 'oh':
        hole([(24, 9), (32, 13), (32, 23), (24, 28), (16, 23), (16, 13)], tongue=(24, 27, 6, 4))
    elif kind == 'scream':
        hole([(24, .8), (36, 3), (43, 14), (41, 29), (33, 37.5), (24, 39), (15, 37.5), (7, 29), (5, 14), (12, 3)],
             tongue=(24, 36, 12, 9), teeth=(12, 0, 36, 6.5))
        c.ell(24, 13, 2.2, 4.2, 7)
        c.ell(24, 16.5, 2.8, 2.6, 7)
    elif kind == 'grit':
        c.rect(4, 7, 44, 29, 1, 9)
        c.rect(5.6, 8.6, 42.4, 27.4, 2, 7.5)
        c.line([(6, 18), (42, 18)], 1, 1.3)
        for gx in (12, 18, 24, 30, 36):
            c.line([(gx, 9), (gx, 27)], 14 if gx in (99,) else 3, 1.2)
        c.line([(6, 18), (42, 18)], 1, 1.3)
        ol = 0
    elif kind == 'smile':
        c.poly(smooth([(13, 16), (18, 19.6), (24, 20.6), (31, 19), (37, 14)], 8) + smooth([(33, 20.6), (25, 24.6), (17, 22.4)], 8), 8)
        c.poly(smooth([(16, 20.6), (24, 23), (33, 20.4)], 8) + smooth([(31, 22), (25, 24.6), (18, 22.8)], 8), 10)
        c.curve([(10.6, 14), (16, 17.6), (24, 19), (32, 17.2), (38, 12)], 1, 2.0)
        c.line([(9, 15.4), (12, 12.6)], 1, 1.5)
        c.line([(40, 13.4), (36.6, 10.4)], 1, 1.5)
        ol = 0
    elif kind == 'laugh':
        hole([(4, 7), (14, 9), (24, 9.5), (34, 9), (44, 7), (42, 21), (34, 32), (24, 35.5), (14, 32), (6, 21)],
             tongue=(24, 34, 12, 8), teeth=(7, 6, 41, 14))
    elif kind == 'bleh':
        c.curve([(9, 17), (17, 13), (24, 15), (31, 13), (39, 17)], 1, 2.4)
        c.blob([(14, 15), (24, 16), (34, 15), (34, 27), (30, 36), (24, 38), (18, 36), (14, 27)], 1)
        c.blob([(15.5, 16), (24, 17.5), (32.5, 16), (32.5, 27), (29, 34.8), (24, 36.6), (19, 34.8), (15.5, 27)], 7)
        c.line([(24, 18), (24, 30)], 6, 1.4)
        c.blob([(17, 21), (22, 19), (29, 22), (31, 28), (27, 31), (24, 35), (20, 30), (17, 27)], 2)
        c.curve([(21, 29), (26, 30)], 3, 1.6)
        ol = 0
    elif kind == 'talk':
        hole([(11, 12), (24, 9), (37, 12), (36, 22), (24, 28), (12, 22)], tongue=(24, 27, 9, 5), teeth=(14, 8, 34, 13))
    elif kind == 'ahh':                            # the sneeze winding up
        hole([(17, 11), (28, 6), (38, 12), (36, 22), (26, 30), (15, 26), (11, 18)], tongue=(24, 29, 8, 5), teeth=(17, 5, 32, 10.5))
    elif kind == 'cream':
        c.blob([(6, 14), (12, 7), (20, 9), (26, 4), (34, 8), (42, 12), (40, 20), (43, 27), (34, 30), (28, 36), (22, 31),
                (13, 33), (10, 27), (4, 23)], 3)
        c.blob([(7, 13), (13, 8), (20, 10), (26, 5), (33, 9), (39, 12), (37, 19), (39, 24), (31, 27), (26, 31), (21, 27),
                (14, 29), (11, 23), (6, 20)], 2)
        c.ell(24, 18, 7, 3.6, 6)
        c.curve([(12, 14), (16, 16)], 3, 1.5)
        c.curve([(31, 13), (35, 16)], 3, 1.5)
    elif kind == 'squash':                        # a hand shoves his cheek to the right: lips in a heap
        c.poly(smooth([(12, 20), (20, 19), (26, 13.6), (32, 11.4), (37.4, 14.4), (36, 18), (38.6, 21.6), (35, 26.4),
                       (28, 27), (21, 24.6)], 8, True), 8)
        c.curve([(20.4, 24), (28, 26.6), (34.6, 26), (37.6, 22.4)], 10, 1.7)
        c.curve([(28, 16), (31.6, 14.2), (34, 15)], 9, 1.2)
        c.curve([(8.6, 22.4), (15, 20.2), (22, 20), (28, 18.4), (33, 18.6), (36.6, 18.2)], 1, 2.1)
        c.curve([(38.4, 11.4), (41.4, 16), (41, 22), (38.6, 26.8)], 1, 1.7)
        ol = 0
    elif kind == 'smirk':
        c.poly(smooth([(14, 20), (24, 21), (32, 18), (36, 14)], 8) + smooth([(33, 21), (25, 25), (17, 23.6)], 8), 8)
        c.curve([(17, 23.4), (25, 25), (32.4, 21.6)], 10, 1.4)
        c.curve([(11.4, 19.6), (24, 20.4), (33, 16.4), (38, 10.6)], 1, 2.1)
        c.line([(35.4, 8.8), (40.2, 11.6)], 1, 1.6)
        ol = 0
    return c.done(outline=ol, thin=(10, 14))


MOUTHS = ('worry', 'flat', 'oh', 'scream', 'grit', 'smile', 'laugh', 'bleh', 'talk', 'ahh', 'cream', 'smirk', 'squash')


def nose(kind):
    """32x32, centred on (16, 16): straight, broad and rounded, lit from the upper
    right. It has no outline of its own up top; the bridge melts into the face"""
    c = Cell(32, 32)
    HI, B, R, M = (2, 3, 4, 5) if kind != 'done' else (15, 7, 9, 14)
    w = 1.6 if kind == 'flare' else 0
    c.blob([(12.4, 1), (20, 1), (20.6, 10), (23, 15), (26 + w, 19), (26.6 + w, 24), (22, 27.4), (16, 29.4), (10, 27.4), (5.4 - w, 24), (6 - w, 19), (9.6, 15), (11.8, 10)], B)
    # shade: down the left of the bridge, under the ball, the far wing
    c.blob([(12.4, 1), (14, 1), (13.6, 9), (12.4, 15), (10.8, 20), (12.4, 24.6), (17, 26.4), (23, 25), (22, 28), (16, 30), (9.6, 28), (5 - w, 24.4), (5.6 - w, 19), (9.6, 15), (11.4, 9)], R)
    c.blob([(6 - w, 20), (9, 17.6), (10.4, 21), (10.4, 25), (16, 27.6), (22, 26.8), (17, 30), (10, 28.4), (5 - w, 25)], M)
    # nostrils
    r = 1.4 if kind == 'flare' else 0
    c.blob([(8.6 - w, 25.4), (10.4, 23.8 - r), (12.8, 24.8), (13, 26.4), (10.6, 27)], 1)
    c.blob([(19.4, 26.4), (19.6, 24.8), (22, 23.8 - r), (23.6 + w, 25.4), (21.8, 27)], 1)
    # light: the length of the bridge, a round shine on the ball
    c.blob([(16.6, 2), (18.6, 2), (18.8, 10), (18.2, 14), (16.8, 13)], HI)
    c.blob([(16.4, 17), (20, 16.4), (21, 19), (19, 21.4), (16.4, 20.4)], HI)
    c.curve([(24.4 + w, 18.4), (25.4 + w, 21), (24.6 + w, 23.6)], HI, 1.3)
    a = c.done(outline=0)
    # a contour only where it turns under
    m = a > 0
    d = np.zeros_like(m)
    d[1:] |= m[:-1]
    d[:, 1:] |= m[:, :-1]
    d[:, :-1] |= m[:, 1:]
    yy = np.arange(32)[:, None]
    e = d & ~m
    a[e & (yy > 17)] = M
    a[e & (yy > 26)] = 1 if kind != 'done' else 1
    if kind == 'wet':
        d = Cell(32, 32)
        d.blob([(7, 12), (11, 5), (18, 5.6), (24, 9), (24, 15), (26, 20), (20, 21), (17, 25.6), (13, 21), (6, 21), (7.6, 16)], 8)
        d.blob([(8.4, 12), (12, 6), (18, 7), (23, 10), (22.6, 14.6), (23.6, 18), (18.6, 18), (16.4, 22), (13.8, 18), (8.4, 18), (9.4, 15)], 6)
        d.curve([(12, 11), (16.6, 13.4), (20, 12)], 8, 1.4)
        b = d.done(outline=0)
        a = np.where(b > 0, b, a)
    return a


NOSES = ('bare', 'wet', 'done', 'flare')


def brow(kind):
    """24x16, the left one; mirrored for the right. Thin, sandy, no outline"""
    c = Cell(24, 16)
    p = {'up': [(2.4, 11), (8, 6), (14, 4), (21, 6.4)], 'worry': [(2.4, 13), (8, 11), (14.6, 7), (20, 2.4)],
         'angry': [(2.4, 4.6), (9, 6.4), (15, 9.4), (21, 13)]}[kind]
    c.poly(smooth([(x, y - 1.2 - .9 * (i in (1, 2))) for i, (x, y) in enumerate(p)], 8) + smooth([(x, y + 1.4 + .8 * (i in (2, 3))) for i, (x, y) in enumerate(p)], 8)[::-1], 11)
    c.poly(smooth([(x, y + .5) for x, y in p], 8) + smooth([(x, y + 1.6 + .9 * (i in (2, 3))) for i, (x, y) in enumerate(p)], 8)[::-1], 12)
    # hairs standing up at the inner end
    x, y = p[-1]
    c.poly([(x - 3.4, y), (x + .4, y - 2.8), (x + .6, y + .6)], 11)
    return c.done(outline=0)


FONT5 = {   # 5x5 capitals for props and bubbles, rows top to bottom
    'A': '01110 11011 11011 11111 11011', 'B': '11110 11011 11110 11011 11110', 'C': '01111 11000 11000 11000 01111',
    'D': '11110 11011 11011 11011 11110', 'E': '11111 11000 11110 11000 11111', 'F': '11111 11000 11110 11000 11000',
    'G': '01111 11000 11011 11011 01111', 'H': '11011 11011 11111 11011 11011', 'I': '11 11 11 11 11',
    'J': '00111 00011 00011 11011 01110', 'K': '11011 11110 11100 11110 11011', 'L': '11000 11000 11000 11000 11111',
    'M': '1100011 1110111 1111111 1101011 1100011', 'N': '110011 111011 111111 110111 110011', 'O': '01110 11011 11011 11011 01110',
    'P': '11110 11011 11110 11000 11000', 'R': '11110 11011 11110 11011 11011', 'S': '01111 11000 01110 00011 11110',
    'T': '111111 001100 001100 001100 001100', 'U': '11011 11011 11011 11011 01110', 'V': '11011 11011 11011 01110 00100',
    'W': '1100011 1101011 1111111 1110111 1100011', 'X': '11011 01110 00100 01110 11011', 'Y': '11011 11011 01110 00100 00100',
    'Z': '11111 00110 01100 11000 11111', '?': '01110 11011 00110 00000 00110', '!': '11 11 11 00 11', '.': '00 00 00 00 11',
    '-': '000 000 111 000 000', "'": '11 01 00 00 00', ' ': '000 000 000 000 000'}


def glyph(a, x, y, ch, col, tall=False):
    rows = FONT5[ch].split()
    if tall:                                       # 5x7: stretch rows 1 and 3
        rows = [rows[0], rows[1], rows[1], rows[2], rows[3], rows[3], rows[4]] if ch not in '-?!.,\'' else \
            [rows[0], rows[1], rows[2], rows[2], rows[2] if ch == '!' else rows[3], rows[3], rows[4]]
    for j, r in enumerate(rows):
        for i, v in enumerate(r):
            if v == '1' and 0 <= y + j < a.shape[0] and 0 <= x + i < a.shape[1]:
                a[y + j, x + i] = col
    return len(rows[0])


def bottle(squeeze):
    """40x64: the bottle, nozzle at the top left (points at Colin). A soft tube
    in the same sun as everything else: hot edge on the right, plum on the left"""
    W, H = 40, 64
    q = 3 if squeeze else 0
    body = [(9, 19), (20, 17.4), (31, 19), (36 - q, 27), (35.4 - q * 2, 40), (36.4 - q * .4, 53), (33.6, 61), (20, 62.6), (6.4, 61),
            (3.6 + q * .4, 53), (4.6 + q * 2, 40), (4 + q, 27)]
    m = mask(lambda c: c.blob(body, 1), W, H)
    y, x = np.mgrid[0:H, 0:W]
    # across the tube: 0 left edge .. 1 right edge, row by row
    u = np.zeros((H, W))
    for yy in range(H):
        xs = np.flatnonzero(m[yy])
        if len(xs):
            u[yy] = (x[yy] - xs[0] + .5) / len(xs)
    a = np.zeros((H, W), np.uint8)
    lv = np.digitize(u, (.10, .30, .72, .86, .95))       # plum, deep, body, light, hot, body
    a[m] = np.array([7, 3, 2, 4, 11, 4])[lv][m]
    a[m & (y > 57) & (u < .72)] = 3
    a[m & (y > 59) & (u < .9)] = 7
    a[m & (y < 21) & (u > .3) & (u < .72)] = 4
    # dents where the fingers would be
    if squeeze:
        for yy, xx in ((37, 9), (43, 9)):
            for i in range(5):
                a[yy + (i > 2), xx + i] = 7
    # label: wraps round the tube, so it dips and has its own light and shade
    dip = (np.abs(u - .5) * 2) ** 2 * 1.8
    lab = m & (u > .13) & (u < .93) & (y - 26 + dip > 0) & (y - 43 + dip < 0)
    a[lab] = np.array([12, 12, 8, 11, 11, 11])[lv][lab]
    a[m & ~lab & grow(lab)] = 3
    c = Cell(W, H)
    X = 20
    c.ell(X, 34, 5.8, 5.8, 3)
    c.ell(X + .4, 33.7, 4.8, 4.8, 2)
    for t in range(0, 360, 45):
        r = math.radians(t + 22)
        c.poly([(X + 5.4 * math.cos(r - .3), 34 + 5.4 * math.sin(r - .3)), (X + 5.4 * math.cos(r + .3), 34 + 5.4 * math.sin(r + .3)), (X + 8.4 * math.cos(r), 34 + 8.4 * math.sin(r))], 3)
    c.rect(X - 5, 31.6, X - .6, 34.6, 1, 1)
    c.rect(X + .6, 31.6, X + 5, 34.6, 1, 1)
    c.line([(X - 5, 32), (X + 5, 32)], 1, 1)
    c.curve([(X - 2.6, 36), (X, 37.6), (X + 2.6, 36)], 1, 1)
    b = c.done(outline=0, thin=(1,))
    a[(b > 0) & lab] = b[(b > 0) & lab]
    a[32, X + 3], a[32, X - 3] = 13, 13
    # collar and pump: hard shiny plastic
    c = Cell(W, H)
    c.rect(12, 11, 28, 18.6, 10, 1.6)
    c.rect(16, 11, 27.6, 18.4, 9, 1.2)
    c.rect(22.6, 11.6, 25.4, 18, 13, 1)
    c.poly([(16, 11.6), (3.4, 6.6), (6.4, 1.6), (22, 6.4), (24.6, 11.6)], 9)
    c.poly([(5, 4), (6.4, 1.6), (22, 6.4), (23.4, 9)], 13)
    c.poly([(16, 11.6), (3.4, 6.6), (4.2, 5.4), (17, 10)], 10)
    c.poly([(3.4, 6.6), (6.4, 1.6), (8.4, 2.4), (5.6, 7.6)], 14)
    b = c.done(outline=0)
    a = np.where(b > 0, b, a)
    for xx in (14, 17, 20):
        a[14:18, xx] = 14 if xx < 20 else 10
    o = (grow(a > 0)) & (a == 0)
    a[o] = 1
    for i, ch in enumerate('SPF'):
        glyph(a, 11 + i * 6, 48, ch, 1)
        glyph(a, 11 + i * 6, 47, ch, 5)
    return a

# your skin: light, shade and ink come with the player; the event mixes three
# more from them (light on it 10, half tone 11, creases 12). 8, 9, 15 are the cream
LI, SH, NAIL, MI, DE = 2, 3, 10, 11, 12
CW, CS, CE = 8, 9, 15
# the arm runs down and to the left, 1 across for 2 down: whole pixels, no rotation
ARM_X, ARM_Y = 17.4, 33.                        # a point on its axis, in the hand's cell

# pose: how the palm turns on the wrist; each finger's angle to the palm at the root and at the
# tip (little one first), how much of its length shows, how fat it is pressed; the thumb;
# cream: how far it has come up between the fingers, and on which side it piles up
HANDS = {
    'lift': dict(turn=6, fan=((-34, -30), (-14, -10), (2, 2), (20, 14)), ln=.9, fat=.94, th=(58, 38), cream=.25),
    'press0': dict(turn=2, fan=((-32, -40), (-13, -16), (2, 2), (17, 21)), ln=.95, fat=1.05, th=(62, 50), cream=.45),
    'press1': dict(turn=4, fan=((-44, -54), (-19, -23), (3, 4), (25, 32)), ln=.93, fat=1.12, th=(72, 64), cream=.95),
    'right0': dict(turn=-6, fan=((-28, -48), (-16, -36), (-5, -25), (8, -14)), ln=.97, fat=1.02, th=(60, 34), cream=.4, pile=1),
    'right1': dict(turn=-8, fan=((-28, -46), (-17, -44), (-5, -34), (10, -22)), ln=.99, fat=1.05, th=(66, 32), cream=.85, pile=1),
    'left0': dict(turn=16, fan=((-20, 0), (-8, 14), (4, 24), (18, 40)), ln=.96, fat=1.02, th=(52, 60), cream=.4, pile=-1),
    'left1': dict(turn=19, fan=((-24, 2), (-10, 17), (3, 26), (15, 34)), ln=.97, fat=1.05, th=(50, 66), cream=.85, pile=-1),
    'up0': dict(turn=3, fan=((-18, -10), (-6, -4), (2, 1), (10, 5)), ln=1.02, fat=1., th=(44, 26), cream=.35, pile=2),
    'up1': dict(turn=5, fan=((-24, -14), (-9, -6), (2, 1), (14, 8)), ln=1.04, fat=1.03, th=(48, 26), cream=.8, pile=2),
    'down0': dict(turn=3, fan=((-38, -46), (-15, -20), (3, 3), (21, 27)), ln=.82, fat=1.12, th=(74, 80), cream=.45, pile=-2),
    'down1': dict(turn=3, fan=((-46, -58), (-20, -28), (3, 3), (26, 36)), ln=.78, fat=1.18, th=(76, 86), cream=.95, pile=-2),
}


def hand(k):
    """40x40: your left hand from behind, flat on Colin; the bottle is in the other. It is
    built like a hand: a palm that turns on the wrist, four fingers with knuckles that lag
    behind it, a thumb; one light, upper right, over the lot. Cream comes up between the
    fingers and heaps up on the side it's being pushed to"""
    P = HANDS[k]
    Q = 6
    N = 40 * Q
    yy, xx = (np.mgrid[0:N, 0:N] + .5) / Q
    out_ = np.zeros((N, N), np.uint8)
    L = np.array([.62, -.62, .48])
    wx, wy = 17.6, 35.6

    def at(x, y, turn=P['turn']):                   # palm coordinates (y up the hand) -> cell
        t = math.radians(turn)
        return wx + x * math.cos(t) + y * math.sin(t), wy + x * math.sin(t) - y * math.cos(t)

    def body(path, bump=0.):
        """a limb: spheres along a path (x, y, r) -> inside, light -1..1"""
        best = np.full((N, N), 9.)
        nx, ny = np.zeros((N, N)), np.zeros((N, N))
        for x, y, r in path:
            u, v = (xx - x) / r, (yy - y) / r
            d = u * u + v * v
            m = d < best
            best[m], nx[m], ny[m] = d[m], u[m], v[m]
        ins = best < 1
        nz = np.sqrt(np.clip(1 - best, 0, 1))
        return ins, nx * L[0] + ny * L[1] + nz * L[2]

    def tone(lum, hi=.86):
        return np.select([lum > hi, lum > .4, lum > .1, lum > -.38], [NAIL, LI, MI, SH], DE).astype(np.uint8)

    def put_(m, col):
        out_[m] = col[m] if isinstance(col, np.ndarray) else col

    def line(pts, w, col, over=None):
        d = np.full((N, N), 99.)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            l2 = (x1 - x0) ** 2 + (y1 - y0) ** 2 + 1e-6
            t = np.clip(((xx - x0) * (x1 - x0) + (yy - y0) * (y1 - y0)) / l2, 0, 1)
            d = np.minimum(d, np.hypot(xx - x0 - t * (x1 - x0), yy - y0 - t * (y1 - y0)))
        m = d < w / 2
        out_[m & (over if over is not None else True)] = col
    # ---- fingers
    roots = ((-7.4, 12.6), (-3.1, 15.4), (2.0, 16.2), (6.7, 14.6))
    lens = (10.4, 13.6, 14.8, 13.2)
    wid = (2.45, 2.8, 2.95, 2.85)
    F = []
    for (rx, ry), ln, w, (a0, a1) in zip(roots, lens, wid, P['fan']):
        x, y = at(rx, ry)
        path = []
        n = 26
        for i in range(n + 1):
            t = i / n
            a = math.radians(P['turn'] + a0 + (a1 - a0) * t ** 1.2)
            r = w * P['fat'] * (1.02 - .1 * t + .07 * math.cos(t * 6.2 * 2) * (t < .9))
            path.append((x, y, r))
            x += math.sin(a) * ln * P['ln'] / n
            y -= math.cos(a) * ln * P['ln'] / n
        F.append(path)
    tx, ty = at(5.2, 4.4)
    thumb = []
    for i in range(27):
        t = i / 26
        a = math.radians(P['turn'] + P['th'][0] + (P['th'][1] - P['th'][0]) * t)
        thumb.append((tx, ty, (3.7 - .9 * t + .25 * math.cos(t * 9)) * (.5 + .5 * P['fat'])))
        tx += math.sin(a) * 12.6 / 26
        ty -= math.cos(a) * 12.6 / 26
    full = P['cream']
    # ---- cream heaps up ahead of the push, from under the hand
    pile = P.get('pile', 0)

    def dollop(pts):
        ins, lum = body(pts)
        e, _ = body([(x - .55, y + .6, r + .55) for x, y, r in pts])
        out_[e & ~ins] = CE
        out_[ins] = np.where(lum[ins] > -.16, CW, CS)
    w = 1.5 + full * 1.3
    lump = lambda q: w * (1 + .3 * math.sin(q * 2.1 + 1))
    if pile == 1:
        a, b = F[3], thumb
        dollop([(a[j][0] + a[j][2] + w * .45, a[j][1] + 1.5, lump(j / 3.)) for j in range(0, int(9 + 7 * full), 3)])
        dollop([(b[j][0] + 1.6 + w * .2, b[j][1] + b[j][2] + w * .3, lump(j / 3. + 1)) for j in range(8, 26, 3)])
    elif pile == -1:
        a = F[0]
        dollop([(a[j][0] - a[j][2] - w * .35, a[j][1] + .6, lump(j / 3.)) for j in range(0, int(12 + 10 * full), 3)])
        dollop([(*at(-9.6 - w * .2, 11.6 - j * 1.9), lump(j + 2)) for j in range(5)])
    elif pile == 2:
        for q, p in enumerate(F):
            x, y, r = p[-1]
            for i in (-1, 0, 1):
                dollop([(x + i * r * .75, y - r + .3 - w * .1 + abs(i) * .9, lump(i + q * 1.7) * .8)])
    elif pile == -2:
        dollop([(*at(-10.4 + j * 1.1, 5.4 - j * 1.5), lump(j)) for j in range(4)])
        a = thumb
        dollop([(a[j][0], a[j][1] + a[j][2] + w * .3, lump(j / 3.) * .9) for j in range(6, 26, 3)])
    # ---- draw: little finger at the back, each edged in the dark where it lies on the next
    wa, wb = (ARM_X + .5, ARM_Y - 1), (ARM_X - 5.5, ARM_Y + 11)
    wrist = [(wa[0] + (wb[0] - wa[0]) * t, wa[1] + (wb[1] - wa[1]) * t, 6.4) for t in np.linspace(0, 1, 14)]
    palm = [(-3.6, 5.6, 6.2), (-4.6, 9.4, 5.6), (-4.4, 12, 4.4), (0, 7, 7.4), (0, 11, 6.8), (1.6, 13.2, 5.2), (3.4, 7, 6.4), (4.6, 10.4, 5.2), (5.2, 12.4, 4.), (0, 3, 7), (-6., 11.4, 3.4)]
    hull = [(-9.8, 13.4), (-8.6, 8), (-7.2, 2.6), (-6.4, -2), (6, -2), (7.6, 3), (9., 9), (9.6, 13.4), (8, 16.4), (4.4, 17.4), (1.8, 18.2), (-1, 17.6), (-3.6, 17), (-6, 15.4)]
    pm = np.zeros((N, N), bool)
    im = Image.new('1', (N, N))
    ImageDraw.Draw(im).polygon([(x * Q, y * Q) for x, y in smooth([at(*p) for p in hull], 8, True)], fill=1)
    pm = np.asarray(im)

    def limb(path, edge=DE):
        ins, lum = body(path)
        e, _ = body([(x, y, r + .8) for x, y, r in path])
        out_[e & ~ins & (out_ != 0) & (out_ != CW) & (out_ != CS) & (out_ != CE)] = edge
        out_[ins] = tone(lum)[ins]
        return ins, lum
    limb(wrist)
    fm = []
    for p in F:
        fm.append(limb(p))
    # the back of the hand: soft planes, a bump and a dimple at each knuckle, two tendons
    h = np.zeros((N, N))
    for x, y, r in palm:
        cx_, cy_ = at(x, y)
        h = np.maximum(h, np.sqrt(np.clip(r * r - (xx - cx_) ** 2 - (yy - cy_) ** 2, 0, None)))
    for (rx, ry) in roots:                          # knuckles
        cx_, cy_ = at(rx * .94, ry - .6)
        h += 1.5 * np.exp(-((xx - cx_) ** 2 + (yy - cy_) ** 2) / 4.2)
        for t in np.linspace(.35, .86, 7):          # and the tendon down from each
            cx_, cy_ = at(rx * .94 * t, 1 + (ry - 1) * t)
            h += .22 * np.exp(-((xx - cx_) ** 2 + (yy - cy_) ** 2) / 1.8)
    k_ = np.ones(9) / 9
    for _ in range(2):
        h = np.apply_along_axis(lambda v: np.convolve(v, k_, 'same'), 0, h)
        h = np.apply_along_axis(lambda v: np.convolve(v, k_, 'same'), 1, h)
    gy, gx = np.gradient(h, 1 / Q)
    n_ = np.sqrt(gx ** 2 + gy ** 2 + 1)
    lum = (-gx * L[0] - gy * L[1] + L[2] * 1.25) / n_
    put_(pm, tone(lum, .93))
    # where the fingers leave the palm
    for i in range(3):
        a, b = F[i], F[i + 1]
        x, y = (a[0][0] + b[0][0]) / 2, (a[0][1] + b[0][1]) / 2
        u, v = (a[8][0] + b[8][0]) / 2, (a[8][1] + b[8][1]) / 2
        if full < .6:
            line([(x + (u - x) * .2, y + (v - y) * .2), (x + (u - x) * .75, y + (v - y) * .75)], 1.0, DE)
    # thumb over the palm
    ins, lum = body(thumb)
    e, _ = body([(x, y, r + .8) for x, y, r in thumb])
    ex, ey = at(4.2, 8.5)
    side = (xx - ex) * math.cos(math.radians(P['turn'])) + (yy - ey) * math.sin(math.radians(P['turn'])) > 1.4
    out_[e & ~ins & side & (out_ != 0) & (out_ != CW) & (out_ != CS) & (out_ != CE)] = DE
    root = np.hypot(xx - thumb[0][0], yy - thumb[0][1]) < 3.4
    out_[ins & ~(root & pm)] = tone(lum)[ins & ~(root & pm)]
    # creases over the middle joints, nails
    for p, ln in list(zip(F, lens)) + [(thumb, 12)]:
        for j, w in ((11, .62), (18, .5)) if p is not thumb else ((15, .6),):
            x, y, r = p[j]
            u, v, _ = p[j + 1]
            d = math.hypot(u - x, v - y)
            nx, ny = -(v - y) / d, (u - x) / d
            if j != 18:
                line([(x - nx * r * w, y - ny * r * w), (x + nx * r * w * .6, y + ny * r * w * .6)], .85, SH)
        x, y, r = p[-2]
        u, v, _ = p[-1]
        d = math.hypot(u - x, v - y)
        ux, uy = (u - x) / d, (v - y) / d
        cx_, cy_ = x + ux * r * .28 + .35, y + uy * r * .28
        s, t = (xx - cx_) * ux + (yy - cy_) * uy, -(xx - cx_) * uy + (yy - cy_) * ux
        nail = (np.abs(s / (r * .5)) ** 2.6 + np.abs(t / (r * .48)) ** 2.6) < 1
        ring = (np.abs(s / (r * .5 + .6)) ** 2.6 + np.abs(t / (r * .48 + .6)) ** 2.6) < 1
        out_[ring & ~nail & (s < .5)] = SH
        out_[nail] = NAIL
    # ---- and comes up between the fingers in little tongues, thin at the web and fat at the end
    for i in range(3):
        a, b = F[i], F[i + 1]
        q0, q = 4, int(8 + full * (8, 10, 7)[i])
        pts = []
        for j in range(q0, q):
            t = (j - q0) / max(1, q - q0 - 1)
            pts.append(((a[j][0] + b[j][0]) / 2, (a[j][1] + b[j][1]) / 2, .8 + full * (.1 + 1.25 * t ** 3) + .25 * t))
        dollop(pts)
    # ---- vote the pixels down, ink the outline
    b = out_.reshape(40, Q, 40, Q).swapaxes(1, 2).reshape(40, 40, Q * Q)
    n = np.stack([(b == q).sum(-1) for q in range(16)], -1).astype(float)
    solid = n[..., 1:].sum(-1) >= Q * Q / 2
    n[..., DE] *= 1.5
    n[..., SH] *= 1.1
    o = np.where(solid, n[..., 1:].argmax(-1) + 1, 0).astype(np.uint8)
    m = o > 0
    skin = m & (o != CW) & (o != CS) & (o != CE)
    e = grow(m) & ~m
    # ink round skin; cream has its own blue edge
    o[e & grow(skin)] = 1
    # a lone pixel joins its neighbours
    for _ in range(2):
        p = np.pad(o, 1)
        nb = np.stack([p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]], -1)
        for y in range(40):
            for x in range(40):
                v = o[y, x]
                if v and v not in (1,) and not (nb[y, x] == v).any():
                    q = [int(w) for w in nb[y, x] if w and w != 1]
                    if q:
                        o[y, x] = max(set(q), key=q.count)
    o[35:] = armcells(0, 35, 40, 5)               # the wrist goes over to the arm's own drawing
    return o


HEM = 62.                                         # where the sleeve starts, along the arm
SEG = 8 * math.sqrt(5)                            # a piece of the arm, along it
# the sleeve's two pieces, and what's on the one with the hem: any of them goes with any other. Creases: where from,
# how far down the arm it runs on its way across, from which side to which, how wide it starts; where there's a
# light on it; how the cloth bags out on the shady side, and the sunny one
SLEEVE = {
    3: (((8, 6, -1, .0, 1.6),), (9, 17.9), (0, .3)),
    4: (((5.5, 9, -1, .45, 2.0), (14, 3, -1, -.42, 1.4)), (0, 6), (.9, .5)),
    5: (((11.5, 4.5, -1, -.12, 1.5),), (4, 17.9), (.1, -.8)),
}


def arm_at(x, y):
    """your arm at a point of the hand's cell -> colour, 0 outside. s = px down from
    the wrist, t = px across (right is +)"""
    q = math.sqrt(5)
    fx, fy = x - ARM_X, y - ARM_Y
    s, t = (2 * fy - fx) / q, (2 * fx + fy) / q
    hw = np.interp(s, (0, 9, 24, 40, 56, HEM - .01, HEM, HEM + 7, 999), (6.3, 6.1, 7.6, 8.7, 8.5, 8.3, 9.9, 9.6, 9.6))
    k = min(5, max(3, int((y - 40) // 16)))       # which piece this is, and how far down it
    down = s - (40 + 16 * k - ARM_Y) * q / 2
    folds, shine, bag = SLEEVE[k]
    if s > HEM + 3.4:
        hw += bag[t > 0] * math.sin(math.pi * min(1, max(0, (down + t / 2) / SEG))) ** 2 * 1.2
    band = 12 <= s + 1.4 * (t / hw) ** 2 < 20
    if band:
        hw += .7
    if abs(t) > hw:
        return 0
    n = t / hw
    r = s + 1.6 * n * n                           # rings round it bow towards the hand
    if band:
        if r < 14:
            return 7
        return 14 if .5 < n < .8 else 5 if n > -.15 else 13 if n > -.5 else 6
    if s < HEM:
        if 20 <= r < 21.2 or HEM - 2.6 < r:       # the band's shadow, the sleeve's
            return SH if n > -.5 else DE
        m = n + .09 * math.sin(s * .16 + 1)
        if 3 < s < 9 and (s - 6) ** 2 / 7 + (t - 3.6) ** 2 / 4 < 1:
            return LI if t > 2.4 else SH          # the wrist bone
        d = s - 50 - 3 * (1 - n)                  # the crook of the elbow
        if .05 < n < .75 and abs(d) < .7:
            return SH
        return LI if m > .2 else MI if m > -.18 else SH if m > -.8 or s < 14 else DE
    p = r - HEM
    if p < 2:
        return 7
    if p < 3.2:
        return 6
    c = 0
    for a, run, n0, n1, w in folds:
        u = (n - n0) / (n1 - n0)
        if not 0 <= u <= 1.02:
            continue
        d = down - a - run * u ** 1.3
        w *= 1 - .5 * u
        if 0 <= d < w:
            return 6 if n < .2 else 13
        if -1.6 < d < 0 and u < .8:               # the light catches the edge above it
            c = 14 if n > .1 else 5 if n > -.72 else 13
        if w <= d < w + 1.2 and u < .6 and n > -.45:
            c = 13
    if c:
        return c
    m = n + .07 * math.sin(s / SEG * 2 * math.pi)
    lit = .5 + .08 * math.sin(s / SEG * 2 * math.pi + 1)
    return 14 if lit < n < lit + .24 and shine[0] < down + t * .5 < shine[1] else 5 if m > -.08 else 13 if m > -.5 else 6


def armcells(x0, y0, w, h):
    """a window on the arm, in the pixels of the hand's cell"""
    v = np.array([[arm_at(x0 + i - .5, y0 + j - .5) for i in range(w + 2)] for j in range(h + 2)], np.uint8)
    m = v > 0
    e = np.zeros_like(m)
    e[1:] |= m[:-1]
    e[:-1] |= m[1:]
    e[:, 1:] |= m[:, :-1]
    e[:, :-1] |= m[:, 1:]
    return np.where(m, v, e)[1:-1, 1:-1].astype(np.uint8)




def armseg(k):
    """32x16, the k-th piece of arm under the hand: wrist, forearm, elbow, hem, and
    two of sleeve that go on for ever in any order"""
    return armcells(-6 - 8 * k, 40 + 16 * k, 32, 16)


def chand():
    """40x48: Colin's hand, a big flat NO.
    Sun from the upper right: each finger rolls from light to rose to mauve"""
    c = Cell(40, 48)
    I, L, F, S, D = 1, 10, 11, 12, 13

    def tube(p, q, w):
        (x, y), (u, v) = p, q
        c.line([p, q], S, w)
        c.line([(x + .8, y), (u + .8, v)], F, w - 1.7)
        c.line([(x + w * .24, y), (u + w * .24, v + .6)], L, 1.5)
    fing = [((10, 22), (7.5, 8), 6.6), ((17, 20), (16, 4.4), 6.8), ((24, 20), (25, 5), 6.8), ((30, 23), (33.4, 10.5), 6.2)]
    for p, q, w in fing:
        c.line([p, q], I, w + .8)
    c.line([(12, 34), (5, 27)], I, 7.2)
    for p, q, w in fing:
        tube(p, q, w)
    palm = [(7, 22), (14, 18.6), (26, 18.6), (33, 23), (33.6, 32), (29, 39), (20, 41), (11, 39), (7, 31)]
    c.blob(palm, F)
    c.blob([(7, 22), (10.4, 21), (10.6, 31), (16, 38), (28, 38.6), (20, 41), (11, 39), (7, 31)], S)
    c.line([(12, 34), (5, 27)], S, 6.4)
    c.line([(13, 33.4), (5.8, 26.4)], F, 4.2)
    # pads that catch the light, and the hollow between them
    c.blob([(25, 27), (30, 25), (32, 30), (29.6, 35.4), (25.6, 34)], L)
    c.blob([(13, 31), (16.6, 30), (18.4, 34), (17, 37), (13.6, 35.6)], L)
    c.curve([(11.4, 28.4), (18, 25.8), (28.6, 25)], S, 1.5)
    c.curve([(12.6, 25), (18.4, 29), (21, 37.6)], S, 1.5)
    for p, q, w in fing:                              # the joints
        (x, y), (u, v) = p, q
        for t in (.36, .7):
            a, b = x + (u - x) * t, y + (v - y) * t
            c.line([(a - w * .26, b + .3), (a + w * .2, b + .3)], S, 1)
    c.rect(12, 38, 28, 49, F)
    c.rect(12, 39, 17, 49, S)
    c.rect(25, 41, 27, 49, L)
    c.curve([(13, 40), (20, 41.6), (27, 40)], D, 1.2)
    return c.done(outline=1, thin=(10, 12, 13))


UP_AT = -19, -6                                   # where the thumb's picture starts, in the hand's cell


def thumbs_up(w=64, h=88):
    """Colin's own right hand, thumb up, and his arm from the elbow: fine, it was nice.
    Built like your hand is (spheres along bones, one sun, upper right), so the wrist is
    narrower than the hand and the arm, and each finger has a light side and a dark one"""
    Q = 6
    yy, xx = (np.mgrid[0:h * Q, 0:w * Q] + .5) / Q
    xx, yy = xx + UP_AT[0], yy + UP_AT[1]
    o, L = np.zeros(xx.shape, np.uint8), (.60, -.62, .50)
    wx, wy = 16.5, 37.                            # the wrist

    def at(x, y, t=math.radians(12)):             # (it's drawn upright, and turns)
        u, v = x - wx, y - wy
        return wx + u * math.cos(t) - v * math.sin(t), wy + u * math.sin(t) + v * math.cos(t)

    def bones(*pts, n=22):
        r = [[a + (b - a) * i / n for a, b in zip(p, q)] for p, q in zip(pts, pts[1:]) for i in range(n)]
        return [(*at(x, y), z) for x, y, z in r + [pts[-1]]]

    def body(path):
        best = np.full(xx.shape, 9.)
        nx, ny = np.zeros(xx.shape), np.zeros(xx.shape)
        for x, y, r in path:
            u, v = (xx - x) / r, (yy - y) / r
            d = u * u + v * v
            m = d < best
            best[m], nx[m], ny[m] = d[m], u[m], v[m]
        return best < 1, nx * L[0] + ny * L[1] + np.sqrt(np.clip(1 - best, 0, 1)) * L[2]

    def limb(path):                               # edged in its own shade where it lies on the last
        ins, lum = body(path)
        e, _ = body([(x, y, r + .85) for x, y, r in path])
        o[e & ~ins & (o != 0)] = 13
        o[ins] = np.select([lum > .9, lum > .36, lum > -.22], [10, 11, 12], 13)[ins]
    a = math.radians(12)
    limb([(wx - math.sin(a) * s - .2, wy - 2 + math.cos(a) * s, np.interp(s, (0, 4, 9, 20, 34, 60), (5.5, 5.1, 5.5, 7.2, 8.6, 9.4))) for s in np.arange(-3, 62, .7)])
    limb(bones((15.5, 35.5, 5.6), (14.6, 30, 6.8), (14.6, 25.5, 6.6)))
    ins, _ = body(bones((17, 34, 6.4), (18, 29, 8.2), (19, 25, 7.2)))
    o[ins & (o == 0)] = 12
    for q in (((17.5, 37.2, 2.5), (27.4, 36.2, 2.6), (28.4, 35.8, 2.5)), ((17, 32.4, 2.9), (30.2, 31.2, 3.), (31.4, 30.8, 2.8)),
              ((17, 27.2, 3.), (31.4, 25.8, 3.2), (32.6, 25.4, 3.)), ((17, 22, 3.), (30.2, 20.4, 3.1), (31.4, 20.2, 2.9))):
        limb(bones(*q))                           # fingers, the little one first
    limb(bones((16.2, 27.5, 5.2), (15.2, 21.5, 4.9), (14.8, 16, 4.15), (14.2, 12.4, 4.2), (12.6, 8.2, 3.9), (10.6, 5., 3.3)))
    b = o.reshape(h, Q, w, Q).swapaxes(1, 2).reshape(h, w, Q * Q)
    n = np.stack([(b == q).sum(-1) for q in range(16)], -1).astype(float)
    solid = n[..., 1:].sum(-1) >= Q * Q / 2
    n[..., 13] *= 1.3
    r = np.where(solid, n[..., 1:].argmax(-1) + 1, 0).astype(np.uint8)
    r[grow(r > 0) & (r == 0)] = 1
    r[80 - UP_AT[1]:] = 0                         # (the bottom of the screen)
    return r


def thumb_pack():
    """the same, cut up for the hand's slot, 5 x 6 tiles: six 16x16s, and the odd 8x8s down the side and in four
    holes on the sheet -> the slot's picture, those four, [(dx, dy, tile column, row (None: hole number), big)]"""
    a = thumbs_up()
    left = {(x, y) for y in range(a.shape[0] // 8) for x in range(a.shape[1] // 8) if a[y * 8:y * 8 + 8, x * 8:x * 8 + 8].any()}
    slot, holes, r = np.zeros((48, 40), np.uint8), [], []
    big = [(x, y) for x, y in sorted(left, key=lambda c: (c[1], c[0]))]
    n = 0
    for x, y in big:
        c = {(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)}
        if n < 6 and c <= left:
            left -= c
            tx, ty = n % 2 * 2, n // 2 * 2
            slot[ty * 8:ty * 8 + 16, tx * 8:tx * 8 + 16] = a[y * 8:y * 8 + 16, x * 8:x * 8 + 16]
            r.append((x * 8, y * 8, tx, ty, 1))
            n += 1
    free = [(tx, ty) for ty in range(6) for tx in range(5) if not slot[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8].any()]
    for x, y in sorted(left):
        c = a[y * 8:y * 8 + 8, x * 8:x * 8 + 8]
        if free:
            tx, ty = free.pop(0)
            slot[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = c
        else:
            tx, ty = len(holes), None
            holes.append(c)
        r.append((x * 8, y * 8, tx, ty, 0))
    return slot, holes, [(x + UP_AT[0] - 20, y + UP_AT[1] - 24, tx, ty, b) for x, y, tx, ty, b in r]


def arm():
    """8x16 and 16x16: more of his forearm, its shady edge and its sunny one. Stacked, each pair two and one px
    further left than the last (m_fore), so it leans, and widens towards the elbow"""
    a, b = np.zeros((16, 8), np.uint8), np.full((16, 16), 11, np.uint8)
    for y in range(16):
        x = 1 - y // 8
        a[y, x:] = [1] + [12] * 5 + [11] * (2 - x)
    b[:, 15], b[:, 12:14] = 1, 10
    return a, b


def hat():
    """64x48: half of an enormous straw hat, pulled right down over the hair, woven in
    rings. One drawing, two palettes, so each index is a pair of straws, what the sun
    makes of the right half and of the left: 2 the crown's top (blazing, light), 13 its
    side (light, shade), 3 the front, the same on both, so the middle has no seam, 4
    the grooves and the turned-under edge. 5 6 10 the band. What it throws on his brow
    is painted on his brow (hat_shade in ev_sun.s)"""
    X = 64
    W, H = 128, 48
    y, x = np.mgrid[0:H, 0:W].astype(float)
    u = (x + .5 - X) / 53.
    au = np.abs(u)
    crown = mask(lambda c: c.blob([(X - 52, 38), (X - 51, 27), (X - 46, 15), (X - 34, 5.6), (X - 18, 1.8), (X, 2.2), (X + 18, 1.8), (X + 34, 5.6), (X + 46, 15), (X + 51, 27), (X + 52, 38), (X, 42)], 1), W, H)
    brim = mask(lambda c: c.blob([(X - 63, 33.4), (X - 52, 30), (X, 28), (X + 52, 30), (X + 63, 33.4), (X + 60, 38), (X + 44, 42.4), (X + 22, 45), (X, 45.8), (X - 22, 45), (X - 44, 42.4), (X - 60, 38)], 1), W, H)
    a = np.zeros((H, W), np.uint8)
    # the crown: rings of straw bow with the dome; light and shade change from ring to ring
    bow = y + 9 * u * u
    ring = np.floor(bow / 4)
    f = bow - ring * 4
    wob = .07 * np.sin(ring * 2.3 + 1) + .03 * np.sin(x * .5 + ring * 3)
    a[crown] = 3
    top = (bow < 14.5 + 3 * np.sin(ring * 1.9)) & (au > .05 + .5 * wob) & (au < .62 + wob)
    a[crown & (au > .5 + wob + .012 * np.maximum(0, 20 - bow))] = 13
    a[crown & top] = 2
    # grooves: a line between rings, broken where a straw goes over
    seg = np.floor((x + ring * 13) / 5)
    a[crown & (f >= 3) & ((seg * 7 + ring * 5) % 6 > (1.4 + 1.6 * (au < .5)))] = 4
    a[crown & (au > .955)] = 4
    # the band
    v = 25.4 + 6.2 * (1 - u * u)
    band = crown & (y > v) & (y < v + 8)
    a[band] = 5
    a[band & (y > v + 5.4)] = 6
    a[band & (y < v + 2.4) & (y >= v + 1) & (au > .34) & (au < .8)] = 10
    a[band & (np.abs(au - .9) < .02)] = 6
    a[crown & (y > v - 1) & (y <= v)] = 1
    # the brim: comes at you over the lot, light on top, turned under in the dark
    e = 30.5 + 7.4 * np.sqrt(np.maximum(0, 1 - (u * .9) ** 2))
    b = brim & ((y > e) | ~crown)
    w = y - e
    a[b] = 3
    a[b & (au > .42 + .06 * np.sin(np.floor(w / 2) * 2.4)) & (w < 5.4)] = 13
    a[b & (w >= 1) & (w < 3.2) & (au > .22) & (np.floor((x + 5) / 9) % 4 != 1) & (au < 1.08)] = 2
    a[b & (w >= 3) & (w < 4) & (np.floor((x + np.where(x < X, 3, 0)) / 7) % 3 != 0)] = 4
    lip = 35.4 + 7.9 * np.sqrt(np.maximum(0, 1 - ((x + .5 - X) / 62.5) ** 2))
    a[brim & (y > lip - .9)] = 4
    a[brim & (y > lip + .5)] = 6
    a[b & (w < 1) & crown] = 1
    # frayed straws along the edge
    m = a > 0
    for q, n in ((8, 1), (19, 2), (33, 1), (47, 2), (58, 1)):
        yy = np.flatnonzero(m[:, q])[-1]
        if yy + n < H - 1:
            a[yy + 1:yy + 1 + n, q] = 4
            a[yy + 1, q + 1] = 4
    m = a > 0
    a[grow(m) & ~m] = 1
    return a[:, :64]


def towel():
    """64x48: his towel, its left edge to its middle (the right side is the same turned round,
    in the hat's two palettes, so that each fold is lit on the side of the sun: 7 and 14
    white cloth, 15 8 9 teal, 10 5 6 the hem). It hangs from his fists at x 16-32: the hem
    swags between them, creases fan out below them, and the folds then fall straight, so
    the middle 16 rows can repeat"""
    W, H = 64, 48
    y, x = np.mgrid[0:H, 0:W].astype(float)
    x += .5
    # the hem's line: down from the fist to his ear, and down to the middle
    top = np.where(x < 19, 4.2 * (np.maximum(0, 19 - x) / 19) ** 1.5, np.where(x < 28, 0, 7. * (1 - ((56 - x) / 28) ** 2)))
    top = np.maximum(0, np.round(top + 1))
    d = y - top
    # folds: ridge positions and widths; gathered under the fist, wide in the middle
    val = np.array([-3., 6.5, 14.5, 20.5, 25.5, 31.5, 39.5, 48., 64., 72.])      # valleys
    # they fan out: closer together at the top near the fist
    pull = np.clip(1 - y / 16, 0, 1) ** 1.2
    X_ = np.zeros((H, W, len(val)))
    for i, v in enumerate(val):
        X_[..., i] = v + (24 - v) * .34 * pull * np.exp(-((v - 24) / 20.) ** 2)
    k = (x[..., None] > X_).sum(-1) - 1
    k = np.clip(k, 0, len(val) - 2)
    lo, hi = np.take_along_axis(X_, k[..., None], -1)[..., 0], np.take_along_axis(X_, k[..., None] + 1, -1)[..., 0]
    t = (x - lo) / (hi - lo)                      # 0-1 across a fold; the outside of the cloth is on the left
    teal = k % 2 == 1
    a = np.where(teal, 8, 7).astype(np.uint8)
    a[~teal & (t > .62)] = 14                     # the inner flank
    a[teal & (t > .66)] = 9
    a[teal & (t > .18) & (t < .42)] = 15
    a[(x - lo < 1.) & (k > 0)] = 9                # the valley itself
    # a swag crease from fist to fist
    for depth, w_ in ((6.4, 1.), (9.6, 1.)):
        c_ = 4 + depth * (1 - ((56 - x) / 27) ** 2) + 3
        m = (x > 30 + depth * .6) & (np.abs(y - np.round(c_ + 1)) < w_) & (y < 16)
        a[m] = np.where(teal, 9, 14)[m]
    # hem
    a[d < 6] = np.where(teal, 14, 14)[d < 6]
    a[(d >= 1) & (d < 5)] = 5
    a[(d >= 1) & (d < 2.2) & (t > .1) & (t < .6)] = 10
    a[(d >= 3) & (d < 5) & (t > .62)] = 6
    a[(d >= 4) & (d < 5)] = 6
    a[(d >= 0) & (d < 1)] = 1
    a[d < 0] = 0
    # the other end: a woven band, then fringe in tassels
    b = y >= 34
    a[b & (y < 38)] = 5
    a[b & (y < 35) & (t > .1) & (t < .6)] = 10
    a[b & (y < 38) & ((y >= 37) | (t > .62))] = 6
    f = (x - .5) % 4
    ln = 45 + ((x // 4) * 5 % 3 > 0) - 1. * ((x // 4) % 3 == 1)
    fr = y >= 38
    a[fr] = 7
    a[fr & (f == 0)] = 1
    a[fr & (f == 1)] = 14
    a[fr & (y == 38)] = 14
    a[fr & (y > ln)] = 0
    m = a > 0
    a[grow(m) & ~m & (y > 40)] = 1
    a[(x < 1) & (a > 0)] = 1
    return a


def grip():
    """24x16: fingers over the towel's edge (nose palette)"""
    c = Cell(24, 16)
    for i in range(4):
        up = 1 if i in (1, 2) else 0
        c.rect(1 + i * 5.2, 2 - up, 7.8 + i * 5.2, 15, 1, 3)
        c.rect(2.1 + i * 5.2, 3.1 - up, 6.7 + i * 5.2, 13.9, 11, 2)
        c.rect(2.1 + i * 5.2, 5, 3.4 + i * 5.2, 13.6, 12, 1)
        c.rect(5 + i * 5.2, 4 - up, 6.2 + i * 5.2, 7, 10, .6)
        c.rect(3 + i * 5.2, 9, 6 + i * 5.2, 10, 12, .4)
    return c.done(outline=0, thin=(10, 12,))


def shades():
    """48x32: the left half of the sunglasses"""
    c = Cell(96, 32)
    X = 48
    for s in (-1, 1):
        c.blob([(X + s * 6, 7), (X + s * 26, 5), (X + s * 43, 7), (X + s * 43, 16), (X + s * 34, 26), (X + s * 20, 27), (X + s * 9, 19)], 12)
        c.poly([(X + s * 40, 6), (X + s * 46, 4), (X + s * 46, 9), (X + s * 41, 11)], 12)
    c.curve([(X - 9, 10), (X, 7), (X + 9, 10)], 12, 3.4)
    c.poly([(X - 35, 9), (X - 28, 9), (X - 33, 20), (X - 38, 15)], 15)
    c.poly([(X - 24, 9), (X - 21, 9), (X - 27, 22), (X - 30, 21)], 9)
    return c.done(outline=1, thin=(9, 15))[:, :48]


# a horsefly, going right: wings up, wings back
FLY = """
................
.kkkk...........
.kWwwkk.........
.kwWwwbkk.......
..kbwWwbbk......
...kkbwwbbkkkk..
..kkkkkbbkgrrrk.
.kbddbdkkggrWrk.
kdbddbddkgdrrrk.
kdbddbddkddmrmk.
.kkkkkkkkkkkkk..
...k..k..k..k...
..k..k....k..k..
..k..k....k...k.
................
................
""", """
................
................
................
................
................
..........kkkk..
.kkkkkkkkkgrrrk.
kwWwwwwwbbkrWrk.
.kkbbwwbbkdrrrk.
kdbkkkkkkddmrmk.
.kbddbddkkkkkk..
..kkkkkk..k.k...
...k..k...k..k..
..k..k.....k..k.
................
................
"""
FLY_KEY = {'.': 0, 'k': 1, 'w': 2, 'W': 3, 'r': 4, 'b': 7, 'd': 8, 'g': 14, 'm': 13}


def fx():
    """small stuff -> {name: index picture}"""
    r = {}

    def mk(w, h, fn, outline=1, thin=()):
        c = Cell(w, h)
        fn(c)
        return c.done(outline=outline, thin=thin)
    r['blob1'] = mk(16, 16, lambda c: (c.ell(8, 8, 6.4, 6.4, 6), c.ell(7.4, 7.2, 5.2, 5.2, 5)))
    r['blob2'] = mk(16, 16, lambda c: (c.ell(8, 8, 4.4, 4.4, 6), c.ell(7.6, 7.4, 3.4, 3.4, 5)))
    r['splat'] = mk(32, 32, lambda c: (
        c.blob([(3, 14), (8, 8), (13, 10), (15, 3), (20, 9), (27, 5), (25, 13), (30, 18), (24, 20), (26, 28), (19, 24), (14, 30), (12, 23), (4, 24), (8, 18)], 6),
        c.blob([(6, 14), (9, 10), (14, 11.5), (16, 6), (20, 11), (25, 8), (23, 14), (26, 17), (21, 18.5), (22, 23), (17, 21), (13, 25), (11, 20), (7, 20), (9.5, 17)], 5)))
    r['drop'] = mk(8, 8, lambda c: (c.ell(4, 4, 2.4, 2.4, 6), c.ell(3.6, 3.6, 1.7, 1.7, 5)))
    r['drop2'] = mk(8, 8, lambda c: c.ell(4, 4, 1.4, 1.4, 5))
    star = lambda c, n: c.poly([(n + n * (1 if i % 2 == 0 else .28) * math.sin(math.pi * i / 4), n - n * (1 if i % 2 == 0 else .28) * math.cos(math.pi * i / 4)) for i in range(8)], 6)
    r['spark'] = mk(16, 16, lambda c: (star(c, 8), c.ell(8, 8, 2.6, 2.6, 3)), 0)
    r['spark2'] = mk(8, 8, lambda c: (star(c, 4), c.ell(4, 4, 1.2, 1.2, 3)), 0)
    r['steam'] = mk(16, 16, lambda c: (c.ell(6, 9, 4.6, 4.2, 11), c.ell(10.6, 7, 3.8, 3.6, 11), c.ell(9, 11, 4, 3, 2), c.ell(6, 8, 3, 2.6, 3)))
    for i, t in enumerate(FLY):
        r['fly%d' % (i + 1)] = np.array([[FLY_KEY[ch] for ch in ln] for ln in t.split()], np.uint8)

    def cross(c, on):                              # a quarter; mirrored three ways
        c.ell(16, 16, 11.4, 11.4, 1)
        c.ell(16, 16, 10.4, 10.4, 5 if on else 4)
        c.ell(16, 16, 7.6, 7.6, 1)
        c.ell(16, 16, 6.8, 6.8, 0)
        c.rect(14, 1, 17, 11, 1)
        c.rect(15, 2, 17, 10, 3)
        c.rect(1, 14, 11, 17, 1)
        c.rect(2, 15, 10, 17, 3)
    r['cross'] = mk(16, 16, lambda c: cross(c, 0), 0)
    r['cross2'] = mk(16, 16, lambda c: cross(c, 1), 0)
    # over the bit he's missed: a fat arrow pointing down, the left half (mirrored for the right)
    r['arrow'] = np.array([[0 if ch == '.' else int(ch) for ch in ln] for ln in (
        '....1111 ....1333 ....1666 ....1666 ....1666 ....1666 11111666 13666666 '
        '.1566666 ..156666 ...15666 ....1566 .....156 ......15 .......1 ........').split()], np.uint8)
    r['pupil'] = mk(16, 16, lambda c: (c.ell(8, 8, 6.2, 6.2, 1), c.ell(8, 8, 5.2, 5.2, 4), c.ell(8, 9.4, 4.2, 3.6, 5), c.ell(8, 8, 2.5, 2.5, 1), c.ell(10, 5.4, 1.6, 1.6, 2)), 0)
    r['pupil2'] = mk(16, 16, lambda c: (c.ell(8, 8, 4.4, 4.4, 4), c.ell(8, 8.8, 3.4, 3, 5), c.ell(8, 8, 1.7, 1.7, 1), c.ell(9.6, 6.2, 1, 1, 2)), 0)
    return r


DIGITS = ('0110 1001 1001 1001 1001 0110', '0010 0110 0010 0010 0010 0111', '1110 0001 0010 0100 1000 1111', '1110 0001 0110 0001 0001 1110',
          '0010 0110 1010 1111 0010 0010', '1111 1000 1110 0001 0001 1110', '0110 1000 1110 1001 1001 0110', '1111 0001 0010 0010 0100 0100',
          '0110 1001 0110 1001 1001 0110', '0110 1001 1001 0111 0001 0110', '0000 0100 1110 0100 0000 0000', '0000 0000 1110 0000 0000 0000')


def digit(i):
    """8x8: 0-9 + -, outlined, for the points that float up from his face. 15 is red in the
    ui palette and gold in the bottle's"""
    a = np.zeros((8, 8), np.uint8)
    for j, r in enumerate(DIGITS[i].split()):
        for k, v in enumerate(r):
            if v == '1':
                a[1 + j, 1 + k] = 15
    m, e = a > 0, a > 0
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            e = e | np.roll(m, (dy, dx), (0, 1))
    a[e & ~m] = 1
    return a


BUBBLES = ('WHAT', 'DUDE!', 'WHY', 'WH-WHY', 'MY EYES!', 'IS THIS|COLD?', 'AHH.. AHH', 'CHOO!', 'NOPE.', 'LA LA LA', 'BLEHH!',
           'NOT MY|HAIR!', 'HEE HEE!', "OK. THAT|WAS NICE", 'SECOND|COAT?!', 'OW.', 'STOP!', 'HEY!', 'THANKS!', 'HONK?')


def bubble(text):
    """64x32, only colours 0, 1, 3 (two bitplanes). Tail at the lower right."""
    lines = text.split('|')
    ws = [sum(len(FONT5[ch].split()[0]) + 1 for ch in t) - 1 for t in lines]
    H = 7 * len(lines) + 2 * (len(lines) - 1) + 8
    W = min(62, max(ws) + 10)
    x0, y0 = 62 - W, 24 - H
    c = Cell(64, 32)
    c.poly([(47, y0 + H - 3), (57, y0 + H - 3), (62, y0 + H + 6)], 3)
    c.rect(x0 + 1, y0 + 1, x0 + W - 1, y0 + H - 1, 3, 5)
    a = c.done(outline=1)
    for i, t in enumerate(lines):
        x = x0 + (W - ws[i]) // 2
        for ch in t:
            x += glyph(a, x, y0 + 4 + i * 9, ch, 1, True) + 1
    return a


# 1 ink, 2-4 skin, 5 6 straw, 7 hair, 8-10 chair, 11 12 shirt, 13 white, 14 15 shorts / shades
def sitter(k):
    """40x56: a friend in a red Adirondack chair with a cold one, facing Colin:
    k = 0 watching, 1 head back and roaring, feet off the ground, 2 folded in
    half, slapping a knee, 3 taking a sip. Everything but the head, which is seated()'s:
    -> what's behind that, what's in front (an arm and a glass), the top of the neck, the tilt"""
    c = Cell(40, 56)
    J = [dict(sh=(13, 26), hd=(17, 14.6), tilt=2, el=(17.4, 35), ha=(26.4, 32), kn=((29.4, 41), (27, 41)), ft=((31, 52.4), (24, 52.6))),
         dict(sh=(12, 26), hd=(12, 14.4), tilt=-26, el=(17, 34.6), ha=(27, 29), kn=((28.4, 37), (25, 39)), ft=((36, 45.4), (31, 50))),
         dict(sh=(18, 27), hd=(26, 19), tilt=30, el=(20, 35), ha=(29.6, 38), kn=((29.4, 41), (27, 41)), ft=((31, 52.4), (24, 52.6))),
         dict(sh=(13, 26), hd=(16, 14.6), tilt=-10, el=(20, 34), ha=(25.6, 23), kn=((29.4, 41), (27, 41)), ft=((31, 52.4), (24, 52.6)))][k]
    hx, hy = J['hd']
    t = math.radians(J['tilt'])
    R2 = lambda pts: [(hx + x * math.cos(t) - y * math.sin(t), hy + x * math.sin(t) + y * math.cos(t)) for x, y in pts]

    def slab(a, b, w, col, lit=None, sh=None):
        """a plank or a limb: outline, body, a lit edge on the sun's side, a shaded one"""
        c.line([a, b], 1, w + 2)
        c.line([a, b], col, w)
        if sh:
            c.line([(a[0] - w * .24, a[1] + w * .26), (b[0] - w * .24, b[1] + w * .26)], sh, w * .5)
        if lit:
            c.line([(a[0] + w * .24, a[1] - w * .24), (b[0] + w * .24, b[1] - w * .24)], lit, w * .42)
    # the chair behind him: a fan of slats, the far legs
    slab((25.6, 44), (27, 54), 2.6, 10)
    slab((8.6, 44), (5, 54), 2.8, 10)
    c.poly([(1.4, 15), (6, 11), (14, 40), (7, 46)], 1)
    c.poly([(2.4, 15.4), (5.6, 12.6), (13, 40), (7.8, 44)], 9)
    c.poly([(2.4, 15.4), (3.6, 14.4), (9.4, 42.6), (7.8, 44)], 10)
    c.line([(4.6, 14.4), (11, 40)], 10, .9)
    c.line([(5.6, 13), (9, 26)], 8, 1.1)
    # the seat, sloping back
    c.poly([(6, 47), (29, 43), (29.6, 47), (8, 51)], 1)
    c.poly([(7.4, 48), (28, 44.4), (28.4, 46), (8.6, 49.8)], 9)
    # torso: an open teal shirt over white
    sx, sy = J['sh']
    hipx, hipy = 12.6, 42
    dx, dy = hipx - sx, hipy - sy
    d = math.hypot(dx, dy)
    ux, uy = dx / d, dy / d
    p = lambda a, b: (sx + ux * a * d + uy * b, sy + uy * a * d - ux * b)
    c.blob([p(-.22, -5), p(-.3, 1.6), p(-.1, 7), p(.5, 8.4), p(1.02, 7), p(1.12, 0), p(1., -6.6), p(.4, -7.4)], 1)
    c.blob([p(-.14, -4.2), p(-.2, 1.2), p(-.04, 5.8), p(.5, 7.2), p(.98, 5.8), p(1.02, 0), p(.94, -5.4), p(.4, -6.2)], 12)
    c.blob([p(-.12, -1), p(-.18, 1.4), p(-.04, 5.8), p(.5, 7.2), p(.96, 5.8), p(.9, 2), p(.4, .6)], 11)
    c.blob([p(-.1, 3.4), p(.1, 5.8), p(.5, 7.2), p(.96, 5.8), p(.9, 4), p(.4, 3.4)], 13)
    if k == 2:                                     # the other hand has the beer, more or less
        slab((22, 30), (33, 31), 3.4, 3, None, None)
        a = math.radians(38)
        g = lambda pts: [(34.6 + x * math.cos(a) - y * math.sin(a), 29 + x * math.sin(a) + y * math.cos(a)) for x, y in pts]
        c.poly(g([(-3, -7.6), (3.8, -7.6), (3.4, 4), (-2.6, 4)]), 1)
        c.poly(g([(-1.8, -4), (2.6, -4), (2.2, 2.8), (-1.6, 2.8)]), 6)
        c.poly(g([(.6, -4), (2.6, -4), (2.2, 2.8), (.6, 2.8)]), 5)
        c.poly(g([(-2, -6.6), (2.8, -6.6), (2.6, -3.6), (-1.8, -3.6)]), 13)
    top = R2([(-1.6, 7.2)])[0]
    slab((sx + .6, sy - .4), top, 5.2, 4, None, None)
    # the chair's front leg, then his
    slab((26.4, 38), (24.4, 54), 2.4, 9, 8, None)
    # legs: far one first
    for i in (1, 0):
        hip = (13, 43 - i)
        kn, ft = J['kn'][i], J['ft'][i]
        mid = ((hip[0] + kn[0] * 2) / 3, (hip[1] + kn[1] * 2) / 3)
        slab(kn, ft, 3.6, 3 if i == 0 else 4, 2 if i == 0 else None, None)
        slab(hip, kn, 5.6, 14 if i == 0 else 15, None, 15)
        d = math.hypot(ft[0] - kn[0], ft[1] - kn[1])
        ux, uy = (ft[0] - kn[0]) / d, (ft[1] - kn[1]) / d         # a sandal, square to the shin
        q = lambda a, b: (ft[0] + ux * a + uy * b, ft[1] + uy * a - ux * b)
        c.blob([q(-1.6, -2.8), q(-1.8, 1), q(.2, 5.6), q(2.6, 6), q(2.8, -2.8)], 1)
        c.blob([q(-.6, -1.8), q(-.6, 1), q(.8, 4.6), q(1.4, 4.8), q(1.4, -1.8)], 3)
        c.line([q(1.8, -2.2), q(1.8, 5)], 15, 1.2)
    # the chair's arm goes past him
    c.rect(6, 35, 32, 39, 1, 1)
    c.rect(7, 36, 31, 37, 8)
    c.rect(7, 37, 31, 38, 9)
    # near arm, and the beer
    back, c = c.done(outline=0, thin=(1, 13, 8)), Cell(40, 56)
    el, ha = J['el'], J['ha']
    slab((sx, sy + 1), el, 5, 12, 11, None)
    slab(el, ha, 3.8, 3, 2, None)
    gx, gy = ha
    if k != 2:
        a = math.radians({0: 0, 1: 14, 3: -62}[k])
        g = lambda pts: [(gx + x * math.cos(a) - y * math.sin(a), gy + x * math.sin(a) + y * math.cos(a)) for x, y in pts]
        c.poly(g([(-2.4, -9.6), (5.4, -9.6), (4.8, 3.6), (-1.8, 3.6)]), 1)
        c.poly(g([(-1.2, -5.4), (4.2, -5.4), (3.8, 2.4), (-.9, 2.4)]), 6)
        c.poly(g([(2, -5.4), (4.2, -5.4), (3.8, 2.4), (2.2, 2.4)]), 5)
        c.poly(g([(-1.4, -8.8), (4.4, -8.8), (4.3, -5), (-1.2, -5)]), 13)
        c.line(g([(-2.2, .2), (1.4, .8)]), 2, 2.6)
    else:
        c.ell(gx + .6, gy - .4, 2.8, 2.4, 1)
        c.ell(gx + .6, gy - .6, 1.9, 1.6, 2)
    return back, c.done(outline=0, thin=(1, 13, 8)), top, J['tilt']


# The friend is one of the cast (docs/CAST.md), and all of them has to live in one palette. Fixed: ink, the
# four skins, beer, the chair's two reds, white. The other six are whatever that person's head needs most; the shirt and
# the shorts are cut from the same cloth, so the likeness comes first and everybody's dressed to match
SEAT = np.array([0, 1, 2, 3, 4, 6, 6, 0, 7, 7, 8, 10, 11, 9, 12, 12], np.uint8)      # sitter()'s colours -> the seat's
SEAT_S, SEAT_SUN = 7.9, (.52, .68, .52)
SEAT_FACE = (None, 'laugh', 'yell2', 'gulp')
SEAT_FIX = {1: INK, 6: '#e8b040', 7: '#e02c48', 8: '#8c1848', 9: '#ffffff'}
SHIRTS = (('#48c8b8', '#207890'), ('#f8d048', '#c07828'), ('#f0f0f8', '#98a0c8'), ('#78a8f0', '#3858b0'), ('#f09048', '#b04c30'))


def seat_heads(i):
    """the four heads, in the kit's own slots"""
    o = []
    for k in range(4):
        _, _, top, tilt = sitter(k)
        v = dict(s=SEAT_S, yaw=42, pitch=0, roll=-tilt)
        cx, cy = eye_to_eye((top[0] + .2, top[1] + 1.6), **v)
        a = K_.head(cast.CAST[i], face=SEAT_FACE[k], W=40, H=56, cx=cx, cy=cy, sun=SEAT_SUN, ambient=.08, **v)
        o.append(smile(a.copy(), cast.CAST[i], cx, cy, **v) if (SEAT_FACE[k] or cast.CAST[i].look) == 'smile' else a)
    return o


def seated(i):
    """person i in the chair -> four 40x56 pictures, their palette"""
    heads = seat_heads(i)
    own = [tuple(int(v) for v in q) for q in cast.CAST[i].palette()]
    fix = {k: hexrgb(v) for k, v in SEAT_FIX.items()}
    fix.update({k: own[k] for k in (2, 3, 4, 5)})
    n = np.bincount(np.concatenate([h.ravel() for h in heads]), minlength=16)
    far = lambda a, b: sum(w * (p - q) ** 2 for w, p, q in zip((.30, .59, .25), a, b))
    to = {1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 14: 9}
    groups = [[own[c], int(n[c]), [c]] for c in (6, 7, 8, 9, 10, 11, 12, 13, 15) if n[c]]
    while 1:
        best = []
        for a, g in enumerate(groups):
            best += [(g[1] * far(g[0], fix[f]), a, None, f) for f in fix]
            best += [(min(g[1], h[1]) * far(g[0], h[0]), a, b, None) for b, h in enumerate(groups) if b != a and h[1] >= g[1]]
        cost, a, b, f = min(best, key=lambda q: q[0]) if best else (1e9, 0, 0, 0)
        if len(groups) <= 6 and cost > 900:
            break
        g = groups[a]
        if f is None:
            groups[b][1] += g[1]
            groups[b][2] += g[2]
        else:
            to.update({c: f for c in g[2]})
        groups.pop(a)
    # the shirt: two of those that go together, light over dark; else one from the drawer
    lum = lambda c: .30 * c[0] + .59 * c[1] + .11 * c[2]
    sat = lambda c: max(c) - min(c)
    cols = [tuple(g[0]) for g in groups]
    spare = 6 - len(groups)
    pal = dict(fix)
    slot = {}
    skin = own[3]
    if spare >= 2:
        look = min(SHIRTS, key=lambda q: -min([far(hexrgb(q[0]), c) for c in cols + [skin]]))
        pal[10], pal[11] = hexrgb(look[0]), hexrgb(look[1])
        spare -= 2
    else:
        def fit(a, b):
            d = lum(a) - lum(b)
            hue = far([v * 160 / (lum(a) + 9) for v in a], [v * 160 / (lum(b) + 9) for v in b])
            return -abs(d - 45) * 60 - hue * .5 + min(far(a, skin), 9000) * .6 + sat(a) * 20 + min(lum(a), 110) * 60
        a, b = max(((a, b) for a in cols for b in cols if lum(a) > lum(b) + 12), key=lambda q: fit(*q))
        slot[cols.index(a)], slot[cols.index(b)] = 10, 11
    left = [k for k in range(len(cols)) if k not in slot]
    if spare:
        pal[12] = hexrgb('#4458a8')
    else:
        a = min(left, key=lambda k: lum(cols[k]) + (0 if lum(cols[k]) > 34 else 60))
        slot[a] = 12
        left.remove(a)
    for k, v in zip(left, (q for q in (13, 14, 15, 12, 11, 10) if q not in pal and q not in slot.values())):
        slot[k] = v
    for k, g in enumerate(groups):
        pal[slot[k]] = g[0]
        to.update({c: slot[k] for c in g[2]})
    table = np.array([0] + [to.get(c, 1) for c in range(1, 16)], np.uint8)
    o = []
    for k in range(4):
        back, front, _, _ = sitter(k)
        v = SEAT[back]
        for q in (table[heads[k]], SEAT[front]):
            v = np.where(q > 0, q, v)
        o.append(v)
    return o, [(0, 0, 0)] + [tuple(pal.get(c, (255, 0, 255))) for c in range(1, 16)]


def sheet_preview(cells, pal, path, cols=6, scale=4, bg=(248, 216, 200)):
    w = max(c.shape[1] for c in cells)
    h = max(c.shape[0] for c in cells)
    rows = (len(cells) + cols - 1) // cols
    im = Image.new('RGB', (cols * (w + 4), rows * (h + 4)), bg)
    for i, c in enumerate(cells):
        p = figure.rgba(figure._pimg(c), pal)
        im.paste(p, ((i % cols) * (w + 4), (i // cols) * (h + 4)), p)
    im.resize((im.width * scale, im.height * scale), Image.NEAREST).save(path)


# ---- everything into the ROM -------------------------------------------------
# (a sunbeam lights palettes 4-7 only: both halves of the hat have to be up there)
PALS = {'player': 0, 'ui': 1, 'bot': 2, 'friend': 3, 'face': 4, 'nose': 5, 'prop': 6, 'spare': 7}
# dynamic slots: (tile col, tile row, cols, rows)
# (swap: the bottle being squeezed, or your arm. Never both)
SLOTS = {'eyel': (0, 0, 4, 4), 'eyer': (4, 0, 4, 4), 'bub': (8, 0, 8, 4), 'mouth': (0, 4, 6, 5),
         'chand': (6, 4, 5, 6), 'friend': (11, 4, 5, 7), 'nose': (0, 11, 4, 4), 'phand': (4, 11, 5, 5), 'swap': (0, 16, 5, 8)}
STATIC_ROW = 11


def cover(a):
    """16x16 / 8x8 sprites over the picture's non-empty cells. They never overlap: a
    line of a 40 px hand costs five tiles, not six or twelve"""
    h, w = a.shape[0] // 8, a.shape[1] // 8
    full = {(x, y) for y in range(h) for x in range(w) if a[y * 8:y * 8 + 8, x * 8:x * 8 + 8].any()}

    def lay(x0, y0):
        got, used = [], set()
        for y in range(y0, h - 1, 2):
            x = x0
            while x < w - 1:
                c = {(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)}
                if len(c & full) >= 3:
                    got.append((x, y, 1))
                    used |= c
                    x += 2
                else:
                    x += 1
        return got + [(x, y, 0) for x, y in sorted(full - used)]
    return min((lay(x, y) for y in (0, 1) for x in (0, 1)), key=len)


def oam(dx, dy, tile, big):
    """a sprite in one of the lists: x and y in one word for the quick way (a carry out
    of a negative dx allowed for), tile + attributes, size, then dx and dy apart"""
    return '    .word $%04X, $%04X, %d, %d, %d' % (((dy - (dx < 0)) & 255) << 8 | dx & 255, tile, big * 2, dx & 0xFFFF, dy & 0xFFFF)


def meta(name, a, tx, ty, pal, ax, ay, hf=False, vf=False, prio=3):
    """an oam list for ev_sun.s: dx, dy, tile + attributes, size"""
    L = ['m_%s:' % name]
    for x, y, big in cover(a):
        n = 16 if big else 8
        dx, dy = x * 8 - ax, y * 8 - ay
        if hf:
            dx = -dx - n
        if vf:
            dy = -dy - n
        t = (ty + y) * 16 + tx + x
        L.append(oam(dx, dy, t | (prio << 12) | PALS[pal] << 9 | hf << 14 | vf << 15, big))
    return L + ['    .word $8000']


def tiles_of(a, rows=None):
    d = b''
    for ty in range(a.shape[0] // 8):
        for tx in range(a.shape[1] // 8):
            d += tile_bytes(a[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8].reshape(-1).tolist(), 4)
    return d


def stamp(fn):
    """8 phases x 4 columns x 24 rows of bit masks: a brush up to 24 px wide"""
    d = bytearray()
    for ph in range(8):
        m = mask(lambda c: fn(c, 12 + ph, 12), 32, 24)
        for col in range(4):
            for y in range(24):
                d.append(sum(int(m[y, col * 8 + i]) << (7 - i) for i in range(8)))
    return bytes(d)


def dollop_(c, x, y, r, top=0):
    """a squeeze of cream: soft lobes round a middle, a run under it. Its top (cut from the
    edge colour) sits up and to the right, where the sun is, with one curl in it"""
    k = 1.35 if top else 0
    y -= r * .13
    x, y = x + k * .55, y - k * .75
    c.ell(x, y, r * .80 - k * .7, r * .72 - k * .7, 1)
    for a, q in ((-100, .40), (-38, .44), (18, .40), (74, .42), (132, .46), (196, .42)):
        a = math.radians(a)
        c.ell(x + math.cos(a) * r * .62, y + math.sin(a) * r * .54, r * q - k * .7, r * q - k * .7, 1)
    if not top:
        c.ell(x - r * .3, y + r * .92, r * .21, r * .32, 1)
    else:
        c.curve([(x - r * .42, y + r * .02), (x - r * .1, y + r * .34), (x + r * .34, y + r * .12), (x + r * .16, y - r * .2)], 0, 1.1)


def pack(d):
    """LZSS: a flag byte per 8 items (bit 0 first); 1 = literal byte, 0 = word:
    length - 3 in the top 4 bits, distance - 1 in the low 12. Ends on length."""
    o, i, n = bytearray(), 0, len(d)
    seen = {}
    items = []
    while i < n:
        best, bd = 0, 0
        for j in reversed(seen.get(d[i:i + 3], ())):
            if i - j > 4096:
                break
            m = 3
            while m < 18 and i + m < n and d[j + m] == d[i + m]:
                m += 1
            if m > best:
                best, bd = m, i - j
                if m == 18:
                    break
        k = best if best >= 3 else 1
        items.append((1, d[i:i + 1]) if k == 1 else (0, ((k - 3) << 12 | (bd - 1)).to_bytes(2, 'little')))
        for q in range(i, i + k):
            seen.setdefault(d[q:q + 3], []).append(q)
        i += k
    for i in range(0, len(items), 8):
        g = items[i:i + 8]
        o.append(sum(b << j for j, (b, _) in enumerate(g)))
        for _, v in g:
            o += v
    return bytes(o)


def friend(k):
    """the card's picture (art/photos/plates.py) has STRAW HAT in the chair, in FRIEND_PAL"""
    return seated(0)[0][k]


def __getattr__(name):
    if name == 'FRIEND_PAL':
        return seated(0)[1]
    raise AttributeError(name)


def over(d, old):
    """d on top of old, which is in work RAM already: 1..127 = so many bytes follow, 128 + n = n + 3 bytes from
    a word's distance back, or if that's 0, as they are; 0 = done. (sun_draw.inc heckler)"""
    o, lit, seen, i = bytearray(), bytearray(), {}, 0

    def flush():
        for q in range(0, len(lit), 127):
            o.extend(bytes([len(lit[q:q + 127])]) + lit[q:q + 127])
        lit.clear()

    def longest(i):
        n = 0
        while n < 130 and i + n < len(d) and d[i + n] == old[i + n]:
            n += 1
        best = (n, 0)
        for j in seen.get(d[i:i + 3], ()):
            n = 0
            while n < 130 and i + n < len(d) and d[j + n] == d[i + n]:
                n += 1
            best = max(best, (n, i - j), key=lambda q: q[0])
        return best
    while i < len(d):
        n, b = longest(i)
        if n >= 4 and i + 1 < len(d) and longest(i + 1)[0] > n + 1:
            n = 0                                 # a better one starts next door
        if n >= 4:
            flush()
            o += bytes([125 + n, b & 255, b >> 8])
        else:
            n = 1
            lit.append(d[i])
        for q in range(i, i + n):
            seen.setdefault(d[q:q + 3], []).append(q)
        i += n
    flush()
    return bytes(o) + b'\0'


def crowd():
    """everybody, in the chair -> person 0's pictures (the blob has those), the rows for the four metasprites"""
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor() as ex:
        all_ = list(ex.map(seated, range(len(cast.CAST))))
    raw = [b''.join(tiles_of(v) for v in o) for o, _ in all_]
    d, at = bytearray(), []
    head = len(all_) * 32
    for r, (_, p) in zip(raw, all_):
        at.append(head + len(d))
        d += over(r, raw[0])
    top = b''.join(a.to_bytes(2, 'little') + pal_bytes(p, 16)[2:] for a, (_, p) in zip(at, all_))
    assert len(top) == head and len(top) + len(d) <= 32768, len(d)
    out('sun_seat.bin', top + bytes(d))
    return all_[0][0], [np.max([(o[k] > 0) for o, _ in all_], 0).astype(np.uint8) for k in range(4)]


def ramp(stops, n=16):
    r = []
    for i in range(n):
        t = i / (n - 1) * (len(stops) - 1)
        k = min(int(t), len(stops) - 2)
        a, b = hexrgb(stops[k]), hexrgb(stops[k + 1])
        r.append(tuple(int(a[q] + (b[q] - a[q]) * (t - k)) for q in range(3)))
    return r


HAT_Y = 71                                        # the row of the picture under the hat's anchor
CR, CR1 = 7, 28                                 # paint canvas: first and last cell row
NBGPAL = 3                                        # BG palettes 5-7 are the lane
PALN = {'s': 2, 'h': 3, 'b': 4}


def burn_height(zone):
    """0-3 per pixel: 3 burns first. Sunburn starts on whatever sticks out to the
    sun (the tops of things, his right) and grows as a ragged patch"""
    y, x = np.mgrid[0:256, 0:256]
    X = CX
    seeds = {Z_FORE: (X + 14, 72, 44, 15), Z_CHKL: (X - 34, 138, 22, 22), Z_CHKR: (X + 38, 134, 24, 24), Z_CHIN: (X + 4, 184, 28, 13),
             Z_EARL: (X - 64, 108, 7, 14), Z_EARR: (X + 65, 108, 7, 14), Z_NECK: (X + 26, 208, 40, 16)}
    o = np.zeros((256, 256), int)
    for q, (sx, sy, rx, ry) in seeds.items():
        th = np.arctan2((y - sy) / ry, (x - sx) / rx)
        d = np.hypot((x - sx) / rx, (y - sy) / ry) * (1 + .13 * np.sin(5 * th + q) + .08 * np.sin(9 * th + 2 * q))
        o = np.where(zone == q, np.where(d < .5, 3, np.where(d < .9, 2, np.where(d < 1.35, 1, 0))), o)
    return o


def build():
    inc = ['; generated by tools/art_sun.py']
    a, h, zone, rows = head_cells()
    # ---- BG1: the canvas first, one run of cells per row
    ts = TileSet(4)
    m1 = [[0] * 32 for _ in range(32)]
    r0, rn, rb = [], [], []
    n = 0
    canvas = b''
    masks = bytearray()
    tzone = bytearray()
    cls = bytearray()
    lists = [[] for _ in range(7)]
    where = []
    zmasks = [bytes([255] * 8)]
    total = [0] * 7
    tones = bytearray()                           # per tile: covered skin's two tone planes, then how soon it burns
    gloss = sheen(a, zone, rows)
    y, x = np.mgrid[0:256, 0:256]
    hide = (((abs(x - CX) - EYE_DX) / 11.) ** 2 + ((y - EYE_Y) / 12.) ** 2 < 1) | \
        (((x - CX) / 15.) ** 2 + ((y - MOUTH_Y) / 9.) ** 2 < 1) | (((x - CX) / 8.) ** 2 + ((y - NOSE_Y - 4) / 10.) ** 2 < 1)
    paintable = (a >= 8) & (zone < 8)
    bh = burn_height(zone)
    row8 = lambda m: bytes(sum(int(v) << (7 - i) for i, v in enumerate(r)) for r in m)
    for ty in range(CR, CR1 + 1):
        cs = [tx for tx in range(32) if rows[ty][tx] in ('s', 'b')]
        lo, hi = min(cs), max(cs)
        r0.append(lo)
        rn.append(hi - lo + 1)
        rb.append(n)
        for tx in range(lo, hi + 1):
            s = (slice(ty * 8, ty * 8 + 8), slice(tx * 8, tx * 8 + 8))
            pal = PALN[rows[ty][tx]]
            pix = (h if pal == 3 else a)[s]
            pm = paintable[s] if pal != 3 else np.zeros((8, 8), bool)
            m1[ty][tx] = (1 + n) | pal << 10 | 0x2000
            canvas += tile_bytes(pix.reshape(-1).tolist(), 4)
            masks += row8(pm)
            g0, g1 = row8(gloss[s] & 1 > 0), row8(gloss[s] & 2 > 0)
            tones += b''.join(bytes(v) for v in zip(g0, g1)) + row8(pm & (bh[s] & 1 > 0)) + row8(pm & (bh[s] & 2 > 0))
            zs = zone[s]
            z = Z_FREE
            if pm.any():
                z = int(np.bincount(zs[pm]).argmax())
                for q in range(7):
                    zq = pm & (zs == q)
                    if zq.any():
                        w = 0
                        if (zq != pm).any():
                            w = len(zmasks)
                            zmasks.append(row8(zq))
                        lists[q].append((n, w))
                if hide[s][pm].mean() > .5:
                    z = Z_FREE
                else:
                    total[z] += int(pm.sum())
            tzone.append(z)
            where.append((tx * 8 + 4, ty * 8 + 4))
            n += 1
    ncan = n
    # is he creamed round both eyes? Eight spots where the creases of shut lids go: the byte with the pixel in, its bit
    lid = []
    for ex in (CX - EYE_DX, CX + EYE_DX):
        for lx, ly in ((ex - 8, EYE_Y - 9), (ex, EYE_Y - 11), (ex + 8, EYE_Y - 9), (ex, EYE_Y + 11)):
            assert paintable[ly, lx], (lx, ly)
            lid += [((m1[ly // 8][lx // 8] & 1023) - 1) * 32 + 16 + ly % 8 * 2, 128 >> lx % 8]
    inc += ['LID_N = %d' % (len(lid) // 2), 'lid_at: .word ' + ', '.join(map(str, lid))]
    assert n * 32 <= 9984 and len(zmasks) < 256, (n, len(zmasks))
    for i in range(n):
        ts.tiles.append((0,) * 64)                # (kept by the canvas)
    near_ear = zone.copy()                    # a little help: small ears
    for q in (Z_EARL, Z_EARR):
        near_ear[grow(zone == q, 5) & (zone == Z_OFF)] = q
    for ty in range(32):
        for tx in range(32):
            s = (slice(ty * 8, ty * 8 + 8), slice(tx * 8, tx * 8 + 8))
            if rows[ty][tx] and not m1[ty][tx]:
                pal = PALN[rows[ty][tx]]
                i, hf, vf = ts.add((h if pal == 3 else a)[s].reshape(-1).tolist())
                m1[ty][tx] = i | pal << 10 | 0x2000 | hf << 14 | vf << 15
            # what a blob lands on, cell by cell
            zz = zone[s]
            v = 255
            for q in (Z_HAIR,) + tuple(range(7)):
                if ((near_ear if q in (Z_EARL, Z_EARR) else zone)[s] == q).sum() >= 24:
                    v = q
            if v == 255 and ty >= 26 and rows[ty][tx]:
                v = 10
            if v < 7 and hide[s].mean() > .5:
                v = Z_FREE
            cls.append(v)
    # ---- BG2: the lawn. Tiles that look alike are shared, first of all those behind his head
    bg = backdrop()
    ix, lab, pals = fit_backdrop(bg)
    ix2 = share_tiles(ix, lab, pals, 572, in_view(a, h, rows))
    m2 = convert(ix2, lab, 3, ts)
    m2 = m2 + [m2[27]] * 4
    assert len(ts) <= 1016, len(ts)
    data = b''.join(tile_bytes(t, 4) for t in ts.tiles)
    data = data[:32] + canvas + data[32 + len(canvas):]
    out('sun_bg.bin', data)
    out('sun_map1.bin', map_bytes(m1))
    out('sun_map2.bin', map_bytes(m2))
    out('sun_pal.bin', b''.join(pal_bytes(q, 16) for q in [FACE, HAIR, BEARD] + pals[2:]))
    out('sun_cls.bin', cls)
    inc += ['SUN_NCAN = %d' % ncan, 'SUN_BGBYTES = %d' % len(data), 'SUN_ROWS = %d' % len(r0), 'SUN_CR = %d' % CR]
    def tab(name, v, size='byte', per=24):
        return ['%s .%s %s' % ((name + ':') if k == 0 else '   ', size, ', '.join(map(str, v[k:k + per]))) for k in range(0, len(v), per)]
    inc += tab('sun_r0', r0) + tab('sun_rn', rn) + tab('sun_rb', rb, 'word', 12) + tab('sun_tz', tzone)
    inc += tab('sun_need', [int(t * k) for t, k in zip(total, (.62, .56, .56, .6, .6, .6, .6))] + [100], 'word')
    spot = {Z_FORE: (CX + 14, 72), Z_CHKL: (CX - 34, 138), Z_CHKR: (CX + 38, 134), Z_CHIN: (CX + 4, 184), Z_NECK: (CX + 26, 208)}
    for z in range(7):                            # tile, which mask; ends on $FFFF; out from the hottest spot
        if z in spot:
            lists[z].sort(key=lambda q: math.hypot(where[q[0]][0] - spot[z][0], where[q[0]][1] - spot[z][1]) + 5 * math.sin(q[0] * 2.4))
        inc += tab('sun_zl%d' % z, [v for q in lists[z] for v in q] + [0xFFFF], 'word', 12)
    inc += ['sun_zl: .addr ' + ', '.join('sun_zl%d' % z for z in range(7))]
    out('sun_zmask.bin', b''.join(zmasks))
    out('sun_tone.bin', tones)

    # ---- what the hat throws on his brow: tile number, then its eight rows of bits
    half = hat()
    H_ = np.zeros((256, 256), bool)
    H_[HAT_Y - 40:HAT_Y + 8, CX - 64:CX + 64] = np.hstack([half, half[:, ::-1]]) > 0
    under = np.roll(H_, (7, -5), (0, 1)) & (y > HAT_Y - 5) & paintable & (zone == Z_FORE)
    sh = bytearray()
    for r, (lo, cnt, first) in enumerate(zip(r0, rn, rb)):
        for i in range(cnt):
            s = (slice((CR + r) * 8, (CR + r) * 8 + 8), slice((lo + i) * 8, (lo + i) * 8 + 8))
            if under[s].any():
                sh += (first + i).to_bytes(2, 'little') + row8(under[s])
    out('sun_shade.bin', sh)
    inc.append('SUN_NSHADE = %d' % (len(sh) // 10))
    inc.append('HAT_Y = %d' % HAT_Y)

    # ---- brushes
    stamps = (
        stamp(lambda c, x, y: c.ell(x, y, 11.4, 10.4, 1)) +
        stamp(lambda c, x, y: dollop_(c, x, y, 9.2)) + stamp(lambda c, x, y: dollop_(c, x, y, 9.2, 1)) +
        stamp(lambda c, x, y: dollop_(c, x, y, 6.3)) + stamp(lambda c, x, y: dollop_(c, x, y, 6.3, 1)))
    out('sun_pop.bin', bytes(bin(i).count('1') for i in range(256)))

    # ---- sunbeams: window left / right for a slanted beam with leafy edges
    d = bytearray()
    for i in range(1120):
        cx = 404 - i * .5
        w = 21 + 2.2 * math.sin(i * .061) + 1.6 * math.sin(i * .137 + 1)
        L, R = cx - w, cx + w * .9
        if R < 0 or L > 255:
            d += bytes((255, 0))
        else:
            d += bytes((int(max(0, L)), int(min(255, R))))
    beam = bytes(d)

    # ---- sprites
    metas = []
    f = fx()
    tow = towel()
    items = {'bottle0': (bottle(0), 'bot', 4, 6), 
             'hat': (hat(), 'spare', 64, 40), 'towel': (tow[:32], 'prop', 0, 0), 'towel2': (tow[32:, :32], 'prop', 0, 0),
             'shades': (shades(), 'prop', 48, 14),
             'brow0': (brow('up'), 'face', 12, 8), 'brow1': (brow('worry'), 'face', 12, 8), 'brow2': (brow('angry'), 'face', 12, 8),
             'grip': (grip(), 'nose', 0, 6), 'arml': (arm()[0], 'nose', 0, 0), 'armr': (arm()[1], 'nose', 0, 0),
             'yarm4': (armseg(4), 'player', 25, -21), 'yarm5': (armseg(5), 'player', 25, -21)}
    up, odd, up_at = thumb_pack()
    for i, v in enumerate(odd):
        items['up%d' % i] = (v, 'nose', 0, 0)
    pal_of = dict(blob1='bot', blob2='bot', splat='bot', drop='bot', drop2='bot', spark='ui', spark2='ui', steam='ui', fly1='ui', fly2='ui',
                  cross='ui', cross2='ui', arrow='ui', pupil='face', pupil2='face')
    for k, v in f.items():
        items[k] = (v, pal_of[k], v.shape[1] // 2, v.shape[0] // 2)
    for i in range(len(DIGITS)):
        items['dig%d' % i] = (digit(i), 'ui', 0, 0)
    # first fit into tile rows STATIC_ROW..31
    used = np.zeros((32, 16), bool)
    used[:STATIC_ROW] = True
    # (the holes between the dynamic slots are filled too, uploaded with rows 9-10)
    used[9:11, 0:6] = False
    used[11:15, 0:4] = True
    used[11:16, 4:9] = True
    used[16:24, 0:5] = True
    sheet = np.zeros((256, 128), np.uint8)
    pos = {}
    def taken(k):                                 # the cells its sprites really use: small things fit in its corners
        v = items[k][0]
        m = np.ones((v.shape[0] // 8, v.shape[1] // 8), bool)
        if k not in ('towel', 'towel2'):
            m[:] = False
            for x, y, big in cover(v):
                m[y:y + 1 + big, x:x + 1 + big] = True
        return m
    for k in sorted(items, key=lambda k: (-items[k][0].shape[0], -items[k][0].shape[1], k)):
        v, m = items[k][0], taken(k)
        hh, ww = m.shape
        for ty, tx in ((ty, tx) for ty in range(9, 33 - hh) for tx in range(17 - ww)):
            if not (ty < 16 < ty + hh) and not (used[ty:ty + hh, tx:tx + ww] & m).any():  # (a sprite can't straddle rows 15-16)
                pos[k] = (tx, ty)
                break
        assert k in pos, 'no room for ' + k
        used[ty:ty + hh, tx:tx + ww] |= m
        px8 = np.repeat(np.repeat(m, 8, 0), 8, 1)
        sheet[ty * 8:ty * 8 + hh * 8, tx * 8:tx * 8 + ww * 8][px8] = v[px8]
    out('sun_spr.bin', tiles_of(sheet[9 * 8:]))
    if os.environ.get('MAP'):
        print(used.astype(int), pos)
    metas_for = lambda k, name=None, **kw: metas.extend(meta(name or k, items[k][0], pos[k][0], pos[k][1], items[k][1], items[k][2], items[k][3], **kw))
    for k in items:
        if k in ('cross', 'cross2', 'arrow', 'towel', 'towel2', 'up0', 'up1', 'up2', 'up3', 'arml', 'armr'):
            continue
        metas_for(k)
    for i in range(len(DIGITS)):                  # the same in gold
        metas.extend(meta('gold%d' % i, items['dig%d' % i][0], *pos['dig%d' % i], 'bot', 0, 0))
    for k, nm in (('dig', 'mt_loss'), ('gold', 'mt_gain')):
        metas.append(nm + ': .addr ' + ', '.join('m_%s%d' % (k, i) for i in range(len(DIGITS))))
    for k in ('hat', 'shades', 'brow0', 'brow1', 'brow2'):
        v = items[k]
        metas.extend(meta(k + 'r', v[0], pos[k][0], pos[k][1], 'prop' if k == 'hat' else v[1], v[2], v[3], hf=True))
    # (hat: both halves share the anchor, the middle of the brim)
    metas.extend(meta('hatv', items['hat'][0], *pos['hat'], 'spare', 64, 24, vf=True))
    metas.extend(meta('hatvr', items['hat'][0], *pos['hat'], 'prop', 64, 24, hf=True, vf=True))
    for k in ('cross', 'cross2'):
        L = ['m_%s:' % k]
        for hf in (0, 1):
            for vf in (0, 1):
                t = pos[k][1] * 16 + pos[k][0]
                L.append(oam(-16 if not hf else 0, -16 if not vf else 0, t | 3 << 12 | PALS['ui'] << 9 | hf << 14 | vf << 15, 1))
        metas += L + ['    .word $8000']
    L = ['m_arrow:']
    for hf in (0, 1):
        for q in (0, 1):
            L.append(oam(-8 + 8 * hf, q * 8 - 16, (pos['arrow'][1] + q) * 16 + pos['arrow'][0] | 3 << 12 | PALS['ui'] << 9 | hf << 14, 0))
    metas += L + ['    .word $8000']
    # towel: seven strips side by side; each has a hem, two bodies and a fringe that the code
    # hangs. The far three are the near three turned round, in the shaded palette
    def tow_at(k, i, y):
        c = (0, 1, 2, 3, 2, 1, 0)[i]
        return '$%04X' % ((pos[k][1] + y) * 16 + pos[k][0] + (c if k == 'towel' else min(c, 1)) * 2 | 3 << 12 | PALS['spare' if i < 3 else 'prop'] << 9 | (i > 3) << 14)
    for nm, k, r in (('to_hem', 'towel', 0), ('to_body', 'towel', 2), ('to_fri', 'towel2', 0)):
        metas += [nm + ': .word ' + ', '.join(tow_at(k, i, r) for i in range(7))]

    def frames(name, slot, cells, pal, ax, ay, prio=3, flip=None, planes=4, file=None, shape=None):
        tx, ty, w, hh = SLOTS[slot]
        d = b''
        for i, v in enumerate(cells):
            metas.extend(meta('%s%d' % (name, i), shape[i] if shape else v, tx, ty, pal, ax, ay, prio=prio))
            if flip:
                metas.extend(meta('%s%d' % (flip[0], i), v, SLOTS[flip[1]][0], SLOTS[flip[1]][1], pal, ax, ay, hf=True, prio=prio))
            assert v.shape == (hh * 8, w * 8), (name, v.shape)
            t = tiles_of(v)
            if planes == 2:
                t = b''.join(t[q:q + 16] for q in range(0, len(t), 32))
            d += t
        metas.append('mt_%s: .addr ' % name + ', '.join('m_%s%d' % (name, i) for i in range(len(cells))))
        if flip:
            metas.append('mt_%s: .addr ' % flip[0] + ', '.join('m_%s%d' % (flip[0], i) for i in range(len(cells))))
        if planes == 2 or file:
            out('sun_%s.bin' % name, d)
        else:
            inc.append('FR_%s = W_BLOB + %d' % (name.upper(), len(blob)))
            blob.extend(d)
        return len(d)
    blob = bytearray()
    seat, shapes = crowd()
    # your arm comes in place of the squeezed bottle: four pieces
    pieces = np.zeros((64, 40), np.uint8)
    for i in range(4):
        pieces[i * 16:i * 16 + 16, :32] = armseg(i)
        metas.extend(meta('yarm%d' % i, armseg(i), 0, 16 + i * 2, 'player', 25, -21))
    metas.append('mt_yarm: .addr ' + ', '.join('m_yarm%d' % i for i in range(6)))
    for i in range(10):                           # the forearm, wrist to elbow: the k-th 16 px of it
        x = 3 - i if i < 6 else 8 - 2 * i
        metas += ['m_fore%d:' % i] + [oam(dx, dy, (pos[k][1] + dy // 8) * 16 + pos[k][0] | 3 << 12 | PALS['nose'] << 9, b)
                                      for k, dx, dy, b in (('arml', -2 * i, 0, 0), ('arml', -2 * i, 8, 0), ('armr', x, 0, 1))] + ['    .word $8000']
    metas.append('mt_fore: .addr ' + ', '.join('m_fore%d' % i for i in range(10)))
    L = ['m_chandup:']                            # his thumb, arm and all
    for dx, dy, tx, ty, b in up_at:
        t = pos['up%d' % tx] if ty is None else (SLOTS['chand'][0] + tx, SLOTS['chand'][1] + ty)
        L.append(oam(dx, dy, t[1] * 16 + t[0] | 3 << 12 | PALS['nose'] << 9, b))
    metas += L + ['    .word $8000']
    metas.extend(meta('bridge', np.ones((16, 32)), *SLOTS['nose'][:2], 'nose', 16, 16))  # all that shows over the towel
    metas.extend(meta('squashl', mouth('squash'), *SLOTS['mouth'][:2], 'face', 24, 18, hf=True))
    sz = [frames('eye', 'eyel', [eye(k) for k in EYES], 'face', 16, 16, flip=('eyr', 'eyer')),
          frames('mouth', 'mouth', [mouth(k) for k in MOUTHS], 'face', 24, 18),
          frames('nose', 'nose', [nose(k) for k in NOSES], 'nose', 16, 16),
          frames('chand', 'chand', [chand(), up], 'nose', 20, 24),
          frames('hand', 'phand', [hand(k) for k in HANDS], 'player', 19, 19, file=1),
          frames('swap', 'swap', [bottle(1), pieces], 'bot', 4, 6, file=1),
          frames('friend', 'friend', seat, 'friend', 20, 56, prio=2, shape=shapes),
          frames('bub', 'bub', [bubble(t) for t in BUBBLES], 'ui', 62, 30, planes=2)]
    for nm, d in (('W_STAMPS', stamps), ('W_MASK', bytes(masks)), ('W_BEAM', beam)):
        inc.append('%s = W_BLOB + %d' % (nm, len(blob)))
        blob += d
    lz = pack(bytes(blob))
    out('sun_blob.bin', lz)
    inc.append('BLOB_LEN = %d' % len(blob))
    # sunburn, 16 steps each: the nose's four tones, burnt skin's, burnt beard's
    out('sun_burn.bin', b''.join(pal_bytes(ramp(q)) for q in (
        ['#fff0d8', '#ffd8c0', '#ffb898', '#ffa080'], ['#f8ccb8', '#f8a890', '#f87860', '#f05840'], ['#f0a498', '#f08070', '#e84c48', '#d02840'],
        ['#c07c90', '#b85870', '#a82850', '#881848'],
        ['#fff0d0', '#ffd8b0', '#ffb890', '#ffa078'], ['#f8b8a0', '#f89880', '#f87058', '#f05038'], ['#f09080', '#e86860', '#e04040', '#c82038'],
        ['#c06880', '#b04868', '#a02048', '#801040'],
        ['#f8b8a0', '#f89880', '#f87058', '#f05038'], ['#f09080', '#e86860', '#e04040', '#c82038'], ['#e8a058', '#f09850', '#f08840', '#e87030'],
        ['#b06440', '#b05038', '#a03828', '#882030'])))
    sz.append('blob %d -> %d' % (len(blob), len(lz)))
    out('sun_sprpal.bin', b''.join(pal_bytes(q, 16) for q in (P_UI, P_BOT, P_UI, P_FACE, P_NOSE, P_PROP, P_SHADE)))    # (the third's whoever is in the chair)
    for i, k in enumerate(EYES):
        inc.append('EY_%s = %d' % (k.upper(), i))
    for i, k in enumerate(MOUTHS):
        inc.append('MO_%s = %d' % (k.upper(), i))
    for i, k in enumerate(HANDS):
        if not k.endswith('1'):
            inc.append('HD_%s = %d' % (k.rstrip('0').upper(), i))
    for i, k in enumerate(BUBBLES):
        inc.append('BB_%s = %d' % (''.join(ch if ch.isalpha() else '_' for ch in k).strip('_'), i))
    # bare skin's glow when there's a patch he's missed (gold: red would be sunburn): four steps of (skin's four, beard's four)
    hot = lambda c, t: tuple(int(v + (w - v) * t) for v, w in zip(c, (255, 236, 112)))
    inc.append('sun_glow: .word ' + ', '.join('$%04X' % int.from_bytes(pal_bytes([hot(tuple(q)[:3], k / 3. * .5)])[:2], 'little')
                                              for k in range(4) for q in list(FACE[8:12]) + list(BEARD[8:12])))
    inc.append('mt_brow: .addr m_brow0, m_brow1, m_brow2')
    inc.append('mt_browr: .addr m_brow0r, m_brow1r, m_brow2r')
    with open(os.path.join(BUILD, 'sun_meta.inc'), 'w') as fh:
        fh.write('\n'.join(inc + metas) + '\n')
    return 'canvas %d, BG %d tiles, frames %s, zones %s' % (ncan, len(ts), sz, total)


def put(im, cell, pal, x, y, flip=False):
    if flip:
        cell = cell[:, ::-1]
    p = figure.rgba(figure._pimg(cell), pal)
    im.paste(p, (x, y), p)


def mock(eyes='wide', m='scream', br='worry', no='bare', hat_=0, towel_=0, say='WH-WHY', shades_=0, hand_=None):
    a, h, zone, rows = head_cells()
    im = backdrop().convert('RGBA')
    f = fx()
    put(im, friend(1), seated(0)[1], 8, 150)
    q = face_rgba(a, h, rows).crop((10, 4, 256, 228))
    im.paste(q, (0, 0), q)
    X, D = 118, 4
    if m:
        put(im, mouth(m), P_FACE, X - 24, MOUTH_Y - D - 18)
    put(im, nose(no), P_NOSE, X - 16, NOSE_Y - D - 16)
    for s in (0, 1):
        ex = X + (EYE_DX if s else -EYE_DX)
        put(im, eye(eyes), P_FACE, ex - 16, EYE_Y - D - 16, s)
        if eyes in ('open', 'wide', 'half', 'squint', 'low'):
            put(im, f['pupil2' if eyes == 'wide' else 'pupil'], P_FACE, ex - 8 + 4, EYE_Y - D - 8 + 2)
        put(im, brow(br), P_FACE, ex - 12 + (1 if s else -1), BROW_Y - D - 8, s)
    if hat_:
        put(im, hat(), P_SHADE, X - 64, HAT_Y - D - 40)
        put(im, hat(), P_PROP, X, HAT_Y - D - 40, True)
    if towel_:
        t = towel()
        for i, c in enumerate((0, 1, 2, 3, 2, 1, 0)):
            for y, r in ((0, 0), (16, 1), (32, 1), (48, 2)):
                put(im, t[r * 16:r * 16 + 16, c * 16:c * 16 + 16] if r < 2 else t[32:, min(c, 1) * 16:min(c, 1) * 16 + 16], P_SHADE if i < 3 else P_PROP, X - 56 + i * 16, 120 + y, i > 3)
        put(im, grip(), P_NOSE, X - 50, 114)
        put(im, grip(), P_NOSE, X + 26, 114)
    if shades_:
        put(im, shades(), P_PROP, X - 48, EYE_Y - D - 14)
        put(im, shades(), P_PROP, X, EYE_Y - D - 14, True)
    if hand_:
        if hand_ == 'stop':
            put(im, chand(), P_NOSE, 26, 130)
        else:
            put(im, thumbs_up(), P_NOSE, 64 + UP_AT[0], 145 + UP_AT[1])
    put(im, bottle(0), P_BOT, 206, 134)
    for fx_, fy in ((0, 0), (16, 0), (0, 16), (16, 16)):
        q = f['cross']
        q = q[:, ::-1] if fx_ else q
        put(im, q[::-1] if fy else q, P_UI, 150 + fx_, 100 + fy)
    put(im, f['blob1'], P_BOT, 180, 116)
    put(im, hand('press1'), [hexrgb(v) for v in figure.ATHLETE], 210, 70)
    put(im, f['fly1'], P_UI, 20, 90)
    put(im, f['spark'], P_UI, 40, 100)
    put(im, f['steam'], P_UI, 60, 100)
    put(im, f['splat'], P_BOT, 2, 60)
    put(im, bubble(say), P_UI, 0, 26)
    return im


if __name__ == '__main__':
    a, h, zone, rows = head_cells()
    bg = backdrop().convert('RGBA')
    f = face_rgba(a, h, rows)
    bg.alpha_composite(f.crop((0, 4, 256, 228)), (0, 0))
    S = os.environ.get('S', 'scratch')
    print(build())
    bg.resize((768, 672), Image.NEAREST).save(S + '/face.png')
    n = sum(r in ('s', 'b') for R in rows for r in R)
    print('face cells', n, 'hair cells', sum(r == 'h' for R in rows for r in R))
    print([''.join(c or '.' for c in r) for r in rows])
    print([(z, int((zone == i).sum())) for i, z in enumerate(ZN)])
    sheet_preview([eye(k) for k in EYES], P_FACE, S + '/eyes.png')
    sheet_preview([mouth(k) for k in MOUTHS], P_FACE, S + '/mouths.png', 4)
    sheet_preview([nose(k) for k in NOSES] , P_NOSE, S + '/noses.png', 4, 6)
    sheet_preview([hand(k) for k in HANDS], [hexrgb(v) for v in figure.ATHLETE], S + '/hands.png', 4, 8)
    sheet_preview([brow(k) for k in ('up', 'worry', 'angry')] , P_FACE, S + '/brows.png', 4, 6)
    ims = [mock(), mock('half', 'smirk', 'angry', 'wet', hat_=1, say='NOPE.', hand_='stop'), mock('squint', None, 'angry', towel_=1, say='IS THIS|COLD?'),
           mock('happy', 'laugh', 'up', 'done', shades_=1, say="OK. THAT|WAS NICE", hand_='thumb')]
    o = Image.new('RGB', (512, 448))
    for i, q in enumerate(ims):
        o.paste(q.convert('RGB'), ((i % 2) * 256, (i // 2) * 224))
    o.resize((1536, 1344), Image.NEAREST).save(S + '/mock.png')
