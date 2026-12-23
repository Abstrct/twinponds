"""Closing ceremony: bonfire night. BG2 the A-frame after dark, windows lit,
sparks and stars; BG1 the podium, sawn from a big spruce; sprites for the
champions, their medals, the fireworks and the bonfire."""
import math
import random
import numpy as np
from PIL import Image, ImageDraw
from snes import (TileSet, convert_bg, map_bytes, pal_bytes, hexrgb, snap,
                  out, preview, hdma_gradient, tile_bytes)
from scene import cabin
from px import fire
from paint import fit_tiles, reduce_tiles, convert, few_colours, split_fit, render as render_bg
from sprites import Sheet, render
import people as P
from art_menu import swap_tables


# podium step tops (ceremony.s STEP*_Y must match): 1st, 2nd, 3rd
STEP1_Y, STEP2_Y, STEP3_Y = 188, 196, 201


def rgb(h):
    return snap(hexrgb(h)) + (255,)


LOG = ['#180c1c', '#38182c', '#5c2c34', '#844838', '#b46c40', '#e09c58']


def bench(d, x0, x1, y, end):
    """a log to sit on, nine thick, lit from the fire; its sawn end is the one at x = end"""
    for v, c in enumerate((0, 3, 5, 4, 4, 3, 2, 2, 1, 0)):
        d.line([x0 + (v in (0, 9)), y + v, x1 - (v in (0, 9)), y + v], fill=LOG[c])
    for n, x in enumerate(range(x0 + 4, x1 - 5, 7)):
        d.line([x, y + 3 + n % 2 * 3, x + 3 + n % 2, y + 3 + n % 2 * 3], fill=LOG[2 - n % 2])
    d.ellipse([end - 3, y, end + 3, y + 9], fill=LOG[5], outline=LOG[0])
    d.ellipse([end - 1, y + 3, end + 1, y + 6], fill=LOG[3])
    d.line([end - 2, y + 7, end + 1, y + 8], fill=LOG[4])


RED = ['#180c1c', '#701828', '#a82830', '#d84038', '#f89058']


def armchair(im, x, by, face):
    """the campfire's red Adirondack (art_fire.py chair) in this light"""
    import art_fire as A
    from px import Canvas

    class Y:
        c = Canvas(256, 256, {'red': RED})
        yy, xx = np.mgrid[0:256, 0:256]
        a = np.full((256, 256), -1)

        def put(self, m, col, lv, z):
            self.a[m] = lv
    y, was = Y(), A.cast
    A.cast = lambda *a: None
    A.chair(y, x, by, face, 'red')
    A.cast = was
    p = np.array(im)
    lut = np.array([snap(hexrgb(c))[:3] for c in RED], np.uint8)
    p[y.a >= 0] = lut[y.a[y.a >= 0]]
    im.paste(Image.fromarray(p))


# Who's at the party: four places, three people who might be in each. The game (ceremony.s: crowd) has one who
# isn't playing, so nobody claps for themself. All 24 get asked, sooner or later.
SEATS = (('k cheer', 58, 181, True, None), ('c happy', 200, 183, False, (184, 207, 175, 207)), ('g sing', 25, 187, False, (5, 31, 178, 5)), ('l laugh', 232, 187, True, 'chair'))
GUESTS = 6


def guest(role, v):
    import art_fire as A
    return A.CREW[role][v]


def company(im, v=0, only=None):
    """the campfire's own regulars (art_fire.py) came to the party: a pair at each fire"""
    import art_fire as A
    arm = A.seat_arm
    d = ImageDraw.Draw(im)
    for who, x, y, flip, seat in SEATS:
        if only is not None and who != only:
            continue
        A.seat_arm = arm if seat == 'chair' else lambda *a: None
        pal, pics = A._friend((guest(who[0], v), who[0]))
        A.seat_arm = arm
        k = [n for r, n, _ in A.GANG if r == who[0]].index(who[2:])
        q = A.ix_rgba(pics[k].astype(int), pal)
        if flip:
            q = q.transpose(Image.FLIP_LEFT_RIGHT)
        if seat == 'chair':
            armchair(im, x, y, -1 if flip else 1)
            d = ImageDraw.Draw(im)
        elif seat:
            x0, x1, top, end = seat
            d.line([x0 - 1, top + 10, x1 + 2, top + 10], fill=LOG[1])
            d.line([x0 + 1, top + 11, x1 + 4, top + 11], fill=LOG[2])
            bench(d, x0, x1, top, end)
        im.paste(q, (x - 16, y - 48), q)


