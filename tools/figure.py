"""The gang: posable cartoon people (and the shared props they hold), drawn at
4x and boiled down to clean SNES pixels with a one-pixel outline.

    from figure import Figure, POSES, person
    person(sheet, x, y, 32, 48, POSES['stand'], shirt=False, hat='cap', item='beer')

Feet stand on the cell's bottom edge, centred, facing RIGHT. Colour indices are
the athlete layout, so player_palette (game.s) dresses anyone in their sponsor's
colours, skin and hair:
 1 outline 2 skin 3 skin shade 4 hair 5 trunks/shirt 6 its shade 7 accent
 8 pants 9 pants shade 10 white 11 shoes 12 yellow 13 dark yellow 14 lt grey 15 grey

Angles are degrees from straight down, + = forward (right), absolute per
segment: legs/arms = ((upper, lower) front, (upper, lower) back)."""
import math
import numpy as np
from PIL import Image, ImageDraw
from snes import hexrgb

SS = 4
ATHLETE = ['#000000', '#181018', '#f8c890', '#c88850', '#483018', '#e02818', '#901010',
           '#f8f8f8', '#486898', '#304068', '#f8f8f8', '#403038', '#f8d020', '#b07810',
           '#c8d0d8', '#707888']


def pal(skin='#f8c890', skin_sh='#c88850', hair='#483018', top='#e02818', top_sh='#901010',
        accent='#f8f8f8', pants='#486898', pants_sh='#304068', shoes='#403038'):
    """A palette for a crowd member / friend (list of 16 RGB)."""
    p = list(ATHLETE)
    p[2], p[3], p[4], p[5], p[6], p[7], p[8], p[9], p[11] = (
        skin, skin_sh, hair, top, top_sh, accent, pants, pants_sh, shoes)
    return [hexrgb(c) for c in p]


POSES = {
    'stand':  dict(legs=((6, 4), (-7, -9)), arms=((18, 60), (-14, 10))),
    'ready':  dict(legs=((28, -14), (-24, -44)), arms=((35, 110), (-20, 60)), lean=8, bob=2),
    'run1':   dict(legs=((48, 10), (-34, -80)), arms=((-40, 40), (42, 110)), lean=10),
    'run2':   dict(legs=((14, -30), (-6, -90)), arms=((-10, 70), (14, 90)), lean=10, bob=-2),
    'run3':   dict(legs=((-34, -80), (48, 10)), arms=((42, 110), (-40, 40)), lean=10),
    'run4':   dict(legs=((-6, -90), (14, -30)), arms=((14, 90), (-10, 70)), lean=10, bob=-2),
    'reach':  dict(legs=((22, 4), (-22, -30)), arms=((150, 165), (-20, 40)), lean=6),
    'wind':   dict(legs=((26, 0), (-26, -34)), arms=((200, 250), (-20, 60)), lean=-10),
    'swing':  dict(legs=((34, 6), (-30, -50)), arms=((110, 100), (-30, 50)), lean=16),
    'follow': dict(legs=((36, 8), (-34, -60)), arms=((50, 20), (-40, 40)), lean=22, bob=1),
    'jump':   dict(legs=((44, -30), (-12, -70)), arms=((165, 175), (-40, 40)), lean=4),
    'sip':    dict(legs=((8, 4), (-8, -10)), arms=((18, 60), (50, 165)), lean=-8, head=-16),
    'cheer':  dict(legs=((14, 8), (-14, -10)), arms=((160, 175), (-160, -175)), face='yell'),
    'shrug':  dict(legs=((8, 4), (-8, -10)), arms=((50, 130), (-50, -130)), face='flat'),
    'sad':    dict(legs=((6, 4), (-7, -9)), arms=((10, 14), (-6, 0)), lean=8, head=18, face='flat', bob=1),
    'cough':  dict(legs=((14, -4), (-12, -26)), arms=((50, 150), (-10, 30)), lean=30, head=24, face='yell', bob=2),
    'sit':    dict(legs=((88, 4), (80, -4)), arms=((40, 80), (20, 70)), lean=-14, bob=11),
    'tuck':   dict(legs=((130, -40), (124, -46)), arms=((60, 40), (50, 30)), lean=40, bob=6),
    'pike':   dict(legs=((150, 150), (146, 146)), arms=((130, 130), (126, 126)), lean=30, bob=8),
    'dive':   dict(legs=((0, 0), (-3, -3)), arms=((176, 178), (183, 181))),
    'star':   dict(legs=((40, 34), (-40, -34)), arms=((125, 125), (-125, -125)), face='yell'),
    'panic':  dict(legs=((50, -10), (-40, -100)), arms=((150, 200), (-140, -190)), face='yell'),
    'freeze': dict(legs=((4, 4), (-2, -2)), arms=((30, 130), (24, 120)), bob=1, face='cold'),
    'draw':   dict(legs=((20, 14), (-18, -22)), arms=((90, 90), (-80, 86)), lean=-2),
    'pull':   dict(legs=((34, 20), (-10, -40)), arms=((110, 140), (90, 120)), lean=-20, bob=2),
}


