"""Heads for the cast. A person is modelled once, as a few round solids (skull, jaw, nose, hair, hat, beard,
glasses), and looked at from wherever an event needs them: any turn, nod or tilt, any size. Every surface is lit in
flat steps by one sun, boiled down to pixels by a vote and inked. No photographs in here: a head is a list of numbers.

    head(who, s, yaw, pitch, roll, face, ...) -> (h, w) array of palette slots, and where the neck's pin landed

Space: x to the viewer's right when the head looks at you, y up, z out of the face. The skull is about 2 wide.

Slots (every head has a palette to itself):
    1 ink   2 3 4 5 skin, light to deep   6 7 8 hair   9 10 11 hat   12 trim   13 lens   14 white   15 lens glint"""
import hashlib
import math
import os
import pickle

import numpy as np

INK, S1, S2, S3, S4, H1, H2, H3, C1, C2, C3, TRIM, LENS, WHITE, GLINT = range(1, 16)
W1, W2, W3, V1, V2, V3, U1 = range(16, 23)      # clothes, for the portraits: cloth, second cloth, a dab of something
SKIN, HAIR, HAT, BRIM, BEARD, SHADES, BAND, BUST, WIRE, KNOT, LINING = range(11)
SS = 6


def _ell(p, c, r):
    q = [(p[i] - c[i]) / r[i] for i in range(3)]
    k0 = np.sqrt(q[0] ** 2 + q[1] ** 2 + q[2] ** 2) + 1e-6
    k1 = np.sqrt((q[0] / r[0]) ** 2 + (q[1] / r[1]) ** 2 + (q[2] / r[2]) ** 2) + 1e-6
    return k0 * (k0 - 1) / k1


def _cap(p, a, b, ra, rb=None):
    rb = ra if rb is None else rb
    ab = [b[i] - a[i] for i in range(3)]
    n = sum(v * v for v in ab)
    t = np.clip(sum((p[i] - a[i]) * ab[i] for i in range(3)) / n, 0, 1)
    return np.sqrt(sum((p[i] - a[i] - t * ab[i]) ** 2 for i in range(3))) - (ra + (rb - ra) * t)


