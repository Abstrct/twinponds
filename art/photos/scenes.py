"""The album's pictures. Each is composed after a real moment and drawn from
scratch: land from land.py (px clusters), people from draw.py.
scene(t) -> Pic; PLAY[name] = [(t, frames), ...] loops."""
import math
import random

from draw import *
from land import *
from scene import cabin

SCENES, PLAY, SIZE = {}, {}, {}
_bg = {}
FULL = (256, 224)
CARD = (240, 168)


def scene(name, play=((0, 60),), size=CARD):
    def f(fn):
        SCENES[name], PLAY[name], SIZE[name] = fn, list(play), size
        return fn
    return f


def ticks(n, k):
    return [(i / n, k) for i in range(n)]


def backdrop(name, size, fn, seed=1):
    """the still part, painted once"""
    if name not in _bg:
        p = Pic(size[0], size[1], seed)
        fn(p)
        _bg[name] = p.im
    p = Pic(size[0], size[1], seed)
    p.im = _bg[name].copy()
    return p


def P(p, x, y, h, H, k=None, sh=1, **kw):
    """standing person at feet (x, y), body height h, shadow falling away from the sun"""
    st = dict(k or {})
    J, hd = stand(x, y, h, **st)
    if 'turn' in H:
        hd['x'] += H['turn'] * hd['R'] * .10
    hd.update(H)
    if sh:
        s = -p.sun[0]
        p.shadow(p.u(p.m_ell(x, y, h * .17, h * .030), p.m_poly((x - h * .10, y - h * .01), (x + h * .10, y - h * .02), (x + s * h * .52, y + h * .045), (x + s * h * .36, y + h * .065))))
    person(p, J, hd, **kw)
    return J, hd


def hand(p, x, y, skin, r=3.0):
    """a hand resting on something, knuckles toward us"""
    p.paint(p.m_limb([(x - r * .55, y), (x + r * .55, y)], r * 1.75), SKIN[skin], lw=.8, d=.6)
    x, y, r = int(round(x)), int(round(y)), int(round(r))
    for q in (-1, 1):
        p.px(x + q, y, x + q, y + max(1, r - 2), shade(SKIN[skin], .38, (150, 50, 40)))


# ----------------------------------------------------------------------
def chair_sit(p, x, y, s, d, H, top, pants, cross=False, skin='fair', pat=None, shoes='#38303c', hands=None, sleeve='long', lean=.0, over=None, inner=None, collar=None, legs='long', wide=.2, back=(), ground_y=None, plays=None):
    """seated on (x, y) = hip point, s = head-to-hip scale (torso height), facing d"""
    R = s * .30
    n = (x - d * s * (.16 + lean), y - s * .80)
    X = lambda a: x + d * a * s
    J = dict(neck=n, sL=(n[0] - s * .25, n[1] + s * .10), sR=(n[0] + s * .25, n[1] + s * .10))
    J['pL'], J['pR'] = (x - s * .10, y - s * .06), (x + s * .10, y - s * .06)
    g = ground_y if ground_y is not None else y + s * .72
    if d == 0:
        J.update(kL=(x - s * .28, y + s * .10), kR=(x + s * .28, y + s * .10), fL=(x - s * .30, g), fR=(x + s * .30, g), dL=-.4, dR=.4)
    elif cross:
        J.update(kL=(X(.62), y - s * .16), fL=(X(1.12), y + s * .02), kR=(X(.58), y + s * .02), fR=(X(.70), g), dL=d, dR=d)
    else:
        J.update(kL=(X(.55), y - s * .08), fL=(X(.62), g), kR=(X(.62), y - s * .02), fR=(X(.80), g), dL=d, dR=d)
    q = hands or (((-.34 if d >= 0 else -.30), .42, .10, .62), (.34, .42, .30, .60))
    (a, b, c, e), (a2, b2, c2, e2) = q
    J['eL'], J['hL'] = (n[0] + a * s, n[1] + b * s), (n[0] + c * s, n[1] + e * s)
    J['eR'], J['hR'] = (n[0] + a2 * s, n[1] + b2 * s), (n[0] + c2 * s, n[1] + e2 * s)
    hd = dict(x=n[0] + d * s * .05, y=n[1] - R * 1.0, R=R, turn=d * .4)
    hd.update(H)
    kw = {}
    if plays:                       # (x, y, size, angle, colour, beat, slide): a guitar, held like one
        g, col, beat, slide = plays[:4], plays[4], plays[5], plays[6]
        J.update(grip(*g, n, s)(beat, slide))
        kw = dict(under='R', after=lambda: fretting(p, *g, R, skin, slide))
        over = lambda: guitar(p, *g, col)
    person(p, J, hd, **kw, top=top, pants=pants, skin=skin, pat=pat, shoes=shoes, sleeve=sleeve, over=over, inner=inner, collar=collar, legs=legs, back=back)
    return J, hd



# ----------------------------------------------------------------------
def farmhouse(c, R, x, y, s=1.0):
    """the brick house on the rise: long wall in sun, gable end in shade"""
    I = lambda v: int(round(v))
    r = lambda x0, y0, x1, y1, m, l: c.fill(c.rect(I(x + x0 * s), I(y + y0 * s), I(x + x1 * s), I(y + y1 * s)), m, l)
    q = lambda pts, m, l: c.fill(c.poly([(x + a * s, y + b * s) for a, b in pts]), m, l)
    r(0, -20, 34, 0, 'brick', 3)
    q([(34, -20), (46, -31), (58, -20), (58, 0), (34, 0)], 'brick', 2)
    for k in range(5):
        r(1 + k * 7, -17 + (k * 5) % 13, 4 + k * 7, -17 + (k * 5) % 13, 'brick', 4)
        r(36 + k * 4, -15 + (k * 4) % 12, 38 + k * 4, -15 + (k * 4) % 12, 'brick', 1)
    q([(-3, -19), (8, -34), (48, -34), (37, -19)], 'roof', 3)
    q([(48, -34), (62, -18), (57, -18), (46, -30)], 'roof', 1)
    for k in range(3):
        r(1 + k * 2, -23 - k * 4, 38 + k * 2, -23 - k * 4, 'roof', 2)
    c.fill(c.line(I(x + 8 * s), I(y - 34 * s), I(x + 48 * s), I(y - 34 * s)), 'roof', 4)
    r(-3, -19, 37, -18, 'white', 1)
    q([(14, -22), (21, -32), (28, -22)], 'white', 2)
    r(19, -27, 22, -24, 'glass', 1)
    for k in (3, 13, 26):
        r(k, -14, k + 5, -6, 'white', 2)
        r(k + 1, -13, k + 4, -7, 'glass', 1)
        r(k + 1, -13, k + 2, -11, 'glass', 2)
    for k in (39, 49):
        r(k, -14, k + 4, -6, 'white', 1)
        r(k + 1, -13, k + 3, -7, 'glass', 0)
    r(40, -42, 45, -32, 'brick', 3)
    r(44, -42, 45, -32, 'brick', 1)
    r(39, -43, 46, -42, 'brick', 4)
    r(0, -1, 58, 0, 'brick', 1)


@scene('title', [(0, 14), (1, 14), (2, 14), (3, 14)], size=FULL)
def title(t):
    """the long weekend, first hour: the meadow, the big pond, somebody's car"""
    def bg(p):
        R = random.Random(4)
        c = canvas(256, 224, DAY)
        bands(c, R, 'sky', 0, 120, [0, 1, 2, 3, 4, 5, 6])
        for x, y, w, h in ((38, 100, 74, 22), (214, 78, 92, 26), (120, 104, 60, 14), (12, 36, 54, 13), (246, 26, 48, 12), (150, 88, 32, 7)):
            puff(c, x, y, w, h, R)
        ridge(c, R, 'far', 108, 5, 2.2)
        spruces(c, R, 'mid', 122, (12, 24), gap=7, half=.2, hi=2)
        spruces(c, R, 'pine', 125, (22, 44), x1=70, gap=10)
        spruces(c, R, 'pine', 123, (16, 28), x0=112, x1=182, gap=8)
        broadleaf(c, R, 'leaf', 100, 126, 34, 38)
        broadleaf(c, R, 'leaf', 250, 122, 52, 46)
        farmhouse(c, R, 184, 124)
        bush(c, R, 'leaf', 178, 127, 24, 14, small=True)
        bush(c, R, 'leaf', 240, 128, 26, 12, small=True)
        bush(c, R, 'leaf', 78, 128, 28, 13, small=True)
        meadow(c, R, 122, 176, flowers=120, edge=lambda x: 124 - 2 * math.sin(x * .014 + .4))
        for x, y, w in ((66, 156, 34), (124, 164, 13), (146, 165, 11), (170, 162, 12)):
            blob(c, x + w * .5, y, w, 3, 2)
        shore = lambda x: 176 + 3 * math.sin(x * .021 + 1) + 1.5 * math.sin(x * .07)
        pond(c, R, DAY, 173, 224, top=shore, depth=1.75, glint=0, near=1)
        for x in range(256):                                 # the bank
            y = int(shore(x))
            c.dot(x, y - 1, 'grass', 1)
            c.dot(x, y, 'earth', 1)
            c.dot(x, y + 1, 'water', 0)
        fringe(c, R, 178, 'reed', 0, 60, (8, 15), hi=4)
        fringe(c, R, 180, 'reed', 226, 256, (7, 13), hi=4)
        cattails(c, R, [(6, 186, 30), (15, 190, 25), (25, 186, 21), (246, 188, 26), (237, 186, 20)])
        put(p, c, DAY)
        # the dock: planks running out over the pond
        a, b, d, e = (132, 173), (168, 173), (226, 214), (170, 214)
        p.shadow(p.m_poly((a[0] + 2, a[1] + 8), (b[0], b[1] + 5), (d[0] - 4, d[1] + 8), (e[0] - 4, e[1] + 9)), (.45, .5, .7))
        for u in (.35, .72, .99):
            for q, z in ((a, e), (b, d)):
                x, y = q[0] + (z[0] - q[0]) * u, q[1] + (z[1] - q[1]) * u
                p.poly([(x - 1.6, y), (x + 1.6, y), (x + 1.6, y + 10), (x - 1.6, y + 10)], '#5c4048', lw=.6)
        n = 13
        for i in range(n):
            u0, u1 = (i / n) ** 1.25, ((i + 1) / n) ** 1.25
            L = lambda u: (a[0] + (e[0] - a[0]) * u, a[1] + (e[1] - a[1]) * u)
            Q = lambda u: (b[0] + (d[0] - b[0]) * u, b[1] + (d[1] - b[1]) * u)
            p.fill(p.m_poly(L(u0), Q(u0), Q(u1), L(u1)), ['#c8a890', '#b89880', '#d4b89c', '#c0a088'][i % 4])
            p.line([L(u1), Q(u1)], .9, '#745058')
        p.line([a, e], 1.1, '#e8d0b0')
        p.poly([e, d, (d[0], d[1] + 4), (e[0], e[1] + 4)], '#745058', lw=.7)
    p = backdrop('title', FULL, bg)
    k = int(t)
    # the car, hatch up, and the first four to arrive
    p.ell(48, 155, 5.4, 5.4, '#30283c', lw=.8)
    p.ell(82, 155, 5.4, 5.4, '#30283c', lw=.8)
    p.poly([(36, 154), (36, 143), (40, 132), (74, 131), (84, 142), (94, 144), (95, 154)], '#c03840', lw=1, d=2)
    p.fill(p.m_poly((36, 144), (40, 133), (45, 133), (43, 144)), '#301828')
    p.poly([(47, 141), (48, 133.5), (60, 133.5), (60, 141)], '#a8d4e8', lw=.6, d=1)
    p.poly([(63, 133.5), (73, 133.5), (80, 141.5), (63, 141)], '#80b4d8', lw=.6, d=1)
    p.poly([(41, 131), (25, 124), (24, 127), (39, 134)], '#c03840', lw=.9, d=1)
    p.line([(28, 126), (36, 129.5)], 1.2, '#a8d4e8')
    p.px(90, 146, 94, 148, '#fff0a0')
    p.px(36, 145, 38, 148, '#f07048')
    for x, r in ((48, 2.2), (82, 2.2)):
        p.ell(x, 155, r, r, '#c0c4d0', lw=.5)
    for x, y, w, c in ((57, 126, 14, '#3878b8'), (67, 125, 11, '#48a060')):
        p.poly([(x, y), (x + w, y), (x + w, y + 5), (x, y + 5)], c, lw=.7, d=1)
    wave = [0, 1, 0, -1][k]
    P(p, 17, 164, 40, dict(cut='short', hair='#503020', face='smile', turn=.4), dict(arms=((-.14, .24), (.18, .20)), hands=((-.04, .32), (.12, .30))), top='#e0a838', pants='#38507c', skin='fair')
    p.poly([(11, 141), (25, 141), (25, 151), (11, 151)], '#e8f0f4', lw=.8, d=1.4)
    p.px(11, 141, 25, 142, '#d04048')
    P(p, 110, 163, 42, dict(hat='cap', hatc='#30589c', hair='#38241c', face='grin'), dict(arms=((-.25, -.05), (.13, .28)), hands=((-.31 + wave * .03, -.30), (.12, .46))), top='#f4f0e4', pants='#5c6858', skin='warm')
    P(p, 137, 165, 40, dict(cut='long', hair='#502c20', face='laugh'), dict(arms=((-.25, -.04), (.25, -.04)), hands=((-.31 - wave * .03, -.29), (.31 + wave * .03, -.29))), top='#d85068', pants='#405888', skin='fair')
    dog(p, 162, 164, 13, 1, tail=wave, headup=.5, face='pant', **SHEP)
    # the pond breathes: a few glints that open and close
    for i, (x, y, w) in enumerate(((30, 190, 12), (84, 198, 18), (112, 186, 8), (60, 208, 22), (236, 200, 12), (120, 212, 26), (18, 214, 14), (240, 216, 10), (98, 206, 8))):
        q = (i * 3 + k) % 4
        if q < 3:
            n = [w * .4, w, w * .6][q]
            p.px(x + (w - n) / 2, y, x + (w + n) / 2, y, ['#64a4b0', '#f0f8e8', '#a0d0d0'][q])
    return p


