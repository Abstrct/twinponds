"""Rotoscoping kit. A real moment is traced from its photo: painterly planes
(an edge-keeping Kuwahara brush), our own light and colours, then an ink line
where forms meet. What comes out is paint, one deliberate colour per pixel;
the pictures then get their skies, fires, water and faces drawn by hand."""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
MEM = os.path.join(HERE, '..', '..', 'Memories')
K = 4


def photo(name):
    f = os.path.join(MEM, name)
    if f.lower().endswith('.heic'):           # (macOS turns those into something Pillow reads)
        import subprocess
        d = os.path.join(HERE, '..', '..', 'build', 'heic')
        os.makedirs(d, exist_ok=True)
        g = os.path.join(d, name[:-5] + '.png')
        if not os.path.exists(g):
            subprocess.run(['sips', '-s', 'format', 'png', f, '--out', g], check=True, capture_output=True)
        f = g
    return ImageOps.exif_transpose(Image.open(f)).convert('RGB')


def load(name, box=None, size=(240, 168), k=K):
    """box = (x0, y0, width) in 0..1 of the photo's width; height follows"""
    im = photo(name)
    W, H = im.size
    x0, y0, w = box or (0, 0, 1)
    b = (x0 * W, y0 * W, (x0 + w) * W, y0 * W + w * W * size[1] / size[0])
    return im.crop([int(v) for v in b]).resize((size[0] * k, size[1] * k), Image.LANCZOS)


def _fft(a, k):
    s = (a.shape[0] + k.shape[0] - 1, a.shape[1] + k.shape[1] - 1)
    r = np.fft.irfft2(np.fft.rfft2(a, s) * np.fft.rfft2(k, s), s)
    o = (k.shape[0] // 2, k.shape[1] // 2)
    return r[o[0]:o[0] + a.shape[0], o[1]:o[1] + a.shape[1]]


def kuwahara(a, r, q=8, n=8):
    """generalised Kuwahara: eight soft sectors, the calmest ones win"""
    pad = r * 2
    a = np.pad(a, ((pad, pad), (pad, pad), (0, 0)), 'reflect')
    y, x = np.mgrid[-r:r + 1, -r:r + 1].astype(float)
    g = np.exp(-(x * x + y * y) / (2 * (r * .5) ** 2)) * (x * x + y * y <= r * r + 1)
    th = np.arctan2(y, x)
    num = 0
    den = 0
    for i in range(n):
        d = (th - i * 2 * np.pi / n + np.pi) % (2 * np.pi) - np.pi
        w = g * np.clip(1 - np.abs(d) / (np.pi / n * 1.5), 0, 1)
        w[r, r] = g[r, r] / n
        w /= w.sum()
        m = np.stack([_fft(a[..., c], w) for c in range(3)], -1)
        v = np.stack([_fft(a[..., c] ** 2, w) for c in range(3)], -1) - m * m
        s = np.sqrt(np.clip(v.sum(-1), 0, None))
        k = 1 / (1 + (255 * s / 9) ** q)
        num = num + m * k[..., None]
        den = den + k
    return (num / den[..., None])[pad:-pad, pad:-pad].clip(0, 1)


# --- colour, in OKLab
_M1 = np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566], [.0883024619, .2817188376, .6299787005]])
_M2 = np.array([[.2104542553, .7936177850, -.0040720468], [1.9779984951, -2.4285922050, .4505937099], [.0259040371, .7827717662, -.8086757660]])


def lab(a):
    l = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
    return np.cbrt(l @ _M1.T) @ _M2.T


def unlab(o):
    l = ((o @ np.linalg.inv(_M2).T) ** 3 @ np.linalg.inv(_M1).T).clip(0, 1)
    return np.where(l <= .0031308, l * 12.92, 1.055 * l ** (1 / 2.4) - .055).clip(0, 1)


def hexlab(h):
    return lab(np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]))


