"""The cast on the medal stands, the boards and the menus: each of tools/cast.py's people, drawn whole, 32x48,
in the sponsor's jersey. One palette a person:
    1 ink  5 6 7 jersey, shade, trim (the sponsor's)  10 white  12 13 whatever the medal's made of
    2 3 4 8 9 11 14 15 their own: skin, hair, hat, lens, trousers, fitted to each of them
The bodies are tools/champs.py's (flat shapes at 8x, voted down); the heads tools/headkit.py's."""
import numpy as np

import cast as C
import champs as B
import headkit as K
from snes import bgr555, hexrgb, out, pal_bytes, snap, tile_bytes

W, H = 32, 48
S = 6.3                                         # pixels a unit: a face 13 wide
OWN = (2, 3, 4, 8, 9, 11, 14, 15)
JUMP, CAN, WAVE, DISCO = range(4)
JEANS, KHAKI, BLACK, OLIVE, GREY = ('#5874b0', '#34487c'), ('#c0a478', '#8c7050'), ('#48485c', '#282838'), ('#788058', '#4c5438'), ('#8c90a4', '#5c6078')

#        how they cheer, trousers, shorts?
LOOK = [(DISCO, KHAKI, 1), (WAVE, BLACK, 1), (CAN, JEANS, 0), (JUMP, BLACK, 0), (CAN, GREY, 0), (JUMP, BLACK, 0), (DISCO, KHAKI, 0), (WAVE, JEANS, 0),
        (JUMP, GREY, 1), (WAVE, KHAKI, 1), (CAN, OLIVE, 1), (JUMP, BLACK, 0), (DISCO, JEANS, 1), (CAN, KHAKI, 1), (WAVE, JEANS, 1), (JUMP, BLACK, 0),
        (WAVE, JEANS, 1), (JUMP, OLIVE, 0), (CAN, JEANS, 0), (DISCO, BLACK, 0), (JUMP, KHAKI, 1), (WAVE, OLIVE, 0), (DISCO, JEANS, 0), (CAN, GREY, 1)]
POSES = 7                                       # four keys of cheering, a shrug, two of shoulder to shoulder

# champs.py's slots -> what they are here
SKIN1, SKIN2, HAIR, LEG1, LEG2, SHOE, SHOE2 = 2, 3, 4, 8, 9, 11, 14


def legs(f, cx, hip, L, R, shorts, r=2.5):
    for (k, a), c, sx in ((L, LEG1, -1), (R, LEG2, 1)):
        h = (cx + sx * 2.5, hip + .6)
        f.limb([h, k, a], [2.7, 2.2, 1.8], c)
        if sx < 0:
            f.limb([(h[0] + 1.6, h[1]), (k[0] + 1.3, k[1])], [1.0, .7], LEG2)
        if shorts:
            f.limb([(k[0], k[1] + .9), a], [1.7, 1.4], SKIN1 if sx < 0 else SKIN2)
            f.limb([(a[0], a[1] - 1.4), a], 1.6, 10)
        f.ell(a[0] + sx * .9, a[1] + 1.0, 2.8, 1.5, 10)              # white runners, a stripe in the sponsor's trim
        f.poly([(a[0] + sx * .9 - 2.8, a[1] + 1.7), (a[0] + sx * .9 + 2.8, a[1] + 1.7), (a[0] + sx * .9 + 2.8, a[1] + 2.7), (a[0] + sx * .9 - 2.8, a[1] + 2.7)], 7)


def body(f, cx, hip, top, lean=0., wide=5.8, belly=0.):
    s = cx + lean
    f.poly([(s - wide - .5, top + 1.6), (s - wide + 1.8, top - .2), (s + wide - 1.8, top - .2), (s + wide + .5, top + 1.6),
            (cx + wide - .4 + belly, hip - 3), (cx + wide - .8 + belly * .6, hip + 1), (cx - wide + .8 - belly * .6, hip + 1), (cx - wide + .4 - belly, hip - 3)], 5)
    f.poly([(s + wide - 2.6, top + .4), (s + wide + .5, top + 1.6), (cx + wide - .4 + belly, hip - 3), (cx + wide - .8, hip + 1), (cx + 1.4, hip + 1), (cx + wide - 3.0, hip - 3)], 6)
    f.poly([(cx - wide + .4 - belly * .6, hip - .6), (cx + wide - .4 + belly * .6, hip - .6), (cx + wide - .8, hip + 1.2), (cx - wide + .8, hip + 1.2)], 7)


