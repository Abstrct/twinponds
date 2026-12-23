"""Brushes for the drawn_*.py pictures: shapes as masks, and the things a May field is
made of. Everything works in print pixels on a float RGB array."""
import numpy as np
from PIL import Image, ImageDraw


def rgb(c):
    return np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


class Brush:
    def __init__(self, o, ink):
        self.o, self.ink = o, {k: rgb(v) for k, v in ink.items()}
        self.H, self.W = o.shape[:2]
        self.yy, self.xx = np.mgrid[0:self.H, 0:self.W]

    # ---- masks
    def poly(self, *p):
        im = Image.new('L', (self.W * 4, self.H * 4))
        ImageDraw.Draw(im).polygon([(x * 4, y * 4) for x, y in p], fill=255)
        return np.asarray(im.resize((self.W, self.H), Image.BOX)) > 127

    def ell(self, x, y, rx, ry):
        return ((self.xx + .5 - x) / rx) ** 2 + ((self.yy + .5 - y) / ry) ** 2 <= 1

    def swath(self, pts, w0, w1=None):
        """a tapering stroke through points"""
        w1 = w0 if w1 is None else w1
        im = Image.new('L', (self.W * 4, self.H * 4))
        d = ImageDraw.Draw(im)
        L = [0]
        for a, b in zip(pts, pts[1:]):
            L.append(L[-1] + np.hypot(b[0] - a[0], b[1] - a[1]))
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            n = max(2, int((L[i + 1] - L[i]) * 3))
            for k in range(n + 1):
                t = k / n
                r = (w0 + (w1 - w0) * (L[i] + t * (L[i + 1] - L[i])) / L[-1]) * 2
                x, y = (a[0] + (b[0] - a[0]) * t) * 4, (a[1] + (b[1] - a[1]) * t) * 4
                d.ellipse((x - r, y - r, x + r, y + r), fill=255)
        return np.asarray(im.resize((self.W, self.H), Image.BOX)) > 127

    # ---- paint
    def put(self, m, c):
        self.o[m] = self.ink[c]
        return self

    def fill(self, c, *p):
        return self.put(self.poly(*p), c)

    def oval(self, c, x, y, rx, ry):
        return self.put(self.ell(x, y, rx, ry), c)

    def box(self, c, x0, y0, x1, y1):
        self.o[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = self.ink[c]
        return self

    def dot(self, c, *ps):
        for x, y in ps:
            x, y = int(np.floor(x)), int(np.floor(y))
            if 0 <= x < self.W and 0 <= y < self.H:
                self.o[y, x] = self.ink[c]
        return self

    def line(self, c, *p):
        """one pixel wide, no corners doubled"""
        for (x0, y0), (x1, y1) in zip(p, p[1:]):
            n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
            for k in range(n + 1):
                self.dot(c, (x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n))
        return self

    def art(self, x, y, rows, key):
        """a little picture typed out: one letter a pixel, '.' clear"""
        for j, r in enumerate(rows):
            for i, c in enumerate(r):
                if c in key:
                    self.dot(key[c], (x + i, y + j))
        return self

    def dabs(self, m, c, share, run=(2, 5), seed=1, tall=1):
        """level strokes scattered inside a shape"""
        q = np.random.default_rng(seed)
        ys, xs = np.where(m)
        if not len(ys):
            return self
        for _ in range(int(len(ys) * share / (sum(run) / 2) / tall)):
            i = q.integers(len(ys))
            y, x, k = ys[i], xs[i], int(q.integers(run[0], run[1] + 1))
            for v in range(y, min(self.H, y + tall)):
                for u in range(x, min(self.W, x + k)):
                    if m[v, u]:
                        self.o[v, u] = self.ink[c]
        return self

    def tones(self, m, f, cuts, cols):
        """a field cut into flat tones, islands under 3 pixels wide swallowed"""
        k = np.digitize(f, cuts)
        for _ in range(2):
            p = np.pad(k, 1, 'edge')
            same = sum((p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx] == k).astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) - 1
            left = p[1:-1, :-2]
            k = np.where(same < 2, left, k)
        for i, c in enumerate(cols):
            self.o[m & (k == i)] = self.ink[c]
        return self

    def noise(self, seed, *waves):
        """slow wander: waves = (fx, fy, amount)"""
        q = np.random.default_rng(seed)
        n = np.zeros((self.H, self.W))
        for fx, fy, a in waves:
            p = q.uniform(0, 6.28, 4)
            n += a * np.sin(self.xx * fx + p[0] + 1.6 * np.sin(self.yy * fy * 1.7 + p[1])) * np.cos(self.yy * fy + p[2] + 1.3 * np.sin(self.xx * fx * .7 + p[3]))
        return n

    ABC = {'A': '010101111101', 'N': '110101101101', 'O': '111101101111', 'T': '111010010010', 'H': '101111101101', 'E': '111110100111', 'R': '111101110101', 'W': '10001101011010101010', 'L': '100100100111', 'D': '110101101110'}

    def tiny(self, word, x, y, c):
        """the hand lettering on the board over the A-frame's door, four pixels tall"""
        for ch in word:
            g = self.ABC[ch]
            w = len(g) // 4
            for k, v in enumerate(g):
                if v == '1':
                    self.dot(c, (x + k % w, y + k // w))
            x += w + 1
        return self

    # ---- a May sky
    def cloud(self, puffs, cols, base=99, seed=1, cuts=(.30, .52, .72), rag=.16):
        """one lit body, not a bag of balls. cols = shade, mid, lit, white; puffs (x, y, rx, ry); base = where it flattens out"""
        q = np.random.default_rng(seed)
        X, Y = self.xx + .5, self.yy + .5
        n = self.noise(seed * 7 + 1, (.55, .62, .5), (.95, .85, .35), (.28, .33, .5))
        h = np.zeros((self.H, self.W))
        S = 0
        for x, y, rx, ry in puffs:
            r2 = ((X - x) / rx) ** 2 + ((Y - y) / ry) ** 2
            g = np.sqrt(np.maximum(1.25 - r2, 0)) * min(rx, ry)
            S = S + np.exp(g * .9) - 1
        h = np.log1p(S) / .9                                               # a soft union of the domes
        flat = base - Y + 1.1 * np.sin(X * .21 + seed) + .7 * n
        body = (h > 1.6 + n * rag * 6) & (flat > 0)
        gx = np.gradient(h, axis=1)
        gy = np.gradient(h, axis=0)
        gx, gy = (np.clip(v, -2, 2) for v in (gx, gy))
        lit = (gx * .42 + gy * .80) / np.sqrt(1 + gx * gx + gy * gy)       # sun high on the left
        top = np.min([y - ry for x, y, rx, ry in puffs])
        low = np.clip((Y - top) / max(8, min(base, max(y + ry for x, y, rx, ry in puffs)) - top), 0, 1)
        k = .74 + lit * .55 - .42 * low ** 2.2 + n * .05
        self.tones(body, k, cuts, cols)
        return self

    # ---- trees
    def spruce(self, x, y0, y1, w, cols, seed=1, k=1, tip=.24):
        """cols = dark, mid, lit. y0 foot, y1 tip; ragged boughs, light from the left"""
        q = np.random.default_rng(seed)
        h, big = max(1, y0 - y1), k
        self.line(cols[0], (x, y1), (x, y0))
        y, side = y1, 1
        while y < y0:
            t = (y - y1) / h
            r = w / 2 * (tip + (1 - tip) * t ** .7)
            step = (1.5 + 1.1 * t + q.uniform(-.2, .5)) * big
            for s in (-1, 1):
                k = r * q.uniform(.74, 1.08)
                for u in range(int(k) + 1):
                    d = u / max(k, 1)
                    yy = y + d * (step * .8) + (0 if s < 0 else .5)
                    for e in range(int(step * (1.35 - d * .8)) + 1):
                        self.dot(cols[0], (x + s * u, yy + e))
                    if s < 0 and .15 < d < .95 and q.random() < .85:
                        self.dot(cols[1], (x + s * u, yy))
                    if s < 0 and len(cols) > 2 and .35 < d < .85 and q.random() < .45:
                        self.dot(cols[2], (x + s * u, yy))
                    if s > 0 and .2 < d < .55 and q.random() < .4:
                        self.dot(cols[1], (x + s * u, yy))
            y += step
        return self

    def leafy(self, m, cols, n, r=(2, 4), seed=1, over=1):
        """bushes: heaps of small lit clumps, lowest in front. cols = shadow, body, lit[, spark]"""
        q = np.random.default_rng(seed)
        self.put(m, cols[0])
        ys, xs = np.where(m)
        grow = m.copy()
        for _ in range(over):
            grow |= np.roll(grow, 1, 0) | np.roll(grow, -1, 0) | np.roll(grow, 1, 1) | np.roll(grow, -1, 1)
        for i in np.sort(q.integers(len(ys), size=n)):
            x, y, a = xs[i], ys[i], q.uniform(*r)
            self.put(self.ell(x, y, a, a * .72) & grow, cols[1])
            self.put(self.ell(x - a * .25, y - a * .22, a * .62, a * .42) & grow, cols[2])
            if len(cols) > 3 and q.random() < .45:
                self.dot(cols[3], (x - a * .4, y - a * .4), (x - a * .4 + 1, y - a * .4))
        return self

    # single leaves, by the way they point: down right, down left, flat, hanging
    SPRIG = [['##..', '.##.', '..##'], ['.##', '###', '#..'], ['###.', '.###'], ['##', '##', '.#'], ['.###', '##..'], ['##.', '.##'], ['.##', '##.'], ['#.', '##', '##', '.#']]

    def boughs(self, m, cols, seed=1, r=(6, 11), pack=1.25, tile=None, sun=(-.45, -.9), fat=1.0, gap=.12, rag=0):
        """a wood in leaf: boughs of pointed leaves, lit from above, each hanging over the shade of the one behind.
        cols = the gaps, then shade to light. tile = (w, h): the same patch over and over, so a wide wood costs few tiles"""
        q = np.random.default_rng(seed)
        h, w = self.xx.shape if tile is None else tile[::-1]
        t = np.zeros((h, w), int)
        top = len(cols) - 1
        Y, X = np.mgrid[0:h, 0:w]
        sp = [np.array([[c == '#' for c in l.ljust(max(map(len, s)), '.')] for l in s]) for s in self.SPRIG]
        step = (r[0] + r[1]) / 2 * pack
        ny, nx = max(1, round(h / (step * .72))), max(1, round(w / step))
        spots = []
        for j in range(-1 if tile is None else 0, ny + (tile is None)):
            for i in range(-1 if tile is None else 0, nx + (tile is None)):
                if q.random() > gap:
                    spots.append(((i + .5 + .5 * (j & 1) + q.uniform(-.34, .34)) * w / nx, (j + .5 + q.uniform(-.34, .34)) * h / ny, q.uniform(*r)))
        def stamp(p, x, y, c):
            x0, y0 = int(round(x - p.shape[1] / 2)), int(round(y - p.shape[0] / 2))
            for yy, xx in zip(*np.nonzero(p)):
                Yp, Xp = y0 + yy, x0 + xx
                if tile:
                    t[Yp % h, Xp % w] = c
                elif 0 <= Yp < h and 0 <= Xp < w:
                    t[Yp, Xp] = c
        for x, y, a in sorted(spots, key=lambda s: s[1]):
            b = a * q.uniform(.6, .76)
            def disc(cx, cy, rx, ry):
                dx, dy = X + .5 - cx, Y + .5 - cy
                if tile:
                    dx, dy = (dx + w / 2) % w - w / 2, (dy + h / 2) % h - h / 2
                g = np.arctan2(dy, dx)                                                  # never quite round
                return (dx / rx) ** 2 + (dy / ry) ** 2 <= (1 + .13 * np.sin(g * 3 + x) + .08 * np.sin(g * 5 + y)) ** 2
            t[disc(x + a * .12, y + b * .42, a * 1.02, b * .92)] = 0                    # the shade it throws
            for c in range(1, top + 1):                                                # solid tones, each smaller and nearer the sun, leafy only at the rim
                f = (c - 1) / max(1, top - 1)
                k = (.94, .70, .37, .2)[min(3, int(round(f * (3 if top > 3 else 2))))]
                cx, cy = x + sun[0] * a * .46 * f, y + sun[1] * b * .42 * f
                rx, ry = a * k, b * k
                t[disc(cx, cy, rx, ry)] = c
                n = int((rx + ry) * 1.05 * fat)
                for g in (np.arange(n) + q.uniform(0, 1)) / max(1, n) * 2 * np.pi:
                    u, v = np.cos(g + q.normal(0, .12)), np.sin(g)
                    z = q.uniform(.92, 1.2)
                    stamp(sp[q.choice([0, 3, 5, 7]) if u > .25 else q.choice([1, 3, 6]) if u < -.25 else q.integers(len(sp))], cx + u * rx * z, cy + v * ry * z, c)
            for _ in range(int(a * b * .085 * fat)):                                     # a few leaves of the shade showing through, a few catching light
                g, k = q.uniform(0, 6.28), np.sqrt(q.uniform(0, .7))
                u, v = np.cos(g) * k, np.sin(g) * k
                s = u * sun[0] + v * sun[1]
                c = int(np.clip(1 + (s + .8) / 1.6 * top + q.choice([-1, 1]) * .9, 1, top))
                stamp(sp[q.integers(len(sp))], x + u * a, y + v * b, c)
        k = t[self.yy.astype(int) % h, self.xx.astype(int) % w] if tile else t
        if rag:                                                                         # one wood runs into the next leaf by leaf
            g = [np.kron(q.normal(0, 1, (m.shape[0] // z + 1, m.shape[1] // z + 1)), np.ones((z, z)))[:m.shape[0], :m.shape[1]] for z in (3, 3, 9, 9)]
            m = m[np.clip(self.yy.astype(int) + ((g[0] + g[2]) * rag * .6).astype(int), 0, m.shape[0] - 1), np.clip(self.xx.astype(int) + ((g[1] + g[3]) * rag * .6).astype(int), 0, m.shape[1] - 1)]
        for i, c in enumerate(cols):
            self.o[m & (k == i)] = self.ink[c]
        return self

    def leaves(self, m, w, h, cols, n, r=(2, 4), seed=1):
        """leafy, as wallpaper: the same w x h patch over and over, so a wide wood costs few tiles"""
        q = np.random.default_rng(seed)
        t = np.zeros((h, w), int)
        Y, X = np.mgrid[0:h, 0:w]
        def spot(x, y, rx, ry, c):
            dx = (X + .5 - x + w / 2) % w - w / 2
            dy = (Y + .5 - y + h / 2) % h - h / 2
            t[(dx / rx) ** 2 + (dy / ry) ** 2 <= 1] = c
        for i in range(n):
            x, y, a = q.uniform(0, w), q.uniform(0, h), q.uniform(*r)
            spot(x, y, a, a * .72, 1)
            if len(cols) > 2:
                spot(x - a * .25, y - a * .22, a * .62, a * .42, 2)
            if len(cols) > 3 and q.random() < .5:
                t[int(y - a * .4) % h, int(x - a * .4) % w] = t[int(y - a * .4) % h, int(x - a * .4 + 1) % w] = 3
        k = t[self.yy % h, self.xx % w]
        for i, c in enumerate(cols):
            self.o[m & (k == i)] = self.ink[c]
        return self

    def bare(self, x, y0, y1, w, cols, seed=1, trunk=.30):
        """a leafless maple: cols = trunk, twigs. Limbs fork twice and the crown stays open"""
        q = np.random.default_rng(seed)
        h = y0 - y1
        fork = y0 - h * trunk
        n = max(3, int(w / 3.2))
        for i in range(n):
            a = (i + .5) / n * 2 - 1 + q.uniform(-.12, .12)
            top = y1 + h * .42 * abs(a) ** 1.8 + q.uniform(0, h * .08)
            tx = x + a * w / 2
            sy = fork - h * .22 * (1 - abs(a)) * q.uniform(.3, 1)
            mx, my = x + a * w * .26, sy - (sy - top) * .45
            self.line(cols[1], (x, sy), (mx, my), (tx, top))
            for f in (.45, .7):
                bx, by = mx + (tx - mx) * f, my + (top - my) * f
                s = 1 if q.random() < .5 else -1
                self.line(cols[1], (bx, by), (bx + s * q.uniform(1, 2.4), by - h * q.uniform(.08, .16)))
        self.line(cols[0], (x, y0), (x, fork), (x + q.uniform(-.8, .8), fork - h * .30))
        return self

    def clump(self, x, y, h, cols, seed=0, n=7, lean=0):
        """a fan of long grass: cols = base, blade, tip"""
        q = np.random.default_rng(int(x * 31 + y * 17) + seed)
        for i in range(n):
            a = (i + .5) / n * 2 - 1
            hh = h * (1 - .35 * a * a) * q.uniform(.8, 1.1)
            x1, x2, y2 = x + a * h * .22, x + a * h * .55 + lean, y - hh
            self.line(cols[0], (x1, y), (x1 + (x2 - x1) * .3, y - hh * .4))
            self.line(cols[1], (x1 + (x2 - x1) * .3, y - hh * .4), (x1 + (x2 - x1) * .72, y - hh * .8))
            if i % 2 == 0:
                self.line(cols[2], (x1 + (x2 - x1) * .72, y - hh * .8), (x2, y2))
        return self

    def tuft(self, x, y, h, c, seed=0, n=3, lean=0):
        q = np.random.default_rng(int(x * 31 + y * 17) + seed)
        for i in range(n):
            u = x + (i - n / 2) * 1.2
            self.line(c, (u, y), (u + lean + q.uniform(-1.4, 1.4), y - h * q.uniform(.6, 1)))
        return self
