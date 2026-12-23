"""Group of Seven on a Super Nintendo: photos of Twin Ponds become painted,
SNES-legal backdrops.

paint()      photo -> crop -> Kuwahara brushwork -> colour grade -> 256-wide RGB
fit_tiles()  any RGB(A) image -> per-tile palettes of 15 colours (k-means), so a
             whole photo fits Mode 1's eight 16-colour palettes
Used by the art_*.py scene builders and by art_gallery.py (the photo album)."""
import os
import numpy as np
from PIL import Image, ImageEnhance, ImageOps

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SRC = os.path.join(ROOT, 'art', 'src')


def _box(a, r):
    """Mean over the (r+1)x(r+1) window whose top-left is each pixel."""
    k = r + 1
    p = np.pad(a, ((1, k), (1, k)) + ((0, 0),) * (a.ndim - 2), mode='edge')
    p[0] = 0
    p[:, 0] = 0
    c = p.cumsum(0).cumsum(1)
    h, w = a.shape[:2]
    return (c[k:k + h, k:k + w] - c[:h, k:k + w] - c[k:k + h, :w] + c[:h, :w]) / (k * k)


def kuwahara(img, r=4):
    """Edge-keeping brush strokes: each pixel takes the mean of the flattest
    of its four corner windows."""
    a = np.asarray(img.convert('RGB'), dtype=np.float64)
    lum = a @ np.array([.3, .59, .11])
    h, w = lum.shape
    P = r
    ap = np.pad(a, ((P, P), (P, P), (0, 0)), mode='edge')
    lp = np.pad(lum, P, mode='edge')
    m = _box(ap, r)
    s = _box(lp * lp, r) - _box(lp, r) ** 2
    best = None
    out = None
    for dy, dx in ((0, 0), (0, P), (P, 0), (P, P)):
        ss = s[dy:dy + h, dx:dx + w]
        mm = m[dy:dy + h, dx:dx + w]
        if best is None:
            best, out = ss.copy(), mm.copy()
        else:
            t = ss < best
            best[t] = ss[t]
            out[t] = mm[t]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def grade(img, sat=1.35, con=1.1, bri=1.0, tint=None, gamma=1.0):
    img = ImageEnhance.Color(img).enhance(sat)
    img = ImageEnhance.Contrast(img).enhance(con)
    img = ImageEnhance.Brightness(img).enhance(bri)
    a = np.asarray(img, dtype=np.float64) / 255
    a = a ** gamma
    if tint is not None:
        a = a * np.array(tint)
    return Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))


def paint(name, crop, size, brush=3, work=2, **g):
    """art/src/NAME.png, crop box in 0..1 fractions, -> painted RGB of `size`.
    The strokes are laid at `work` x the final size, then scaled down."""
    im = Image.open(os.path.join(SRC, name + '.png')).convert('RGB')
    w, h = im.size
    im = im.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h)))
    im = im.resize((size[0] * work, size[1] * work), Image.LANCZOS)
    im = grade(im, **g)
    im = kuwahara(im, brush)
    return im.resize(size, Image.BOX)


def posterize(img, colours):
    """One flat palette for the whole picture (keeps tiles cheap and painterly)."""
    q = img.convert('RGB').quantize(colours, method=Image.Quantize.MEDIANCUT,
                                    kmeans=2, dither=Image.Dither.NONE)
    return q.convert('RGB')


BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + .5) / 16 - .5


