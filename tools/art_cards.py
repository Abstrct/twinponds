"""The sign before every turn: one cedar board per event, drawn whole. The name
in big letters, the goal, a SNES pad with the parts this event uses in colour,
and what each of them does. cards.s event_card lays it over the scene and only
writes what changes: who is up, the record, the medal lines, the prompt.

It lives on the text layer (2 bits a pixel), so a cell has three colours:
CARD_PAL below replaces the text palettes while the sign is up. Its tiles go in
the unused kilobyte between the text map and BG1's map ($4C00: tiles 384-511)."""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'art', 'photos')]
from font import G, hexrgb, tile_bytes  # noqa: E402
from snes import out, pal_bytes  # noqa: E402

SRC = os.path.join(HERE, '..', 'src')
EVENTS = ['badm', 'arch', 'fire', 'kite', 'penny', 'dive', 'sun']
NAME = dict(badm='BACKYARD BADMINTON', arch='MEADOW ARCHERY', fire='SMOKE FOLLOWS YOU', kite='GO FLY A KITE',
            penny='PENNY VS BLACK FLIES', dive='POLAR DIVE', sun='SPF COLIN')
# (d-pad arms or buttons, what they do): two to a line
KEYS = dict(
    badm=[('LR', 'MOVE'), ('A', 'SWING'), ('B', 'JUMP'), ('X', 'SIP BEER')],
    arch=[('UDLR', 'AIM'), ('A', 'HOLD+LET GO')],
    fire=[('LR', 'WALK ROUND'), ('A', 'HOLD: ROAST'), ('B', 'RABBITS!')],
    kite=[('LR', 'STEER'), ('A', 'REEL'), ('B', 'LET OUT')],
    penny=[('ULR', 'RUN, AIM UP'), ('A', 'CHOMP'), ('B', 'JUMP')],
    dive=[('LR', 'SPIN'), ('A', 'JUMP+TUCK'), ('BXY', 'TRICKS')],
    sun=[('UDLR', 'AIM'), ('A', 'SQUIRT'), ('B', 'RUB IN')])
TILE0, NTILES = 384, 128
W, H = 256, 208                                      # rows 0-25 of the text layer

BOARD, DARK, PAD = '#4c2a14', '#1c0e0c', '#d4d0dc'
WHITE, YELLOW, BODY, PURPLE, GREEN, GREY, ORANGE, LAVENDER = range(8)
CARD_PAL = {WHITE: ('#fcf4dc', DARK, BOARD), YELLOW: ('#fcd850', DARK, BOARD), GREEN: ('#a4e870', DARK, BOARD),
            GREY: (PAD, DARK, BOARD), ORANGE: ('#f09838', DARK, BOARD),
            BODY: (PAD, '#2c2438', '#a098b4'), PURPLE: ('#fcd850', '#2c2438', PAD), LAVENDER: ('#fcd850', '#2c2438', PAD)}   # lit buttons are gold, on the pad and in the list

TINY = dict(T='### .#. .#. .#. .#.', W='#.# #.# #.# ### #.#', I='# # # # #', N='##. #.# #.# #.# #.#', P='##. #.# ##. #.. #..',
            O='### #.# #.# #.# ###', D='##. #.# #.# #.# ##.', S='.## #.. .#. ..# ##.',
            A='.#. #.# ### #.# #.#', B='##. #.# ##. #.# ##.', X='#.# #.# .#. #.# #.#', Y='#.# #.# .#. .#. .#.')


