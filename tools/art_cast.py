"""Who you can be (tools/cast.py): the picker's portraits and small heads, and the colours every event dresses its
players from. Tables are by person, 0 to NUM_WHO - 1.
    who_pals   16 colours: a head's own palette (headkit.py's slots)        who_dim    the same, for somebody who's taken
    who_body   16 bytes: skin light, mid, dark, deep; hair light, mid, dark; flags (bit 0: keeps a shirt on)"""
import os

import numpy as np

import cast as C
import headkit as K
from snes import bgr555, hexrgb, map_bytes, out, pal_bytes, tile_bytes

N = len(C.CAST)
PAGE = 8                                        # heads on a page of the picker
PORT_TILE = 512                                 # the portrait's first tile, in BG1's room
PER_BANK = 6
HEAD_S = 9.6
SCENE = 72                                      # the snapshot's lines


def tiles(a, bpp=4):
    h, w = a.shape
    return b''.join(tile_bytes(a[y:y + 8, x:x + 8].reshape(-1).tolist(), bpp) for y in range(0, h, 8) for x in range(0, w, 8))


def head_pal(w):
    return w.palette()[:16]


def bust_pal(w):
    p = w.palette()
    return [(0, 0, 0)] + [p[i] for i in BUST]


BUST = [K.INK, K.S1, K.S2, K.S3, K.S4, K.H1, K.H2, K.H3, K.W1, K.W2, K.W3, K.V1, K.V2, K.V3, K.U1]


def split(ims, w):
    """every 8x8 tile of a portrait (and of its other expressions) uses the head's colours or the clothes'"""
    full = np.array(w.palette(), float)
    pals = [list(range(16)), [0] + BUST]
    look = []
    for p in pals:                              # any slot -> the nearest thing this palette has
        t = np.zeros(23, int)
        for c in range(1, 23):
            t[c] = p.index(c) if c in p else 1 + int(np.argmin(((full[p[1:]] - full[c]) ** 2).sum(1)))
        look.append((t, p))
    res = [np.zeros_like(im) for im in ims]
    m, lost = [], 0
    for y in range(0, C.PORT_H, 8):
        row = []
        for x in range(0, C.PORT_W, 8):
            err = []
            for t, p in look:
                e = 0
                for im in ims:
                    a = im[y:y + 8, x:x + 8]
                    b = np.array(p)[t[a]]
                    e += ((full[a] - full[b]) ** 2)[a > 0].sum()
                err.append(e)
            k = int(np.argmin(err))
            lost += err[k] > 0
            for r, im in zip(res, ims):
                r[y:y + 8, x:x + 8] = look[k][0][im[y:y + 8, x:x + 8]]
            row.append(k)
        m.append(row)
    return res, m, lost


def scene():
    """a colour a line: sky, the far trees, the pond, the near grass (HDMA on colour 0, behind the portrait)"""
    stops = [(0, '#4c94e0'), (14, '#80bcf0'), (24, '#b8e0f4'), (27, '#e0f0e8'), (28, '#2c5c4c'), (31, '#1c4438'), (35, '#3c7044'), (36, '#64a8c0'), (40, '#3c84b0'), (47, '#2c6898'), (48, '#7cb850'), (56, '#5c9c40'), (71, '#3c7834')]
    o = []
    for y in range(SCENE):
        i = max(j for j, (a, _) in enumerate(stops) if a <= y)
        a, c = stops[i]
        b, d = stops[min(i + 1, len(stops) - 1)]
        u = 0 if b == a else (y - a) / (b - a)
        u = round(u * 4) / 4
        o.append(tuple(int(p + (q - p) * u) for p, q in zip(hexrgb(c), hexrgb(d))))
    for y, c in ((38, '#9cd4e0'), (42, '#64a8c8'), (45, '#4c8cb8')):          # light on the water
        o[y] = hexrgb(c)
    return o


FRAME = ['#fcf8ec', '#e4dccc', '#b4a898', '#584840', '#3c2c30']                # the snapshot: paper, its shade, edge, shadow


