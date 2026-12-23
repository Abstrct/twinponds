"""Title screen: the A-frame at last light (aframe.py), TWIN PONDS in carved-log
letters (BG1) with the peak between the two words; the fire, smoke, geese,
fireflies and whoever's in the kitchen are sprites."""
import math
import random
import numpy as np
from PIL import Image, ImageDraw
from snes import (TileSet, convert_bg, map_bytes, pal_bytes, hexrgb, snap, out, preview,
                  sprite_from_rows, sheet_tiles)
import aframe
from px import fire
from paint import fit_tiles, reduce_tiles, convert, render, best_fit

W, H = 256, 224
CITY_PALS = 5           # BG2 gets palettes 3-7

P_LOGO = ['#000000', '#180818', '#381828', '#602c30', '#904830', '#c07038', '#e8a858', '#f8d890', '#f8f0c8',
          '#a87850', '#183838', '#306838', '#70a040', '#c0d060', '#483050', '#f8f8f0']


def pal(lst):
    return [(0, 0, 0)] + [snap(hexrgb(c)) for c in lst[1:]]


def C(h):
    return snap(hexrgb(h)) + (255,)


# ------------------------------------------------------------------ logo
# TWIN PONDS, built out of logs: each stroke is a round log, lit from the
# upper left, bark grain along it, sawn ends showing their rings.
LH = 31                      # letter height
SW = 8.4                     # log thickness
GL = {                       # width, strokes (x0, y0, x1, y1, ends) in 0..w, 0..LH; ends: a / b = sawn face at start / end
    'T': (23, [(11.5, 9, 11.5, 27, 'b'), (3, 4.5, 20, 4.5, 'ab')]),
    'W': (33, [(9.5, 25.5, 16.5, 11, 'b'), (23.5, 25.5, 16.5, 11, ''), (4, 4, 9.5, 26, 'a'), (29, 4, 23.5, 26, 'a')]),
    'I': (9, [(4.5, 4, 4.5, 27, 'ab')]),
    'N': (25, [(4.5, 27, 4.5, 5, 'a'), (20.5, 4, 20.5, 26, 'a'), (5, 5.5, 20, 25.5, '')]),
    'P': (23, [(5, 18.5, 15, 18.5, ''), (4.5, 27, 4.5, 5, 'a'), (3.5, 4.5, 15.5, 4.5, 'a'), (18.5, 7.5, 18.5, 15.5, '')]),
    'O': (25, [(4.5, 9, 4.5, 22, ''), (20.5, 9, 20.5, 22, ''), (7.5, 26.5, 17.5, 26.5, ''), (7.5, 4.5, 17.5, 4.5, '')]),
    'D': (24, [(19.5, 9.5, 19.5, 21.5, ''), (3.5, 26.5, 15.5, 26.5, 'a'), (4.8, 27, 4.8, 5, ''), (3.5, 4.5, 15.5, 4.5, 'a')]),
    'S': (22, [(17.5, 18, 17.5, 23, ''), (4.5, 8, 4.5, 13, ''), (17.5, 4.5, 7, 4.5, 'a'), (6.5, 15.5, 15.5, 15.5, ''), (4.5, 26.5, 15, 26.5, 'a')]),
}


def log_stroke(put, x0, y0, x1, y1, ends, seed):
    r = SW / 2
    dx, dy = x1 - x0, y1 - y0
    n = math.hypot(dx, dy)
    ux, uy = dx / n, dy / n
    nx, ny = -uy, ux
    if nx * -.6 + ny * -.8 < 0:                       # normal toward the light
        nx, ny = -nx, -ny
    body, shade = {}, {}
    for y in range(int(min(y0, y1) - r - 2), int(max(y0, y1) + r + 3)):
        for x in range(int(min(x0, x1) - r - 2), int(max(x0, x1) + r + 3)):
            t = (x - x0) * ux + (y - y0) * uy
            d = (x - x0) * nx + (y - y0) * ny
            e = max(0, -t, t - n)
            # rounded where the log turns a corner, square where it is sawn
            sawn = ('a' in ends and t < 0) or ('b' in ends and t > n)
            if (abs(d) <= r and e <= 1.2) if sawn else math.hypot(d, e) <= r:
                q = d / r
                v = 7 if q > .72 else 6 if q > .28 else 5 if q > -.2 else 4 if q > -.62 else 3
                g = int(round(d)) * 5 + seed * 3
                if v in (5, 6, 4) and (int(t + 60 + g * 2.3) % 13) < 4 and int(round(d)) % 2 == 0:
                    v -= 1                            # bark grain
                body[(x, y)] = v
    faces = {}
    for k, fx, fy, s in (('a', x0, y0, -1), ('b', x1, y1, 1)):
        if k in ends:
            fx, fy = fx + ux * s * .8, fy + uy * s * .8
            for y in range(int(fy - r - 2), int(fy + r + 3)):
                for x in range(int(fx - r - 2), int(fx + r + 3)):
                    t = ((x - fx) * ux + (y - fy) * uy) / (r * .62)
                    d = ((x - fx) * nx + (y - fy) * ny) / (r * .98)
                    q = math.hypot(t, d)
                    if q <= 1.06:
                        faces[(x, y)] = 5 if q > .86 else 8 if q > .62 else 9 if q > .36 else 8 if q > .16 else 9
    alls = set(body) | set(faces)
    for x, y in alls:
        for ax, ay in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + ax, y + ay) not in alls:
                put(x + ax, y + ay, 1)
    for (x, y), v in body.items():
        put(x, y, v)
    for (x, y), v in faces.items():
        put(x, y, v)