DOGS = (
    # black and tan, a red scarf, the fire at their back (left of the stumps)
    (dict(K='#140c1c', d='#38182c', L='#844838', t='#e09c58', w='#f8d090', r='#e04020', R='#902030', p='#e86878'), 72, 203, False, '''
.........KK...KK..........
........KtdK.KtdK.........
........KtddKKtddK........
.......KLddddddddK........
.......KLdddddddddK.......
......KLddddtddddddK......
......KLdddddwKdddttKK....
......KLdddddKKddtttttKK..
......KLddddddddttttttKKK.
......KLdddddddttttttttKK.
.......KdddddddtttKKKKK...
.......KLddddddttKppK.....
......KrRRRRRRRRRKppK.....
.....KLrrrrrrrrrrrKK......
.....KLdrrRrrrrrrrK.......
....KLdddrrRrrrrddK.......
....KLddddrrRrrdtdK.......
...KLddddddrrrdttdK.......
...KLdddddddrddttdK.......
..KLdddddddddddttdK.......
..KLddddddKddddtttK.......
.KLddddddddKdddKttK.......
.KLdddddddddKddKttK.......
KKLddddddddddKdKttK.......
KLKLdddddddddKdKttK.......
KLdKdddddddddKdKttKK......
.KLdKKtttttttKKKttttK.....
..KKKKKKKKKKKKKKKKKKK.....
'''),
    # golden, a blue one (right of them, turned round)
    (dict(K='#140c1c', g='#c88850', h='#f8d090', e='#844838', f='#b46c40', w='#f8f8c0', b='#5880c0', B='#38507c', p='#e86878'), 187, 206, True, '''
........KKKKKKK...........
......KKhhgggggKK.........
.....KhhggggggggK.........
....KKKhgggggggggK........
...KeeeKggggggggggK.......
...KeefeKgggggggggK.......
...KeefeKgggggwKgghKKK....
...KeeffKgggggKKghhhhhKK..
...KeeefKgggggggghhhhhKKK.
...KeeeeKggggggghhhhhhhKK.
....KeeeKgggggghhhKKKKK...
....KeeKgggggggghKppK.....
.....KKbBBBBBBBBBKppK.....
.....KhbbbbbbbbbbbKK......
....KhggbbBbbbbbbbK.......
....KhgggbbBbbbbhhK.......
...KhgggggbbBbbhhhhK......
...KhggggggbbbhhhhgK......
..KhggggggggbghhhhgK......
..KhgggggggggghhhggK......
.KhggggggKgggghhhhK.......
.KhggggggggKgggKhhK.......
KKhgggggggggKggKhhK.......
KeKhgggggggggKgKhhK.......
KeeKhggggggggKgKhhK.......
KheeKggggggggKgKhhKK......
.KheKKhhhhhhhKKKhhhhK.....
..KKKKKKKKKKKKKKKKKKK.....
'''),
)