class Figure:
    """One person on a 4x canvas; .cell() gives the finished index image."""

    def __init__(self, w, h, scale=1.0):
        self.w, self.h, self.k = w, h, scale * SS
        self.img = Image.new('P', (w * SS, h * SS), 0)
        self.d = ImageDraw.Draw(self.img)

    def limb(self, x, y, ang, length, wid, col):
        k = self.k
        ex = x + math.sin(math.radians(ang)) * length * k
        ey = y + math.cos(math.radians(ang)) * length * k
        r = wid * k / 2
        dx, dy = math.cos(math.radians(ang)) * r, -math.sin(math.radians(ang)) * r
        self.d.polygon([(x - dx, y - dy), (x + dx, y + dy), (ex + dx, ey + dy), (ex - dx, ey - dy)], fill=col)
        for cx, cy in ((x, y), (ex, ey)):
            self.d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
        return ex, ey

    def blob(self, x, y, rx, ry, col):
        k = self.k
        self.d.ellipse([x - rx * k, y - ry * k, x + rx * k, y + ry * k], fill=col)

    def draw(self, pose, shirt=True, hat=None, beard=False, item=None, item2=None, shorts=True,
             belly=0, shades=False, face=None, bare_feet=False, hair='short'):
        k = self.k
        p = dict(lean=0, bob=0, head=0, face='grin')
        p.update(pose)
        if face:
            p['face'] = face
        lean = p['lean']
        # leg length 17, torso 14, head 12 -> 43 px + hat
        hipx = self.w * SS / 2 - math.sin(math.radians(lean)) * 3 * k
        hipy = self.h * SS - (17.5 - p['bob']) * k
        chx = hipx + math.sin(math.radians(lean)) * 12 * k
        chy = hipy - math.cos(math.radians(lean)) * 12 * k
        skin_f, skin_b = 2, 3
        torso, torso_sh = (5, 6) if shirt else (2, 3)
        thigh_f, thigh_b = (8, 9) if shirt else (5, 6)

        def leg(i):
            up, lo = p['legs'][i]
            front = i == 0
            sk = skin_f if front else skin_b
            th = thigh_f if front else thigh_b
            kx, ky = self.limb(hipx, hipy, up, 8, 5.6, th)
            fx, fy = self.limb(kx, ky, lo, 7.4, 3.6, sk if shorts else th)
            if shorts:
                self.limb(hipx, hipy, up, 8.6, 6.0, th)
            fa = math.radians(max(-60, min(60, lo * .6)))
            tx, ty = fx + math.cos(fa) * 3 * k, fy - math.sin(fa) * 3 * k
            r = 1.8 * k
            c = sk if bare_feet else 11
            self.d.line([fx, fy, tx, ty], fill=c, width=int(r * 2))
            for cx, cy in ((fx, fy), (tx, ty)):
                self.d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c)

        def arm(i):
            up, lo = p['arms'][i]
            front = i == 0
            sk = skin_f if front else skin_b
            sx = chx + (0.5 if front else -0.5) * k
            sy = chy + 1.5 * k
            ex, ey = self.limb(sx, sy, up, 6.6, 3.9, sk)
            if shirt:
                self.limb(sx, sy, up, 4.0, 4.8, torso if front else torso_sh)
            hx, hy = self.limb(ex, ey, lo, 6.2, 3.1, sk)
            self.blob(hx, hy, 2.0, 2.0, sk)
            return hx, hy, lo

        back = arm(1)
        if item2:
            PROPS[item2](self, *back)
        leg(1)
        # torso: shoulders to hips
        a = math.radians(lean)
        nx, ny = math.cos(a), math.sin(a)
        sw, hw = 5.6 * k, (4.4 + belly * .4) * k
        self.d.polygon([(chx - nx * sw, chy - ny * sw), (chx + nx * sw, chy + ny * sw),
                        (hipx + nx * hw, hipy + ny * hw), (hipx - nx * hw, hipy - ny * hw)], fill=torso)
        for cx, cy, r in ((chx, chy, sw), (hipx, hipy, hw)):
            self.d.ellipse([cx - r, cy - r * .7, cx + r, cy + r * .7], fill=torso)
        if belly:
            self.blob((chx + hipx * 1.6) / 2.6 + 2 * k, (chy + hipy * 1.6) / 2.6, 3.8 + belly, 4 + belly * .5, torso)
        self.d.polygon([(chx - nx * sw, chy - ny * sw), (chx - nx * sw * .3, chy - ny * sw * .3),
                        (hipx - nx * hw * .4, hipy - ny * hw * .4), (hipx - nx * hw, hipy - ny * hw)], fill=torso_sh)
        if not shirt:                     # waistband, a nipple, a navel: dignity optional
            r = hw * 1.06
            self.d.ellipse([hipx - r, hipy - r * .62, hipx + r, hipy + r * .9], fill=5)
            self.d.line([hipx - nx * r, hipy - ny * r - .8 * k, hipx + nx * r, hipy + ny * r - .8 * k], fill=7, width=int(1.3 * k))
            self.blob(chx + 2.8 * k, chy + 3.4 * k, .6, .6, 3)
        leg(0)
        # head
        ha = math.radians(lean * .5 + p['head'])
        hx = chx + math.sin(ha) * 8.6 * k + .5 * k
        hy = chy - math.cos(ha) * 8.6 * k
        self.limb(chx, chy, 180 - math.degrees(ha), 5, 4, 3)
        self.blob(hx, hy, 5.6, 6.0, 2)
        self.blob(hx - 4.0 * k, hy + 1.0 * k, 1.5, 1.9, 3)          # ear
        self.blob(hx + 5.4 * k, hy + 1.0 * k, 1.3, 1.2, 2)          # nose
        self.d.pieslice([hx - 6.2 * k, hy - 7.0 * k, hx + 5.4 * k, hy + 4.6 * k], 165, 350, fill=4)
        self.d.rectangle([hx - 6.0 * k, hy - 1.5 * k, hx - 3.6 * k, hy + 1.2 * k], fill=4)
        if hair == 'long':
            self.blob(hx - 5.0 * k, hy + 3.5 * k, 2.6, 5.4, 4)
        if hair == 'bun':
            self.blob(hx - 6.6 * k, hy - 2.5 * k, 2.4, 2.4, 4)
        if beard:
            self.d.pieslice([hx - 4.0 * k, hy - 3.2 * k, hx + 6.2 * k, hy + 7.4 * k], 5, 150, fill=4)
        if shades:
            self.d.rectangle([hx - .4 * k, hy - 1.2 * k, hx + 5.4 * k, hy + 1.3 * k], fill=1)
        else:
            self.blob(hx + 2.8 * k, hy - .2 * k, 1.0, 1.3, 1)
        f = p['face']
        if f == 'yell':
            self.blob(hx + 3.0 * k, hy + 3.6 * k, 1.7, 1.7, 1)
        elif f == 'cold':
            self.d.rectangle([hx + 1.4 * k, hy + 2.6 * k, hx + 5.0 * k, hy + 4.2 * k], fill=10)
        elif f == 'flat':
            self.d.rectangle([hx + 1.6 * k, hy + 3.2 * k, hx + 4.8 * k, hy + 4.0 * k], fill=1)
        elif not beard:
            self.d.arc([hx - .6 * k, hy + .2 * k, hx + 5.0 * k, hy + 4.6 * k], 20, 130, fill=1, width=int(.9 * k))
        else:
            self.d.rectangle([hx + 2.0 * k, hy + 3.0 * k, hx + 4.8 * k, hy + 3.9 * k], fill=10)
        if hat == 'cap':
            self.d.pieslice([hx - 6.4 * k, hy - 8.0 * k, hx + 6.2 * k, hy + 3.6 * k], 180, 360, fill=5)
            self.d.rounded_rectangle([hx + 1.5 * k, hy - 3.4 * k, hx + 10.0 * k, hy - 1.6 * k], k, fill=6)
        elif hat == 'backcap':
            self.d.pieslice([hx - 6.4 * k, hy - 8.0 * k, hx + 6.2 * k, hy + 3.6 * k], 180, 360, fill=5)
            self.d.rounded_rectangle([hx - 9.6 * k, hy - 3.0 * k, hx - 2 * k, hy - 1.2 * k], k, fill=6)
        elif hat == 'straw':
            self.d.ellipse([hx - 10.5 * k, hy - 5.0 * k, hx + 11.0 * k, hy - 1.4 * k], fill=12)
            self.d.pieslice([hx - 5.6 * k, hy - 11.0 * k, hx + 5.6 * k, hy + 2.0 * k], 180, 360, fill=12)
            self.d.rectangle([hx - 5.6 * k, hy - 5.4 * k, hx + 5.6 * k, hy - 3.8 * k], fill=13)
        elif hat == 'toque':
            self.d.pieslice([hx - 6.4 * k, hy - 8.4 * k, hx + 6.2 * k, hy + 4.4 * k], 180, 360, fill=5)
            self.d.rectangle([hx - 6.4 * k, hy - 3.6 * k, hx + 6.2 * k, hy - 1.4 * k], fill=7)
            self.blob(hx, hy - 9.2 * k, 2.2, 2.2, 7)
        front = arm(0)
        if item:
            PROPS[item](self, *front)
        return self

    def rotate(self, deg, cy=.5):
        """Spin the finished 4x figure about the cell centre (clockwise)."""
        self.img = self.img.rotate(-deg, Image.NEAREST, fillcolor=0)
        self.d = ImageDraw.Draw(self.img)
        return self

    def cell(self, outline=True):
        """Majority-vote 4x4 blocks down to pixels, then outline in colour 1."""
        a = np.asarray(self.img, np.uint8)
        h, w = self.h, self.w
        b = a.reshape(h, SS, w, SS).swapaxes(1, 2).reshape(h, w, SS * SS)
        out = np.zeros((h, w), np.uint8)
        counts = np.stack([(b == c).sum(-1) for c in range(16)], -1)
        solid = counts[..., 1:].sum(-1) >= SS * SS // 2
        # dark details and thin accents deserve to survive the vote
        weights = np.array([0, 1.5, 1, 1, 1, 1, 1, 1.3, 1, 1, 1.2, 1, 1, 1, 1, 1])
        out = np.where(solid, (counts * weights)[..., 1:].argmax(-1) + 1, 0).astype(np.uint8)
        if outline:
            m = out > 0
            n = np.zeros_like(m)
            n[1:] |= m[:-1]
            n[:-1] |= m[1:]
            n[:, 1:] |= m[:, :-1]
            n[:, :-1] |= m[:, 1:]
            out[n & ~m] = 1
        return Image.fromarray(out, 'P') if False else _pimg(out)


