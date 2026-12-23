"""Drawing kit for the photo album: everything is drawn at 4x with flat colours,
a dark outline, a shade side and a lit side, then boiled down to SNES pixels.
Coordinates are final pixels (floats welcome). Used by scenes.py."""
import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

K = 4
INK = (30, 20, 34)


def rgb(c):
    if isinstance(c, str):
        c = c.lstrip('#')
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(int(v) for v in c)


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shade(c, t=.32, to=(36, 16, 60)):
    return mix(c, to, t)


def light(c, t=.35, to=(255, 246, 214)):
    return mix(c, to, t)


def snap(c, q=24):
    """round to a coarse grid: neighbours share their in-between colours"""
    return tuple(min(248, int(round(v / q)) * q) for v in rgb(c))


INKS = [(56, 24, 32), (32, 24, 48), (24, 32, 40)]      # warm, cool, leafy


def line_for(c):
    r, g, b = rgb(c)
    if max(r, g, b) - min(r, g, b) < 28:
        return INKS[1]
    return INKS[1] if b >= max(r, g) else INKS[2] if g >= r else INKS[0]


def _bayer(n):
    if n == 1:
        return np.zeros((1, 1))
    b = _bayer(n // 2)
    return np.block([[4 * b, 4 * b + 2], [4 * b + 3, 4 * b + 1]])


BAY = (_bayer(4) + .5) / 16


def crisp(im, w, h, k=8):
    """4x canvas -> pixels by vote, not by averaging: every pixel ends up one
    of the colours that were drawn. Dark lines get extra votes so they hold."""
    a = np.asarray(im.convert('RGB')).astype(np.int32) >> 3
    c = (a[..., 0] << 10 | a[..., 1] << 5 | a[..., 2]).reshape(h, K, w, K).swapaxes(1, 2).reshape(h * w, K * K)
    lum = (a @ np.array([3, 6, 1])).reshape(h, K, w, K).swapaxes(1, 2).reshape(h * w, K * K)
    wt = np.where(lum < 62, 1.45, 1.0)
    # centre samples count a little more
    g = np.array([.8, 1.1, 1.1, .8])
    wt = wt * (g[:, None] * g[None]).reshape(-1)
    score = np.zeros(c.shape)
    for i in range(K * K):
        score += (c == c[:, i:i + 1]) * wt[:, i:i + 1]
    b = c[np.arange(len(c)), score.argmax(1)]
    o = np.stack([b >> 10, b >> 5 & 31, b & 31], -1).astype(np.uint8) << 3
    return Image.fromarray(o.reshape(h, w, 3))


class Pic:
    def __init__(self, w, h, seed=1):
        self.w, self.h = w, h
        self.im = Image.new('RGB', (w * K, h * K))
        self.r = random.Random(seed)
        self.sun = (-1, -1)             # where the light comes from
        self.ink = INK
        self.post = None
        self.rim = True
        self.open = False               # raised hands show fingers
        self.fire = None                # mask of things that glow by themselves

    def done(self):
        im = crisp(self.im, self.w, self.h)
        return self.post(im) if self.post else im

    def shadow(self, m, k=(.60, .66, .84)):
        """darken whatever is there, toward blue"""
        a = np.asarray(self.im).astype(float) * np.array(k)
        self.im.paste(Image.fromarray(a.astype(np.uint8)), (0, 0), m)

    def px(self, x0, y0, x1, y1, col):
        """a crisp block of final pixels, corners included"""
        ImageDraw.Draw(self.im).rectangle([int(x0) * K, int(y0) * K, int(x1) * K + K - 1, int(y1) * K + K - 1], fill=rgb(col))

    # ---- masks (whole canvas, 4x) ------------------------------------
    def mask(self):
        m = Image.new('L', self.im.size)
        return m, ImageDraw.Draw(m)

    def m_poly(self, *pts):
        m, d = self.mask()
        d.polygon([(x * K, y * K) for x, y in pts], fill=255)
        return m

    def m_ell(self, x, y, rx, ry, rot=0):
        m, d = self.mask()
        n = 40
        a = math.radians(rot)
        d.polygon([((x + rx * math.cos(t) * math.cos(a) - ry * math.sin(t) * math.sin(a)) * K,
                    (y + rx * math.cos(t) * math.sin(a) + ry * math.sin(t) * math.cos(a)) * K)
                   for t in (i * 2 * math.pi / n for i in range(n))], fill=255)
        return m

    def m_limb(self, pts, wid):
        """Tapered tube through pts; wid = width or list of widths."""
        if not isinstance(wid, (list, tuple)):
            wid = [wid] * len(pts)
        m, d = self.mask()
        for (x0, y0), (x1, y1), w0, w1 in zip(pts, pts[1:], wid, wid[1:]):
            n = max(2, int(math.hypot(x1 - x0, y1 - y0) * 1.5))
            for i in range(n + 1):
                t = i / n
                x, y, r = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, (w0 + (w1 - w0) * t) / 2
                d.ellipse([(x - r) * K, (y - r) * K, (x + r) * K, (y + r) * K], fill=255)
        return m

    def m_spline(self, pts, wid):
        return self.m_limb(spline(pts), resample(wid, len(spline(pts))) if isinstance(wid, (list, tuple)) else wid)

    @staticmethod
    def u(*ms):
        o = ms[0]
        for m in ms[1:]:
            o = ImageChops.lighter(o, m)
        return o

    @staticmethod
    def sub(a, b):
        return ImageChops.subtract(a, b)

    @staticmethod
    def both(a, b):
        return ImageChops.darker(a, b)

    # ---- painting ------------------------------------------------------
    def fill(self, m, col, alpha=1.0):
        if alpha < 1:
            m = m.point(lambda v: int(v * alpha))
        self.im.paste(rgb(col), (0, 0), m)

    def paint(self, m, col, line=True, lw=.9, sh=None, hi=None, d=None, pat=None, ink=None):
        """outline + base + shade side + lit side; pat(pic, box) -> mask list of (mask, colour)."""
        bb = m.getbbox()
        if not bb:
            return
        p = 14
        box = (max(0, bb[0] - p), max(0, bb[1] - p), min(self.im.width, bb[2] + p), min(self.im.height, bb[3] + p))
        c = m.crop(box)
        if line:
            r = max(1, int(round(lw * K)))
            o = c.filter(ImageFilter.MaxFilter(2 * (r // 2) + 1)).filter(ImageFilter.MaxFilter(2 * (r - r // 2) + 1))
            deep = rgb(ink) if ink else line_for(col)
            self.im.paste(deep, box[:2], o)
            if not ink and self.rim:
                q = max(1, int(lw * K * .8))
                e = ImageChops.subtract(o, ImageChops.offset(o, q if self.sun[0] < 0 else -q, q))
                self.im.paste(snap(mix(shade(col, .5), self.ink, .22)), box[:2], e.point(lambda v: 255 if v > 127 else 0))
        self.im.paste(rgb(col), box[:2], c)
        if pat:
            for pm, pc in pat(box):
                self.im.paste(rgb(pc), box[:2], ImageChops.darker(c, pm))
        size = min(bb[2] - bb[0], bb[3] - bb[1]) / K
        if d is None:
            d = max(.8, min(3.2, size * .16))
        dx, dy = int(-self.sun[0] * d * K), int(-self.sun[1] * d * K)
        if sh is not False:
            s = ImageChops.subtract(c, ImageChops.offset(c, -dx, -dy))
            t = 105 if pat else 255
            self.im.paste(rgb(sh or shade(col)), box[:2], s.point(lambda v: v * t // 255))
        if hi is not False and size > 3:
            q = max(1, int(d * .55 * K))
            hx, hy = (q if self.sun[0] < 0 else -q), q
            s = ImageChops.subtract(c, ImageChops.offset(c, hx, hy))
            t = 90 if pat else 170
            self.im.paste(rgb(hi or light(col)), box[:2], s.point(lambda v: v * t // 255))

    def poly(self, pts, col, **k):
        self.paint(self.m_poly(*pts), col, **k)

    def ell(self, x, y, rx, ry, col, rot=0, **k):
        self.paint(self.m_ell(x, y, rx, ry, rot), col, **k)

    def limb(self, pts, wid, col, **k):
        self.paint(self.m_limb(pts, wid), col, **k)

    def curve(self, pts, wid, col, **k):
        self.paint(self.m_spline(pts, wid), col, **k)

    def line(self, pts, wid, col, alpha=1.0):
        self.fill(self.m_limb(pts, wid), col, alpha)

    def low(self, arr, alpha=None):
        """paste a 1x RGB array (h, w, 3) or (arr, mask) over the canvas, crisp."""
        im = Image.fromarray(np.uint8(np.clip(arr, 0, 255))).resize(self.im.size, Image.NEAREST)
        if alpha is None:
            self.im.paste(im)
        else:
            self.im.paste(im, (0, 0), Image.fromarray(np.uint8(alpha * 255)).resize(self.im.size, Image.NEAREST))

    # ---- patterns -------------------------------------------------------
    def plaid(self, a, b, step=5.0, rot=0):
        """a over the base colour as broad bands, b as thin lines."""
        def f(box):
            w, h = box[2] - box[0], box[3] - box[1]
            yy, xx = np.mgrid[0:h, 0:w] / K
            xx = xx + box[0] / K
            yy = yy + box[1] / K
            t = math.radians(rot)
            u, v = xx * math.cos(t) + yy * math.sin(t), -xx * math.sin(t) + yy * math.cos(t)
            A = (u % step) < step * .45
            B = (v % step) < step * .45
            L = (np.abs(u % step - step * .72) < .28) | (np.abs(v % step - step * .72) < .28)
            m = lambda z: Image.fromarray(np.uint8(z * 255))
            r = [(m(A ^ B), mix(a, b, .0)), (m(A & B), shade(a, .45))]
            if b:
                r.append((m(L), b))
            return r
        return f

    def stripes(self, a, step=4, rot=0, duty=.45):
        def f(box):
            w, h = box[2] - box[0], box[3] - box[1]
            yy, xx = np.mgrid[0:h, 0:w] / K
            t = math.radians(rot)
            v = -(xx + box[0] / K) * math.sin(t) + (yy + box[1] / K) * math.cos(t)
            return [(Image.fromarray(np.uint8(((v % step) < step * duty) * 255)), a)]
        return f


def spline(pts, n=7):
    if len(pts) < 3:
        return pts
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        for j in range(n):
            t = j / n
            out.append(tuple(.5 * (2 * p[i][k] + (p[i + 1][k] - p[i - 1][k]) * t
                                   + (2 * p[i - 1][k] - 5 * p[i][k] + 4 * p[i + 1][k] - p[i + 2][k]) * t * t
                                   + (3 * p[i][k] - p[i - 1][k] - 3 * p[i + 1][k] + p[i + 2][k]) * t ** 3) for k in (0, 1)))
    out.append(pts[-1])
    return out


def resample(w, n):
    return list(np.interp(np.linspace(0, len(w) - 1, n), range(len(w)), w))


# ======================================================================
# scenery (drawn straight at 1x: dithered bands, dabs, blades)
def noise(w, h, cell, rng):
    gw, gh = int(w / cell) + 3, int(h / cell) + 3
    g = np.array([[rng.random() for _ in range(gw)] for _ in range(gh)])
    y, x = np.mgrid[0:h, 0:w] / cell
    i, j = y.astype(int), x.astype(int)
    f, e = y - i, x - j
    f, e = f * f * (3 - 2 * f), e * e * (3 - 2 * e)
    return (g[i, j] * (1 - f) * (1 - e) + g[i + 1, j] * f * (1 - e) + g[i, j + 1] * (1 - f) * e + g[i + 1, j + 1] * f * e)


def ramp(v, cols, dith=1.0):
    """v 0..1 -> stepped colours with ordered dithering between the steps."""
    cols = np.array([rgb(c) for c in cols], float)
    h, w = v.shape
    b = np.tile(BAY, (h // 4 + 1, w // 4 + 1))[:h, :w]
    q = np.clip(v, 0, .9999) * (len(cols) - 1)
    i = np.floor(q + (b - .5) * dith + .5).astype(int).clip(0, len(cols) - 1)
    return cols[i]


def sky(p, cols, y0=0, y1=None, dith=1.0):
    y1 = p.h if y1 is None else y1
    v = np.tile(((np.arange(p.h) - y0) / max(1, y1 - y0)).clip(0, 1)[:, None], (1, p.w))
    p.low(ramp(v, cols, dith))


def clouds(p, items, body='#f4f8fc', under='#b8cce8', lit='#ffffff'):
    for x, y, s in items:
        rr = random.Random(int(x * 7 + y * 13))
        blobs = [(x + rr.uniform(-1.6, 1.6) * s, y - rr.uniform(0, .5) * s, rr.uniform(.45, .8) * s) for _ in range(7)]
        blobs += [(x - .5 * s, y - .35 * s, s * .85), (x + .6 * s, y - .2 * s, s * .7)]
        m = p.u(*[p.m_ell(a, b, r * 1.25, r * .72) for a, b, r in blobs])
        cut = p.m_poly((0, 0), (p.w, 0), (p.w, y + s * .22), (0, y + s * .22))
        m = p.both(m, cut)
        p.paint(m, body, line=False, sh=under, hi=lit, d=s * .22)


def treeline(p, y, hmin, hmax, cols, step=7, seed=0, x0=0, x1=None, base=None, kind='cedar'):
    """A row of evergreens standing on y; cols dark -> light."""
    rr = random.Random(seed)
    x1 = p.w if x1 is None else x1
    x = x0 - 6
    trees = []
    while x < x1 + 6:
        trees.append((x, rr.uniform(hmin, hmax)))
        x += rr.uniform(.6, 1.4) * step
    rr.shuffle(trees)
    for tx, th in trees:
        cedar(p, tx, y, th, cols, rr, kind)
    if base:
        p.fill(p.m_poly((x0, y - 1), (x1, y - 1), (x1, y + 2), (x0, y + 2)), base)


def cedar(p, x, y, h, cols, rr=None, kind='cedar', w=None):
    """one evergreen: layered ragged boughs, dark core, lit tips on the sun side"""
    rr = rr or random.Random(int(x * 3 + h))
    w = w or h * (.36 if kind == 'cedar' else .44)
    n = max(4, int(h / 5))
    d = ImageDraw.Draw(p.im)
    sx = p.sun[0]
    d.polygon([(x * K, (y - h) * K), ((x + w * .52) * K, y * K), ((x - w * .52) * K, y * K)], fill=rgb(cols[0]))
    for i in range(n):
        t = (i + .6) / n
        yy = y - h + h * t
        half = w * (t ** .8) * rr.uniform(.8, 1.12)
        m = max(3, int(half * 1.1))
        for j in range(m):
            u = rr.uniform(-1, 1)
            bx, by = x + u * half, yy + abs(u) * h / n * .5 + rr.uniform(-1, 1)
            c = cols[min(len(cols) - 1, max(0, int((.5 + u * sx * .45 + rr.uniform(-.28, .28)) * len(cols))))]
            r = rr.uniform(1.0, 2.2) * max(.7, min(1.7, h / 45))
            d.polygon([((bx - r * 1.2) * K, by * K), (bx * K, (by - r) * K), ((bx + r * 1.2) * K, by * K), (bx * K, (by + r * 1.1) * K)], fill=rgb(c))


def foliage(p, x, y, rx, ry, cols, n=None, seed=None, r=(1.0, 2.4)):
    """leafy spring crown of dabs, light on top"""
    rr = random.Random(seed if seed is not None else int(x * 5 + y))
    d = ImageDraw.Draw(p.im)
    n = n or int(rx * ry * .55)
    pts = []
    for _ in range(n):
        a, q = rr.uniform(0, 2 * math.pi), math.sqrt(rr.random())
        pts.append((x + math.cos(a) * q * rx, y + math.sin(a) * q * ry))
    pts.sort(key=lambda t: -((t[1] - y) / ry - (t[0] - x) / rx * p.sun[0] * -.4) + rr.uniform(-.7, .7))
    for i, (bx, by) in enumerate(pts):
        v = i / n
        c = cols[min(len(cols) - 1, int(v * len(cols)))]
        q = rr.uniform(*r)
        d.ellipse([(bx - q) * K, (by - q * .75) * K, (bx + q) * K, (by + q * .75) * K], fill=rgb(c))


def trunk(p, x, y0, y1, w, col, lean=0, seed=0):
    p.poly([(x - w / 2, y1), (x - w * .36 + lean, y0), (x + w * .36 + lean, y0), (x + w / 2, y1)], col, lw=.6)
    rr = random.Random(seed or int(x))
    for _ in range(int((y1 - y0) * w / 14)):
        yy = rr.uniform(y0, y1)
        xx = x + rr.uniform(-.32, .32) * w + lean * (y1 - yy) / (y1 - y0)
        p.line([(xx, yy), (xx, yy + rr.uniform(2, 5))], .8, shade(col, .4))


def ground(p, y0, cols, y1=None, cell=9, dith=1.3, seed=3, squash=.45, edge=None, bias=0):
    """dithered turf / gravel band from y0 (or a poly mask `edge`) down"""
    rr = random.Random(seed)
    y1 = p.h if y1 is None else y1
    n = noise(p.w, int(p.h / squash) + 4, cell, rr)[(np.arange(p.h) / squash).astype(int)]
    n = n * .75 + noise(p.w, p.h, 3, rr) * .25
    g = (np.arange(p.h) - y0)[:, None] / max(1, (y1 - y0))
    v = (n - .5) * 1.1 + .5 + (g - .5) * bias
    a = np.zeros((p.h, p.w))
    a[int(y0):int(y1)] = 1
    if edge is not None:
        a = np.asarray(edge.resize((p.w, p.h), Image.BOX)) / 255.0 > .5
        a = a.astype(float)
    p.low(ramp(v, cols, dith), a)


def blades(p, box, cols, n, h=(2, 4), seed=4, flowers=None, nf=0):
    rr = random.Random(seed)
    x0, y0, x1, y1 = box
    pts = sorted(((rr.uniform(x0, x1), rr.uniform(y0, y1)) for _ in range(n)), key=lambda t: t[1])
    for x, y in pts:
        s = .6 + .6 * (y - y0) / max(1, y1 - y0)
        hh = rr.uniform(*h) * s
        p.line([(x, y), (x + rr.uniform(-1, 1), y - hh)], .8, rr.choice(cols))
    for _ in range(nf):
        x, y = rr.uniform(x0, x1), rr.uniform(y0, y1)
        s = .5 + .6 * (y - y0) / max(1, y1 - y0)
        p.fill(p.m_ell(x, y, 1.3 * s, 1.0 * s), flowers)


def gravel(p, y0, base=('#8c7c70', '#a49484', '#b8a898', '#cbbca8'), n=500, seed=8, y1=None, edge=None):
    ground(p, y0, base, y1=y1, cell=7, dith=1.7, seed=seed, edge=edge)
    rr = random.Random(seed)
    d = ImageDraw.Draw(p.im)
    y1 = y1 or p.h
    em = edge
    for _ in range(n):
        x, y = rr.uniform(0, p.w), y0 + (y1 - y0) * rr.random() ** .8
        if em is not None and not em.getpixel((min(em.width - 1, int(x * K)), min(em.height - 1, int(y * K)))):
            continue
        s = .5 + 1.0 * (y - y0) / max(1, y1 - y0)
        c = rr.choice([base[0], base[3], light(base[3], .4), shade(base[0], .3)])
        d.ellipse([(x - s) * K, (y - s * .6) * K, (x + s) * K, (y + s * .6) * K], fill=rgb(c))


def water(p, y0, cols, y1=None, t=0.0, glint='#e8f8ff', ng=40, seed=5, edge=None, ripple=True):
    """still pond: horizontal bands that waver; t loops 0..1"""
    rr = random.Random(seed)
    y1 = p.h if y1 is None else y1
    yy, xx = np.mgrid[0:p.h, 0:p.w].astype(float)
    dep = ((yy - y0) / max(1, y1 - y0)).clip(0, 1)
    ph = 2 * math.pi * t
    s = 1.5 + dep * 5
    w = np.sin(xx / (9 + dep * 14) + yy * .9 + ph) + np.sin(xx / (5 + dep * 9) - yy * 1.7 + ph + 1.3)
    v = dep + w * .085 * (1 if ripple else 0)
    a = np.zeros((p.h, p.w))
    a[int(y0):int(y1)] = 1
    if edge is not None:
        a = (np.asarray(edge.resize((p.w, p.h), Image.BOX)) > 127).astype(float)
    p.low(ramp(v, cols, .9), a)
    d = ImageDraw.Draw(p.im)
    for i in range(ng):
        x, y = rr.uniform(0, p.w), rr.uniform(y0 + 2, y1 - 1)
        k = (i / ng + t) % 1
        if k > .55:
            continue
        ln = (1.5 + 5 * (y - y0) / max(1, y1 - y0)) * math.sin(k / .55 * math.pi)
        if edge is not None and not edge.getpixel((int(x * K) % edge.width, min(edge.height - 1, int(y * K)))):
            continue
        d.line([(x - ln) * K, y * K, (x + ln) * K, y * K], fill=rgb(glint), width=int(.8 * K))


def reflect(p, y0, src_h, alpha=.55, tint=(20, 50, 70), y1=None, t=0.0, edge=None, squash=1.0):
    """mirror what stands above y0 into the water below, broken by ripples"""
    im = np.asarray(p.done()).astype(float)
    y1 = min(p.h, y1 or p.h)
    out = im.copy()
    for y in range(int(y0), int(y1)):
        k = y - y0
        sy = int(y0 - 1 - k / squash)
        if sy < max(0, y0 - src_h):
            break
        off = int(round(math.sin(y * 1.1 + 2 * math.pi * t) * (1 + k * .04)))
        row = np.roll(im[sy], off, 0)
        al = alpha * (1 - .5 * k / max(1, y1 - y0))
        out[y] = im[y] * (1 - al) + (row * .72 + np.array(tint) * .28) * al
    a = np.zeros((p.h, p.w))
    a[int(y0):int(y1)] = 1
    if edge is not None:
        a = a * (np.asarray(edge.resize((p.w, p.h), Image.BOX)) > 127)
    p.low(out, a)


# ----------------------------------------------------------------------
# things
WARM = ((1.12, 1.05, .90), (1.08, .97, .86), (1.02, .88, .84), (.92, .81, .87), (.78, .73, .88))
COOL = ((.80, .82, 1.0),) * 5


def firelight(p, x, y, r, warm=WARM, ry=.85, bg=None):
    """night light on the figures: falls off from (x, y) in five steps, cooling
    as it goes; the steps break in short dashes. The land behind (bg, the
    backdrop) was painted for the hour already and flames keep their own light."""
    bg = np.asarray(crisp(bg, p.w, p.h)) if bg is not None else None

    def f(im):
        a = np.asarray(im).astype(float)
        h, w = a.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        rr = random.Random(5)
        off = np.zeros((h, w))
        for i in range(h):
            j = 0
            while j < w:
                n = rr.randrange(4, 13)
                off[i, j:j + n] = rr.uniform(-.04, .04)
                j += n
        d = np.hypot(xx - x, (yy - y) / ry) / r + off
        k = np.clip((d * 4).astype(int), 0, 4)
        g = np.array(warm)[k]
        hot = (a[..., 0] > 208) & (a[..., 0] > a[..., 2] * 1.7)
        fire = p.fire
        if fire is not None:
            hot = np.asarray(fire.resize((w, h), Image.BOX)) > 90
        if bg is not None:
            hot = hot | (a == bg).all(-1)
        o = np.where(hot[..., None], a, a * g)
        return Image.fromarray(((np.clip(o, 0, 255) + 2).clip(0, 255).astype(np.uint8) >> 3) << 3)
    return f


def rimlight(p, bg, dx, dy, col, x0=0, x1=999, y0=0, y1=999):
    """a 1-px line of light on the side of the figures that faces (dx, dy)"""
    b = np.asarray(crisp(bg, p.w, p.h))

    def f(im):
        a = np.asarray(im).copy()
        m = (a != b).any(-1)
        if p.fire is not None:
            m &= ~(np.asarray(p.fire.resize((p.w, p.h), Image.BOX)) > 60)
        out = np.roll(np.roll(m, -dx, 1), -dy, 0)          # the neighbour toward the light
        e = m & ~out
        n = np.zeros(m.shape, int)                         # drop crumbs: a lit pixel needs company
        for sx in (-1, 0, 1):
            for sy in (-1, 0, 1):
                n += np.roll(np.roll(e, sx, 1), sy, 0)
        yy, xx = np.mgrid[0:p.h, 0:p.w]
        e &= (n >= 3) & (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
        a[e] = rgb(col)
        return Image.fromarray(a)
    return f


def both(*fs):
    def f(im):
        for q in fs:
            im = q(im)
        return im
    return f


def footer(y, k=.45):
    """the foot of a full-screen picture falls into shadow, where the words go"""
    def f(im):
        a = np.asarray(im).astype(float)
        a[y:y + 3] *= .5 + k / 2
        a[y + 3:] *= k
        return Image.fromarray((a.astype(np.uint8) >> 3) << 3)
    return f


def flames(p, x, y, w, h, t, seed=0, n=5, cols=('#c02810', '#f06018', '#f8a020', '#f8e060', '#fffce0')):
    """layered licking flames standing on y; t loops 0..1"""
    for li, c in enumerate(cols):
        s = 1 - li * .19
        ms = []
        rr = random.Random(seed + 7)
        for i in range(n):
            u = (i + .5) / n * 2 - 1
            ph, sp = rr.random(), rr.choice([1, 1, 2])
            wv = math.sin(2 * math.pi * (t * sp + ph))
            hh = h * (.35 + .65 * s) * (1 - .55 * abs(u) ** 1.3) * (.8 + .2 * wv) * rr.uniform(.8, 1.05)
            bw = w / n * 1.7 * s
            cx = x + u * w * .42 * s
            tipx = cx + math.sin(2 * math.pi * (t + ph) + .7) * w * .07 - u * w * .12
            m = p.m_spline([(cx, y - bw * .3), (cx - math.sin(2 * math.pi * (t * sp + ph)) * bw * .35, y - hh * .45), (tipx, y - hh)],
                           [bw, bw * .72, bw * .08])
            ms.append(m)
        ms.append(p.m_ell(x, y - w * .06, w * .46 * s, w * .14 * s))
        m = p.u(*ms)
        p.paint(m, c, line=False, sh=False, hi=False)
        p.fire = m if p.fire is None else p.u(p.fire, m)


def embers(p, x, y, w, h, t, n=10, seed=2, col='#ffc040'):
    rr = random.Random(seed)
    for i in range(n):
        ph = rr.random()
        k = (t + ph) % 1
        ex = x + (rr.uniform(-.5, .5) + math.sin(k * 6 + ph * 9) * .12) * w
        ey = y - k * h
        r = (1 - k) * .9 + .3
        p.fill(p.m_ell(ex, ey, r, r), mix(col, '#e04010', k))


def smoke(p, x, y, h, t, w=10, col='#d8dce4', alpha=.40, n=7, drift=6, seed=1):
    """one ribbon that climbs, widens and frays: never a string of balls"""
    ph = 2 * math.pi * t
    def rib(o, k0, k1, wid):
        pts, ws = [], []
        for i in range(24):
            k = k0 + (k1 - k0) * i / 23
            pts.append((x + math.sin(k * 6.5 - ph + o) * w * (.10 + .42 * k) + drift * k * k + o * w * .12, y - k * h))
            u = (k - k0) / (k1 - k0)
            ws.append(w * wid * (.25 + k) * (math.sin(math.pi * min(1, u * .86 + .10)) ** .7) * (1 + .18 * math.sin(k * 15 - 2 * ph + o)))
        return p.m_limb(pts, [max(.5, q) for q in ws])
    p.fill(p.u(rib(0, 0, 1, .62), rib(1.9, .25, .92, .42)), col, alpha * .55)
    p.fill(p.u(rib(-.35, .05, .74, .28), rib(1.7, .36, .8, .18)), col, alpha * .6)


def log(p, x0, y0, x1, y1, w, bark='#6a4a34', end='#d8b078'):
    p.limb([(x0, y0), (x1, y1)], w, bark, lw=.8)
    for i in range(3):
        f = -.25 + i * .25
        nx, ny = -(y1 - y0), (x1 - x0)
        l = math.hypot(nx, ny) or 1
        p.line([(x0 + nx / l * w * f, y0 + ny / l * w * f), (x1 + nx / l * w * f, y1 + ny / l * w * f)], .6, shade(bark, .4))
    p.ell(x1, y1, w * .34, w * .5, end, rot=math.degrees(math.atan2(y1 - y0, x1 - x0)), lw=.7)
    p.fill(p.m_ell(x1, y1, w * .16, w * .26, math.degrees(math.atan2(y1 - y0, x1 - x0))), shade(end, .3))


def firepit(p, x, y, w, stone='#a89c94', t=None, h=22, seed=0, logs=True):
    ry = w * .22
    n = 15
    for i in range(n):
        a = math.pi + math.pi * (i + .5) / n
        p.ell(x + math.cos(a) * w * .5, y + math.sin(a) * ry, w * .075, w * .05, shade(stone, .15 + .1 * (i % 2)), lw=.7)
    p.fill(p.m_ell(x, y, w * .44, ry * .82), '#3a2a2c')
    if logs:
        log(p, x - w * .30, y + 1, x + w * .16, y - 4, w * .10)
        log(p, x + w * .30, y + 2, x - w * .12, y - 5, w * .10)
    if t is not None:
        p.fill(p.m_ell(x, y, w * .34, ry * .5), '#e05018')
        flames(p, x, y + 1, w * .55, h, t, seed)
    for i in range(n):
        a = math.pi * (i + .5) / n
        c = stone if i % 3 else light(stone, .2)
        p.ell(x + math.cos(a) * w * .5, y + math.sin(a) * ry, w * .078, w * .062, c, lw=.7)


def adirondack(p, x, y, s, col, d=1, back=True, front=True):
    """chair facing d (1 right, -1 left, 0 front); s = seat width; (x, y) = seat centre"""
    c2 = shade(col, .3)
    if d == 0:
        if back:
            for i in range(5):
                u = i - 2
                top = -s * (1.25 - .07 * u * u)
                p.poly([(x + u * s * .19 - s * .09, y), (x + u * s * .22 - s * .10, y + top), (x + u * s * .22 + s * .10, y + top),
                        (x + u * s * .19 + s * .09, y)], col, lw=.7, d=.8)
        if front:
            p.poly([(x - s * .5, y), (x + s * .5, y), (x + s * .56, y + s * .2), (x - s * .56, y + s * .2)], col, lw=.8)
            for q in (-1, 1):
                p.poly([(x + q * s * .56, y + s * .12), (x + q * s * .72, y + s * .12), (x + q * s * .74, y + s * .75), (x + q * s * .6, y + s * .75)], c2, lw=.8)
                p.poly([(x + q * s * .5, y - s * .28), (x + q * s * .74, y - s * .28), (x + q * s * .82, y - s * .12), (x + q * s * .52, y - s * .12)], light(col, .15), lw=.8)
        return
    X = lambda a: x + d * a * s
    if back:
        p.poly([(X(-.95), y - s * 1.25), (X(-.72), y - s * 1.32), (X(-.22), y + s * .12), (X(-.52), y + s * .12)], col, lw=.8)
        p.poly([(X(-.5), y - s * .02), (X(-.32), y), (X(-.62), y + s * .7), (X(-.82), y + s * .7)], c2, lw=.8)
        p.poly([(X(-.5), y + s * .05), (X(.62), y - s * .12), (X(.66), y + s * .06), (X(-.45), y + s * .24)], col, lw=.8)
    if front:
        p.poly([(X(.5), y - s * .3), (X(.68), y - s * .3), (X(.74), y + s * .7), (X(.55), y + s * .7)], c2, lw=.8)
        p.poly([(X(-.66), y - s * .42), (X(.78), y - s * .42), (X(.8), y - s * .28), (X(-.6), y - s * .28)], light(col, .15), lw=.8)


def campchair(p, x, y, s, col, d=0, frame='#50506a'):
    for a, b in (((-.5, .1), (.42, .8)), ((.5, .1), (-.42, .8)), ((-.55, -.7), (-.5, .8)), ((.55, -.7), (.5, .8))):
        p.line([(x + a[0] * s, y + a[1] * s), (x + b[0] * s, y + b[1] * s)], 1.6, frame)
    p.poly([(x - s * .58, y - s * .95), (x + s * .58, y - s * .95), (x + s * .5, y + s * .1), (x - s * .5, y + s * .1)], col, lw=.8)
    p.poly([(x - s * .55, y), (x + s * .55, y), (x + s * .6, y + s * .22), (x - s * .6, y + s * .22)], shade(col, .15), lw=.8)


def cabin_bg(p, gy, mode='gold', chairs=False, seed=24):
    """the shared drawn cabin (tools/scene.py) as this picture's backdrop"""
    import os
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools'))
    from scene import cabin
    p.low(np.asarray(cabin(p.w, p.h, gy, mode, seed, chairs).convert('RGB')).astype(float))


def railing(p, x0, x1, y, h, col='#b08860', posts=5):
    n = int((x1 - x0) / 4)
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        p.line([(x, y), (x, y - h)], 1.1, shade(col, .25))
    for i in range(posts):
        x = x0 + (x1 - x0) * i / (posts - 1)
        p.poly([(x - 1.2, y), (x - 1.2, y - h - 2), (x + 1.2, y - h - 2), (x + 1.2, y)], col, lw=.7, d=.6)
    p.poly([(x0 - 1, y - h), (x1 + 1, y - h), (x1 + 1, y - h + 2), (x0 - 1, y - h + 2)], light(col, .2), lw=.7, d=.5)


def can(p, x, y, s, col='#30a050'):
    p.poly([(x - s * .5, y - s), (x + s * .5, y - s), (x + s * .5, y + s), (x - s * .5, y + s)], col, lw=.7, d=.7)
    p.fill(p.m_ell(x, y - s, s * .5, s * .22), '#e8ecf0')


def guitar_at(x, y, s, ang):
    """point on a guitar: (along the neck, across; + = toward the floor), in lower-bout radii"""
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    return lambda along, side=0.0: (x + ux * along * s - uy * side * s, y + uy * along * s + ux * side * s)


STRUM, FRET = .34, 2.95


def guitar(p, x, y, s, ang, body='#e0a050'):
    """body centre (x, y), s = lower bout radius, neck pointing at ang degrees"""
    P = guitar_at(x, y, s, ang)
    p.limb([P(1.2), P(3.75)], s * .27, '#6a4028', lw=.7)
    p.poly([P(3.7, -.15), P(3.7, .15), P(4.5, .24), P(4.5, -.24)], '#4a2c20', lw=.7)
    for k in (3.92, 4.14, 4.36):
        for q in (-1, 1):
            p.fill(p.m_ell(*P(k, q * .34), s * .075, s * .075), '#e8e0d0')
    m = p.u(p.m_ell(*P(0), s, s * .98), p.m_ell(*P(1.15), s * .74, s * .74))
    p.paint(m, body, lw=.9)
    p.limb([P(1.25), P(2.0)], s * .24, '#6a4028', line=False)
    p.fill(p.m_ell(*P(.78), s * .40, s * .40), light(body, .45))
    p.fill(p.m_ell(*P(.78), s * .32, s * .32), '#3a2420')
    p.line([P(-.42, -.32), P(-.42, .32)], s * .16, '#4a2c20')
    p.line([P(-.42), P(3.75)], .6, '#f8f0d8', .8)


def grip(x, y, s, ang, n, h):
    """joints for a right-hander on that guitar (body to screen left): the
    strumming forearm comes over the top edge to the strings, the other hand
    comes up from under the neck. n = neck joint, h = torso scale."""
    P = guitar_at(x, y, s, ang)
    def f(beat=0.0, slide=0.0):
        hl, hr = P(STRUM, -.04 + .20 * beat), P(FRET + slide, .30)
        el = (n[0] - h * .40, n[1] + h * .44)
        er = P(2.15 + slide * .3, .98)
        return dict(eL=el, hL=hl, eR=er, hR=hr)
    return f


def fretting(p, x, y, s, ang, R, skin, slide=0.0):
    """four fingertips curled up over the fingerboard (the palm is behind it)"""
    P = guitar_at(x, y, s, ang)
    sk = rgb(SKIN.get(skin, skin))
    k0, w = FRET + slide, max(1.7, R * .17) / s
    m = p.u(*[p.m_limb([P(k0 + (i - 1.5) * w * 1.25, .34), P(k0 + (i - 1.5) * w * 1.25 + .02, -.04 - .05 * (i in (1, 2)))], w * s) for i in range(4)])
    p.paint(m, sk, lw=.8, d=.5, hi=False)
    for i in range(3):              # the gaps between them
        k = k0 + (i - 1) * w * 1.25
        p.line([P(k, .30), P(k + .02, .02)], .6, shade(sk, .38, (150, 50, 40)))


# ======================================================================
# people
SKIN = {'fair': '#f8c098', 'pink': '#f8c098', 'warm': '#e8ac80', 'tan': '#d89868', 'olive': '#d09460', 'brown': '#a06a44'}


def head(p, x, y, R, skin='fair', turn=0.0, tilt=0, hair='#4a3020', cut='short', hat=None, hatc='#3060b0', hatb=None,
         beard=None, specs=None, face='smile', brow=0, look=0, ear=True, blush=True, bandc=None, back_only=None):
    """R = half the face's height; turn -1 (left) .. 1 (right); tilt degrees"""
    sk = rgb(SKIN.get(skin, skin))
    a = math.radians(tilt)
    ca, sa = math.cos(a), math.sin(a)

    def P(u, v):
        return x + (u * ca - v * sa) * R, y + (u * sa + v * ca) * R

    def E(u, v, ru, rv, r=0):
        return p.m_ell(*P(u, v), ru * R, rv * R, tilt + r)

    def G(*q):
        return p.m_poly(*[P(*k) for k in q])

    def C(q, w):
        return p.m_spline([P(*k) for k in q], [v * R for v in w] if isinstance(w, (list, tuple)) else w * R)
    lw = min(1.1, max(.7, R * .07))
    t = turn
    if R < 7 and face in ('grin', 'laugh'):      # too few pixels for teeth
        face = 'wide'
    hc = rgb(hair)
    # long hair behind (person() draws it first, behind the shoulders)
    if back_only is not False and cut in ('long', 'bob'):
        L = 1.6 if cut == 'long' else .95
        p.paint(p.u(E(-.04 * t, -.05, 1.02, 1.08), G((-1.0, -.1), (1.0, -.1), (.95, L), (.3, L + .12), (-.3, L + .12), (-.95, L))), hc, lw=lw)
    if back_only is not False and cut == 'pony':
        s = -1 if t >= 0 else 1
        p.paint(C([(s * .75, -.35), (s * 1.35, -.1), (s * 1.45, .75)], [.42, .5, .12]), hc, lw=lw)
    if back_only is not False and cut == 'bun':
        p.paint(E(-.35 * t, -1.18, .42, .38), hc, lw=lw)
    if back_only:
        return
    # ears
    if ear and hat != 'hood' and cut not in ('long', 'bob'):
        for s in (-1, 1):
            if s * t < .55:
                k = 1 - max(0, -s * t) * .1
                p.paint(E(s * .86 * k - t * .22, .10, .17, .24), sk, lw=lw, d=.6)
    # face
    fm = p.u(E(0, -.10, .84, .88), E(t * .06, .26, .70, .74), E(t * .12, .55, .46, .44))
    p.paint(fm, sk, lw=lw, d=max(.8, R * .13))
    ex, ey = t * .30, .02
    # beard under the mouth
    if beard:
        bc = rgb(bandc) if bandc else hc
        kind = beard
        if kind == 'full':
            b = p.both(p.u(E(t * .10, .52, .74, .58), E(t * .1, .72, .50, .42)), p.sub(p.u(fm, E(t * .12, .74, .52, .42)), E(t * .12, -.20, .70, .52)))
            p.paint(b, bc, line=False, d=max(.6, R * .08), hi=False)
        elif kind == 'stubble':
            b = p.both(fm, p.sub(E(t * .10, .55, .80, .60), E(t * .14, -.12, .74, .50)))
            p.fill(b, mix(sk, bc, .45), .75)
        elif kind == 'goatee':
            p.fill(E(t * .22, .74, .30, .26), bc)
            p.fill(E(t * .24, .34, .30, .10), bc)
    if blush:
        for s in (-1, 1):
            if s * t < .8:
                p.fill(p.both(fm, E(ex + s * .50, .32, .17, .11)), mix(sk, '#f06050', .5), .7)
    # nose
    nx = t * .46
    p.fill(E(nx + t * .06, .20, .12 + abs(t) * .05, .10), shade(sk, .28, (150, 40, 40)))
    p.fill(E(nx, .14, .10 + abs(t) * .05, .11), light(sk, .18))
    # mouth
    mx, my = t * .28, .50
    dark = '#5a1820'
    if face in ('smile', 'closed', 'calm'):
        w, dp = (.30, .13) if face != 'calm' else (.22, .05)
        p.fill(C([(mx - w, my - .02), (mx, my + dp), (mx + w, my - .02)], .10), dark)
    elif face in ('grin', 'laugh'):
        w, dp = (.36, .30) if face == 'grin' else (.40, .46)
        m = G((mx - w, my - .10), (mx + w, my - .10), (mx + w * .8, my + dp * .5), (mx + w * .3, my + dp), (mx - w * .3, my + dp), (mx - w * .8, my + dp * .5))
        p.paint(m, dark, lw=lw * .6, sh=False, hi=False)
        p.fill(p.both(m, G((mx - w, my - .12), (mx + w, my - .12), (mx + w * .9, my + .06), (mx - w * .9, my + .06))), '#fffaf0')
        if face == 'laugh':
            p.fill(p.both(m, E(mx, my + dp, w * .6, .18)), '#e06868')
    elif face in ('yell', 'ooh', 'sing'):
        w, h = {'yell': (.33, .32), 'ooh': (.17, .20), 'sing': (.22, .25)}[face]
        m = E(mx, my + .14, w, h)
        p.paint(m, dark, lw=lw * .6, sh=False, hi=False)
        if face == 'yell':
            p.fill(p.both(m, E(mx, my - .22, w * .9, .17)), '#fffaf0')
            p.fill(p.both(m, E(mx, my + .42, w * .8, .16)), '#e06868')
    elif face == 'wide':
        qx, qy = P(mx, my - .04)
        qx, qy = int(round(qx)) - 1, int(round(qy)) - 1
        p.px(qx - 1, qy, qx + 2, qy, '#fffaf0')
        p.px(qx, qy + 1, qx + 1, qy + 1, '#a02c38')
        p.px(qx - 1, qy + 1, qx - 1, qy + 1, '#a02c38')
        p.px(qx + 2, qy + 1, qx + 2, qy + 1, '#a02c38')
    elif face == 'flat':
        p.fill(C([(mx - .24, my + .04), (mx + .24, my + .02)], .09), dark)
    elif face == 'smirk':
        p.fill(C([(mx - .26, my + .08), (mx + .05, my + .08), (mx + .32, my - .08)], .09), dark)
    # eyes
    for s in (-1, 1):
        k = 1 - .25 * max(0, s * t)
        cx = ex + s * .36 * k
        if abs(cx) > .86:
            continue
        if face in ('laugh', 'closed') or look == 'shut':
            p.fill(C([(cx - .15, ey + .03), (cx, ey - .07), (cx + .15, ey + .03)], .09), INK)
        elif R < 9:
            qx, qy = P(cx + t * .05, ey + (.12 if R < 7 else 0))
            qx, qy = int(math.floor(qx)), int(math.floor(qy - .4))
            p.px(qx, qy, qx, qy + 1, INK)
        else:
            p.fill(E(cx, ey, .17 * k, .19), '#fffaf4')
            p.fill(C([(cx - .17, ey - .10), (cx, ey - .20), (cx + .17, ey - .10)], .07), INK)
            q = look if isinstance(look, (int, float)) else 0
            p.fill(E(cx + t * .05 + q * .06, ey + .01, .095, .13), INK)
            p.fill(E(cx + t * .05 + q * .06 - .03, ey - .04, .035, .04), '#ffffff')
        by = ey - .32 - brow * .1
        if R < 7:
            continue
        p.fill(C([(cx - .19, by + .04 + s * brow * .04), (cx, by - .03), (cx + .19, by + .04 - s * brow * .04)], .085), shade(hc, .1))
    # hair on top
    if cut != 'bald' and hat not in ('toque', 'hood', 'bandana'):
        cap = E(-.03 * t, -.18, .93, .92)
        clear = p.u(E(t * .22, .24, .78, .66), G((-2, .05), (2, .05), (2, 3), (-2, 3)))
        if cut == 'curly':
            cap = p.u(cap, *[E(math.cos(q) * .84 - .03 * t, -.30 + math.sin(q) * .70, .30, .28) for q in np.linspace(-math.pi * 1.04, .04 * math.pi, 9)])
        if cut in ('short', 'spiky', 'curly', 'fringe') and not hat:
            clear = p.u(E(t * .24, .22, .76, .90), G((-2, .10), (2, .10), (2, 3), (-2, 3)))
        m = p.sub(cap, clear)
        if cut in ('long', 'bob', 'pony', 'bun'):
            fr = p.both(E(-.03 * t, -.18, .93, .92), p.sub(G((-1.2, -1.5), (1.2, -1.5), (1.2, .3), (-1.2, .3)), E(t * .25 + .06, .12, .74, .64)))
            m = p.u(m, fr)
        if cut == 'fringe':
            m = p.u(m, p.both(E(0, -.18, .93, .92), G((-1.2, -1.5), (1.2, -1.5), (1.0, -.22), (-1.0, -.30))))
        if cut == 'spiky':
            m = p.u(m, *[G((q - .16, -.7), (q + .16, -.7), (q + .1 * t, -1.28)) for q in (-.55, -.28, 0, .28, .55)])
        if not hat or hat in ('cap', 'back', 'straw', 'brim', 'visor'):
            p.paint(m, hc, lw=lw, d=max(.6, R * .1))
    elif cut != 'bald' and hat == 'bandana':
        p.paint(p.sub(E(0, -.05, .90, .80), p.u(E(t * .2, .25, .76, .68), G((-2, .2), (2, .2), (2, 3), (-2, 3)))), hc, lw=lw)
    # specs
    if specs:
        lens = {'shades': '#201828', 'mirror': '#38b0c8', 'fire': '#e06030', 'pink': '#c050a0', 'clear': None, 'green': '#48c060'}[specs]
        for s in (-1, 1):
            k = 1 - .25 * max(0, s * t)
            cx = ex + s * .37 * k
            if abs(cx) > .92:
                continue
            if lens:
                m = p.u(E(cx, ey + .03, .27 * k, .20), E(cx, ey - .02, .25 * k, .16))
                p.paint(m, lens, lw=lw * .7, d=max(.5, R * .07), hi=light(lens, .55), sh=False)
            else:
                m = p.sub(E(cx, ey + .02, .29 * k, .26), E(cx, ey + .02, .21 * k, .18))
                p.fill(m, '#403040')
        p.fill(C([(ex - .12, ey - .03), (ex + .12, ey - .03)], .08), '#302430')
        s = -1 if t > 0 else 1
        p.fill(C([(ex + s * .60, ey - .02), (s * .84 - t * .2, ey + .02)], .07), '#302430')
    # the shade a hat throws on the brow
    if hat in ('cap', 'visor', 'brim', 'straw', 'toque', 'pom', 'bandana') and R > 7:
        p.fill(p.both(fm, p.sub(G((-2, -.6), (2, -.6), (2, -.25), (-2, -.25)), E(ex, ey, .0, .0))), shade(sk, .22, (150, 50, 50)))
    # hats
    if hat in ('cap', 'back', 'visor'):
        dome = p.sub(E(-.02 * t, -.28, .95, .92), G((-2, -.30), (2, -.30), (2, 3), (-2, 3)))
        hb = rgb(hatb) if hatb else hatc
        if hat == 'back':
            p.paint(dome, hatc, lw=lw)
            p.paint(p.u(C([(-.86, -.34), (0, -.42), (.86, -.34)], .16)), shade(hatc, .2), lw=lw * .6, d=.5)
            p.fill(p.both(E(t * .1, -.36, .26, .20), dome), sk)
            s = -1 if t >= 0 else 1
            p.paint(G((s * .72, -.55), (s * 1.42, -.32), (s * 1.38, -.12), (s * .78, -.28)), shade(hatc, .1), lw=lw)
        else:
            p.paint(dome, hatc, lw=lw)
            if hatb:
                p.fill(p.both(E(t * .42, -.68, .30, .27), dome), hatb)
            p.fill(E(-.02 * t, -1.19, .09, .06), shade(hatc, .3))
            if abs(t) < .28:
                p.paint(p.sub(E(t * .4, -.26, .74, .24), E(t * .4, -.05, .72, .16)), shade(hatc, .18), lw=lw)
            else:
                s = 1 if t > 0 else -1
                p.paint(G((s * .05, -.44), (s * .75, -.52), (s * 1.62, -.26), (s * 1.58, -.12), (s * .85, -.20), (s * .15, -.20)), shade(hatc, .18), lw=lw)
    elif hat == 'toque':
        m = p.sub(E(-.03 * t, -.36, .92, 1.0), G((-2, -.42), (2, -.42), (2, 3), (-2, 3)))
        p.paint(m, hatc, lw=lw, pat=p.stripes(hatb, R * .55, tilt) if hatb else None)
        p.paint(C([(-.86, -.40), (0, -.46), (.86, -.40)], .30), light(hatc, .15), lw=lw)
    elif hat == 'pom':
        m = p.sub(E(-.03 * t, -.36, .92, 1.0), G((-2, -.42), (2, -.42), (2, 3), (-2, 3)))
        p.paint(E(0, -1.44, .30, .28), hatb or '#f8f8f8', lw=lw)
        p.paint(m, hatc, lw=lw)
        p.paint(C([(-.86, -.40), (0, -.46), (.86, -.40)], .30), light(hatc, .2), lw=lw)
    elif hat in ('straw', 'brim'):
        band = hatb or '#403040'
        p.paint(p.sub(E(-.02, -.62, .74, .78), G((-2, -.55), (2, -.55), (2, 3), (-2, 3))), hatc, lw=lw)
        p.fill(p.both(E(-.02, -.62, .74, .78), G((-1, -.80), (1, -.80), (1, -.50), (-1, -.50))), band)
        p.paint(E(0, -.44, 1.55 if hat == 'straw' else 1.38, .27), hatc, lw=lw, d=max(.6, R * .1))
        p.fill(p.both(E(-.02, -.60, .74, .4), G((-1, -.74), (1, -.74), (1, -.52), (-1, -.52))), band)
    elif hat == 'hood':
        m = p.sub(p.u(E(-.06 * t, -.10, 1.12, 1.18), E(0, .62, 1.0, .7)), E(t * .20, .12, .78, .82))
        p.paint(m, hatc, lw=lw)
    elif hat == 'bandana':
        m = p.sub(E(0, -.24, .93, .94), G((-2, -.30), (2, -.30), (2, 3), (-2, 3)))
        p.paint(m, hatc, lw=lw)
        s = -1 if t >= 0 else 1
        p.paint(G((s * .85, -.42), (s * 1.35, -.5), (s * 1.3, -.1)), hatc, lw=lw)


def person(p, J, H, top='#4870b0', sleeve='long', pants='#404870', shoes='#38303c', skin='fair', pat=None, legs='long', back=(),
           over=None, w=1.0, inner=None, zip=None, hands=True, items=(), collar=None, sock=None, skirt=None, nolegs=False, bare=False, noarms=False, under=(), after=None):
    """J: joints in pixels: neck, sL sR (shoulders), eL eR, hL hR (hands), pL pR (hips), kL kR, fL fR (ankles), and
    dL dR toe directions (-1..1). L/R are screen left/right. H: head() keywords incl. x, y, R. back: limbs drawn
    behind the torso ('aL','aR','lL','lR'); over: callable drawn after the torso, before the front arms."""
    R = H['R']
    n = J['neck']
    sk = rgb(SKIN.get(skin, skin))
    H = dict(H, skin=H.get('skin', skin))
    lw = min(1.0, max(.7, R * .065))
    aw, wr = R * .62 * w, R * .46
    tw, cw = R * .92 * w, R * .62

    def arm(s):
        a, b, c = J['s' + s], J['e' + s], J['h' + s]
        l = math.hypot(c[0] - b[0], c[1] - b[1]) or 1
        ux, uy = (c[0] - b[0]) / l, (c[1] - b[1]) / l
        def spread():
            fs = []
            for q in (-.95, -.42, .08, .55):
                k = math.atan2(uy, ux) + q
                l_ = R * (.62 if abs(q) < .5 else .54)
                fs.append(p.m_limb([c, (c[0] + ux * R * .08 + math.cos(k) * l_, c[1] + uy * R * .08 + math.sin(k) * l_)], max(1.7, R * .17)))
            p.paint(p.u(p.m_ell(c[0] + ux * R * .08, c[1] + uy * R * .08, R * .30, R * .30), *fs), sk, lw=lw, d=.6, hi=False)
        fist = lambda: hands and (spread() if p.open and R > 9 and uy < -.35 else p.paint(p.u(p.m_ell(c[0] + ux * R * .10, c[1] + uy * R * .10, R * .31, R * .31), p.m_limb([c, (c[0] + ux * R * .16 - uy * R * .30, c[1] + uy * R * .16 - abs(ux) * R * .30)], R * .17)), sk, lw=lw, d=.7))
        if not (bare or sleeve in ('none', 'short')):
            fist()
        if bare or sleeve == 'none':
            p.limb([a, b, c], [aw * .92, wr * 1.1, wr * .85], sk, lw=lw)
        elif sleeve == 'short':
            m = ((a[0] * .35 + b[0] * .65), (a[1] * .35 + b[1] * .65))
            p.limb([a, b, c], [aw * .74, wr * 1.0, wr * .8], sk, lw=lw)
            p.limb([a, m], [aw * 1.0, aw * 1.02], top, lw=lw, pat=pat)
        else:
            q = (c[0] * .82 + b[0] * .18, c[1] * .82 + b[1] * .18)
            p.limb([a, b, q], [aw * 1.0, aw * .92, wr * 1.15], top, lw=lw, pat=pat)
        if bare or sleeve in ('none', 'short'):
            fist()
            m = p.m_limb([((b[0] + c[0]) / 2, (b[1] + c[1]) / 2), (c[0] - ux * R * .06, c[1] - uy * R * .06)], wr * .72)
            p.fill(m, sk)

    def join(s):
        a, b = J['s' + s], J['e' + s]
        o = (n[0] - a[0], n[1] + R * .5 - a[1])
        q = math.hypot(*o) or 1
        c = (a[0] + o[0] / q * aw * .28, a[1] + o[1] / q * aw * .28)
        l = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
        e2 = (a[0] + (b[0] - a[0]) / l * aw * .5 + o[0] / q * aw * .25, a[1] + (b[1] - a[1]) / l * aw * .5 + o[1] / q * aw * .25)
        m = p.m_limb([c, a, e2] if (b[0] - a[0]) * o[0] < 0 or 1 else [c, a], [aw * .92, aw * .80, aw * .30])
        p.paint(m, sk if bare else top, line=False, sh=False, hi=False, pat=None if bare else pat)

    def leg(s):
        a, b, c = J['p' + s], J['k' + s], J['f' + s]
        d = J.get('d' + s, 0)
        sh = p.u(p.m_limb([(c[0] - d * R * .06, c[1] + R * .12), (c[0] + d * R * .52, c[1] + R * .20)], [R * .46, R * .38]))
        if abs(d) < .3:
            sh = p.m_ell(c[0] + d * R * .2, c[1] + R * .16, R * .34, R * .30)
        p.paint(sh, shoes, lw=lw, d=.8)
        if legs == 'short':
            p.limb([b, c], [cw * .82, cw * .62], sk, lw=lw)
            if sock:
                p.limb([(b[0] * .3 + c[0] * .7, b[1] * .3 + c[1] * .7), c], [cw * .74, cw * .7], sock, lw=lw * .6, d=.5)
            m = (a[0] * -.05 + b[0] * 1.05, a[1] * -.05 + b[1] * 1.05)
            p.limb([a, m], [tw, tw * .92], pants, lw=lw)
        else:
            p.limb([a, b, c], [tw, tw * .82, cw * .84], pants, lw=lw, pat=J.get('legpat'))
    hd = {k: v for k, v in H.items() if k not in ('x', 'y', 'R', 'late')}
    head(p, H['x'], H['y'], R, back_only=True, **hd)
    for q in back:
        if q[0] == 'l' or not noarms:
            (arm if q[0] == 'a' else leg)(q[1])
    if not nolegs:
        for s in 'LR':
            if 'l' + s not in back:
                leg(s)
    sL, sR, pL, pR, n = J['sL'], J['sR'], J['pL'], J['pR'], J['neck']
    # neck
    p.limb([(n[0], n[1] + R * .2), (H['x'], H['y'] + R * .5)], R * .56, shade(sk, .16, (150, 50, 40)), lw=lw * .8, sh=False, hi=False)
    e = R * .30 * w
    body = p.u(p.m_poly((sL[0] - e * .2, sL[1] - e * .8), (n[0] - R * .3, n[1] - R * .05), (n[0] + R * .3, n[1] - R * .05), (sR[0] + e * .2, sR[1] - e * .8),
                        (sR[0] + e * .9, sR[1] + e), (pR[0] + tw * .46, pR[1]), (pR[0] + tw * .30, pR[1] + tw * .3), (pL[0] - tw * .30, pL[1] + tw * .3), (pL[0] - tw * .46, pL[1]), (sL[0] - e * .9, sL[1] + e)),
               p.m_limb([sL, sR], R * .52 * w))
    if skirt:
        col, x0, x1, y = skirt
        p.poly([(pL[0] - tw * .5, pL[1] - 1), (pR[0] + tw * .5, pR[1] - 1), (x1, y), ((x0 + x1) / 2, y + 1.5), (x0, y)], col, lw=lw)
    p.paint(body, sk if bare else top, lw=lw, pat=None if bare else pat, d=max(1, R * .2))
    if inner and not bare:
        p.fill(p.both(body, p.m_poly((n[0] - R * .34, n[1] - R * .2), (n[0] + R * .34, n[1] - R * .2), (n[0] + R * .16, (pL[1] + pR[1]) / 2 + R), (n[0] - R * .16, (pL[1] + pR[1]) / 2 + R))), inner)
    if zip:
        p.line([(n[0], n[1] + R * .1), ((pL[0] + pR[0]) / 2, (pL[1] + pR[1]) / 2 + R * .2)], .8, zip)
    if not bare and not collar and not inner:
        p.fill(p.both(body, p.m_ell(n[0], n[1] - R * .08, R * .34, R * .26)), shade(sk, .16, (150, 50, 40)))
    if collar:
        for s in (-1, 1):
            p.poly([(n[0], n[1] + R * .18), (n[0] + s * R * .42, n[1] - R * .16), (n[0] + s * R * .5, n[1] + R * .16), (n[0] + s * R * .22, n[1] + R * .42)], collar, lw=lw * .7, d=.6)
    for s in under:                 # arms that go behind whatever `over` draws
        arm(s)
        join(s)
    if over:
        over()
    late = [s for s in 'LR' if 'a' + s not in back and s not in under]
    if not H.get('late'):
        head(p, H['x'], H['y'], R, back_only=False, **hd)
    for s in late:
        arm(s)
        join(s)
    if after:
        after()
    if H.get('late'):
        head(p, H['x'], H['y'], R, back_only=False, **hd)


def stand(x, y, h, lean=0, spread=.10, arms=((-.12, .30), (.12, .30)), hands=((-.14, .47), (.14, .47)), w=.115, hx=0, d=(-.6, .6), hy=0):
    """joints for a standing person: feet at (x, y), body h tall to the crown; arms/hands offsets from the neck in h units.
    returns (J, head dict)."""
    R = h * .135
    n = (x + lean * h * .5, y - h * .70)
    pel = (x + lean * h * .12, y - h * .40)
    f = lambda o: (n[0] + o[0] * h, n[1] + o[1] * h)
    J = dict(neck=n, sL=(n[0] - w * h, n[1] + h * .045), sR=(n[0] + w * h, n[1] + h * .045), eL=f(arms[0]), eR=f(arms[1]), hL=f(hands[0]), hR=f(hands[1]),
             pL=(pel[0] - h * .055, pel[1]), pR=(pel[0] + h * .055, pel[1]),
             kL=(x - spread * h * .75, y - h * .21), kR=(x + spread * h * .75, y - h * .21),
             fL=(x - spread * h, y - R * .35), fR=(x + spread * h, y - R * .35), dL=d[0], dR=d[1])
    H = dict(x=n[0] + lean * h * .12 + hx * h, y=n[1] - R * 1.02 + hy * h, R=R)
    return J, H


def crop_view(p, box, scale=4):
    im = p.done().crop(box)
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)


# ======================================================================
# dogs
def dog(p, x, y, s, d=1, coat='#c89058', saddle=None, belly=None, mask=None, legs=None, collar='#d03030', tail=0.0, ear='flop', run=None, face='pant',
        headup=0.0, turn=None, white=None, small=False):
    """side-on dog standing with its feet on y; s = height at the shoulder; d faces 1 right, -1 left.
    tail swings with -1..1; run = phase 0..1 of a gallop"""
    X = lambda a: x + d * a * s
    Y = lambda b: y - b * s
    belly = belly or light(coat, .35)
    legs = legs or belly
    lw = min(1.0, max(.7, s * .025))
    far = shade(legs, .3)
    if run is None:
        fl = [((-.52, .5), (-.60, .26), (-.52, .02)), ((-.36, .5), (-.40, .26), (-.34, .02)), ((.38, .5), (.36, .26), (.38, .02)), ((.52, .5), (.54, .26), (.55, .02))]
    else:
        q = math.sin(2 * math.pi * run)
        c = math.cos(2 * math.pi * run)
        fl = [((-.50, .52), (-.62 - .22 * q, .30), (-.60 - .48 * q, .10 + .12 * max(0, c))), ((-.40, .52), (-.44 - .26 * q, .28), (-.40 - .52 * q, .06 + .1 * max(0, c))),
              ((.42, .52), (.48 + .26 * q, .32), (.46 + .52 * q, .12 + .12 * max(0, -c))), ((.50, .52), (.60 + .24 * q, .30), (.62 + .46 * q, .08 + .1 * max(0, -c)))]
    for i in (0, 2):
        p.limb([(X(a), Y(b)) for a, b in fl[i]], [s * .24, s * .13, s * .10], far, lw=lw)
    # tail
    tx = tail
    p.curve([(X(-.62), Y(.80)), (X(-.88), Y(1.0 + .1 * tx)), (X(-1.0 + .16 * tx), Y(1.32 + .08 * tx))], [s * .16, s * .19, s * .08], saddle or coat, lw=lw)
    if white:
        p.fill(p.m_ell(X(-1.0 + .16 * tx), Y(1.32 + .08 * tx), s * .06, s * .07), white)
    body = p.u(p.m_ell(X(-.36), Y(.68), s * .33, s * .26), p.m_ell(X(.30), Y(.70), s * .34, s * .30), p.m_limb([(X(-.36), Y(.72)), (X(.30), Y(.74))], s * .42))
    p.paint(body, coat, lw=lw, d=s * .10)
    if belly:
        p.fill(p.both(body, p.m_ell(X(.44), Y(.52), s * .26, s * .20)), belly)
    if saddle:
        p.fill(p.both(body, p.u(p.m_ell(X(-.14), Y(.94), s * .50, s * .25), p.m_ell(X(-.42), Y(.80), s * .24, s * .20))), saddle)
        p.fill(p.both(body, p.m_ell(X(-.14), Y(.98), s * .40, s * .10)), light(saddle, .22))
    for i in (1, 3):
        m = p.m_limb([(X(a), Y(b)) for a, b in fl[i]], [s * .28, s * .14, s * .11])
        p.paint(m, legs, lw=lw)
        if saddle and i == 1:
            p.fill(p.both(m, p.m_ell(X(-.40), Y(.66), s * .2, s * .14)), coat)
        a, b = fl[i][2]
        p.ell(X(a + .05), Y(b + .01), s * .10, s * .055, white or legs, lw=lw, d=.6)
    p.fill(p.both(body, p.m_ell(X(.52), Y(.60), s * .10, s * .10)), coat if saddle else legs)
    # neck and head
    hx, hy = .74, 1.20 + headup * .2
    p.paint(p.m_limb([(X(.40), Y(.82)), (X(hx - .06), Y(hy - .05))], [s * .40, s * .30]), saddle or coat, lw=lw)
    p.limb([(X(.46), Y(1.02 + headup * .08)), (X(.76), Y(.90 + headup * .1))], s * .07, collar, lw=lw * .8, d=.5)
    turn = d * .55 if turn is None else turn
    doghead(p, X(hx), Y(hy), s * .27, turn, coat=coat, mask=mask, muzzle=belly, ear=ear, earc=saddle, face=face, tilt=-d * headup * 14, lw=lw)


def doghead(p, x, y, R, turn=0.0, coat='#c89058', mask=None, muzzle='#e8c898', ear='flop', earc=None, face='pant', tilt=0, lw=.9, brows=None, look=0,
            blink=0.0, twitch=0.0, big=False, nose='#201820'):
    a = math.radians(tilt)
    ca, sa = math.cos(a), math.sin(a)
    P = lambda u, v: (x + (u * ca - v * sa) * R, y + (u * sa + v * ca) * R)
    E = lambda u, v, ru, rv, r=0: p.m_ell(*P(u, v), ru * R, rv * R, tilt + r)
    G = lambda *q: p.m_poly(*[P(*k) for k in q])
    C = lambda q, w: p.m_spline([P(*k) for k in q], [v * R for v in w] if isinstance(w, (list, tuple)) else w * R)
    earc = earc or shade(coat, .3)
    t = turn
    top = mask or coat
    for s in (-1, 1):
        k = 1 - .3 * max(0, s * t)
        o = -t * .18
        if ear == 'flop':
            p.paint(C([(s * .58 * k + o, -.66), (s * .98 * k + o, -.55 - twitch * .2), (s * 1.10 * k + o, .10 - twitch * .3)], [.40, .52, .18]), earc, lw=lw)
        elif ear == 'up':
            m = G((s * .28 * k + o, -.72), (s * (.98 + .10 * twitch) * k + o, -1.62 + abs(twitch) * .12), (s * 1.0 * k + o, -.30))
            p.paint(m, earc, lw=lw)
            p.fill(G((s * .46 * k + o, -.78), (s * (.90 + .10 * twitch) * k + o, -1.36), (s * .84 * k + o, -.52)), '#c08078' if big else mix(earc, '#d09080', .5))
        elif ear == 'side':
            p.paint(G((s * .50 * k + o, -.78), (s * 1.75 * k + o, -.92 - twitch * .25), (s * .90 * k + o, -.06)), earc, lw=lw)
            p.fill(G((s * .72 * k + o, -.70), (s * 1.50 * k + o, -.82 - twitch * .25), (s * .94 * k + o, -.26)), mix(earc, '#d09080', .5))
    skull = p.u(E(0, -.12, .90, .84), E(t * .30, .32, .62, .56))
    p.paint(skull, top, lw=lw, d=R * .14)
    # cheeks / muzzle
    p.fill(p.both(skull, p.u(E(t * .38 - .36, .30, .40, .36), E(t * .38 + .36, .30, .40, .36))), muzzle if not mask else coat)
    mz = E(t * .52, .42, .44, .40)
    p.paint(mz, muzzle, lw=lw * .6, d=R * .1, ink=shade(muzzle, .45))
    if brows:
        for s in (-1, 1):
            p.fill(E(t * .30 + s * .36, -.36, .13, .09), brows)
    for s in (-1, 1):
        k = 1 - .25 * max(0, s * t)
        cx = t * .32 + s * .40 * k
        if blink > .5 or face == 'sleep':
            p.fill(C([(cx - .15, -.06), (cx, .02), (cx + .15, -.06)], .08), INK)
        elif R < 9:
            p.fill(E(cx, -.06, max(.12, .8 / R), max(.14, 1.0 / R)), INK)
        else:
            p.fill(E(cx, -.06, .17, .17), INK)
            p.fill(E(cx, -.05, .12, .13), '#6a4020')
            p.fill(E(cx + look * .04, -.05, .085, .10), INK)
            p.fill(E(cx - .05, -.11, .045, .045), '#ffffff')
    nx = t * .62
    if face == 'pant':
        p.paint(p.u(G((nx - .20, .56), (nx + .20, .56), (nx + .10, .84), (nx - .10, .84))), '#5a1820', lw=lw * .6, sh=False, hi=False)
        p.paint(C([(nx, .66), (nx + .02, .98)], [.20, .20]), '#f07880', lw=lw * .6, d=.6)
    elif face == 'chomp':
        p.paint(E(nx, .72, .34, .34), '#5a1820', lw=lw, sh=False, hi=False)
        for s in (-1, 1):
            p.fill(G((nx + s * .26, .50), (nx + s * .12, .50), (nx + s * .19, .70)), '#ffffff')
        p.fill(E(nx, .90, .22, .12), '#f07880')
    else:
        p.fill(C([(nx - .26, .56), (nx - .10, .68), (nx, .58), (nx + .10, .68), (nx + .26, .56)], .06), INK)
    p.paint(p.u(E(nx, .22, .19, .14)), nose, lw=lw * .5, sh=False, hi=False)
    p.fill(E(nx - .06, .17, .06, .035), '#a8a0b8')


SHEP = dict(coat='#d09a5c', saddle='#4a3a38', belly='#ecc890', white='#f4e8d0')
PENNY = dict(coat='#c87838', saddle='#2c2430', belly='#c87838', mask='#2c2430', legs='#c87838', ear='up')
CREAM = dict(coat='#f0dcb4', belly='#fff4dc', saddle=None, legs='#f4e4c0')
GREY = dict(coat='#a08c84', belly='#b8a498', saddle=None, legs='#a08c84')
