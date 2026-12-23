"""BACKYARD BADMINTON: everything ev_badm.s includes. The gravel drive
(BG2), net, lawn chairs and spectators (BG1), two athletes streamed frame by
frame, the birdie and its bits, and the launch tables: the birdie's flight is
simulated here, with the same integers the 65816 uses, to work out how hard
every shot has to be hit to land where it should."""
import math
import re
import random
import numpy as np
from PIL import Image, ImageDraw
import px
from px import TUFT, LEAF_S
from snes import out, preview, hexrgb, snap, pal_bytes, map_bytes, tile_bytes, TileSet
from paint import fit_tiles, reduce_tiles, convert, render as render_bg
from sprites import Sheet
import figure
from figure import Figure, POSES, ATHLETE, SS, rgba
import cast
import headkit

NET_X, GROUND_Y, NET_H = 128, 206, 46           # ev_badm.s has the same three

# ------------------------------------------------------------ the birdie flies
GRAV = 26
BG_TILES = 1024                                 # all of them
HEAD_WRAM = 0x3000                              # in $7E: where ev_badm.s unpacks two people's heads to
H0, DX0 = 14, 28                                # table size: heights 8 px apart, throws 8 px apart


def step(vx, vy):
    """one frame of ev_badm.s birdie_step, 8.8 velocities (numpy arrays)"""
    ax, ay = np.abs(vx), np.abs(vy)
    mx, mn = np.maximum(ax, ay), np.minimum(ax, ay)
    s = np.minimum((mx + (mn >> 2) + (mn >> 3)) >> 5, 127)
    dx, dy = (vx * s) >> 8, (vy * s) >> 8
    return vx - ((dx >> 2) + (dx >> 4)), vy - ((dy >> 2) + (dy >> 4)) - GRAV


def fly(vx, vy, h, n=150):
    """landing distance (px), frames, apex (px), and the path"""
    vx, vy = np.array(vx, np.int64), np.array(vy, np.int64)
    h = np.array(h, np.int64) * 256
    x = np.zeros_like(h)
    xs, hs = [x], [h]
    for _ in range(n):
        vx, vy = step(vx, vy)
        x, h = x + vx, h + vy
        xs.append(x)
        hs.append(h)
    xs, hs = np.array(xs), np.array(hs)
    down = hs <= 0
    t = np.where(down.any(0), down.argmax(0), n)
    return np.take_along_axis(xs, t[None], 0)[0] / 256, t, hs.max(0) / 256, xs / 256, hs / 256


def height_at(xs, hs, d):
    """height when the birdie has gone d px"""
    i = np.minimum((xs < d).sum(0), len(xs) - 1)
    return np.take_along_axis(hs, i[None], 0)[0]


def solve(vy, h, dx):
    lo, hi = np.full(h.shape, 60), np.full(h.shape, 3600)
    for _ in range(13):
        mid = (lo + hi) // 2
        far = fly(mid, vy, h)[0] >= dx
        hi, lo = np.where(far, mid, hi), np.where(far, lo, mid)
    return hi


def shots():
    """-> words vx, vy for [CLEAR, DROP, DRIVE, SMASH][height][distance]"""
    h, dx = np.meshgrid(np.arange(H0) * 8 + 4, np.arange(DX0) * 8 + 24, indexing='ij')
    tabs = []
    for kind in range(4):
        if kind < 3:
            lo, hi = np.full(h.shape, 40), np.full(h.shape, 3300)
            for _ in range(12):
                vy = (lo + hi) // 2
                vx = solve(vy, h, dx)
                _, _, apex, xs, hs = fly(vx, vy, h)
                if kind == 0:
                    ok = apex >= np.maximum(132, h + 34)
                elif kind == 1:
                    ok = (height_at(xs, hs, dx - 24) >= NET_H + 7) & (height_at(xs, hs, dx - 30) >= NET_H + 7)
                else:
                    ok = np.logical_and.reduce([height_at(xs, hs, np.maximum(dx - b, 1)) >= NET_H + 9
                                                for b in (56, 80, 100)]) | (dx < 64)
                    ok &= apex >= h + 3
                hi, lo = np.where(ok, vy, hi), np.where(ok, lo, vy)
            vy = hi
            vx = solve(vy, h, dx)
        else:
            S = 12.0 * 256
            lo, hi = np.full(h.shape, -int(S * .9)), np.full(h.shape, 300)
            for _ in range(12):
                vy = (lo + hi) // 2
                vx = np.sqrt(S * S - vy * vy).astype(int)
                far = fly(vx, vy, h)[0] >= dx
                hi, lo = np.where(far, vy, hi), np.where(far, lo, vy)
            vy = hi
            vx = np.sqrt(S * S - vy * vy).astype(int)
        tabs.append((vx, vy))
    # how far from the net each smash may start and still clear the tape
    vx, vy = tabs[3]
    xs, hs = fly(vx, vy, h)[3:]
    reach = np.zeros(h.shape, int)
    for d in range(8, 121):
        ok = height_at(xs, hs, d) >= NET_H + 4
        reach = np.where(ok, d, reach)
    data = bytearray()
    for vx, vy in tabs:
        for a, b in zip(vx.reshape(-1), vy.reshape(-1)):
            data += int(a).to_bytes(2, 'little') + (int(b) & 0xFFFF).to_bytes(2, 'little')
    out('badm_shots.bin', data)
    out('badm_reach.bin', bytes(int(v) for v in reach.reshape(-1)))
    return tabs, reach


DOWN = 136                                      # (and in the same picture as what's in front of the head, so far under it)
CELL = 104                                      # every frame is drawn in this square cell, feet at the middle bottom


# k ink  s skin  l its light  d shade  D deep  h hair  H hair light  t trunks' colour  T its shade  w white  g beard shade
KEY = dict(f=11, k=1, s=2, d=3, h=4, t=5, T=6, a=7, l=8, D=9, w=10, H=9, g=13, y=12, G=15)


def smooth2(a):
    """scale2x: double the size, corners kept clean"""
    p = np.pad(a, 1, mode='edge')
    B, D, F, H_, E = p[:-2, 1:-1], p[1:-1, :-2], p[1:-1, 2:], p[2:, 1:-1], a
    o = np.zeros((a.shape[0] * 2, a.shape[1] * 2), a.dtype)
    o[::2, ::2] = np.where((D == B) & (B != F) & (D != H_), D, E)
    o[::2, 1::2] = np.where((B == F) & (B != D) & (F != H_), F, E)
    o[1::2, ::2] = np.where((D == H_) & (D != B) & (H_ != F), D, E)
    o[1::2, 1::2] = np.where((H_ == F) & (D != H_) & (B != F), F, E)
    return o


SKIN, FARSKIN = (9, 3, 2, 8), (9, 9, 3, 3)
CLOTH, FARCLOTH = (6, 6, 5, 5), (6, 6, 6, 6)
SHORTS, FARSHORTS = (11, 11, 4, 4), (11, 11, 11, 11)     # under a tank top: dark, with the jersey's stripe
PIN_UP = 3.6                                    # a neck's pin: so far above the shoulders
SUNDIR = np.array([.56, -.70, .44])            # Gord looks into it (his picture's drawn facing right, and turned round)
SUNBACK = np.array([-.56, -.66, .50])            # ...and it's over your shoulder


class Toon:
    """An athlete built from rounded limbs lit by one low sun ahead of them,
    in four steps of skin, at 4x; then boiled down and inked."""

    def __init__(self, k=1.2, sun=SUNDIR, room=0):
        """room: spare pixels all round the cell, to see what would be cut off"""
        self.sun = sun
        self.room = room
        n = (CELL + room * 2) * SS
        self.n, self.k = n, k * SS
        self.a = np.zeros((n, n), np.uint8)
        self.yy, self.xx = np.mgrid[0:n, 0:n] + .5

    def put(self, m, nx, ny, nz, ramp, bias=0.):
        s = nx * self.sun[0] + ny * self.sun[1] + nz * self.sun[2] + bias
        lev = (s > -.32).astype(int) + (s > .12) + (s > .80)
        self.a[m] = np.array(ramp, np.uint8)[lev[m]]

    def limb(self, x, y, ang, length, r0, r1, ramp, bias=0.):
        """tapered round limb -> its far end"""
        k = self.k
        ux, uy = math.sin(math.radians(ang)), math.cos(math.radians(ang))
        L = length * k
        dx, dy = self.xx - x, self.yy - y
        t = np.clip((dx * ux + dy * uy) / max(L, 1e-6), 0, 1)
        r = (r0 + (r1 - r0) * t) * k / 2
        qx, qy = dx - ux * t * L, dy - uy * t * L
        m = qx * qx + qy * qy < r * r
        nx, ny = qx / r, qy / r
        self.put(m, nx, ny, np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1)), ramp, bias)
        return x + ux * L, y + uy * L

    def ball(self, x, y, rx, ry, ramp, bias=0., tilt=0):
        k = self.k
        c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        dx, dy = self.xx - x, self.yy - y
        u, v = (dx * c + dy * s) / (rx * k), (-dx * s + dy * c) / (ry * k)
        m = u * u + v * v < 1
        nx, ny = u * c - v * s, u * s + v * c
        self.put(m, nx, ny, np.sqrt(np.clip(1 - u * u - v * v, 0, 1)), ramp, bias)

    def poly(self, pts, col):
        from PIL import ImageDraw
        im = Image.new('L', (self.n, self.n))
        ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=1)
        self.a[np.asarray(im) > 0] = col

    def stroke(self, pts, col, w=1.0):
        from PIL import ImageDraw
        im = Image.new('L', (self.n, self.n))
        ImageDraw.Draw(im).line([tuple(p) for p in pts], fill=1, width=max(1, int(w * SS)), joint='curve')
        self.a[np.asarray(im) > 0] = col

    def head(self, img, x, y, tilt):
        """img (1x) turned about its neck, at 4x"""
        big = smooth2(smooth2(img))
        h, w = big.shape
        c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        dx, dy = self.xx - x, self.yy - y
        u, v = dx * c + dy * s + w * .47, -dx * s + dy * c + h * .5
        m = (u >= 0) & (u < w) & (v >= 0) & (v < h)
        g = np.zeros_like(self.a)
        g[m] = big[v[m].astype(int), u[m].astype(int)]
        self.a[g > 0] = g[g > 0]

    def cell(self):
        n = CELL + self.room * 2
        b = self.a.reshape(n, SS, n, SS).swapaxes(1, 2).reshape(n, n, SS * SS)
        cnt = np.stack([(b == c).sum(-1) for c in range(16)], -1).astype(float)
        solid = cnt[..., 1:].sum(-1) >= SS * SS / 2
        wt = np.array([0, 1.35, 1, 1, 1, 1, 1, 1.25, 1.05, 1, 1.15, 1, 1, 1, 1, 1])
        o = np.where(solid, (cnt * wt)[..., 1:].argmax(-1) + 1, 0).astype(np.uint8)
        o = tidy(o)
        return ink(o, self.sun[0] < 0)


def tidy(o):
    """no lone pixels: one with no friend beside it joins its neighbours"""
    q = o.copy()
    h, w = o.shape
    for y, x in zip(*np.nonzero(o)):
        c = o[y, x]
        if c in (1, 10, 7):
            continue
        ns = [o[j, i] for j in (y - 1, y, y + 1) for i in (x - 1, x, x + 1) if (j, i) != (y, x) and 0 <= j < h and 0 <= i < w]
        if c not in ns:
            v = [n for n in ns if n]
            if v:
                q[y, x] = max(set(v), key=v.count)
    return q


def ink(o, back=False):
    """one-pixel outline: near black, but let the light eat into it on the sun's side"""
    m = o > 0
    r = o.copy()
    h, w = o.shape
    P = np.pad(o, 1)
    for y in range(h):
        for x in range(w):
            if m[y, x]:
                continue
            up, dn, lf, rt = P[y, x + 1], P[y + 2, x + 1], P[y + 1, x], P[y + 1, x + 2]
            if not (up or dn or lf or rt):
                continue
            c = 1
            # a sunlit edge: something bright below or behind this pixel, nothing the other way
            for q, op in ((dn, up), (rt, lf) if back else (lf, rt)):
                if q == 8 and not op:
                    c = 9
            r[y, x] = c
    return r