def frame_tiles():
    """a snapshot's white border, 10 x 12 tiles with the picture's 8 x 9 inside"""
    a = np.zeros((96, 80), int)
    a[2:94, 1:79] = 1
    a[2:94, 78] = 2
    a[93, 1:79] = 2
    a[94, 3:80] = 4
    a[4:95, 79] = 4
    a[2, 1] = a[2, 78] = a[93, 1] = 0
    a[8:80, 8:72] = 0                          # (the picture)
    a[7, 7:73] = 3
    a[7:81, 7] = 3
    a[7:81, 72] = 2
    a[80, 7:73] = 2
    from PIL import Image, ImageDraw            # two strips of tape
    for x in (6, 58):
        for y in range(0, 5):
            for i in range(16):
                a[y, x + i] = 5 if (i + y) % 7 else 6
    return a


CARD = ['#fcf8ec', '#c8bca8', '#2c1c1c', '#74b4e8', '#a4d4f4', '#d0ecf4', '#28584c', '#3c7c50', '#4c90b4', '#7cb8cc', '#6cac48', '#4c8c3c', '#38702c']


def card():
    """a small print on the contact sheet, 32 x 32: the pond again"""
    a = np.zeros((32, 32), int)
    a[:] = 3
    a[1:31, 1:31] = 1
    a[30, 2:31] = a[2:31, 30] = 2
    p = a[3:29, 3:29]
    for y in range(26):
        p[y] = 4 if y < 5 else 5 if y < 9 else 6 if y < 12 else 7 if y < 14 else 8 if y < 15 else 9 if y < 19 else 11 if y < 22 else 12 if y < 25 else 13
    for x in range(26):                         # treetops
        h = (0, 1, 2, 1, 0, 1, 1, 2, 3, 2, 1, 0, 0, 1, 2, 3, 2, 1, 0, 1, 2, 1, 0, 1, 2, 1)[x]
        p[12 - h:12, x] = 7
    p[4, ::2] = 5
    p[8, 1::2] = 6
    p[16, 3:9] = p[17, 14:22] = 10
    p[21, ::2] = 12
    return a