def dogs(im):
    """sitting nicely, for once: eyes on the champion"""
    for pal, x, y, flip, art in DOGS:
        rows = art.strip().split('\n')
        q = Image.new('RGBA', (max(map(len, rows)), len(rows)))
        for v, r in enumerate(rows):
            for u, c in enumerate(r):
                if c in pal:
                    q.putpixel((u, v), rgb(pal[c]))
        q = q.crop(q.getbbox())
        if flip:
            q = q.transpose(Image.FLIP_LEFT_RIGHT)
        im.paste(q, (x - q.width // 2, y - q.height), q)


def square(v=0, only=None):
    """256x256 night scene, opaque."""
    im = Image.new('RGB', (256, 256), (10, 12, 26))
    im.paste(cabin(256, 224, 168, 'night', chairs=False, moon=(30, 70)), (0, 0))
    a = np.asarray(im, float)
    y = np.arange(256)[:, None, None]
    x = np.arange(256)[None, :, None]
    # two fires: pools of warm light in four steps, their edges broken into
    # streaks on the ground so they never read as circles
    R = random.Random(9)
    streak = np.zeros((256, 256))
    for yy in range(256):
        xx = 0
        while xx < 256:
            ln = R.randrange(5, 22)
            streak[yy, xx:xx + ln] = R.uniform(-1, 1)
            xx += ln
    lit = np.zeros((256, 256))
    X, Y = x[..., 0], y[..., 0]
    for fx, fy in ((36, 200), (220, 200)):
        ground = np.hypot(X - fx, (Y - fy) * 2.5) + streak * 11
        wall = np.hypot(X - fx, (Y - fy) * .95) + streak * 3
        d = np.where(Y > 174, ground, wall)
        lit = np.maximum(lit, np.where(d < 26, 4, np.where(d < 48, 3, np.where(d < 78, 2, np.where(d < 112, 1, 0)))) * np.where(Y > 174, 1, .8))
    lum = (a @ np.array([.3, .59, .11]))[..., None]
    k = lit[..., None] / 4
    a = a * (1 + k * np.array([.95, .5, .10])) + lum * k * np.array([.35, .14, 0]) + k * np.array([22, 8, 0])
    a = np.round(a / 8) * 8
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    # the A-frame's shingles keep one colour from the eave to the peak (the pool of
    # firelight ended half way up, and the console's palettes made a seam of it)
    roof = Image.new('1', im.size)
    ImageDraw.Draw(roof).polygon([(174, 94), (194, 97), (231, 166), (198, 166)], fill=1)
    a, roof = np.array(im), np.array(roof)
    for c, n in (((32, 32, 64), (48, 40, 64)), ((24, 16, 40), (32, 24, 40))):
        a[roof & (a == c).all(-1)] = n
    im = Image.fromarray(a)
    company(im, v, only)
    d = ImageDraw.Draw(im)
    # fire rings: stones back to front, lit on the side that faces the flames
    for fx in (36, 220):
        d.ellipse([fx - 19, 199, fx + 19, 211], fill=(40, 16, 24))
        d.ellipse([fx - 15, 201, fx + 15, 209], fill=(120, 40, 24))
        d.ellipse([fx - 10, 203, fx + 10, 208], fill=(224, 96, 32))
        ring = sorted(range(12), key=lambda q: math.sin(q * math.pi / 6 + .2))
        for q in ring:
            t = q * math.pi / 6 + .2
            px, py = fx + 22 * math.cos(t), 205 + 8 * math.sin(t)
            rx, ry = 4 + (q * 5 % 3) * .5, 3 + (q * 7 % 2) * .6 + (math.sin(t) > .3)
            d.ellipse([px - rx - 1, py - ry - 1, px + rx + 1, py + ry + 1], fill=(28, 16, 32))
            d.ellipse([px - rx, py - ry, px + rx, py + ry], fill=(88, 64, 80))
            d.ellipse([px - rx + 1, py - ry, px + rx - 1, py + ry - 2], fill=(136, 100, 100))
            ix = -1 if math.cos(t) > 0 else 1
            hot = (240, 160, 96) if math.sin(t) < .3 else (184, 120, 104)
            d.line([px + ix * (rx - 2), py - ry + 1, px + ix * (rx - 1), py + 1], fill=hot)
            d.line([px - 1, py - ry, px + 1, py - ry], fill=hot)
    dogs(im)
    return im


NUM35 = {
    '1': ['.#.', '##.', '.#.', '.#.', '###'],
    '2': ['##.', '..#', '.#.', '#..', '###'],
    '3': ['##.', '..#', '.#.', '..#', '##.'],
}


STUMP = ['#000000', '#180c1c', '#38182c', '#5c2c34', '#844838', '#b46c40', '#e09c58', '#f8d090', '#c88850', '#a02028']
FLAME = ['#902030', '#e04020', '#f88820', '#f8c838', '#f8f8c0']          # palette entries 10-14
FIRE_W, FIRE_H, FIRE_N = 40, 40, 8


def podium(wide=False):
    """the 2-1-3 podium, three sawn stumps lit from both fires; wide=True: one
    long log for a mass tie (five or more co-champions: ceremony.s swaps in
    its rows 23-27)"""
    A = np.zeros((256, 256), int)
    blocks = ((78, 178, STEP1_Y, '1'),) if wide else ((79, 112, STEP2_Y, '2'), (144, 177, STEP3_Y, '3'), (110, 146, STEP1_Y, '1'))
    for x0, x1, y0, n in blocks:
        w = x1 - x0
        cx = (x0 + x1 - 1) / 2
        ry = 4.4
        for x in range(x0, x1):
            u = (x - cx) / (w / 2)
            dip = ry * math.sqrt(max(0, 1 - u * u))
            for y in range(y0, 224):
                if y > y0 - 1 + dip * .2:
                    # bark: fire on both sides, night in the middle; furrows
                    e = abs(u)
                    v = 6 if e > .93 else 5 if e > .8 else 4 if e > .58 else 3
                    fur = (x * 7 + (y // 7) * 3) % 6
                    if fur == 0:
                        v = max(2, v - 2)
                    elif fur == 1 and (y * 3 + x) % 11 < 6:
                        v = min(6, v + 1)
                    if y < y0 + dip + 3:
                        v = max(2, v - 1)             # shadow under the sawn lip
                    A[y, x] = v
            for y in range(int(math.ceil(y0 - dip * .55)), int(y0 + dip) + 1):   # the top
                q = math.hypot(u, (y - y0) / ry)
                r = q * w / 2
                A[y, x] = 5 if q > .93 else 7 if (r + 1.2) % 5 > 1.4 or q < .1 else 8
        for y in range(y0 - 3, 224):
            for x in (x0 - 1, x1):
                if A[y, x] == 0 and y > y0 + 1:
                    A[y, x] = 1
        # number: a pale axe-cut blaze, the figure burnt in
        c = int(cx) + {'1': 0, '2': -7, '3': 4}[n]          # (PRESS A goes between them)
        for y in range(y0 + 3, min(224, y0 + 16)):
            for x in range(c - 6, c + 8):
                if not ((y in (y0 + 3, y0 + 15)) and (x in (c - 6, c + 7))):
                    A[y, x] = 7 if x < c + 6 and y < y0 + 15 else 6
        for gy, row in enumerate(NUM35[n]):
            for gx, v in enumerate(row):
                if v == '#':
                    for a, b in ((0, 0), (1, 0), (0, 1), (1, 1)):
                        A[min(223, y0 + 4 + gy * 2 + b), c - 2 + gx * 2 + a] = 9 if n == '1' else 2
    P = np.array([hexrgb(c) for c in STUMP], np.uint8)
    return Image.fromarray(np.dstack([snap_all(P[A]), np.where(A > 0, 255, 0).astype(np.uint8)]))


def snap_all(a):
    u, inv = np.unique(a.reshape(-1, 3), axis=0, return_inverse=True)
    return np.array([snap(tuple(int(v) for v in c)) for c in u], np.uint8)[inv.reshape(-1)].reshape(a.shape)


def flame_tiles():
    """every frame's 5x5 tiles (palette entries 10-14), row by row"""
    out_ = []
    for k in range(FIRE_N):
        f = fire(FIRE_W, FIRE_H, k, FIRE_N)
        out_.append([[int(v) + 9 if v else 0 for v in f[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8].reshape(-1)] for ty in range(5) for tx in range(5)])
    return out_


FIRE = [
    ['#000000', '#101018', '#f83838', '#f8c020', '#fff0c0'],
    ['#000000', '#101018', '#38d8f8', '#68f878', '#e8fff8'],
    ['#000000', '#101018', '#f868c8', '#c888f8', '#ffffff'],
]


# Ceremony sprites all use the athletes' palettes (player_palette: index 5
# jersey, 6 shade, 7 trim, 10 white, 12/13 yellow, 14/15 grey, 1 outline),
# so each firework bursts in a champion's sponsor colours and eight athletes
# can share the eight sprite palettes.
# medal (8x11, top at the shoulders): a white ribbon with dark edges down the
# jersey to one solid disc, lit from the top left, in a dark rim, so gold still
# reads on a yellow jersey and silver on a white one
MEDAL_ROWS = ['1w1..1w1', '.1w11w1.', '.11ww11.', '..1111..', '.1hhff1.', '1hwhfff1',
              '1hhfffs1', '1fffffs1', '1ffffss1', '.1fsss1.', '..1111..']


def burst(d, cx, cy, rays, r0, r1, cols, step=1.0, droop=0.0):
    for a in range(0, 360, 360 // rays):
        for k, r in enumerate(range(r0, r1 + 1)):
            x = cx + r * math.cos(math.radians(a))
            y = cy + r * math.sin(math.radians(a)) + droop * (r - r0) ** 2 / max(1, r1 - r0)
            col = cols[min(len(cols) - 1, k * len(cols) // (r1 - r0 + 1))]
            d.point((round(x), round(y)), fill=col)



def fireworks():
    """Four moments of a big willow burst, 64x64 with the heart at (32, 26): the
    left half drawn (32x64), the right half its mirror (cer_fw.bin, sprite tiles
    384-511). Every spark is thrown with its own speed, then the air stops it and
    it falls: the arms are never even and all of them droop."""
    R = random.Random(11)
    H, W = 64, 128
    a = np.zeros((H, W), np.uint8)
    sparks = [(math.radians(90 + t + R.uniform(-5, 5)), R.uniform(.74, 1.06)) for t in range(3, 180, 12)]
    core = [(math.radians(90 + t + R.uniform(-9, 9)), R.uniform(.30, .52)) for t in range(8, 180, 21)]

    def at(s, t):
        an, v = s
        r = 29 * v * (1 - math.exp(-2.1 * t))
        return 31.5 + r * math.cos(an), 26 - r * math.sin(an) + 3.1 * t * t

    def dot(k, x, y, c, over=True):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < 32 and 0 <= y < H and (over or not a[y, k * 32 + x]):
            a[y, k * 32 + x] = c

    def trail(k, s, t0, t1, cols, gap=0, n=0):
        m = 60
        for i in range(m + 1):
            u = i / m
            if gap and (i // 4 + n) % gap:
                continue
            x, y = at(s, t0 + (t1 - t0) * u)
            dot(k, x, y, cols[min(len(cols) - 1, int(u * len(cols)))])
    for n, s in enumerate(core):                                   # the inside of it
        trail(0, s, .12, .95, [5, 5, 5, 12])
        trail(1, s, .7, 1.7, [6, 5, 5, 7], 2, n)
    for n, s in enumerate(sparks):
        trail(0, s, .10, .95, [5, 5, 5, 7, 12, 10])
        x, y = at(s, .97)
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1))[:4 if n % 2 else 2]:
            dot(0, x + dx, y + dy, 10)
        trail(1, s, .55, 1.7, [6, 5, 5, 5, 7, 12])
        x, y = at(s, 1.72)
        dot(1, x, y, 10), dot(1, x, y + 1, 12)
        trail(2, s, 1.2, 2.35, [5, 5, 5, 7, 7], 2, n)
        x, y = at(s, 2.4)
        dot(2, x, y, 10 if n % 3 == 0 else 12)
        for t, c in ((2.2, 6), (2.55, 5), (2.8, 12 if n % 3 == 1 else 7)):
            if (n + int(t * 10)) % 2 or t > 2.7:
                x, y = at(s, t)
                dot(3, x + R.uniform(-.8, .8), y, c)
    for y in range(20, 33):                                         # the flash at the heart
        for x in range(24, 32):
            r = math.hypot(x - 31.5, y - 26)
            if r < 3.4:
                a[y, x] = 10
            elif r < 5.2 and (x + y) % 2:
                a[y, x] = 12
    tiles = b''.join(tile_bytes([int(v) for v in a[ty:ty + 8, tx:tx + 8].reshape(-1)], 4) for ty in range(0, H, 8) for tx in range(0, W, 8))
    out('cer_fw.bin', tiles)
    meta = ''
    for k in range(4):
        meta += 'MS_FWB%d_BASE = 384\nms_fwb%d:\n' % (k, k)
        for fl in (0, 1):
            for py in range(0, H, 16):
                for px_ in (0, 16):
                    if a[py:py + 16, k * 32 + px_:k * 32 + px_ + 16].any():
                        dx = px_ - 32 if not fl else 16 - px_
                        meta += '    .byte $%02X, $%02X, $%02X, $%02X, 1\n' % (dx & 255, (py - 26) & 255, py // 8 * 16 + k * 4 + px_ // 8, fl << 6)
        meta += '    .byte $80\n'
    return meta, a


def build_sprites():
    """odds and ends: fireworks and the medal (the people are tools/stands.py's)"""
    sh = Sheet(48)
    d = sh.draw()
    # rising rocket 8x8 at (32,0): white head, yellow trail
    d.point((35, 1), fill=10)
    d.point((35, 2), fill=12)
    d.point((35, 4), fill=13)
    d.point((35, 6), fill=13)
    # the medal, 8x16 at (32,8): gold, or whatever the palette says (ceremony.s metal)
    for (mx, my, face, shade, hi) in ((32, 8, 12, 13, 10),):
        for yy, row in enumerate(MEDAL_ROWS):
            for xx, ch in enumerate(row):
                c = {'w': 10, '1': 1, 'f': face, 's': shade, 'h': hi}.get(ch)
                if c is not None:
                    d.point((mx + xx, my + yy), fill=c)
    # half the shadow of somebody in the air, 8x8 at (40,0)
    d.line([(43, 0), (47, 0)], fill=1); d.line([(42, 1), (47, 1)], fill=1)
    # small burst 16x16 at (48,0)
    burst(d, 55.5, 7.5, 8, 2, 5, [10, 5])
    d.point((55, 7), fill=10)
    # A chrysanthemum the size of a house: one quarter of it is drawn (heart in
    # the bottom right corner) and flipped round. It opens, hangs, burns out
    # from the inside.
    R = random.Random(4)
    rays = [(a + R.uniform(-1.5, 1.5), R.uniform(.80, 1.0)) for a in (3, 14, 25, 36, 48, 60, 71, 82)]
    def quarter(ox, oy, size, stage):
        c = size - .5
        def dot(r, a, col):
            x, y = c - r * math.cos(math.radians(a)), c - r * math.sin(math.radians(a))
            if 0 <= round(x) < size and 0 <= round(y) < size:
                d.point((ox + round(x), oy + round(y)), fill=col)
        full = size - 1.5
        for n, (a, q) in enumerate(rays):
            tip = full * q
            for k in range(int(tip * 2) + 1):
                r = k / 2
                u = r / tip
                if stage == 0:                            # opening: all light
                    dot(r, a, 10 if u > .7 or u < .4 else 12)
                elif stage == 1:
                    if u > .12:
                        dot(r, a, 10 if u > .90 else 12 if u > .78 else 5 if u > .34 else 7 if (k + n) % 3 else 5)
                    if u > .84:                           # a bright head on every needle
                        dot(r, a + 2.2, 10 if u > .92 else 12)
                elif u > .5 and (k // 2 + n) % 3:         # burning out
                    dot(r, a, 10 if u > .95 and n % 2 else 5 if u > .62 else 7)
            if stage == 1:                                # short ones between
                b = a + 5.5
                for k in range(int(tip * .56 * 2)):
                    r = k / 2
                    if r > tip * .3:
                        dot(r, b, 13 if r < tip * .48 else 12)
            elif stage == 2:
                dot(tip * .62, a + 5.5, 7)
                dot(tip * .80, a + 4, 13)
        if stage < 2:
            for y in range(size - (4 if stage else 5), size):
                for x in range(size - (4 if stage else 5), size):
                    if math.hypot(x - c, y - c) < (3.6 if stage else 4.6):
                        d.point((ox + x, oy + y), fill=10)
    quarter(96, 32, 16, 0)
    quarter(64, 0, 32, 1)
    quarter(96, 0, 32, 2)
    rays = [(a + R.uniform(-5, 5), R.uniform(.82, 1.0)) for a in range(0, 360, 20)]
    # the last of it: embers falling where the needles were
    for n, (a, q) in enumerate(rays):
        x = 79.5 + 15 * q * math.cos(math.radians(a))
        y = 40 + 7 * math.sin(math.radians(a)) + (n * 5 % 3)
        d.point((round(x), min(47, round(y))), fill=7 if n % 3 else 5)
        if n % 2:
            d.point((round(x), min(47, round(y) - 2)), fill=6)
    sh.obj('rocket', 32, 0, 8, 8)
    sh.obj('medal_g', 32, 8, 8, 16, 4, 0)
    sh.obj('fw1', 48, 0, 16, 16)
    out('cer_spr.bin', sh.tiles())
    with open('build/cer_meta.inc', 'w') as f:
        f.write(sh.meta_inc())
        for name, x, y, w in (('fwq', 96, 32, 16), ('fw2', 64, 0, 32), ('fw3', 96, 0, 32)):
            f.write('MS_%s_BASE = %d\nms_%s:\n' % (name.upper(), y // 8 * 16 + x // 8, name))
            for fl in range(4):
                for py in range(0, w, 16):
                    for px_ in range(0, w, 16):
                        if sh._empty(x + px_, y + py, 16, 16):
                            continue
                        dx = px_ - w if not fl & 1 else w - 16 - px_
                        dy = py - w if not fl & 2 else w - 16 - py
                        f.write('    .byte $%02X, $%02X, $%02X, $%02X, 1\n' % (dx & 255, dy & 255, py // 8 * 16 + px_ // 8, fl << 6))
            f.write('    .byte $80\n')
        f.write(fireworks()[0])
        f.write('MS_FW4_BASE = %d\nms_fw4:\n' % (32 // 8 * 16 + 64 // 8))
        for dx, dy, t, fl in ((-32, 2, 0, 0), (-16, -4, 2, 0), (0, -2, 2, 1), (16, 3, 0, 1)):
            f.write('    .byte $%02X, $%02X, $%02X, $%02X, 1\n' % (dx & 255, dy & 255, t, fl << 6))
        f.write('    .byte $80\n')
    data = bytearray()
    for p in FIRE:
        data += pal_bytes([hexrgb(c) for c in p], 16)
    out('cer_spr_pal.bin', data)       # (unused since the athlete palettes took over)
    return sh


WIN_Y1 = 128


def roof_window():
    """cer_win.bin: an HDMA table for the two windows, a line at a time: the house against the sky down to
    WIN_Y1, off the drawing's own materials. Fireworks are cut out inside it (ceremony.s), so
    they go up behind the ridge and the gable to the pixel."""
    _, c, _ = cabin(256, 224, 168, 'night', chairs=False, moon=(30, 70), layer='arr')
    m = np.isin(c.mat, [c.m(n) for n in ('wood', 'rust', 'roof', 'glass', 'white')])
    rows, top = [], None
    for y in range(80, WIN_Y1):
        xs = np.where(m[y])[0]
        spans = []
        for x in xs:
            if spans and x - spans[-1][1] <= 9:
                spans[-1][1] = int(x)
            else:
                spans.append([int(x), int(x)])
        spans = [s for s in spans if s[1] - s[0] > 2]
        while len(spans) > 2:                   # the two nearest are one
            k = min(range(len(spans) - 1), key=lambda i: spans[i + 1][0] - spans[i][1])
            spans[k:k + 2] = [[spans[k][0], spans[k + 1][1]]]
        rows.append(bytes(v for s in (spans + [[1, 0]] * 2)[:2] for v in s))
    off = bytes((1, 0, 1, 0))
    for name, up in (('cer_win.bin', 0), ('cer_snapw.bin', SNAP_DY)):      # (the print is the same evening, higher)
        out(name, bytes((79 - up,)) + off + bytes((0x80 | len(rows),)) + b''.join(rows) + bytes((1,)) + off + b'\0')


SNAP_DY = 32
# the paper of the print: its edge along the picture's top, its left side and
# their corner (flipped for the others), 2 = the shadow line, 3 = paper
PAPER = [['33333333'] * 7 + ['22222222'], ['33333332'] * 8, ['33333333'] * 7 + ['33333332']]


def crowded(extra=10, tries=400):
    """the night and everybody who might be at it -> palette numbers and palettes of the scene, the cells each seat's
    person is in, and what's in those cells for each guest"""
    im = [np.asarray(square(v)) for v in range(GUESTS)]
    cells = lambda p, q: (p != q).any(-1).reshape(32, 8, 32, 8).any((1, 3))
    seats = []
    for s in SEATS:
        one = [np.asarray(square(v, s[0])) for v in range(GUESTS)]
        seats.append(np.any([cells(one[0], a) for a in one[1:]], 0))
    assert max(sum(m.astype(int) for m in seats).flat) == 1, 'two of them in one tile'
    cols = np.flatnonzero(np.any(seats, (0, 1)))
    wide = np.concatenate([im[0]] + [np.concatenate([a[:, c * 8:c * 8 + 8] for c in cols], 1) for a in im[1:]], 1).copy()
    # the night's own colours first, and only a few more for what they've all got on
    wide[:, :256] = base = np.asarray(few_colours(Image.fromarray(im[0]), 70))
    u, inv, n = np.unique(wide[:, 256:].reshape(-1, 3), axis=0, return_inverse=True, return_counts=True)
    have = list(np.unique(base.reshape(-1, 3), axis=0).astype(float))
    far = lambda: (((u[:, None] - np.array(have)[None]) * (.55, .8, .4)) ** 2).sum(-1)
    for _ in range(extra):
        have.append(u[(far().min(1) * n ** .6).argmax()].astype(float))
    wide[:, 256:] = np.array(have)[far().argmin(1)][inv.reshape(-1)].reshape(wide[:, 256:].shape)
    ix, lab, pals, gap = split_fit(Image.fromarray(wide), 5, 2, (20,), tries=tries)
    who = []
    for v in range(GUESTS):
        a, b = ix[:, :256].copy(), lab[:, :32].copy()
        for k, c in enumerate(cols if v else ()):
            x = 32 + (v - 1) * len(cols) + k
            a[:, c * 8:c * 8 + 8], b[:, c] = ix[:, x * 8:x * 8 + 8], lab[:, x]
        who.append((a, b))
    return ix[:, :256].copy(), lab[:, :32].copy(), pals, gap, seats, who


def build():
    fg = podium()
    # seven palettes on five slots: the last two change colours over lines
    # GAP..GAP+15, where only the other three are used (ceremony.s, HDMA 5+6)
    ix, lab, pals7, gap, seats, who = crowded()
    taken = np.any(seats, 0)
    for y, x in zip(*np.nonzero(taken)):         # (the guests' tiles are their own)
        ix[y * 8:y * 8 + 8, x * 8:x * 8 + 8], lab[y, x] = 1, 0
    ix = reduce_tiles(ix, lab, pals7, 800)
    full = render_bg(ix, lab, pals7)
    t0, t1 = swap_tables([(0, [(6, pals7[3]), (7, pals7[4])]), (gap * 8 + 1, [(6, pals7[5]), (7, pals7[6])])])
    out('cer_hdma0.bin', t0)
    out('cer_hdma1.bin', t1)
    # the keepsake print (ceremony.s snapshot): the same evening, SNAP_DY lines up
    t0, t1 = swap_tables([(gap * 8 + 1 - SNAP_DY, [(6, pals7[5]), (7, pals7[6])])])
    out('cer_snap0.bin', t0)
    out('cer_snap1.bin', t1)
    out('cer_paper.bin', b''.join(tile_bytes([int(c) for r in t for c in r], 2) for t in PAPER))
    lab, pals2 = np.where(lab >= 5, lab - 2, lab), pals7[:5]
    fpal = [(0, 0, 0)] + [snap(hexrgb(c)) for c in STUMP[1:] + FLAME]
    pals = [fpal] + pals2
    ts = TileSet(4)
    m2 = convert(ix, lab, 3, ts)
    # the fireworks go up behind the cabin (sprites under this layer's priority tiles)
    house = Image.new('L', (256, 256))
    ImageDraw.Draw(house).polygon([(38, 143), (68, 108), (90, 117), (152, 119), (168, 88), (173, 88), (177, 95), (194, 97), (212, 132), (243, 142), (243, 168), (38, 168)], fill=255)
    cover = np.asarray(house).reshape(32, 8, 32, 8).mean((1, 3)) > 130
    cover[:WIN_Y1 // 8] = False                 # up there the roofline itself cuts them (roof_window)
    cover[17:, 5:27] = False                    # and down here somebody's jumping up in front of the porch
    # the guests: a seat's cells, their tiles one after another, and what goes in both for each person (ceremony.s crowd)
    cell = lambda a, y, x: tile_bytes(a[y * 8:y * 8 + 8, x * 8:x * 8 + 8].reshape(-1).tolist(), 4)
    data = bytearray()
    head, rows = [], []
    for (name, *_), m in zip(SEATS, seats):
        at = list(zip(*np.nonzero(m)))
        first = ts.base + len(ts.tiles)
        for y, x in at:
            ts.tiles.append([0] * 64)
            m2[y][x] = first + at.index((y, x)) | 3 << 10
        head.append('    .word $%04X, %d, %d' % (first, len(at), len(data)))
        for y, x in at:
            data += int(y * 32 + x).to_bytes(2, 'little')
        for a, b in who:
            data += b''.join((first + k | 3 + int(b[y, x] - 2 * (b[y, x] >= 5)) << 10 | (0x2000 if cover[y, x] else 0)).to_bytes(2, 'little') for k, (y, x) in enumerate(at))
            data += b''.join(cell(a, y, x) for y, x in at)
        rows += [guest(name[0], v) for v in range(GUESTS)]
    out('cer_guests.bin', bytes(data))
    with open('build/cer_guests.inc', 'w') as f:
        f.write('GUESTS = %d\n; a seat: first tile, how many, where its things start in cer_guests\nseat_tab:\n%s\n; and who might be in it\nseat_who:\n    .byte %s\n' % (GUESTS, '\n'.join(head), ', '.join(map(str, rows))))
    roof_window()
    m2 = [[w | (0x2000 if cover[y, x] else 0) for x, w in enumerate(r)] for y, r in enumerate(m2)]
    m1 = convert_bg(fg, [fpal], 2, ts, priority=True)
    mw = convert_bg(podium(wide=True), [fpal], 2, ts, priority=True)
    # the fires: 25 tiles both share, rewritten every few frames (ceremony.s)
    fl = flame_tiles()
    base = len(ts)
    for ty in range(5):
        for tx in range(5):
            w = (base + ty * 5 + tx) | 2 << 10 | 0x2000
            m1[21 + ty][2 + tx] = w
            m1[21 + ty][25 + 4 - tx] = w + 25 | 0x4000        # (tiles of its own: it burns out of step)
            mw[21 + ty][2 + tx], mw[21 + ty][25 + 4 - tx] = w, w + 25 | 0x4000
    out('cer_tiles.bin', ts.data() + b''.join(tile_bytes(t, 4) for q in (0, 3) for t in fl[q]))
    out('cer_fire.bin', b''.join(tile_bytes(t, 4) for f in fl for t in f))
    with open('build/cer_fire.inc', 'w') as f:
        f.write('CER_FIRE_TILE = %d\nCER_FIRE_N = %d\n' % (base, FIRE_N))
    assert base + 50 <= 1024, base
    out('cer_bg1w.bin', map_bytes(mw)[:2048])
    out('cer_bg1.bin', map_bytes(m1)[:2048])
    out('cer_bg2.bin', map_bytes(m2)[:2048])
    data = bytearray()
    for p in pals:
        data += pal_bytes(p, 16)
    data += bytes(32 * (6 - len(pals)))
    out('cer_pal.bin', data)
    hdma_gradient([(0, '#080820'), (80, '#201848'), (150, '#482860')], 'cer_sky.bin')
    hdma_gradient([(-SNAP_DY, '#080820'), (80 - SNAP_DY, '#201848'), (150 - SNAP_DY, '#482860')], 'cer_snaps.bin')
    sh = build_sprites()
    view = Image.new('RGBA', (256, 224), rgb('#201848'))
    view.alpha_composite(full.crop((0, 0, 256, 224)))
    view.alpha_composite(fg.crop((0, 0, 256, 224)))
    for q, fx in ((0, 16), (3, 200)):
        f = np.array(fl[q]).reshape(5, 5, 8, 8).swapaxes(1, 2).reshape(40, 40)
        im = np.dstack([np.array(fpal, np.uint8)[f], np.where(f > 0, 255, 0).astype(np.uint8)])
        view.alpha_composite(Image.fromarray(im if fx == 16 else im[:, ::-1].copy()), (fx, 168))
    for kind, k, x, y, pal, mx in ((0, 2, 128, STEP1_Y - 8, P.ATHLETE, 32), (1, 1, 96, STEP2_Y, P.CROWD[1], 40), (2, 1, 160, STEP3_Y, P.CROWD[2], 48)):
        view.alpha_composite(render(sh, (k * 32, 48 + kind * 48, 32, 48), pal), (x - 16, y - 46))
        view.alpha_composite(render(sh, (mx, 16 if mx == 48 else 8, 8, 16), pal), (x - 4, y - 25))
    for sx, pal, bx, by in ((64, P.CROWD[1], 24, 42), (96, P.CROWD[3], 180, 48)):
        q = render(sh, (sx, 0, 32, 32), pal)
        for fl in range(4):
            r = q.transpose(Image.FLIP_LEFT_RIGHT) if fl & 1 else q
            view.alpha_composite(r.transpose(Image.FLIP_TOP_BOTTOM) if fl & 2 else r, (bx + 32 * (fl & 1), by + 32 * (fl >> 1)))
    view.alpha_composite(render(sh, (64, 32, 32, 16), P.CROWD[3]), (150, 70))
    view.alpha_composite(render(sh, (48, 0, 16, 16), P.ATHLETE), (120, 90))
    preview(view, 'ceremony.png')
    build_countdown()
    return '%d tiles, %d pals' % (len(ts), len(pals))


# ---------------------------------------------------------------- countdown
# Big 3 / 2 / 1 / GO! for event_countdown (cards.s): fat hand-cut letters with
# a thick brown side, one face colour a tile row (cards.s cd_grad: a sunset for
# the numbers, spring green for GO!). BG3 2bpp in the font's colours: 1 = face,
# 2 = outline, 3 = the side of the letter, 0 = clear. Every glyph comes in three
# sizes that play in order (it lands big, gives, settles): the numbers 5x5
# tiles, GO! 7x4.
CD_STROKES = {
    '3': ([[(-9, -10), (-4, -13), (3, -13), (8, -9.5), (8, -5), (4, -1.4), (-2, -.6)], [(-2, -.6), (5, 0), (9, 4.4), (9, 8.6), (4, 13), (-3, 13), (-9.4, 9.6)]], 7.4),
    '2': ([[(-9, -7.6), (-6.4, -12), (0, -13.4), (6.6, -11.4), (8.4, -6.4), (6, -1.4), (-1, 5), (-8.6, 12.4)], [(-8.6, 12.4), (9.4, 12.4)]], 7.4),
    '1': ([[(-7, -7), (-2.6, -9.4), (.6, -13), (.6, 12.4)], [(-7, 12.4), (8, 12.4)]], 7.4),
    'G': ([[(6.6, -8), (2, -11), (-3, -10.4), (-6.6, -6), (-7, 2), (-4.6, 8), (.6, 10.6), (6.4, 8.6), (6.6, 2), (2, 2)]], 5.4),
    'O': ([[(0, -10.8), (-5, -8.4), (-6.6, 0), (-5, 8.4), (0, 10.8), (5, 8.4), (6.6, 0), (5, -8.4), (0, -10.8)]], 5.6),
    '!': ([[(.8, -11), (.2, 1.4)], [(-.2, 10.4), (-.2, 10.6)]], 5.6),
}


def cd_mask(parts, w, h, k):
    """parts: (glyph, centre x, centre y), all of it scaled by k about the middle -> a boolean picture"""
    N = 8
    im = Image.new('L', (w * N, h * N))
    d = ImageDraw.Draw(im)
    for ch, cx, cy in parts:
        strokes, fat = CD_STROKES[ch]
        r = fat * k / 2 * N
        for s in strokes:
            q = [((cx + x * k) * N, (cy + y * k) * N) for x, y in s]
            for a, b in zip(q, q[1:]):
                n = max(2, int(max(abs(a[0] - b[0]), abs(a[1] - b[1])) / 2))
                for i in range(n + 1):
                    x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
                    d.ellipse((x - r, y - r, x + r, y + r), fill=255)
    im = im.resize((w, h), Image.BOX)
    return [[im.getpixel((x, y)) >= 128 for x in range(w)] for y in range(h)]


def cd_picture(parts, w, h, k):
    m = cd_mask(parts, w, h, k)
    at = lambda x, y: 0 <= x < w and 0 <= y < h and m[y][x]
    side = [[at(x, y) or at(x, y - 1) or at(x, y - 2) or at(x, y - 3) for x in range(w)] for y in range(h)]
    sat = lambda x, y: 0 <= x < w and 0 <= y < h and side[y][x]
    o = [[0] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if m[y][x]:
                o[y][x] = 1
            elif side[y][x]:
                o[y][x] = 3
            elif any(sat(x + a, y + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1))):
                o[y][x] = 2
    # one dark line where the face meets its side
    for y in range(1, h):
        for x in range(w):
            if o[y][x] == 3 and o[y - 1][x] == 1:
                o[y][x] = 2
    return o


def cd_tiles(pix):
    out_ = b''
    for ty in range(len(pix) // 8):
        for tx in range(len(pix[0]) // 8):
            out_ += tile_bytes([pix[ty * 8 + y][tx * 8 + x] for y in range(8) for x in range(8)], 2)
    return out_


def build_countdown():
    data, pics = b'', []
    for c in '321':
        for k in (1.12, .8, .96):
            pics.append(cd_picture([(c, 16.5, 18.5)], 40, 40, k))
    for k in (.6, 1.06, .96):
        o = [[0] * 56 for _ in range(32)]
        for ch, x in (('!', 17.5), ('O', 3.4), ('G', -14.6)):              # each its own piece, the next one over it
            for y, row in enumerate(cd_picture([(ch, 28.5 + x * k, 14.2)], 56, 32, k)):
                for i, v in enumerate(row):
                    if v:
                        o[y][i] = v
        pics.append(o)
    data = b''.join(cd_tiles(p) for p in pics)
    assert len(data) == (9 * 25 + 3 * 28) * 16, len(data)
    out('cd_big.bin', data)
    img = Image.new('RGBA', (4 * 58, 3 * 42), (60, 120, 160, 255))
    warm = [(248, 216, 48, 255)] * 2 + [(248, 160, 64, 255)] * 2 + [(248, 104, 80, 255)]
    cool = [(248, 216, 48, 255)] + [(136, 232, 96, 255)] * 2 + [(120, 224, 240, 255)]
    for i, p in enumerate(pics):
        for y, r in enumerate(p):
            for x, v in enumerate(r):
                if v:
                    img.putpixel((i // 3 * 58 + x, i % 3 * 42 + y), {1: (warm if i < 9 else cool)[y // 8], 2: (24, 12, 8, 255), 3: (64, 36, 15, 255)}[v])
    preview(img, 'countdown.png', 5)