def arm(f, sh, el, ha, dark=False, long=True, thumb=True):
    B.arm(f, sh, el, ha, dark=dark, long=long, fist=thumb)


def over(a, b):
    a[b > 0] = b[b > 0]
    return a


def pose(kind, shorts, k, wide=5.8):
    """a body in key k of a cheer: the drawing, and where the head goes on it and what it's doing"""
    f = B.Fig(W, H)
    long = not shorts
    f.can = None
    fx, yaw, pitch, roll = 0, 24, 0, 0
    if k == 4:                                                      # no medal this time: palms up, oh well
        hip, top = 33.4, 22.6
        legs(f, 16, hip, ((11.8, 39), (11.2, 44)), ((20.2, 39), (20.8, 44)), shorts)
        arm(f, (10.2, top + 1.8), (6.0, 29.6), (2.8, 24.8), long=long, thumb=False)
        arm(f, (21.8, top + 1.8), (26.0, 29.6), (29.2, 24.8), dark=True, long=long, thumb=False)
        body(f, 16, hip, top, wide=wide)
        face, roll, yaw = 'flat', -9, 20
    elif k > 4:                                                     # shoulder to shoulder: arms up, in 16 pixels
        d = (1.4, 0)[k - 5]
        hip, top = 34 + d, 23 + d
        legs(f, 16, hip, ((13.6, 39.6), (13.4, 44)), ((18.4, 39.6), (18.6, 44)), shorts)
        arm(f, (12.4, top + 1.6), (11.1, 15 + d), (11.4, 7.4 + d * 1.6), long=long, thumb=False)
        arm(f, (19.6, top + 1.6), (20.9, 15 + d), (20.6, 7.4 + d * 1.6), dark=True, long=long, thumb=False)
        body(f, 16, hip, top, wide=4.7)
        f.im.paste(0, (0, 0, 9 * B.K, H * B.K)), f.im.paste(0, (23 * B.K, 0, W * B.K, H * B.K))     # (two cells wide, with their outline)
        face, yaw = ('grin', 'yell')[k - 5], 20
    elif kind == JUMP:
        d = (3.6, 0, -1, .8)[k]                                     # crouch, spring, peak, landing
        hip, top = 33 + d, 22 + d * 1.15
        legs(f, 16, hip, *((((10.8, 40), (11.6, 44)), ((21.2, 40), (20.4, 44))), (((12.4, 38.6), (12, 44)), ((19.6, 38.6), (20, 44))),
                           (((10.4, 37), (8.2, 41.6)), ((21.6, 37), (23.8, 41.6))), (((11.4, 39), (11.4, 44)), ((20.6, 39), (20.6, 44))))[k], shorts)
        A = (((5.6, 29), (4.6, 22)), ((4.6, 18.6), (4.6, 10)), ((4.8, 13.4), (3.4, 4.6)), ((4.4, 18), (3.6, 9)))[k]
        arm(f, (10.2, top + 1.6), *A, long=long)
        arm(f, (21.8, top + 1.6), *[(32 - x, y) for x, y in A], dark=True, long=long)
        body(f, 16, hip, top, wide=wide)
        face, pitch, yaw = (('smile', 'grin', 'laugh', 'grin')[k], (6, -4, -14, -4)[k], (24, 22, 16, 22)[k])
    elif kind == CAN:                                               # one held high, a hand on the hip, a little dance
        s, d = (-1.3, 0, 1.3, 0)[k], (1, 0, 1, 0)[k]
        hip, top = 33 + d, 22 + d
        legs(f, 16 + s, hip, ((12 + s * .4 - (.8 if k == 0 else 0), 39), (12, 44)), ((20 + s * .4 + (.8 if k == 2 else 0), 39), (20, 44)), shorts)
        arm(f, (21.4 - s * .3, top + 1.7), (27.0 - s * .3, top + 6.6), (22.2 + s * .5, hip - .6), dark=True, long=long, thumb=False)
        body(f, 16 + s * .6, hip, top, lean=-s * .9, wide=wide)
        y = (10.4, 7.6, 10.4, 8.2)[k]
        hx = 4.8 - s * .5
        arm(f, (10.8 - s * .3, top + 1.7), (4.6, 18 + (y - 6) * .4), (hx, y + 1), long=long)
        fx = -s * .9
        f.can = hx, y
        face, roll, yaw = ('grin', 'yell', 'grin', 'laugh')[k], (7, 0, -7, 0)[k], (24, 20, 28, 20)[k]
    elif kind == WAVE:                                              # both arms, side to side, last song of the night
        s, d = (-1.7, 0, 1.7, 0)[k], (.6, 0, .6, 0)[k]
        hip, top = 33.2 + d, 22 + d
        legs(f, 16 + s * .4, hip, ((11.8 + s * .3, 39), (11.4, 44)), ((20.2 + s * .3, 39), (20.6, 44)), shorts)
        q = s * 1.5
        arm(f, (10.2 + s * .6, top + 1.8), (5.4 + q * .6, 17.4), (4.6 + q, 9 + abs(s) * .3), long=long)
        arm(f, (21.8 + s * .6, top + 1.8), (26.6 + q * .6, 17.4), (27.4 + q, 9 + abs(s) * .3), dark=True, long=long)
        body(f, 16 + s * .4, hip, top, lean=s * .5, wide=wide)
        fx = s * .8
        face, roll, yaw = ('happy', 'grin', 'happy', 'laugh')[k], (-9, 0, 9, 0)[k], (16, 22, 28, 22)[k]
    else:                                                           # finger to the sky, finger to the floor
        up = k in (1, 2)
        d = (1.2, 0, .8, 0)[k]
        hip, top = 33 + d, 22 + d
        t = 1.1 if up else -1.1
        legs(f, 16 + t, hip, ((12.0 + t * .6, 39), (11.6, 44)), ((20.4 + t, 39), (20.6, 44)), shorts)
        if up:
            arm(f, (21.8 + t * .4, top + 1.8), (27.2, 16.6), (28.2, 8.2 if k == 1 else 9.4), dark=True, long=long, thumb=False)
            arm(f, (10.4 + t * .4, top + 1.8), (5.4, top + 5.6), (10.4, hip - .8), long=long, thumb=False)
        else:
            arm(f, (21.8 + t * .4, top + 1.8), (27.2, top + 6), (22.6, hip - .6), dark=True, long=long, thumb=False)
            arm(f, (10.2 + t * .4, top + 1.8), (4.8, 16.6), (3.8, 9.4 if k == 0 else 8.2), long=long, thumb=False)
        body(f, 16 + t * .6, hip, top, lean=t * .4, wide=wide)
        x, y = (28.4, (7, 8.2)[k == 2]) if up else (3.6, (8.2, 7)[k == 3])
        f.limb([(x, y - 1), (x + (.3 if up else -.3), y - 4)], .75, SKIN2 if up else SKIN1)
        fx = t * .8
        face, roll, yaw = ('grin', 'yell', 'grin', 'smirk')[k], (-8, 8, 6, -6)[k], (14, 26, 26, 14)[k]
    f.top = top
    return f, (16 + fx, top + 1.2), face, yaw, pitch, roll