class Sign:
    def __init__(self, ev):
        self.a = np.zeros((H, W), np.uint8)          # colour in the cell's palette
        self.p = np.zeros((H // 8, W // 8), int)     # palette of each cell
        self.font = {}                               # cells that are plain text: (row, col) -> word
        self.ev = ev

    def cells(self, x0, y0, w, h, pal):
        self.p[y0:y0 + h, x0:x0 + w] = pal

    # ---- the board
    def board(self):
        a, y, x = self.a, *np.mgrid[0:H, 0:W]
        x0, y0, x1, y1 = 8, 8, 247, 207
        self.cells(0, 0, 32, 26, ORANGE)
        # distance in from the rounded edge
        r = 7
        cx, cy = np.clip(x, x0 + r, x1 - r), np.clip(y, y0 + r, y1 - r)
        d = r - np.hypot(x - cx, y - cy)
        inner = np.minimum.reduce([x - x0, x1 - x, y - y0, y1 - y])
        d = np.where((x == cx) | (y == cy), inner, np.minimum(d, inner))
        a[d > -.5] = 2
        a[d > .5] = 1
        a[d > 2.5] = 3
        a[(d > 4.5) & (d <= 5.6)] = 2
        a[(d > .5) & (d <= 2.5) & (y > y1 - 8) & (d > 1.5)] = 3      # the lower lip is in shade
        # planks: joints on the empty rows, with a little grain under them
        # (whole tiles, so the grain costs three)
        rng = np.random.default_rng(11)
        for row in (4, 6, 15, 17, 19, 21):
            yy = row * 8 + 3
            a[yy, 14:242] = 2
            c = int(rng.integers(3, 6))
            while c < 27:
                L = int(rng.integers(0, 3))
                a[yy + 2, c * 8 + 3:(c + L) * 8 + 13] = 2
                c += L + int(rng.integers(5, 10))
        for kx, ky in ():         # knots
            for dx, dy in ((-3, 0), (-2, -1), (-1, -2), (0, -2), (1, -2), (2, -1), (3, 0), (2, 1), (1, 2), (0, 2), (-1, 2), (-2, 1), (0, 0), (1, 0)):
                a[ky + dy, kx + dx] = 2
        # nails, and the two ropes it hangs by
        for nx in (40, 215):
            for dy in range(-1, 2):
                a[12 + dy, nx - 1:nx + 2] = 2
            a[11, nx - 1] = a[11, nx] = 1
            for yy in range(0, 9):
                for k in range(-2, 3):
                    a[yy, nx + k] = 2 if abs(k) == 2 or (yy + k) % 4 == 0 else 1

    # ---- words
    def big(self, s, row):
        from lettering import text
        t = text(s, y=3, shadow=True)
        self.cells(2, row, 28, 1, YELLOW)
        self.cells(2, row + 1, 28, 1, ORANGE)
        m = t[:16] > 0
        q = self.a[row * 8:row * 8 + 16]
        q[m] = t[:16][m]

    def say(self, s, col, row, pal=WHITE):
        for i, c in enumerate(s):
            if c != ' ':
                self.font[row, col + i] = (ord(c) - 32 + 128) | pal << 10 | 0x2000

    def tiny(self, s, x, y, col):
        for ch in s:
            if ch == ' ':
                x += 3
                continue
            g = TINY[ch].split()
            for r, l in enumerate(g):
                for c, v in enumerate(l):
                    if v == '#':
                        self.a[y + r, x + c] = col
            x += len(g[0]) + 1
        return x

    # ---- the pad, 22 x 8 cells
    def pad(self, col, row, lit):
        ox, oy, PW, PH = col * 8, row * 8, 176, 64
        y, x = np.mgrid[0:PH, 0:PW] + .5
        lobe = lambda r: np.minimum(np.hypot(x - 32, y - 34), np.hypot(x - 144, y - 34)) <= r
        body = lambda k: lobe(29.6 - k) | ((x > 32) & (x < 144) & (y > 8 + k) & (y < 55 - k + 3 * np.cos((x - 88) / 56 * np.pi) * -1 - 2))
        # shoulder buttons peep over the top
        sh = lambda k: (np.minimum(np.hypot(x - 34, y - 34), np.hypot(x - 142, y - 34)) <= 33.4 - k) & (y < 14) & (np.abs(np.where(x < 88, x - 34, x - 142)) < 21 - k)
        kind = np.full((PH, PW), -1)                  # -1 wood, 0 outline, 1 body, 2 shade
        kind[sh(0)] = 0
        kind[sh(1)] = 2
        kind[body(0)] = 0
        kind[body(1)] = 1
        # select and start
        for sx in (72, 90):
            for i, (l, r) in enumerate(((6, 9), (4, 10), (2, 9), (1, 7), (1, 4))):
                kind[33 + i, sx + l:sx + r + 1] = 0
        A = self.a[oy:oy + PH, ox:ox + PW]
        cell = {}
        for ty in range(8):
            for tx in range(22):
                k = kind[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
                if (k == -1).all():
                    continue
                edge = (k == -1).any()
                self.p[row + ty, col + tx] = GREY if edge else BODY
                q = A[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
                for v, c in ((0, 2), (1, 1), (2, 1 if edge else 3)):
                    q[k == v] = c
                q[k == -1] = np.where(q[k == -1] == 0, 3, q[k == -1])
                cell[tx, ty] = edge
        self.tiny('TWIN PONDS', ox + 69, oy + 19, 3)
        # d-pad: each arm two cells square
        arms = dict(U=(3, 1), D=(3, 5), L=(1, 3), R=(5, 3), C=(3, 3))
        for k, (tx, ty) in arms.items():
            on = k in lit or (k == 'C' and set(lit) & set('UDLR'))
            q = A[ty * 8:ty * 8 + 16, tx * 8:tx * 8 + 16]
            self.p[row + ty:row + ty + 2, col + tx:col + tx + 2] = PURPLE if on else BODY
            q[:] = 1 if on else 2
            v, u = np.mgrid[0:16, 0:16]
            out_ = dict(U=v == 0, D=v == 15, L=u == 0, R=u == 15, C=np.zeros((16, 16), bool))[k]
            side = (u == 0) | (u == 15) if k in 'UD' else (v == 0) | (v == 15) if k in 'LR' else out_
            q[out_ | side] = 2
            for cy, cx in ((0, 0), (0, 15), (15, 0), (15, 15)):
                if out_[cy, cx] and k != 'C':
                    q[cy, cx] = 3 if on else 1
            fg = 2 if on else 3
            if k == 'C':
                q[(np.hypot(u - 7.5, v - 7.5) < 4.2)] = 2 if on else 3
                q[(np.hypot(u - 7.5, v - 7.5) < 3)] = 1 if on else 2
            else:
                for i in range(4):
                    for d in range(-i, i + 2):
                        yy, xx = dict(U=(4 + i, 7 + d), D=(11 - i, 7 + d), L=(7 + d, 4 + i), R=(7 + d, 11 - i))[k]
                        q[yy, xx] = fg
        # buttons
        for k, (tx, ty) in dict(X=(17, 1), Y=(15, 3), A=(19, 3), B=(17, 5)).items():
            on = k in lit
            q = A[ty * 8:ty * 8 + 16, tx * 8:tx * 8 + 16]
            self.p[row + ty:row + ty + 2, col + tx:col + tx + 2] = PURPLE if on else BODY
            v, u = np.mgrid[0:16, 0:16] + .5
            d = np.hypot(u - 8, v - 8)
            q[:] = 3 if on else 1
            q[d <= 8.1] = 2
            q[d <= 7] = 1 if on else 3
            ink = 2
            for gy, r in enumerate(G[k]):
                for gx, c in enumerate(r):
                    if c == '#':
                        q[4 + gy, 5 + gx + (1 if k in 'XY' else 0)] = ink
            if on:
                for hx, hy in ((3, 5), (3, 4), (4, 3), (5, 2)):
                    q[hy, hx] = 3

    # ---- a gold key for the legend: the pad's own button, 13 pixels across, on 2 x 3 cells
    def key(self, k, col, row):
        x0, y0 = col * 8, row * 8 - 3
        self.p[row - 1:row + 2, col:col + 2] = YELLOW
        q = self.a[y0:y0 + 13, x0:x0 + 14]
        v, u = np.mgrid[0:13, 0:14]
        if k in 'ABXY':
            d = np.hypot(u - 6, v - 6)
            q[d < 6.9] = 2
            q[d < 5.7] = 1
            for gy, r in enumerate(G[k]):
                for gx, c in enumerate(r):
                    if c == '#':
                        q[3 + gy, 4 + gx] = 2
        else:
            arm = lambda e: ((np.abs(u - 6) <= 2 + e) & (np.abs(v - 6) <= 5 + e)) | ((np.abs(v - 6) <= 2 + e) & (np.abs(u - 6) <= 5 + e))
            q[arm(1)] = 2
            q[arm(0)] = 1
            q[np.hypot(u - 6, v - 6) < 1.3] = 2

    # ---- whose go it is: a snapshot pinned to the board, 6 x 6 cells, with a hole in it (the face is a sprite, and
    # behind it is the event itself: src/stands.s, face_open)
    def photo(self, col, row):
        for r in range(6):
            for c in range(6):
                fy, fx = r == 5, c == 5
                y, x = r in (0, 5), c in (0, 5)
                t = np.zeros((8, 8), np.uint8) if not (x or y) else np.array(PHOTO[0 if x and y else 1 if y else 2], np.uint8)
                self.a[(row + r) * 8:(row + r) * 8 + 8, (col + c) * 8:(col + c) * 8 + 8] = t[::-1 if fy else 1, ::-1 if fx else 1]
                self.p[row + r, col + c] = WHITE

    def pack(self):
        tiles, seen = [], {}
        m = np.zeros((26, 32), '<u2')
        for r in range(26):
            for c in range(32):
                if (r, c) in self.font:
                    m[r, c] = self.font[r, c]
                    continue
                t = self.a[r * 8:r * 8 + 8, c * 8:c * 8 + 8]
                if not t.any():
                    continue
                pal = self.p[r, c]
                if (t == 3).all() and pal not in (BODY, PURPLE, LAVENDER):
                    m[r, c] = 212 | ORANGE << 10 | 0x2000        # bare board: the font's own fill
                    continue
                for f in range(4):
                    b = t[::-1] if f & 2 else t
                    b = b[:, ::-1] if f & 1 else b
                    k = np.ascontiguousarray(b).tobytes()
                    if k in seen:
                        break
                else:
                    f, k = 0, np.ascontiguousarray(t).tobytes()
                    seen[k] = len(tiles)
                    tiles.append(t.copy())
                m[r, c] = (TILE0 + seen[k]) | pal << 10 | 0x2000 | (f & 1) << 14 | (f >> 1) << 15
        return tiles, m


# ---- the big letters every other board shares: 8 x 16, two tiles each, on the
# board's own colour; then the plank joints. They live where the signs do, so
# cards.s puts them back when a sign comes down.
BIG = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!'.,-&+?:_"


# a snapshot's white edge: a corner, a top, a left side; the rest are these turned over
PHOTO = [[[2 if x == 0 or y == 0 or (x == 7 and y == 7) else 1 for x in range(8)] for y in range(8)],
         [[2 if y in (0, 7) else 1 for x in range(8)] for y in range(8)],
         [[2 if x in (0, 7) else 1 for x in range(8)] for y in range(8)]]


def bigfont():
    from lettering import GLYPH
    tiles = []
    for ch in BIG:
        g = GLYPH[ch] if ch != '_' else np.array([[y > 7] * 6 for y in range(10)])
        a = np.full((16, 8), 3, np.uint8)
        x0 = (8 - g.shape[1]) // 2 if g.shape[1] < 7 else 0
        m = np.zeros((16, 8), bool)
        m[2:2 + len(g), x0:x0 + g.shape[1]] = g
        sh = np.zeros_like(m)
        for dy, dx in ((1, 0), (0, 1), (1, 1), (2, 0), (2, 1), (-1, 0), (0, -1)):
            q = np.zeros_like(m)
            q[max(dy, 0):16 + min(dy, 0), max(dx, 0):8 + min(dx, 0)] = m[max(-dy, 0):16 - max(dy, 0), max(-dx, 0):8 - max(dx, 0)]
            sh |= q
        a[sh] = 2
        a[m] = 1
        tiles += [a[:8], a[8:]]
    joint = len(tiles)
    rows = lambda *r: np.array([[int(c) for c in l] for l in r], np.uint8)
    B, L = '33333333', '22222222'
    edge = '21212333'
    tiles += [rows(B, B, B, L, B, B, B, B),                                    # a joint
              rows(B, B, B, L, B, '33322222', B, B), rows(B, B, B, L, B, L, B, B), rows(B, B, B, L, B, '22222333', B, B),   # with grain
              rows(*[edge] * 3, '21212222', *[edge] * 4), rows(*[edge[::-1]] * 3, '22221212', *[edge[::-1]] * 4)]            # at the frame
    # the ropes the boards hang by
    r = np.zeros((8, 8), np.uint8)
    for y in range(8):
        for k in range(-2, 3):
            r[y, 4 + k] = 2 if abs(k) == 2 or (y + k) % 4 == 0 else 1
    tiles.append(r)
    rope = len(tiles) - 1 + TILE0
    photo = len(tiles) + TILE0
    tiles += [np.array(t, np.uint8) for t in PHOTO]
    # where the grain runs, 32 columns of it (planks start anywhere in it)
    rng = np.random.default_rng(3)
    run = []
    while len(run) < 32:
        run += [0] * int(rng.integers(3, 8)) + [1] + [2] * int(rng.integers(0, 3)) + [3]
    run = run[:31] + [0]
    if len(tiles) > NTILES:
        raise SystemExit('big letters: %d tiles' % len(tiles))
    inc = ['; generated by tools/art_cards.py: the big letters', 'TXT_BIG = %d' % TILE0, 'TXT_JOINT = %d' % (TILE0 + joint), 'TXT_ROPE = %d' % rope, 'big_index:']
    ix = [BIG.find(chr(c)) for c in range(32, 96)]
    for i in range(0, 64, 16):
        inc.append('    .byte ' + ', '.join('$%02X' % (v & 255) for v in ix[i:i + 16]))
    inc += ['joint_run:', '    .byte ' + ', '.join('<(TXT_JOINT+%d)' % v for v in run)]
    out('photo.inc', b'TXT_PHOTO = %d\n' % photo)
    out('bigfont.inc', ('\n'.join(inc) + '\n').encode())
    out('bigfont.bin', b''.join(tile_bytes(list(t.ravel()), 2) for t in tiles).ljust(NTILES * 16, b'\0'))
    return len(tiles)


def goal(ev):
    s = open(os.path.join(SRC, 'card_%s.inc' % ev)).read()
    return re.search(r'%s_goal:\s*\.byte "([^"]*)"' % ev, s)[1]


def sign(ev):
    s = Sign(ev)
    s.board()
    s.big(NAME[ev], 2)
    g = goal(ev)
    s.say(g, (32 - len(g)) // 2, 5)
    s.pad(2, 7, ''.join(k for k, _ in KEYS[ev]))
    s.photo(24, 7)
    for i, (ks, word) in enumerate(KEYS[ev]):
        col, row = (3, 17)[i & 1] - (1 if len(word) > 10 and i & 1 else 0), 16 + i // 2 * 2
        if ks[0] in 'ABXY':
            for k in ks:
                s.key(k, col, row)
                col += 2
        else:
            s.key('+', col, row)
            col += 2
        s.say(word, col, row)
    return s


def preview(path, scale=3):
    from PIL import Image
    font = np.frombuffer(open(os.path.join(HERE, '..', 'build', 'txt_tiles.bin'), 'rb').read(), np.uint8).reshape(-1, 16)
    pal = np.array([[(90, 150, 200)] + [hexrgb(c) for c in CARD_PAL[k]] for k in range(8)], np.uint8)
    o = Image.new('RGB', (4 * (256 * scale + 6), 2 * (H * scale + 6)))
    for i, ev in enumerate(EVENTS):
        s = sign(ev)
        im = pal[np.repeat(np.repeat(s.p, 8, 0), 8, 1), s.a]
        for (r, c), w in s.font.items():
            t = font[w & 1023]
            for y in range(8):
                for x in range(8):
                    im[r * 8 + y, c * 8 + x] = pal[w >> 10 & 7, (t[y * 2] >> 7 - x & 1) | (t[y * 2 + 1] >> 7 - x & 1) << 1]
        print(ev, len(s.pack()[0]))
        o.paste(Image.fromarray(im).resize((256 * scale, H * scale), 0), (i % 4 * (256 * scale + 6), i // 4 * (H * scale + 6)))
    o.save(path)


def build():
    n, inc = [], []
    for ev in EVENTS:
        tiles, m = sign(ev).pack()
        if len(tiles) > NTILES:
            raise SystemExit('%s sign: %d tiles, room for %d' % (ev, len(tiles), NTILES))
        n.append(len(tiles))
        out('sign_%s.bin' % ev, m.tobytes() + b''.join(tile_bytes(list(t.ravel()), 2) for t in tiles).ljust(NTILES * 16, b'\0'))
    pal = []
    for k in range(8):
        pal += [(0, 0, 0)] + [hexrgb(c) for c in CARD_PAL[k]]
    out('sign_pal.bin', pal_bytes(pal))
    return 'tiles %s of %d, big letters %d' % (n, NTILES, bigfont())


if __name__ == '__main__':
    preview(sys.argv[1])