def grade(a, lo=.01, hi=.985, gamma=1.0, contrast=1.14, sat=1.32, shadow='#241c44', light='#fff0c8', tint=.12, warm=0.0, exposure=0.0, skinmax=.112):
    """our light instead of the camera's: full range, richer colour, violet
    shadows, warm lights"""
    o = lab(a)
    L = o[..., 0]
    p0, p1 = np.quantile(L, [lo, hi])
    L = ((L - p0) / (p1 - p0) + exposure).clip(0, 1) ** gamma
    o = o + np.array([0, .25, 1]) * warm
    L = (.5 + (L - .5) * contrast + .06 * np.sin((L - .5) * 2 * np.pi) * -1).clip(0, 1)
    c = o[..., 1:] * sat
    ch = np.hypot(c[..., 0], c[..., 1])
    face = ((c[..., 0] - .02) / .02).clip(0, 1) * ((c[..., 1] - .015) / .02).clip(0, 1) * (c[..., 0] < c[..., 1] * 2.6) * ((.185 - ch) / .03).clip(0, 1)
    c = c * (1 - face * (1 - np.minimum(1, skinmax / np.maximum(ch, 1e-6))) * .8)[..., None]      # sunburn, not ketchup
    c[..., 0] -= face * np.maximum(0, c[..., 0] - .062) * .5
    s, h = hexlab(shadow), hexlab(light)
    skin = ((o[..., 1] - .012) / .02).clip(0, 1) * ((o[..., 2] - .01) / .02).clip(0, 1)      # faces stay warm in the shade
    tint = (tint * (1 - .8 * skin))[..., None]
    ws, wh = ((.45 - L) / .45).clip(0, 1)[..., None] * tint * 1.6, ((L - .62) / .38).clip(0, 1)[..., None] * tint
    c = c * (1 - ws) + s[1:] * ws * 1.6
    c = c * (1 - wh) + h[1:] * wh
    return unlab(np.concatenate([(.13 + L * .85)[..., None], c], -1))


def shrink(a, k=K):
    """one pixel per k x k cell: the colour the cell is mostly made of, so
    edges stay hard and nothing goes to grey in between"""
    h, w = a.shape[0] // k, a.shape[1] // k
    c = a[:h * k, :w * k].reshape(h, k, w, k, 3).swapaxes(1, 2).reshape(h, w, k * k, 3)
    d = ((c[:, :, :, None] - c[:, :, None]) ** 2).sum(-1) ** .5
    i = d.sum(-1).argmin(-1)
    return np.take_along_axis(c, i[..., None, None], 2)[:, :, 0]


def _roll(a, dy, dx):
    """neighbour lookup that repeats the edge instead of wrapping round"""
    h, w = a.shape[:2]
    return a[np.clip(np.arange(h) - dy, 0, h - 1)][:, np.clip(np.arange(w) - dx, 0, w - 1)]


def ink(a, thr=.13, amt=.55, col='#1c1434', where=None):
    """a dark line on the dark side of every strong edge"""
    o = lab(a) * np.array([1, 1.6, 1.6])
    L = o[..., 0]
    best = np.zeros(L.shape)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        n = _roll(o, dy, dx)
        d = np.sqrt(((o - n) ** 2).sum(-1)) * (L <= n[..., 0])
        best = np.maximum(best, d)
    w = ((best - thr) / thr).clip(0, 1) * amt
    if where is not None:
        w = w * where
    w = w[..., None]
    k = lab(a)
    return unlab(k * (1 - w) + (hexlab(col) * .55 + k * .3) * w)