def turned(who, yaw):
    return yaw + 18 if who.hair in ('ponytail', 'bun') else yaw     # (turned a bit more: it's behind them)


def collar(h, at, top, s=1.):
    """the neck goes into a collar"""
    y, x = np.mgrid[:h.shape[0], :h.shape[1]]
    v = top + 1.6 * s - np.abs(x + .5 - at[0]) * .8
    h[np.isin(h, (K.S1, K.S2, K.S3, K.S4)) & (y > np.maximum(v, top - .8 * s))] = 0
    return B.outline(h)


def figure(i, k):
    """-> (jersey-and-body slots, head slots): two 48x32 layers, the head's in front"""
    who, (kind, _, shorts) = C.CAST[i], LOOK[i]
    f, at, face, yaw, pitch, roll = pose(kind, shorts, k, 5.8 * min(1.08, who.build))
    yaw = turned(who, yaw)
    o = f.pixels()
    at = (round(at[0]), round(f.top) + 1.2)
    cx, cy = K.place(at, S, yaw, pitch, roll)
    h = K.head(who, s=S, yaw=yaw, pitch=pitch, roll=roll, face='none', W=W, H=H, cx=cx, cy=cy, line=False).astype(int)
    features(h, who, face, cx, cy, yaw, pitch, roll)
    collar(h, at, f.top)
    if f.can:
        front = np.zeros((H, W), int)
        x, y = round(f.can[0]) - 2, round(f.can[1]) - 6
        for b, r in enumerate(B.CAN):
            for a, c in enumerate(r):
                if c != '.' and y + b >= 0:
                    front[y + b, x + a] = {'g': 10, 'd': 6, 'w': 10, 't': 7}[c]
        B.outline(front)
        h[front > 0] = 0
        o = over(o, front)
    return o, h


