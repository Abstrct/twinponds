"""Menu art: scrolling plaid-and-pines backdrop (BG2), the nine sponsor plaques
(BG1), menu sprites (cursor, medals), sponsor jersey colours."""
import math
from PIL import Image, ImageDraw
from signs import ALL as SIGNS
from snes import (TileSet, convert_bg, build_palettes, map_bytes, pal_bytes, hexrgb,
                  snap, out, preview, sprite_from_rows, sheet_tiles)

# name lines (micro font), bg, fg, accent, jersey (primary, shade, secondary).
# Every jersey has its own colour, and it's the colour of the badge you pick.
SPONSORS = [
    ('off',      ['OFF!'],             '#f07010', '#f8f8f8', '#38b030', ('#f87818', '#b04c08', '#38c030')),
    ('steam',    ['STEAM', 'WHISTLE'], '#1e6e3a', '#f8f8f8', '#a8e0b0', ('#1e7e40', '#104824', '#f8f8f8')),
    ('fireball', ['FIREBALL'],         '#901018', '#f8d020', '#f87010', ('#981820', '#5c0810', '#f8d020')),
    ('belmont',  ['BELMONTS'],         '#f0ece0', '#203878', '#c81828', ('#f0ece0', '#b8b4a8', '#203878')),
    ('martin',   ['MARTIN', '& CO'],   '#7a4820', '#f8e0a8', '#d89848', ('#8a5428', '#583010', '#f8e0a8')),
    ('kaboom',   ['KABOOM'],           '#8828b0', '#f8e030', '#f860b0', ('#a838d0', '#681888', '#f8e030')),
    ('reynolds', ['REYNOLDS'],         '#a8b4c8', '#182c80', '#f8f8f8', ('#b0bcd0', '#74809c', '#2848c0')),
    ('nuts',     ['NUTS', '.COM'],     '#d8a050', '#402010', '#f8f0d0', ('#d8a458', '#a07030', '#402010')),
    ('redbull',  ['RED', 'BULL'],      '#1c3490', '#f8f8f8', '#e02030', ('#2848c0', '#182c80', '#e82838')),
]

def rgb(h):
    return snap(hexrgb(h)) + (255,)


BADGE_X = [8, 88, 168]          # 80x32 cells (register.s has the same numbers)
BADGE_Y = [40, 80, 120]


def swap_tables(jobs):
    """jobs [(line, [(hardware palette, 16 colours)])] -> two mode 3 HDMA tables"""
    tabs = [bytearray(), bytearray()]
    line = 0
    for start, ps in jobs:
        w = [(p * 16 + c, col[c]) for p, col in ps for c in range(1, 16)]
        w += [w[-1]] * (len(w) % 2)
        n = len(w) // 2
        for t, tab in enumerate(tabs):
            left = start - line
            while left > 0:                                         # hold (127 lines at most): rewrites palette 6's unseen colour 0
                tab += bytes([min(left, 127), 0x60, 0x60, 0, 0])
                left -= 127
            tab += bytes([0x80 | n])
            for q in w[t::2]:
                tab += bytes([q[0], q[0]]) + pal_bytes([q[1]])
        line = start + n
    return bytes(tabs[0] + b'\0'), bytes(tabs[1] + b'\0')


def badge_swaps(pals):
    """register.s: two HDMA tables of (CGRAM address x2, colour) that give each of
    the nine signs its own palette. Row 1 wears BG palettes 2 3 4, row 2 5 6 2,
    row 3 3 4 2; each is rewritten in lines where nothing on screen uses it."""
    jobs = [(0, [(2, 0), (3, 1), (4, 2)]), (73, [(2, 5)]), (83, [(3, 6), (4, 7)]), (113, [(2, 8)])]
    return swap_tables([(at, [(p, pals[k]) for p, k in ps]) for at, ps in jobs])


PINE = ['.......#.......', '......###......', '......###......', '.....#####.....', '....#######....',
        '......###......', '.....#####.....', '....#######....', '...#########...', '.....#####.....',
        '....#######....', '...#########...', '..###########..', '.#############.', '.......#.......',
        '.......#.......']


