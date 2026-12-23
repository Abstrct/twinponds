"""The cast's heads, as the pond, the archery field and Penny's yard want them (tools/headkit.py does the modelling).

    render(jobs) -> {job: array of palette slots}      every job drawn once, on as many processes as there are

A job is (who, Pose). A head comes without its neck: the bodies have their own. `at` is a corner between pixels, the
place the neck's pin lands on; the cell is `size` square with the pin in its middle, so a quarter turn of the picture
is a quarter turn about the pin."""
import copy
import math
import os
from collections import namedtuple
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw

import cast as C
import headkit as K

N = len(C.CAST)
# turn: clockwise on the screen, degrees. left: looks left (drawn mirrored, lit from the same side as the rest).
# pin: which point of the head (headkit's own space) sits on the body's. nape: upright, from behind, with its neck on
Pose = namedtuple('Pose', 's yaw pitch turn face left sun ambient pin size nape', defaults=(9.6, 38, 0, 0, None, False, (.40, .74, .54), 0., (0., -.66, -.10), 64, False))


class Behind(K.Who):
    """seen from the back a haircut goes on down to the nape, or there's a bare jaw where the nape should be"""
    def tuck_(self, p):
        return super().tuck_(p) - {None: 0, 'back': 0, 'beanie': .30}.get(self.hat, .16)          # ...and right up to the hat

    def hair_(self, p, q, sk):
        o = super().hair_(p, q, sk)
        if self.hair in ('bald', 'bob', 'long'):
            return o
        x, y, z = p
        up = self.hair in ('bun', 'topknot', 'ponytail')
        low = (-.36 if up else -.60) + .30 * (q[0] / .62) ** 4                  # rounded off at the corners
        t = {'buzz': .035, 'mop': .15, 'curly': .16}.get(self.hair, .075)
        return o + [(K.HAIR, K._sx(sk - t, np.maximum(low - y, np.maximum(z + .12 - .25 * (y + .2), y - .5)), .05))]