def logo_layer():
    A = np.zeros((H, W), np.uint8)

    def put(x, y, v):
        if 0 <= x < W and 0 <= y < H:
            A[y, x] = v
    text, gap, sp = 'TWIN PONDS', 2, 15
    tot = sum(sp if ch == ' ' else GL[ch][0] + gap for ch in text) - gap
    x = (W - tot) / 2
    lift = [3, 1, 2, 0, 0, 0, 1, 0, 2, 3]
    for k, ch in enumerate(text):
        if ch == ' ':
            x += sp
            continue
        w_, st = GL[ch]
        for q, (a, b, c_, d_, e) in enumerate(st):
            log_stroke(put, x + a, 4 + lift[k] + b, x + c_, 4 + lift[k] + d_, e, k * 5 + q)
        x += w_ + gap
    ink = A > 0
    # drop shadow, then a second outline all round
    B = np.zeros_like(A)
    for sx, sy in ((1, 1), (2, 2), (2, 3), (1, 2), (1, 3)):
        B[sy:, sx:] = np.where(ink[:-sy, :-sx], 14, B[sy:, sx:])
    for sx in (-1, 0, 1):
        for sy in (-1, 0, 1):
            B[np.roll(np.roll(ink, sx, 1), sy, 0)] = 1
    A = np.where(ink, A, B)
    # moss and grass tufts where they would sit: on top edges and in the crooks
    r = random.Random(11)
    top = [(x, y) for y in range(2, 46) for x in range(3, W - 3) if A[y, x] in (6, 7) and A[y - 1, x] == 1 and A[y, x - 1] != 1 and A[y, x + 1] != 1]
    used = []
    r.shuffle(top)
    for x, y in top:
        if len(used) > 12 or any(abs(x - a) < 13 for a in used):
            continue
        used.append(x)
        for j, row in enumerate(r.choice([['..dd..', '.dccd.', 'dcbbca', '.ba.a.', '..a...'], ['.dd...', 'dccdd.', 'bbccba', '.a.ba.', '....a.'], ['..d.', '.dcd', 'dcba', '.a..']])):
            for i, ch in enumerate(row):
                if ch != '.' and 0 <= y - 2 + j < H and A[y - 2 + j, min(W - 1, x - 2 + i)] >= 1:
                    A[y - 2 + j, x - 2 + i] = 10 + 'abcd'.index(ch)
    P = np.array([(0, 0, 0)] + [snap(hexrgb(c)) for c in P_LOGO[1:]], np.uint8)
    im = np.dstack([P[A], np.where(A > 0, 255, 0).astype(np.uint8)])
    return Image.fromarray(im)


SPR_PAL = ['#000000', '#140c20', '#283858', '#d8c0d0', '#d82838', '#8098b8', '#a8d8e0', '#503c54', '#a07888',
           '#805888', '#b880a0', '#e8b0a8', '#f8f8a0', '#e0d048', '#90a030', '#506828']