# the wall behind every menu: a wool camp blanket. A real tartan sett (the same
# thread count both ways) in a 2/2 twill, so the crossings mix by weave, not paint.
SETT = [(13, 0), (2, 3), (2, 0), (2, 3), (13, 0), (6, 1), (4, 2), (12, 1), (4, 2), (6, 1)]     # (threads, colour): 64
WOOL = ['#0e2622', '#123028', '#173c30', '#4c2024']                       # spruce, pine, moss, barn red


def pattern_layer():
    """a tartan blanket with a row of pines stitched in every other check"""
    th = [c for n, c in SETT for _ in range(n)]
    assert len(th) == 64, len(th)
    img = Image.new('RGBA', (256, 256))
    px = img.load()
    cols = [rgb(c) for c in WOOL]
    for y in range(256):
        for x in range(256):
            px[x, y] = cols[th[x % 64] if (x + y) % 4 < 2 else th[y % 64]]
    lit, mid, dk = rgb('#2a5c48'), rgb('#1e483a'), rgb('#0a1c1c')
    for ty in range(0, 256, 64):
        for tx in range(0, 256, 64):
            ox, oy = tx + 41, ty + 40
            on = {(gx, gy) for gy, r in enumerate(PINE) for gx, c in enumerate(r) if c == '#'}
            for gx, gy in on:
                px[(ox + gx + 1) % 256, (oy + gy + 1) % 256] = dk
            for gx, gy in on:
                px[(ox + gx) % 256, (oy + gy) % 256] = lit if gx < 7 or (gx, gy - 1) not in on else mid
    return img


# --- sprites: cursor corners, medals, athlete (jersey palette layout) ---
# index 7 (jersey trim) must not share a colour with index 10 (shoe white), or
# the converter maps the trim stripe to the shoes and the trim never shows
ATHLETE_PAL = ['#000000', '#101018', '#f8c890', '#c88850', '#483018', '#e02818', '#901010',
               '#f0f0f0', '#283878', '#182450', '#f8f8f8', '#605858', '#f8d020', '#a87810', '#d8d8e8', '#787890']
MEDAL = {'g': ('#f8d020', '#b07808', '#fff8a0'), 's': ('#d8d8e8', '#787890', '#ffffff'),
         'b': ('#d88040', '#884018', '#f8c090')}