def bat(f, x, y, a, blur=0):
    k = f.k
    ux, uy = math.sin(math.radians(a)), math.cos(math.radians(a))
    for r0, r1, col in ((0, 4.2, 1), (4.2, 9.2, 13)):
        f.stroke([(x + ux * r0 * k, y + uy * r0 * k), (x + ux * r1 * k, y + uy * r1 * k)], col, 2.2 if col == 1 else 1.5)
    cx, cy = x + ux * 14.6 * k, y + uy * 14.6 * k
    dx, dy = f.xx - cx, f.yy - cy
    v, u = (dx * ux + dy * uy) / k, (dx * uy - dy * ux) / k
    d = (u / 5.0) ** 2 + (v / 6.2) ** 2
    e = (u / 3.9) ** 2 + (v / 5.1) ** 2
    f.a[d < 1] = 10
    f.a[(d < 1) & (dx * f.sun[0] + dy * f.sun[1] < -2.2 * k) & (e >= 1)] = 14
    f.a[e < 1] = 15
    # strings, on the finished pixel grid so they stay a lattice
    X, Y = (f.xx // SS).astype(int), (f.yy // SS).astype(int)
    f.a[(e < 1) & (((X + Y) % 3 == 0))] = 14


def pan(f, x, y, a, face=0):
    """Gord's: ten inches of black cast iron, by the end of its long handle.
    A dish, seen a bit from the side: a flat floor low in a thin bright rim, and
    the outside of the wall showing past it. face: which side the food goes (+1/-1)"""
    k = f.k
    ux, uy = math.sin(math.radians(a)), math.cos(math.radians(a))
    px_, py_ = uy, -ux                          # across the handle
    if not face:                                # forehand: turned the way he's going, or up
        face = 1 if px_ * .7 - py_ * .7 > 0 else -1
    px_, py_ = px_ * face, py_ * face

    def at(r, s=0):
        return x + (ux * r + px_ * s) * k, y + (uy * r + py_ * s) * k
    f.stroke([at(-3.0), at(11)], 1, 2.5)        # the handle, its butt out behind the fist
    f.stroke([at(1, .35), at(10.4, .35)], 15, 1.1)
    R = 16.2
    dx, dy = f.xx - x, f.yy - y
    v, u = (dx * ux + dy * uy) / k - R, (dx * px_ + dy * py_) / k

    def disc(ru, rv, off):
        return ((u - off) / ru) ** 2 + (v / rv) ** 2 < 1
    for q in np.linspace(0, 1, 5):              # the wall, outside
        f.a[disc(4.9 - .8 * q, 6.5 - .8 * q, -2.3 * q)] = 11
    rim = disc(4.9, 6.5, 0)
    f.a[rim] = 15
    lit = dx * f.sun[0] + dy * f.sun[1] - R * k * (ux * f.sun[0] + uy * f.sun[1]) > 2.6 * k
    f.a[rim & lit] = 14
    f.a[disc(3.9, 5.5, -.15)] = 11
    f.a[disc(3.2, 4.8, -.75)] = 1


def can(f, x, y, tilt=0):
    """a tallboy, on the pixel grid so its label never crawls. The right way up,
    unless somebody's drinking out of it (tilt, degrees)"""
    k = f.k
    x, y = (round(x / SS - .5) + .5) * SS, (round(y / SS) + .0) * SS
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    dx, dy = (f.xx - x) / k, (f.yy - y) / k + 2
    X, Y = dx * c + dy * s, dy * c - dx * s - 2
    if f.sun[0] < 0:
        X = -X
    b = (np.abs(X) < 2.95) & (Y > -6.6) & (Y < 2.8)
    f.a[b] = 12
    f.a[b & (X < -1.3)] = 13
    f.a[b & (X > 1.5) & (Y < -3.6)] = 10
    f.a[b & (Y > -4.2) & (Y < -.9)] = 5
    f.a[b & (Y > -4.2) & (Y < -.9) & (X < -1.3)] = 6
    f.a[(np.abs(X) < 2.5) & (Y > -7.8) & (Y <= -6.5)] = 14
    f.a[(np.abs(X) < 1.2) & (X > .1) & (Y > -7.8) & (Y <= -6.5)] = 10


def mug(f, x, y):
    """a glass of beer in somebody's lap, foam and all"""
    k = f.k
    x, y = (round(x / SS - .5) + .5) * SS, round(y / SS) * SS
    X, Y = (f.xx - x) / k * (-1 if f.sun[0] < 0 else 1), (f.yy - y) / k
    b = (np.abs(X) < 2.95) & (Y > -5.6) & (Y < 2.8)
    f.a[b] = 12
    f.a[b & (X < -1.3)] = 13
    b = (np.abs(X) < 3.6) & (Y > -7.6) & (Y <= -4.2)
    f.a[b] = 10
    f.a[b & ((X < -1.6) | (Y > -5.))] = 14


DEF = dict(lean=0, bob=0, head=0, face='own', tail=0, flap=0)


class Shot:
    """one frame of somebody, all but his head: his body, what passes in front of his face (the same
    pixels again, or 0), the pixel his neck's pin is on, how his head's tilted, the top of his can"""
    def __init__(self, a, near, pin, tilt, at):
        self.a, self.near, self.pin, self.tilt, self.at = a, near, pin, tilt, at


def person(pose, who='p', tank=False, k=1.2):
    """feet on the bottom row. Whoever crouches so far that his soles would go through the gravel
    is stood back up on it; anything else that would be cut off is a mistake in the pose"""
    f = drawn(pose, who, k, tank)
    if not pose.get('still'):                   # (breathing: he sinks, his shoes (idle0's) don't)
        deep = max(0, len(np.nonzero(f.a[ROOM + CELL:].any(1))[0]) - 1)      # (the ink under a sole may go)
        if deep:
            f = drawn(dict(pose, bob=pose.get('bob', 0) - deep / k), who, k, tank)
        cut = f.a[ROOM:-ROOM, ROOM:-ROOM]
        lost = (f.a > 0).sum() - (cut > 0).sum() - (f.a[ROOM + CELL] > 0).sum()
        assert lost <= 0 and deep < 6, ('cut off', pose, lost, deep)
    f.a, f.near = f.a[ROOM:-ROOM, ROOM:-ROOM], f.near[ROOM:-ROOM, ROOM:-ROOM]
    f.pin = f.pin[0] - ROOM, f.pin[1] - ROOM
    return f


ROOM = 12

# ------------------------------------------------------------ heads: the cast's (docs/CAST.md)
HEAD_S = 8.2                                    # px a unit: an eighteen pixel face
HCELL, HPIN = 56, (28, 39)                      # room for a straw hat at any angle; the pixel the neck's pin is on


def eye_to_eye(at, s, **v):
    """headkit.place, but half a pixel either way, whichever puts the near pupil squarely on the grid: two
    pixels by three with white beside it. Anywhere else the brow runs into the lid and they all look cross"""
    cx, cy = headkit.place(at, s=s, **v)
    ex, ey = headkit.place((0., 0.), s=s, pin=(-.32, .05, .95), **v)
    on = lambda c, e, f: c + (f - (c - e) + .5) % 1. - .5
    return on(cx, ex, EYE_ON[0]), on(cy, ey, EYE_ON[1])


def smile(a, who, cx, cy, s, yaw, pitch, roll):
    """a small smile's a straight line by the time it's this small: turn up the near corner"""
    mx, my = headkit.place((0., 0.), s, yaw, pitch, roll, pin=(-.10, -.55, .95))
    x0, y0 = int(cx - mx), int(cy - my)
    m = [(y, x) for y in range(y0 - 2, y0 + 3) for x in range(x0 - 3, x0 + 4) if a[y, x] == 1 and a[y - 1, x] not in (0, 1) and a[y + 1, x] not in (0, 1)]
    if m:
        x = min(q[1] for q in m)
        y = min(q[0] for q in m if q[1] == x)
        if a[y - 1, x - 1] in (2, 3, 4) and a[y - 1, x] != 1:
            a[y - 1, x - 1] = 1
    return a


def head_at(i, tilt, face=None, ahead=False):
    """cast member i, looking up the court to the right, tilted so far (degrees, + forward), his neck
    cut where the shoulders start. ahead: the sun's in his face (whoever's beyond the net, before he's
    turned round), not over his shoulder"""
    who = cast.CAST[i]
    sun = FACE_SUN[ahead]
    v = dict(s=HEAD_S, yaw=35, pitch=0, roll=-tilt)
    cx, cy = eye_to_eye((HPIN[0] + .5, HPIN[1] + .5), **v)
    a = headkit.head(who, face=face, W=HCELL, H=HCELL, cx=cx, cy=cy, sun=sun, ambient=FILL, **v).copy()
    if (face or who.look) == 'smile':
        a = smile(a, who, cx, cy, **v)
    y, x = np.mgrid[0:HCELL, 0:HCELL]
    q = math.radians(tilt)
    down = -(x - HPIN[0]) * math.sin(q) + (y - HPIN[1]) * math.cos(q)
    neck = down > NECK_CUT
    a[neck & (a >= 2) & (a <= 5)] = 0           # skin below there is the body's
    p_ = np.pad((a > 1), 1)
    near = p_[:-2, 1:-1] | p_[2:, 1:-1] | p_[1:-1, :-2] | p_[1:-1, 2:]
    a[neck & (a == 1) & ~near] = 0
    if who.hair == 'long':
        a = far_lock(a, (x - HPIN[0]) * math.cos(q) + (y - HPIN[1]) * math.sin(q), down)
    return a


def far_lock(a, across, down):
    """long hair on the far side of the neck hangs in the open air under the chin, all in shade: a black
    block. It's behind the shoulder instead: off it comes, and the chin gets its edge back"""
    gone = np.isin(a, (1, 6, 7, 8)) & (across > 1.5) & ((down > -2.6) | (down > -8) & (across > 5.6))
    skin = np.pad(np.isin(a, (2, 3, 4, 5, 14)), 1)
    edge = skin[:-2, 1:-1] | skin[2:, 1:-1] | skin[1:-1, :-2] | skin[1:-1, 2:]
    return np.where(gone, np.where(edge, 1, 0), a).astype(a.dtype)


EYE_ON = 0.45, 0.46                             # where on a pixel (eye_to_eye)
NECK_CUT = -1
NECK_W = 5.6
NECKSKIN = (3, 3, 3, 3)
CHIN = 1.0, .6, 4.6, 2.8                        # its shadow: where (from the pin), how wide, how deep
# what whoever's over the net is called when it isn't a player: docs/CAST.md's looks, eight letters at most
TAGS = ('STRAW', 'PINK', 'STRUMMER', 'HOODIE', 'CREAM', 'BEARD', 'SPECS', 'BUSH HAT', 'BACKWARD', 'BANDANA', 'BUCKET', 'PONYTAIL',
        'TOPKNOT', 'SHADES', 'CAMO CAP', 'THE BOB', 'WET HAIR', 'ARMY CAP', 'TOQUE', 'AXE ARM', 'MOP TOP', 'GREEN', 'SILVER', 'SPF 100')
assert len(TAGS) == len(cast.CAST) and max(map(len, TAGS)) <= 8
FACE_SUN = (-.40, .62, .68), (.56, .70, .44)      # (x right, y up): the drive throws enough light back to see who it is
FILL = .08


def drawn(pose, who, k, tank=False):
    p = dict(DEF)
    p.update(pose)
    G = who == 'g'
    f = Toon(k, SUNDIR if G else SUNBACK, ROOM)
    K = f.k
    n = f.n
    ground = n - ROOM * SS
    lean = p['lean']
    sl, cl = math.sin(math.radians(lean)), math.cos(math.radians(lean))
    hx, hy = n / 2 - sl * 3 * K, ground - (17.5 - p['bob']) * K
    tl = 12.2                                   # chest above the hips
    cx, cy = hx + sl * tl * K, hy - cl * tl * K
    front2 = p.get('front', 0)

    def arm(i, far):
        up, lo = p['arms'][i]
        ramp = FARSKIN if far else SKIN
        sx, sy = cx + (-.8 if far else 1.0) * K * cl, cy + 1.4 * K
        ex, ey = f.limb(sx, sy, up, 6.4, 4.6, 3.7, ramp)
        x, y = f.limb(ex, ey, lo, 6.0, 3.9, 2.9, ramp)
        return x, y, lo, ramp

    def fist(f, x, y, ramp):
        f.ball(x, y, 2.2, 2.1, ramp, .08)

    def hold(f, x, y, ramp, q):                    # a palm under the can, a thumb and fingers up its side
        x, y = (round(x / SS - .5) + .5) * SS, round(y / SS) * SS
        f.ball(x - q * 1.2 * K, y + 2.4 * K, 2.9, 1.5, ramp)
        f.stroke([(x - 2.7 * K, y + .4 * K), (x + 2.5 * K, y + .4 * K)], ramp[2], 1.5 * k)
        f.stroke([(x - 2.7 * K, y + 1.7 * K), (x + 2.3 * K, y + 1.7 * K)], ramp[1], .9 * k)

    def grip(f, x, y, ramp):                       # the hand, and fingers right round the front
        q = math.radians(p.get('tilt', 0))
        f.stroke([(x - 2.6 * K * math.cos(q), y + .5 * K - 2.6 * K * math.sin(q)), (x + 2.2 * K * math.cos(q), y + .3 * K + 2.2 * K * math.sin(q))], ramp[1], 2.9 * k)
        f.stroke([(x - 2.2 * K * math.cos(q), y + 1.2 * K - 2.6 * K * math.sin(q)), (x + 1.8 * K * math.cos(q), y + 1.2 * K + 2.2 * K * math.sin(q))], ramp[0], 1.0 * k)

    def wrap(f, x, y, ramp):                       # his own hand round it, out in front of him: three fingers across the glass
        x, y = (round(x / SS - .5) + .5) * SS, round(y / SS) * SS
        f.ball(x - 2.6 * K, y + .6 * K, 1.5, 2.7, ramp, .1)
        for j, c in enumerate((ramp[3], ramp[2], ramp[1])):
            v = y + (j * 2 - 1.5) * SS
            f.stroke([(x - 2.6 * K, v), (x + (2.1 - .5 * (j == 2)) * K, v)], c, 1.0)
            f.stroke([(x - 1.4 * K, v + SS), (x + (1.6 - .5 * (j == 2)) * K, v + SS)], ramp[1], 1.0)

    def leg(i, far):
        up, lo = p['legs'][i]
        ramp = FARSKIN if far else SKIN
        cloth = (FARSHORTS if far else SHORTS) if tank else FARCLOTH if far else CLOTH
        ox = (-.7 if far else .7) * K
        kx, ky = f.limb(hx + ox, hy, up, 8, 5.2, 4.2, ramp)
        fx, fy = f.limb(kx, ky, lo, 7.0, 4.3, 3.0, ramp)
        # sock, shoe: white sole, a lit toe
        fa = max(-60, min(60, lo * .6))
        ax, ay = math.cos(math.radians(fa)), -math.sin(math.radians(fa))
        f.limb(fx - math.sin(math.radians(lo)) * 1.6 * K, fy - math.cos(math.radians(lo)) * 1.6 * K, lo, 1.4, 3.6, 3.6, (14, 14, 10, 10) if not far else (15, 15, 14, 14))
        f.limb(fx - ax * .6 * K, fy + (.2 * K), 90 - (-fa) if False else 90 + fa, 3.9, 3.9, 3.3, (11, 11, 11, 15) if not far else (11, 11, 11, 11))
        nx_, ny_ = -ay, ax                      # down through the sole
        s0 = (fx - ax * 2.2 * K + nx_ * 1.7 * K, fy - ay * 2.2 * K + .2 * K + ny_ * 1.7 * K)
        s1 = (fx + ax * 5.0 * K + nx_ * 1.7 * K, fy + ay * 5.0 * K + .2 * K + ny_ * 1.7 * K)
        f.stroke([s0, s1], 14 if far else 10, .8 * k)
        # trunks: wide, loose, flapping behind the leg
        L = 9.2
        f.limb(hx + ox, hy + 1.9 * K, up - p['flap'] * .4, L * .4, 7.4, 7.2, cloth)
        ux, uy = math.sin(math.radians(up - p['flap'])), math.cos(math.radians(up - p['flap']))
        a0 = (hx + ox, hy)
        hem = (a0[0] + ux * L * K, a0[1] + uy * L * K)
        px_, py_ = uy, -ux
        wb = 4.5 + abs(p['flap']) * .02

        def cut(u0, u1, v0, v1, col):           # a lengthwise piece of the cloth: from u0 to u1 across the hip, v0 to v1 at the hem
            f.poly([(a0[0] + px_ * u0 * K, a0[1] + py_ * u0 * K), (a0[0] + px_ * u1 * K, a0[1] + py_ * u1 * K),
                    (hem[0] + px_ * v1 * K, hem[1] + py_ * v1 * K), (hem[0] + px_ * v0 * K, hem[1] + py_ * v0 * K)], col)
        if G:                                   # the sun's in front of him: shade down the back of the leg
            cut(-3.7, 3.7, -wb, 3.9, cloth[2])
            if not far:
                cut(-3.7, -1.0, -wb, -2.0, cloth[0])
        else:                                   # it's behind you: the seat and the back of the leg are lit, the front isn't
            lit, dim = (SHORTS if tank else CLOTH)[2], (SHORTS if tank else CLOTH)[0]
            if far and up > p['legs'][0][0]:    # (out in front, the other leg's in its light)
                lit = dim
            cut(-3.7, 3.7, -wb, 3.9, lit)
            cut(*((-1.2, 3.7, -1.4, 3.9) if far else (1.5, 3.7, 1.3, 3.9)), dim)
            if not far:                         # a fold, where the cloth hangs off his behind
                f.stroke([(a0[0] - px_ * 1.6 * K + ux * 3.4 * K, a0[1] - py_ * 1.6 * K + uy * 3.4 * K), (hem[0] - px_ * 1.2 * K - ux * 1.4 * K, hem[1] - py_ * 1.2 * K - uy * 1.4 * K)], dim, .9 * k)
        if not far:                             # and a stripe down the seam
            f.stroke([(a0[0] + px_ * .8 * K, a0[1] + py_ * .8 * K), (hem[0] + px_ * .6 * K, hem[1] + py_ * .6 * K)], 5 if tank else 7, 1.0 * k)

    if not front2:
        up, lo = p['arms'][1]
        ramp = SKIN
        sx, sy = cx - 2.6 * K * cl, cy + 1.6 * K
        ex, ey = f.limb(sx, sy, up, 7.0, 4.6, 3.8, ramp)
        bx, by = f.limb(ex, ey, lo, 6.4, 3.9, 3.0, ramp)
        q = -1 if math.sin(math.radians(lo)) < 0 else 1
        by -= 1.6 * K
        bx += q * 1.4 * K
        can(f, bx, by - .6 * K, p.get('tilt', 0))
        f.at = bx, by - 8.4 * K
        hold(f, bx, by, ramp, q)
    leg(1, True)
    f.ball(hx - .4 * K, hy + 1.6 * K, 5.0, 3.7, (FARSHORTS if tank else FARCLOTH) if G else SHORTS if tank else CLOTH)
    # ---- the torso: ribs, belly, back
    ht = lean * .5 + p['head']
    ha = math.radians(ht)
    f.limb(cx, cy, 180 - ht, 4.6, NECK_W, NECK_W - .2, NECKSKIN)     # the neck, in the shade of his chin
    f.limb(cx, cy, -lean, tl - .5, 10.6 if tank else 11.0, 8.6 if tank else 8.2, SKIN)
    f.ball(cx + 1.4 * K * cl, cy + 1.6 * K, 4.6, 3.6, SKIN)
    if not tank:
        mx, my = hx + sl * 4.2 * K, hy - cl * 4.2 * K
        f.stroke([(cx + 1.0 * K * cl - sl * 2.6 * K, cy + 4.6 * K), (cx + 4.4 * K * cl - sl * 2.6 * K, cy + 4.4 * K)], 3, .8 * k)
        f.stroke([(cx + 2.4 * K * cl - sl * 5.4 * K, cy + cl * 6.4 * K + sl * 2 * K), (mx + 2.0 * K * cl, my)], 3, .7 * k)
        f.a[(np.hypot(f.xx - cx - 3.6 * K * cl, f.yy - cy - 2.9 * K - 3.0 * sl * K) < .62 * K)] = 9
    # the seat of the trunks, the near leg, the waistband
    f.ball(hx - .4 * K, hy + 1.8 * K, 5.3, 3.9, SHORTS if tank else CLOTH, -.25 if G else 0.)
    leg(0, False)
    w = 5.4
    nx, ny = cl, sl
    if not tank:
        f.limb(hx - nx * w * .86 * K, hy - ny * w * .86 * K - .6 * K, 90 - lean, w * 1.72, 3.2, 3.2, CLOTH)
        f.stroke([(hx - nx * w * K, hy - ny * w * K - 1.9 * K), (hx + nx * w * K, hy + ny * w * K - 1.9 * K)], 7, 1.1 * k)
    else:                                       # a tank top, a size too big, hanging over the shorts
        u, v = (f.xx - cx) / K * cl + (f.yy - cy) / K * sl, -(f.xx - cx) / K * sl + (f.yy - cy) / K * cl      # across him, and down
        half = 5.3 - .06 * np.clip(v, 0, 14)
        shirt = (np.abs(u) < half) & (v > -5.5) & (v < 14.2 + .10 * u)
        shirt &= (f.a > 0) | (v > 8)
        neck = ((u - 1.6) / 2.5) ** 2 + ((v + 3.4) / 4.0) ** 2 < 1
        s_ = u / 5.6 * (f.sun[0] * cl + f.sun[1] * sl) + .55 * f.sun[2] - .10 * v / 8
        f.a[shirt & ~neck] = np.where(s_ < -.02, 6, 5)[shirt & ~neck]
        f.a[shirt & ~neck & (v > 13.0 + .10 * u)] = 6
        rim = ((u - 1.6) / 3.3) ** 2 + ((v + 3.4) / 4.9) ** 2 < 1
        f.a[shirt & rim & ~neck] = 7
        for q0, q1, t in (((-1.0, 10.2), (2.6, 11.4), 1.0), ((-3.6, 5.8), (-1.6, 7.6), .9)):      # it hangs in folds
            f.stroke([(cx + (q0[0] * cl - q0[1] * sl) * K, cy + (q0[0] * sl + q0[1] * cl) * K), (cx + (q1[0] * cl - q1[1] * sl) * K, cy + (q1[0] * sl + q1[1] * cl) * K)], 6, t * k)
    pin = cx + math.sin(ha) * PIN_UP * K + .5 * K * cl, cy - math.cos(ha) * PIN_UP * K
    # his chin's shadow on his neck and collarbones
    u, v = (f.xx - pin[0]) / K * math.cos(ha) + (f.yy - pin[1]) / K * math.sin(ha), -(f.xx - pin[0]) / K * math.sin(ha) + (f.yy - pin[1]) / K * math.cos(ha)
    f.a[(((u - CHIN[0]) / CHIN[2]) ** 2 + ((v - CHIN[1]) / CHIN[3]) ** 2 < 1) & ((f.a == 2) | (f.a == 8))] = 3

    # ---- the near arm and what's in it
    def near(f):
        up, lo = p['arms'][0]
        if front2:                                  # the beer arm comes round in front
            u2, l2 = p['arms'][1]
            sx, sy = cx - .8 * K * cl, cy + 1.4 * K
            if front2 == 2:
                sx, sy = sx - sl * 2 * K, sy
            reach_ = 1.14 if 'tilt' in p and not p['tilt'] else 1
            ex, ey = f.limb(sx, sy, u2, 6.4 * reach_, 4.6, 3.7, SKIN)
            bx, by = f.limb(ex, ey, l2, 6.0 * reach_, 3.9, 2.9, SKIN)
            tl_ = p.get('tilt', 0)
            can(f, bx + .2 * K, by - .8 * K, tl_)
            f.at = bx + (.2 + 8 * math.sin(math.radians(tl_))) * K, by - (.8 + 7.8 * math.cos(math.radians(tl_))) * K
            if 'wrap' in p:
                wrap(f, bx, by, SKIN)
            elif abs(tl_) < 20:
                hold(f, bx, by, SKIN, 1)
            else:
                grip(f, bx, by, SKIN)
        sx, sy = cx + 1.0 * K * cl, cy + 1.4 * K
        ex, ey = f.limb(sx, sy, up, 6.4, 4.8, 3.8, SKIN)
        x1, y1 = ex + math.sin(math.radians(lo)) * 6.0 * K, ey + math.cos(math.radians(lo)) * 6.0 * K
        if G:
            pan(f, x1, y1, lo, p.get('pan', 0))
        else:
            bat(f, x1, y1, lo)
        f.limb(ex, ey, lo, 6.0, 4.0, 3.0, SKIN)
        fist(f, x1, y1, SKIN)
        return f
    if tank:
        strap = shirt & ~neck & (v < .9 - .5 * u) & (u < 1.5)
        sleeve = np.where(rim & strap, 7, f.a)
    near(f)
    if tank:                                    # the strap goes over his near shoulder
        f.a[strap] = sleeve[strap]
    g = near(Toon(k, f.sun, ROOM))
    at = getattr(f, 'at', None) or g.at
    a, b = f.cell(), g.cell()
    y, x = np.mgrid[0:len(a), 0:len(a)] + .5
    up = (x - cx / SS) * sl - (y - cy / SS) * cl            # (his shoulder and down is behind a beard)
    return Shot(a, np.where((b > 0) & (up > 1.5) & (not p.get('behind')), a, 0), (int(pin[0] // SS), int(pin[1] // SS)), ht,
                (round((at[0] - n / 2) / SS), round((ground - at[1]) / SS)))      # the top of the can, from the feet


UPA = (-56, -112)                               # beer arm: held well out behind, level, like a waiter's tray
RUN = [((38, 20), (-32, -58), 0.), ((24, -14), (-26, -92), 1.6), ((0, -22), (8, -98), -.8)]


def runs(arm, beer, lean, **kw):
    r = {}
    for i in range(6):
        fl, bl, bob = RUN[i % 3]
        if i > 2:
            fl, bl = bl, fl
        d = (0, 6, 3)[i % 3]
        r['run%d' % (i + 1)] = dict(legs=(fl, bl), arms=((arm[0] + d - 3, arm[1] + d * 2 - 6), (beer[0] + d - 3, beer[1] - d * .6 + 2)), lean=lean + (i % 3 == 1),
                                    bob=bob, tail=(14, -12, 4, 20, -6, 8)[i], flap=(6, 14, 2, 8, 12, 0)[i], jig=(0, 1.2, -.6)[i % 3], **kw)
    return r


P_POSE = {
    'idle0': dict(legs=((24, -8), (-22, -36)), arms=((40, 118), UPA), lean=8, bob=1, tail=66),
    'idle1': dict(still=1, legs=((27, -12), (-25, -41)), arms=((37, 113), (-54, -110)), lean=9, bob=1.8, tail=70),
    'idle2': dict(still=1, legs=((30, -16), (-28, -46)), arms=((34, 108), (-51, -107)), lean=10, bob=2.6, tail=74),
    'idleb': dict(legs=((24, -8), (-22, -36)), arms=((40, 118), UPA), lean=8, bob=1, tail=66, face='blink'),
    **runs((34, 102), (-52, -108), 12),
    'owind': dict(behind=1, legs=((30, 2), (-26, -38)), arms=((206, 262), (-46, -84)), lean=-14, head=-10, face='flat', tail=40),
    'ohit': dict(legs=((26, 4), (-16, -34)), arms=((142, 152), (-62, -100)), lean=10, head=-25, bob=-1.5, face='yell', tail=-6, flap=8),
    'ofoll': dict(legs=((36, 6), (-34, -62)), arms=((78, 42), (-78, -122)), lean=24, head=-10, bob=1, tail=-34, flap=14, face='yell'),
    'orec': dict(legs=((32, -4), (-28, -50)), arms=((44, 60), (-64, -112)), lean=17, bob=2, tail=30, flap=4),
    'uwind': dict(legs=((40, -6), (-30, -52)), arms=((-24, -66), UPA), lean=22, bob=3, face='flat', tail=30),
    'uhit': dict(legs=((52, 2), (-34, -62)), arms=((14, 72), (-70, -116)), lean=22, bob=4.5, face='yell', tail=-10, flap=12),
    'ufoll': dict(legs=((40, 0), (-26, -50)), arms=((140, 172), UPA), lean=4, head=-12, bob=1.5, tail=60, face='yell'),
    'jwind': dict(behind=1, legs=((40, -50), (-14, -96)), arms=((206, 268), (-58, -100)), lean=-16, head=-6, face='flat', tail=70, flap=-10),
    'jhit': dict(legs=((34, -34), (-26, -80)), arms=((138, 140), (-74, -108)), lean=10, head=-25, face='yell', tail=-30, flap=16),
    'jfall': dict(legs=((74, -40), (22, -78)), arms=((58, 84), (-100, -128)), lean=14, face='flat', tail=118, flap=-20),
    'jfoll': dict(legs=((58, 10), (-30, -70)), arms=((66, 44), (-92, -128)), lean=30, face='yell', tail=-44, flap=18),
    'land': dict(legs=((58, -30), (-46, -84)), arms=((52, 70), (-82, -122)), lean=22, bob=6.5, face='flat', tail=-50, flap=20),
    'dive1': dict(legs=((-20, -50), (-52, -84)), arms=((112, 104), (214, 196)), lean=52, bob=2, face='yell', front=2, tail=10),
    'dive2': dict(legs=((-62, -78), (-84, -58)), arms=((104, 98), (218, 194)), lean=72, head=-30, face='yell', front=2, tail=6, flap=6),
    'dive2b': dict(legs=((-98, -128), (-86, -106)), arms=((86, 88), (216, 192)), lean=92, head=-44, bob=5, face='yell', front=2, tail=22, flap=-6),
    'dive3': dict(legs=((-88, -112), (-96, -72)), arms=((94, 90), (216, 192)), lean=88, head=-12, bob=11.6, face='ow', front=2, tail=30),
    'dive3b': dict(legs=((-96, -128), (-102, -90)), arms=((90, 94), (212, 190)), lean=87, head=-6, bob=11.2, face='ow', front=2, tail=6),
    'dive4': dict(legs=((-90, -96), (-94, -92)), arms=((92, 90), (212, 188)), lean=91, head=16, bob=12.4, face='blink', front=2, tail=50),
    'dive4b': dict(legs=((-90, -96), (-94, -92)), arms=((92, 90), (206, 186)), lean=88, head=-26, bob=12.2, front=2, tail=60),
    'getup': dict(legs=((74, -36), (-14, -92)), arms=((52, 88), (-70, -128)), lean=36, head=-12, bob=7, tail=50),
    'sip0': dict(legs=((12, 4), (-12, -16)), arms=((30, 76), (52, 140)), lean=-4, head=-8, front=1, tail=60, tilt=-12),
    'sip1': dict(legs=((14, 6), (-14, -20)), arms=((26, 66), (96, 164)), lean=-12, head=-20, front=1, face='gulp', tail=30, tilt=-58),
    'sip2': dict(legs=((16, 8), (-16, -24)), arms=((22, 60), (112, 168)), lean=-18, head=-28, front=1, face='gulp', tail=14, tilt=-88, bob=.6),
    'sip3': dict(legs=((14, 2), (-14, -18)), arms=((16, 58), (62, 112)), lean=2, head=0, front=1, face='yell', tail=70, wrap=1),
    # serving: the birdie rides on the can. Up it hops, down it comes, and round comes the racket
    'srv0': dict(legs=((24, -4), (-24, -36)), arms=((-34, -78), (74, 98)), lean=3, head=4, bob=1.2, front=1, face='flat', tail=62, tilt=0),
    'srv1': dict(legs=((30, -14), (-28, -46)), arms=((-30, -72), (62, 92)), lean=6, head=8, bob=2.6, front=1, face='flat', tail=52, tilt=0),
    'srv2': dict(legs=((22, 0), (-22, -30)), arms=((-40, -86), (84, 114)), lean=0, head=-8, bob=.2, front=1, face='own', tail=90, tilt=0),
    'srv3': dict(legs=((38, -4), (-28, -50)), arms=((-14, -60), (70, 104)), lean=13, head=2, bob=2.6, front=1, face='yell', tail=20, tilt=0),
    'cheer0': dict(legs=((26, 8), (-24, -20)), arms=((134, 152), (-100, -140)), face='yell', lean=-6, head=-16, tail=64),
    'cheer1': dict(legs=((52, -22), (-34, -80)), arms=((144, 166), (-112, -148)), face='yell', lean=-8, head=-16, bob=-3, tail=104, flap=-14),
    'sad': dict(legs=((8, 4), (-8, -12)), arms=((22, 66), (-34, -74)), lean=14, head=24, face='flat', bob=1, tail=76),
    'sad1': dict(legs=((8, 4), (-8, -12)), arms=((18, 60), (-30, -68)), lean=18, head=30, face='blink', bob=1.6, tail=80),
    'legs': dict(legs=((52, 16), (-54, -20)), arms=((-40, -88), (-96, -140)), lean=48, head=20, bob=5, face='yell', tail=0),
}
Gb = (-34, 62)
G_POSE = {
    'idle0': dict(legs=((20, 2), (-20, -28)), arms=((44, 128), (-56, -110)), lean=0, bob=1),
    'idle1': dict(still=1, legs=((22, -2), (-22, -32)), arms=((42, 123), (-54, -108)), lean=1.5, bob=1.6, jig=.4),
    'idle2': dict(still=1, legs=((24, -6), (-24, -36)), arms=((40, 118), (-52, -105)), lean=3, bob=2.2, jig=.9),
    'idleb': dict(legs=((20, 2), (-20, -28)), arms=((44, 128), (-56, -110)), lean=0, bob=1, face='blink'),
    **runs((36, 104), (-54, -108), 7),
    **{k: dict(P_POSE[k]) for k in ('srv0', 'srv1', 'srv2', 'srv3', 'owind', 'ohit', 'ofoll', 'uwind', 'uhit', 'ufoll', 'jhit', 'sip1')},
    'sip3': dict(P_POSE['sip3']),
    'cheer0': dict(legs=((22, 10), (-22, -14)), arms=((132, 150), (-104, -144)), face='yell', lean=-6),
    'cheer1': dict(legs=((26, 2), (-26, -24)), arms=((122, 140), (-98, -140)), face='yell', lean=-10, bob=2, jig=1.6),
    'shrug': dict(legs=((10, 4), (-10, -12)), arms=((56, 128), (-56, -112)), face='flat', head=6),
    'shrug1': dict(legs=((10, 4), (-10, -12)), arms=((62, 138), (-62, -122)), face='blink', head=-4, bob=-.6, lean=-3),
    'whiff0': dict(legs=((52, 34), (4, -70)), arms=((-20, -70), (-100, -124)), lean=34, head=10, face='yell'),
    'whiff1': dict(legs=((20, -40), (-30, -40)), arms=((-110, -96), (70, 100)), lean=-10, head=-20, face='yell', bob=-1),
    'whiff2': dict(legs=((80, 60), (20, -30)), arms=((100, 120), (-120, -150)), lean=-32, head=-10, face='yell', bob=3),
    'bum0': dict(legs=((104, 74), (84, 66)), arms=((-30, -88), (-116, -150)), lean=-26, head=10, face='ow', bob=12.4),
    'bum1': dict(legs=((98, 70), (80, 62)), arms=((-32, -96), (-120, -154)), lean=-18, head=24, face='blink', bob=12.4, jig=.8),
}
P_PAL = list(ATHLETE)
P_PAL[8], P_PAL[9] = '#fce0b0', '#8c4848'


def cover(solid, size):
    """fewest size x size squares over the solid pixels, laid in rows that may
    start anywhere -> [(x, y)]"""
    h, w = solid.shape

    def band(y):
        col = solid[y:y + size].any(0)
        xs, x = [], 0
        while x < w:
            if col[x]:
                xs.append(max(0, min(x, w - size)))
                x += size
            else:
                x += 1
        return xs
    rows = solid.any(1)
    best = [0] * (h + size + 1)
    pick = [None] * (h + size + 1)
    for y in range(h - 1, -1, -1):
        if not rows[y]:
            best[y] = best[y + 1]
            continue
        n = max(0, min(y, h - size))
        best[y], pick[y] = len(band(n)) + best[y + size], n
    res, y = [], 0
    while y < h:
        if pick[y] is None:
            y += 1
            continue
        res += [(x, pick[y]) for x in band(pick[y])]
        y += size
    return res


def pack(a):
    """a frame as 16x16 sprites, with 8x8s where a big one would be mostly air
    -> (big [(x, y)], small [(x, y)]), which may hang over the edge. Few of them, little to send,
    and as little as can be on any one line: the machine draws 34 tiles' worth there, for everybody together"""
    solid = np.pad(a > 0, 16)
    h, w = solid.shape
    best = None
    for flip in (False, True):                  # cover it from either side, from several starting lines
        v = solid[:, ::-1] if flip else solid
        first = int(np.argmax(v.any(1)))
        for cut in range(0, 16, 2):
            top = max(0, first - cut)
            head = np.zeros_like(v)
            head[top:top + 16] = v[top:top + 16]
            rest = v.copy()
            rest[:top + 16] = False
            big = [(x, min(top, h - 16)) for x, _ in cover(head, 16)] + cover(rest, 16)
            left, keep, small = v.copy(), [], []
            for (x, y) in sorted(set(big), key=lambda c: -int(v[c[1]:c[1] + 16, c[0]:c[0] + 16].sum())):
                part = np.zeros_like(v)
                part[y:y + 16, x:x + 16] = left[y:y + 16, x:x + 16]
                if not part.any():
                    continue
                c8 = cover(part, 8)
                if len(c8) <= 2:
                    small += c8
                else:
                    keep.append((x, y))
                left[y:y + 16, x:x + 16] = False
            small = list(dict.fromkeys(small))
            line = np.zeros(h)
            for n, size in ((keep, 16), (small, 8)):
                for x, y in n:
                    line[y:y + size] += size // 8
            cost = len(keep) * 4 + len(small) + .6 * (len(keep) + len(small)) + PEAK * line.max() + CROWD * (line ** 2).sum()
            if flip:
                keep = [(w - 16 - x, y) for x, y in keep]
                small = [(w - 8 - x, y) for x, y in small]
            if best is None or cost < best[0]:
                best = (cost, keep, small)
    return tuple([(x - 16, y - 16) for x, y in v] for v in best[1:])


PEAK, CROWD = 3., .02
SHOE = 7
CAN_TOP = {}                                    # the top of the can in every frame
worst = {}                                      # the longest DMA either athlete ever asks for


_pictures = {}


def shot(job):
    return person(*job)


def pictures(poses, who):
    """{pose: (as he is, in a tank top)}"""
    if who not in _pictures:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor() as ex:
            got = list(ex.map(shot, [(p, who, tank) for p in poses.values() for tank in (False, True)], chunksize=4))
        _pictures[who] = {n: got[2 * i:2 * i + 2] for i, n in enumerate(poses)}
    return _pictures[who]


def faces(poses, who, most=5.5):
    """the pictures a head needs for these poses: {pose: n}, [(tilt, face)]. Tilts near enough to
    each other share one ('own' is whatever look a person's known for, and most of the time it's that)"""
    want = {}
    for name, p in poses.items():
        f = p.get('face', 'own')
        want.setdefault(f, []).append((pictures(poses, who)[name][0].tilt, name))
    at, heads = {}, []
    for f, v in sorted(want.items()):
        v.sort()
        while v:
            run = [q for q in v if q[0] <= v[0][0] + 2 * most]
            heads.append((round((run[0][0] + run[-1][0]) / 2), None if f == 'own' else f))
            at.update((n, len(heads) - 1) for _, n in run)
            v = v[len(run):]
    return at, heads


def cells(a, pieces, slot0=0):
    """(big, small) sprites of a picture -> {slot in VRAM: tile}, [(x, y, tile, size)]. Tiles run left to
    right through rows of 16: big ones take the left of two rows, 8x8s fill the rest"""
    big, small = pieces
    grid, rows = {}, []
    a = np.pad(a, 16)

    def tile(x, y):
        return tile_bytes(a[y + 16:y + 24, x + 16:x + 24].reshape(-1).tolist(), 4)
    for i, (x, y) in enumerate(big):
        for q, (ox, oy) in enumerate(((0, 0), (8, 0), (0, 8), (8, 8))):
            grid[i // 8 * 32 + i % 8 * 2 + (q & 1) + (q >> 1) * 16] = tile(x + ox, y + oy)
        rows.append((x, y, i // 8 * 32 + i % 8 * 2, 1))
    t = 0
    for (x, y) in small:
        while t in grid:
            t += 1
        grid[t] = tile(x, y)
        rows.append((x, y, t, 0))
    return grid, rows


def run_of(grid):
    last = max(grid)
    assert last < 64, last
    return b''.join(grid.get(i, bytes(32)) for i in range(last + 1))


def head_set(job):
    """one person's heads -> (bytes, longest DMA): a table (pieces, tiles, how many bytes of them, 0),
    the pieces (as the bodies', from the neck's pin), the tiles. Addresses are for the place it's unpacked to"""
    i, heads, ahead, at = job
    pcs, tls, ends = bytearray(), bytearray(), []
    for tilt, face in heads:
        a = head_at(i, tilt, face, ahead)
        assert not (a[0].any() or a[-1].any() or a[:, 0].any() or a[:, -1].any()), ('head cut off', i, tilt)
        grid, rows = cells(a, pack(a))
        run = run_of(grid)
        ends.append((len(pcs), len(tls), len(run)))
        for x, y, t, size in rows:
            pcs += bytes([(x - HPIN[0]) & 255, (y - HPIN[1]) & 255, t, 0, 9 if size else 0])
        pcs.append(0x80)
        tls += run
    a0 = at + 8 * len(heads)
    tab = b''.join((a0 + p).to_bytes(2, 'little') + (a0 + len(pcs) + t).to_bytes(2, 'little') + n.to_bytes(2, 'little') + bytes(2) for p, t, n in ends)
    return tab + pcs + tls, max(n for *_, n in ends)


def anyhead(tilt, face, ahead):
    """where somebody or other's head has a pixel"""
    return np.any([head_at(i, tilt, face, ahead) > 0 for i in range(len(cast.CAST))], 0)


def build_frames(poses, tag, who):
    """-> {'bare': [tiles], 'tank': [tiles]}, asm text, [(name, head, pin x, pin y)], heads. One DMA a frame.
    Shirt or no shirt it's the same sprites. The ones in front of his face come first, then $80, then the rest"""
    at, heads = faces(poses, who)
    solid = [anyhead(t, f, who == 'g') for t, f in heads]
    datas, text, pins = {'bare': [], 'tank': []}, [], []
    CAN_TOP[who] = []
    still = [s.a[-SHOE:] for s in pictures(poses, who)['idle0']]
    for name in poses:
        two = pictures(poses, who)[name]
        CAN_TOP[who].append(two[0].at)
        if name[:4] == 'idle':                  # breathing: the shoes don't
            for s, shoes in zip(two, still):
                s.a[-SHOE:] = shoes
        px_, py_ = two[0].pin
        pins.append((name, at[name], px_ - CELL // 2, py_ - CELL))
        both = (two[0].a > 0) | (two[1].a > 0)
        m = np.zeros((CELL + 2 * HCELL,) * 2, bool)
        m[py_ - HPIN[1] + HCELL:, px_ - HPIN[0] + HCELL:][:HCELL, :HCELL] = solid[at[name]]
        m = m[HCELL:-HCELL, HCELL:-HCELL]
        near = ((two[0].near > 0) | (two[1].near > 0)) & m
        rest = pack(both)
        over = pack(near) if near.any() else ([], [])
        k = len(over[0]), len(over[1])
        runs = []
        for s in two:
            front = np.pad(np.where((two[0].near > 0) | (two[1].near > 0), s.a, 0), ((0, DOWN - CELL), (0, 0)))
            grid, rows = cells(np.concatenate([front, s.a]), ([(x, y) for x, y in over[0]] + [(x, y + DOWN) for x, y in rest[0]],
                                                               [(x, y) for x, y in over[1]] + [(x, y + DOWN) for x, y in rest[1]]))
            runs.append(run_of(grid))
        datas['bare'].append(runs[0])
        datas['tank'].append(runs[1])
        nb = len(over[0]) + len(rest[0])
        front = rows[:k[0]] + rows[nb:nb + k[1]]
        lines = ['%s_%s:' % (tag, name)]
        for part, up in ((front, 0), ([r for r in rows if r not in front], DOWN)):
            for x, y, t, size in part:
                lines.append('    .byte $%02X, $%02X, $%02X, $00, %d' % ((x - CELL // 2) & 255, (y - up - CELL) & 255, t, size))
            lines.append('    .byte $80')
        text.append('\n'.join(lines))
        worst[tag] = max(worst.get(tag, (0,)), (len(runs[0]) // 32, name, len(front)))
    return datas, text, pins, heads


# ------------------------------------------------------------ our driveway
W, H = 256, 224
# Every colour has three looks: an hour before the title picture, that very moment, and just after.
# Materials share them, so four palettes can hold the lot
LOOK = {
    'ink': ('#1c1438', '#140c30', '#0c0824'),
    # leaves and grass, deep shade to backlit
    'g0': ('#1c2c48', '#142038', '#0c1028'), 'g1': ('#2c504c', '#203840', '#101c34'), 'g2': ('#4c7440', '#38503c', '#1c3040'),
    'g3': ('#84a03c', '#687038', '#2c4448'), 'g4': ('#c4c44c', '#a89440', '#405c50'), 'g5': ('#f4ec80', '#f0c858', '#607450'),
    # cedar, bark
    'w1': ('#482840', '#34203c', '#201438'), 'w2': ('#704450', '#582c48', '#382440'),
    'w3': ('#9c6450', '#804c4c', '#503450'), 'w4': ('#c48c5c', '#a8684c', '#6c4454'), 'w5': ('#e8b880', '#d49060', '#90605c'), 'w6': ('#fce0a0', '#f8bc70', '#b08468'),
    # the old shingles
    'r2': ('#8c4044', '#702c3c', '#3c2040'), 'r3': ('#c06c4c', '#a44c44', '#582c48'), 'r4': ('#f0a064', '#e47c50', '#784050'),
    # gravel
    'v0': ('#543858', '#3c2850', '#201840'), 'v1': ('#785468', '#583c5c', '#30244c'), 'v2': ('#a07870', '#7c5060', '#443458'), 'v3': ('#c49c7c', '#a47060', '#584460'),
    'c1': ('#fcf0d0', '#fcd4a8', '#b898a0'),
    # slate, tin, paint
    's1': ('#2c2850', '#201c44', '#141438'), 's2': ('#403c64', '#302854', '#1c1c44'), 's3': ('#645c88', '#504874', '#302c58'),
    'st': ('#a898b0', '#8c6c90', '#54487c'), 'cr': ('#ecd0b8', '#e0a490', '#907484'),
    # windows: sky in them, then lamps
    'l0': ('#3c3c68', '#30285c', '#f8a838'), 'l1': ('#706c98', '#604880', '#fcc850'), 'l2': ('#d898a0', '#d86c78', '#fcdc70'), 'l3': ('#fcd098', '#fcb060', '#fcf0a0'),
    'p1': ('#a07870', '#7c5060', '#90604c'), 'p2': ('#c49c7c', '#a47060', '#c88c50'),
    # far things, close to the sky's own colours
    'h0': ('#805c98', '#50306c', '#201c46'), 'f0': ('#986888', '#643868', '#281f4a'), 'f1': ('#b88080', '#905070', '#33254f'), 'f2': ('#d49488', '#b05c68', '#40284c'),
    'k1': ('#c880a0', '#984078', '#342450'), 'k2': ('#f0a490', '#e06870', '#503058'),
    'b1': ('#808054', '#645044', '#242844'), 'b2': ('#a0a450', '#887044', '#2c3c48'),
    # and a few bright odds and ends
    'tl': ('#f05848', '#f04840', '#a02838'), 't1': ('#2c64a8', '#244c90', '#183060'), 't2': ('#58a0d0', '#4880b8', '#305080'),
}
MATS = dict(air='ink', cloud='h0 k1 k2 w6', far='f0 f1 f2', haze='h0 f0 f1', bud='h0 b1 b2 g4', bush='g0 g1 g2 g3 g4 g5', grass='g0 g1 g2 g3 g4 g5',
            pine='ink g0 g1 g2 g3 g4', bark='ink w1 w2 w3 r4 w6', wood='ink w1 w2 w3 w4 w5 w6', rust='ink w1 r2 r3 r4', roof='ink s1 s2 s3',
            glass='l0 l1 l2 l3', cglass='s1 s3 r4', pool='p1 p1 p2', white='s3 st cr', gravel='v0 v1 v2 v3 w5 w6', steel='s1 s3 st cr',
            car='ink s2 s3 st cr', tail='r2 tl', tarp='s1 t1 t2', chalk='w5 c1')
T0, T1, T2 = [{m: [LOOK[n][i] for n in v.split()] for m, v in MATS.items()} for i in range(3)]
SKY0 = [(0, '#383484'), (22, '#4c4298'), (44, '#7050a4'), (64, '#9860a8'), (82, '#c4749c'), (98, '#e48c8c'), (114, '#f8a87c'), (130, '#fcc87c'), (150, '#fce094'), (223, '#fce094')]

SKY1 = [(0, '#241c4c'), (20, '#382864'), (40, '#54347c'), (58, '#7c4088'), (76, '#ac5084'), (94, '#d86c78'), (110, '#f09468'), (126, '#fcbc64'), (146, '#fcdc84'), (223, '#fcdc84')]
SKY2 = [(0, '#0c0c30'), (24, '#141440'), (50, '#201c50'), (74, '#342860'), (94, '#503468'), (110, '#74406c'), (124, '#a0506c'), (138, '#d06c60'), (150, '#e88858'), (223, '#e88858')]

S = 177                          # where the house meets the ground
SUN = (55, 129)
AX, AY = 182, 97                 # the A's peak




def rgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def clouds(c, R):
    """long and thin, their feet in the light. None behind the score, none bright where the birdie flies"""
    def streak(x0, x1, y, t, top, foot, sd):
        q = random.Random(sd)
        n = x1 - x0
        for x in range(max(0, x0), min(W, x1)):
            u = (x - x0) / n
            e = math.sin(math.pi * u) ** .6
            up = t * e * (.8 + .35 * math.sin(u * 9 + sd) + .15 * math.sin(u * 23 + sd * 2))
            dn = t * .3 * e * (.8 + .5 * math.sin(u * 13 + sd * 3))
            a, b = round(y - up), round(y + dn)
            for yy in range(a, b + 1):
                c.dot(x, yy, 'cloud', top if yy < b - (e > .5) else foot)
    for a in ((150, 236, 52, 3.4, 0, 0, 4), (-10, 60, 60, 3, 0, 1, 5), (96, 170, 72, 2.6, 0, 1, 6), (196, 262, 78, 3.2, 1, 1, 8),
              (40, 100, 86, 2.6, 1, 2, 7), (120, 164, 93, 1.8, 1, 2, 9), (62, 126, 104, 2.4, 2, 3, 10), (206, 256, 100, 2.4, 1, 2, 11), (84, 112, 112, 1.4, 2, 3, 12)):
        streak(*a)


def far_bush(c, R):
    """the far side of the field: a hazy line, and bare maples with the first leaves on"""
    x = np.arange(W)
    top = 138 - 5 * np.sin(x * .045 + 1) - 3 * np.sin(x * .13) - 2 * np.sin(x * .31)
    for i in range(W):
        c.fill(c.rect(i, int(top[i]), i, S), 'far', 0)
    xx, yy = np.meshgrid(x, np.arange(H))
    r = np.hypot(xx - SUN[0], (yy - SUN[1]) * .9)
    f = c.mat == c.m('far')
    for rad, l in ((30, 1), (20, 2)):
        c.fill(f & (r < rad + 2 * np.sin(xx * .9) + 1.5 * np.sin(yy * 1.3)), 'far', l)
    for i in range(0, W, 7):                       # little spires along it
        h = R.randrange(4, 12)
        y = int(top[min(255, i)])
        for k in range(h):
            w = (k + 1) // 3
            c.fill(c.rect(i - w, y - h + k + 2, i + w, y - h + k + 2), 'far', 2 if abs(i - SUN[0]) < 16 else 1 if abs(i - SUN[0]) < 28 else 0)



def crown(c, R, name, x, y, k, lean=0, lo=0, hi=4, off=0):
    """a maple's top: a dozen boughs, back and shaded first, the sun's side last"""
    for dx, dy, rx, ry, b in ((12, 10, 9, 5, 0), (3, 12, 9, 5, 0), (17, 4, 7, 5, 0), (9, 7, 10, 6, 1), (-11, 9, 10, 6, 1), (13, -2, 10, 6, 1), (2, 4, 9, 5, 1),
                              (-9, -1, 12, 7, 2), (4, -8, 11, 6, 2), (-3, -13, 8, 5, 3)):
        px.leaves(c, R, name, [(x + dx * k + lean * dy / -12., y + dy * k, rx * k, ry * k)], sun=(-.8, -.35), base=b + off, span=3, gap=4.2, small=k < .8, lo=lo, hi=hi)


def pole(c, x, y0, y1, w0, w1, lean, name='bark', lv=(3, 1), forks=()):
    """a bare trunk, sun down its left"""
    n = y1 - y0
    at = lambda t: x + lean * (1 - t) ** 1.6
    for k in range(n + 1):
        t = k / n
        w = max(1, round(w0 + (w1 - w0) * t))
        a = round(at(t))
        for j in range(w):
            c.dot(a + j, y0 + k, name, lv[0] if j == 0 else lv[1])
    for t, s, ln in forks:
        bx, by = at(t), y0 + n * t
        for k in range(ln):
            xx, yy = bx + s * k * .55, by - k
            c.dot(xx, yy, name, lv[1] if s > 0 else lv[0])
            if k in (ln // 2, ln * 3 // 4):
                for q in range(ln // 4):
                    c.dot(xx + s * (q + 1), yy - q - 1, name, lv[1])


def boards(c, mask, x0, x1, step, lev, y0, y1, seed=0):
    """upright cedar boards, each its own age"""
    c.fill(mask, 'wood', lev)
    for n, bx in enumerate(range(x0, x1, step)):
        v = (0, 0, -1, 0, 1, 0, -1, 0, 1, 0, 0)[(n * 7 + seed) % 11]
        c.fill(mask & c.rect(bx + 1, 0, bx + step - 1, H - 1), 'wood', lev + v)
        c.fill(mask & c.rect(bx, 0, bx, H - 1), 'wood', lev - 1)
        for k in range(2):
            y = y0 + (n * 31 + k * 17 + seed * 5) % max(1, y1 - y0)
            x = bx + 1 + (n + k) % max(1, step - 2)
            c.fill(mask & c.rect(x, y, x, y + 3 + n % 4), 'wood', lev + v - 1)


def courses(c, mask, name, lev, x0, x1, ys, slope, lap):
    """shingles: rows with a dark foot, broken by joints, some of them catching light"""
    for k, y0 in enumerate(ys):
        for x in range(x0, x1):
            y = int(round(y0 + slope * (x - x0)))
            if 0 <= y < H and mask[y, x]:
                c.dot(x, y, name, lev - 1)
                if (x + k * 4) % lap == 0:
                    for q in range(1, 3):
                        if mask[y - q, x]:
                            c.dot(x, y - q, name, lev - 1)
                if (x * 5 + k * 11) % 37 < 6 and mask[y - 1, x]:
                    c.dot(x, y - 1, name, lev + 1)


def house(c, R):
    """the A-frame and its bunkie from the drive. The sun's off to the left: faces that
    look that way are gold, the big roof's far slope and the long wall are in the shade"""
    # ---- lean-to and stovepipe behind it all
    lt = c.poly([(214, S - 28), (240, S - 23), (240, S - 1), (214, S - 1)])
    boards(c, lt, 214, 241, 4, 1, S - 28, S, 3)
    c.fill(c.poly([(208, S - 35), (243, S - 26), (243, S - 23), (208, S - 31)]), 'roof', 1)
    c.fill(c.line(208, S - 35, 243, S - 26), 'roof', 3)
    c.fill(c.rect(213, S - 83, 216, S - 40), 'steel', 0)
    c.fill(c.rect(213, S - 83, 213, S - 40), 'steel', 2)
    c.fill(c.rect(214, S - 83, 214, S - 40), 'steel', 1)
    c.fill(c.rect(211, S - 87, 218, S - 85), 'steel', 0)
    c.fill(c.rect(211, S - 87, 215, S - 87), 'steel', 3)
    c.fill(c.rect(211, S - 86, 213, S - 86), 'steel', 2)
    # ---- the long wall, deep under its eave
    mw = c.poly([(116, S - 32), (172, S - 32), (172, S - 6), (116, S - 5)])
    boards(c, mw, 116, 172, 5, 2, S - 32, S - 6, 1)
    c.shade(c.rect(116, S - 32, 172, S - 27), -1, ['wood'])
    # its door, a window
    c.fill(c.rect(141, S - 25, 149, S - 6), 'wood', 0)
    c.fill(c.rect(142, S - 24, 148, S - 6), 'white', 0)
    c.fill(c.rect(143, S - 22, 147, S - 16), 'glass', 1)
    c.fill(c.rect(143, S - 22, 144, S - 19), 'glass', 2)
    # ---- roofs: the long one, then the bunkie's far slope
    mr = c.poly([(97, S - 53), (174, S - 50), (174, S - 31), (120, S - 31)])
    c.fill(mr, 'rust', 1)
    courses(c, mr, 'rust', 1, 96, 176, [S - 48, S - 44, S - 40, S - 36, S - 32], .0, 9)
    c.fill(c.line(97, S - 53, 174, S - 50), 'rust', 3)
    c.fill(c.rect(118, S - 31, 170, S - 31), 'rust', 0)
    br = c.poly([(96, S - 59), (112, S - 53), (131, S - 30), (117, S - 32)])
    c.fill(br, 'rust', 0)
    for k in range(6):
        c.fill(c.line(99 + k * 4, S - 54 + k * 4, 116 + k * 3, S - 50 + k * 4) & br, 'rust', 1)
    # ---- the bunkie: side in the shade, gable in the sun
    sw = c.poly([(115, S - 32), (128, S - 30), (128, S - 4), (115, S)])
    boards(c, sw, 116, 129, 4, 1, S - 30, S, 2)
    fw = c.poly([(76, S - 33), (96, S - 55), (115, S - 33), (115, S), (76, S)])
    boards(c, fw, 76, 116, 5, 4, S - 50, S, 5)
    c.fill(c.rect(77, S - 33, 114, S - 33), 'wood', 2)
    c.fill(c.rect(77, S - 34, 114, S - 34), 'wood', 5)
    c.fill(c.rect(76, S - 33, 76, S), 'wood', 6)
    c.fill(c.rect(114, S - 32, 115, S), 'wood', 2)
    c.shade(c.poly([(96, S - 56), (116, S - 33), (116, S - 26), (96, S - 49), (76, S - 28), (76, S - 33)]) & fw, -2, ['wood'])
    c.shade(c.rect(76, S - 2, 128, S), -1, ['wood'])
    for o, l in ((0, 4), (1, 3), (2, 2), (3, 0)):
        c.fill(c.line(70, S - 28 + o, 96, S - 60 + o), 'rust', l)
        c.fill(c.line(96, S - 60 + o, 120, S - 31 + o), 'rust', max(0, l - 2))
    # its window: four panes full of sunset
    c.fill(c.rect(87, S - 26, 101, S - 12), 'white', 2)
    c.fill(c.rect(101, S - 26, 101, S - 12), 'white', 0)
    c.fill(c.rect(89, S - 24, 99, S - 14), 'glass', 1)
    c.fill(c.poly([(89, S - 24), (97, S - 24), (89, S - 15)]), 'glass', 2)
    c.fill(c.poly([(89, S - 24), (92, S - 24), (89, S - 20)]), 'glass', 3)
    c.fill(c.rect(89, S - 19, 99, S - 19), 'white', 1)
    c.fill(c.rect(94, S - 24, 94, S - 14), 'white', 1)
    c.shade(c.rect(86, S - 11, 102, S - 10), -1, ['wood'])
    # ---- the A
    pk = (AX, AY)
    k_ = (S - 1 - AY) / 78.
    lf, rf = (AX - 31, S - 1), (AX + 31, S - 1)
    bk0, bk1 = (AX + 23, AY + 6), (AX + 56, S - 5)
    roof = c.poly([pk, bk0, bk1, rf])
    c.fill(roof, 'roof', 1)
    for k in range(17):
        b = (k + 1) / 17
        x0, y0 = pk[0] + (rf[0] - pk[0]) * b, pk[1] + (rf[1] - pk[1]) * b
        x1, y1 = bk0[0] + (bk1[0] - bk0[0]) * b, bk0[1] + (bk1[1] - bk0[1]) * b
        c.fill(c.line(x0, y0, x1, y1) & roof, 'roof', 0)
        for t in range(4):
            f = t * .25 + (k % 2) * .12 + .06
            ax, ay = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
            c.fill(c.line(ax, ay - 1, ax - 1, ay - 4) & roof, 'roof', 0)
            if (k * 5 + t * 3) % 7 < 2:
                c.fill(c.line(ax + 2, ay - 2, ax + 5, ay - 2) & roof, 'roof', 2)
    c.fill(c.line(pk[0], pk[1], *bk0), 'roof', 3)
    c.fill(c.line(*bk0, *bk1), 'roof', 2)
    c.fill(c.poly([(AX - 1, AY - 2), (AX - 33, S - 3), (AX + 33, S - 3)]), 'wood', 0)
    wall = c.poly([(AX, AY + 8), (AX - 26, S - 6), (AX + 26, S - 6)])
    boards(c, wall, AX - 27, AX + 28, 5, 3, S - 74, S - 8, 1)
    c.fill(wall & c.rect(AX - 20, S - 34, AX + 21, S - 33), 'wood', 1)
    c.fill(wall & c.rect(AX - 20, S - 35, AX + 21, S - 35), 'wood', 5)
    # the loft window, the sign, the door
    c.fill(c.rect(AX - 7, S - 57, AX + 7, S - 44), 'white', 1)
    c.fill(c.rect(AX - 7, S - 57, AX - 7, S - 44), 'white', 2)
    c.fill(c.rect(AX - 6, S - 56, AX + 6, S - 45), 'glass', 1)
    c.fill(c.poly([(AX - 6, S - 56), (AX + 3, S - 56), (AX - 6, S - 47)]), 'glass', 2)
    c.fill(c.poly([(AX - 6, S - 56), (AX - 2, S - 56), (AX - 6, S - 52)]), 'glass', 3)
    c.fill(c.rect(AX, S - 57, AX, S - 44), 'white', 1)
    c.fill(c.rect(AX - 9, S - 41, AX + 9, S - 37), 'wood', 0)
    c.fill(c.rect(AX - 9, S - 42, AX + 9, S - 38), 'wood', 5)
    for q in (-6, -3, -2, 1, 4, 5):
        c.dot(AX + q, S - 40, 'wood', 1)
    c.fill(c.rect(AX - 6, S - 29, AX + 6, S - 6), 'wood', 0)
    c.fill(c.rect(AX - 5, S - 28, AX + 5, S - 6), 'white', 1)
    c.fill(c.rect(AX - 5, S - 28, AX - 4, S - 6), 'white', 2)
    c.fill(c.rect(AX - 3, S - 26, AX + 3, S - 17), 'glass', 1)
    c.fill(c.rect(AX - 3, S - 26, AX - 1, S - 22), 'glass', 2)
    c.fill(c.rect(AX - 3, S - 14, AX + 3, S - 9), 'white', 0)
    for x0, x1 in ((AX + 10, AX + 17), (AX - 18, AX - 11)):
        c.fill(c.rect(x0, S - 25, x1, S - 15), 'wood', 1)
        c.fill(c.rect(x0 + 1, S - 24, x1 - 1, S - 16), 'glass', 0)
        c.fill(c.rect(x0 + 1, S - 24, x0 + 2, S - 20), 'glass', 1)
    # the eave's own shadow, then the rakes
    c.shade(c.poly([(AX, AY + 5), (AX - 27, S - 6), (AX - 21, S - 6), (AX + 1, AY + 19)]) & wall, -1, ['wood', 'white', 'glass'])
    c.shade(c.poly([(AX, AY + 5), (AX + 27, S - 6), (AX + 23, S - 6), (AX, AY + 15)]) & wall, -1, ['wood'])
    for o, m, l in ((-2, 'rust', 4), (-1, 'rust', 4), (0, 'rust', 3), (1, 'rust', 2), (2, 'wood', 0)):
        c.fill(c.line(AX - 34 + o, S, AX - 1 + o, AY - 2), m, l)
    for o, m, l in ((-2, 'wood', 0), (-1, 'rust', 1), (0, 'rust', 1), (1, 'rust', 2), (2, 'rust', 0)):
        c.fill(c.line(AX + 34 + o, S, AX + 1 + o, AY - 2), m, l)
    c.fill(c.rect(AX - 2, AY - 4, AX + 2, AY - 1), 'rust', 3)
    c.fill(c.rect(AX - 2, AY - 4, AX - 1, AY - 2), 'rust', 4)
    # ---- the porch
    for x0, x1 in ((130, AX - 7), (AX + 7, AX + 36)):
        c.fill(c.rect(x0, S - 6, x1, S - 5), 'wood', 4)
        c.fill(c.rect(x0, S - 4, x1, S + 1), 'wood', 0)
        for q in range(x0 + 3, x1, 7):
            c.fill(c.rect(q, S - 4, q, S + 1), 'wood', 1)

    def rail(x0, x1):
        c.shade(c.rect(x0, S - 9, x1, S - 6), -1, ['wood', 'white'])
        for q in range(x0 + 2, x1, 4):
            c.fill(c.rect(q, S - 15, q, S - 7), 'wood', 4)
            c.fill(c.rect(q + 1, S - 15, q + 1, S - 7), 'wood', 0)
        c.fill(c.rect(x0, S - 17, x1, S - 17), 'wood', 6)
        c.fill(c.rect(x0, S - 16, x1, S - 16), 'wood', 2)
        for q in (x0, x1 - 1):
            c.fill(c.rect(q, S - 19, q, S - 5), 'wood', 5)
            c.fill(c.rect(q + 1, S - 18, q + 1, S - 5), 'wood', 1)
    rail(AX - 32, AX - 9)
    rail(AX + 8, AX + 35)
    for k in range(3):
        c.fill(c.rect(AX - 8 - k * 2, S - 5 + k * 3, AX + 8 + k * 2, S - 5 + k * 3), 'wood', 5)
        c.fill(c.rect(AX - 8 - k * 2, S - 4 + k * 3, AX + 8 + k * 2, S - 3 + k * 3), 'wood', 1)
        c.fill(c.rect(AX - 8 - k * 2, S - 3 + k * 3, AX + 8 + k * 2, S - 3 + k * 3), 'wood', 0)



def logs(c, R):
    """next winter, stacked by the drive, and the blue tarp that was going to cover it"""
    for j, r in enumerate(('........22222..........', '.....2222111222........', '...22211111111122......', '..2211111000111112.....', '.211110001111000111.2..', '.11100011110001111011..')):
        for i, ch in enumerate(r):
            if ch != '.':
                c.dot(208 + i, S - 7 + j, 'tarp', int(ch))
    for x, y in ((204, S + 3), (212, S + 3), (220, S + 3), (208, S - 2), (216, S - 2)):
        for j, r in enumerate(('.444.', '45554', '45354', '35553', '.333.')):
            for i, ch in enumerate(r):
                if ch != '.':
                    c.dot(x + i, y + j, 'wood', int(ch))
        c.fill(c.rect(x + 5, y, x + 12, y + 4), 'wood', 1)
        c.fill(c.rect(x + 5, y, x + 11, y), 'wood', 3)
        c.fill(c.rect(x + 5, y + 1, x + 12, y + 1), 'wood', 2)
        c.dot(x + 5, y + 2, 'wood', 0)
    c.shade(c.poly([(204, S + 8), (232, S + 8), (244, S + 11), (212, S + 11)]), -1, ['gravel', 'grass'])


def pool(c, xx, yy):
    """where the porch light will fall, once it's on"""
    q = ((xx - AX + 2) / 27.) ** 2 + ((yy - S - 10) / 8.5) ** 2
    g = c.mat == c.m('gravel')
    m = g & (q < 1 + .1 * np.sin(xx * .8)) & (c.lev < 4)
    c.lev[m] = np.clip(c.lev[m] - 1, 0, 2)
    c.mat[m] = c.m('pool')


def spruce(c, R):
    """the big one at the corner of the drive, sun on the ends of its boughs"""
    x, base, h, half = 246, 188, 164, 31
    keep = c.mat.copy(), c.lev.copy()
    px.conifer(c, R, 'pine', x, base, h, half, sun=-1, lo=0, hi=4, lift=-1)
    # boughs that come toward us, over the seam down the middle
    for t in range(15):
        f = t / 14.
        y = base - 10 - f * (h - 26)
        L = half * (1 - f) ** .8
        for ox, o in ((-.3, 1), (.02, 0), (.3, -1)):
            s = R.choice([['..23...', '.2332..', '233221.', '1221110', '.10.0..'], ['..32..', '.3322.', '322111', '1110.0', '.0....'], ['.32.', '3221', '1110', '.0..']])
            if L < 9:
                s = ['.3.', '221', '110']
            c.stamp(s, int(x + ox * L + R.uniform(-2, 2) - 3), int(y + R.uniform(-3, 3)), 'pine', o - 1, 0, 3)
    # the side in shade: tiers of boughs hang there too, a cool edge along the top of each
    c.fill(c.poly([(x, base - h + 26), (x, base), (x + 12, base - 6), (x + 12, base - 78)]) & (c.mat == 0), 'pine', 0)
    for t in range(24):
        f = t / 23.
        y = base - 9 - f * (h - 24)
        L = half * (1 - f) ** .8 * R.uniform(.8, 1.05)
        for i in range(-3, int(L)):
            q = max(0, i / max(1., L))
            yb = y + q ** 1.3 * L * .45 + R.choice([0, 0, 0, 1])
            if (i * 7 + t * 5) % 9 < 7:
                c.dot(x + i, yb, 'pine', 2 if q > .25 and (i + t) % 5 < 2 or i < 1 else 1)
                if (i + t * 3) % 4 < 3:
                    c.dot(x + i, yb + 1, 'pine', 1)
    yy, xx = np.mgrid[0:H, 0:W]
    low = yy > 192 - np.abs(xx - 244) * .10 + 1.5 * np.sin(xx * 1.1)
    c.mat[low], c.lev[low] = keep[0][low], keep[1][low]
    c.shade(low & (np.hypot((xx - 250) / 44., (yy - 189) / 9.) + .05 * np.sin(xx * .9) < 1), -1, ['gravel', 'grass', 'chalk'])
    for a in range(214, 256, 4):
        c.stamp(R.choice(TUFT), a, 190 - (a - 236) ** 2 // 200 + R.randrange(-1, 2), 'grass', 0, 0, 3)


def stand(c, R):
    """the bush behind the house in the middle of May: dozens of thin bare maples, light down their
    left sides, the first leaves just out. All of it a breath darker than the sky, no more"""
    for x, y0, l in ((88, 96, 1), (95, 88, -2), (104, 98, 1), (112, 74, 2), (121, 92, -1), (129, 84, 1), (137, 76, -2), (145, 94, 1), (154, 86, 2), (163, 92, -1), (199, 90, 2), (206, 82, -2), (216, 90, 1), (225, 84, -1), (233, 80, 1)):
        pole(c, x, y0, S - 40, 1, 1, l, 'haze', (1, 1))
    for x, y0, w, l, d in ((84, 92, 1, 3, 1), (91, 66, 1, -4, 0), (100, 84, 1, 2, 1), (107, 58, 2, 4, 0), (117, 78, 1, -3, 1), (125, 62, 1, 3, 0), (133, 90, 1, -2, 1), (140, 54, 2, -5, 0),
                           (150, 74, 1, 3, 1), (158, 64, 1, -2, 0), (167, 82, 1, 2, 1), (203, 78, 1, 3, 1), (210, 60, 2, -3, 0), (221, 70, 1, 4, 1), (229, 56, 1, -3, 0)):
        n = S - 40 - y0
        f = []
        t = .06
        s_ = 1 if x % 2 else -1
        while t < .5:
            f.append((t, s_, int(R.randrange(8, 14) * (1.1 - t))))
            s_ = -s_
            t += R.uniform(.07, .13)
        pole(c, x, y0, S - 40, 1, w, l, 'haze', (2 - d, 1 - d if w > 1 else 2 - d), f)
        for t, s_, ln in f:                          # leaves at the ends of things
            bx, by = x + l * (1 - t) ** 1.6 + s_ * ln * .55, y0 + n * t - ln
            for _ in range(2):
                c.stamp(R.choice(LEAF_S), int(bx + R.uniform(-4, 2)), int(by + R.uniform(-3, 2)), 'bud', -1 - d + (t < .2), 0, 3)
        c.stamp(R.choice(LEAF_S), x + l - 2, y0 - 2, 'bud', -d, 0, 3)


def woods(c, R, xx, yy):
    """left of the house: cedars and young maples either side of the lane, the sun coming straight through them"""
    # the hedge row at the back
    for x, b, h, hw, l in ((30, S - 6, 66, 12, 0), (40, S - 8, 48, 9, 0), (76, S - 6, 40, 9, 0), (69, S - 8, 26, 7, 0)):
        px.conifer(c, R, 'pine', x, b, h, hw, sun=1 if x < SUN[0] else -1, lo=0, hi=4, lift=l)
    for x, y, rx, ry, b in ((24, 118, 15, 12, 1), (30, 136, 13, 10, 1), (22, 150, 15, 11, 0), (36, 152, 11, 9, 1), (28, 166, 13, 8, 0), (44, 163, 9, 7, 1),
                            (78, 150, 9, 9, 1), (73, 162, 8, 7, 1), (80, 167, 9, 7, 1)):
        px.leaves(c, R, 'bush', [(x, y, rx, ry)], sun=((SUN[0] - x) / 34., -.55), base=b, span=3, gap=4.2, lo=0, hi=5)


def suv(c, x, y):
    """somebody's, from behind, nose to the sun"""
    rows = [
        '......cCCCCCCCCCCc......',
        '....c33333333333333c....',
        '...c2GGGGGGGGGGGGGG2c...',
        '...2gGHHGGGGGHHGGGGg2...',
        '..12ggHHgggggHHggggg21..',
        '..12ggggggggggggggggg1..',
        '.1222222222222222222221.',
        '.1rr222222222222222rr21.',
        '.1rR222211111122222Rr11.',
        '.1rr222212222122222rr11.',
        '.1112222222222222222111.',
        '.1111111111111111111111.',
        '.0000000000000000000000.',
        '.0000.............0000..',
        '.0000.............0000..']
    k = {'0': ('car', 0), '1': ('car', 1), '2': ('car', 2), '3': ('car', 3), 'C': ('car', 4), 'c': ('car', 3), 'g': ('cglass', 0), 'G': ('cglass', 1), 'H': ('cglass', 2), 'r': ('tail', 0), 'R': ('tail', 1)}
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            if ch != '.':
                c.dot(x + i, y + j, *k[ch])


def ground(c, R, xx, yy):
    """the drive: in from between the trees, and out all round us. Low sun rakes it, so every shadow is long"""
    x = np.arange(W)
    edge = np.round(S + 6 + 1.5 * np.sin(x * .09) + 1.1 * np.sin(x * .27 + 1)).astype(int)
    c.fill(yy >= S, 'grass', 2)
    c.fill((yy >= S - 7 + 1.2 * np.sin(xx * .3)) & (xx < 78), 'grass', 3)
    lane = c.poly([(54, S - 13), (62, S - 13), (88, S + 8), (22, S + 8)])
    c.fill(lane, 'gravel', 4)
    g = yy >= edge[None]
    c.fill(g, 'gravel', 3)
    g = g | lane
    # the sun lies along the back of it, in the gap; shade comes up toward us
    d = np.abs(xx - 62) / 60.
    c.fill(g & (yy < 189 - d * 5 + 1.4 * np.sin(xx * .1)), 'gravel', 4)
    c.fill(g & (yy < 185 - d * 9 + 1.2 * np.sin(xx * .16 + 2)), 'gravel', 5)
    c.fill(yy > 213 + 1.5 * np.sin(xx * .06 + 1), 'gravel', 2)

    for y in range(S - 6, S + 5):                   # two ruts, and what grows between them
        t = (y - S + 13) / 21.
        for k, u in ((-.42, 0), (.40, 0)):
            a = 58 + (k * 33 - 2) * t
            c.fill(c.rect(round(a - 2 * t), y, round(a + 2 * t), y) & g, 'gravel', 3 if y < S + 2 else 4)
    for x_, y_ in ((56, S - 1), (52, S + 3), (59, S + 4), (55, S + 7), (62, S + 8), (49, S + 8)):
        c.stamp(R.choice(TUFT[1:]), x_, y_ - 3, 'grass', 1, 1, 5)

    def dash(n, y0, spread_, lev, x0=0, x1=W, ln=(4, 24, 9)):
        for _ in range(n):
            a, y = R.randrange(x0 - 6, x1), y0 + R.randrange(-spread_, spread_ + 1)
            c.fill(c.rect(a, y, a + int(R.triangular(*ln)), y) & g, 'gravel', lev)
    dash(22, 189, 2, 3)
    dash(16, 192, 3, 4, 0, 150)
    dash(20, 212, 2, 2)
    dash(12, 215, 2, 3)
    dash(8, 220, 2, 1)
    # long shadows, down and away to the right: the trunks', the house's, the chairs'
    for x0, w0, x1, w1 in ((-20, 20, 12, 46), (22, 5, 74, 12), (44, 3, 100, 8), (80, 3, 150, 9)):
        m = c.poly([(x0, S + 4), (x0 + w0, S + 4), (x1 + w1, H), (x1, H)])
        c.shade(m & g, -1, ['gravel'])
    c.shade(c.poly([(76, S), (118, S), (190, S + 9), (250, S + 11), (256, S + 14), (180, S + 14), (110, S + 8)]) & (xx > 76), -1, ['grass', 'gravel'])
    # stones: a lit cap, a dark foot, in little families
    for x_, y_ in px.spread(R, lambda a, b: not (198 < b < 211), (3, S + 9, 252, 222), 13, 700):
        if not g[min(H - 1, int(y_)), min(W - 1, int(x_))]:
            continue
        st = R.choice([['.43.', '4321', '.10.'], ['.43', '421', '.1.']]) if y_ > 211 and R.random() < .5 else R.choice([['43', '11'], ['4.', '11'], ['432', '.11']])
        c.stamp(st, int(x_), int(y_), 'gravel', 0 if y_ > 211 else 1, 0, 5)
    # grass along the verge
    a = -3
    while a < W:
        t = R.choice(TUFT)
        sun = 1 - min(1, abs(a - 62) / 90.)
        if not (30 < a < 80):
            c.stamp(t, a, edge[max(0, min(W - 1, a))] - len(t) + R.choice([1, 2, 2, 3]), 'grass', round(sun * 1.4), 0, 5, R.random() < .5)
        a += R.choice([3, 4, 5, 7])
    # the lines, sprayed on by somebody who'd had a couple
    for y0, x0, x1 in ((194, 14, 121), (194, 137, 242), (219, 6, 123), (220, 141, 250)):
        for a in range(x0, x1):
            yl = y0 + round(1.2 * math.sin(a / 17.))
            if (a * 7 // 5) % 29 > 1:
                c.dot(a, yl, 'chalk', 1)
                if y0 > 200:
                    c.dot(a, yl + 1, 'chalk', 1 if (a // 3) % 7 else 0)
    for a, ln in ((13, -8), (243, 8)):
        for y in range(194, 221):
            xl = a + ln * (y - 194) / 26.
            c.dot(xl, y, 'chalk', 1)
            c.dot(xl + 1, y, 'chalk', 1 if y % 9 else 0)
    return edge, g


def bough_at(x):
    """-> middle and half thickness of the limb Ann sits on, at column x"""
    t = (x - 10) / 46.
    return 119.5 - 7 * t + 1.6 * math.sin(t * 7.5), 4.4 - 2.4 * t


def old_maple(c, R):
    """the big tree by the drive: a leaning old trunk in long plates, the sun just catching its edge,
    and the bough somebody always ends up on"""
    lo = -7
    right = lambda y: 18 - 2.2 * math.sin(y * .02) + max(0, y - 158) ** 1.5 / 13. + max(0, 64 - y) * .12
    foot = lambda x: S + 11 + 1.6 * math.sin(x * .9) - (x > 20) * (x - 20) * .4
    m = np.zeros((H, W), bool)
    for y in range(0, S + 14):
        b = right(y)
        for x in range(0, int(b) + 1):
            if y > foot(x):
                continue
            m[y, x] = True
            u = (x - lo) / (b - lo)
            c.dot(x, y, 'bark', 0 if u < .42 else 1 if u < .78 else 2)
    # plates: long, leaning a touch, each lit down its sunny edge, a dark crack behind it
    for col in range(6):
        y = -R.randrange(0, 20)
        while y < S + 8:
            ln = R.randrange(13, 30)
            for j in range(ln):
                yj = y + j
                w = right(yj) - lo
                x = int(lo + (col + .7) * w / 6.2 + 1.3 * math.sin((yj + col * 37) * .06))
                base = (1, 1, 1, 1, 2, 3)[col]
                for k in (-1, 0, 1):
                    if 0 <= yj < H and 0 <= x + k < W and m[yj, x + k] and (k < 1 or 0 < j < ln - 2):
                        c.dot(x + k, yj, 'bark', max(0, base - 2 + (col > 3)) if k < 0 else base + (k == 1 and j > 1))
            y += ln + R.randrange(1, 4)
    for y in range(34, S + 9):                     # the rim: broken where the bark is
        x = int(right(y))
        if not m[y, min(W - 1, x)]:
            continue
        q = (y // 3 * 7 + y // 11) % 9
        c.dot(x, y, 'bark', 5 if q > 4 and y > 64 else 4)
        if q > 2 and y > 56:
            c.dot(x - 1, y, 'bark', 4 if q > 5 else 3)
    # the bough
    for x in range(10, 57):
        md, h = bough_at(x)
        if x < 25:
            h += (25 - x) ** 1.4 / 14.
        y0, y1 = round(md - h), round(md + h)
        for y in range(y0, y1 + 1):
            u = (y - y0) / max(1, y1 - y0)
            lev = 1 if u < .5 else 2 if u < .8 else 3
            if x < 22:
                lev = min(lev, 1 if u < .6 else 2)
            c.dot(x, y, 'bark', lev)
        if x > 20:
            c.dot(x, y1, 'bark', 5 if (x // 4 * 7) % 5 else 4)      # the sun is lower than it is
        c.dot(x, y0, 'bark', 0)
    for x, n in ((23, 7), (31, 9), (42, 6)):
        for k in range(n):
            md, h = bough_at(x + k)
            c.dot(x + k, round(md + (x % 3 - 1) * h * .4), 'bark', 0)
    for x0, y0, x1, y1 in ((56, 112, 62, 108), (50, 113, 57, 117), (60, 109, 63, 111)):
        c.fill(c.line(x0, y0, x1, y1), 'bark', 0)
    px.leaves(c, R, 'bush', [(57, 107, 6, 4)], sun=(.5, .75), base=1, span=3, gap=4.0, lo=0, hi=4)
    px.leaves(c, R, 'bush', [(64, 107, 6, 4)], sun=(.4, .8), base=1, span=3, gap=4.0, lo=0, hi=5)
    px.leaves(c, R, 'bush', [(56, 118, 5, 3)], sun=(.4, .8), base=1, span=3, gap=3.6, lo=0, hi=4)
    for t, x in ((TUFT[1], -1), (TUFT[0], 4), (TUFT[2], 11), (TUFT[1], 16), (TUFT[0], 22), (TUFT[3], 29)):
        c.stamp(t, x, int(foot(max(0, x))) - 3, 'grass', 0 if x < 14 else 1, 0, 5)


def canopy(c, R):
    """its leaves come in over the corner: dark up where the score is, gold at the tips"""
    xx, yy = np.meshgrid(np.arange(W), np.arange(H))
    c.fill((yy < 30 - xx * .42 + 3 * np.sin(xx * .3)) & (xx < 74), 'bush', 0)
    for x, y, rx, ry, b, hi in ((4, 6, 14, 9, 0, 1), (24, 4, 14, 8, 0, 1), (44, 3, 13, 6, 0, 1), (62, 2, 10, 5, 0, 2), (6, 20, 14, 9, 0, 1), (22, 18, 13, 8, 0, 2), (39, 13, 11, 7, 1, 2),
                                (55, 10, 10, 5, 1, 3), (70, 5, 8, 4, 1, 3), (4, 34, 13, 8, 0, 2), (17, 31, 11, 7, 1, 3), (30, 25, 10, 6, 1, 4), (43, 20, 8, 5, 1, 4), (57, 15, 7, 4, 2, 4),
                                (3, 47, 10, 7, 1, 3), (13, 43, 9, 5, 2, 4), (24, 36, 8, 5, 2, 5), (36, 29, 6, 4, 2, 5)):
        px.leaves(c, R, 'bush', [(x, y, rx, ry)], sun=(.55, .75), base=b, span=3, gap=4.4, lo=0, hi=hi)


def draw():
    c = px.Canvas(W, H, T0)
    R = random.Random(11)
    yy, xx = np.mgrid[0:H, 0:W]
    clouds(c, R)
    far_bush(c, R)
    stand(c, R)
    ground(c, R, xx, yy)
    woods(c, R, xx, yy)
    suv(c, 48, S - 20)
    house(c, R)
    pool(c, xx, yy)
    logs(c, R)
    spruce(c, R)
    old_maple(c, R)
    canopy(c, R)
    return c



INK = (24, 16, 24, 255)
SEAT_Y = 187
DOG_X = 102
ANN_X, ANN_Y = 33, 128                          # Ann has the best seat: up on the cedar's bough, nobody plays in front of her
HAT_X, FLAM_X = 151, 33                         # Len's just past the net, where the birdies go by
ANN = figure.pal(skin='#b87850', skin_sh='#844838', hair='#7850b0', accent='#a080d8', top='#e87860', top_sh='#8c2444', pants='#e8b048', pants_sh='#a86838')
LEN = figure.pal(skin='#f0b088', skin_sh='#c07058', hair='#d8d0c8', top='#309cb4', top_sh='#1c5c78', accent='#f8d868', pants='#a08868', pants_sh='#684c50')
ANN[13] = LEN[13] = hexrgb('#b07828')
LEN[15] = hexrgb('#988c98')


def back(c, t=.16, haze='#a88090'):
    """a plane further off: the light between us and it lifts the darks, softens the rest"""
    return tuple(int(round(a + (b - a) * t)) for a, b in zip(hexrgb(c) if isinstance(c, str) else c, hexrgb(haze)))


LEN = [LEN[0]] + [back(c) for c in LEN[1:]]
LEN[1] = hexrgb('#50404c')                      # his outline's no darker than the wood behind him
A_HEAD = """
..haah........
..hhhah.......
...hhhhaaah...
..hhhhhhhaah..
.hhhhhhhhhhah.
.hhhhhhhhhhss.
hhhhhdsssssss.
hhhddkkkkkkkk.
.hhdskkkskkkk.
..ddsskksskks.
..ddssssssssss
..ddsswwwwwss.
...ddsswwwss..
....ddsssss...
"""
A_UP = """
...ah.........
..haah..haas..
..hhhhhhhhsss.
...hhhhhhhkksk
..hhhhhhhdkkkk
.hhhhhhhdsskks
hhhhhhhdssssss
hhhhhhddssswws
.hhhhhddsswws.
..hhhdddssss..
...hhddddss...
"""
L_HEAD = """
...sssssss....
..sssssssssl..
.dssssssssll..
.dsskksskkss..
hdssssssssss..
hhdsswksswks..
hhdsswksswksl.
.hdssssssssll.
.hhhhhssssshh.
.ghhhhhhhhhhh.
.ghhhhkkkkhhh.
..gghhhhhhhh..
...gghhhhhh...
....ggghhh....
"""
L_YAY = """
...sssssss....
..sssssssssl..
.dsskksskkll..
.dssssssssss..
hdssssssssss..
hhdsskssskss..
hhdskskskskss.
.hdssssssssll.
.hhhhssssshhh.
.ghhkkkkkkhhh.
.ghhkwwwwkhhh.
..ghhkkkkhhh..
...gghhhhhh...
....ggghhh....
"""
L_UP = """
...ssssssss...
..sssssssssss.
.dssssssskkss.
.dsskksssssss.
hdssssssswkss.
hhdsswksswwsss
hhdsswwsssssss
hhhdsssssssss.
.hhhhhsssshhh.
.gghhhhhhhhhhh
..gghhhhkkkhh.
..ggghhhhhhhh.
...ggghhhhhh..
....gggghh....
"""
STRAW = """
......yyyyy.......
.....yyyyyyy......
....yyyyyyyyy.....
....gyyyyyyyy.....
....tttttttttt....
..gyyyyyyyyyyyyyy.
gggyyyyyyyyyyyyyyy
.gggggggggggggyy..
"""


STRAW_UP = """
........yyyyyy....
......yyyyyyyyy...
.....yyyyyyyyyyyy.
.....yyyyyyyttttyy
....gyyyyttttyyyyy
..ggytttttyyyyyyy.
.gggyyyyyyyyg.....
ggyyyyyggg........
.ggggg............
"""
# whoever's man won it: an arm straight up, and a proper glass of beer (o its grey). It starts inside the
# shoulder, with no line between, and goes behind the head
CHEER = """
...kkkkk........
..kwwwwwk.......
.kwwwwwowk......
.kwwowwwwokk....
..kygyygok.k....
..kygyygok.k....
..kygyygok.k....
..kdsyygssk.....
..kdssssssk.....
..kddssssk......
...kddssk.......
...kddssk.......
...kddssk.......
...kddssk.......
...kddsssk......
...kddsssk......
...kdddssk......
...kdddsssk.....
....kdddsssk....
....kkdddssss...
.....kTTddttt...
.....kTTTttttt..
......kTTTtttt..
.......kTTTtttt.
........kTTTttt.
.........kTTTtt.
..........kTTTt.
"""
CHEER_AT = -17, -19                             # its corner, from the spot the head's on


def stamp(txt, g=13):
    rows = txt.strip('\n').split('\n')
    w = max(map(len, rows))
    k = dict(KEY, g=g, l=2, o=14)
    return np.array([[k[c] if c != '.' else 0 for c in r.ljust(w, '.')] for r in rows], np.uint8)


def sitter(who, far=False, arm=True):
    """the body of somebody sitting down, in the players' own style but smaller,
    everything a step quieter -> index image, head spot (far: just the leg that's
    on the other side of the bough; arm: with the one that's holding his drink)"""
    f = Toon(.92)
    K, n = f.k, f.n
    hx, hy = n / 2 - 1.2 * K, n - (9.4 if who == 'l' else 19) * K
    lean = -20
    sl, cl = math.sin(math.radians(lean)), math.cos(math.radians(lean))
    cx, cy = hx + sl * 11.4 * K, hy - cl * 11.4 * K
    PANT, FARP, TOP = (9, 9, 8, 8), (9, 9, 9, 9), (6, 6, 5, 5)
    wd = 0 if who == 'a' else 1.6
    f.limb(cx, cy, -lean, 10.4, 7.6 + wd, 6.8 + wd, TOP)
    if who == 'l':
        f.ball(hx + 1.6 * K, hy - 3.6 * K, 5.0, 4.6, TOP)
        for x, y in ((-3.6, -8.8), (0, -6.4), (-1.4, -2.6), (3.6, -4.0), (-.4, -10.4)):     # a shirt with opinions
            f.a[(np.hypot(f.xx - hx - x * K, f.yy - hy - y * K) < .95 * K) & np.isin(f.a, (5, 6))] = 7
    # legs out over the front of the seat, crossed at the ankle; or dangling
    legs = ((76, 20, FARP, (3, 3, 3, 3)), (84, 30, PANT, (3, 3, 2, 2)))
    if who == 'a':
        legs = ((82, 24, FARP, (3, 3, 3, 3)), (70, 4, PANT, (3, 3, 2, 2)))
    if far:
        f.a[:] = 0
        legs = legs[:1]
    for i, (up, lo, ramp, sk) in enumerate(legs):
        if who == 'a' and not far and i == 0:
            continue
        kx, ky = f.limb(hx + (1 + i) * K, hy, up, 9.2, 5.4, 4.6, ramp)
        fx, fy = f.limb(kx, ky, lo, 6.6 if who == 'l' else 9.4, 3.7, 2.8, sk)
        f.limb(fx, fy, 104, 2.6, 2.9, 2.5, (11, 11, 11, 15) if who == 'a' else (13, 13, 13, 7))
    if far:
        return f.cell(), None
    f.limb(cx, cy, 180 - lean * .3, 3.4, 3.8, 3.8, (3, 3, 3, 3))
    if arm:
        ex, ey = f.limb(cx + .6 * K, cy + 1.6 * K, 30, 5.6, 4.2, 3.6, TOP)
        x, y = f.limb(ex, ey, 92, 5.6, 3.3, 2.7, (3, 3, 2, 2))
        f.k *= .74
        mug(f, x + 1.0 * K, y - .6 * K)
        f.k = K
        f.ball(x + .4 * K, y + .4 * K, 1.8, 1.7, (3, 3, 2, 2))
    return f.cell(), (round(cx / SS - CELL / 2 + 1.5), round(cy / SS - CELL - 7))


def cheer():
    """the arm with the drink in it: up, and a bit further up"""
    up = stamp(CHEER)
    up = np.pad(up, ((0, 32 - len(up)), (0, 0)))
    return np.concatenate([np.zeros((2, 16), np.uint8), up[:11], up[13:]]), up


PROP = {
    'red': ['#500c28', '#901830', '#d02c38', '#f05848', '#f8a078'],
    'teal': ['#083848', '#106070', '#189898', '#48c8b8', '#a0f0d0'],
}
SHADOW = T0['gravel'][1]                        # what a shadow is on this gravel


class Paste:
    """RGBA in 1x pixels"""

    def __init__(self):
        self.im = Image.new('RGBA', (256, 224), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def rows(self, rows, x, y, cols, flip=False):
        for j, r in enumerate(rows):
            for i, c in enumerate(r[::-1] if flip else r):
                if c not in '. ':
                    self.im.putpixel((x + i, y + j), hexrgb(cols[c]) + (255,))

    def shadow(self, x0, y0, x1, y1):
        self.d.ellipse([x0, y0, x1, y1], fill=hexrgb(SHADOW) + (255,))


def flamingo():
    """plastic, one foot in the gravel, sees everything (drawn facing right)"""
    f = Toon(1.0)
    K, n = f.k, f.n
    x, y = n / 2, n - 17 * K
    PINK = (3, 3, 2, 8)
    f.stroke([(x - 1 * K, y), (x - 1.6 * K, n)], 14, 1.1)
    f.stroke([(x + 3 * K, y), (x + 3.4 * K, n)], 15, 1.1)
    f.limb(x - 3 * K, y + .4 * K, -104, 8.5, 6.5, 1.6, (9, 9, 3, 3))            # tail
    f.ball(x, y - .6 * K, 8.4, 5.6, PINK, tilt=-10)
    f.ball(x - 1.8 * K, y - .4 * K, 5.6, 3.4, (9, 9, 3, 2), tilt=-14)           # wing
    px_, py_ = x + 6.0 * K, y - 2.6 * K
    for ang, ln in ((128, 4.0), (164, 5.2), (196, 5.0), (184, 4.6), (150, 3.6), (112, 2.6)):    # the neck, an S
        px_, py_ = f.limb(px_, py_, ang, ln, 3.4, 3.1, PINK)
    f.ball(px_ + .6 * K, py_ + .2 * K, 3.1, 2.7, PINK)
    f.limb(px_ + 2.8 * K, py_ + .8 * K, 62, 2.4, 2.6, 2.2, (10, 10, 10, 10))
    f.limb(px_ + 5.0 * K, py_ + 2.2 * K, 12, 2.6, 2.4, 1.0, (1, 1, 1, 1))
    f.a[np.hypot(f.xx - px_ - 1.2 * K, f.yy - py_ + .2 * K) < .62 * K] = 1
    return f.cell()


FLAM = figure.pal(skin='#f07098', skin_sh='#b83878')
FLAM[8], FLAM[9], FLAM[14], FLAM[15], FLAM[10] = '#fcc0a8', '#702060', '#a8a0b0', '#686080', '#f8f0d8'
FLAG = [('#f05848', '#b02838'), ('#f8d050', '#c08030'), ('#50b8d8', '#2c6c98'), ('#f080a8', '#b04080'), ('#78c858', '#388050')]


DOG = """
..........sssl....
.........dsssll...
.........dtttta...
........ddsswww...
.......ddssswww...
......dddsssswww..
.....dddsssssww...
....dddssssssww...
...dddsssddsssw...
...ddsssssddsss...
..dddsssssddsss...
..dddssssssddss...
.sdddddsssssdss...
ssd.dddddssdddss..
sd..ddddwww.ddwww.
"""
D_HEAD = """
...dd...........
..dddsss........
.dddsssssl......
.dddssssssl.....
DDddsswkssss....
DDddsskksssssff.
DDddssssssffffff
.DD.dsssssffffk.
....ddssswwwff..
....dddsskkk....
.....ddsstt.....
.....dddss......
"""
D_UP = """
........ff......
.......ffff.....
..dd..sffffk....
.dddsssssfff....
.dddsswksssff...
DDddsskkssss....
DDddsssssswk....
DDddssssswkt....
.DDdsssssktt....
..DDdssssw......
...ddsssw.......
....ddss........
"""
TABLE = ['3333333333333333333333333333333333333333', '3222222222222222222222222222222222222222', '0000111111111111111111111111111111111111',
         '.....0220........................0220...', '....0220..........................0220..', '....0220..........................0220..',
         '...0220............................0220.', '333333333......................333333333', '222222222......................222222222',
         '..0220..............................0220', '.0220...............................0220', '.0220................................022', '0220.................................022', '0110.................................011']
UMP = len(TABLE)
CASE = """
..yyy.yyy.yyy..
..www.www.www..
.kkkkkkkkkkkkk.
.CCCCCCCCCCCCc.
.CrrrrrrrrrrCc.
.CrwwrwrrwwrCc.
.CrrrrrrrrrrCc.
.CCCCCCCCCCCcc.
.cccccccccccck.
"""
CASEC = dict(k='#4c2c44', y='#e8c050', w='#ecd0d0', C='#d8a068', c='#a06850', r='#c03040')
ROPE = lambda x: 31 + 13 * (1 - ((x - 134) / 114.) ** 2)
DOG_HX, DOG_HY = DOG_X - 1, SEAT_Y - 38
BULB, BULBS = ('#b8a4c0', '#705880'), range(29, 244, 15)


def props(arm=True):
    """BG1: bunting, chairs and who's in them (arm: with their drinks in their laps), flamingo, net"""
    from scene import CHAIR_SIDE
    q = Paste()
    # shadows first: long and low, away from the sun
    for x, w in ((HAT_X, 17), (DOG_X, 15), (FLAM_X, 11)):
        s = 1 if x > SUN[0] else -1
        q.d.ellipse([x - w + 5 * s, SEAT_Y - 2, x + w + 5 * s, SEAT_Y + 2], fill=hexrgb(SHADOW) + (255,))
        q.d.polygon([(x + s * w, SEAT_Y - 1), (x + s * (w + 13), SEAT_Y + 1), (x + s * w, SEAT_Y + 2)], fill=hexrgb(SHADOW) + (255,))
    leg = np.array(rgba(figure._pimg(sitter('a', True)[0]), ANN))
    for x in range(CELL):                       # one leg either side of the bough
        m, h = bough_at(ANN_X - CELL // 2 + x)
        for y in range(CELL):
            if y + ANN_Y - CELL <= m + h + 1:
                leg[y, x] = 0
    for im in (Image.fromarray(leg), rgba(figure._pimg(sitter('a', arm=arm)[0]), ANN)):
        q.im.alpha_composite(im, (0, ANN_Y - CELL), (CELL // 2 - ANN_X, 0))
    # Len, who has opinions, and an umpire's chair: his own, up on the picnic table
    LS = SEAT_Y - UMP
    wd = {str(i): '#%02x%02x%02x' % back(c) for i, c in enumerate(('#4c2c44', '#844838', '#b87830', '#ecb880'))}
    tx = HAT_X - 17
    q.rows(TABLE, tx, LS, wd)
    cols = {str(i): '#%02x%02x%02x' % back(c) for i, c in enumerate(PROP['red'])}
    cx = HAT_X - 7
    q.rows(CHAIR_SIDE, cx, LS - 20, cols, True)
    im = rgba(figure._pimg(sitter('l', arm=arm)[0]), LEN).transpose(Image.FLIP_LEFT_RIGHT)
    q.im.alpha_composite(im, (HAT_X - CELL // 2, LS - 2 - CELL))
    arm_ = ['.' * 20] * 9 + CHAIR_SIDE[9:11] + ['.' * 14 + r[14:] for r in CHAIR_SIDE[11:]]
    q.rows([r[:3].replace('4', '.').replace('3', '.') + r[3:] for r in arm_], cx, LS - 20, cols, True)
    q.rows(CASE.strip('\n').split('\n'), HAT_X + 15, LS - 9, {k: '#%02x%02x%02x' % back(c) for k, c in CASEC.items()})
    # the dog has the other chair. Nobody's going to ask
    cols = {str(i): '#%02x%02x%02x' % back(c) for i, c in enumerate(PROP['teal'])}
    cx = DOG_X - 13
    q.rows(CHAIR_SIDE, cx, SEAT_Y - 20, cols)
    q.im.alpha_composite(rgba(figure._pimg(ink(np.pad(stamp(DOG), 1))), ANN), (DOG_X - 12, SEAT_Y - 28))
    q.rows([r[:3].replace('4', '.').replace('3', '.') + r[3:] for r in arm_], cx, SEAT_Y - 20, cols)
    fl = rgba(figure._pimg(flamingo()), FLAM)
    q.im.alpha_composite(fl, (0, SEAT_Y + 1 - CELL), (CELL // 2 - FLAM_X, 0))
    # bunting from the maple to the spruce: each flag has a lit half and a shaded one
    x0, x1 = 21, 247
    for i, x in enumerate(range(x0, x1 - 8, 15)):
        lit, sh = FLAG[(i * 2) % 5]
        ln = 9 + (i * 5 % 3)
        sway = (i * 7 % 3) - 1
        for k in range(ln):
            w = 10 * (1 - k / ln)
            xm = x + sway * (k / ln) ** 2 * 1.6
            y = ROPE(x) + 1 + k
            for xx in range(round(xm - w / 2), round(xm + w / 2) + 1):
                q.im.putpixel((max(0, min(255, xx)), round(y)), hexrgb(lit if xx < xm + 1 - k * .15 else sh) + (255,))
    for x in range(x0 - 4, x1 + 1):
        q.im.putpixel((x, round(ROPE(x))), hexrgb('#f8f0d8' if (x // 3) % 5 else '#a8a0b0') + (255,))
    for x in BULBS:                             # and a light between every two of them, for later
        y = round(ROPE(x))
        q.rows(['.k.', '.k.', 'bbB', 'bbB', '.B.'], x - 1, y, dict(k='#383850', b=BULB[0], B=BULB[1]))
    a = np.array(q.im)                          # the outline, plum rather than black: they're further off
    m = a[..., 3] > 0
    top = np.zeros_like(m)
    top[:66] = m[:66]
    n = np.zeros_like(m)
    n[1:] |= top[:-1]
    n[:, 1:] |= top[:, :-1]
    n[:, :-1] |= top[:, 1:]
    a[n & ~m] = hexrgb('#241c48') + (255,)
    ink_ = (a[..., :3] == hexrgb('#181018')).all(-1) & m
    a[ink_] = hexrgb('#241428') + (255,)
    q.im = Image.fromarray(a)
    net(q.im)
    return few(q.im)


# everything on this layer comes off one table of ramps: two palettes can hold it
MASTER = ['#241428', '#383850', '#686880', '#a8a0b0', '#f8f0d8', SHADOW,               # ink to white; gravel shade
          '#8c1c38', '#d83840', '#f08068', '#882c68', '#b83878', '#f07098', '#f8a8b0',      # red, pink
          '#1c5c78', '#309cb4', '#80dcd0', '#206850', '#58b858', '#f0c048', '#b87830',      # blue, green, ochre
          '#844838', '#c07850', '#f0b088', '#241c48', *BULB]                      # skins; sky-side ink; bulbs


def few(im):
    a = np.array(im)
    m = a[..., 3] > 0
    W, M = np.array([.6, .8, .45]), np.array([hexrgb(c) for c in MASTER], float)
    px_ = a[m][:, :3].astype(float)
    a[m, :3] = M[((px_[:, None] * W - M[None] * W) ** 2).sum(-1).argmin(1)].astype(np.uint8)
    return Image.fromarray(a)


def dusk(c, day, k=1.):
    """a painted thing's colour at the title picture's hour (1), and once the sun's gone (2)"""
    c = np.array(hexrgb(c) if isinstance(c, str) else c, float)
    if day == 0:
        return tuple(int(v) for v in c)
    mul, add = ((.94, .76, .82), (0, 0, 6)) if day == 1 else ((.52, .44, .62), (4, 4, 16))
    return tuple(int(v) for v in np.clip(c * (1 - k + k * np.array(mul)) + k * np.array(add), 0, 248))


NETC = ['#241428', '#383850', '#686880', '#a8a0b0', '#f8f0d8']                       # ink, and the net's own greys


def net(im, push=0.):
    """seen a little from the front: far post, near post, a white tape between.
    push: how many px the middle of it is bellied out to the right"""
    d = ImageDraw.Draw(im)
    fx, fy, nx, ny = NET_X - 9, 185, NET_X + 10, 221
    k, *s = [hexrgb(c) + (255,) for c in NETC]
    px_ = im.load()
    for x0, y0, y1, w in ((fx - 1, fy - 47, fy, 2), (nx - 1, ny - 53, ny, 3)):
        if w == 3:
            d.ellipse([x0 - 5, y1 - 2, x0 + 7, y1 + 1], fill=hexrgb('#54384c') + (255,))
        d.rectangle([x0 - 1, y0 - 1, x0 + w, y1], fill=k)
        for i in range(w):
            d.line([x0 + i, y0, x0 + i, y1], fill=s[(0, 1)[i] if w == 2 else (1, 2, 3)[i]])
    # the cloth, looked up backwards: which bit of it ends up at this pixel
    us = np.arange(fx + 1, nx - 1, .125)
    t = (us - fx) / (nx - fx)
    top, bot = fy - 46 + (ny - 52 - fy + 46) * t, fy - 17 + (ny - 21 - fy + 17) * t
    for yy in range(fy - 47, ny - 18):
        v = (yy - top - 6) / (bot - top - 6)          # (the tape's taut: it gives, but all in one piece)
        at = us + push * np.sin(math.pi * np.clip(t, 0, 1)) * (.35 + .65 * np.sin(math.pi * np.clip(v, 0, 1)))
        for x in range(fx + 1, nx - 1) if not push else range(fx - 6, nx + 6):
            i = int(np.abs(at - x).argmin())
            if abs(at[i] - x) > .5 or not round(top[i]) <= yy <= round(bot[i]) + 1:
                continue
            j, u = yy - round(top[i]), int(us[i] + .5)
            if yy == round(bot[i]) + 1:
                c = s[1]
            elif j in (0, 5):
                c = k
            elif j < 5:
                c = s[3] if j < 4 else s[2]
            elif (u + yy) % 4 == 0 or (u - yy) % 4 == 0:
                c = s[3] if t[i] > .45 else s[2]
            else:
                continue
            if px_[x, yy][3] and px_[x, yy] in (k, *s) and (x >= nx - 2 or x <= fx + 1):
                continue                        # (never over the posts)
            px_[x, yy] = c


NET_AT = (120, 136, 16, 64)                     # the two columns of tiles that move when it's hit


def net_frame(push):
    im = Image.new('RGBA', (256, 224), (0, 0, 0, 0))
    net(im, push)
    x, y, w, h = NET_AT
    a = np.array(im)[y:y + h, x:x + w]
    o = np.zeros((h, w), np.uint8)
    for i, c in enumerate(NETC):
        o[(a[..., :3] == hexrgb(c)).all(-1) & (a[..., 3] > 0)] = i + 1
    return o


# 4 is what a shadow is on the gravel, 8 the birdie's as it's about to land: deeper, not a hole
MISC = [hexrgb(c) for c in ('#000000', '#181018', '#f8f8f8', '#c8d0d8', '#7c5458', '#f83030', '#a01020', '#f8d020',
                            '#543a40', '#fff0b8', '#f88820', '#58983c', '#246838', '#ecd0a0', '#c49c74', '#38b8f8')]


def small(w, h, fn, outline=True):
    f = Figure(w, h, 1.0)
    fn(f, f.d)
    return np.asarray(f.cell(outline))


def birdie(deg):
    """flying toward deg (0 = right, 90 = up): cork first, skirt behind"""
    def fn(f, d):
        a = math.radians(deg)
        ux, uy = math.cos(a), -math.sin(a)
        px, py = -uy, ux

        def at(u, v):
            return (32 + (u * ux + v * px) * 4, 32 + (u * uy + v * py) * 4)
        d.polygon([at(2.0, -1.8), at(2.0, 1.8), at(-6.6, 5.0), at(-6.6, -5.0)], fill=2)
        for v in (-2.6, 0, 2.6):
            d.line([at(1.6, v * .4), at(-6.6, v)], fill=3, width=3)
        d.line([at(-3.0, -3.4), at(-3.0, 3.4)], fill=15, width=4)
        x, y = at(3.4, 0)
        d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=5)
        x, y = at(4.0, .9)
        d.ellipse([x - 4, y - 6, x + 3, y + 1], fill=10)
    return small(16, 16, fn)


def circle(r):
    """one pixel wide on a 32 x 32 grid, the same from all eight sides"""
    o = np.zeros((32, 32), bool)
    for x in range(16):
        y = math.sqrt(max(0, r * r - (x + .5) ** 2)) - .5
        if y < x - .5:
            break
        for a, b in ((x, round(y)), (round(y), x)):
            for p in (15 - b, 16 + b):
                o[p, [15 - a, 16 + a]] = True
    return o


def ring(lit):
    """the hoop you hit it in: a dark line with yellow beads on it, which run together when it's time"""
    a, m = np.zeros((32, 32), np.uint8), circle(12.6)
    y, x = np.mgrid[0:32, 0:32] - 15.5
    a[m] = 1
    if lit:
        for t in (m, m.T):                      # (four ticks point at the middle)
            t[[4, 5, 6, 25, 26, 27], 15:17] = True
    else:
        m = m & (np.abs((np.degrees(np.arctan2(y, x)) + 15) % 30 - 15) < 8.6)
    p = np.pad(m, 1)
    a[p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]] = 1
    a[m] = 7
    return a


SWX, SWY = 48, 80                               # the feet, on a swoosh's picture


def swoosh(c, tail, head, w, squash=1., cut=0., whole=False, bulge=0.):
    """the white air a racket leaves: tail to head, each (degrees from straight ahead, + up; px out) round c
    (px from the feet). Thin at the tail, its leading edge bright, breaking into streaks as it goes"""
    n, k = 96, 4
    y, x = (np.mgrid[0:n * k, 0:n * k] + .5) / k
    x, y = x - SWX - c[0], (SWY + c[1] - y) / squash
    r, g = np.hypot(x, y), np.degrees(np.arctan2(y, x))
    lo = min(tail[0], head[0]) - 40
    t = ((g - lo) % 360 + lo - tail[0]) / (head[0] - tail[0])
    u = np.clip(t, 0, 1)
    wide = w * u ** .75
    q = (r - tail[1] - (head[1] - tail[1]) * u - bulge * np.sin(np.pi * u)) / np.maximum(wide, 1e-6)
    m = (t > cut) & (t < 1) & (np.abs(q) < .5)
    if not whole:
        m &= ~((np.abs(q + .08) < .1) & (u < .62) & (wide > 2.4)) & ~((q < -.18) & (u < .36))
    lev = np.stack([m & (q <= .02), m & (q > .02)]).reshape(2, n, k, n, k).sum((2, 4))
    return np.where(lev.sum(0) * 2 >= k * k, np.where(lev[1] >= lev[0], 2, 3), 0).astype(np.uint8)


# contact, then two frames of the follow-through: over, under, and in the air
SWOOSH = {
    'o0': swoosh((0, -34), (136, 33), (66, 36), 8.5), 'o1': swoosh((5, -33), (58, 33), (-26, 34), 9, bulge=2), 'o2': swoosh((5, -33), (12, 35), (-28, 34), 5, whole=True),
    'u0': swoosh((4, -22), (-160, 24), (-28, 28), 8, .72), 'u1': swoosh((3, -32), (-28, 33), (62, 29), 9, bulge=2), 'u2': swoosh((3, -32), (22, 33), (64, 29), 5, whole=True),
}
AIR = {}


def scatter(sh, a, holes):
    """a loose shape cut into 8x8s, as few as will do it, each into a hole on the sheet (used up as it goes)
    -> [(x, y, tile)], from the feet"""
    best = None
    for oy in range(8):
        for ox in range(8):
            got = [(x, y) for y in range(oy, a.shape[0] - 7, 8) for x in range(ox, a.shape[1] - 7, 8) if a[y:y + 8, x:x + 8].any()]
            if best is None or len(got) < len(best):
                best = got
    r = []
    for x, y in best:
        hx, hy = holes.pop(0)
        sh.img.paste(figure._pimg(a[y:y + 8, x:x + 8]), (hx, hy))
        r.append((x - SWX, y - SWY, hy // 8 * 16 + hx // 8))
    return r


def blobs(*bs):
    def fn(f, d):
        for x, y, r, c in bs:
            d.ellipse([x - r, y - r, x + r, y + r], fill=c)
    return small(16, 16, fn, False)


def bang(r1, r2, n, c0, c1):
    def fn(f, d):
        for r, q, c in ((r1, r2, c0), (r1 * .6, r2 * .6, c1)):
            d.polygon([(32 + math.cos(math.pi * i / n + .2) * (q if i % 2 else r),
                        32 + math.sin(math.pi * i / n + .2) * (q if i % 2 else r)) for i in range(n * 2)], fill=c)
    return small(16, 16, fn)


def misc():
    """the static sheet: VRAM OBJ rows 6 and down -> (sheet, head spots)"""
    sh = Sheet(160)

    def put(name, x, y, a, ax=None, ay=None):
        h, w = a.shape
        sh.img.paste(figure._pimg(a), (x, y))
        sh.obj(name, x, y, w, h, ax, ay)
    for i in range(5):                          # the birdie at 0, 22, 45, 67 and 90 degrees up
        put('bird%d' % i, i * 16, 0, birdie(i * 22.5))

    def can0(f, d):                             # a fresh one, lobbed
        d.rectangle([20, 8, 43, 55], fill=7)
        d.rectangle([36, 8, 43, 55], fill=10)
        d.rectangle([20, 24, 43, 40], fill=2)
        d.rectangle([20, 4, 43, 9], fill=3)

    def can1(f, d):
        d.polygon([(8, 30), (26, 10), (56, 34), (38, 54)], fill=7)
        d.polygon([(20, 40), (38, 20), (48, 28), (30, 48)], fill=2)
        d.polygon([(8, 30), (26, 10), (30, 13), (12, 34)], fill=3)
    put('can0', 80, 0, small(16, 16, can0))
    put('can1', 96, 0, small(16, 16, can1))
    put('puff0', 0, 16, blobs((24, 36, 20, 14), (42, 38, 17, 14), (30, 28, 16, 13)))
    put('puff1', 16, 16, blobs((20, 40, 15, 14), (46, 34, 12, 14), (17, 36, 9, 13), (44, 31, 7, 13)))
    put('puff2', 112, 0, blobs((18, 36, 9, 14), (47, 28, 7, 13)))
    put('bang0', 32, 16, bang(28, 11, 7, 7, 2))
    put('bang1', 48, 16, bang(30, 18, 5, 10, 9))
    g = np.zeros((32, 32), np.uint8)            # contact: a burst with a hole in it, for the birdie to sit in
    yy, xx = np.mgrid[0:32, 0:32] - 15.5
    r, q = np.hypot(xx, yy), np.degrees(np.arctan2(yy, xx)) % 360
    for i in range(8):
        a0 = i * 45 + 20
        ln = (15.4, 12)[i % 2]
        dq = np.abs((q - a0 + 180) % 360 - 180)
        wd = np.clip((ln - r) / (ln - 7.5), 0, 1) * 19
        m = (r > 7.6) & (r < ln) & (dq < wd)
        g[m] = 7
        g[m & (dq < wd * .45)] = 2
        g[m & (r > ln - 3.4)] = 10
    put('burst', 96, 32, ink(g))
    d = sh.draw()
    tiny = (('drop0', ['..1..', '.171.', '17971', '17771', '.1a1.', '..1..']), ('drop1', ['.1.', '171', '1a1', '.1.']),
            ('foam', ['.1.', '121', '.1.']), ('feather', ['...22', '..232', '.232.', '.22..', '3....']),
            ('star', ['.171.', '17771', '77277', '17771', '.171.']), ('leaf', ['.11.', '1bc1', '.1c1', '..1.']),
            ('heart', ['.1.1.', '15151', '15551', '.151.', '..1..']), ('speck', ['.....', '.222.', '..2..']))
    for i, (n, rows) in enumerate(tiny):
        x, y = 64 + (i % 4) * 8, 16 + (i // 4) * 8
        for yy, r in enumerate(rows):
            for xx, ch in enumerate(r):
                if ch != '.':
                    d.point((x + 1 + xx, y + 1 + yy), fill=int(ch, 16))
        sh.obj(n, x, y, 8, 8)
    d.ellipse([98, 16, 117, 20], fill=4)        # shadows: a person's, the birdie's
    d.rectangle([96, 18, 119, 18], fill=4)
    d.ellipse([120, 16, 126, 18], fill=4)
    sh.obj('shade', 96, 16, 24, 8, 12, 3)
    sh.obj('dot', 120, 16, 8, 8, 4, 1)
    # where it will land: its shadow, which pulls itself together as the birdie comes down...
    for i, (x0, y0, rx, ry) in enumerate(((96, 24, 7.6, 3.3), (112, 24, 6.9, 2.9), (96, 112, 5.8, 2.4))):
        for xx in range(16):
            for yy in range(8):
                e = math.hypot((xx - 7.5) / rx, (yy - 3.5) / ry)
                if e < 1 and (i or (xx // 3 + yy) % 3):
                    d.point((x0 + xx, y0 + yy), fill=8 if i == 2 or i and e < .55 else 4)
        sh.obj('mark%d' % i, x0, y0, 16, 8, 8, 4)
    # ...and an arrow that says so
    for yy, r in enumerate(('...kkkkk...', '...kwaak...', '...kwaak...', '...kwaak...', 'kkkkwaakkkk', 'kwwwwaaaaak', '.kwaaaaa5k.', '..kwaaa5k..', '...kwa5k...', '....k5k....', '.....k.....')):
        for xx, ch in enumerate(r):
            if ch != '.':
                d.point((112 + xx, 112 + yy), fill=dict(k=1, w=9, a=10).get(ch, 5))
    sh.obj('arrow', 112, 112, 16, 16, 5, 10)
    # -10 for beer on the ground: white on a red tag, so it reads over cabin, sky or gravel
    for yy, r in enumerate(('.111111111111.', '15555552522251', '15555522525251', '15222552525251', '15555552525251', '15555552522251', '16666666666661', '.111111111111.')):
        for xx, ch in enumerate(r):
            if ch != '.':
                d.point((73 + xx, 128 + yy), fill=int(ch))
    sh.obj('minus10', 72, 128, 16, 8, 7, 4)
    for yy, r in enumerate(('.3.', '323', '.3.')):
        for xx, ch in enumerate(r):
            if ch != '.':
                d.point((66 + xx, 130 + yy), fill=int(ch))
    sh.obj('star8', 64, 128, 8, 8, 3, 3)
    d.point((90, 131), fill=9)                  # a firefly, and what it does to the air
    for q in ((89, 131), (91, 131), (90, 130), (90, 132)):
        d.point(q, fill=7)
    sh.obj('fly8', 88, 128, 8, 8, 2, 3)
    yy, xx = np.mgrid[0:32, 0:32] - 15.5        # the sun. It goes down behind the trees while they play
    r = np.hypot(xx, yy)
    g = np.where(r < 10.4, 9, 0)
    g[(r < 10.4) & (yy > 2)] = 7
    g[(r < 10.4) & ((yy == 2.5) & (xx < 5) | (yy == 5.5) & (xx > -3) | (yy == -.5) & (xx > 4))] = 9
    g[(r < 10.4) & ((yy == 1.5) & (xx > 1) | (yy == .5) & (abs(xx + 7) < 2.6))] = 7
    put('sun', 64, 96, g.astype(np.uint8), 16, 16)
    for i, h in enumerate((D_HEAD, D_UP)):
        g = np.zeros((16, 16), np.uint8)
        s = ink(np.pad(stamp(h), 1))[:16, :16]
        g[:s.shape[0], :s.shape[1]] = s
        put('h_dog' + 'u' * i, 96 + i * 16, 96, g, 0, 0)
    put('ring0', 0, 32, ring(False))            # hit it here: plain, and lit
    put('ring1', 32, 32, ring(True))
    air = [(x, y) for x0, y0, w, h in ((64, 32, 32, 32), (0, 80, 64, 16), (96, 128, 32, 32), (80, 136, 16, 24), (64, 152, 16, 8), (120, 64, 8, 32), (96, 120, 16, 8))
           for y in range(y0, y0 + h, 8) for x in range(x0, x0 + w, 8)]
    for name, a in SWOOSH.items():              # the air behind a swing, in whatever holes are left on the sheet
        AIR[name] = scatter(sh, a, air)
    at = {}
    for i, (name, who, lv, up) in enumerate((('ann', 'a', A_HEAD, A_UP), ('len', 'l', L_HEAD, L_UP))):
        for j, h in enumerate((lv, up)):        # watching it come, watching it go up
            g = np.zeros((16, 16), np.uint8)
            s = ink(np.pad(stamp(h, 13 if i == 0 else 15), 1))
            g[16 - s.shape[0]:, (16 - s.shape[1]) // 2:][:, :s.shape[1]] = s
            put('h_%s%s' % (name, 'u' * j), i * 32 + j * 16, 64, g, 8, 8)
        at[name] = sitter(who)[1]
    g = np.zeros((16, 16), np.uint8)            # (and he's won one)
    g[:, :] = ink(np.pad(stamp(L_YAY, 15), 1))
    put('h_leny', 64, 136, g, 8, 8)
    g = np.zeros((16, 24), np.uint8)
    s = ink(np.pad(stamp(STRAW), 1))
    g[:s.shape[0], :s.shape[1]] = s
    put('hat', 96, 64, g, 10, 9)
    g = np.zeros((16, 24), np.uint8)            # ...tipped back, to see from under
    s = ink(np.pad(stamp(STRAW_UP), 1))
    g[:s.shape[0], :s.shape[1]] = s
    put('hatu', 96, 80, g, 10, 9)
    for i, a in enumerate(cheer()):             # somebody's won a point
        put('arm%d' % i, 64 + i * 16, 64, a, -CHEER_AT[0], -CHEER_AT[1])
    for i, push in enumerate((3, 6, -3, -6)):   # the net, hit
        put('net%d' % i, i * 16, 96, net_frame(push), 0, 0)
    return sh, at


# ------------------------------------------------------------------- build
def lz(data, room=0, old=None):
    """-> bytes: 1..127 = that many bytes follow; 128+n = copy n + 3 bytes from
    a word's distance back; 0 = done. ev_badm.s UNPACK reads it with MVN.
    room: stop there if it gets that big, and say how far that was. old: what's in work RAM where it's
    going; a distance of 0 leaves so many bytes of that alone"""
    data, res, lit, heads, i = bytes(data), bytearray(), bytearray(), {}, 0

    def flush():
        while lit:
            k = lit[:127]
            res.append(len(k))
            res.extend(k)
            del lit[:127]

    def longest(i):
        best, at = 0, 0
        while old and best < 130 and i + best < len(data) and old[i + best] == data[i + best]:
            best, at = best + 1, i
        if best == 130:
            return best, at
        for j in reversed(heads.get(data[i:i + 3], ())[-2000:]):
            if i - j > 65535:
                break
            n = 3
            while n < 130 and i + n < len(data) and data[j + n] == data[i + n]:
                n += 1
            if n > best:
                best, at = n, j
                if n == 130:
                    break
        return best, at
    while i < len(data):
        if room and len(res) + len(lit) > room:
            return i
        n, j = longest(i)
        if n >= 4 and i + 1 < len(data) and longest(i + 1)[0] > n + 1:
            n = 0                                   # a better one starts next door
        if n >= 4:
            flush()
            res += bytes([128 + n - 3, (i - j) & 255, (i - j) >> 8])
        else:
            n = 1
            lit.append(data[i])
        for k in range(i, i + n):
            heads.setdefault(data[k:k + 3], []).append(k)
        i += n
    flush()
    res.append(0)
    return bytes(res)


MAP = 29 * 64

# ------------------------------------------------------------ the evening
# The light goes while they play: palettes and sky for DAYS moments, from an hour before the title
# picture (0) through that very moment (6) to just after (12). ev_badm.s walks the colours along.
DAYS = 13
MOMENT = lambda s: 0. if s > 63 else (63 - s) / 27. if s > 36 else 1. + (36 - max(s, 9)) / 27.   # seconds left -> 0..2
LAMP = ('glass', 'pool')                        # somebody goes and turns the lights on, all at once


def at_day(three, t):
    """a colour with three looks (hex or rgb), at moment t"""
    q = [np.array(hexrgb(c) if isinstance(c, str) else c, float) for c in three]
    i = min(1, int(t))
    return q[i] + (q[i + 1] - q[i]) * (t - i)


def lamp_day(three, t, on=1.45):
    return at_day(three, 2 if t >= on else min(t, 1))


def sky_bands(n=30):
    """-> [(lines, band)], colours[day][band]: bands of sky that step about evenly, the lines either
    side of every edge swapped over, so it reads as long thin cloud and not as a seam"""
    lines = []
    for stops in (SKY0, SKY1, SKY2):
        ys = [s[0] for s in stops]
        cs = np.array([hexrgb(c) for _, c in stops], float)
        lines.append(np.stack([np.interp(np.arange(H), ys, cs[:, k]) for k in range(3)], 1))
    d = sum(np.r_[0, np.cumsum(np.abs(np.diff(q, axis=0)) @ np.array([.55, .8, .4]))] / 3 for q in lines)
    d = d + np.arange(H) * .05
    d[151:] = d[151]
    b = np.minimum((d / d[-1] * n).astype(int), n - 1)
    for y in np.flatnonzero(np.diff(b)):
        if 1 < y < H - 3:
            b[y], b[y + 1] = b[y + 1], b[y]
    runs = []
    for y in range(H):
        if runs and runs[-1][1] == b[y]:
            runs[-1][0] += 1
        else:
            runs.append([1, int(b[y])])
    cols = []
    for i in range(DAYS):
        t = i / 6.
        q = at_day((lines[0], lines[1], lines[2]), t) if t < 2 else lines[2]
        # snap a whole band at a time, never turning back
        cols.append([tuple(int(v) for v in np.clip(np.round(q[b == k].mean(0) / 8), 0, 31) * 8) if (b == k).any() else (0, 0, 0) for k in range(n)])
    return runs, cols, b


def fit_days(key, looks, npal, tries=24, seed=3):
    """key: [h, w] of ids (0 = clear); looks[id] = its colour at the three hours. Shares the ids out over
    npal palettes of 15 so the worst tile is as right as can be at every hour
    -> (indices, palette of each tile, [ids of each palette])"""
    h, w = key.shape
    ids = sorted(looks)
    at = {k: i for i, k in enumerate(ids)}
    v = np.array([np.concatenate([np.array(hexrgb(c) if isinstance(c, str) else c, float) * np.array([.55, .8, .4]) * s for c, s in zip(looks[k], (1.2, 1., .8))]) for k in ids])
    D = ((v[:, None] - v[None]) ** 2).sum(-1)
    n = len(ids)
    th, tw = h // 8, w // 8
    cnt = np.zeros((th * tw, n))
    for t in range(th * tw):
        y, x = t // tw * 8, t % tw * 8
        for k, m in zip(*np.unique(key[y:y + 8, x:x + 8], return_counts=True)):
            if k:
                cnt[t, at[k]] = m
    live = np.flatnonzero(cnt.sum(1))
    C = cnt[live]
    best = None
    for s in range(tries):
        g = np.random.default_rng(seed + s)
        lab = g.integers(0, npal, len(live)) if s % 2 else (((C @ v[:, :3]) / C.sum(1)[:, None]) @ np.array([1, .3 * (s % 5), -.4])).argsort().argsort() * npal // len(live)
        pals = None
        for it in range(26):
            new = []
            for p in range(npal):
                wt = (np.minimum(C[lab == p], 20) ** .8).sum(0)
                if not wt.any():
                    wt = (C ** .8).sum(0)
                pick = [int(wt.argmax())]
                while len(pick) < min(15, n):
                    pick.append(int((D[:, pick].min(1) * wt).argmax()) if (D[:, pick].min(1) * wt).any() else next(q for q in np.argsort(-wt) if q not in pick))
                for _ in range(2):                  # swap one in for one out while that helps
                    for q in range(len(pick)):
                        rest = D[:, pick[:q] + pick[q + 1:]].min(1)
                        e = (np.minimum(rest[:, None], D) * wt[:, None]).sum(0)
                        e[pick[:q] + pick[q + 1:]] = 1e30
                        pick[q] = int(e.argmin())
                new.append(pick)
            pals = new
            err = np.stack([C @ D[:, p].min(1) for p in pals], 1)
            l2 = err.argmin(1)
            if (l2 == lab).all():
                break
            lab = l2
        e = err.min(1)
        score = (e ** 1.5).sum()
        if best is None or score < best[0]:
            best = (score, lab.copy(), pals, e)
    _, lab, pals, e = best
    full = np.zeros(th * tw, int)
    full[live] = lab
    near = [np.array(p)[D[:, p].argmin(1)] for p in pals]
    ix = np.zeros((h, w), np.uint8)
    for t in live:
        y, x = t // tw * 8, t % tw * 8
        p = pals[full[t]]
        b = key[y:y + 8, x:x + 8]
        ix[y:y + 8, x:x + 8] = [[0 if not k else 1 + p.index(near[full[t]][at[k]]) for k in r] for r in b]
    print('fit: %d looks in %d palettes, worst tiles %s' % (n, npal, np.sort(e)[-6:].astype(int)))
    return ix, full.reshape(th, tw), [[ids[k] for k in p] for p in pals]


def yard_looks():
    """-> the picture as ids, looks (three hours each), which ids are lamps"""
    c = draw()
    key = np.where(c.mat == 0, 0, c.mat.astype(int) * 16 + np.clip(c.lev, 0, 9))
    looks, lamps, same = {}, set(), {}
    for k in np.unique(key):
        if k:
            n = c.names[k // 16]
            three = tuple(T[n][min(k % 16, len(T[n]) - 1)] for T in (T0, T1, T2))
            if (three, n in LAMP) in same:
                key[key == k] = same[three, n in LAMP]
                continue
            same[three, n in LAMP] = k
            looks[int(k)] = three
            if n in LAMP:
                lamps.add(int(k))
    return key, looks, lamps


LAPS = {}                                       # whose arm goes up -> the tiles that change: x, y, w, h


def laps():
    """BG1, and under it (two more rows of tiles) the bits of Ann and Len that change when they put an arm up"""
    im, off = np.array(props()), np.array(props(False))
    d = (im != off).any(-1).reshape(28, 8, 32, 8).any((1, 3))
    more, x = np.zeros((16, 256, 4), np.uint8), 0
    for name, half in (('ann', slice(0, 12)), ('len', slice(12, 32))):
        ys, xs = np.nonzero(d[:, half])
        tx, ty = half.start + xs.min(), ys.min()
        w, h = half.start + xs.max() + 1 - tx, ys.max() + 1 - ty
        LAPS[name] = int(tx), int(ty), int(w), int(h), x
        for j in range(h):                      # (three rows of them sit in two: the third goes on the end)
            more[j % 2 * 8:][:8, (x + j // 2 * w) * 8:][:, :w * 8] = off[(ty + j) * 8:][:8, tx * 8:][:, :w * 8]
        x += w * ((h + 1) // 2)
    assert x <= 32
    return np.concatenate([im, more])


def prop_looks():
    im = laps()
    m = im[..., 3] > 0
    key, looks, lamps = np.zeros(m.shape, int), {}, set()
    names = {hexrgb(c): i + 1 for i, c in enumerate(MASTER)}
    for y, x in zip(*np.nonzero(m)):
        key[y, x] = names[tuple(int(v) for v in im[y, x, :3])]
    for c, i in names.items():
        if (key == i).any():
            h = MASTER[i - 1]
            looks[i] = (h, dusk(h, 1, .8 if h in NETC else 1), dusk(h, 2, .75 if h in NETC else 1))
            if h == SHADOW:
                looks[i] = tuple(T['gravel'][1] for T in (T0, T1, T2))
            if h in BULB:
                looks[i] = ((h, '#e8b898', '#fcfcd0'), (h, '#985c70', '#fcc048'))[BULB.index(h)]
                lamps.add(i)
    return key, looks, lamps


def days_of(pals, looks, lamps):
    """-> [day][palette] = 16 colours"""
    return [[[(0, 0, 0)] + [tuple(int(v) for v in np.clip(np.round((lamp_day if k in lamps else at_day)(looks[k], d / 6.) / 8), 0, 31) * 8) for k in p] + [(0, 0, 0)] * (15 - len(p))
             for p in pals] for d in range(DAYS)]


def picture():
    """the whole backdrop, fitted -> dict"""
    k2, l2, m2 = yard_looks()
    ix2, lab2, p2 = fit_days(k2, l2, 4, 500)
    k1, l1, m1 = prop_looks()
    ix1, lab1, p1 = fit_days(k1, l1, 2, 100)
    return dict(ix2=ix2, lab2=lab2, day2=days_of(p2, l2, m2), ix1=ix1, lab1=lab1, day1=days_of(p1, l1, m1), sky=sky_bands())


def show(p, d):
    """what the screen would look like on day d, no sprites -> RGBA"""
    runs, cols, b = p['sky']
    im = Image.fromarray(np.repeat(np.array(cols[d], np.uint8)[b][:, None], W, 1)).convert('RGBA')
    return im


def layers(p, d):
    im = show(p, d)
    im.alpha_composite(render_bg(p['ix2'], p['lab2'], p['day2'][d]))
    im.alpha_composite(render_bg(p['ix1'][:H], p['lab1'], p['day1'][d]))
    return im


def build():
    shots()
    P = picture()
    ix, lab = np.array(P['ix2']), P['lab2']
    ts = TileSet(4)
    m1 = convert(np.array(P['ix1']), P['lab1'], 2, ts)
    n1 = len(ts)
    was = ix.copy()
    ix = np.array(reduce_tiles(ix, lab, P['day2'][3], BG_TILES - n1))
    m2 = convert(ix, lab, 4, ts)
    print('backdrop: %d+%d tiles, %d pixels gave way' % (n1, len(ts) - n1, (was != ix).sum()))
    assert len(ts) <= 1024
    bg = bytearray(ts.data())
    inc = ['; made by tools/art_badm.py', 'BG_TILES_SIZE = %d' % len(bg)]
    m1, m2 = [list(r) for r in m1], [list(r) for r in m2]
    m1, more = m1[:28], m1[28:]
    q = []                                      # what's on the map where their arms are: at rest, then with one up
    for name, (x, y, w, h, x0) in LAPS.items():
        inc += ['%s_LAP = %d' % (name.upper(), y * 32 + x), '%s_LAPW = %d' % (name.upper(), w), '%s_LAPH = %d' % (name.upper(), h)]
        q += ['lap_%s:' % name] + ['    .word ' + ', '.join('$%04X' % v for v in m1[y + j][x:x + w]) for j in range(h)]
        q += ['    .word ' + ', '.join('$%04X' % v for v in more[j % 2][x0 + j // 2 * w:][:w]) for j in range(h)]
    inc += q
    for y in range(16, 28):                     # the near half of the net is nearer than anybody playing
        m1[y][16] |= 0x2000
        if y > 19:
            m1[y][17] |= 0x2000
    x, y, w, h = [v // 8 for v in NET_AT]       # what's on the map where the net's drawn, a column at a time
    out('badm_netmap.bin', b''.join((m1[y + j][x + i]).to_bytes(2, 'little') for i in range(w) for j in range(h)))
    inc.append('NET_MAP = %d' % (y * 32 + x))
    m1.append([0] * 32)
    m2.append([w ^ 0x8000 for w in m2[27]])     # line 224 is line 223 again
    inc.append('MAP_SIZE = %d' % MAP)
    bg += map_bytes(m1)[:MAP] + map_bytes(m2)[:MAP]

    # the evening: for each of its moments, six palettes of picture, four of sprites, and the bands of the sky
    runs, sky, _ = P['sky']
    fixed = lambda p: [[hexrgb(c) if isinstance(c, str) else c for c in p]] * DAYS
    person_ = lambda p: [[p[0]] + [tuple(int(v) for v in at_day((c, dusk(c, 1, .85), dusk(c, 2, .85)), i / 6.)) for c in p[1:]] for i in range(DAYS)]
    misc_ = [list(q) for q in fixed(MISC)]
    for i in range(DAYS):
        misc_[i][4] = tuple(int(v) for v in at_day([T['gravel'][1] for T in (T0, T1, T2)], i / 6.))
        misc_[i][8] = tuple(int(v * .62) for v in misc_[i][4])
    names = [hexrgb(c) for c in MASTER]
    nets = [[(0, 0, 0)] + [tuple(int(v) for v in at_day((c, dusk(c, 1, .8), dusk(c, 2, .75)), i / 6.)) for c in NETC] + [(0, 0, 0)] * 10 for i in range(DAYS)]
    data = bytearray()
    for i in range(DAYS):
        for p in P['day1'][i] + P['day2'][i] + [misc_[i], person_(ANN)[i], person_(LEN)[i], nets[i]]:
            data += pal_bytes(p, 16)
        data += pal_bytes(sky[i], len(sky[i]))
    out('badm_days.bin', data)
    inc += ['DAYS = %d' % DAYS, 'BANDS = %d' % len(sky[0]), 'DAY_SIZE = %d' % (len(data) // DAYS)]
    q = ['sky_runs:']                           # indirect HDMA: so many lines of band k
    for n, k in runs:
        while n:
            q.append('    .byte %d' % min(n, 127))
            q.append('    .addr .loword(SKYB) + %d' % (k * 4))
            n -= min(n, 127)
    inc += q + ['    .byte 0']

    sh, at = misc()
    bg += sh.tiles()
    inc.append('MISC_SIZE = %d' % len(sh.tiles()))
    bgz = lz(bg)
    out('badm_bg.lz', bgz)

    # everybody's heads: a set for our end and one for the far end, where the sun's in their eyes
    from concurrent.futures import ProcessPoolExecutor
    ends = [faces(P_POSE, 'p')[1], faces(G_POSE, 'g')[1]]
    at_, blobs, t = HEAD_WRAM, [], inc
    with ProcessPoolExecutor() as ex:
        for e, (tag, heads) in enumerate(zip('po', ends)):
            got = list(ex.map(head_set, [(i, heads, bool(e), at_) for i in range(len(cast.CAST))]))
            blobs += zip([(tag, i) for i in range(len(got))], ex.map(lz, [g[0] for g in got]))
            t.append('HEADS_%s_AT = $%04X' % (tag.upper(), at_))
            at_ += max(len(g[0]) for g in got)
            worst['h' + tag] = max(g[1] for g in got) // 32
    # five banks of cartridge, biggest first into wherever there's most room
    banks, where = [bytearray() for _ in range(5)], {}
    for key, z in sorted(blobs, key=lambda b: -len(b[1])):
        k = max(range(5), key=lambda b: (len(banks[b]) + len(z) <= 32768, len(banks[b])))
        where[key] = k, len(banks[k])
        banks[k] += z
        assert len(banks[k]) <= 32768, ('heads: no room', key)
    for k, b in enumerate(banks):
        out('badm_head%d.bin' % k, b)
    for tag in 'po':
        t.append('heads_%s:' % tag)
        t += ['    .faraddr badm_head%d + $%04X' % where[tag, i] for i in range(len(cast.CAST))]
    t.append('foe_tags:                       ; nine bytes each')
    t += ['    .byte "%s"%s' % (n, ', 0' * (9 - len(n))) for n in TAGS]

    # the two of them from the neck down: packed, shirt and no shirt, and unpacked into work RAM
    # before the event starts: after the heads while there's room, then in the next bank
    spot = 0x7E0000 | at_
    room = {'GFX': 32768 - len(bgz), 'GFX2': 32768, 'GFX3': 32768 - len(data)}
    lots, seg = [], {k: [] for k in room}
    for tag, poses, who in (('p', P_POSE, 'p'), ('o', G_POSE, 'g')):
        datas, text, pins, _ = build_frames(poses, 'm' + tag, who)
        t += ['%sF_%s = %d' % (tag.upper(), n.upper(), i) for i, (n, *_) in enumerate(pins)]
        t.append('fr_%s:                           ; 8 bytes a frame: pieces, tiles (long), bytes, 0' % tag)
        lots.append((tag, spot, {k: bytearray() for k in datas}))
        for i, (name, *_) in enumerate(pins):
            n = len(datas['bare'][i])
            if (spot & 0xFFFF) + n > 0x10000:
                spot = 0x7F3000
                lots.append((tag, spot, {k: bytearray() for k in datas}))
            t += ['    .addr m%s_%s' % (tag, name), '    .faraddr $%06X' % spot, '    .word %d' % n, '    .byte 0']
            spot += n
            for k in datas:
                lots[-1][2][k] += datas[k][i]
        t.append('fh_%s:                           ; 4 bytes a frame: which head x 8, where the neck\'s pin is, 0' % tag)
        t += ['    .byte %d, $%02X, $%02X, 0' % (h * 8, x & 255, y & 255) for _, h, x, y in pins]
        t += [re.sub(r'(\.byte \$..(?:, \$..){3}), 1\b', r'\1, 9', q) for q in text]
    for tag in 'po':
        for kind in ('bare', 'tank'):
            t.append('fz_%s_%s:                      ; a lot: packed (long), where in work RAM (long)' % (tag, kind))
            for g, spot, raw in lots:           # (the tank tops go in over the others, just what's different)
                old, raw, at_ = raw['bare'] if kind == 'tank' else b'', raw[kind], 0
                while g == tag and at_ < len(raw):      # into the fullest bank it all goes in, or as much as will go in the emptiest
                    z, n = lz(raw[at_:], 0, old[at_:]), len(raw) - at_
                    fit = [k for k in room if room[k] >= len(z)]
                    k = min(fit, key=room.get) if fit else max(room, key=room.get)
                    if not fit:
                        n = lz(raw[at_:], room[k] - 200, old[at_:])
                        z = lz(raw[at_:at_ + n], 0, old[at_:])
                    assert 0 < len(z) <= room[k] and n > 500, ('frames: homeless', tag, kind, room)
                    name = 'badm_fr_%s_%s%d' % (tag, kind, sum(len(v) for v in seg.values()))
                    out(name + '.lz', z)
                    seg[k].append(name)
                    room[k] -= len(z)
                    t += ['    .faraddr %s, $%06X' % (name, spot + at_)]
                    at_ += n
            t.append('    .faraddr 0')
    out('badm_frames.inc', '\n'.join(['; made by tools/art_badm.py'] + ['.segment "%s_BADM"\n' % k + '\n'.join('%s: .incbin "%s.lz"' % (n, n) for n in v)
                                     for k, v in seg.items() if v] + ['']).encode())
    t.append('; the top of the can in each picture: px ahead of the feet, px up')
    t += ['can_p:'] + ['    .byte %d, %d' % (x & 255, y) for x, y in CAN_TOP['p']]
    t += ['can_o:'] + ['    .byte %d, %d' % (x & 255, y) for x, y in CAN_TOP['g']]
    # oam_meta mirrors a big piece by its width only if bit 3 of the size byte is
    # set, and oam_put wants bit 0: 9 keeps both of them happy
    big = lambda s: re.sub(r'(\.byte \$..(?:, \$..){3}), 1\b', r'\1, 9', s)
    t.append(big(sh.meta_inc()))
    base = min(q[2] for v in AIR.values() for q in v)
    t.append('AIR_BASE = %d' % base)
    for name, dx, dy in (('o0', 0, 0), ('o1', 0, 0), ('o2', 0, 0), ('u0', 0, 0), ('u1', 0, 0), ('u2', 0, 0), ('j0', 5, 5), ('j1', 1, 1), ('j2', 1, 1)):
        t.append('air_%s:' % name)
        t += ['    .byte $%02X, $%02X, $%02X, $00, 0' % ((x + dx) & 255, (y + dy) & 255, n - base) for x, y, n in AIR[name.replace('j', 'o')]]
        t.append('    .byte $80')
    im = flamingo()                             # the top of its head, and who's on it
    ys0 = np.nonzero(im.any(1))[0][0]
    t.append('FLAM_HX = %d' % (FLAM_X - CELL // 2 + round(np.nonzero(im[ys0 + 1])[0].mean())))
    t.append('FLAM_HY = %d' % (SEAT_Y + 1 - CELL + ys0))
    for name, (x, y) in at.items():
        t.append('%s_HX = %d' % (name.upper(), (ANN_X + x) if name == 'ann' else (HAT_X - x)))
        t.append('%s_HY = %d' % (name.upper(), (ANN_Y if name == 'ann' else SEAT_Y - UMP - 2) + y))
    t.append('ANN_H = %d' % (GROUND_Y - 6 - (ANN_Y + at['ann'][1] - 8)))      # how high up the can she's holding is
    t.append('NET_SX = %d' % NET_AT[0])
    t.append('NET_SY = %d' % NET_AT[1])
    t.append('DOG_HX = %d' % DOG_HX)
    t.append('DOG_HY = %d' % DOG_HY)
    out('badm_gfx.inc', ('\n'.join(t) + '\n').encode())
    for n in (0, 6, 12):
        preview(layers(P, n), 'badm%d.png' % n)
    sheet = rgba(sh.img, MISC)
    bgc = Image.new('RGBA', sheet.size, (90, 120, 90, 255))
    bgc.alpha_composite(sheet)
    preview(bgc, 'badm_misc.png', 6)
    print('longest frames', worst)
    return '%d tiles; %d+%d frames, %d+%d heads each; packed: picture %d, heads %s, room left %s' % (
        len(ts), len(P_POSE), len(G_POSE), *map(len, ends), len(bgz), [len(b) for b in banks], room)


if __name__ == '__main__':
    print(build())
