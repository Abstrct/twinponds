"""The sign before every turn: one cedar board per event, drawn whole. The name
in big letters, the goal, and a SNES pad with a line from each button this event
uses to one word that says what it does. cards.s event_card lays it over the
scene and only writes what changes: who is up, the record, the medal lines, the
prompt.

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
# d-pad arms or a button -> one word, 7 letters at most (the details are coached during play)
KEYS = dict(
    badm={'LR': 'MOVE', 'X': 'DRINK', 'A': 'SWING', 'B': 'JUMP'},
    arch={'UDLR': 'AIM', 'A': 'SHOOT'},
    fire={'LR': 'WALK', 'A': 'ROAST', 'B': 'RABBITS'},
    kite={'LR': 'STEER', 'A': 'REEL IN', 'B': 'LET OUT'},
    penny={'LR': 'RUN', 'A': 'CHOMP', 'B': 'JUMP'},
    dive={'LR': 'SPIN', 'X': 'STAR', 'A': 'JUMP', 'B': 'TWIST', 'Y': 'PIKE'},
    sun={'UDLR': 'AIM', 'A': 'SQUIRT', 'B': 'RUB IN'})
TILE0, NTILES = 384, 128
W, H = 256, 208                                      # rows 0-25 of the text layer

BOARD, DARK, PAD = '#4c2a14', '#1c0e0c', '#d4d0dc'
WHITE, YELLOW, BODY, PURPLE, GREEN, GREY, ORANGE, LAVENDER = range(8)
CARD_PAL = {WHITE: ('#fcf4dc', DARK, BOARD), YELLOW: ('#fcd850', DARK, BOARD), GREEN: ('#a4e870', DARK, BOARD),
            GREY: (PAD, DARK, BOARD), ORANGE: ('#f09838', DARK, BOARD),
            BODY: (PAD, DARK, '#a098b4'), PURPLE: ('#fcd850', DARK, PAD), LAVENDER: ('#fcf4dc', DARK, DARK)}   # (the last: words on the dark panel)

# what a cell of the panel can hold: its palette, and which of that palette's colours each of these is
GOLD_, DARK_, PAD_, SHADE_, ORANGE_, BOARD_ = range(6)
MIX = [(PURPLE, {GOLD_: 1, DARK_: 2, PAD_: 3}), (BODY, {PAD_: 1, DARK_: 2, SHADE_: 3}), (ORANGE, {ORANGE_: 1, DARK_: 2, BOARD_: 3})]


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

    # ---- the pad on its dark panel (cells 2-29 x 7-18), and a line from each button to its word
    def controls(self, keys):
        k = np.full((H, W), -1)
        y, x = np.mgrid[0:H, 0:W] + .5
        lit = ''.join(keys)
        # the panel, let into the board
        x0, y0, x1, y1 = 16, 56, 240, 152
        cx, cy = np.clip(x, x0 + 6, x1 - 6), np.clip(y, y0 + 6, y1 - 6)
        d = 6 - np.hypot(x - cx, y - cy)
        d = np.where((x == cx) | (y == cy), np.minimum.reduce([x - x0, x1 - x, y - y0, y1 - y]), d)
        k[y0:y1, x0:x1] = BOARD_
        k[d > 0] = DARK_
        k[(d > 1) & (d <= 2)] = ORANGE_
        # the pad: two round ends, a bridge, and the shoulder buttons peeping over the top
        LX, RX, CY = 56, 128, 100
        lobe = lambda r: np.minimum(np.hypot(x - LX, y - CY), np.hypot(x - RX, y - CY)) <= r
        mid = (x > LX) & (x < RX)
        body = lambda e: lobe(29.6 - e) | mid & (y > CY - 26 + e) & (y < CY + 19 - e - 3 * np.cos((x - 92) / 36 * np.pi))
        sh = lambda e: (np.minimum(np.hypot(x - LX - 1, y - CY), np.hypot(x - RX + 1, y - CY)) <= 33.4 - e) & (y < CY - 20) & (
            np.abs(np.where(x < 92, x - LX - 1, x - RX + 1)) < 20 - e)
        k[sh(1)] = SHADE_
        k[body(0)] = DARK_
        k[body(1)] = PAD_
        for sx in (82, 95):                           # select and start
            for i, (l, r) in enumerate(((4, 7), (2, 8), (0, 7), (0, 5), (0, 2))):
                k[CY + 5 + i, sx + l:sx + r] = DARK_
        # the d-pad: each arm 16 square, the ones this event uses in gold
        for arm, (dx, dy) in dict(U=(0, -1), D=(0, 1), L=(-1, 0), R=(1, 0), C=(0, 0)).items():
            on = arm in lit or arm == 'C'
            q = k[CY - 8 + 16 * dy:CY + 8 + 16 * dy, LX - 8 + 16 * dx:LX + 8 + 16 * dx]
            v, u = np.mgrid[0:16, 0:16]
            q[:] = GOLD_ if on else DARK_
            if arm == 'C':
                r = np.hypot(u - 7.5, v - 7.5)
                q[r < 4.2] = DARK_
                q[r < 3] = GOLD_
                continue
            end = dict(U=v == 0, D=v == 15, L=u == 0, R=u == 15)[arm]
            side = (u == 0) | (u == 15) if dy else (v == 0) | (v == 15)
            q[end | side] = DARK_
            q[end & side] = PAD_
            for i in range(4):
                for e in range(-i, i + 2):
                    yy, xx = dict(U=(4 + i, 7 + e), D=(11 - i, 7 + e), L=(7 + e, 4 + i), R=(7 + e, 11 - i))[arm]
                    q[yy, xx] = DARK_ if on else SHADE_
        # the lines, gold with a dark edge where they cross the pad: straight across from X, A and B; round a corner
        # from the d-pad's left arm and from Y
        at = dict(X=(RX, CY - 16), Y=(RX - 16, CY), A=(RX + 16, CY), B=(RX, CY + 16))
        for ks, word in keys.items():
            bx, by = at.get(ks, (LX - 16, CY))
            if ks in ('X', 'A', 'B'):
                parts, col, row = [(bx, by - 1, 172, by + 1)], 22, by // 8
            else:
                parts, col, row = [(bx - 1, by, bx + 1, 141), (bx - 1, 139, bx + 12, 141)], (bx + 16) // 8, 17
            for e, c in ((1, DARK_), (0, GOLD_)):
                for ax, ay, zx, zy in parts:
                    if e:                             # (the edge only where it's on the pad)
                        q = k[ay - 1:zy + 1, ax - 1:zx + 1]
                        q[(q == PAD_) | (q == SHADE_)] = c
                    else:
                        k[ay:zy, ax:zx] = c
            self.say(word, col, row, LAVENDER)
        if 'L' in lit:                                # the arm sits on top of its line, and the buttons on theirs
            q = k[CY - 8:CY + 8, LX - 24:LX - 8]
            v, u = np.mgrid[0:16, 0:16]
            q[(v > 0) & (v < 15) & (u > 0)] = GOLD_
            q[(v == 15) & (u > 0)] = DARK_
            for i in range(4):
                for e in range(-i, i + 2):
                    q[7 + e, 4 + i] = DARK_
        for b, (bx, by) in at.items():
            on = b in lit
            q = k[by - 8:by + 8, bx - 8:bx + 8]
            v, u = np.mgrid[0:16, 0:16] + .5
            r = np.hypot(u - 8, v - 8)
            q[r <= 8.1] = DARK_
            q[r <= 7] = GOLD_ if on else SHADE_
            for gy, l in enumerate(G[b]):
                for gx, c in enumerate(l):
                    if c == '#':
                        q[4 + gy, 5 + gx + (1 if b in 'XY' else 0)] = DARK_
            if on:
                for hx, hy in ((3, 5), (3, 4), (4, 3), (5, 2)):
                    q[hy, hx] = PAD_
        # into cells of three colours
        for r in range(y0 // 8, y1 // 8):
            for c in range(x0 // 8, x1 // 8):
                q = k[r * 8:r * 8 + 8, c * 8:c * 8 + 8]
                has = set(np.unique(q).tolist())
                for pal, m in MIX:
                    if has <= set(m):
                        break
                else:
                    raise SystemExit('%s sign: cell %d,%d has %s' % (self.ev, c, r, has))
                self.p[r, c] = pal
                self.a[r * 8:r * 8 + 8, c * 8:c * 8 + 8] = np.vectorize(m.get)(q)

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
    s.controls(KEYS[ev])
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