HS = 9.2                                        # the winner, half as big again: their head's a sprite of its own
HERO_CAN = ['.1wwww1.', '1w1ww661', '1ttttTT1', '1twttTT1', '1twttTT1', '1wwwwwT1', '1ttttTT1', '1twttTT1', '.1ww661.']


def hero_body(kind, shorts, k):
    """48x72, no head, the gold round their neck"""
    f, at, *_ = pose(kind, shorts, k)
    n = 8
    a = np.asarray(f.im.resize((48 * n, 72 * n), 0)).reshape(72, n, 48, n).swapaxes(1, 2).reshape(72, 48, n * n)
    c = np.stack([(a == v).sum(-1) for v in range(16)], -1).astype(float)
    c[..., 0] *= .9
    c[..., 1] *= 1.7
    o = B.outline(c.argmax(-1))
    B.stamp(o, B.BIG_MEDAL, round(at[0] * 1.5) - 7, round(f.top * 1.5) - 1)
    if f.can:
        x, y = round(f.can[0] * 1.5) - 4, round((f.can[1] - 6) * 1.5)
        for j, r in enumerate(HERO_CAN):
            for i, c in enumerate(r):
                if c != '.' and y + j >= 0:
                    o[y + j, x + i] = {'1': 1, 'w': 10, '6': 6, 't': 7, 'T': 6}[c]
    return o


def hero_at(kind, k):
    """where the 32x32 of a head goes on the 48x72 of a body"""
    f, at, *_ = pose(kind, 0, k)
    return round(at[0] * 1.5) - 16, round(f.top * 1.5) - 26


def hero_head(i, k):
    who, (kind, _, shorts) = C.CAST[i], LOOK[i]
    f, at, face, yaw, pitch, roll = pose(kind, shorts, k)
    yaw = turned(who, yaw)
    x, y = hero_at(kind, k)
    at = (round(at[0] * 1.5) - x, round(f.top * 1.5) + 1.8 - y)
    cx, cy = K.place(at, HS, yaw, pitch, roll)
    h = K.head(who, s=HS, yaw=yaw, pitch=pitch, roll=roll, face=face, W=32, H=32, cx=cx, cy=cy, line=False).astype(int)
    return collar(h, at, at[1] - 1.8, 1.5)


# faces this small go in by hand: 1 ink, w teeth, r the inside of a mouth, . leave
MOUTH = {'grin': ['1....1', '1wwww1', '.1111.'], 'happy': ['1....1', '.1111.'], 'smile': ['1...1', '.111.'], 'smirk': ['...1', '111.'], 'flat': ['.111', '1...'],
         'laugh': ['111111', '1wwww1', '11rr11', '.1111.'], 'yell': ['.1111.', '1wwww1', '111111', '11rr11', '.1111.']}
DARK = {'grin': ['wwwwww', '.wwww.'], 'happy': ['.wwww.'], 'smile': ['r...r', '.rrr.'], 'smirk': ['...r', 'rrr.'], 'flat': ['.rrr', 'r...'],    # (in a dark beard)
        'laugh': ['wwwwww', 'wwwwww', '.rrrr.', '..rr..'], 'yell': ['.wwww.', 'wwwwww', 'rrrrrr', '.rrrr.']}