def head(i, p):
    w = copy.copy(C.CAST[i])
    w.neck = -1.                                # (a solid with less than no radius isn't there)
    turn, sun = (-p.turn if p.left else p.turn), p.sun
    if p.left:
        sun = (-sun[0], *sun[1:])
    h = p.size / 2
    cx, cy = K.place((h, h), p.s, p.yaw, p.pitch, -turn, pin=p.pin)

    def shot(w):
        return K.head(w, s=p.s, yaw=p.yaw, pitch=p.pitch, roll=-turn, face=p.face, W=p.size, H=p.size, cx=cx, cy=cy, sun=sun, ambient=p.ambient)
    if p.yaw >= 120:
        w.__class__, w.behind = Behind, 1       # (the attribute's for the cache's sake)
    a = shot(w)
    if p.nape:                                  # it runs into the neck, as far as the collar; only long hair hangs past it
        low = a[p.size // 2 + NAPE:]
        w.neck = .44
        a = shot(w).copy()
        a[p.size // 2 + NAPE:] = low if w.hair == 'long' else 0
    if p.yaw >= 120:
        a = comb(a, w, p, turn).astype(np.uint8)
    return a[:, ::-1].copy() if p.left else a


HAIR = np.array((K.H1, K.H2, K.H3))
HAT = K.C1, K.C2, K.C3, K.TRIM


def comb(a, w, p, turn):
    """The back of a head is mostly hair, and hair that's only shaded is an egg. So: locks that run out from the crown, a
    shadow under the edge of a hat, and the ends of it over the neck"""
    if w.hair == 'bald':
        return a
    a, h, t = a.copy(), p.size / 2, math.radians(turn)
    up = w.hair in ('bun', 'topknot')                           # (what's tied up runs up to the knot)
    r = np.random.RandomState(7)
    y, x = np.mgrid[0:p.size, 0:p.size] + .5 - h
    u, v = x * math.cos(t) + y * math.sin(t), y * math.cos(t) - x * math.sin(t)                 # the head's own across and down
    u, v = (u + .35 * p.s * math.sin(math.radians(p.yaw))) / p.s, v / p.s + 1.16 + (.12 if w.hat else .45 if up else .30 if w.hair == 'bob' else 0)
    th, d = np.arctan2(u, v), np.hypot(u, v)
    big = w.hair in ('mop', 'curly', 'wet')
    f = (th + (.16 * np.sin(d * 5) if big else .22 * d) + 4) / math.tau * (15 if big else 19)
    k = np.floor(f).astype(int)
    kind, at, long = np.tile((1, 0, -1, 1, 0, -1, 0), 20), r.uniform(.16, .62, 140), r.uniform(.45, .85, 140)
    if not p.nape:                                              # (small, and lit from here: a few are plenty)
        kind, at = np.tile((1, 0, 0, 0, 1, 0, 0), 20), at + .28
    hair = np.isin(a, HAIR)
    shade = np.where(hair, a - K.H1, 0)
    q = (d - at[k]) / long[k]                                   # along the lock: broad, then to a point
    lock = hair & (q > 0) & (q < 1) & (np.abs(f - k - .5) < .52 * np.clip(1 - q, 0, 1) ** .6)
    new = np.clip(shade + np.where(lock, kind[k], 0), 0, 2)
    if p.nape and not w.hat and not up and w.hair != 'bob':                                  # and the whorl they all come out of
        new[hair & (d < .10)] = 2
    hat = np.isin(a, HAT)
    new[1:][hair[1:] & hat[:-1]] = 2
    a = np.where(hair, HAIR[new], a)
    if w.hair in ('mop', 'wet') and not w.hat:                  # and nobody's combed it: it sticks out
        for j, i in np.argwhere((a == K.INK) & (np.abs(f - k - .5) < .34) & (k % (2 if w.hair == 'mop' else 3) == 0) & (d < 1.7)):
            near = [(j + 1, i), (j - 1, i), (j, i + 1), (j, i - 1)]
            if any(hair[q] for q in near) and any(a[q] == 0 for q in near):
                a[j, i] = max(a[q] for q in near if hair[q])
                for q in near:
                    a[q] = a[q] or K.INK
    if p.nape:
        for c in range(p.size):                                 # (no bare scalp between a hat and the hair under it)
            q = np.nonzero(hat[:, c])[0]
            for j in range(q[-1] + 1, q[-1] + 4) if len(q) else ():
                if hair[j:j + 4, c].any() and not hair[j, c] and a[j, c] != K.INK:
                    a[j, c] = K.H3
        back_of_cap(a, w, p, hat)
    if p.nape and w.hair not in ('bob', 'long'):                # ends, a pixel or two of them
        for c in range(p.size):
            q = np.nonzero(hair[:, c])[0]
            if len(q) and a[q[-1] + 1, c] in (K.S1, K.S2, K.S3, K.S4):
                for j in range((0, 1, 2, 0, 1)[(c * 7 + c // 3) % 5]):
                    if a[q[-1] + 1 + j, c] in (K.S1, K.S2, K.S3, K.S4):
                        a[q[-1] + 1 + j, c] = a[q[-1], c]
    return a


def back_of_cap(a, w, p, hat):
    """the gap over the strap with their hair in it, or the peak if that's the end we're looking at"""
    y = math.radians(p.yaw)
    c, r = p.size / 2 - .92 * p.s * math.sin(y), .46 * p.s * abs(math.cos(y))
    for i in range(int(c - 2 * r), int(c + 2 * r) + 1):
        q = np.nonzero(hat[:, i])[0]
        if not len(q):
            continue
        e, f = q[-1], (i + .5 - c) / r
        if w.hat in ('cap', 'camo', 'trucker') and abs(f) < 1:
            n = int(round(.46 * p.s * math.sqrt(1 - f * f)))
            a[e, i] = K.C3
            a[e - 1, i] = K.C2
            if n > 1:
                a[e - 1 - n:e - 1, i] = np.where(np.arange(n) == n - 1, K.H3, K.H2 if f < .3 else K.H3)
                a[e - 2 - n, i] = K.INK
        elif w.hat == 'back' and abs(f) < 1.7:
            n = int(round(.34 * p.s * math.sqrt(1 - (f / 1.7) ** 2)))
            a[e, i] = K.C3
            a[e + 1:e + 1 + n, i] = K.C1 if f < -.5 else K.C2 if f < .7 else K.C3
            a[e + 1 + n, i] = K.INK


NAPE = 5                                        # rows of neck under the pin


def _job(j):
    return head(*j)


def render(jobs):
    jobs = list(dict.fromkeys(jobs))
    os.makedirs(K.CACHE, exist_ok=True)
    if len(jobs) < 40:
        return {j: _job(j) for j in jobs}
    with ProcessPoolExecutor() as ex:
        return dict(zip(jobs, ex.map(_job, jobs, chunksize=8)))


def colours(i):
    return np.array(C.CAST[i].palette()[:16], np.uint8)


# ------------------------------------------------------------------ four degrees, close to
# The kit's faces are for small heads. This one fills a card, so its features are painted on the picture, not on the
# head: eyes like saucers with a lid's shadow on them, a red nose, and anybody's sunglasses down on the end of it,
# because nothing stays put at that temperature. The light's from the right, as everywhere.
_kit_face = K._face
S = 19.
CX, CY = K.place((32, 54), S, 12, 3, 0, pin=(0, -1.0, 0))
TURN = K._rot(12, 3, 0)
SX = 8                                          # a pixel is boiled down from this many, squared
PEAKS = 'cap', 'trucker', 'camo', 'army'
K_SHADES = ('sport', 'big', 'visor', 'shades')


def _face(who, x, y, face, s):
    return np.zeros(x.shape, int) if face == 'cold' else _kit_face(who, x, y, face, s)


def _pale(who):
    return sum(int(who.skin[0][i:i + 2], 16) for i in (1, 3, 5)) > 700


K._face = _face


class Cold(K.Who):
    """somebody whose glasses have slid: they're painted on later"""
    def specs_(self, p, q, sk):
        return [] if self.specs in K_SHADES else super().specs_(p, q, sk)

    def hair_(self, p, q, sk):                          # on end
        x, y, z = p
        return super().hair_((x, y - .15, z), (q[0], y - .15, z), sk)

    def hat_(self, p, q, sk):
        return [o for o in super().hat_(p, q, sk) if o[0] != K.BRIM or self.hat not in PEAKS]


def _at(x, y, z):
    """a point of the head -> the picture"""
    q = TURN @ np.array([x, y, z])
    return np.array([CX + q[0] * S, CY - q[1] * S])


ICE = 176, 208, 240


def _cold(i):
    """their colours: nobody's hat but the kit's own (bare heads) is that blue, and there it's ice (src/ev_dive.s does the same)"""
    c = colours(i).copy()
    if C.CAST[i].hat is None:
        c[K.C1] = ICE
    return c


def _ice(i, other):
    """the slot of theirs for ice and wet, if there is one"""
    k = _near(i, ICE, but=(K.S1, K.S2, K.S3, K.S4, K.WHITE))
    return k if ((_cold(i)[k].astype(int) - ICE) ** 2).sum() < 52 ** 2 else other


def _near(i, want, but=(), least=0):
    """the slot of theirs that's nearest a colour"""
    p = _cold(i).astype(int)
    d = ((p - np.array(want)) ** 2).sum(1)
    for k in (0, *but):
        d[k] = 1 << 30
    if least:
        d[((p - p[K.INK]) ** 2).sum(1) < least ** 2] = 1 << 30
    return int(np.argmin(d))


class Paint:
    """shapes with hard edges on a card"""
    def __init__(self, a):
        self.a = a
        self.y, self.x = (np.mgrid[0:64 * SX, 0:64 * SX] + .5) / SX

    def __call__(self, m, c, on=None, k=.5):
        m = m.reshape(64, SX, 64, SX).mean((1, 3)) >= k
        if on is not None:
            m &= on
        self.a[m] = c
        return m

    def ell(self, c, r, turn=0.):
        t = math.radians(turn)
        x, y = self.x - c[0], self.y - c[1]
        return np.hypot((x * math.cos(t) + y * math.sin(t)) / r[0], (y * math.cos(t) - x * math.sin(t)) / r[1])

    def poly(self, p):
        im = Image.new('1', (64 * SX, 64 * SX))
        ImageDraw.Draw(im).polygon([(float(x) * SX, float(y) * SX) for x, y in p], fill=1)
        return np.asarray(im)

    def line(self, p, c, on=None):
        """a pixel wide and never thicker"""
        im = Image.new('1', (64, 64))
        ImageDraw.Draw(im).line([(int(math.floor(x)), int(math.floor(y))) for x, y in p], fill=1)
        m = np.asarray(im)
        m = m & on if on is not None else m
        self.a[m] = c
        return m


def _curve(p, n=8):
    """through the points, smoothly"""
    p = np.array([p[0], *p, p[-1]], float)
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    o = [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(p, p[1:], p[2:], p[3:])]
    return np.concatenate([*o, p[-2:-1]])


# who's who, close to: how big an eye and what colour, how it sits (- droops, + slants), the teeth (gap, big, small), a
# mouth's width
BLUE, GREEN, BROWN, GREY = (84, 132, 208), (92, 148, 96), (140, 84, 52), (120, 128, 152)
CLOSE = [(6.6, BLUE, 0, '', 1.), (6.3, BROWN, 1, 'big', 1.05), (6.2, GREEN, -1, 'gap', .9), (6.9, BROWN, 0, 'small', 1.1), (6.1, BLUE, -1, 'big', 1.1), (6.6, BROWN, 1, '', 1.),
         (6.4, GREEN, 0, 'big', .85), (6.2, GREY, -1, '', .95), (6.9, BLUE, 1, 'gap', 1.05), (6.6, GREEN, 0, 'small', .95), (6.2, BLUE, -1, 'gap', 1.), (6.8, BROWN, 1, '', .9),
         (7.0, GREEN, 0, 'big', .9), (6.4, BLUE, 1, 'small', .9), (6.7, BROWN, -1, 'big', .9), (7.1, BLUE, 1, 'small', .85), (6.5, GREY, -1, 'gap', 1.05), (6.3, BROWN, 0, 'big', 1.),
         (6.8, GREEN, -1, '', 1.05), (6.2, BLUE, 0, 'small', 1.15), (6.9, BROWN, -1, 'gap', 1.), (6.4, GREEN, 1, 'big', 1.05), (6.7, BLUE, -1, '', .95), (6.6, GREEN, 1, 'small', 1.)]


def card(i, n):
    """the reaction, 64 x 64, before anything's dripped on it: 0 the gasp, 1 teeth, 2 teeth the other way and an eye going"""
    w = Cold(C.CAST[i].name)
    w.__dict__.update({k: v for k, v in C.CAST[i].__dict__.items()})
    w.neck, w.hatlift = .50, w.hatlift + (.30 if w.hat in PEAKS else .38)        # (and the hat goes up)
    w.jaw = min(.84, max(.40, .60 + (w.jaw - .60) * 2.1))
    w.long = 1 + (w.long - 1) * 1.5
    w.cold = VERSION
    a = K.head(w, s=S, yaw=12, pitch=3, roll=0, face='cold', W=64, H=64, cx=CX, cy=CY, sun=(.40, .74, .54), line=False).copy()
    R, iris, tilt, teeth, wide = CLOSE[i]
    iris = _near(i, iris, but=(K.INK, K.WHITE, K.S1, K.S2, K.S3), least=50)
    ice = _ice(i, K.S1)
    p = Paint(a)
    skin = np.isin(a, (K.S1, K.S2, K.S3, K.S4))
    furry = np.isin(a, (K.H1, K.H2, K.H3))
    down, wired = w.specs in K_SHADES, w.specs in ('wire', 'frames')
    up = 1.0 if down else 0.
    if w.beard or furry.any():
        _strokes(a, w, skin)

    clear = ~np.isin(a, (K.C1, K.C2, K.C3, K.TRIM)) if w.hat else a >= 0
    # the eyes
    eyes = {}
    for sd in (-1, 1):
        c = _at(sd * .41, .10, .82) - (0, up)
        r = np.array([R * (.90 if sd > 0 else 1.), R * (1.02 if n == 0 else .95)])
        eyes[sd] = c, r
        d = p.ell(c, r)
        p(p.ell(c + (.4, .9), r + 1.5) < 1, K.S3, skin)                 # the socket
        p(p.ell(c, r + .95) < 1, K.S4, skin)
        p((p.ell(c, r + 1.0) < 1) & (p.y < c[1] + .5), K.INK)                 # the lid, heavy on top
        p(d < 1, ice)
        ball = p((d < 1) & (p.ell(c + (.5, 1.7), r) < 1), K.WHITE)
        shut = n == 2 and sd < 0
        q = c + ((.6, .4) if n == 0 else (1.4 * -sd, 1.2))
        qx, qy = int(q[0]) - 2, int(q[1]) - 2
        for v, row in enumerate(('.iii.', 'iiPWi', 'iPPPi', 'iiPii', '.iii.')):
            for u, ch in enumerate(row):
                if ch != '.' and d.reshape(64, SX, 64, SX).mean((1, 3))[qy + v, qx + u] < 1:
                    a[qy + v, qx + u] = {'i': iris, 'P': K.INK, 'W': K.WHITE}[ch]
        if n == 0:                                                   # veins, from the corners in
            e = c + (sd * r[0], 1)
            p.line([e - (sd * .9, 0), e - (sd * 2.4, .9)], K.S3, ball)
            p.line([e + (-sd * 1.4, 2.6), e + (-sd * 2.6, 2.2)], K.S3, ball)
        elif not shut:                                               # screwed up against it, from below
            v = p.y - (c[1] + r[1] * .60 + .05 * (p.x - c[0]) ** 2 * .6)
            p((d < 1) & (v > 0), K.S2)
            p((d < 1) & (np.abs(v - .1) < .5), K.S4)
        if shut:                                                     # (that one's had enough)
            v = p.y - (c[1] + 1.2 + .10 * (p.x - c[0]))
            m = d < 1
            p(m & (v < 0), K.S2)
            p(m & (v < 0) & (p.ell(c + (1.5, -2.2), (3.4, 1.7)) < 1), K.S1)
            p(m & (np.abs(v) < .75), K.INK)
            p.line([c + (-r[0] * .62, -2.6), c + (0, -3.6), c + (r[0] * .55, -2.6)], K.S3, m.reshape(64, SX, 64, SX).mean((1, 3)) > .5)

    # brows, leaving: up in the middle for the gasp, down for the teeth
    br, bd = (K.H2, K.H3) if colours(i)[K.H2].astype(int).sum() > 170 else (K.H3, K.H3)
    for sd in (-1, 1):
        c, r = eyes[sd]
        lean = (2.0 if n == 0 else 2.3) + .6 * tilt
        y0 = c[1] - r[1] - (2.6 if n == 0 else 2.2)
        l = r[0] * .82
        q = _curve([(c[0] - l, y0 + (lean if sd < 0 else -lean) * .8), (c[0], y0 - .9), (c[0] + l, y0 + (-lean if sd < 0 else lean) * .8)])
        t = .8 + .42 * w.brow
        top, bot = q - (0, t), q + (0, t)
        top[[0, -1]] += (0, t * .7)
        m = p(p.poly([*top, *bot[::-1]]), bd, clear)
        p(p.poly([*top, *(q + (0, .25))[::-1]]), br, m)

    # the nose: the first thing to go red
    c = _at(0, -.17, 1.16) + (0, -up * .5)
    k = .85 + .5 * (w.nose - 1) + .15
    b = _at(0, .10, .98)
    p.line([b + (-1.4, 0), c + (-2.4 * k, -2)], K.S3)
    p.line([b + (.3, -1), c + (.2, -2.8 * k)], K.S1)
    ball = p(p.ell(c, (3.7 * k, 3.1 * k)) < 1, K.S4)
    p(p.ell(c + (.3, -.5), (3.2 * k, 2.6 * k)) < 1, K.S3, ball)
    p(p.ell(c + (.9, -1.0), (2.1 * k, 1.6 * k)) < 1, K.S2, ball)
    p(p.ell(c + (1.2, -1.3), (1.1, .9)) < 1, K.S1 if not _pale(w) else K.WHITE, ball)

    # the mouth
    c = _at(.0, -.70, .88) + (0, up * 1.3)
    if n == 0:
        rx, ry = 5.4 * wide, 5.6 if not down else 4.9
        m = p.ell(c, (rx, ry)) + .07 * np.sign(p.y - c[1]) * ((p.x - c[0]) / rx) ** 2
        p(p.ell(c + (0, .6), (rx + 1.1, ry + 1.2)) < 1, K.S3, furry | skin)
        p(m < 1, K.INK)
        hole = m < .80
        p(hole & (p.ell(c + (.3, ry * .74), (rx * .72, ry * .52)) < 1), K.S4)
        p(hole & (p.ell(c + (.5, ry * .80), (rx * .52, ry * .34)) < 1), K.S3)
        p(hole & (p.y < c[1] - ry * .34), K.WHITE)
        yy = c[1] - ry * .34
        if teeth == 'gap':
            p(hole & (p.y < yy) & (np.abs(p.x - c[0]) < .5), K.INK)
        for t in {'big': (0,), 'small': (-2, 0, 2)}.get(teeth, ()):
            p(hole & (p.y < yy) & (np.abs(p.x - c[0] - t - .2) < .5), ice)
    else:
        W, H = 7.4 * wide * (.88 if w.jaw < .5 else 1), 3.2 if teeth == 'small' else 3.8
        c = np.floor(c) + (0 if w.jaw > .5 else -1, .5)                 # corners down, and it won't keep still
        x, y = p.x - c[0], p.y - c[1] - .020 * (p.x - c[0]) ** 2 + .3
        q = np.hypot(np.maximum(np.abs(x) - W + 2, 0), np.maximum(np.abs(y) - H + 2, 0)) - 2
        p(q < 1.9, K.S3, furry | skin)
        p(q < 1.0, K.INK)
        t = p(q < 0, K.WHITE)
        g = 4. if teeth == 'big' else 3.
        o = 0 if n == 1 else 1
        p((np.abs((x + 50 * g + (g / 2 if teeth in ('', 'big') else 1. if teeth == 'small' else 0)) % g - g / 2) < .5) & (y < 0), ice, t)
        p((np.abs((x + 50 * g + g / 2 + (1 if n == 1 else -1)) % g - g / 2) < .5) & (y > 0), ice, t)
        z = np.where(np.floor((x + 40.) / 2) % 2 == o, .55, -.55)
        p(np.abs(y - z) < .5, K.INK, t)
        if teeth == 'gap':
            p((np.abs(x) < .5) & (y < 0) & (y > -H), K.INK, t)
        for sd in (-1, 1):                                           # what it does to the cheeks
            e = c + (sd * (W + 2.2), -1.6)
            p.line([e + (0, -1.6), e + (sd * .8, 0), e + (sd * .2, 2.4)], K.S3 if sd > 0 else K.S4, skin & ~furry)

    if wired:
        _frames(p, i, w, eyes)
    if down:
        _slid(p, i, w, _at(0, -.30, 1.2) + (0, -.4))
    if w.hat in PEAKS:
        _peak(p, w, skin | furry)
    return K.ink(a)


def _strokes(a, w, skin):
    """hair and beard, combed: a lit strand in the shade, a dark one in the light, and no edge ruled with a ruler"""
    fur = np.isin(a, (K.H1, K.H2, K.H3))
    b = a.copy()
    cx, cy = _at(0, -.62, .86)
    for k, (gx, gy) in enumerate((x, y) for y in range(8, 60, 4) for x in range(8, 58, 5)):
        j = (gx * 7 + gy * 13 + k * 5) % 11
        x, y = gx + j % 4, gy + j % 3
        beard = y > 38
        dx = np.sign(x - cx) * (.34 if beard else .7) if abs(x - cx) > 5 else 0
        ln = 3 + j % 2
        P = [(int(round(x + dx * t)), y + t) for t in range(ln)]
        if not all(0 <= u < 64 and v < 60 and fur[v, u] for u, v in P):
            continue
        c = b[P[1][1], P[1][0]]
        c = {K.H1: K.H2, K.H2: K.H3 if j % 2 else K.H1, K.H3: K.H2}[c]
        for u, v in P:
            a[v, u] = c
    for y in range(6, 60):                      # the edge
        for x in range(4, 60):
            if skin[y, x] and fur[y + 1, x] and y > 36 and (x * 5 + y * 3) % 7 < 3:
                a[y, x] = b[y + 1, x]
            if skin[y, x] and fur[y - 1, x] and y < 34 and (x * 3 + y) % 5 < 2:
                a[y, x] = b[y - 1, x]


def _frames(p, i, w, eyes):
    """glasses that have held, just"""
    q = []
    for sd in (-1, 1):
        c, r = eyes[sd]
        c = c + (0, .5 + .5 * sd)
        sq = 3.2 if w.specs == 'frames' else 2.2
        d = lambda g: (np.abs((p.x - c[0]) / (r[0] + g)) ** sq + np.abs((p.y - c[1]) / (r[1] + g - .4)) ** sq) < 1
        ring = d(2.1) & ~d(.9)
        p(ring, K.LENS, k=.45)
        q.append(c)
    a, b = q
    ra, rb = eyes[-1][1][0], eyes[1][1][0]
    p.line([a + (ra + 1.6, -1.6), b - (rb + 1.6, 2.2)], K.LENS)
    for c, r in ((a, ra), (b, rb)):              # light down the glass
        p.line([c + (r - 1.2, -r + .8), c + (r - 3.2, -r + 2.8)], K.GLINT if w.specs == 'frames' else K.WHITE)


def _slid(p, i, w, c):
    """sunglasses on the tip of a nose, one side lower than the other"""
    t = math.radians(9)
    x, y = p.x - c[0], p.y - c[1]
    x, y = x * math.cos(t) - y * math.sin(t), y * math.cos(t) + x * math.sin(t)
    hw, hh, sq, gap = {'sport': (6.4, 3.0, 2.3, 1.3), 'big': (6.0, 4.0, 2.4, 1.2), 'visor': (6.9, 3.4, 3.2, .6), 'shades': (5.8, 3.3, 3.6, 1.4)}[w.specs]
    top = 0
    for sd in (-1, 1):
        s = hw * (1. if sd < 0 else .90)
        cx, cy = sd * (gap + s), .3
        u, v = (x - cx) / s, (y - cy) / hh
        if w.specs in ('sport', 'visor'):
            v = v + .16 * sd * u                                  # swept up at the ends
        if w.specs in ('big', 'shades'):
            u = u * (1 + .14 * np.clip(v, -1, 1))                          # narrower below
        d = (np.abs(u) ** sq + np.abs(v) ** sq) ** (1 / sq)
        p(d < 1 + .9 / hh, K.INK)
        lens = p(d < 1 - .15 / hh, K.LENS)
        e = x - cx + (y - cy) * .8
        p(np.abs(e + s * .28) < .95, K.GLINT, lens)
        p((np.abs(e - s * .22) < .5), K.GLINT, lens)
        yy, xx = np.nonzero(lens)
        k = np.argmin(xx * 1. + yy * 1.6)
        p.a[yy[k], xx[k]] = K.WHITE
        out = np.array([c[0] + (cx + sd * s) * math.cos(t) + (cy - 1) * math.sin(t), c[1] - (cx + sd * s) * math.sin(t) + (cy - 1) * math.cos(t)])
        ear = _at(sd * .92 * w.wide, .06, .0)
        p.line([out, ear], K.INK, p.a > 0)
    p((np.abs(x) < gap + 1.2) & (np.abs(y + hh * .52) < .62), K.INK)            # the bridge


def _peak(p, w, below):
    """the peak of a cap, end on: the top of it, its lip, the dark underneath, and its shadow on the forehead"""
    c = _at(0, .33 + w.hatlift, 1.35)
    hw = {'army': 14.6, 'trucker': 16.4}.get(w.hat, 15.6) * w.wide
    u = (p.x - c[0]) / hw
    g = np.sqrt(np.clip(1 - u ** 2, 0, 1))
    y = p.y - c[1] - 3.6 * u ** 2
    on = np.abs(u) < 1
    p(on & (y > 0) & (y < 5.2 * g ** .6), K.S3, np.isin(p.a, (K.S1, K.S2)))
    hi, lo = -4.2 * g, 2.3 * g ** .5
    if w.hat != 'army':                         # the seam up the front, and the button
        q = _curve([_at(0, 1.27 + w.hatlift, -.1), _at(0, 1.02 + w.hatlift, .66), _at(0, .60 + w.hatlift, .98)])
        for k in (K.C1, K.C2):
            p.line(q, k + 1, p.a == k)
    p(on & (y > hi - 1.1) & (y < lo + .9), K.INK)
    p(on & (y > .3) & (y < lo - .1), K.C3)
    m = p(on & (y > hi) & (y < .3), K.C2)
    p((y < -1.0) & (u > -.45) & (u < .96), K.C1, m)
    if w.trim != K.Who.base['trim'] and w.hat == 'cap':
        p(np.abs(y + .1) < .5, K.TRIM, m)


def snapshot(i, n):
    """64 x 64: the reaction with a night behind it, a white border, and the pond still running off it"""
    a = card(i, n)
    y, x = np.mgrid[0:64, 0:64] + .5
    ice = _ice(i, K.WHITE)
    ray = _near(i, (52, 60, 132), but=(K.S1, K.S2, K.S3, K.WHITE, ice), least=62)
    m = min(n, 1)                               # (2 is 1 with one thing changed: it packs down to nothing)
    t = np.arctan2(y - 34, x - 32) + m * .23
    o = np.where(np.sin(t * 9) > .1, ray, K.INK)
    o = np.where(a > 0, a, o)
    on = np.pad(a > 0, 1)                       # a line of frost right round, unbroken: a black beard's no good on a black night
    r = [on[1 + v:65 + v, 1 + u:65 + u] for u in (-1, 0, 1) for v in (-1, 0, 1)]
    o[np.any(r, 0) & (a == 0)] = ice
    soft = np.isin(a, (K.S1, K.S2, K.S3, K.S4, K.H1, K.H2, K.H3))
    who = C.CAST[i]

    wet = _near(i, (150, 184, 226), but=(K.S1, K.S2, K.S3, K.S4, K.WHITE))
    if ((_cold(i)[wet].astype(int) - (150, 184, 226)) ** 2).sum() > 60 ** 2:
        wet = K.WHITE

    def drop(px, py):                           # a bead of it on its way down, light in it
        if soft[py - 3:py + 4, px - 2:px + 3].sum() < 34:
            return False
        for v, row in enumerate(('..W..', '..Wd.', '.WWid', '.Wiid', '..dd.')):
            for u, ch in enumerate(row):
                if ch != '.':
                    o[py - 2 + v, px - 2 + u] = {'W': K.WHITE, 'i': wet, 'd': K.S4}[ch]
        return True
    for cols, y0 in (((18, 19, 20, 17, 21, 22), 42 + m * 3), ((48, 47, 49, 46, 45), 41 + m * 4)):
        any(drop(px, py) for py in (y0, y0 + 1, y0 + 2, y0 - 1, y0 - 2) for px in cols)

    def icicles(of, cols, top=0):               # off the edge of a hat, off the end of a beard
        for k, px in enumerate(cols):
            c = np.nonzero(of[:, px])[0]
            if not len(c) or not top <= c[-1] < 58:
                continue
            v = int(c[-1]) + 1
            v += a[v, px] == K.INK
            n = (4, 2, 3, 5, 2)[(k + i) % 5]
            if v + n < 60 and all(soft[u, px] or not a[u, px] for u in range(v, v + n)):
                o[v:v + n, px] = K.WHITE
                o[v + n - 1, px] = ice
                if n > 3 and (soft[v, px + 1] or not a[v, px + 1]):
                    o[v:v + 2, px + 1] = ice
    if who.hat not in (None, 'bandana', 'back', 'beanie'):
        icicles(np.isin(a, (K.C1, K.C2, K.C3, K.TRIM)) & (y < 36), (7, 10, 14, 17, 20, 51, 54, 57))
    if who.beard:
        icicles(np.isin(a, (K.H1, K.H2, K.H3)), (22, 26, 29, 35, 38, 42, 45), 48)
    e = np.minimum(np.minimum(x, 64 - x), np.minimum(y, 64 - y))
    o[e < 4] = K.INK
    o[(e > 1) & (e < 3)] = K.WHITE
    return o.astype(np.uint8)


def _snap(j):
    return snapshot(*j)


def snapshots(n):
    """{(who, k): card}, k < n"""
    jobs = [(i, k) for i in range(N) for k in range(n)]
    os.makedirs(K.CACHE, exist_ok=True)
    with ProcessPoolExecutor() as ex:
        return dict(zip(jobs, ex.map(_snap, jobs, chunksize=4)))


VERSION = K.hashlib.md5(open(__file__, 'rb').read()).hexdigest()