def palette(a, n, seed=1, it=14):
    """n colours, popular ones first but accents survive"""
    o = lab(a).reshape(-1, 3) * np.array([1, 1.5, 1.5])
    q, cnt = np.unique(np.round(o * 48), axis=0, return_counts=True)
    q, w = q / 48, cnt ** .5
    c = [q[cnt.argmax()]]
    d = ((q - c[0]) ** 2).sum(1)
    while len(c) < min(n, len(q)):
        c.append(q[(d * w).argmax()])
        d = np.minimum(d, ((q - c[-1]) ** 2).sum(1))
    c = np.array(c)
    for _ in range(it):
        l = ((q[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        for j in range(len(c)):
            m = l == j
            if m.any():
                c[j] = (q[m] * w[m, None]).sum(0) / w[m].sum()
    return c


def snap(a, c):
    o = lab(a) * np.array([1, 1.5, 1.5])
    l = np.concatenate([((r[:, None] - c[None]) ** 2).sum(-1).argmin(-1)[None] for r in o])
    return l


def clean(l, it=2):
    """orphan pixels join their neighbours: clusters, not noise"""
    for _ in range(it):
        n = np.stack([_roll(l, *s) for s in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1))])
        same = (n[:4] == l).sum(0)
        srt = np.sort(n, 0)
        best, bc = srt[0], np.ones(l.shape, int)
        run = np.ones(l.shape, int)
        for i in range(1, 8):
            run = np.where(srt[i] == srt[i - 1], run + 1, 1)
            best = np.where(run > bc, srt[i], best)
            bc = np.maximum(bc, run)
        l = np.where((same == 0) & (bc >= 3), best, l)
    return l


def soft(w, h, shapes, feather=3.0, k=1):
    """mask (0..1) from polygons / ellipses given in picture pixels.
    shapes: [(x, y), ...] polygon, or (cx, cy, rx, ry) ellipse"""
    m = Image.new('L', (w * 4, h * 4))
    d = ImageDraw.Draw(m)
    for s in shapes:
        if isinstance(s[0], (tuple, list)):
            d.polygon([(x * 4, y * 4) for x, y in s], fill=255)
        else:
            x, y, rx, ry = s
            d.ellipse([(x - rx) * 4, (y - ry) * 4, (x + rx) * 4, (y + ry) * 4], fill=255)
    if feather:
        m = m.filter(ImageFilter.GaussianBlur(feather * 4))
    return np.asarray(m.resize((w * k, h * k), Image.BOX), float) / 255


def ramp(v, cols):
    """v in 0..1 -> hex colour stops, mixed in OKLab"""
    c = np.array([hexlab(q) for q in cols])
    x = np.clip(v, 0, 1) * (len(cols) - 1)
    i = np.minimum(x.astype(int), len(cols) - 2)
    f = (x - i)[..., None]
    return unlab(c[i] * (1 - f) + c[i + 1] * f)


def paint(im, r=4, n=88, g=None, line=.13, amt=.55, sharp=.9, focus=None, back=None, before=None, after=None, cel=0, dodge=None, glaze=None, fine=0, post=None):
    """focus: shapes painted with a fine brush and more punch (faces, hands);
    back: shapes that fall back (broad brush, less contrast), or a mask;
    before(a) at 4x after grading; after(a) at 1x before the palette"""
    w, h = im.width // K, im.height // K
    src = np.asarray(im.filter(ImageFilter.GaussianBlur(.8)), float) / 255
    a = kuwahara(src, r)
    if back is not None:
        m = (soft(w, h, back, 3, K) if isinstance(back, list) else back)[..., None]
        a = a * (1 - m) + kuwahara(src, r * 2 + 1) * m
    if focus:
        m = soft(w, h, focus, 2, K)[..., None]
        a = a * (1 - m) + kuwahara(src, 2) * m
    if focus and fine:                                    # small faces: keep the photo's own drawing, and push its contrast
        b = np.asarray(im.filter(ImageFilter.GaussianBlur(9)), float) / 255
        d = np.asarray(im.filter(ImageFilter.GaussianBlur(1.4)), float) / 255
        f = lab(d)                                        # light only: more colour makes ketchup
        lb = lab(b)[..., 0]
        f[..., 0] = lb + (f[..., 0] - lb) * (1 + fine)
        f = unlab(f)
        a = a * (1 - m) + f * m
    if sharp:
        s = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6)), float) / 255
        k = sharp * .5
        if focus:
            k = k + m * .35
        a = (a + (a - s) * k).clip(0, 1)
    a = grade(a, **(g or {}))
    for shapes, k in dodge or []:                         # lift (or sink) the light in a face
        m = soft(w, h, shapes, 2.5, K)
        o = lab(a)
        L = o[..., 0]
        o[..., 0] = L * (1 - m) + (L + (L - (L * m).sum() / m.sum()) * .35 + k).clip(.05, 1) * m
        a = unlab(o)
    for shapes, (dl, da, db) in glaze or []:              # a thin wash of colour over one thing
        o = lab(a)
        skin = ((o[..., 1:2] - .004) / .012).clip(0, 1)
        a = unlab(o + soft(w, h, shapes, 1.5, K)[..., None] * skin * np.array([dl, da, db]) * (o[..., 0:1] * 1.4).clip(0, 1))
    if before:
        a = before(a)
    if fine and focus:                                    # an eye is one pixel here: average, don't vote it away
        h1, w1 = a.shape[0] // K, a.shape[1] // K
        avg = a[:h1 * K, :w1 * K].reshape(h1, K, w1, K, 3).mean((1, 3))
        f1 = soft(w, h, focus, 1)
        a = shrink(a)
        a = a * (1 - f1[..., None]) + avg * f1[..., None]
    else:
        a = shrink(a)
    if cel:                                               # flat planes: light in steps, colour in patches
        o = lab(a)
        fm = soft(w, h, focus, 1.5) if focus else 0
        st = cel * (1 - .55 * fm)
        L = o[..., 0]
        q = np.round(L / st) * st
        c = np.asarray(Image.fromarray((unlab(o) * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5)), float) / 255
        c = lab(c)[..., 1:]
        f = np.broadcast_to(np.asarray(1 - .8 * fm), L.shape)[..., None]
        ab = o[..., 1:]
        far = np.hypot(*(ab - c).transpose(2, 0, 1))[..., None] > .05
        ab = np.where(far, ab, ab * (1 - f * .7) + c * f * .7)
        a = unlab(np.concatenate([q[..., None], ab], -1))
    a = ink(a, line, amt)
    if after:
        a = after(a)
    if fine and focus:                                    # and faces get colours of their own
        c = np.concatenate([palette(a, n - 22), palette(a[f1 > .6][None], 22)])
        l = snap(a, c)
        l = np.where(f1 > .5, l, clean(l))
    else:
        c = palette(a, n)
        l = clean(snap(a, c))
    o = unlab(c[l] / np.array([1, 1.5, 1.5]))
    return post(o) if post else o                         # last touches, nothing cleans them up