def features(h, who, face, cx, cy, yaw, pitch, roll):
    R = K._rot(yaw, pitch, roll)

    def at(x, y, z):
        q = R @ np.array((x, y, z))
        return cx + q[0] * S, cy - q[1] * S

    shades = who.specs in ('sport', 'big', 'visor', 'shades')
    if not shades:
        for x, y in np.argwhere(np.isin(h, (K.WHITE,)))[:, ::-1]:   # the kit's eyes come out
            ex = [at(sx * .37, .06, .84) for sx in (-1, 1)]
            if min(abs(x + .5 - a) + abs(y + .5 - b) for a, b in ex) < 3.2:
                h[y, x] = K.S2
        for sx in (-1, 1):
            a, b = at(sx * .37, .07, .84)
            x, y = int(np.floor(a)), int(np.floor(b))
            for yy in range(y - 1, y + 2):                          # what's left of them
                for xx in range(x - 1, x + 2):
                    if h[yy, xx] == K.INK:
                        h[yy, xx] = K.S2
            if face in ('happy', 'laugh'):                          # shut with joy
                for dx, dy in ((-1, 0), (0, -1), (1, 0)):
                    h[y + dy, x + dx] = K.INK
            else:
                h[y - 1, x] = h[y, x] = K.INK
                h[y, x - 1] = h[y - 1, x - 1] = K.WHITE
            if who.specs in ('wire', 'frames'):
                h[y - 2, x - 1:x + 2] = K.LENS
    dark = who.beard and K._dark(who.hairc[0])
    rows = (DARK if dark else MOUTH)[face]
    a, b = at(.03, -.52, .86)
    n = len(rows[0])
    x0, y0 = int(round(a - n / 2)), int(round(b - 1))
    tilt = 0 if abs(roll) < 5 else (1 if roll > 0 else -1)
    for j, r in enumerate(rows):
        for i, c in enumerate(r):
            yy, xx = y0 + j - (tilt if i >= n / 2 else 0) * 0, x0 + i
            if c != '.' and h[yy, xx]:
                h[yy, xx] = {'1': K.INK, 'w': K.WHITE, 'r': K.S3}.get(c, K.INK)


def person(i):
    """-> (POSES, 48, 32) slots and their palette (jersey and medal slots left black)"""
    who = C.CAST[i]
    kit, pal = LOOK[i], np.array(who.palette()[:16], float)
    rgb = {SKIN1: pal[K.S2], SKIN2: pal[K.S3], LEG1: hexrgb(kit[1][0]), LEG2: hexrgb(kit[1][1])}
    fixed = {1: pal[K.INK], 10: np.array((250, 250, 244))}
    ims, keep, bag = [], [], []
    for k in range(POSES):
        o, h = figure(i, k)
        c = np.zeros((H, W, 3))
        for s, v in rgb.items():
            c[o == s] = v
        for s, v in fixed.items():
            c[o == s] = v
        c[h > 0] = pal[h[h > 0]]
        j = np.where(h > 0, 0, o)
        solid = (o > 0) | (h > 0)
        jersey = np.isin(j, (5, 6, 7))
        ink = (h == K.INK) | ((h == 0) & (o == 1))
        ims.append(c), keep.append((solid, np.where(jersey, j, 0), ink))
        w = np.where(h > 0, 1.0, .35)                               # the face matters most
        m = solid & ~jersey & ~ink
        bag.append((c[m], w[m]))
    X, w = np.concatenate([b[0] for b in bag]), np.concatenate([b[1] for b in bag])
    u, inv = np.unique(X.round().astype(int), axis=0, return_inverse=True)
    n = np.bincount(inv.ravel(), w)
    u = u.astype(float)
    # eight colours: start from the ones that are there, merge the closest pair till it fits
    cols = [(u[a], n[a]) for a in range(len(u)) if ((u[a] - fixed[10]) ** 2).sum() > 500]
    Y = np.array([.55, .8, .35])
    while len(cols) > len(OWN):
        best = min(((((cols[a][0] - cols[b][0]) * Y) ** 2).sum() * cols[a][1] * cols[b][1] / (cols[a][1] + cols[b][1]), a, b)
                   for a in range(len(cols)) for b in range(a))
        _, a, b = best
        (p, na), (q, nb) = cols[a], cols[b]
        cols[b] = ((p if na > nb else q) * .6 + ((p * na + q * nb) / (na + nb)) * .4, na + nb)
        cols.pop(a)
    cols.sort(key=lambda c: -c[0].sum())
    full = np.zeros((16, 3))
    for s, v in fixed.items():
        full[s] = v
    for s, (v, _) in zip(OWN, cols):
        full[s] = v
    use = [1, 10] + list(OWN[:len(cols)])
    res = np.zeros((POSES, H, W), int)
    for k, (c, (solid, jersey, ink)) in enumerate(zip(ims, keep)):
        d = (((c[..., None, :] - full[use]) * Y) ** 2).sum(-1)
        s = np.array(use)[d.argmin(-1)]
        res[k] = np.where(~solid, 0, np.where(jersey > 0, jersey, np.where(ink, 1, s)))
    return res, full