# the fire's five, then whoever is walking past the window, the window's bar, an ember
FIRE_PAL = ['#000000', '#801828', '#d83820', '#f88028', '#f8c840', '#f8f8c0', '#702c28', '#381828', '#f8a040', '#d05020']
HEXD = '0123456789abcdef'
SPRITES = {     # 8x8 cell, rows
    # Canada geese heading left, a long way off, black against the last light: the five keys of a wingbeat, up to down
    'goose0': (4, 0, [
        '................', '................', '................', '................', '.........11.....', '........111.....', '........111.....', '.......1111.....', '11.....1111.....', '.1111111111117..', '.....1111177....', '................', '................', '................', '................', '................']),
    'goose1': (6, 0, [
        '................', '................', '................', '................', '................', '................', '..........111...', '........1111....', '11.....1111.....', '.1111111111117..', '.....1111177....', '................', '................', '................', '................', '................']),
    'goose2': (8, 0, [
        '................', '................', '................', '................', '................', '................', '................', '................', '11.....1111111..', '.1111111111117..', '.....1111177....', '................', '................', '................', '................', '................']),
    'goose3': (4, 2, [
        '................', '................', '................', '................', '................', '................', '................', '................', '11..............', '.1111111111117..', '.....1111177....', '.......1111.....', '.........111....', '................', '................', '................']),
    'goose4': (6, 2, [
        '................', '................', '................', '................', '................', '................', '................', '................', '11..............', '.1111111111117..', '.....1111177....', '.......1111.....', '.......111......', '.......11.......', '................', '................']),
    'puff0': (10, 0, ['................'] * 5 + ['.......aa.......', '......abba......', '.....9abba......', '......9aa9......', '.......99.......'] + ['................'] * 6),
    'puff1': (12, 0, ['................'] * 3 + ['.......aa.......', '.....aabba......', '....aabbbbaa....', '...9aabbbbba....', '...99aabbbaa9...', '....99aaaaa99...', '......99999.....'] + ['................'] * 6),
    'puff2': (14, 0, ['................'] * 2 + ['......9999......', '....99aaa999....', '...99aaaaaa99...', '..99aaaaaaaa99..', '..9aaaaaaaaa999.', '..999aaaaaa999..', '....9999999999..', '......99999.....'] + ['................'] * 6),
    'glow0': (0, 2, ['...d....', '..dcd...', '.dcccd..', 'dccbccd.', '.dcccd..', '..dcd...', '...d....', '........']),
    'glow1': (1, 2, ['........', '...d....', '..dcd...', '.dcbcd..', '..dcd...', '...d....', '........', '........']),
    'glow2': (2, 2, ['........', '........', '...e....', '..edf...', '...f....', '........', '........', '........']),
}


BODY = ['..66666666666...'] * 3
PEOPLE = {      # in the porch window, against the lamp: a toque, a big hat, a ponytail; and an arm with a can in it
    'toque': (0, 0, ['.......6........', '......666.......', '.....66666......', '.....66666......', '.....66666......', '.....66666......', '.....666666.....', '.....77777......',
                     '......666.......', '....6666666.....', '...666666666....'] + BODY),
    'hat': (2, 0, ['................', '......6666......', '.....666666.....', '.....666666.....', '...6666666666...', '......66666.....', '......666666....', '......77777.....',
                   '.......666......', '....66666666....', '...6666666666...'] + BODY),
    'tail': (8, 2, ['................', '......6666......', '.....666666.....', '....6666666.....', '...66666666.....', '..6666666666....', '..66.666666.....', '..7..77777......',
                    '..6...666.......', '....6666666.....', '...666666666....'] + BODY),
    'cheers': (10, 2, ['................', '............888.', '............888.', '............888.', '............666.', '............66..', '...........666..', '...........77...',
                       '..........666...', '.........666....', '.........66.....'] + ['................'] * 3),
    'bar': (12, 2, ['7...............'] * 14),
    'ember': (3, 2, ['........', '........', '...8....', '..89....', '........', '........', '........', '........']),
}