def show(a, k=4):
    im = Image.fromarray((a * 255).round().astype(np.uint8))
    return im.resize((im.width * k, im.height * k), 0)


# ---------------------------------------------------------------- light by hand
def noise(h, w, cy, cx, seed=1, period=None):
    """smooth value noise, cells cy x cx; repeats every `period` rows so it can
    scroll for ever"""
    R = np.random.default_rng(seed)
    ny, nx = (period or h) // cy + (0 if period else 2), w // cx + 2
    g = R.random((ny, nx))
    y, x = np.arange(h) / cy, np.arange(w) / cx
    iy, ix = y.astype(int), x.astype(int)
    fy, fx = (lambda t: t * t * (3 - 2 * t))(y - iy)[:, None], (lambda t: t * t * (3 - 2 * t))(x - ix)[None]
    G = lambda a, b: g[(iy + a) % ny][:, (ix + b) % nx]
    return (G(0, 0) * (1 - fx) + G(0, 1) * fx) * (1 - fy) + (G(1, 0) * (1 - fx) + G(1, 1) * fx) * fy


FLAME = ['#5c1410', '#b02812', '#e85010', '#f88c18', '#fcc838', '#fff0a0', '#fffdf0']


def blaze(shape, tongues, t, seed=3, steps=7, body=1.0):
    """flames as stacked planes of colour, looping over t 0..1.
    tongues: (x, base y, half width, height, phase) -> (level 0..1, mask)"""
    h, w = shape
    P = 48
    y, x = np.mgrid[0:h, 0:w].astype(float)
    big = np.concatenate([noise(P, w, 12, 9, seed, P)] * (h // P + 3))
    fin = np.concatenate([noise(P, w, 6, 5, seed + 9, P)] * (h // P + 3))
    o = int(round(t * P)) % P
    n = big[o:o + h] * .65 + fin[(2 * o) % P:(2 * o) % P + h] * .35
    heat = np.zeros((h, w))
    for cx, by, hw, ht, ph in tongues:
        k = ((by - y) / ht)
        sway = np.sin(2 * np.pi * (t + ph) + k * 4) * hw * .28 * k.clip(0, 1) + np.sin(2 * np.pi * (2 * t + ph * 3) + k * 9) * hw * .10 * k.clip(0, 1)
        prof = hw * (1 - k.clip(0, 1)) ** .75 * (.62 + .5 * np.sqrt(k.clip(0, 1)))
        v = 1 - np.abs(x - cx - sway) / np.maximum(prof, .3)
        v = v * (k > -.02) * (k < 1) * (1 - .45 * k.clip(0, 1))
        heat = np.maximum(heat, v)
    foot = np.zeros((h, w))                             # it starts red in the coals and only then burns white
    for cx, by, hw, ht, ph in tongues:
        foot = np.maximum(foot, ((by - y + 1) / min(16, ht * .3)).clip(0, 1) * (np.abs(x - cx) < hw * 1.4))
    heat = heat * (.42 + .58 * foot)
    v = heat * 1.15 * body + (n - .5) * .75 * (heat > 0) * (.4 + heat)
    q = np.floor(v.clip(0, .999) * steps) / (steps - 1)
    return q, v > .10