FS = 8.4
FACES = (None, 'blink', 'laugh', 'ow')          # on a card: waiting, blinking, a good one, a bad one


def snapshots(i):
    """head and shoulders for the photo pinned to a card, 32x32, in what they had on: the four faces, and one palette"""
    who = C.CAST[i]
    low = {'topknot': 1.6, 'bun': 1.2}.get(who.hair, 0) + {'big': -.8}.get(who.beard, 0) + {'wide': .6}.get(who.hat, 0)
    a = np.stack([K.head(who, s=FS, yaw=turned(who, 26), pitch=0, roll=-3, W=32, H=32, cx=15.5, cy=15.0 + low, bust=True, face=f) for f in FACES]).astype(int)
    pal = np.array([snap(tuple(c)) for c in who.palette()], int)
    n = {int(v): int((a == v).sum()) for v in np.unique(a) if v}
    while len(n) > 15:                               # the two most alike become one
        k = sorted(n)
        d, u, v = min((((pal[p] - pal[q]) ** 2 * (3, 5, 2)).sum() * min(n[p], n[q]) ** .7, p, q) for p in k for q in k if p < q and K.INK not in (p, q))
        keep, go = (u, v) if n[u] >= n[v] else (v, u)
        a[a == go] = keep
        n[keep] += n.pop(go)
    lut = np.zeros(32, int)
    for t, v in enumerate(sorted(n), 1):
        lut[v] = t
    return lut[a], [(0, 0, 0)] + [tuple(int(q) for q in pal[v]) for v in sorted(n)] + [(0, 0, 0)] * (15 - len(n))


GOLD = ('#f8d020', '#a87810')                   # (a silver or a bronze medallist's are changed on the day)


def tiles(a):
    return b''.join(tile_bytes(a[y:y + 8, x:x + 8].reshape(-1).tolist(), 4) for y in range(0, a.shape[0], 8) for x in range(0, a.shape[1], 8))