def _pimg(a):
    im = Image.new('P', (a.shape[1], a.shape[0]))
    im.putdata(a.reshape(-1).tolist())
    return im


# ---- props: fn(fig, hand x, hand y, forearm angle) in 4x space -------------
def beer(f, x, y, a):
    k = f.k
    f.d.rectangle([x - 2.0 * k, y - 4.6 * k, x + 2.0 * k, y + 1.8 * k], fill=12)
    f.d.rectangle([x - 2.0 * k, y - 5.2 * k, x + 2.0 * k, y - 4.2 * k], fill=14)
    f.d.rectangle([x - 2.0 * k, y - 2.4 * k, x + 2.0 * k, y - .6 * k], fill=10)


def racket(f, x, y, a):
    k = f.k
    ex, ey = f.limb(x, y, a, 7, 1.3, 13)
    cx = ex + math.sin(math.radians(a)) * 4.6 * k
    cy = ey + math.cos(math.radians(a)) * 4.6 * k
    im = Image.new('P', f.img.size, 0)
    d = ImageDraw.Draw(im)
    r1, r2 = 4.0 * k, 5.4 * k
    d.ellipse([cx - r1, cy - r2, cx + r1, cy + r2], fill=10)
    d.ellipse([cx - r1 + 1.1 * k, cy - r2 + 1.1 * k, cx + r1 - 1.1 * k, cy + r2 - 1.1 * k], fill=15)
    for i in range(-3, 4):
        d.line([cx + i * 1.9 * k, cy - r2 + k, cx + i * 1.9 * k, cy + r2 - k], fill=14, width=int(.6 * k))
    im = im.rotate(-(180 - a), Image.NEAREST, center=(cx, cy), fillcolor=0)
    m = np.asarray(im) > 0
    base = np.array(f.img)
    base[m] = np.asarray(im)[m]
    f.img = _pimg(base)
    f.d = ImageDraw.Draw(f.img)


