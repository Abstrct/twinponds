"""The guest book you sign your name in: open on the blanket between the nameplate and the letters.
One layer, one palette (book_tiles/book_map/book_pal), and the pencil that writes in it (book_pencil,
four 32x32 sprites: writing, a stroke later, turned round to rub out, a rub later)."""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
from font import hexrgb, tile_bytes  # noqa: E402
from snes import out, pal_bytes, snap  # noqa: E402

PAPER = '#f8e8c8'                         # what the names are written on: flat, so a letter's cell can't be seen
INK = '#283878'
COL = ['#000000', '#180c10', '#5c1420', '#8c2030', '#c04038',        # 1 line, 2-4 the cover
       '#7c5848', '#b08c68', '#d8b890', '#ecd4ac', PAPER, '#fff8e8',  # 5-10 paper, dark to light
       '#a8b8c8', '#e0a878', '#a87048', '#e8b838', INK]               # 11 rules, 12-13 coffee, 14 brass, 15 ink
LINE, C1, C2, C3, P1, P2, P3, P4, PG, PL, RULE, CF, CD, BR, NK = range(1, 16)
X0, X1, SP = 46, 210, 128                 # the pages and the fold
TILE = 512
TINY = dict(A='.#. #.# ### #.# #.#', B='##. #.# ##. #.# ##.', C='.## #.. #.. #.. .##', E='### #.. ##. #.. ###', F='### #.. ##. #.. #..',
            G='.## #.. #.# #.# .##', H='#.# #.# ### #.# #.#', I='# # # # #', K='#.# #.# ##. #.# #.#', L='#.. #.. #.. #.. ###', M='#...# ##.## #.#.# #...# #...#', N='#..# ##.# #.## #..# #..#',
            O='.#. #.# #.# #.# .#.', P='##. #.# ##. #.. #..', R='##. #.# ##. #.# #.#', S='.## #.. .#. ..# ##.', T='### .#. .#. .#. .#.', U='#.# #.# #.# #.# ###',
            W='#...# #...# #.#.# ##.## #...#', Y='#.# #.# .#. .#. .#.', V='#.# #.# #.# #.# .#.', D='##. #.# #.# #.# ##.')
TINY.update({' ': '. . . . .', "'": '# # . . .', '.': '. . . . #', '2': '##. ..# .#. #.. ###', '4': '#.# #.# ### ..# ..#', ':': '. # . # .'})


def tiny(a, s, x, y, c):
    for ch in s:
        g = TINY[ch].split()
        for j, r in enumerate(g):
            for i, v in enumerate(r):
                if v == '#':
                    a[y + j, x + i] = c
        x += len(g[0]) + 1
    return x


def bulge(x):
    """how much lower the page lies on the screen at x: into the fold, and a little at the outside edge"""
    d = abs(x + .5 - SP)
    return 4.2 * math.exp(-d / 7) + 1.6 * max(0, (d - 60) / 22) ** 2