def menu_sprites():
    sheet = Image.new('RGBA', (128, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(sheet)
    white = rgb('#f8f8f8')
    yel = rgb('#f8d020')
    blk = rgb('#101018')
    # cursor corner (8x8) at tile 0 (top-left); flips make the others
    for (x, y) in [(0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (0, 1), (0, 2), (0, 3), (0, 4),
                   (1, 1), (2, 1), (3, 1), (1, 2), (1, 3)]:
        d.point((x, y), fill=yel)
    for (x, y) in [(5, 0), (4, 1), (2, 2), (1, 4), (0, 5), (2, 3), (3, 2)]:
        d.point((x, y), fill=blk)
    # medals 16x16 at tiles 2, 4, 6 (gold silver bronze)
    for i, k in enumerate('gsb'):
        face, dark, hi = (rgb(c) for c in MEDAL[k])
        x0 = 16 + i * 16
        d.polygon([(x0 + 4, 0), (x0 + 7, 0), (x0 + 9, 6), (x0 + 6, 6)], fill=rgb('#e02818'))
        d.polygon([(x0 + 9, 0), (x0 + 12, 0), (x0 + 10, 6), (x0 + 7, 6)], fill=rgb('#283878'))
        d.ellipse([x0 + 3, 5, x0 + 13, 15], fill=dark)
        d.ellipse([x0 + 3, 5, x0 + 12, 14], fill=face)
        d.ellipse([x0 + 5, 7, x0 + 10, 12], outline=dark)
        d.point((x0 + 5, 7), fill=hi)
        d.point((x0 + 6, 6), fill=hi)
    return sheet


BOARD = '#40240f'                # the text windows' fill: behind the athlete in the info box


LOGO_TILE = 512                 # (src/screens.inc)


def build():
    pat = pattern_layer()
    pat_pal = [(0, 0, 0)] + sorted({snap(c) for c in pat.convert('RGB').get_flattened_data()})
    ts = TileSet(4)
    m_pat = convert_bg(pat, [pat_pal], 7, ts)
    m_bad = [[0] * 32 for _ in range(32)]
    pals = []
    badges = Image.new('RGBA', (256, 224))
    for i, f in enumerate(SIGNS):
        im = f()
        pal = [(0, 0, 0)] + sorted({snap(c) for c in im.get_flattened_data() if c[3]})
        assert len(pal) <= 16, (f.__name__, len(pal))
        if i == 4:
            board = len(pal)
            pal.append(snap(hexrgb(BOARD)))
        pal += [(0, 0, 0)] * (16 - len(pal))
        pals.append(pal)
        x, y = BADGE_X[i % 3], BADGE_Y[i // 3]
        badges.alpha_composite(im, (x, y))
        for ty, row in enumerate(convert_bg(im, [pal], (2, 3, 4, 5, 6, 2, 3, 4, 2)[i], ts)):
            m_bad[y // 8 + ty][x // 8:x // 8 + 10] = row
    fill, _, _ = ts.add([board] * 64)
    for ty in range(20, 27):                # (the text sits half a tile lower than this layer)
        for tx in range(26, 30):
            m_bad[ty][tx] = fill | 6 << 10
    assert len(ts) <= 1024
    out('menu_tiles.bin', ts.data())
    out('menu_bg2.bin', map_bytes(m_pat)[:2048])
    out('badges_bg1.bin', map_bytes(m_bad)[:2048])
    t0, t1 = badge_swaps(pals)
    out('sign_hdma0.bin', t0)
    out('sign_hdma1.bin', t1)
    data = bytearray()
    for p in pals[:5]:
        data += pal_bytes(p, 16)
    data += pal_bytes(pat_pal, 16)
    out('menu_pal.bin', data)            # BG palettes 2..7
    # the title's logs again, over the main menu (in the first sign's palette)
    from art_title import logo_layer, P_LOGO
    from art_title import pal as title_pal
    lt = TileSet(4, base=LOGO_TILE)
    lm = convert_bg(logo_layer(), [title_pal(P_LOGO)], 2, lt)
    assert len(ts) <= LOGO_TILE and LOGO_TILE + len(lt) <= 1024
    lm += [[LOGO_TILE] * 32] * (32 - len(lm))
    out('logo_tiles.bin', lt.data())
    out('logo_bg1.bin', map_bytes(lm)[:2048])
    out('logo_pal.bin', pal_bytes(title_pal(P_LOGO), 16))
    # menu sprites (palette 0: athlete layout; medals/cursor colours added)
    sheet = menu_sprites()
    spal = [snap(hexrgb(c)) for c in ATHLETE_PAL]
    extra = set()
    for c in sheet.crop((0, 0, 128, 16)).getdata():
        if c[3]:
            extra.add(snap(c))
    medal_pal = [(0, 0, 0)] + sorted(extra)
    assert len(medal_pal) <= 16, len(medal_pal)
    # medals + cursor use sprite palette 1; athlete uses palette 0
    top = sheet.crop((0, 0, 128, 16))
    bottom = sheet.crop((0, 16, 128, 64))
    data = sheet_tiles(top, medal_pal) + sheet_tiles(bottom, [(0, 0, 0)] + spal[1:])
    out('spr_menu.bin', data)
    out('spr_menu_pal.bin', pal_bytes([(0, 0, 0)] + spal[1:], 16) + pal_bytes(medal_pal, 16))
    # jersey colours: 9 x (primary, shade, secondary) as BGR555
    jer = bytearray()
    for sp in SPONSORS:
        jer += pal_bytes([hexrgb(c) for c in sp[5]])
    out('jerseys.bin', jer)
    prev = Image.alpha_composite(pat.crop((0, 0, 256, 224)), badges)
    preview(prev, 'sponsors.png')
    return len(ts)


if __name__ == '__main__':
    print(build())