def fit_error(img, ix, lab, palettes):
    """how far each 8x8 tile ended up from the drawing (rms, perceptual)"""
    A = np.asarray(img.convert('RGB'), float)
    P = np.array(palettes, float)
    d = (((P[lab.repeat(8, 0).repeat(8, 1), ix] - A) * np.array([.55, .8, .4])) ** 2).sum(-1)
    d = np.where(ix, d, 0)
    h, w = ix.shape
    return np.sqrt(d.reshape(h // 8, 8, w // 8, 8).mean((1, 3)))


def _try(job):
    img, npal, iters, seed, ncol, allow = job
    r = fit_tiles(img, npal, 0.0, iters, seed, ncol, True, start='random', allow=allow)
    return float((fit_error(img, *r) ** 3).mean()), seed, r


def best_fit(img, npal, tries=40, iters=30, ncol=15, allow=None):
    """fit_tiles(exact) from many random starts: keeps the fit whose WORST
    tiles are best, since one wrong-coloured tile reads as dirt. Repeatable.
    allow[tile row][palette]: where a palette may be used (palettes that share
    a hardware slot by an HDMA swap, see split_fit)."""
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor() as ex:
        return min(ex.map(_try, [(img, npal, iters, s, ncol, allow) for s in range(tries)]), key=lambda q: q[:2])[2]


def split_fit(img, npal, swaps, rows, tries=40, top=2):
    """More palettes than the hardware has: `swaps` of the npal slots change
    colours in a gap two tile rows tall. Tries every gap in `rows`; returns
    (ix, lab, palettes, gap): palettes npal.. are the lower ones for the LAST
    `swaps` slots, lab still says which of the npal + swaps a tile uses."""
    best = None
    th = img.height // 8
    for r in rows:
        allow = np.ones((th, npal + swaps), bool)
        allow[r:, npal - swaps:npal] = False            # upper ones stop above the gap
        allow[:top, npal - swaps:npal] = False          # (rewritten up there each frame)
        allow[:r + 2, npal:] = False                    # lower ones start under it
        f = best_fit(img, npal + swaps, tries, allow=allow)
        e = float((fit_error(img, *f) ** 3).mean())
        if best is None or e < best[0]:
            best = (e, f, r)
    print('split at row %d: %.1f' % (best[2], best[0]))
    return (*best[1], best[2])


def fit_tiles(img, npal, dither=0.0, iters=12, seed=7, ncol=15, exact=False, start=None, allow=None):
    """RGB image (multiples of 8) -> (indices [h,w] 1..15, tile palette ids
    [th,tw], palettes list of [(0,0,0)] + ncol snapped RGB). Alpha < 128 = index 0.
    Lossy: every 8x8 tile takes the palette that suits it best.
    exact: for drawn art (few, deliberate colours): small accents count nearly
    as much as big areas, and palettes only ever hold colours the art uses."""
    rgba = np.asarray(img.convert('RGBA'), dtype=np.float64)
    h, w = rgba.shape[:2]
    opaque = rgba[..., 3] >= 128
    a = rgba[..., :3]
    th, tw = h // 8, w // 8
    W = np.array([.55, .8, .4])                      # rough perceptual weights
    t = (a * W).reshape(th, 8, tw, 8, 3).swapaxes(1, 2).reshape(th * tw, 64, 3)
    op = opaque.reshape(th, 8, tw, 8).swapaxes(1, 2).reshape(th * tw, 64)
    rng = np.random.default_rng(seed)
    n = th * tw
    # start: cluster tiles by mean + spread
    feat = np.array([np.r_[t[i][op[i]].mean(0), t[i][op[i]].std(0)] if op[i].any() else np.zeros(6) for i in range(n)])
    live = np.array([op[i].any() for i in range(n)])
    idx = np.flatnonzero(live)
    cen = feat[idx[np.linspace(0, len(idx) - 1, npal).astype(int)]]
    if start == 'random':
        cen = [feat[rng.choice(idx)]]
        while len(cen) < npal:
            d = ((feat[idx][:, None] - np.array(cen)[None]) ** 2).sum(-1).min(1)
            cen.append(feat[rng.choice(idx, p=d / d.sum())])
        cen = np.array(cen)
    lab = np.zeros(n, int)
    for _ in range(10):
        d = ((feat[:, None] - cen[None]) ** 2).sum(-1)
        lab = d.argmin(1)
        for k in range(npal):
            if ((lab == k) & live).any():
                cen[k] = feat[(lab == k) & live].mean(0)
            else:
                cen[k] = feat[rng.choice(idx)]

    def kmeans(px, k, old=None, it=6):
        if exact:
            u, n_ = np.unique(np.round(px, 3), axis=0, return_counts=True)
            wt = n_ ** .45
            if len(u) <= k:
                return np.vstack([u] + [u[:1]] * (k - len(u)))
            if old is None:
                c = [u[wt.argmax()]]                 # farthest-first, weighted
                while len(c) < k:
                    d = ((u[:, None] - np.array(c)[None]) ** 2).sum(-1).min(1)
                    c.append(u[(d * wt).argmax()])
                c = np.array(c)
            else:
                c = old.copy()
            for _ in range(it):
                l = ((u[:, None] - c[None]) ** 2).sum(-1)
                near, l = l.min(1), l.argmin(1)
                for j in range(k):
                    m = l == j
                    if m.any():
                        mean = (u[m] * wt[m, None]).sum(0) / wt[m].sum()
                        c[j] = u[m][((u[m] - mean) ** 2).sum(1).argmin()]
                    else:
                        c[j] = u[(near * wt).argmax()]
            return c
        if len(px) > 6000:
            px = px[rng.choice(len(px), 6000, replace=False)]
        if old is None:
            o = np.argsort(px @ np.array([1, 1.2, .8]))
            c = px[o[np.linspace(0, len(px) - 1, k).astype(int)]].copy()
        else:
            c = old.copy()
        for _ in range(it):
            d = ((px[:, None] - c[None]) ** 2).sum(-1)
            l = d.argmin(1)
            for j in range(k):
                m = l == j
                c[j] = px[m].mean(0) if m.any() else px[d.min(1).argmax()]
        return c

    pals = [None] * npal
    for _ in range(iters):
        for k in range(npal):
            sel = (lab == k) & live
            if sel.any():
                pals[k] = kmeans(t[sel][op[sel]], ncol, pals[k])
            elif pals[k] is None:
                pals[k] = kmeans(t[live][op[live]], ncol)
        err = np.stack([np.where(op, ((t[:, :, None] - p[None, None]) ** 2).sum(-1).min(-1), 0).sum(1) for p in pals], 1)
        if allow is not None:
            err = np.where(np.repeat(np.asarray(allow), tw, 0), err, 1e30)
        new = err.argmin(1)
        if (new == lab).all():
            break
        lab = new
    rgbp = []
    for p in pals:
        c = np.clip(p / W, 0, 255)
        c = (np.minimum(np.round(c / (248 if exact else 255) * 31), 31).astype(int) << 3)
        rgbp.append(c)
    src = a.copy()
    if dither:
        src = src + np.tile(BAYER, (h // 4, w // 4))[..., None] * dither
    out = np.zeros((h, w), np.uint8)
    for ty in range(th):
        for tx in range(tw):
            c = rgbp[lab[ty * tw + tx]] * (1 if exact else 255 / 248) * W
            blk = src[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] * W
            d = ((blk[:, :, None] - c[None, None]) ** 2).sum(-1)
            v = d.argmin(-1) + 1
            v[~opaque[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]] = 0
            out[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = v
    palettes = [[(0, 0, 0)] + [tuple(int(v) for v in c) for c in p] for p in rgbp]
    return out, lab.reshape(th, tw), palettes


def few_colours(img, k, power=.5, it=12):
    """Drawn art down to k colours, all of them its own: accents survive."""
    a = np.asarray(img.convert('RGB'))
    u, inv, n = np.unique(a.reshape(-1, 3), axis=0, return_inverse=True, return_counts=True)
    if len(u) <= k:
        return img.convert('RGB')
    W = np.array([.55, .8, .4])
    p, wt = u * W, n ** power
    c = [p[wt.argmax()]]
    while len(c) < k:
        d = ((p[:, None] - np.array(c)[None]) ** 2).sum(-1).min(1)
        c.append(p[(d * wt).argmax()])
    c = np.array(c)
    for _ in range(it):
        l = ((p[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        for j in range(k):
            m = l == j
            if m.any():
                mean = (p[m] * wt[m, None]).sum(0) / wt[m].sum()
                c[j] = p[m][((p[m] - mean) ** 2).sum(1).argmin()]
    l = ((p[:, None] - c[None]) ** 2).sum(-1).argmin(1)
    return Image.fromarray(np.round(c[l] / W).astype(np.uint8)[inv.reshape(-1)].reshape(a.shape))


def render(ix, lab, palettes):
    h, w = ix.shape
    out = np.zeros((h, w, 4), np.uint8)
    for ty in range(h // 8):
        for tx in range(w // 8):
            p = np.array(palettes[lab[ty, tx]], np.uint8)
            b = ix[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            out[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8, :3] = p[b]
            out[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8, 3] = np.where(b, 255, 0)
    return Image.fromarray(out)


def convert(ix, lab, pal_first, tileset, priority=False):
    """fit_tiles output -> tilemap words, tiles added to a snes.TileSet."""
    rows = []
    for ty in range(ix.shape[0] // 8):
        row = []
        for tx in range(ix.shape[1] // 8):
            pix = ix[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8].reshape(-1).tolist()
            i, hf, vf = tileset.add(pix)
            word = ((i + tileset.base) & 0x3FF) | ((pal_first + int(lab[ty, tx])) & 7) << 10
            if i == 0 and not any(pix):
                word = tileset.base
            word |= (0x2000 if priority else 0) | (0x4000 if hf else 0) | (0x8000 if vf else 0)
            row.append(word)
        rows.append(row)
    return rows


def reduce_tiles(ix, lab, palettes, budget):
    """Make a painted picture fit in `budget` unique tiles: the most alike
    tiles (same palette, any flip) are merged, cheapest first. Returns a new
    ix; the picture barely changes until about 60% of its tiles are gone."""
    ix = ix.copy()
    th, tw = lab.shape
    tiles = {}
    for ty in range(th):
        for tx in range(tw):
            b = ix[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            fl = [b, b[:, ::-1], b[::-1], b[::-1, ::-1]]
            key = min(f.tobytes() for f in fl)
            tiles.setdefault((key, int(lab[ty, tx])), []).append((ty, tx))
    uniq = len({k for k, _ in tiles})
    if uniq <= budget:
        return ix
    items = list(tiles)
    W = np.array([.55, .8, .4])
    rgb = []
    for key, p in items:
        t = np.frombuffer(key, np.uint8).reshape(8, 8)
        rgb.append(np.array(palettes[p], float)[t] * W)
    rgb = np.array(rgb)
    n = len(items)
    pid = np.array([p for _, p in items])
    masks = [np.frombuffer(k, np.uint8).reshape(8, 8) == 0 for k, _ in items]
    cand = []
    for f, view in enumerate((rgb, rgb[:, :, ::-1], rgb[:, ::-1], rgb[:, ::-1, ::-1])):
        A = rgb.reshape(n, -1)
        B = view.reshape(n, -1)
        d = (A ** 2).sum(1)[:, None] + (B ** 2).sum(1)[None] - 2 * A @ B.T
        d[pid[:, None] != pid[None]] = 1e18
        np.fill_diagonal(d, 1e18)
        cand.append(d)
    cand = np.array(cand)
    best = cand.min(0)
    order = np.argsort(best, axis=None)
    parent = {}
    count = np.array([len(tiles[i]) for i in items])
    for o in order:
        if uniq <= budget:
            break
        i, j = divmod(int(o), n)
        if i in parent or j in parent or best[i, j] >= 1e18:
            continue
        if any(v == i for v, _ in parent.values()) and any(v == j for v, _ in parent.values()):
            continue
        if any(v == j for v, _ in parent.values()):
            i, j = j, i
        if (masks[i] != masks[j]).any():
            continue
        # j takes i's pixels
        parent[j] = (i, None)
        uniq -= 1
    for j, (i, _) in parent.items():
        src = np.frombuffer(items[i][0], np.uint8).reshape(8, 8)
        fl = [src, src[:, ::-1], src[::-1], src[::-1, ::-1]]
        pal = np.array(palettes[items[j][1]], float)
        for ty, tx in tiles[items[j]]:
            cur = pal[ix[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]]
            e = [((pal[f] - cur) ** 2).sum() for f in fl]
            ix[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = fl[int(np.argmin(e))]
    return ix