def pieces(a, slim=False):
    """the sprites that cover a figure: size | column << 1 | row << 3, in cells of 8. Eight of them shoulder to
    shoulder have 34 cells a line between them, so those count every one"""
    on = np.array([[a[y:y + 8, x:x + 8].any() for x in range(0, W, 8)] for y in range(0, H, 8)])
    p = []
    for r in range(0, H // 8, 2):
        best = None
        for big in ((), (0,), (1,), (2,), (0, 2)):
            left = on[r:r + 2].copy()
            wide = np.zeros(2, int)
            for c in big:
                left[:, c:c + 2] = False
                wide += 2
            wide += left.sum(1)
            cost = (10 if slim else 1) * wide.max() + 3 * (len(big) + left.sum())
            if best is None or cost < best[0]:
                best = cost, [1 | c << 1 | r << 3 for c in big if on[r:r + 2, c:c + 2].any()] + [int(c) << 1 | (r + int(j)) << 3 for j, c in np.argwhere(left)]
        p += best[1]
    assert len(p) < 16, len(p)
    return bytes(p) + b'\xff' * (16 - len(p))


def _one(i):
    res, full = person(i)
    k, kit, shorts = LOOK[i]
    who = C.CAST[i]
    pal, hp = ([tuple(int(round(v)) for v in c) for c in full] for _ in (0, 1))
    head = who.palette()
    hp[2], hp[3], hp[8], hp[9] = head[K.S2], head[K.S3], hexrgb(kit[0]), hexrgb(kit[1])
    for p in (pal, hp):
        p[12], p[13] = hexrgb(GOLD[0]), hexrgb(GOLD[1])
    medal = b''
    for q in range(POSES):
        f, at, *_ = pose(k, shorts, q)
        low = {'big': 3, 'full': 1}.get(who.beard, 0)               # (it hangs clear of a beard)
        medal += bytes((round(at[0]) - 16 & 255, round(46 - f.top) - low))
    return b''.join(tiles(a) for a in res), pal_bytes(pal, 16), pal_bytes(hp, 16), b''.join(pieces(a, q > 4) for q, a in enumerate(res)), medal, b''.join(tiles(hero_head(i, q)) for q in range(4)), card(i)


def hero_blocks(a):
    """48x72 at the foot of 48x80, in the order cards.s sends it: twelve 16x16 blocks four abreast, then the
    last three and an empty one two abreast"""
    b = np.zeros((80, 48), int)
    b[8:] = a
    b = [b[y:y + 16, x:x + 16] for y in range(0, 80, 16) for x in range(0, 48, 16)] + [np.zeros((16, 16), int)]
    return b''.join(tiles(np.concatenate(b[r:r + w], 1)) for w, lo, hi in ((4, 0, 12), (2, 12, 16)) for r in range(lo, hi, w))


def card(i):
    a, p = snapshots(i)
    return b''.join(tiles(q) for q in a), pal_bytes(p, 16)


def build():
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor() as ex:
        got = list(ex.map(_one, range(len(C.CAST))))
    for b in range(4):
        out('stand%d.bin' % b, b''.join(g[0] for g in got[b * 6:b * 6 + 6]))
    for n, name in ((1, 'stand_pal'), (2, 'hero_pal'), (3, 'stand_pieces'), (4, 'stand_medal')):
        out(name + '.bin', b''.join(g[n] for g in got))
    for b in range(2):
        out('hero_head%d.bin' % b, b''.join(g[5] for g in got[b * 16:b * 16 + 16]))
        out('card_face%d.bin' % b, b''.join(g[6][0] for g in got[b * 16:b * 16 + 16]))
        out('hero_body%d.bin' % b, b''.join(hero_blocks(hero_body(k, sh, q)) for k in (b * 2, b * 2 + 1) for sh in (0, 1) for q in range(4)))
    out('card_pal.bin', b''.join(g[6][1] for g in got))
    out('stand_kind.bin', bytes(k * 2 + sh for k, _, sh in LOOK))
    out('hero_at.bin', b''.join(bytes(v & 255 for v in hero_at(k, q)) for k in range(4) for q in range(4)))


if __name__ == '__main__':
    import sys
    from PIL import Image
    from concurrent.futures import ProcessPoolExecutor
    ids = [int(v) for v in sys.argv[2].split(',')] if len(sys.argv) > 2 else range(len(C.CAST))
    z = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    kits = [('#fc8c1c', '#c85410', '#58c838'), ('#2c9c50', '#1c6438', '#fcf8e0'), ('#dc2830', '#981828', '#fcc838'), ('#fcfcfc', '#b8c0d8', '#2850b8')]
    with ProcessPoolExecutor() as ex:
        got = list(ex.map(person, ids))
    cols = 3 if z < 5 else 1
    o = Image.new('RGB', (cols * (POSES * 33 + 6), -(-len(got) // cols) * 50), (52, 40, 60))
    for n, (r, full) in enumerate(got):
        p = full.copy()
        for s, h in zip((5, 6, 7), kits[n % 4]):
            p[s] = hexrgb(h)
        for k in range(POSES):
            im = Image.fromarray(p[r[k]].astype(np.uint8))
            o.paste(im, (n % cols * (POSES * 33 + 6) + k * 33, n // cols * 50 + 1), Image.fromarray(((r[k] > 0) * 255).astype(np.uint8)))
    o.resize((o.width * z, o.height * z), 0).save(sys.argv[1])