def _su(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def _sx(a, b, k):
    return -_su(-a, -b, k)


def _lump(p, f, a):
    return a * np.sin(f * p[0] + 1.3) * np.sin(f * p[1] + .4) * np.sin(f * p[2] + 2.1)


class Who:
    """the numbers for one person; anything not said is ordinary"""
    base = dict(wide=1.0, long=1.0, jaw=.60, chin=.0, nose=1.0, ears=1.0, neck=.52,
                hair='short', hat=None, beard=None, specs=None, brow=1.0, eyes=1.0, look='grin', cheek=0, hatlift=.07,
                skin=('#fcd8b4', '#f0b48c', '#c87c5c', '#8c4838'), hairc=('#7c5840', '#50342c', '#2c1c1c'),
                hatc=('#7090d0', '#3c5ca8', '#243870'), trim='#f0e8d8', wear='tee', cloth=('#e8e4e0', '#b8b0b0', '#787080'), cloth2=('#e8e4e0', '#b8b0b0', '#787080'), dab='#d03838', build=1.0, lens='#241c34', glint='#8c7cc0', white='#fcf8f0', ink='#1c1420')

    def __init__(self, name, **k):
        assert not set(k) - set(self.base), set(k) - set(self.base)
        self.__dict__.update(self.base, **k)
        self.name = name

    def key(self):
        return repr(sorted((k, v) for k, v in self.__dict__.items() if k not in ('name', 'cloth', 'cloth2', 'dab', 'skin', 'hairc', 'hatc', 'trim', 'lens', 'glint', 'white', 'ink')))

    def palette(self):
        h = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
        return [(0, 0, 0), h(self.ink), *map(h, self.skin), *map(h, self.hairc), *map(h, self.hatc), h(self.trim), h(self.lens), h(self.white), h(self.glint), *map(h, self.cloth), *map(h, self.cloth2), h(self.dab)]

    # ------------------------------------------------ the solids: [(part, distance)]
    def skull(self, p):
        w, l = self.wide, self.long
        a = _ell(p, (0, .16, -.08), (.90 * w, .98, 1.0))
        b = _ell(p, (0, -.52 * l - self.chin * .3, .14), (self.jaw * w + .10, .62 * l + self.chin * .3, .72))
        return _su(a, b, .34)

    def solids(self, p, bust=False):
        x, y, z = p
        ax = np.abs(x)
        q = (ax, y, z)
        w = self.wide
        sk = self.skull(p)
        n = self.nose
        d = _su(sk, _cap(p, (0, .06, .88), (0, -.20 * n, 1.06 + .14 * n), .08, .165 * (.5 + .5 * n)), .10)
        d = np.minimum(d, _ell(q, (.93 * w, -.04, -.08), (.13, .25 * self.ears, .20)))
        d = _su(d, _cap(p, (0, -.7, -.22), (0, -2.1, -.34), self.neck), .16)
        o = [(SKIN, d)]
        if bust:
            o += self.bust_(p, q)
        o += [(k, np.maximum(v, self.tuck_(p)) if k == HAIR else v) for k, v in self.hair_(p, q, sk)] + self.beard_(p, q, sk) + self.specs_(p, q, sk) + self.hat_(p, q, sk)
        return o

    def bust_(self, p, q):
        x, y, z = p
        ax = q[0]
        y = y - .34
        p, q = (x, y, z), (ax, y, z)
        b = self.build
        body = _su(_cap(q, (.0, -2.02, -.36), (1.36 * b, -2.42, -.38), .58, .56), _ell(p, (0, -3.5, -.30), (1.62 * b, 1.7, .95)), .3)
        body = _su(body, _cap(q, (1.36 * b, -2.42, -.38), (1.62 * b, -3.9, -.30), .56, .46), .1)
        w = self.wear
        ring = lambda R, r, cy, cz, tip: np.sqrt((np.sqrt(x ** 2 + ((z - cz) * 1.05) ** 2) - R) ** 2 + (y - cy - tip * (z - cz)) ** 2) - r
        hole = _ell(p, (0, -1.52, .10), (.74, .55, .86)) if w in ('tee', 'tank') else _ell(p, (0, -1.6, .34), (.50, .62, .86))
        if w == 'tank':
            hole = np.minimum(hole, 1.02 * b - ax)
            hole = np.minimum(hole, _ell(p, (0, -1.6, .3), (.72, .80, 1.1)))
        o = [(BUST, _sx(body, -hole, .05))]
        if w in ('tank', 'tee', 'towel'):
            o.append((SKIN, body + .05))
        if w == 'towel':
            o = [(SKIN, body), (BUST, _sx(_su(ring(.86, .30, -1.72, -.30, -.42), _cap(q, (.70, -2.0, .42), (.86, -4.2, .62), .34, .36), .3), -9 + 0 * x, .05))]
        if w in ('hoodie', 'zip', 'plainhood'):
            o.append((BAND + 20, ring(.80, .30, -1.62, -.42, -.34)))
            if w != 'plainhood':
                o.append((BAND + 20, _cap(q, (.46, -1.86, .34), (.14, -2.24, .58), .22, .10)))
            if w != 'plainhood':
                o.append((BAND + 21, _cap(q, (.30, -2.02, .60), (.34, -2.92, .72), .045)))
        if w in ('shirt', 'open'):
            o.append((BAND + 20, np.minimum(_cap(q, (.62, -1.36, -.20), (.44, -1.86, .50), .16, .13), _cap(q, (.44, -1.80, .52), (.60, -2.12, .56), .13, .06))))
        if w in ('shell', 'fleece', 'vest'):
            o.append((BAND + 20, np.maximum(ring(.66, .20, -1.50, -.12, -.30), .30 - np.maximum(ax, .9 - z) * 1.0)))
        return o

    def tuck_(self, p):
        """under a hat there's no hair to see"""
        x, y, z = p
        if not self.hat:
            return np.full(x.shape, -9.)
        if self.hat == 'back':
            return y - .40 + .06 * z
        return y - self.hatlift - .36 - .06 * z

    def hair_(self, p, q, sk):
        x, y, z = p
        ax = q[0]
        h = self.hair
        # the hairline: high in front, round the ear, down to the nape
        line = np.where(z > .1, .40 + .28 * np.clip(z - .1, 0, 1), .40 - 1.0 * np.clip(.1 - z, 0, 1.1))
        side = np.maximum(line - y, 0)
        o = []
        if h == 'bald':
            return []
        t = {'buzz': .035, 'short': .09, 'crop': .07, 'mop': .17, 'curly': .20, 'wet': .10}.get(h, .10)
        shell = sk - t
        if h in ('short', 'crop', 'buzz', 'wet', 'mop', 'curly'):
            burn = np.where((np.abs(z + .02) < .17) & (y > -.12), 0., 1.)          # sideburns
            cut = np.minimum((line - y) * .8, np.maximum(-.12 - y, np.abs(z - .04) - .15))
            if h == 'mop':
                front = .52 + .10 * np.sin(5 * x + 1) - .12 * x
                cut = np.minimum(cut, np.where(z > .1, front - y, 9))
                shell = _su(shell, _ell(p, (.05, .92, .12), (.82, .36, .86)), .2) + _lump(p, 6.5, .06)
            if h == 'curly':
                shell = shell + _lump(p, 8.5, .10)
            if h == 'wet':
                shell = _su(shell, _cap(p, (-.35, .95, .55), (.32, .52, 1.0), .15, .09), .12)
                shell = _su(shell, _cap(p, (-.55, .85, .55), (-.58, .42, .86), .13, .07), .10)
                shell = _su(shell, _cap(p, (.45, .95, .40), (.66, .50, .70), .14, .07), .10)
            if h == 'short':
                shell = _su(shell, _ell(p, (0, .98, .35), (.62, .22, .55)), .22)
            o.append((HAIR, _sx(shell, cut, .05)))
        if h in ('bun', 'topknot', 'ponytail'):
            o.append((HAIR, _sx(sk - .09, (line - y) * .8, .05)))
            if h == 'bun':
                o.append((HAIR, _ell(p, (-.10, 1.24, -.50), (.47, .33, .40)) + _lump(p, 9, .06)))
                o.append((HAIR, _cap(p, (-.42, 1.32, -.40), (-.70, 1.40, -.40), .08, .04)))
                o.append((HAIR, _cap(p, (.20, 1.42, -.40), (.36, 1.60, -.44), .08, .04)))
                o.append((HAIR, _cap(q, (.88, .30, .22), (.92, -.42, .14), .07, .03)))
            if h == 'topknot':
                o.append((HAIR, _ell(p, (.05, 1.32, -.30), (.44, .34, .40)) + _lump(p, 9, .06)))
                o.append((HAIR, _cap(q, (.84, .30, .30), (.94, -.55, .20), .07, .03)))
            if h == 'ponytail':
                o.append((HAIR, _su(_cap(p, (0, .34, -1.0), (0, .30, -1.52), .20, .24), _cap(p, (0, .30, -1.50), (.05, -.72, -1.62), .25, .07), .15) + _lump(p, 8, .03)))
                o.append((HAIR, _cap(q, (.86, .30, .20), (.93, -.30, .14), .07, .03)))
        if h in ('bob', 'long'):
            low = -.78 if h == 'bob' else -1.75
            v = _ell(p, (0, .14, -.20), (1.10 * self.wide, 1.12, 1.10))
            v = _su(v, _cap(q, (.70, -.2, -.36), (.76, low + .2, -.30), .40, .34 if h == 'bob' else .24), .25)
            if h == 'long':
                v = _su(v, _cap(p, (0, -.2, -.72), (0, low + .2, -.62), .46, .34), .3)
            face = np.maximum(np.maximum(ax - .74, y - (.27 + .04 * np.sin(11 * x) if h == 'bob' else .56)), .20 - z)           # what the hair leaves open
            o.append((HAIR, _sx(_sx(v, -face, .06), low - y, .05)))
        return o

    def beard_(self, p, q, sk):
        x, y, z = p
        ax = q[0]
        b = self.beard
        if not b:
            return []
        t = {'full': .10, 'big': .24, 'goatee': .07, 'trim': .045}[b]
        if b == 'goatee':
            reg = np.minimum(np.maximum(np.maximum(ax - .36, y + .42), .3 - z), np.maximum(np.maximum(ax - .42, np.abs(y + .42) - .075), .3 - z))
            shell = _su(sk, _ell(p, (0, -.96 * self.long, .62), (.30, .24, .26)), .15) - t
        else:
            top = np.where(z > .42, -.34 - .22 * np.clip((ax - .25) * 1.4, 0, .5) + .30 * np.clip(ax - .52, 0, .5) * 2, -.02 + .5 * np.clip(.05 - z, 0, 1) * -2)
            reg = np.maximum(y - top, -.22 - z)
            shell = sk - t
            if b == 'big':
                shell = _su(shell, _ell(p, (0, -1.02 * self.long, .42), (.62, .52, .50)), .25) + _lump(p, 9, .035)
        return [(BEARD, _sx(shell, reg, .05))]

    def specs_(self, p, q, sk):
        x, y, z = p
        ax = q[0]
        g = self.specs
        if not g:
            return []
        if g == 'up':                                                    # pushed up into the hair
            band = np.maximum(np.maximum(np.abs(y - .86 + .30 * (z - .5)) - .13, .15 - z), ax - .74)
            return [(SHADES, _sx(sk - .24, band, .03))]
        if g == 'wire' or g == 'frames':
            return [(WIRE, np.maximum(sk - .045, np.maximum(np.maximum(np.maximum(np.abs(y - .14) - .04, -.02 - z), .62 - ax), z - .60)))]
        hi, lo, wd = {'sport': (.27, -.10, .95), 'big': (.30, -.18, .86), 'visor': (.34, -.24, .98), 'shades': (.26, -.12, .84)}[g]
        lo = lo + .10 * np.clip(1 - ax * 3.2, 0, 1)                       # the bridge
        band = np.maximum(np.maximum(y - hi, lo + .16 * np.clip(ax - .55, 0, 1) - y), np.maximum(ax - wd, .16 - z))
        lens = _sx(_su(sk, _ell(p, (0, .08, .62), (.80, .30, .42)), .1) - .07, band, .03)
        arm = np.maximum(sk - .06, np.maximum(np.maximum(np.abs(y - .15) - .055, -.05 - z), z - .3))
        return [(SHADES, lens), (WIRE, arm)]

    def hat_(self, p, q, sk):
        x, y, z = p
        ax = q[0]
        h = self.hat
        if not h:
            return []
        y = y - self.hatlift
        p = (x, y, z)
        w = self.wide
        if h in ('cap', 'back', 'trucker'):
            zz = z if h != 'back' else -z - .16
            c = _ell((x, y, zz), (0, .30, -.10), (1.03 * w, .98 if h != 'trucker' else 1.08, 1.10))
            c = _sx(c, .30 + .06 * zz - y, .04)
            yb = y + .22 * ax ** 2 + .12 * np.clip(zz - .8, 0, 2) ** 2
            b = _ell((x, yb, zz), (0, .37, 1.02), (.74 * w, .075, .86))
            b = np.maximum(b, .55 - zz)
            o = [(HAT, c), (BRIM, b), (KNOT, _ell(p, (0, 1.27 if h != 'trucker' else 1.36, -.10), (.09, .06, .09)))]
            if h == 'back':                                               # the gap over the strap, and hair out of it
                o.append((HAIR, _ell(p, (0, .50, .99), (.34, .14, .12))))
                o.append((HAIR, _cap(p, (-.05, 1.12, .42), (.12, 1.42, .55), .16, .05)))
            return o
        if h == 'army':
            c = np.maximum(_ell(p, (0, .30, -.08), (1.03 * w, 1.9, 1.09)), y - 1.16 + .10 * z)
            c = _sx(c, .30 + .04 * z - y, .05) - .02
            yb = y + .20 * ax ** 2 + .16 * np.clip(z - .8, 0, 2)
            b = np.maximum(_ell((x, yb, z), (0, .36, .98), (.72, .075, .66)), .5 - z)
            return [(HAT, c), (BRIM, b)]
        if h in ('straw', 'bush', 'bucket', 'fedora', 'sun'):
            R, dr, top, cy = {'straw': (1.80, .16, .86, .52), 'bush': (1.78, -.13, .74, .48), 'bucket': (1.62, .30, .72, .46),
                              'fedora': (1.50, .05, .80, .48), 'sun': (1.6, .24, .80, .48)}[h]
            r2 = x ** 2 + z ** 2
            if h == 'bush':
                yb = y - .26 * np.clip(ax - .95, 0, 1.2) ** 1.6 + .20 * np.clip(np.abs(z) - .9, 0, 1.2) ** 1.6
            else:
                yb = y + dr * np.clip(np.sqrt(r2) - .9, 0, 2) ** (1.4 if h != 'straw' else 2)
            brim = _ell((x, yb, z), (0, cy, -.02), (R, .085, R * 1.02))
            c = _ell(p, (0, cy, -.06), (1.02 * w, top + .18, 1.08))
            if h in ('bucket', 'straw'):                                  # flatter tops
                c = _sx(c, y - cy - top * .92, .16)
            if h in ('fedora', 'bush'):                                   # the pinch
                c = _sx(c, -_ell(p, (0, cy + top + .22, .10), (.26, .30, 1.0)), .14)
            c = _sx(c, cy - y, .02)
            band = np.maximum(_ell(p, (0, cy, -.06), (1.05 * w, top + .22, 1.11)), np.maximum(cy - y, y - cy - .24))
            return [(HAT, c), (BRIM, brim), (BAND, band)]
        if h == 'beanie':
            c = _su(_ell(p, (0, .34, -.12), (1.05 * w, 1.04, 1.12)), _ell(p, (0, 1.30, -.28), (.34, .30, .34)), .3)
            c = _sx(c, .30 - .16 * z - y + .10, .04)
            cuff = np.maximum(_ell(p, (0, .30, -.12), (1.13 * w, 1.10, 1.20)), np.maximum(.24 - .16 * z - y + .06, y - .66 + .16 * z))
            return [(HAT, c), (BAND, cuff)]
        if h == 'bandana':
            c = _sx(_ell(p, (0, .24, -.12), (1.0 * w, .96, 1.10)), .34 - .10 * z - y, .04)
            k = np.minimum(_ell(p, (0, .22, -1.22), (.17, .15, .16)), np.minimum(_cap(p, (.03, .2, -1.25), (.30, -.36, -1.42), .13, .05), _cap(p, (-.03, .2, -1.25), (-.22, -.46, -1.36), .13, .05)))
            return [(HAT, c), (KNOT, k)]
        if h == 'camo':                                                   # a camo cap with the hood shoved back behind it
            c = _sx(_ell(p, (0, .30, -.10), (1.03 * w, .98, 1.10)), .30 + .06 * z - y, .04)
            yb = y + .22 * ax ** 2 + .12 * np.clip(z - .8, 0, 2) ** 2
            b = np.maximum(_ell((x, yb, z), (0, .37, 1.02), (.74 * w, .075, .86)), .55 - z)
            hood = _ell(p, (0, .42, -.52), (1.12 * w, 1.10, .98))
            hood = np.maximum(hood, np.maximum(z - .20 - .35 * np.clip(y, -1, 1), -.62 - y))
            return [(HAT, c), (BRIM, b), (BAND, hood)]
        if h == 'hood':
            c = _su(_ell(p, (0, .20, -.20), (1.18 * w, 1.22, 1.20)), _cap(p, (0, -.6, -.5), (0, -1.5, -.5), .8, .9), .4)
            open_ = np.maximum(_ell((x, y, z * .4), (0, .0, .42), (.86, 1.0, .5)), .12 - z)
            return [(HAT, _sx(c, -open_, .06))]
        raise KeyError(h)


# ------------------------------------------------------------------ the camera
def _rot(yaw, pitch, roll):
    a, b, c = (math.radians(v) for v in (yaw, pitch, roll))
    Y = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    X = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Z @ X @ Y


def _field(who, P, bust=False):
    o = who.solids((P[0], P[1], P[2]), bust)
    d = np.stack([v for _, v in o])
    i = d.argmin(0)
    return d.min(0), np.array([k for k, _ in o])[i]


def _march(who, O, D, far=6.2, steps=46, eps=.006, bust=False):
    n = O.shape[1]
    t = np.zeros(n)
    hit = np.zeros(n, bool)
    part = np.zeros(n, int)
    live = np.arange(n)
    for _ in range(steps):
        d, k = _field(who, O[:, live] + D[:, None] * t[live], bust)
        got = d < eps
        hit[live[got]] = True
        part[live[got]] = k[got]
        t[live] += np.where(got, 0, np.clip(d * .82, .004, .6))
        live = live[~got & (t[live] < far)]
        if not len(live):
            break
    return hit, t, part


# ------------------------------------------------------------------ faces: what's painted on the front of the head
def _dark(c):
    return sum(int(c[i:i + 2], 16) for i in (1, 3, 5)) < 300


def _face(who, x, y, face, s):
    """-> slot to paint at (x, y) of the face, 0 for none"""
    o = np.zeros(x.shape, int)
    ax = np.abs(x)
    ex, ey = .37, .06
    e = who.eyes * (.84 if who.specs in ('wire', 'frames') and s > 10 else 1)
    shades = who.specs in ('sport', 'big', 'visor', 'shades')
    lid = face in ('blink', 'happy', 'shut', 'yell2')
    if not shades:
        if lid:
            up = face != 'blink'
            v = y - ey - (.10 - 1.9 * (ax - ex) ** 2 if up else -.06 + 1.9 * (ax - ex) ** 2)
            o[(np.abs(v) < .058) & (np.abs(ax - ex) < .20)] = INK
        else:
            r = ((ax - ex) / (.185 * e)) ** 2 + ((y - ey) / (.205 * e)) ** 2
            o[r < 1] = WHITE
            wide = face in ('gulp', 'ow', 'oh')
            px = 0 if wide else .05
            r = ((x - np.sign(x) * ex - px) / (.105 * e * (.72 if wide else 1))) ** 2 + ((y - ey + .01) / (.165 * e * (.62 if wide else 1))) ** 2
            o[r < 1] = INK
            o[(((ax - ex) / (.20 * e)) ** 2 + ((y - ey) / (.225 * e)) ** 2 < 1.18) & (y > ey + .13 * e)] = INK
        lift = {'yell': .07, 'gulp': .12, 'ow': -.03, 'oh': .13, 'grin': .03, 'laugh': .08}.get(face, 0)
        slope = {'ow': .35, 'flat': .10, 'gulp': -.3, 'oh': -.2, 'mad': .5}.get(face, -.12)
        b = y - (.375 + lift + (.03 if who.specs in ('wire', 'frames') else 0)) - slope * (ax - ex) + .7 * (ax - ex) ** 2
        o[(np.abs(b) < .052 * who.brow) & (np.abs(ax - ex) < .23)] = H3
        if who.specs in ('wire', 'frames'):
            q = np.maximum(np.abs(ax - .39) - .27, np.abs(y - .04) - .23)
            t = .5 / s
            if s > 10:
                o[(np.abs(q) < t) | ((np.abs(y - .12) < t) & (ax < .14))] = LENS
            else:                                                       # too small for a ring: the top bar and the corners
                o[((np.abs(y - .27) < t) & (ax < .68)) | ((np.abs(ax - .66) < t) & (y < .27) & (y > -.06))] = LENS
    m = -.50
    c = x - .03
    lip = S3 if who.beard and _dark(who.hairc[0]) else INK
    if face in ('grin', 'happy'):
        k = 1.0 * c * c
        top, bot = m + .02 + k, m - .20 + 1.9 * c * c
        o[(y < top + .055) & (y > bot - .055) & (np.abs(c) < .37)] = INK
        o[(y < top - .015) & (y > bot + .015) & (np.abs(c) < .31)] = WHITE
    elif face in ('smile', 'blink', 'shut'):
        k = m - .10 + .95 * c * c
        o[(np.abs(y - k) < .05) & (np.abs(c) < .34)] = lip
    elif face == 'smirk':
        k = m - .08 + .32 * c + .5 * c * c
        o[(np.abs(y - k) < .05) & (c > -.22) & (c < .34)] = lip
    elif face == 'flat':
        o[(np.abs(y - m + .04 + .04 * np.sin(5 * x)) < .05) & (np.abs(c) < .27)] = lip
    elif face in ('yell', 'laugh', 'yell2'):
        if s > 10:
            r = (c / .34) ** 2 + ((y - m + .06) / .31) ** 2
            o[r < 1.25] = INK
            o[(r < .95) & (y > m + .07)] = WHITE
            o[(r < .85) & (y < m - .12)] = S4
        else:                                                           # small: skin under the nose, one row of teeth, the dark, a tongue
            t = 1 / s
            v = y - (m + .10)
            o[(np.abs(c) < .36) & (v < .5 * t) & (v > -3.5 * t) & ~((np.abs(c) > .24) & (v < -2.5 * t))] = INK
            o[(np.abs(c) < .27) & (v < .5 * t) & (v > -.5 * t)] = WHITE
            o[(np.abs(c + .02) < .16) & (v < -1.5 * t) & (v > -2.5 * t)] = S4
    elif face == 'oh':
        r = (c / .17) ** 2 + ((y - m + .06) / .22) ** 2
        o[r < 1] = INK
    elif face == 'ow':
        q = np.maximum(np.abs(c) - .30, np.abs(y - m + .05) - .13)
        o[q < .05] = INK
        o[(q < 0) & (np.abs((c * 6.5) % 1 - .5) < .33)] = WHITE
    elif face == 'gulp':
        k = m - .10 - .9 * c * c
        o[(np.abs(y - k) < .05) & (np.abs(c) < .24)] = lip
    elif face == 'puff':
        r = (c / .11) ** 2 + ((y - m + .06) / .10) ** 2
        o[r < 1] = INK
    return o


RAMP = {SKIN: (S1, S2, S3, S4), HAIR: (H1, H2, H3, H3), BEARD: (H1, H2, H3, H3), HAT: (C1, C2, C3, C3), BRIM: (C1, C2, C3, C3),
        SHADES: (GLINT, LENS, LENS, LENS), WIRE: (LENS,) * 4, BAND: (TRIM, TRIM, C3, C3), KNOT: (C1, C2, C3, C3),
        BUST: (W1, W2, W3, W3), BAND + 20: (W1, W2, W3, W3), BAND + 21: (WHITE, WHITE, W1, W3)}


def raw(who, s, yaw, pitch, roll, face, W, H, cx, cy, sun=(-.50, .66, .56), ss=SS, ambient=0., bust=False):
    """-> supersampled slot image, and depth; the head's middle lands on (cx, cy)"""
    R = _rot(yaw, pitch, roll)
    u, v = np.meshgrid((np.arange(W * ss) + .5) / ss, (np.arange(H * ss) + .5) / ss)
    u, v = (u - cx) / s, (cy - v) / s
    near = (u * u + (v + .1) ** 2) < (2.45 if not bust else 6) ** 2
    U = np.stack([u[near], v[near], np.full(near.sum(), 3.1)])
    O, D = R.T @ U, R.T @ np.array([0., 0., -1.])
    hit, t, part = _march(who, O, D, bust=bust)
    P = O[:, hit] + D[:, None] * t[hit]
    k = part[hit]
    e = .012
    N = np.stack([_field(who, P + np.array(d)[:, None] * e, bust)[0] - _field(who, P - np.array(d)[:, None] * e, bust)[0] for d in np.eye(3)])
    N /= np.linalg.norm(N, axis=0) + 1e-9
    L = np.array(sun) / np.linalg.norm(sun)
    Lh = R.T @ L
    lam = (N * Lh[:, None]).sum(0) + ambient
    sh = _march(who, P + N * .05, Lh, far=.50, steps=16, eps=.012, bust=bust)[0]
    lam = np.where(sh, np.minimum(lam, .20), lam)
    lev = np.where(lam > .66, 0, np.where(lam > .22, 1, np.where(lam > -.25, 2, 3)))
    c = np.zeros(len(k), int)
    for q, r in RAMP.items():
        m = k == q
        c[m] = np.array(r)[lev[m]]
    if s > 10:                                                          # the nose: its far side and its underside
        far = np.sign(-Lh[0]) or 1
        nx = P[0] * far
        c[(k == SKIN) & (P[2] > .84) & (nx > .05) & (nx < .22) & (P[1] < .02) & (P[1] > -.30) & (P[2] > 1.0 - .4 * nx)] = S3
        c[(k == SKIN) & (P[2] > .86) & (np.abs(P[0]) < .20) & (P[1] < -.29 - .1 * (who.nose - 1)) & (P[1] > -.38 - .1 * (who.nose - 1))] = S4
    else:
        c[(k == SKIN) & (P[2] > .86) & (np.abs(P[0]) < .22) & (P[1] < -.27) & (P[1] > -.40)] = S3
    # skin only goes deep where it's turned right away
    c[(k == SKIN) & (c == S4) & (lam > -.55)] = S3
    x, y, z = P
    front = (z > .12) & np.isin(k, (SKIN, BEARD)) & (y > -1.02)
    f = np.zeros(len(k), int)
    f[front] = _face(who, x[front], y[front], face, s)
    c = np.where(f > 0, f, c)
    if who.cheek:
        m = (k == SKIN) & (f == 0) & (z > .3) & (((np.abs(x) - .52) / .20) ** 2 + ((y + .24) / .14) ** 2 < 1) & (lev < 2)
        c[m] = S3 if who.cheek > 1 else S2
    c = detail(who, k, c, x, y, z, lev, s)
    im = np.zeros(near.shape, int)
    dep = np.full(near.shape, 9.)
    a, b = np.zeros(near.sum(), int), np.full(near.sum(), 9.)
    a[hit], b[hit] = c, t[hit]
    im[near], dep[near] = a, b
    pk = np.full(near.shape, -1)
    a = np.full(near.sum(), -1)
    a[hit] = k
    pk[near] = a
    # an inked edge wherever one thing stands clear of another
    on = im > 0
    for ax_ in (0, 1):
        for sg in (1, -1):
            d2 = np.roll(dep, sg, ax_)
            jump = on & (dep - d2 > .20) & (np.roll(im, sg, ax_) > 0)
            for i in range(max(1, ss // 3)):
                m = np.roll(jump, -sg * i, ax_) & on
                im[m] = np.where(np.isin(pk[m], (HAT, BRIM, BAND, KNOT)), C3, np.where(np.isin(pk[m], (HAIR, BEARD)), H3, np.where(pk[m] == SKIN, S4, np.where(pk[m] >= BUST, np.where(np.isin(pk[m], (BUST, BAND + 20)), W3, INK), INK))))
    return im, dep, pk


PATTERNS = {}


def detail(who, k, c, x, y, z, lev, s):
    for n in ('*', who.name):
        f = PATTERNS.get(n)
        if f:
            c = f(who, k, c.copy(), x, y, z, lev, s)
    if who.hat in ('cap', 'trucker', 'camo', 'back') and s > 9:                # seams
        m = (k == HAT) & (np.abs(np.arctan2(x, z + .1) % (math.pi / 3) - math.pi / 6 * 0) < .035 / 1.0) & (lev < 2)
        c = np.where(m & (y < 1.18), C3, c)
    if who.specs in ('sport', 'big', 'visor', 'shades'):                       # one bright bar across the glass
        m = (k == SHADES)
        c = np.where(m, LENS, c)
        c = np.where(m & (np.abs(x + .52 - (y - .1) * .8) < .085), GLINT, c)
        c = np.where(m & (np.abs(x - .30 - (y - .1) * .8) < .085), GLINT, c)
    return c


def boil(im, ss=SS):
    h, w = im.shape[0] // ss, im.shape[1] // ss
    a = im.reshape(h, ss, w, ss).swapaxes(1, 2).reshape(h, w, ss * ss)
    n = np.stack([(a == c).sum(-1) for c in range(23)], -1).astype(float)
    n[..., INK] *= 1.55
    n[..., WHITE] *= 1.15
    n[..., LENS] *= 1.15
    solid = n[..., 1:].sum(-1) >= ss * ss * .5
    n[..., 0] = 0
    return np.where(solid, n.argmax(-1), 0)


def tidy(o):
    """a pixel nobody agrees with goes the way of its neighbours (not ink, white or glint: those are eyes)"""
    p = np.pad(o, 1)
    q = o.copy()
    for y in range(o.shape[0]):
        for x in range(o.shape[1]):
            c = o[y, x]
            if c in (0, INK, WHITE, GLINT, TRIM):
                continue
            nb = [p[y, x + 1], p[y + 2, x + 1], p[y + 1, x], p[y + 1, x + 2]]
            if c not in nb:
                v = [n for n in nb if n not in (0, INK)]
                if len(v) >= 3 and max(v.count(n) for n in v) >= 2:
                    q[y, x] = max(v, key=v.count)
    return q


def ink(o):
    on = o > 0
    p = np.pad(on, 1)
    near = p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    o = o.copy()
    o[~on & near] = INK
    return o


CACHE = os.path.join(os.path.dirname(__file__), '..', 'build', 'cast_cache')
_code = hashlib.md5(open(__file__, 'rb').read()).hexdigest()


def head(who, s=8.4, yaw=35, pitch=0, roll=0, face=None, W=32, H=32, cx=None, cy=None, sun=(-.50, .66, .56), line=True, ambient=0., bust=False):
    """one head, boiled and inked. -> array (H, W) of slots"""
    face = face or who.look
    cx, cy = W / 2 if cx is None else cx, H / 2 if cy is None else cy
    key = hashlib.md5(repr((_code, who.name, who.key(), PATTERN_KEY, s, yaw, pitch, roll, face, W, H, cx, cy, sun, line, ambient, bust)).encode()).hexdigest()
    f = os.path.join(CACHE, key[:2], key)
    if os.path.exists(f):
        return pickle.load(open(f, 'rb'))
    o = tidy(boil(raw(who, s, yaw, pitch, roll, face, W, H, cx, cy, sun, ambient=ambient, bust=bust)[0]))
    if line:
        o = ink(o)
    o = o.astype(np.uint8)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    pickle.dump(o, open(f + '.%d' % os.getpid(), 'wb'))
    os.replace(f + '.%d' % os.getpid(), f)
    return o


PATTERN_KEY = ''


PIN = (0., -1.12, -.22)


def place(at, s, yaw, pitch, roll, pin=PIN):
    """the (cx, cy) that puts a head's neck pin on the pixel `at`"""
    q = _rot(yaw, pitch, roll) @ np.array(pin)
    return at[0] - q[0] * s, at[1] + q[1] * s