def sprite_sheet():
    sheet = Image.new('RGBA', (128, 32), (0, 0, 0, 0))
    cols = {HEXD[i]: hexrgb(c) for i, c in enumerate(SPR_PAL) if i}
    for name, (tx, ty, rows) in SPRITES.items():
        img = sprite_from_rows(rows, cols)
        sheet.paste(img, (tx * 8, ty * 8), img)
    ppl = Image.new('RGBA', (128, 128), (0, 0, 0, 0))
    cols = {HEXD[i]: hexrgb(c) for i, c in enumerate(FIRE_PAL) if i}
    for name, (tx, ty, rows) in PEOPLE.items():
        img = sprite_from_rows(rows + ['.' * len(rows[0])] * (16 - len(rows) if len(rows) > 8 else 0), cols)
        ppl.paste(img, (tx * 8, ty * 8), img)
    lut = np.array([(0, 0, 0, 0)] + [hexrgb(c) + (255,) for c in FIRE_PAL[1:6]], np.uint8)
    for k in range(8):
        ppl.paste(Image.fromarray(lut[np.asarray(fire(32, 48, k, 8), int)]), (k % 4 * 32, 32 + k // 4 * 48))
    p0, p1 = pal(SPR_PAL), pal(FIRE_PAL)
    p1 += [(0, 0, 0)] * (16 - len(p1))
    a, b = sheet_tiles(sheet, p0), sheet_tiles(ppl, p1)
    a += bytes(len(b) - len(a))
    out('spr_title.bin', bytes(u | v for u, v in zip(a, b)))         # (no cell is in both)
    out('spr_title_pal.bin', pal_bytes(p0, 16) + pal_bytes(p1, 16))
    both = Image.new('RGBA', (128, 128), (72, 72, 112, 255))
    both.alpha_composite(sheet, (0, 0))
    both.alpha_composite(ppl)
    preview(both, 'title_sprites.png', 6)


def fit_with_logo(back):
    """six palettes: the logo's, as it is, for the woodwork, and five fitted to all the tiles it can't do.
    -> ix, lab (0 = the logo's), the six"""
    lp = pal(P_LOGO)
    a, L = np.asarray(back.convert('RGB'), float), np.array(lp[1:], float)
    w = np.array([.55, .8, .4])
    d = (((a[:, :, None] - L) * w) ** 2).sum(-1)
    li, ld = d.argmin(-1) + 1, d.min(-1)
    t = lambda m: m.reshape(H // 8, 8, W // 8, 8)
    le = t(ld).mean((1, 3))
    mine = (le < 30) & (t(ld).max((1, 3)) < 700)
    best = None
    for _ in range(3):
        al = np.where(mine.repeat(8, 0).repeat(8, 1), 0, 255).astype(np.uint8)
        ix, lab, pals = best_fit(Image.fromarray(np.dstack([a.astype(np.uint8), al])), CITY_PALS, tries=64, iters=40)
        P5 = np.array(pals, float)                                     # what's left over goes wherever it looks best
        e = (((a[None] - P5[:, None, None, 1:].transpose(3, 0, 1, 2, 4)) * w) ** 2).sum(-1)       # [colour, palette, y, x]
        i5, e5 = e.argmin(0) + 1, e.min(0)
        te = np.stack([le] + [t(e5[k]).mean((1, 3)) for k in range(CITY_PALS)])
        full = te.argmin(0)
        allix = np.concatenate([li[None], i5])
        o = np.take_along_axis(allix, full.repeat(8, 0).repeat(8, 1)[None], 0)[0]
        score = float((te.min(0) ** 1.5).mean())
        if best is None or score < best[0]:
            best = (score, o, full)
            bp = pals
        mine = full == 0
    print('title: palettes', np.bincount(best[2].reshape(-1), minlength=6), 'score %.1f' % best[0])
    return best[1], best[2], [lp] + bp


def flicker(pals, lit):
    """the scene's palettes four times over; the colours only the fire lights breathe"""
    lit = {snap(hexrgb(c)) for c in lit}
    o = b''
    for f in (1.0, .92, 1.05, .86):
        g = (1 + (f - 1) * .5, f, f)                                  # (it goes redder as it sinks)
        o += b''.join(pal_bytes([snap(tuple(min(255, int(v * k)) for v, k in zip(q, g))) if tuple(q) in lit else tuple(q) for q in p], 16) for p in pals)
    return o


def build():
    logo = logo_layer()
    c = aframe.paint()
    back = c.image({k: ['#%02x%02x%02x' % snap(hexrgb(v)) for v in r] for k, r in aframe.P.items()})
    ix, lab, pals = fit_with_logo(back)
    err = np.abs(np.asarray(render(ix, lab, pals).convert('RGB'), int) - np.asarray(back, int)).sum(-1)
    print('title: %.1f%% of the scene off its colour, %d colours' % ((err > 24).mean() * 100, len(np.unique(np.asarray(back).reshape(-1, 3), axis=0))))
    ix = reduce_tiles(ix, lab, pals, 830)
    ts = TileSet(4)
    m1 = convert_bg(logo, [pal(P_LOGO)], 2, ts, priority=True)     # (geese and smoke pass behind)
    m2 = convert(ix, lab, 2, ts)                                    # (palette 2 is the logo's)
    for (r_, q), h_ in np.ndenumerate(aframe.house(c)):             # geese and smoke pass behind the house too
        m2[r_][q] |= 0x2000 if h_ else 0
    assert len(ts) <= 1024, len(ts)
    out('title_tiles.bin', ts.data())
    out('title_bg1.bin', map_bytes(m1)[:2048])
    out('title_bg2.bin', map_bytes(m2)[:2048])
    out('title_pal.bin', pal_bytes(pal(P_LOGO), 16) + b''.join(pal_bytes(p, 16) for p in pals[1:]))
    out('title_lit.bin', flicker(pals[1:], aframe.firelit(c)))
    sprite_sheet()
    preview(Image.alpha_composite(render(ix, lab, pals), logo), 'title.png')
    return len(ts)


if __name__ == '__main__':
    print('title tiles', build())