def build():
    os.makedirs(K.CACHE, exist_ok=True)
    pals, dim, body = bytearray(), bytearray(), bytearray()
    for w in C.CAST:
        p = head_pal(w)
        pals += pal_bytes(p, 16)
        g = [tuple(int(v * .30 + (sum(c) / 3 * .8 + t) * .40) for v, t in zip(c, (30, 34, 44))) for c in p]
        dim += pal_bytes(g, 16)
        body += pal_bytes(p[2:9], 7) + bytes((1 if w.name in C.SHIRTS else 0, 0))
    out('who_pals.bin', pals)
    out('who_dim.bin', dim)
    out('who_body.bin', body)

    # the small heads, a page at a time: two rows of four, laid out as sprites are (16 tiles wide)
    data = bytearray()
    for q in range(0, N, PAGE):
        sheet = np.zeros((64, 128), int)
        for k in range(PAGE):
            w = C.CAST[q + k]
            cx, cy = 15.5, 19 - 1.0 * (w.hair in ('topknot', 'bun') or w.hat == 'beanie') * -1
            o = K.head(w, s=7.9, yaw=26, pitch=7, W=32, H=34, cx=cx, cy=cy, sun=(.42, .62, .62))[:32]
            sheet[k // 4 * 32:k // 4 * 32 + 32, k % 4 * 32:k % 4 * 32 + 32] = o
        data += tiles(sheet)
    out('who_heads.bin', data)
    # the cursor's corner, in colours every head's palette has
    c = np.zeros((8, 8), int)
    for i in range(7):
        c[1, i] = c[i, 1] = K.WHITE
        c[0, i] = c[i, 0] = c[2, i] = c[i, 2] = K.INK
    c[1, 1:6] = c[1:6, 1] = K.WHITE
    c[2:6, 2] = c[2, 2:6] = K.INK
    out('who_cursor.bin', tiles(c))

    # portraits: BG tiles, twice (as they are, and pleased you picked them), their map rows, two palettes
    fr = frame_tiles()
    ft = {}
    fmap = np.zeros((12, 10), int)
    fdata = bytearray()
    for y in range(12):
        for x in range(10):
            t = tiles(fr[y * 8:y * 8 + 8, x * 8:x * 8 + 8])
            if t not in ft:
                ft[t] = len(ft)
                fdata += t
            fmap[y, x] = ft[t]
    FT = PORT_TILE + C.PORT_W * C.PORT_H // 64
    ca = card()                                 # the small prints' sixteen tiles, after the frame's
    CT = FT + len(ft)
    fdata += tiles(ca)
    fdata += tiles(np.full((8, 8), 3))          # the tray they lie in
    assert CT + 17 <= 1024
    out('who_card_pal.bin', pal_bytes([(0, 0, 0)] + [hexrgb(h) for h in CARD], 16) + pal_bytes([(0, 0, 0)] + [hexrgb(h) for h in ['#fcc838', '#d07820', '#2c1c1c'] + CARD[3:]], 16))
    out('who_frame.bin', fdata)
    out('who_frame_pal.bin', pal_bytes([(0, 0, 0)] + [hexrgb(h) for h in FRAME[:4]] + [hexrgb('#f0d890'), hexrgb('#d8b868')], 16))
    lost, banks = 0, []
    for i, w in enumerate(C.CAST):
        a, b = C.portrait(i), C.portrait(i, C.CHEER[w.look])
        (a, b), m, l = split([a, b], w)
        lost += l
        rows = np.zeros((12, 32), int)
        rows[:, 1:11] = np.where(fmap >= 0, FT + fmap, 0) | 4 << 10
        for y in range(9):
            for x in range(8):
                rows[1 + y, 2 + x] = PORT_TILE + y * 8 + x | (2 + m[y][x]) << 10
        rows[0, :1] = rows[:, 11:] = 0
        for y in range(8):                      # eight prints, two rows of four
            for x in range(16):
                rows[2 + y, 13 + x] = CT + y % 4 * 4 + x % 4 | (6 if y // 4 * 4 + x // 4 == i % PAGE else 5) << 10     # (the picked one's in gold)
        rows[1, 13:29] = rows[10, 13:29] = CT + 16 | 5 << 10
        d = tiles(a) + tiles(b) + b''.join(int(v).to_bytes(2, 'little') for v in rows.reshape(-1)) + pal_bytes(head_pal(w), 16) + pal_bytes(bust_pal(w), 16)
        if i % PER_BANK == 0:
            banks.append(bytearray())
        banks[-1] += d
    size = len(d)
    for i, b in enumerate(banks):
        assert len(b) <= 32768, len(b)
        out('who_port%d.bin' % i, b)

    # the snapshot's sky and pond: HDMA tables (lines above it come from the include)
    sc = scene()
    t = bytearray()
    for c in sc:
        t += bytes((1, 0, 0)) + bgr555(c).to_bytes(2, 'little')
    out('who_scene.bin', t)
    inc = ['; made by tools/art_cast.py', 'NUM_WHO = %d' % N, 'WHO_PAGE = %d' % PAGE, 'WHO_PAGES = %d' % (N // PAGE), 'WHO_PER_BANK = %d' % PER_BANK, 'WHO_PORT = %d' % size,
           'WHO_TILE = %d' % PORT_TILE, 'WHO_TILES = %d' % (C.PORT_W * C.PORT_H // 2), 'WHO_FRAME_TILE = %d' % FT, 'WHO_FRAME = %d' % len(fdata), 'WHO_SCENE = %d' % SCENE]
    out('who.inc', ('\n'.join(inc) + '\n').encode())
    txt = ['; made by tools/art_cast.py', 'who_names: .addr ' + ', '.join('wn%d' % i for i in range(N)), 'who_tags: .addr ' + ', '.join('wt%d' % i for i in range(N))]
    txt += ['wn%d: .byte "%s", 0' % (i, w.name) for i, w in enumerate(C.CAST)] + ['wt%d: .byte "%s", 0' % (i, g) for i, g in enumerate(C.TAGS)]
    out('who_txt.inc', ('\n'.join(txt) + '\n').encode())
    return '%d people, %d tiles gave up a colour, %d bytes a portrait' % (N, lost, size)


if __name__ == '__main__':
    print(build())