def book():
    a = np.zeros((224, 256), np.uint8)
    im = Image.fromarray(a)
    d = ImageDraw.Draw(im)
    # its shadow on the blanket, the boards
    d.rounded_rectangle([X0 - 3, 36, X1 + 6, 92], 3, fill=LINE)
    d.rounded_rectangle([X0 - 6, 32, X1 + 4, 90], 3, fill=LINE)
    d.rounded_rectangle([X0 - 5, 33, X1 + 3, 89], 2, fill=C2)
    d.line([X0 - 4, 33, X1 + 2, 33], fill=C3), d.line([X0 - 5, 34, X0 - 5, 87], fill=C3)
    d.line([X0 - 3, 89, X1 + 2, 89], fill=C1), d.line([X1 + 3, 35, X1 + 3, 88], fill=C1)
    for sx in (-1, 1):                                                 # brass on the corners
        x = X0 - 5 if sx < 0 else X1 + 3
        d.polygon([(x, 89), (x - sx * 8, 89), (x, 81)], fill=BR)
        d.line([(x, 89), (x - sx * 8, 89)], fill=CD), d.point([(x - sx * 2, 87)], fill=PL)
    a = np.array(im)
    # the pages: a thickness of paper under each, then the top sheet
    for x in range(X0 - 2, X1 + 2):
        b = bulge(x)
        k = min(2, max(0, min(x - X0 + 2, X1 + 1 - x)))
        top, bot = round(34.4 + b), round(83.6 + b)
        a[top:bot + 4, x] = [P2, P3, P3][k]
        a[bot + 4, x] = LINE if a[bot + 4, x] else a[bot + 4, x]
        for j, y in enumerate(range(bot, bot + 4)):
            a[y, x] = (P3, P2, P3, P1)[j]
    for x in range(X0, X1):
        b = bulge(x)
        top, bot = round(34.4 + b), round(83.6 + b)
        u = x + .5 - SP
        c = PG
        if u < 0:                                                      # light from the upper left: this page turns away from it
            c = P1 if u > -1.2 else P2 if u > -3 else P3 if u > -6 else P4 if u > -11 else PG
        else:
            c = P1 if u < 1 else P2 if u < 3.4 else P3 if u < 5.6 else P4 if u < 7.6 else PG
        a[top:bot, x] = c
        if abs(u) > 9:
            a[top, x] = PL
        for y in range(51, 80, 8) if u < 0 else (76,):                 # ruled: lines to be signed on, one for you
            y = round(y + b)
            if abs(u) > 6 and (u < 0 and x > X0 + 4 or 132 < x < X1 - 5):
                a[y, x] = RULE
    a[41:84, X0 + 4] = np.where(a[41:84, X0 + 4] == RULE, RULE, a[41:84, X0 + 4])
    # what's printed on them
    tiny(a, "WHO'S HERE", 54, 41, C2), tiny(a, 'MAY 24', 94, 41, P2)
    tiny(a, 'PLEASE SIGN IN:', 136, 41, C2)
    tiny(a, 'WRITE NEATLY.', 138, 78, P2)
    # somebody put a mug down. Somebody else got a fly
    for y in range(38, 72):
        for x in range(184, X1 + 1):
            if a[y, x] in (PG, PL):
                r = math.hypot((x - 206) * 1., (y - 54) * 1.08)
                t = math.atan2(y - 54, x - 206)
                if abs(r - 9.4) < .9 + .5 * math.sin(3 * t + 1) and not -.4 < t < .3:
                    a[y, x] = CF
    a[79, 116:119] = LINE; a[80, 115:120] = LINE; a[81, 116:119] = LINE
    a[78, 114] = a[78, 120] = a[82, 114] = a[82, 121] = LINE; a[79, 113] = a[80, 121] = P2; a[78, 118:120] = P3; a[81, 119:122] = C3; a[82, 118] = C3
    # the ribbon
    for y in range(86, 92):
        a[y, 125:129] = [C1, C2, C3, C2]
    return a