# ----------------------------------------------------------------------
def yard(p, gy, shadows, extra=None):
    """the A-frame's yard late in the day, with shadows already on the grass"""
    im, c, pal = cabin(p.w, p.h, gy, 'gold', 24, False, layer='arr')
    R = random.Random(3)
    for x, y, rx, ry in shadows:
        blob(c, x, y, rx, ry, 1, ('grass', 'gravel'))
    if extra:
        extra(c, R)
    p.low(np.asarray(c.image(pal)).astype(float))


def onesky(im):
    """one step fewer in the evening sky: the gable's tiles have no room for it"""
    a = np.asarray(im).copy()
    a[(a == (120, 136, 200)).all(-1)] = (160, 152, 200)
    return Image.fromarray(a)


def lilac(im):
    """the greys of smoke, hood and far bush take the sky's own lilac: one palette entry, two jobs"""
    a = np.asarray(im).astype(int)
    d = np.abs(a - (136, 128, 152)).sum(-1)
    m = (d <= 40) & (a[..., 2] > a[..., 1])
    a[m] = (160, 152, 200)
    return Image.fromarray(a.astype(np.uint8))


@scene('aframe', ticks(8, 8))
def aframe_scene(t):
    """the first fire of the weekend"""
    def bg(p):
        yard(p, 92, [(106, 124, 26, 3), (166, 124, 24, 3), (56, 154, 34, 5), (214, 158, 34, 5), (124, 150, 44, 5), (34, 166, 40, 4)])
        adirondack(p, 124, 104, 12, '#189898', 0)
        adirondack(p, 180, 105, 12, '#d02c38', 0)
        campchair(p, 92, 106, 21, '#30589c')
        chair_sit(p, 92, 105, 26, 0, dict(cut='long', hair='#40281c', face='smile'), '#786880', '#2c4468', ground_y=122)
        can(p, 92, 98, 2.6, '#38a058')
        campchair(p, 150, 106, 21, '#30589c')
        chair_sit(p, 150, 105, 26, 0, dict(hat='pom', hatc='#3860a8', hatb='#f8f0e0', face='grin', hair='#6a4428', cut='bob'), '#d8a030', '#605058', ground_y=122, skin='warm')
        campchair(p, 38, 122, 25, '#303858')
        adirondack(p, 202, 128, 27, '#d02c38', -1, front=False)
        log(p, 6, 150, 34, 158, 10, '#704840', '#e8c080')
        log(p, 2, 159, 28, 165, 9, '#704840', '#e8c080')
        log(p, 16, 144, 40, 151, 9, '#704840', '#e8c080')
    p = backdrop('aframe', CARD, bg)
    p.post = both(onesky, lilac)
    st = math.sin(2 * math.pi * t * 2)
    chair_sit(p, 36, 124, 38, 1, dict(hat='hood', hatc='#b8c0d0', face='sing' if st > -.3 else 'smile', look='shut', turn=.45, tilt=6 + 2 * math.sin(2 * math.pi * t), hair='#30241c'), '#2c3450', '#b09068',
              plays=(43, 113, 10.5, -14, '#e0a050', st, 0), shoes='#503448', ground_y=153, inner='#b8c0d0')
    smoke(p, 114, 122, 84, t, w=15, col='#e8dcd8', alpha=.75, n=7, drift=-12)
    firepit(p, 114, 136, 60, stone='#a89890', t=t, h=33)
    chair_sit(p, 202, 128, 38, -1, dict(hat='toque', hatc='#584c64', face='grin', turn=-.5, hair='#3a2c24', beard='stubble'), '#9890a0', '#4c70a8', cross=True,
              hands=((-.36, .44, -.40, .60), (.32, .44, -.06, .58)), ground_y=156, inner='#d85040', shoes='#302838', skin='warm')
    adirondack(p, 202, 128, 27, '#d02c38', -1, back=False)
    can(p, 187, 121, 3.4, '#f0e8d8')
    p.poly([(214, 168), (222, 140), (244, 134), (244, 168)], '#106070', lw=.9)
    p.poly([(206, 146), (244, 138), (244, 145), (207, 152)], '#48c8b8', lw=.9)
    return p


# ----------------------------------------------------------------------
def farm_lawn(seed, puffs, pondy=(88, 97), pal=DAY, shadows=(), flowers=90, bushes=((84, 34, 16), (158, 40, 20), (120, 30, 12)), hs=(26, 50), gap0=66, gap1=176):
    """the big lawn by the farmhouse pond: sky, far ridge, spruces, water, grass"""
    R = random.Random(seed)
    c = canvas(240, 168, pal)
    y0, y1 = pondy
    bands(c, R, 'sky', 0, y0 - 4, [0, 1, 2, 3, 4, 5])
    for q in puffs:
        puff(c, *q, R)
    ridge(c, R, 'far', y0 - 20, 4, 1.0)
    spruces(c, R, 'mid', y0 - 4, (16, 30), gap=8, half=.2, lo=0, hi=2)
    spruces(c, R, 'pine', y0, hs, x1=gap0, gap=11)
    spruces(c, R, 'pine', y0, (hs[0] - 2, hs[1] - 4), x0=gap1, gap=11)
    for x, w, h in bushes:
        bush(c, R, 'leaf', x, y0, w, h, small=True)
    pond(c, R, pal, y0, y1 + 3, glint=3)
    meadow(c, R, y1, flowers=flowers, edge=lambda x: y1 + 1.5 * math.sin(x * .05))
    for x, y, rx, ry in shadows:
        blob(c, x, y, rx, ry, 1)
    return c, R


@scene('archers', [(0, 50), (1, 6), (0, 30), (2, 12), (3, 12), (2, 12), (3, 16)])
def archers(t):
    """five friends, two bows, no witnesses"""
    def bg(p):
        c, R = farm_lawn(7, [(38, 30, 56, 14), (138, 24, 78, 18), (222, 52, 44, 10), (92, 60, 34, 7)])
        fringe(c, R, 170, 'grass', 0, 34, (10, 20), lo=0, hi=4)
        fringe(c, R, 170, 'grass', 212, 240, (10, 22), lo=0, hi=4)
        put(p, c, DAY)
    p = backdrop('archers', CARD, bg)
    k = int(t)
    up = -3 if k == 3 else 0
    wink = 'shut' if k == 1 else 0

    def bow(x, y, s, d):
        """one clean recurve: grip at (x, y), belly toward d, string straight"""
        y += s
        p.line([(x - d * 8, y - 27), (x - d * 8, y + 27)], .9, '#f8f0d8')
        p.curve([(x - d * 6, y - 32), (x - d * 8, y - 27), (x - d * 2, y - 16), (x + d * 1, y), (x - d * 2, y + 16), (x - d * 8, y + 27), (x - d * 6, y + 32)], [1.5, 2.2, 3.0, 3.6, 3.0, 2.2, 1.5], '#a04830', lw=.9)
        p.limb([(x + d, y - 4), (x + d, y + 4)], 4, '#483040', lw=.6)
    arm = lambda a, b: dict(arms=((-.22, .06), (.22, .06)), hands=((-.30, .05), (.30, .05)))
    for q in (0, 1):                  # arms first: they pass behind everybody's necks
        P(p, 60, 158, 98, dict(hat='cap', hatc='#d8c8a0', hair='#3a281c', specs='shades', face='grin', turn=.15), dict(arms=((-.26, -.06), (.24, .10)), hands=((-.31, -.34), (.34, .06)), lean=.03),
          top='#586898', sleeve='short', pants='#384870', skin='warm', shoes='#584840', back=('aR',), noarms=q == 1)
        P(p, 153, 156, 96, dict(hat='cap', hatc='#207888', hair='#50341c', face='smile', turn=-.1, tilt=4), arm(0, 0), top='#f0e8d0', sleeve='short', pants='#4c6494', skin='fair', back=('aL', 'aR'), noarms=q == 1)
        P(p, 120, 158, 98, dict(hat='cap', hatc='#983848', hair='#3c281c', face='grin', turn=0, look=wink), arm(0, 0), top='#2c3860', sleeve='short', pants='#ccb080', skin='fair', back=('aL', 'aR'), noarms=q == 1)
        P(p, 89, 158, 84, dict(hat='cap', hatc='#f4f0e4', hatb='#3058a8', hair='#38201c', cut='pony', face='grin', turn=.1, tilt=5), dict(arms=((-.25, .20), (.22, .02)), hands=((-.14, .33), (.32, -.06))), top='#d05860', sleeve='short', pants='#383448', skin='warm', back=('aR',), noarms=q == 1)
        P(p, 188, 158 + up, 100, dict(cut='short', hair='#a86034', specs='shades', face='laugh', turn=-.15), dict(arms=((-.24, .08), (.24, -.02)), hands=((-.34, .04), (.32, -.30)), lean=-.03), top='#f8f8f0', sleeve='short', pants='#302c40', skin='pink', back=('aL',), noarms=q == 1)
    bow(29, 57, 0, -1)
    bow(220, 58 + up, 0, 1)
    for hx, hy, s in ((29, 57, 'warm'), (220, 58 + up, 'pink'), (104, 95, 'warm'), (136, 93, 'fair'), (167, 94, 'pink' if not up else 'pink')):
        hand(p, hx, hy, s, 3.6)
    return p