def bow(f, x, y, a):
    k = f.k
    f.d.arc([x - 7 * k, y - 15 * k, x + 4 * k, y + 15 * k], -78, 78, fill=13, width=int(1.6 * k))
    f.d.line([x - .5 * k, y - 14.4 * k, x - 9 * k, y, x - .5 * k, y + 14.4 * k], fill=14, width=int(.7 * k))


def stick(f, x, y, a):
    k = f.k
    ex, ey = f.limb(x, y, 78, 13, 1.0, 13)
    f.blob(ex, ey, 2.2, 1.9, 10)


def bottle(f, x, y, a):
    k = f.k
    f.d.rounded_rectangle([x - 2.4 * k, y - 7 * k, x + 2.4 * k, y + 2 * k], k, fill=12)
    f.d.rectangle([x - 1.2 * k, y - 9 * k, x + 1.2 * k, y - 7 * k], fill=10)


def spool(f, x, y, a):
    k = f.k
    f.d.rounded_rectangle([x - 3 * k, y - 2 * k, x + 3 * k, y + 2 * k], k, fill=5)
    f.d.rectangle([x - 1 * k, y - 2 * k, x + 1 * k, y + 2 * k], fill=10)


def guitar(f, x, y, a):
    k = f.k
    f.limb(x, y, 62, 15, 1.8, 11)
    f.blob(x - 2 * k, y + .5 * k, 5, 4.4, 12)
    f.blob(x + 2.6 * k, y - 1.5 * k, 3.6, 3.4, 12)
    f.blob(x + .4 * k, y - .6 * k, 1.6, 1.6, 1)


PROPS = dict(beer=beer, racket=racket, bow=bow, stick=stick, bottle=bottle, spool=spool, guitar=guitar)


def person(sheet, x, y, w, h, pose, rot=0, scale=1.0, **kw):
    """Draw a pose into a sprites.Sheet (or P image) cell."""
    fig = Figure(w, h, scale).draw(pose, **kw)
    if rot:
        fig.rotate(rot)
    im = fig.cell()
    dst = getattr(sheet, 'img', sheet)
    dst.paste(im, (x, y))
    return im


def rgba(pimg, palette):
    """Index image -> RGBA in a palette (index 0 clear), for previews."""
    p = np.array([tuple(c)[:3] if not isinstance(c, str) else hexrgb(c) for c in palette], np.uint8)
    a = np.asarray(pimg)
    return Image.fromarray(np.dstack([p[a], np.where(a, 255, 0).astype(np.uint8)]))