def pencil(erase=False, k=0):
    """32x32, its working end at (3, 28)"""
    n = 4
    W = 32 * n
    im = Image.new('RGBA', (W, W))
    d = ImageDraw.Draw(im)
    ang = math.radians(50 + k * 7)
    ux, uy = math.cos(ang), -math.sin(ang)
    vx, vy = -uy, ux
    tip = np.array([3.6, 28.4])
    P = lambda s, t: tuple(n * (tip + np.array([ux, uy]) * s + np.array([vx, vy]) * t))
    L = 27
    order = [(0, 2.6, 'lead'), (2.6, 6.4, 'wood'), (6.4, L - 6, 'body'), (L - 6, L - 3.6, 'tin'), (L - 3.6, L, 'rubber')]
    if erase:
        order = [(0, 3.4, 'rubber'), (3.4, 5.8, 'tin'), (5.8, L - 6.4, 'body'), (L - 6.4, L - 2.6, 'wood'), (L - 2.6, L, 'lead')]
    INKED = dict(lead=['#283048'] * 3, wood=['#fce0b0', '#e8b880', '#b87c50'], body=['#fcd848', '#f0a020', '#b86010'], tin=['#f4f8fc', '#a8b4c8', '#606c88'], rubber=['#fcb0b0', '#e86878', '#a03858'])
    w = 2.5

    def half(s):
        if erase:
            return w if s < L - 6.4 else w * (L - s) / 6.4
        return w if s > 6.4 else w * s / 6.4
    a = np.zeros((32, 32, 4), np.uint8)
    for y in range(32):
        for x in range(32):
            q = np.array([x + .5, y + .5]) - tip
            s, t = q @ np.array([ux, uy]), q @ np.array([vx, vy])
            if -.2 <= s <= L and abs(t) <= max(half(s), .55):
                c = next((c for s0, s1, c in order if s <= s1), order[-1][2])
                a[y, x] = (*hexrgb(INKED[c][0 if t < -w * .3 else 1 if t < w * .42 else 2]), 255)
    on = a[..., 3] > 0
    p = np.pad(on, 1)
    rim = ~on & (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:])
    a[rim] = (*hexrgb('#180c10'), 255)
    return a


def frames():
    return [pencil(False, 0), pencil(False, 1), pencil(True, 0), pencil(True, 1)]


def build():
    a = book()
    seen, tiles, m = {}, [], np.zeros((32, 32), np.uint16)
    for r in range(28):
        for c in range(32):
            t = a[r * 8:r * 8 + 8, c * 8:c * 8 + 8]
            if not t.any():
                continue
            for f, q in enumerate((t, t[:, ::-1], t[::-1], t[::-1, ::-1])):
                k = q.tobytes()
                if k in seen:
                    m[r, c] = seen[k] | f << 14
                    break
            else:
                seen[t.tobytes()] = TILE + len(tiles)
                m[r, c] = TILE + len(tiles)
                tiles.append(t)
    m[m > 0] |= 5 << 10 | 0x2000                                      # palette 5, over the flannel
    m[0, 0] = m[0, 0]
    out('book_tiles.bin', b''.join(tile_bytes(t.reshape(-1).tolist(), 4) for t in tiles))
    out('book_map.bin', m[:14].astype('<u2').tobytes())
    out('book_pal.bin', pal_bytes([hexrgb(c) for c in COL], 16))
    out('book_ink.bin', pal_bytes([(0, 0, 0), hexrgb(INK), hexrgb(PAPER), hexrgb(PAPER)], 4))
    fr = np.concatenate(frames(), 1)
    cols = sorted({snap(tuple(int(v) for v in p[:3])) for p in fr.reshape(-1, 4) if p[3]})
    assert len(cols) <= 15, len(cols)
    ix = np.array([[cols.index(snap(tuple(int(v) for v in p[:3]))) + 1 if p[3] else 0 for p in r] for r in fr])
    out('book_pencil.bin', b''.join(tile_bytes(ix[y:y + 8, x:x + 8].reshape(-1).tolist(), 4) for y in range(0, 32, 8) for x in range(0, 128, 8)))
    out('book_pencil_pal.bin', pal_bytes([(0, 0, 0)] + cols, 16))
    out('book.inc', ('; made by tools/art_book.py\nBOOK_TILE = %d\nBOOK_TILES = %d\n' % (TILE, len(tiles))).encode())
    return '%d tiles, %d pencil colours' % (len(tiles), len(cols))


if __name__ == '__main__':
    if len(sys.argv) > 1:
        a = book()
        pal = np.array([hexrgb(c) for c in COL], np.uint8)
        im = Image.fromarray(pal[a]).crop((36, 28, 224, 96)).resize((188 * 7, 68 * 7), 0)
        for i, f in enumerate(frames()):
            p = Image.fromarray(f).resize((32 * 7, 32 * 7), 0)
            im.paste(p, (i * 230 + 500, 200), p)
        im.save(sys.argv[1])
    else:
        print(build())