# ----------------------------------------------------------------------
@scene('badm', [(0, 8), (1, 6), (2, 4), (3, 6), (4, 5), (5, 5), (6, 7), (7, 12)])
def badm(t):
    """the smash, the birdie and the line judge"""
    def bg(p):
        c, R = farm_lawn(12, [(178, 60, 62, 13), (224, 22, 54, 12), (8, 66, 46, 11), (112, 74, 44, 8)], (102, 110), flowers=30,
                         bushes=((96, 44, 14), (150, 36, 12)), hs=(20, 38), gap0=74, gap1=150)
        broadleaf(c, R, 'leaf', 232, 121, 86, 74, gap=5)
        blob(c, 226, 123, 26, 3, 1)
        # the court: mown a shade lighter, taped lines
        c.shade(c.poly([(8, 122), (232, 118), (240, 166), (0, 168)]), 1, ['grass'])
        for a, b in (((4, 160), (236, 154)), ((18, 124), (4, 160))):
            c.fill(c.line(*a, *b), 'white', 2)
        put(p, c, DAY)
        # the net, posts and guy lines
        p.shadow(p.m_poly((133, 144), (138, 142), (176, 146), (170, 148)))
        for x in range(134, 166):                          # a regular mesh, whole pixels only
            top = int(round(88 - (x - 133) * .18))
            for y in range(top, top + 24 - (x - 133) // 8):
                if (x - 134) % 4 == 0 or (y - top) % 4 == 0:
                    p.px(x, y, x, y, '#b8ccd8')
            p.px(x, top - 1, x, top, '#fffcf0')
        p.limb([(133, 143), (133, 86)], 2.6, '#e8b838', lw=.8)
        p.limb([(166, 122), (166, 80)], 2.2, '#e8b838', lw=.8)
        p.line([(133, 87), (117, 147)], .7, '#f8e080')
    p = backdrop('badm', CARD, bg)
    k = int(t)

    def racket(h, ang):
        a = math.radians(ang)
        ux, uy = math.cos(a), math.sin(a)
        p.limb([(h[0] - ux * 3, h[1] - uy * 3), (h[0] + ux * 13, h[1] + uy * 13)], 1.8, '#30304c', lw=.7)
        c = (h[0] + ux * 21, h[1] + uy * 21)
        p.fill(p.m_ell(c[0], c[1], 7.6, 5.4, ang), '#d8f0f0', .55)
        m = p.sub(p.m_ell(c[0], c[1], 9.6, 7.2, ang), p.m_ell(c[0], c[1], 7.2, 4.9, ang))
        p.paint(m, '#189898', lw=.7, sh=False, hi=False)
    J, H = P(p, 206, 158, 88, dict(hat='cap', hatc='#d0b878', hair='#40301c', face='smile' if k in (3, 4, 5) else 'flat', turn=-.45, beard='stubble', look=-1 if k in (3, 4) else 0),
             dict(arms=((-.22, .17), (.15, .28)), hands=((-.07, -.02), (.20, .48)), lean=.02), top='#d8a040', sleeve='short', pants='#38406c', skin='fair')
    racket(J['hR'], 84)
    hand(p, J['hR'][0], J['hR'][1], 'fair', 3.4)
    x, y, h = 62, 160, 104
    lean = {0: -.04, 1: -.16, 2: -.20, 3: .10, 4: .26, 5: .22, 6: .10, 7: 0}[k]
    hop = {2: 4, 3: 8, 4: 3}.get(k, 0)
    hr = {0: (-20, -8), 1: (-28, -22), 2: (-26, -34), 3: (10, -48), 4: (38, -8), 5: (36, 14), 6: (20, 20), 7: (-33, 4)}[k]
    er = {0: (-26, 8), 1: (-26, -2), 2: (-24, -10), 3: (-2, -24), 4: (18, 0), 5: (16, 14), 6: (4, 20), 7: (-25, 18)}[k]
    p.shadow(p.m_ell(x + 10 + lean * 20, y + 1, 26 - hop, 3.4))
    J, H = stand(x, y - hop, h, lean=lean, spread=.17, d=(-.6, .9))
    n = J['neck']
    J['eL'], J['hL'] = (n[0] + er[0], n[1] + er[1]), (n[0] + hr[0], n[1] + hr[1])
    pt = k in (0, 1, 2, 3)
    J['eR'], J['hR'] = ((n[0] + 26, n[1] + 2), (n[0] + 46, n[1] + 2 - (k % 2) * 2)) if pt else ((n[0] + 25, n[1] + 17), (n[0] + 41, n[1] + 6))
    if k in (2, 3):
        J['fL'] = (J['fL'][0] - 4, J['fL'][1] - 5)
    ang = {0: 230, 1: 215, 2: 240, 3: -62, 4: 26, 5: 60, 6: 40, 7: 250}[k]
    front = k in (3, 4, 5, 6)
    if not front:
        racket(J['hL'], ang)
    person(p, J, dict(H, hat='back', hatc='#2870c8', hair='#b0683c', face={3: 'yell', 4: 'yell', 5: 'grin'}.get(k, 'grin'), turn=.5, brow=1 if k in (2, 3) else 0),
           top='#f8f8f0', sleeve='none', pants='#f0e0c8', legs='short', shoes='#483848', skin='pink')
    x0, y0 = x + lean * 10, y - hop + 6
    p.fill(p.both(p.u(*[p.m_ell(x0 + dx, y0 + dy, 2.7, 2.0, 40) for dx, dy in ((-17, -32), (-9, -40), (-13, -26), (9, -38), (17, -30), (13, -25), (-2, -44))]),
                  p.u(p.m_limb([J['pL'], J['kL']], 8), p.m_limb([J['pR'], J['kR']], 8))), '#c04858')
    if front:
        racket(J['hL'], ang)
        hand(p, J['hL'][0], J['hL'][1], 'pink', 4)
    B = {0: (178, 26, 200), 1: (144, 13, 185), 2: (114, 9, 172), 3: (92, 14, 150), 4: (142, 52, 20), 5: (194, 78, 28), 6: None, 7: (222, 40, 215)}[k]
    if B:
        bx, by, a = B
        a = math.radians(a)
        ux, uy = math.cos(a), math.sin(a)
        p.poly([(bx, by - 1), (bx - ux * 9 - uy * 5, by - uy * 9 + ux * 5), (bx - ux * 9 + uy * 5, by - uy * 9 - ux * 5)], '#fcfcf4', lw=.8)
        p.ell(bx, by, 2.7, 2.7, '#f05848', lw=.8, d=.6)
        if k in (4, 5):
            for q in (-3, 0, 3):
                p.line([(bx - ux * 13 - uy * q, by - uy * 13 + ux * q), (bx - ux * (34 - abs(q) * 3) - uy * q, by - uy * (34 - abs(q) * 3) + ux * q)], .9, '#fcfcf4')
    if k == 3:
        for i in range(8):
            a = i * math.pi / 4 + .3
            p.line([(92 + math.cos(a) * 7, 14 + math.sin(a) * 7), (92 + math.cos(a) * 15, 14 + math.sin(a) * 15)], [2.2, .6], '#fff8b0')
    return p


# ----------------------------------------------------------------------
def pennyhead(p, x, y, R, turn=0.0, face='calm', look=0, perk=0):
    """small, black, tan and very sure of herself: bat ears (one never quite
    stands up), a black blaze down the nose, frost on the chin"""
    t = turn
    blk, tan, sheen = '#30283c', '#cc8040', '#585070'
    P_ = lambda u, v: (x + u * R, y + v * R)
    E = lambda u, v, a, b, r=0: p.m_ell(x + u * R, y + v * R, a * R, b * R, r)
    G = lambda *q: p.m_poly(*[P_(*k) for k in q])
    S = lambda q, w: p.m_spline([P_(*k) for k in q], [v * R for v in w])
    # ears
    e = perk * .10
    p.paint(G((-.80 + t * .1, -.10), (-1.16, -.86 - e), (-1.02, -1.34 - e), (-.60, -1.02), (-.10, -.62)), blk, lw=1.1, d=2.5, hi=sheen)
    p.fill(G((-.74 + t * .1, -.36), (-.98, -.86 - e), (-.92, -1.12 - e), (-.62, -.88), (-.36, -.58)), '#a05860')
    p.fill(G((-.60 + t * .1, -.36), (-.70, -.72), (-.40, -.58)), '#703848')
    p.paint(G((.80 + t * .1, -.10), (1.08, -.80 - e), (.98, -1.12 - e), (.60, -1.00), (.10, -.62)), blk, lw=1.1, d=2.5, hi=sheen)
    p.fill(G((.74 + t * .1, -.36), (.92, -.80 - e), (.62, -.84), (.36, -.58)), '#a05860')
    p.paint(G((.56, -1.06 - e), (1.02, -1.18 - e), (1.36, -.76), (1.30, -.52), (.98, -.74 - e)), blk, lw=1.0, d=2, hi=sheen)
    # skull and cheeks
    sk = p.u(E(0, -.22, .80, .66), E(t * .05, .16, .70, .56), E(t * .16, .42, .50, .40))
    p.paint(sk, blk, lw=1.1, d=4, hi=sheen)
    for u0, u1, v in ((-.50, -.16, -.70), (-.62, -.40, -.56), (-.34, -.14, -.60)):
        p.fill(S([(u0, v + .06), ((u0 + u1) / 2, v), (u1, v + .01)], [.02, .06, .02]), sheen)
    for s in (-1, 1):                                   # tan cheeks
        p.fill(p.both(sk, S([(s * .62 + t * .1, .06), (s * .52 + t * .14, .38), (s * .22 + t * .3, .56)], [.20, .42, .40])), tan)
        p.fill(p.both(sk, S([(s * .66 + t * .1, .20), (s * .50 + t * .14, .58)], [.05, .10])), '#a05838')
    # brows and eyes
    for s in (-1, 1):
        k = 1 - .22 * max(0, s * t)
        cx = t * .22 + s * .40 * k
        p.fill(E(cx - s * .02, -.40 - perk * .04, .13 * k, .075, s * 14), '#e09850')
        if face == 'chomp' or look == 'shut':
            p.fill(S([(cx - .15, -.08), (cx, -.15), (cx + .15, -.08)], [.04, .09, .04]), '#120c1c')
            p.fill(S([(cx - .13, -.02), (cx, -.07), (cx + .13, -.02)], [.02, .05, .02]), sheen)
            continue
        p.fill(E(cx, -.10, .175 * k, .175), '#120c1c')
        q = look * .07
        p.fill(E(cx + q, -.09, .13 * k, .14), '#8c4c28')
        p.fill(E(cx + q, -.09, .085 * k, .10), '#120c1c')
        p.fill(E(cx + q - .05, -.15, .05, .05), '#ffffff')
        p.fill(S([(cx - .13, .08), (cx, .11), (cx + .13, .08)], [.02, .04, .02]), '#704038')
    # the snout comes toward us
    nx, ny = t * .56, .36
    if face == 'chomp':
        ny -= .10
    mz = p.u(S([(t * .24, .16), (nx, ny + .06)], [.60, .56]), E(nx, ny + .16, .33, .20))
    if face in ('pant', 'chomp'):
        d = .30 if face == 'pant' else .40
        p.paint(p.u(E(nx * .92, ny + .30, .25, d * .72), E(nx * .92, ny + .30 + d * .4, .19, d * .5)), tan, lw=1.0, d=2)
        p.fill(E(nx * .92, ny + .30, .18, d * .62), '#701828')
        if face == 'pant':
            p.paint(S([(nx * .92, ny + .30), (nx * .92 + .02, ny + .54), (nx * .92 + .05, ny + .72)], [.24, .26, .20]), '#f07880', lw=.8, d=1.5)
            p.fill(S([(nx * .92 + .01, ny + .34), (nx * .92 + .03, ny + .62)], [.03, .03]), '#c04860')
        else:
            for s in (-1, 1):
                p.fill(G((nx + s * .20, ny + .24), (nx + s * .10, ny + .24), (nx + s * .15, ny + .40)), '#fffaf0')
    p.paint(mz, tan, lw=.9, line=face in ('pant', 'chomp'), d=3, hi=False, sh='#a85c34')
    p.fill(p.sub(p.both(mz, E(nx - .02, ny + .16, .30, .18)), E(nx, ny + .02, .2, .12)), '#e8b880')
    p.fill(p.both(mz, E(nx - .02, ny + .28, .20, .07)), '#f0d8c0')
    p.fill(S([(t * .14, -.30), (t * .30, .04), (nx, ny - .08)], [.34, .24, .22]), blk)
    p.fill(S([(t * .10 - .06, -.24), (t * .28 - .06, .04), (nx - .06, ny - .12)], [.03, .05, .03]), sheen)
    p.paint(p.u(E(nx, ny - .03, .165, .105), E(nx, ny + .04, .09, .08)), '#1c1424', lw=.6, sh=False, hi=False)
    p.fill(E(nx - .06, ny - .07, .055, .03), '#a8a0c0')
    if face == 'calm':
        p.fill(S([(nx, ny + .10), (nx, ny + .20)], [.035, .035]), '#4c2028')
        p.fill(S([(nx - .25, ny + .17), (nx - .12, ny + .25), (nx, ny + .20), (nx + .12, ny + .25), (nx + .27, ny + .15)], [.03, .05, .04, .05, .03]), '#4c2028')


# ----------------------------------------------------------------------
@scene('penny', [(0, 14), (1, 5), (2, 5), (3, 5), (4, 5), (5, 5), (6, 5), (7, 16), (8, 30)])
def penny(t):
    """Penny, and the last thing that fly ever saw"""
    def bg(p):
        # deep spring woods: light from the upper left, a deck in front
        R = random.Random(6)
        c = canvas(240, 168, WOOD)
        c.fill(c.rect(0, 0, 239, 167), 'air', 2)
        bands(c, R, 'air', 0, 100, [4, 4, 3, 3, 2])
        for i in range(9):                                 # far trunks, one flat tone
            x = 8 + i * 29 + R.randrange(-7, 7)
            w = R.randrange(2, 5)
            c.fill(c.rect(x, 0, x + w, 104), 'air', 1)
            c.fill(c.rect(x, 0, x, 104), 'air', 3)
        for x, y, w, h in ((20, 104, 70, 34), (92, 106, 60, 24), (214, 106, 84, 40), (160, 104, 50, 22)):
            bush(c, R, 'leaf', x, y, w, h, base=2)
        for x, w in ((34, 11), (222, 13)):                 # two near trunks
            for y in range(0, 116):
                b = int(1.5 * math.sin(y * .05 + x)) + (2 if y > 108 else 0)
                for j in range(-b if y > 108 else 0, w + (b if y > 108 else 0)):
                    v = 3 if j < 3 else 2 if j < w * .6 else 1
                    c.dot(x + j, y, 'bark', v)
            for k in range(26):
                yy, xx = R.randrange(0, 110), x + R.randrange(1, w - 2)
                for q in range(R.randrange(4, 10)):
                    c.dot(xx, yy + q, 'bark', max(0, c.lev[min(112, yy + q), xx] - 1))
        leaves(c, R, 'leaf', [(24, -2, 44, 20), (76, -4, 40, 14)], base=2, span=3, gap=5)
        leaves(c, R, 'leaf', [(226, -2, 40, 22), (176, -6, 34, 13)], base=2, span=3, gap=5)
        meadow(c, R, 102, 122, base=3)
        # the deck
        c.fill(c.rect(0, 120, 239, 167), 'wood', 4)
        for i, y in enumerate((120, 128, 139, 153)):
            c.fill(c.rect(0, y, 239, y), 'wood', 1)
            c.fill(c.rect(0, y + 1, 239, y + 1), 'wood', 5)
            for k in range(9):
                x = R.randrange(-10, 230)
                c.fill(c.rect(x, y + 3 + R.randrange(0, 7 + i), x + R.randrange(14, 44), 0), 'wood', 3) if 0 else None
            for k in range(7 + i * 2):
                x, yy = R.randrange(-10, 230), y + R.randrange(3, 8 + i * 2)
                if yy < 168:
                    c.fill(c.rect(x, yy, x + R.randrange(12, 46), yy), 'wood', 3)
        blob(c, 134, 164, 92, 9, 2, ('wood',))
        put(p, c, WOOD)
    p = backdrop('penny', CARD, bg)
    k = int(t)
    fly = {0: (54, 44), 1: (74, 26), 2: (112, 14), 3: (152, 20), 4: (186, 44), 5: (190, 70), 6: None, 7: None, 8: None}[k]
    hx, hy = {5: (128, 74), 6: (142, 80), 7: (124, 72)}.get(k, (120, 72))
    blk, tan, blk2 = '#2c2434', '#cc8040', '#463a50'
    neck = p.u(p.m_spline([(hx, hy + 14), (118, 120), (106, 178)], [44, 62, 118]), p.m_ell(96, 176, 74, 42))
    p.paint(neck, blk, lw=1.1, d=4)
    plane, sheen = '#40384c', '#585070'
    p.fill(p.both(neck, p.m_spline([(84, 134), (70, 150), (62, 176)], [16, 30, 40])), plane)       # shoulder
    p.fill(p.both(neck, p.m_spline([(80, 134), (62, 148), (48, 172)], [5, 9, 12])), sheen)
    for q in (-1, 1):                                       # forelegs
        lx = 126 + q * 17
        p.fill(p.both(neck, p.m_spline([(lx + q * 2, 142), (lx, 158), (lx - q, 178)], [15, 14, 13])), plane)
        p.fill(p.both(neck, p.m_spline([(lx - 5, 146), (lx - 6, 176)], [2, 2])), sheen)
    bib = p.both(neck, p.u(p.m_spline([(113, 132), (117, 142), (125, 150)], [10, 13, 9]), p.m_spline([(141, 132), (136, 142), (128, 150)], [10, 13, 9])))
    p.fill(bib, tan)
    p.fill(p.both(bib, p.m_spline([(110, 132), (114, 142), (120, 148)], [3, 4, 2])), '#e8a868')
    for x, y in ((108, 141), (112, 147), (119, 152), (126, 155), (133, 151), (140, 146), (145, 139)):   # fur steps
        p.fill(p.m_poly((x - 2, y - 3), (x + 2, y - 3), (x, y + 2)), tan)
    p.paint(p.both(neck, p.m_spline([(74, 104), (122, 123), (168, 102)], 10)), '#d83038', lw=1.0)
    p.ell(128, 131, 6.5, 6.5, '#f0c848', lw=.9)
    p.fill(p.m_ell(126, 129, 2, 2), '#fff4b8')
    turn = .5 if k in (3, 4, 5, 6) else (-.35 if k in (0, 1) else (0 if k == 8 else .1))
    pennyhead(p, hx, hy, 42, turn * 1.1, face='chomp' if k == 6 else ('pant' if k == 8 else 'calm'), perk=(1 if k in (2, 3, 4, 5) else 0),
              look='shut' if k == 7 else (-1 if k in (0, 1) else 0 if k in (2, 8) else 1))
    if fly:
        x, y = fly
        p.fill(p.m_ell(x - 3, y - 3.5, 3.6, 2.2, 40), '#f4f8ff', .9)
        p.fill(p.m_ell(x + 3, y - 3.5, 3.6, 2.2, -40), '#f4f8ff', .9)
        p.ell(x, y, 3.0, 2.3, '#201820', lw=.5, sh=False, hi=False)
        if k < 6:
            prev = {0: (40, 60), 1: (54, 44), 2: (74, 26), 3: (112, 14), 4: (152, 20), 5: (186, 44)}[k]
            for i in range(1, 5):
                u = i / 5
                p.fill(p.m_ell(prev[0] + (x - prev[0]) * u, prev[1] + (y - prev[1]) * u, .9, .9), '#ffffff', .9)
    if k == 6:
        for i in range(7):
            a = -.9 + i * .42
            p.line([(178 + math.cos(a) * 8, 96 + math.sin(a) * 8), (178 + math.cos(a) * 20, 96 + math.sin(a) * 20)], [2.4, .4], '#fffbd0')
    return p


# ----------------------------------------------------------------------
@scene('chop', [(0, 46), (1, 10), (2, 5), (3, 5), (4, 6), (5, 8), (6, 70)])
def chop(t):
    """stand back"""
    def bg(p):
        yard(p, 104, [(84, 162, 42, 5), (164, 160, 34, 4)])
        for a, b, c, e in ((196, 156, 226, 160), (204, 148, 232, 151), (190, 164, 218, 168)):
            log(p, a, b, c, e, 9, '#704840', '#e8c080')
    p = backdrop('chop', CARD, bg)
    p.post = onesky
    k = int(t)
    yay = k >= 5
    up = dict(arms=((-.24, -.08), (.24, -.08)), hands=((-.26, -.36), (.26, -.36)))
    rest = dict(arms=((-.14, .26), (.14, .26)), hands=((-.05, .36), (.08, .36)))
    fold = dict(arms=((-.18, .22), (.18, .22)), hands=((.08, .20), (-.08, .25)))
    mug = dict(arms=((-.16, .24), (.17, .18)), hands=((-.06, .38), (.10, .06)))
    one = dict(arms=((-.14, .26), (.24, -.06)), hands=((-.05, .36), (.28, -.34)))
    crew = [(116, 42, dict(hat='cap', hatc='#3868a8', hair='#30241c', turn=.3), dict(top='#5890b8', pants='#c0b090'), mug, one, 'smile'),
            (138, 38, dict(cut='bob', hair='#5c3420', turn=.1), dict(top='#d05860', pants='#38405c', skin='warm'), rest, up, 'smile'),
            (155, 44, dict(cut='short', beard='full', hair='#503020', turn=-.1), dict(top='#e0d8c0', pants='#4c4840'), fold, fold, 'flat'),
            (192, 41, dict(hat='toque', hatc='#48906c', hair='#803c20', turn=-.4), dict(top='#406048', pants='#50586c'), rest, up, 'smile')]
    for i, (x, h, H, kw, was, now, f) in enumerate(crew):
        hop = 2 * (yay and i in (1, 3) and k == 5)
        P(p, x, 99 - hop, h, dict(H, face=('grin' if i == 2 else 'laugh') if yay else ('ooh' if k in (2, 3, 4) else f)), now if yay else was, sh=0, **kw)
        if was is mug and not yay:
            p.px(119, 70, 122, 73, '#f8f0e0')
    railing(p, 127, 162, 99, 12, col='#c88048', posts=2)
    railing(p, 178, 205, 99, 12, col='#c88048', posts=2)
    # block and log
    bx, by = 150, 134
    p.poly([(bx - 13, by), (bx + 13, by), (bx + 14, by + 26), (bx - 14, by + 26)], '#8c6048', lw=.9, d=4)
    for q, a, b in ((-9, 6, 22), (-5, 8, 17), (-1, 5, 24), (3, 9, 19), (7, 6, 23), (10, 8, 18)):      # bark
        p.px(bx + q, by + a, bx + q, by + b, '#603c40')
    p.ell(bx, by, 13, 4.4, '#e8c890', lw=.8, sh=False, hi=False)
    for q in (.70, .38):                                    # rings
        p.fill(p.sub(p.m_ell(bx, by, 13 * q, 4.4 * q), p.m_ell(bx, by, 13 * q - 1.2, 4.4 * q - .9)), '#b88858')
    if k < 4:
        p.poly([(bx - 8, by - 20), (bx + 8, by - 20), (bx + 8, by), (bx - 8, by)], '#8c6444', lw=.9)
        for q in (-5, -1, 3):
            p.px(bx + q, by - 15 + (q + 5) // 2, bx + q, by - 3, '#603c40')
        p.ell(bx, by - 20, 8, 3, '#e8c890', lw=.8, sh=False, hi=False)
        p.fill(p.sub(p.m_ell(bx, by - 20, 4.6, 1.8), p.m_ell(bx, by - 20, 3.2, .9)), '#b88858')
    else:
        u = {4: .35, 5: .8, 6: 1}[k]
        for s in (-1, 1):
            a = s * (8 + 40 * u)
            cx, cy = bx + s * (6 + 17 * u), by - 10 + (22 * u * u if k > 4 else 2) - (6 if k == 5 else 0) + (10 if k == 6 else 0)
            w = lambda uu, vv: (cx + uu * math.cos(math.radians(a)) - vv * math.sin(math.radians(a)), cy + uu * math.sin(math.radians(a)) + vv * math.cos(math.radians(a)))
            p.poly([w(-4, -10), w(4, -10), w(4, 10), w(-4, 10)], '#8c6444', lw=.9)
            p.poly([w(-s * 4, -10), w(-s * 1, -10), w(-s * 1, 10), w(-s * 4, 10)], '#f0d09c', lw=.7)
        if k < 6:
            rr = random.Random(k)
            for i in range(16):
                a = rr.uniform(math.pi, 2 * math.pi)
                q = rr.uniform(14, 34) * (1 if k == 4 else 1.35)
                x, y = bx + math.cos(a) * q, by - 8 + math.sin(a) * q * .8 + (6 if k == 5 else 0)
                p.poly([(x, y - 2), (x + 2.4, y), (x, y + 1.6)], '#f0d09c', lw=.6)
        if k == 4:
            for i in range(9):
                a = math.pi + math.pi * (i + .5) / 9
                p.line([(bx + math.cos(a) * 14, by - 14 + math.sin(a) * 12), (bx + math.cos(a) * 26, by - 14 + math.sin(a) * 24)], [2.2, .4], '#fffbe0')
    # the axe person: black tee, khaki shorts, white runners
    x, y, h = 70, 160, 98
    lean = {0: -.10, 1: -.16, 2: .12, 3: .42, 4: .46, 5: .44, 6: .08}[k]
    dip = {3: 5, 4: 7, 5: 6}.get(k, 0)
    J, H = stand(x, y, h, lean=lean, spread=.15, d=(-.3, .9))
    for q in ('neck', 'sL', 'sR'):
        J[q] = (J[q][0], J[q][1] + dip * 1.6)
    J['pL'], J['pR'] = (J['pL'][0] - dip * .7, J['pL'][1] + dip), (J['pR'][0] - dip * .7, J['pR'][1] + dip)
    n = J['neck']
    H['y'] += dip * 1.6
    hand = {0: (4, -50), 1: (-8, -48), 2: (28, -30), 3: (38, 12), 4: (35, 18), 5: (36, 21), 6: (26, 26)}[k]
    grip = (n[0] + hand[0], n[1] + hand[1])
    ang = {0: 200, 1: 236, 2: -62, 3: -14, 4: 4, 5: 8, 6: 82}[k]
    a = math.radians(ang)
    tip = (grip[0] + math.cos(a) * 32, grip[1] + math.sin(a) * 32)
    butt = (grip[0] - math.cos(a) * 12, grip[1] - math.sin(a) * 12)
    if k == 6:
        tip, butt = (grip[0] + 6, y - 2), (grip[0] - 1, grip[1] - 6)
        a = math.atan2(tip[1] - butt[1], tip[0] - butt[0])
    mid = lambda s, o: ((s[0] + grip[0]) / 2 + o[0], (s[1] + grip[1]) / 2 + o[1])
    J['hL'], J['hR'] = (grip[0] - math.cos(a) * 5, grip[1] - math.sin(a) * 5), (grip[0] + math.cos(a) * 3, grip[1] + math.sin(a) * 3)
    J['eL'] = mid(J['sL'], (-9 if k < 2 else 2, 6 if k < 2 else 8))
    J['eR'] = mid(J['sR'], (13 if k < 2 else 6, 8 if k < 2 else 4))
    if k < 2:                          # low hand left, high hand right: no crossed arms
        J['hL'], J['hR'] = J['hR'], J['hL']
        J['hL'], J['hR'] = min(J['hL'], J['hR']), max(J['hL'], J['hR'])

    def axe():
        p.limb([butt, tip], 2.6, '#e0a860', lw=.8)
        ux, uy = math.cos(a), math.sin(a)
        s = 1 if k != 6 else -1
        q = lambda al, si: (tip[0] + ux * al - uy * si * s, tip[1] + uy * al + ux * si * s)
        p.poly([q(-5, -3), q(2, -3), q(4, 9), q(-7, 9), q(-4, 2)], '#c03028', lw=.8)
        p.poly([q(3.6, 7), q(4, 11), q(-7.6, 11), q(-6.6, 7)], '#e8eef4', lw=.7)
    if k in (0, 1):
        axe()
    face = {0: 'flat', 1: 'flat', 2: 'yell', 3: 'yell', 4: 'yell', 5: 'grin', 6: 'laugh'}[k]
    person(p, J, dict(H, hair='#503020', cut='short', face=face, turn=.55, brow=1.4 if k < 5 else 0, tilt=0 if k < 3 else (14 if k < 6 else 0)), top='#282830', sleeve='short', pants='#c8b088', legs='short', shoes='#f4f4f4', sock='#f4f4f4',
           skin='pink', over=axe if k not in (0, 1) else None)
    if k in (2,):
        for i in range(3):
            p.fill(p.m_spline([(n[0] - 6 - i * 3, n[1] - 62 - i * 4), (n[0] + 24 + i * 2, n[1] - 62 - i * 5), (n[0] + 52 + i * 3, n[1] - 44 - i * 5)], [.2, 1.6 - i * .4, .4]), '#ffffff', .8)
    return p


# ----------------------------------------------------------------------
def mirror(p, name, y0, h, squash, t):
    """whatever stands on the water, upside down in it, torn into strips"""
    cur, bg = np.asarray(p.done()).astype(float), np.asarray(crisp(_bg[name], p.w, p.h)).astype(float)
    y0 = int(y0)
    m = (cur != bg).any(-1)
    out, al = cur.copy(), np.zeros(m.shape)
    for d in range(min(h, p.h - y0)):
        sy = int(y0 - 1 - d * squash)
        if d > 3 and (d * 5) % 7 in (0, 3):
            continue
        dx = int(round(math.sin(d * .9 + 2 * math.pi * t) * (.6 + d * .07)))
        row = np.roll(m[sy], dx)
        out[y0 + d] = np.roll(cur[sy], dx, 0) * (.62, .66, .72) + np.array((10, 30, 46))
        al[y0 + d] = row
    p.low(out, al)


# ----------------------------------------------------------------------
@scene('raft', ticks(8, 8))
def raft(t):
    """two waves and a small captain"""
    def bg(p):
        R = random.Random(9)
        c = canvas(240, 168, SHADE)
        bands(c, R, 'sky', 0, 56, [2, 3, 4, 5, 5])
        spruces(c, R, 'mid', 46, (20, 40), gap=11, half=.22, hi=3)
        spruces(c, R, 'pine', 56, (44, 62), x1=54, gap=13, half=.25, hi=4)
        spruces(c, R, 'pine', 56, (22, 34), x0=66, x1=112, gap=12, half=.25, hi=4)
        spruces(c, R, 'pine', 56, (38, 58), x0=124, x1=206, gap=14, half=.25, hi=4)
        spruces(c, R, 'pine', 56, (26, 40), x0=214, gap=12, half=.25, hi=4)
        for x, w, h in ((14, 42, 20), (62, 32, 14), (104, 36, 12), (148, 34, 16), (196, 46, 19), (234, 34, 15)):
            bush(c, R, 'leaf', x, 57, w, h, base=1, small=True)
        meadow(c, R, 54, 66, base=4)
        fringe(c, R, 67, 'reed', 0, 240, (4, 9), hi=4, dens=.8)
        c.fill(c.rect(0, 66, 239, 66), 'earth', 0)
        pond(c, R, SHADE, 67, 168, depth=.86, glint=10, ripple=1.1, near=0)
        put(p, c, SHADE)
    p = backdrop('raft', CARD, bg)
    p.open = True
    w = math.sin(2 * math.pi * t)
    bob = round(w * 1.4)
    rr = random.Random(5)
    for i in range(20):
        x, y = rr.uniform(6, 234), rr.uniform(70, 165)
        k = (t + rr.random()) % 1
        if k < .5 and not (50 < x < 200 and 80 < y < 132):
            ln = (2 + (y - 60) * .05) * math.sin(k * 2 * math.pi)
            p.line([(x - ln, y), (x + ln, y)], .8, '#d8f4f8')
    y = 112 + bob
    # inflatable
    p.curve([(56, y - 5), (120, y - 9), (176, y - 5)], [15, 14, 15], '#f0e4b0', lw=1)
    p.curve([(60, y - 11), (118, y - 15), (172, y - 11)], [6, 6, 6], '#f0b838', lw=.8)
    for x, sd, H, kw in ((78, 1, dict(hat='cap', hatc='#f4f0e8', hatb='#3858a8', cut='pony', hair='#3c241c', face='laugh', turn=.2), dict(top='#f06830', pants='#5880b8', skin='warm')),
                         (152, -1, dict(hat='cap', hatc='#e8c468', cut='bob', hair='#6c3c20', specs='shades', face='grin', turn=-.15), dict(top='#e0b830', pants='#a05078', skin='fair'))):
        a = math.sin(2 * math.pi * (t * 2) + (0 if sd > 0 else 1.5))
        n = (x, y - 42)
        o = -1 if sd > 0 else 1
        J = dict(neck=n, sL=(x - 11, n[1] + 4), sR=(x + 11, n[1] + 4), pL=(x - 6, y - 14), pR=(x + 6, y - 14), kL=(x - 9 + sd * 5, y - 21), kR=(x + 9 + sd * 5, y - 20), fL=(x + sd * 15 - 4, y - 9), fR=(x + sd * 17 + 4, y - 9), dL=sd, dR=sd)
        up, dn = ('L', 'R') if sd > 0 else ('R', 'L')
        J['e' + up], J['h' + up] = (x + o * 21, n[1] - 1), (x + o * (24 + a * 4), n[1] - 22)
        J['e' + dn], J['h' + dn] = (x - o * 15, n[1] + 16), (x - o * 9, n[1] + 25)
        person(p, J, dict(dict(x=x, y=n[1] - 13.5, R=13.5), **H), sleeve='none', shoes=kw['pants'], **kw)
        # life vest
        p.fill(p.m_poly((x - 1, n[1] + 4), (x + 1, n[1] + 4), (x + 1, y - 16), (x - 1, y - 16)), '#301820')
        for q in (12, 19):
            p.fill(p.m_poly((x - 11, n[1] + q), (x + 11, n[1] + q), (x + 11, n[1] + q + 1.6), (x - 11, n[1] + q + 1.6)), '#301820')
    # the paddle, in a hand
    p.limb([(80, y - 38), (102, y + 4)], 1.8, '#d0d4e0', lw=.7)
    hand(p, 87, y - 23, 'warm', 3.2)
    # the paddleboard in front and its captain
    p.curve([(36, y + 6), (120, y + 9), (212, y + 4), (226, y + 1)], [4, 8, 6, 2], '#fcfcf8', lw=1)
    p.line([(48, y + 8), (206, y + 7)], 1.2, '#58b0d0')
    dog(p, 192, y + 4, 19, 1, tail=w, headup=.3, face='pant', **PENNY)
    p.poly([(99, y + 1), (105, y - 1), (110, y + 12), (104, y + 14)], '#e04838', lw=.8)
    mirror(p, 'raft', y + 12, 30, 1.45, t)
    for x in (30, 214):
        for i in range(2):
            q = ((t + i * .5) % 1)
            p.line([(x - 8 - q * 10, y + 10 + i), (x + 6 + q * 8, y + 10 + i)], .8, '#c8ecf4', 1 - q)
    return p


# ----------------------------------------------------------------------
@scene('jump', [(0, 5), (.5, 5), (0, 5), (.5, 5), (0, 5), (.5, 5), (1, 14), (2, 5), (3, 6), (4, 6), (5, 6), (6, 6), (7, 6), (8, 7), (9, 8), (10, 26), (11, 14), (10, 14), (11, 14)])
def jump(t):
    """the pond in May. It is as cold as it looks."""
    def bg(p):
        R = random.Random(21)
        c = canvas(240, 168, DAY)
        bands(c, R, 'sky', 0, 58, [0, 1, 2, 3, 4, 5])
        puff(c, 60, 30, 70, 15, R)
        puff(c, 196, 24, 64, 14, R)
        puff(c, 128, 44, 40, 8, R)
        ridge(c, R, 'far', 46, 4, 2.0)
        spruces(c, R, 'mid', 62, (16, 26), gap=8, half=.2, hi=2)
        spruces(c, R, 'pine', 66, (28, 50), x1=52, gap=11)
        spruces(c, R, 'pine', 66, (26, 48), x0=188, gap=11)
        for x, w, h in ((66, 36, 15), (104, 30, 11), (138, 34, 13), (176, 34, 16)):
            bush(c, R, 'leaf', x, 67, w, h, small=True)
        meadow(c, R, 64, 72, base=4)
        fringe(c, R, 73, 'reed', 0, 240, (3, 7), hi=4, dens=.8)
        c.fill(c.rect(0, 73, 239, 73), 'earth', 0)
        pond(c, R, DAY, 74, 168, depth=1.0, glint=9, near=1)
        put(p, c, DAY)
    p = backdrop('jump', CARD, bg)
    p.open = True
    k = int(t)

    def dock():
        p.poly([(52, 134), (188, 134), (214, 170), (26, 170)], '#988c84', lw=1)
        for i in range(1, 6):
            y = 134 + i * i * 1.15 + i
            p.line([(52 - (y - 134) * .72, y), (188 + (y - 134) * .72, y)], .7, '#685c5c')
        for i in range(1, 14):
            u = i / 14
            p.line([(52 + 136 * u, 135), (26 + 188 * u, 170)], .5, '#7c7070')
        for x in (110, 130):
            p.curve([(x, 150), (x, 122), (x + 1, 112), (x + 4, 112), (x + 6, 134)], 2.4, '#d8e0e8', lw=.7)
        p.shadow(p.m_ell(192, 155, 14, 3))
        p.poly([(180, 147), (199, 146), (203, 154), (183, 155)], '#f0e8d8', lw=.8, d=1.4)     # one dry towel
        for q in (0, 1):
            p.line([(185 + q * 9, 147), (188 + q * 9, 154.5)], 1.6, '#d04850')

    def splash(x, y, s, a, seed=1):
        rr = random.Random(seed)
        ms = []
        for i in range(9):
            u = i / 8 * 2 - 1
            hh = s * (1.25 - .75 * abs(u)) * rr.uniform(.75, 1.1) * a
            ms.append(p.m_spline([(x + u * s * .45, y), (x + u * s * .62, y - hh * .6), (x + u * s * .85, y - hh)], [s * .24, s * .15, s * .03]))
        p.paint(p.u(*ms, p.m_ell(x, y, s * .7, s * .13)), '#d8f0fc', lw=.8, sh='#78b4d8', hi='#ffffff', d=2, ink='#285880')
        for i in range(int(14 * a) + 3):
            u = rr.uniform(-1.2, 1.2)
            p.ell(x + u * s, y - rr.uniform(.4, 1.6) * s * a, rr.uniform(.8, 1.8), rr.uniform(.8, 2), '#f0fcff', lw=.5, ink='#4888b0', sh=False, hi=False)

    def rings(x, y, r, a=1.0):
        for i in range(3):
            q = r - i * 9
            if q > 3:
                p.fill(p.sub(p.m_ell(x, y, q, q * .24), p.m_ell(x, y, q - 1.8, q * .24 - 1.1)), '#d0f0f8', a * (.9 - i * .22))

    A = (dict(cut='short', hair='#2c2020', turn=0), dict(top='#d04850', pants='#404c9c', legs='short', skin='pink', sleeve='short'))
    B = (dict(cut='bun', hair='#4c2c20', turn=0), dict(top='#404c9c', pants='#404c9c', legs='short', skin='fair', sleeve='none'))
    if k >= 4:
        s = {4: (.4, 1), 5: (.9, 1), 6: (1, .9), 7: (.7, .6), 8: (.35, .3)}.get(k)
        r = {4: 8, 5: 16, 6: 26, 7: 38, 8: 50, 9: 62, 10: 72, 11: 78}[k]
        rings(84, 112, r)
        rings(158, 112, r * .9)
        if k >= 8:
            # up they come, regretting everything
            up = {8: 7, 9: 2, 10: 0, 11: 1}[k]
            for x, H, kw, sd in ((84, dict(A[0], face='yell', turn=.2, blush=True), A[1], 1), (158, dict(B[0], face='yell' if k != 10 else 'laugh', turn=-.2), B[1], -1)):
                y = 108 + up
                w = -10 if k == 10 else -6
                cut = p.im.copy()
                J = dict(neck=(x, y - 4), sL=(x - 10, y), sR=(x + 10, y), eL=(x - 20, y - 6), eR=(x + 20, y - 6), hL=(x - 23, y - 18 + w), hR=(x + 23, y - 18 - w), pL=(x - 7, y + 20), pR=(x + 7, y + 20), kL=(x, y + 30), kR=(x, y + 30), fL=(x, y + 30), fR=(x, y + 30))
                person(p, J, dict(H, x=x, y=y - 17, R=13.5), nolegs=True, **{q: v for q, v in kw.items() if q != 'legs'})
                low = p.m_poly((0, y + 5), (p.w, y + 5), (p.w, p.h), (0, p.h))
                p.im.paste(cut, (0, 0), low)
                p.fill(p.m_ell(x, y + 5, 19, 3.2), '#e8fcff', .9)
                p.fill(p.m_ell(x, y + 6.4, 14, 2), '#3c7c98')
                for i in range(3):
                    p.line([(x - 16 + i * 16, y - 34 - (i % 2) * 3), (x - 18 + i * 18, y - 40 - (i % 2) * 3)], 1.4, '#c8f0fc')
        if s:
            splash(84, 112, 34 * s[0] + 8, s[1], 3)
            splash(158, 112, 32 * s[0] + 8, s[1], 8)
        dock()
        return p
    dock()
    if k < 2:
        for (x, y), (H, kw), sd in (((82, 146), A, 1), ((158, 146), B, -1)):
            if k == 0:
                sh = 1 if t % 1 else 0                      # shivering, out of step
                cold = dict(arms=((-.17, .19), (.17, .17)), hands=((.09, .13), (-.09, .18))) if sd > 0 else dict(arms=((-.15, .24), (.15, .24)), hands=((-.035, .07), (.045, .07)))
                J, hd = stand(x + (sh if sd > 0 else 1 - sh), y, 78, spread=.05 if sd > 0 else .07, d=(.5, -.5), lean=.10 * sd, **cold)
                J['neck'] = (J['neck'][0], J['neck'][1] + 2)
                for q in 'LR':                              # knees together, shoulders up
                    J['k' + q] = (x + (-2.6 if q == 'L' else 2.6), J['k' + q][1])
                    J['f' + q] = (x + (-7 if q == 'L' else 7), J['f' + q][1])
                    J['s' + q] = (J['s' + q][0], J['s' + q][1] - 1)
                p.shadow(p.m_ell(x, y, 14, 2.6))
                person(p, J, dict(hd, y=hd['y'] + 2, **dict(H, face='flat' if sd > 0 else 'closed', turn=.4 * sd, brow=1.2)), shoes=SKIN[kw['skin']], **kw)
            else:
                J, hd = stand(x, y, 78, spread=.13)
                for q in ('neck', 'sL', 'sR', 'pL', 'pR'):
                    J[q] = (J[q][0], J[q][1] + 11)
                J['kL'], J['kR'] = (x - 13, y - 20), (x + 13, y - 20)
                n = J['neck']
                J.update(eL=(n[0] - 17, n[1] + 6), hL=(n[0] - 30, n[1] - 4 + 14), eR=(n[0] + 17, n[1] + 6), hR=(n[0] + 30, n[1] - 4 + 14))
                person(p, J, dict(hd, y=hd['y'] + 11, **dict(H, face='grin', turn=.4 * sd)), shoes=SKIN[kw['skin']], **kw)
    else:
        up = {2: 18, 3: 26}[k]
        for (x, y), (H, kw), sd in (((84, 118), A, 1), ((158, 120), B, -1)):
            J, hd = stand(x, y - up, 76, spread=.16, arms=((-.24, -.10), (.24, -.10)), hands=((-.26, -.36), (.26, -.36)))
            if sd > 0:
                J.update(kL=(x - 14, y - up - 20), fL=(x - 20, y - up - 6), kR=(x + 13, y - up - 24), fR=(x + 9, y - up - 9))
            else:
                n = J['neck']
                J.update(kL=(x - 10, y - up - 30), fL=(x - 14, y - up - 16), kR=(x + 13, y - up - 29), fR=(x + 9, y - up - 14))
            person(p, J, dict(hd, **dict(H, face='yell', turn=.15 * sd)), shoes=SKIN[kw['skin']], **kw)
            p.fill(p.m_ell(x, 122, 13, 2.6), '#1c4058', .6)
    return p


# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
@scene('song', ticks(8, 9))
def song(t):
    """one more. Then one more."""
    def bg(p):
        R = random.Random(15)
        c = canvas(240, 168, NIGHT)
        bands(c, R, 'sky', 0, 104, [0, 1, 2, 3, 4, 5])
        stars(c, R, 70, 46)
        ridge(c, R, 'far', 84, 5, .6)
        spruces(c, R, 'mid', 106, (30, 58), gap=10, half=.2, hi=2)
        spruces(c, R, 'pine', 110, (58, 100), x1=64, gap=17, half=.22, hi=3, sun=1)
        spruces(c, R, 'pine', 110, (60, 108), x0=186, gap=17, half=.22, hi=3)
        for x, w in ((66, 9), (222, 11)):
            for y in range(0, 116):
                for j in range(w):
                    c.dot(x + j, y, 'bark', 3 if j < 2 else 2 if j < w * .55 else 1)
            for k in range(22):
                yy, xx = R.randrange(0, 106), x + R.randrange(1, w - 2)
                for q in range(R.randrange(4, 9)):
                    c.dot(xx, yy + q, 'bark', 1)
        for x, w, h in ((96, 30, 10), (150, 40, 12), (200, 34, 14)):
            bush(c, R, 'leaf', x, 112, w, h, base=1, small=True, sun=(-.8, .3))
        earth(c, R, 108, base=2, n=46)
        firepool(c, 24, 150, 190, .34)
        blob(c, 128, 158, 46, 4, 2)
        blob(c, 206, 158, 34, 4, 1)
        put(p, c, NIGHT)
        log(p, 64, 138, 138, 136, 15, '#5c3c38', '#c88850')
    p = backdrop('song', CARD, bg)
    p.sun = (-1, .2)
    s = math.sin(2 * math.pi * t * 2)
    nod = math.sin(2 * math.pi * t)
    # listener with a mug, feet out toward the fire
    adirondack(p, 200, 124, 27, '#a84038', -1, front=False)
    chair_sit(p, 200, 124, 41, -1, dict(hat='toque', hatc='#c89838', hair='#4c2c1c', face='smile', turn=-.45, tilt=nod * 5, look='shut'), '#5078a0', '#b09870', hands=((-.36, .40, -.44, .20), (.34, .44, -.02, .62)), ground_y=156, skin='warm', shoes='#e07038')
    adirondack(p, 200, 124, 27, '#a84038', -1, back=False)
    p.poly([(181, 91), (190, 91), (189, 102), (182, 102)], '#e8e0d0', lw=.9, d=1.4)
    hand(p, 186, 98, 'warm', 3)
    chair_sit(p, 96, 130, 52, 1, dict(hat='cap', hatc='#a83838', hair='#70401c', face='sing' if s > 0 else 'smile', turn=.35, tilt=8 + nod * 4, specs='clear', beard='stubble', look='shut'), '#a04838', '#485c88', plays=(99, 119, 14, -24, '#f0a848', s, 0), ground_y=157, skin='warm', shoes='#5c4030')
    for i in range(0):
        k = (t + i / 3) % 1
        x, y = 132 + i * 12 + math.sin(k * 6 + i) * 5, 72 - k * 52
        a = min(1, (1 - k) * 2.2)
        if a > .3:
            for c, w, o in ((INK, 3.2, 0), ('#f8d878', 1.7, 0)):
                p.line([(x + 3, y), (x + 3, y - 11), (x + 7, y - 8)], w * .7, c)
                p.fill(p.m_ell(x, y, 3.4 if c == INK else 2.6, 2.7 if c == INK else 1.9, -20), c)
    p.post = both(firelight(p, 24, 134, 215, bg=_bg['song']), rimlight(p, _bg['song'], -1, 0, '#f8b060', 64, 180))
    # the fire, close and low in the corner
    for i, (a, b, c, d) in enumerate(((-6, 166, 40, 152), (-4, 152, 44, 166))):
        log(p, a, b, c, d, 10, '#4c2c24', '#e08040')
    flames(p, 20, 164, 62, 62, t, seed=9, n=6)
    embers(p, 24, 118, 60, 104, t, 14, seed=4)
    p.poly([(-4, 164), (56, 164), (60, 170), (-4, 170)], '#786c70', lw=1)
    return p


# ----------------------------------------------------------------------
@scene('dance', ticks(8, 8))
def dance(t):
    """back to back by the brush pile. Nobody asked them to stop."""
    def bg(p):
        R = random.Random(25)
        c = canvas(240, 168, DUSK)
        bands(c, R, 'sky', 0, 92, [0, 1, 2, 3, 4, 5, 6])
        stars(c, R, 26, 14)
        ridge(c, R, 'far', 76, 5, 1.6)
        spruces(c, R, 'mid', 92, (24, 44), gap=9, half=.2, hi=2)
        spruces(c, R, 'pine', 96, (42, 78), x1=34, gap=14, hi=4, sun=1)
        spruces(c, R, 'pine', 96, (40, 80), x0=92, gap=14, hi=4)
        for x, w, h in ((112, 40, 12), (164, 36, 12), (222, 44, 16)):
            bush(c, R, 'grass', x, 98, w, h, base=1, small=True)
        meadow(c, R, 94, 108, base=2)
        earth(c, R, 104, base=2, n=60, edge=lambda x: 105 + 2 * math.sin(x * .05))
        blob(c, 128, 160, 30, 5, 2)
        blob(c, 192, 160, 30, 5, 2)
        put(p, c, DUSK)
        for i in range(18):                               # the brush pile
            rr = random.Random(i + 40)
            a = rr.uniform(-.9, .9)
            p.limb([(58 + a * 60, 118 - rr.uniform(0, 6)), (58 + a * 8 + rr.uniform(-8, 8), 78 + rr.uniform(-10, 18))], rr.uniform(2.4, 5), rr.choice(['#583038', '#6c4038', '#482838']), lw=.6)
    p = backdrop('dance', CARD, bg)
    smoke(p, 60, 56, 42, t, w=7, col='#a0a4c4', alpha=.5, drift=5)
    flames(p, 58, 114, 66, 58, t, seed=5, n=6)
    embers(p, 58, 72, 44, 44, t, 6)
    for a, b, c, d in ((14, 120, 50, 104), (104, 121, 70, 106), (30, 123, 84, 114)):
        log(p, a, b, c, d, 6, '#3c2824', '#a06c40')
    p.open = True
    p.post = rimlight(p, _bg['dance'], -1, 0, '#f09048', 92)
    ph = 2 * math.pi * t
    s = math.sin(ph)
    c = abs(math.cos(ph))
    for (x, sd) in ((126, -1), (182, 1)):
        p.fill(p.m_ell(x + 4, 158, 24, 4), '#281c28', .55)
        sway = s * .10 * sd
        J, H = stand(x + s * 3, 158, 104, lean=sway - sd * .02, spread=.10 + .03 * c)
        for q in ('neck', 'sL', 'sR', 'pL', 'pR'):
            J[q] = (J[q][0] + (s * 4 if q[0] == 'p' else 0), J[q][1] + c * 3)
        H['y'] += c * 3
        n = J['neck']
        if s * sd > .5:
            J['fL'] = (J['fL'][0] - 5, J['fL'][1] - 6)
            J['kL'] = (J['kL'][0] - 5, J['kL'][1] - 4)
        elif s * sd < -.5:
            J['fR'] = (J['fR'][0] + 5, J['fR'][1] - 6)
            J['kR'] = (J['kR'][0] + 5, J['kR'][1] - 4)
        if sd < 0:                      # hands in a diamond overhead, stripy tights
            J.update(eL=(n[0] - 25, n[1] - 15), eR=(n[0] + 25, n[1] - 15), hL=(n[0] - 5 + s * 3, n[1] - 41), hR=(n[0] + 5 + s * 3, n[1] - 41))
            J['legpat'] = p.stripes('#3c3c50', 5.2, 0, .5)
            person(p, J, dict(H, cut='bob', hair='#201820', face='smile' if c > .5 else 'grin', turn=-.25, tilt=s * 8), top='#28283c', pants='#9c9cb0', skin='fair', shoes='#28242c', zip='#a0a0b4', back=())
        else:                           # both fists up, cap on, kilt over trousers
            u = s * 5
            J.update(eL=(n[0] - 24, n[1] - 8 - u), eR=(n[0] + 24, n[1] - 8 + u), hL=(n[0] - 20, n[1] - 32 - u), hR=(n[0] + 25, n[1] - 32 + u))
            person(p, J, dict(H, hat='cap', hatc='#b8bcc4', hair='#5c4030', face='laugh', turn=.35, tilt=s * 8), top='#304070', pants='#2c3450', skin='pink', shoes='#38303c', collar='#3868c8', skirt=('#5c6c4c', J['pL'][0] - 15 + s * 5, J['pR'][0] + 15 + s * 5, 130))
    can(p, 153, 157, 3.2, '#38a058')
    return p


# ----------------------------------------------------------------------
NIGHTLY = ((.62, .62, .86),) * 5


@scene('fireworks', ticks(16, 7), size=FULL)
def fireworks(t):
    """golden willows over the pond"""
    def bg(p):
        R = random.Random(35)
        c = canvas(256, 224, NIGHT)
        bands(c, R, 'sky', 0, 150, [0, 0, 1, 2, 3, 4, 5])
        stars(c, R, 120, 70)
        ridge(c, R, 'far', 140, 6, 2.6)
        spruces(c, R, 'mid', 154, (16, 30), gap=9, half=.2, hi=2)
        spruces(c, R, 'pine', 157, (24, 46), x1=60, gap=12, hi=2)
        spruces(c, R, 'pine', 157, (22, 44), x0=190, gap=12, hi=2)
        c.fill(c.rect(0, 156, 255, 158), 'grass', 1)
        pond(c, R, NIGHT, 159, 206, depth=1.6, glint=0)
        c.fill(c.rect(0, 202, 255, 223), 'grass', 0)
        fringe(c, R, 206, 'grass', 0, 256, (4, 9), lo=0, hi=2, dens=1.2)
        put(p, c, NIGHT)
    p = backdrop('fireworks', FULL, bg)
    GOLD = ('#fffce0', '#f8d060', '#e08828', '#984820')
    TEAL = ('#f0fff8', '#88f0e0', '#30a8b8', '#206080')
    ROSE = ('#fff0f0', '#f89090', '#d04060', '#702048')
    # (start, x, y, radius, colours, sparks, droop, seed): two slow willows, two quick chrysanthemums
    B = [(.00, 72, 62, 56, GOLD, 20, 1.0, 1), (.44, 176, 54, 60, GOLD, 21, 1.0, 2), (.27, 152, 98, 30, TEAL, 16, .35, 3), (.72, 100, 104, 27, ROSE, 16, .35, 4)]
    for t0, bx, by, R, cols, n, dr, sd in B:
        k = (t - t0) % 1
        big = dr > .9
        life = .62 if big else .42
        if k > .90:                          # the rocket on its way up
            u = (k - .90) / .10
            y = 156 - (156 - by) * math.sin(u * math.pi / 2) * .96
            p.line([(bx, y), (bx, y + 6), (bx - 1, y + 22 - 10 * u)], [1.8, 1.4, .5], '#e08828')
            p.px(bx, y, bx, y + 2, '#fff0b0')
            continue
        if k > life:
            continue
        u = k / life
        rr = random.Random(sd)
        e = 1 - (1 - min(1, u * 1.15 + .12)) ** 2.6
        if u < .14:                          # the flash
            for i in range(12):
                a = i * math.pi / 6
                q = R * (.62 if i % 2 else .40)
                p.line([(bx, by), (bx + math.cos(a) * q, by + math.sin(a) * q)], [6, .5], cols[1])
            p.fill(p.m_ell(bx, by, R * .16, R * .16), cols[0])
        stage = 0 if u < .4 else 1 if u < .68 else 2
        for i in range(n):
            a = i * 2 * math.pi / n + rr.uniform(-.12, .12)
            q = R * rr.uniform(.66, 1.0) * (1 if i % 2 else .72)
            at = lambda v: (bx + math.cos(a) * q * v, by + math.sin(a) * q * v * .86 + dr * R * .62 * v * v * u)
            tail = (.80 if big else .42) * (1 - .40 * u)
            pts = [at(max(0, e - tail * (1 - j / 8))) for j in range(9)]
            if stage == 2 and i % 3 == 0:
                continue
            p.line(pts[:5], [.5, .7, .9, 1.0, 1.1], cols[3] if stage else cols[2])
            p.line(pts[4:], [1.1, 1.2, 1.3, 1.4, 1.5], cols[2] if stage else cols[1])
            x, y = pts[-1]
            if stage < 2 or (i + int(t * 16)) % 3:
                p.px(x, y, x + (stage == 0), y + (stage == 0), cols[0] if stage < 2 else cols[1])
        # its light on the pond: a broken column of dashes
        if u < .75:
            for i in range(6):
                yy = 160 + i * 4
                w = R * (.42 - .30 * abs(u - .2)) * (.55 + .45 * math.sin(i * 2.4 + t * 25)) * (1 - i * .05)
                off = math.sin(i * 1.7) * 3
                if w > 1.5:
                    p.px(bx + off - w, yy, bx + off + w, yy, cols[2] if stage == 0 and i % 3 else cols[3])
    # the audience, from behind, lit by the sky
    p.sun = (-.5, -1)
    sky_ = p.im.copy()
    p.post = both(firelight(p, 128, 60, 400, NIGHTLY, bg=sky_), rimlight(p, sky_, 0, -1, '#e0a868', y1=214), footer(200))
    cheer = int(t * 4) % 2

    def backview(x, h, top, pants, hair, kind, hatc=None, L=((-.16, .24), (-.12, .44)), Rr=((.16, .24), (.12, .44)), lean=0, sk='#f0b890'):
        y = 236
        r = h * .135
        n = (x + lean, y - h * .70)
        f = lambda q: (n[0] + q[0] * h, n[1] + q[1] * h)
        p.limb([(n[0], n[1] + r * .3), (n[0] + lean * .1, n[1] - r * .6)], r * .7, sk, lw=.7)
        p.paint(p.u(p.m_limb([f((-.10, .04)), f((.10, .04))], r * 1.0), p.m_poly(f((-.145, .04)), f((.145, .04)), (x + h * .11, y - h * .36), (x - h * .11, y - h * .36))), top, lw=.9, d=2)
        p.poly([(x - h * .11, y - h * .37), (x + h * .11, y - h * .37), (x + h * .13, y), (x - h * .13, y)], pants, lw=.9, d=2)
        hx, hy = n[0] + lean * .2, n[1] - r * 1.05
        for (e, q), s0 in ((L, -1), (Rr, 1)):
            p.ell(*f(q), r * .30, r * .30, sk, lw=.8, d=.6)
            p.limb([f((s0 * .115, .06)), f(e), f((q[0] * .85 + e[0] * .15, q[1] * .85 + e[1] * .15))], [r * .66, r * .58, r * .46], top, lw=.8)
        for s0 in (-1, 1):
            p.ell(hx + s0 * r * .86, hy + r * .12, r * .18, r * .24, sk, lw=.7, d=.5)
        if kind == 'curly':
            p.paint(p.u(*[p.m_ell(hx + math.cos(q) * r * .7, hy - r * .1 + math.sin(q) * r * .7, r * .5, r * .5) for q in np.linspace(0, 6.3, 9)], p.m_ell(hx, hy, r, r)), hair, lw=.9, d=1.5)
        else:
            p.ell(hx, hy, r * .88, r * .98, hair, lw=.9, d=1.5)
        if kind == 'long':
            p.paint(p.u(p.m_ell(hx, hy, r * .95, r), p.m_poly((hx - r * .95, hy), (hx + r * .95, hy), (hx + r * .85, hy + r * 1.9), (hx - r * .85, hy + r * 1.9))), hair, lw=.9, d=1.5)
        if kind == 'pony':
            p.curve([(hx, hy - r * .3), (hx + r * .2, hy + r * .8), (hx - r * .1, hy + r * 1.7)], [r * .7, r * .8, r * .25], hair, lw=.8)
            p.fill(p.m_ell(hx, hy - r * .3, r * .3, r * .16), '#e05058')
        if kind == 'bun':
            p.ell(hx, hy - r * 1.05, r * .5, r * .45, hair, lw=.8)
        if kind == 'cap':
            p.paint(p.sub(p.m_ell(hx, hy - r * .15, r * .95, r * .92), p.m_poly((hx - 20, hy + r * .1), (hx + 20, hy + r * .1), (hx + 20, hy + 30), (hx - 20, hy + 30))), hatc, lw=.9, d=1.5)
            p.fill(p.m_ell(hx, hy - r * .06, r * .30, r * .16), sk)
        if kind == 'toque':
            p.paint(p.sub(p.m_ell(hx, hy - r * .25, r * .95, r * 1.02), p.m_poly((hx - 20, hy + r * .05), (hx + 20, hy + r * .05), (hx + 20, hy + 30), (hx - 20, hy + 30))), hatc, lw=.9, d=1.5)
            p.limb([(hx - r * .85, hy + r * .05), (hx + r * .85, hy + r * .05)], r * .34, light(hatc, .3), lw=.8)

    def chairback(x, col):
        for i in range(5):
            u = i - 2
            p.poly([(x + u * 5.0 - 2.2, 236), (x + u * 6.6 - 3.0, 184 + abs(u) * 2.4), (x + u * 6.6 + 3.0, 184 + abs(u) * 2.4), (x + u * 5.0 + 2.2, 236)], col, lw=.7, d=1.2)
        for yy in (196, 212):
            p.limb([(x - 15, yy), (x + 15, yy)], 2.4, shade(col, .25), lw=.7)
    # two on the left leaning in, two in the good chairs, a dog, then the loud end
    backview(26, 76, '#5878b0', '#404860', '#503424', 'cap', '#d8c890', Rr=((.20, .12), (.30, .12)), lean=1)
    backview(49, 68, '#d06070', '#38405c', '#6c4028', 'pony', L=((-.16, .24), (-.06, .30)), lean=-3)
    hand(p, 57, 192, 'fair', 2.6)
    for x, hr, kind, hc, tp in ((88, '#38281c', 'toque', '#58a080', '#806048'), (124, '#c89858', 'bun', None, '#8060a0')):
        r = 9.2
        p.limb([(x, 186), (x, 178)], 7, '#f0b890', lw=.7)
        p.limb([(x - 10, 189), (x + 10, 189)], 9, tp, lw=.9)
        p.ell(x, 172, r * .88, r, hr, lw=.9, d=1.5)
        if kind == 'bun':
            p.ell(x + 1, 161.5, 4.6, 4.2, hr, lw=.8)
        else:
            p.paint(p.sub(p.m_ell(x, 169.5, r * .95, r * 1.02), p.m_poly((x - 20, 173), (x + 20, 173), (x + 20, 200), (x - 20, 200))), hc, lw=.9, d=1.5)
            p.limb([(x - 7.8, 173), (x + 7.8, 173)], 3, light(hc, .3), lw=.8)
        chairback(x, '#d84048' if x < 100 else '#28a0a0')
    # a good dog, sitting close
    wag = math.sin(t * 4 * math.pi)
    p.curve([(158, 226), (166, 222), (169, 214 + 2 * wag)], [5, 4, 2.4], '#d09858', lw=.8)
    p.paint(p.u(p.m_spline([(152, 188), (151, 204), (150, 236)], [12, 17, 25]), p.m_ell(152, 183, 7, 6.6)), '#5c4038', lw=.9, d=2)
    p.fill(p.m_spline([(151, 204), (150, 236)], [5, 9]), '#d09858')
    for s0 in (-1, 1):
        p.poly([(152 + s0 * 1.5, 178), (152 + s0 * 8, 168), (152 + s0 * 8, 182)], '#a87850', lw=.8, d=1)
    p.limb([(146, 191), (158, 191)], 2.6, '#e04040', lw=.6)
    backview(182, 78, '#e0b050', '#485068', '#c8a060', 'short', Rr=((.20, .12), (.30, .10)))
    backview(208, 72, '#50a078', '#404058', '#382430', 'curly', L=((-.22, -.10), (-.20, -.36 - .03 * cheer)), Rr=((.22, -.10), (.20, -.38 + .03 * cheer)))
    backview(236, 78, '#c05048', '#38405c', '#302028', 'cap', '#5070b0', L=((-.17, .22), (-.08, .32)))
    hand(p, 207, 190, 'fair', 2.6) if 0 else None
    return p


# ----------------------------------------------------------------------
def kneel(p, x, y, R, H, eL=(-13, 13), eR=(13, 13), hL=(-6, 20), hR=(6, 20), **kw):
    u = R / 11
    n = (x, y - 26 * u)
    f = lambda q: (x + q[0] * u, n[1] + q[1] * u)
    J = dict(neck=n, sL=f((-8, 3)), sR=f((8, 3)), eL=f(eL), eR=f(eR), hL=f(hL), hR=f(hR), pL=f((-5, 22)), pR=f((5, 22)), kL=f((-11, 28)), kR=f((10, 28)), fL=f((-9, 38)), fR=f((9, 38)))
    person(p, J, dict(H, x=x + H.get('turn', 0), y=n[1] - 10.5 * u, R=R), **kw)
    return J


# ----------------------------------------------------------------------
@scene('selfie', ticks(4, 9))
def selfie(t):
    """hold still. No, the dogs too."""
    def bg(p):
        R = random.Random(45)
        c = canvas(240, 168, DAY)
        bands(c, R, 'sky', 0, 66, [2, 3, 4, 5, 6])
        puff(c, 108, 26, 46, 11, R)
        edge = lambda x: 90 - x * .16 - 4 * math.sin(x * .012)
        ridge(c, R, 'far', 66, 4, 1.0)
        spruces(c, R, 'mid', 0, (22, 38), gap=9, half=.2, hi=2, dy=lambda x: edge(x) + 2)
        spruces(c, R, 'pine', 0, (34, 56), x0=126, gap=12, dy=lambda x: edge(x) + 3)
        broadleaf(c, R, 'leaf', 98, int(edge(98)) + 4, 56, 50)
        for x, w, h in ((150, 34, 14), (190, 40, 18), (232, 40, 20)):
            bush(c, R, 'leaf', x, int(edge(x)) + 4, w, h, small=True)
        meadow(c, R, 64, flowers=60, edge=edge, fl='white')
        for x, y, rx, ry in ((116, 113, 18, 3), (146, 109, 16, 3), (176, 106, 20, 3), (212, 106, 18, 3), (144, 135, 20, 3), (172, 133, 22, 3), (204, 136, 34, 4), (134, 159, 26, 3), (212, 167, 28, 3)):
            blob(c, x, y, rx, ry, 1)
        put(p, c, DAY)
    p = backdrop('selfie', CARD, bg)
    w = math.sin(2 * math.pi * t)
    bounce = 1 if w > .5 else 0
    # back row, standing
    P(p, 104, 112, 62, dict(cut='bald', hair='#a87850', beard='stubble', face='smile', turn=.4), dict(arms=((-.18, .22), (.20, .10)), hands=((-.22, .44), (.34, .10)), lean=.08), top='#f0f0f0', pat=p.plaid('#283048', '#8890a8', 6), pants='#48689c', skin='pink')
    P(p, 134, 108, 62, dict(cut='short', hair='#8c6848', beard='full', face='smile', turn=.2), top='#3c2c34', pants='#38343c', skin='pink')
    P(p, 160, 102, 66, dict(hat='cap', hatc='#282838', hair='#4c3428', face='grin'), top='#d84048', pat=p.plaid('#283860', '#f0e8e0', 6), pants='#40485c', skin='fair')
    P(p, 206, 104, 62, dict(cut='bob', hair='#2c2024', face='laugh', turn=-.5, tilt=-10), dict(arms=((-.22, .16), (.16, .28)), hands=((-.30, .02), (.12, .46)), lean=-.10), top='#28303c', pants='#28303c', skin='warm', back=('aL',))
    P(p, 178, 112, 58, dict(cut='curly', hair='#201820', face='laugh', turn=-.2), top='#e8c058', pants='#38343c', skin='pink')
    # front row, kneeling in the grass
    for x, y, H, kw in ((130, 122, dict(hat='cap', hatc='#4870b0', hair='#38281c', face='grin', turn=-.1), dict(top='#303860', pants='#c8b48c', skin='pink', eL=(-15, 14), hL=(-12, 24), hR=(12, 24), eR=(15, 14))),
                        (156, 119, dict(hat='cap', hatc='#a88c60', hatb='#e8d8a8', hair='#4c3428', face='closed'), dict(top='#d8b878', pants='#5c5048', skin='pink', eR=(16, 4), hR=(18, -6), hL=(-9, 24))),
                        (182, 120, dict(cut='short', hair='#302020', face='grin', turn=-.15), dict(top='#686c78', zip='#e86848', pants='#5878a8', skin='pink', hL=(-3, 12), hR=(12, 24), eR=(15, 14))),
                        (212, 124, dict(hat='hood', hatc='#b8bcc8', hair='#403028', face='laugh', turn=-.3), dict(top='#2c4048', pants='#5080b8', skin='fair', pat=p.stripes('#e8ecec', 12), eL=(-15, 14), hL=(-12, 24), hR=(4, 14), eR=(15, 12)))):
        y -= bounce if x in (156, 212) else 0
        kneel(p, x, y, 11, H, **kw)
    can(p, 179, 105, 3.0, '#38a058')
    hand(p, 179, 107, 'pink', 2.6)
    # the dogs, who had their own plans
    dog(p, 118, 158, 26, -1, tail=-w, headup=-.1, face='pant', **CREAM)
    dog(p, 196, 166, 29, -1, tail=w, headup=.5, face='pant', **SHEP)
    # and the one whose arm is longest
    y = 72
    p.paint(p.u(p.m_spline([(30, y + 26), (22, 134), (14, 190)], [36, 76, 100]), p.m_limb([(56, 140), (74, 156), (92, 178)], [36, 32, 34])), '#c82c34', lw=1.2, d=5, pat=p.plaid('#281824', '#781c2c', 17))
    p.paint(p.m_spline([(4, y + 34), (28, y + 45), (58, y + 32)], [26, 30, 22]), '#38304c', lw=1, d=3)
    p.line([(8, y + 40), (30, y + 50), (54, y + 38)], 1.2, '#201830')
    head(p, 34, y, 34, skin='pink', turn=.35, tilt=8, hair='#4c3020', cut='short', hat='cap', hatc='#647080', beard='full', face='laugh' if w > .5 else 'grin', brow=.8)
    return p


# ----------------------------------------------------------------------
@scene('final', [(i / 8, 8) for i in range(8)] * 2 + [(1 + i / 8, 8) for i in range(8)], size=FULL)
def final(t):
    """everybody. Same spot as always."""
    blink = 1.2 < t < 1.3
    wave = int(t * 8) % 4 if t >= 1 else 0
    t = t % 1

    def bg(p):
        im, c, pal = cabin(p.w, p.h, 150, 'night', 24, False, layer='arr')
        # the moon goes to the other side, out of the lettering's way
        moon = (c.mat[8:44, 26:52].copy(), c.lev[8:44, 26:52].copy())
        c.mat[8:44, 26:52], c.lev[8:44, 26:52] = c.mat[8:44, 82:108], c.lev[8:44, 82:108]
        k = (moon[0] != c.m('sky'))
        yy, xx = np.nonzero(k)
        for y, x in zip(yy, xx):
            c.mat[y + 4, x + 226 - xx.min()], c.lev[y + 4, x + 226 - xx.min()] = moon[0][y, x], moon[1][y, x]
        firepool(c, 210, 196, 250, .30, 3, ('gravel', 'grass'))
        for x in (30, 58, 88, 120, 150, 178):
            blob(c, x - 8, 190, 20, 4, 1, ('gravel', 'grass'))
        p.low(np.asarray(c.image(pal)).astype(float))
    p = backdrop('final', FULL, bg)
    p.open = True
    p.sun = (1, -.5)
    p.post = both(firelight(p, 204, 168, 300, bg=_bg['final']), rimlight(p, _bg['final'], 1, 0, '#f0a050', 0, 190), footer(202, .55))
    pl = p.plaid
    around = dict(arms=((-.22, .10), (.22, .10)), hands=((-.32, .06), (.32, .06)))
    Y = 186
    back = [(66, 78, dict(cut='short', hair='#38241c', beard='full', face='smile', tilt=-4), dict(top='#3454a8', pants='#383c50', skin='fair'), 0),
            (124, 78, dict(hat='brim', hatc='#8c7050', hair='#38281c', face='grin', beard='stubble', tilt=4), dict(top='#c03038', pat=pl('#381828', '#803040', 7), pants='#403c44', skin='fair'), 0),
            (182, 80, dict(hat='cap', hatc='#7080a0', hair='#4c3424', face='laugh', turn=-.1, tilt=5), dict(top='#90a0b8', pants='#6078a0', skin='pink'), 0),
            (40, 74, dict(cut='short', hair='#a89888', face='grin', turn=.1, tilt=3), dict(top='#38586c', pants='#38486c', skin='pink'), 0),
            (95, 74, dict(hat='toque', hatc='#a03c44', hair='#4c3424', face='grin', tilt=-3), dict(top='#4c5068', pants='#38405c', skin='warm'), 0),
            (153, 75, dict(hat='toque', hatc='#b8b0b0', hair='#a05830', beard='full', face='laugh', turn=-.1, tilt=-5), dict(top='#d04848', pat=pl('#381830', '#903040', 8), pants='#2c2c3c', skin='pink'), 0)]
    for q in (0, 1):                  # arms first, so they pass behind everyone
        for x, h, H, kw, l in back:
            P(p, x, Y, h, H, around, sh=0, back=('aL', 'aR'), noarms=q == 1, **kw)
    for x, y, sk in ((53, 135, 'pink'), (80, 136, 'fair'), (109, 136, 'warm'), (138, 137, 'fair'), (166, 135, 'pink')):
        hand(p, x, y, sk, 2.8)
    # front row, on the long log with the dogs
    log(p, 10, 180, 160, 181, 13, '#604448', '#d8a870')
    w = [0, 1, 0, -1][wave]
    J = kneel(p, 24, 186, 10.5, dict(cut='long', hair='#e0c090', face='laugh' if wave else 'grin', turn=.15, tilt=-4), eL=(-16, 2), hL=(-17 - w * 3, -13), eR=(15, 14), hR=(12, 24), top='#f0e4d0', inner='#383048', pants='#a03050', skin='pink')
    kneel(p, 56, 188, 10.5, dict(cut='bun', hair='#4c3020', face='closed', tilt=5), eL=(-15, 14), hL=(-12, 24), eR=(15, 14), hR=(12, 24), top='#70a0b0', pants='#7090c0', skin='pink')
    kneel(p, 140, 188, 10.5, dict(hat='cap', hatc='#d8b878', hatb='#905830', hair='#5c3c28', face='smile', look='shut' if blink else 0, tilt=-4), eR=(15, 8), hR=(12, -3), eL=(-13, 14), hL=(-10, 17), top='#e0b068', pants='#605048', skin='pink')
    p.poly([(148, 157), (156, 157), (155.4, 166), (148.6, 166)], '#e8f0f0', lw=.8, d=1.4)
    kneel(p, 96, 189, 10.5, dict(hat='cap', hatc='#4878b8', cut='pony', hair='#5c3420', face='laugh', turn=.1), hL=(4, 16), hR=(14, 16), top='#486890', pants='#344468', skin='pink')
    dog(p, 117, 196, 17, 1, tail=math.sin(4 * math.pi * t), headup=.6, face='pant', **PENNY)
    smoke(p, 214, 166, 84, t, w=12, col='#8088b0', alpha=.42, n=6, drift=10)
    firepit(p, 212, 200, 58, stone='#b8a498', t=t, h=36)
    embers(p, 212, 170, 34, 76, t, 9)
    return p

# ----------------------------------------------------------------------
@scene('rainbow', size=FULL)
def rainbow(t):
    """ten minutes after it stopped raining"""
    def bg(p):
        R = random.Random(11)
        c = canvas(256, 224, STORM)
        bands(c, R, 'sky', 0, 142, [0, 0, 1, 1, 2, 3, 4, 5, 6, 7])
        for x0, y, w, l in ((-10, 18, 120, 1), (70, 34, 170, 0), (150, 14, 120, 1), (-20, 52, 90, 1), (180, 58, 90, 1), (30, 74, 110, 2)):
            for k in range(7):                              # rags of rain cloud
                a = x0 + R.uniform(0, 14) + k * 3
                c.fill(c.rect(int(a), y + k, int(a + w * R.uniform(.55, .95)), y + k), 'cloud', min(3, l + (1 if k < 2 else 0) - (1 if k > 5 else 0) if l else (1 if k < 2 else 0)))
        # the bow: six hard bands, brighter low down, a ghost of a second one
        yy, xx = np.mgrid[0:224, 0:256]
        cx, cy = 66, 176
        r = np.hypot(xx - cx, yy - cy)
        for k in range(6):
            c.fill((r >= 148 - (k + 1) * 2.6) & (r < 148 - k * 2.6) & (yy < 140), 'bow', k)
        for k in range(3):
            c.shade((r >= 178 + k * 2.4) & (r < 178 + (k + 1) * 2.4) & (yy < 128), 1, ['sky', 'cloud'])
        # far hills lit gold
        for x in range(256):
            y = 128 - 5 * math.sin(x * .017 + .8) - 2 * math.sin(x * .05)
            c.fill(c.rect(x, int(y), x, 150), 'mid', 2)
        for l in range(16):
            x = l * 17 + R.randrange(-5, 5)
            leaves(c, R, 'mid', [(x, 134 + R.randrange(-3, 6), 14, 7)], base=1, span=2, gap=4.4, small=True, hi=3)
        spruces(c, R, 'pine', 154, (18, 34), x1=172, gap=11, hi=5)
        spruces(c, R, 'pine', 158, (40, 66), x0=196, gap=13, hi=5)
        for x, w, h in ((20, 40, 12), (64, 34, 10), (118, 44, 13), (164, 36, 14)):
            bush(c, R, 'reed', x, 158, w, h, base=1, hi=4, small=True)
        meadow(c, R, 154, 164, base=4)
        fringe(c, R, 165, 'reed', 0, 256, (3, 8), hi=4, dens=.9)
        c.fill(c.rect(0, 165, 255, 165), 'earth', 0)
        im0 = c
        pond(c, R, STORM, 166, 224, depth=1.45, glint=5, near=1)
        # the bow again, upside down in the water
        for y in range(168, 224):
            sy = 165 - (y - 165) * 1.45
            for k in range(6):
                q = (148 - (k + .5) * 2.6) ** 2 - (sy - cy) ** 2
                if q > 0 and sy < 132 and y < 206 and (y // 2 + k) % 5 < 3:
                    x = cx + math.sqrt(q) + math.sin(y * 1.7) * 2
                    c.fill(c.rect(int(x), y, int(x) + 3, y), 'bow', k)
        # the near bank
        shore = lambda x: 226 - 19 * max(0, 1 - x / 84) ** .7
        meadow(c, R, 206, 224, base=2, edge=shore, x1=84)
        fringe(c, R, 222, 'reed', 0, 72, (9, 20), hi=4)
        cattails(c, R, [(12, 214, 32), (22, 218, 27), (34, 220, 30), (5, 212, 24)])
        put(p, c, STORM)
        # the dock with two chairs that got rained on
        n = 9
        a, b, d, e = (196, 186), (256, 184), (256, 216), (166, 216)
        p.shadow(p.m_poly((a[0] - 4, a[1] + 6), (256, 190), (256, 222), (e[0] - 6, e[1] + 6)), (.5, .52, .7))
        for i in range(n):
            u0, u1 = (i / n) ** 1.2, ((i + 1) / n) ** 1.2
            L = lambda u: (a[0] + (e[0] - a[0]) * u, a[1] + (e[1] - a[1]) * u)
            Q = lambda u: (258, b[1] + (d[1] - b[1]) * u)
            p.fill(p.m_poly(L(u0), Q(u0), Q(u1), L(u1)), ['#b08c80', '#a07c78', '#bc9888'][i % 3])
            p.line([L(u1), Q(u1)], .9, '#603c50')
            p.line([L(u0), (L(u0)[0] + 30 + i * 4, L(u0)[1])], .8, '#e8c0a0')
        p.fill(p.m_poly(a, e, (e[0], e[1] + 5), (a[0], a[1] + 3)), '#482c44')
        p.line([a, e], 1.1, '#e8c0a0')
        p.poly([e, (258, 216), (258, 222), (e[0], 222)], '#603c50', lw=.7)
        adirondack(p, 214, 190, 12, '#d02c38', 0)
        adirondack(p, 238, 190, 12, '#189898', 0)
    return backdrop('rainbow', FULL, bg)


# ---------------------------------------------------------------- traced from the photos
import prints                                                     # noqa: E402

prints.register(scene, ticks)
