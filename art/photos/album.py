"""The programme of the album: order, captions, credits, stickers and lettering
that lands on the prints. tools/art_gallery.py turns this into data."""
import math

import numpy as np
from draw import INK, Pic, light, rgb, shade

# who was here: the names typed at sign-up, one card each, instead of the first card of the `cast` picture
CAST_HEADS = ['STARRING', 'WITH', 'AND', 'ALSO', 'AND OF COURSE']      # first, three to go round, last
# tonight's best on each event, name and score, after its page's own cards (`best`: the event's number)
BEST_HEADS = ['PRIDE OF THE BACKYARD', "TONIGHT'S BEST ARCHER", 'CLEANEST LUNGS TONIGHT', 'HIGHEST FLYER TONIGHT', 'HEAD OF FLY PATROL', 'BRAVEST SPLASH TONIGHT', 'HEAD OF MAKEUP']
# card = (small heading, big line[, frames on screen])
# One long weekend, Friday to Monday, told with prints from many different Mays.
ITEMS = [
    dict(pic='pond', cap='EVERY MAY, RAIN OR SHINE', tr='fade', art='w_twin', snd='none',
         cards=[('A LONG WEEKEND PRODUCTION', 'THE MAY 2-4 GAMES', 260), ('EVERY MAY', 'RAIN OR SHINE')]),
    dict(pic='crew', cap='THE A-FRAME', tr='fade', cast=1,
         cards=[('STARRING', 'THE WHOLE GANG'), ('BASED ON', 'DECADES OF TRUE EVENTS')]),
    dict(pic='smoke', best=2, cap='SEE? TRUE EVENTS', tr='mosaic', page='plaid',
         cards=[('SPECIAL EFFECTS', 'SMOKE FOLLOWS YOU'), ('MUSIC AFTER PINK FLOYD', 'WISH YOU WERE SMOKE-FREE')]),
    dict(pic='manage', cap='THIS IS A SERIOUS EVENT', tr='flash', page='moss', sfx={3: 'coin'},
         cards=[('ARMS CROSSED BY', 'THE MANAGEMENT'), ('MUSIC AFTER BARENAKED LADIES', 'THE OLD A-FRAME')]),
    dict(pic='trail', cap='THE WELCOMING COMMITTEE', tr='slide', page='moss',
         cards=[('LOCATION SCOUT', 'FOUR LEGS, ONE NOSE'), ('CATERING BY', 'WHOEVER WOKE UP FIRST')]),
    dict(pic='bag', cap='ROUGHING IT', tr='slide', page='kraft',
         cards=[('ACCOMMODATIONS', 'FIRST COME, FIRST SERVED')]),
    dict(pic='archers', best=1, cap='UNDEFEATED-ISH', tr='flash', page='moss', art='ribbon',
         cards=[('LOCATION', 'MEADOW ARCHERY'), ('MUSIC AFTER THE CONCHORDS', 'THE ARROWS ARE DEAD')]),
    dict(pic='target', cap='MEASURE IT AGAIN', tr='slide', page='kraft', sfx={3: 'coin'},
         cards=[('ARROWS STILL IN THE MEADOW', 'MOST OF THEM')]),
    dict(pic='badm', best=0, cap='OUT? THAT WAS IN.', tr='slide', page='kraft', art='birdie', sfx={1: 'thwack'},
         cards=[('CHOREOGRAPHY', 'BACKYARD BADMINTON'), ('MUSIC AFTER WEEZER', 'EL BIRDIO'), ('LINE CALLS DISPUTED', 'EVERY SINGLE ONE', 180)]),
    dict(pic='chop', cap='STAND BACK...', tr='flash', page='wood', art='axe',
         cards=[('MUSIC AFTER OLD CROW MEDICINE', 'WAGON HEEL'), ('AND AFTER THE TRAGICALLY HIP', 'WHEAT KIN')]),
    dict(pic='penny', best=4, cap='PENNY, ONE OF THE GREATS', tr='heart', page='plaid', art='paw', sfx={6: 'chomp'},
         cards=[('PEST CONTROL', 'PENNY VS BLACK FLIES'), ('MUSIC AFTER A LOCAL NEWS CLIP', 'HIDE YO FLIES')]),
    dict(pic='dogs', cap='BEST DOG: ALL OF THEM', tr='heart', page='plaid', snd='bark',
         cards=[('THE JUDGES HAVE CONFERRED', 'EVERY DOG WINS'), ('DOGS WHO SAT STILL', 'ZERO')]),
    dict(pic='surf', best=3, cap='PERMISSION TO COME ABOARD', tr='slide', page='pond',
         cards=[('WIND DEPARTMENT', 'GO FLY A KITE'), ('MUSIC AFTER RADIOHEAD', 'HIGH AND NOT DRY')]),
    dict(pic='cold', best=5, cap='COLD.', tr='slide', page='pond', snd='splash',
         cards=[('STUNTS', 'POLAR DIVE'), ('WATER TEMPERATURE', 'NO THANK YOU')]),
    dict(pic='cold2', cap='SO COLD.', tr='flash', page='pond', art='flake',
         cards=[('MUSIC AFTER THE LUMINEERS', 'COLDPATRA')]),
    dict(pic='rainbow', best=6, cap='TEN MINUTES LATER', tr='mosaic', shift=-48,
         cards=[('AND EVERYBODY AGREED', 'WORTH THE RAIN', 260), ('MAKEUP', 'SPF COLIN'), ('MUSIC AFTER COLLEGE HUMOUR', 'TOO PALE FOR EVERYONE')]),
    dict(pic='pals', cap='THESE TWO', tr='heart', page='plaid', art='heart',
         cards=[('FRIENDS', 'SINCE FOREVER', 330)]),
    dict(pic='mayor', cap='THE MAYOR', tr='slide', page='wood',
         cards=[('RE-ELECTED', 'EVERY SINGLE YEAR', 300)]),
    dict(pic='selfie', cap='SAY CHEESE', tr='flash', page='kraft',
         cards=[('NUMBER OF TAKES', 'WE STOPPED COUNTING', 330)]),
    dict(pic='circle', cap='THE USUAL SEATS', tr='slide', page='moss',
         cards=[('BOARD OF DIRECTORS', 'MEETING IN PROGRESS', 360)]),
    dict(pic='dance', cap='THE DANCE FLOOR', tr='flash', page='night', art='flame',
         cards=[('DANCE LESSONS', 'NEVER ONCE'), ('MUSIC AFTER MOTHER MOTHER', 'BRIEF CHAPTER')]),
    dict(pic='song', cap='ONE MORE SONG', tr='mosaic', page='night', art='note',
         cards=[('MUSIC AFTER MARCY PLAYGROUND', 'DECENT TIMES'), ('SONGS WE KNOW ALL THE WORDS TO', 'HALF OF ONE')]),
    dict(pic='ooh', cap='THE BIG ONE', tr='fade', page='night', snd='cheer',
         cards=[('THE WHOLE POND SAID', 'OOOOOH!'), ('SPONSORS', 'NO SPONSOR ACTUALLY PAID US')]),
    dict(pic='grin', cap='DEFINITELY NOT LEAVING', tr='slide', page='kraft',
         cards=[('LAST ONE, PROMISE', 'OKAY, ONE MORE', 300)]),
    dict(pic='gang', cap='SAME FACES, SAME WEEKEND', tr='flash',
         cards=[('FOR EVERYONE WHO', 'EVER MADE THE DRIVE UP', 420)]),
    dict(pic='night', cap='SAME SPOT AS ALWAYS', tr='fade',
         cards=[('SAME SPOT AS ALWAYS', 'THE LIGHT IS ON', 420), ('UNTIL THEN', 'SEE YOU NEXT MAY', 600), ('SAFE HOME, EVERYBODY', 'PRESS A TO HEAD BACK', 600)]),
]


# the title picture before each event: name in the sky, two lines at the foot
EVENTS = [
    dict(pic='ev_badm', snd='thwack', name=[('BACKYARD', 104, 8), ('BADMINTON', 132, 36)], place='THE GRAVEL DRIVE', cap='SLEEVES OPTIONAL'),
    dict(pic='ev_arch', snd='twang', name=[('MEADOW', 82, 7), ('ARCHERY', 92, 35)], place='THE DANDELION FIELD', cap='LIVE IN THE GOLD'),
    dict(pic='ev_fire', snd='sizzle', name=[('SMOKE', 128, 5), ('FOLLOWS YOU', 128, 33, .87)], place='THE FIRE PIT', cap='NOWHERE IS SAFE'),
    dict(pic='ev_kite', snd='whoosh', name=[('GO FLY', 74, 6), ('A KITE', 86, 35)], place='OVER THE POND', cap='MIND THE TREE'),
    dict(pic='ev_penny', snd='bark', name=[('PENNY VS', 100, 6), ('BLACK FLIES', 128, 35)], place='THE YARD', cap='SHE CAN HEAR THEM'),
    dict(pic='ev_dive', snd='loon', name=[('POLAR', 100, 6), ('DIVE', 140, 35)], place='THE RAFT', cap='THE ICE JUST LEFT'),
    dict(pic='ev_sun', snd='yelp', name=[('SPF COLIN', 128, 6)], place='FULL SUN', cap='HE DID NOT ASK FOR THIS'),
    # and one more, once, before a match: where everything is (gallery.s property_map)
    dict(pic='ev_map', snd='goose', name=[('TWIN PONDS', 128, 6)], place='ALL OF IT', cap='TWO PONDS, ZERO BARS'),
]


# ---------------------------------------------------------------- lettering
_L = {
    'T': (24, [[(3, 4), (21, 4)], [(12, 4), (12, 24)]]),
    'W': (28, [[(3, 4), (8, 24)], [(8, 24), (14, 9)], [(14, 9), (20, 24)], [(20, 24), (25, 4)]]),
    'I': (12, [[(6, 4), (6, 24)]]),
    'N': (24, [[(4, 24), (4, 4)], [(4, 4), (20, 24)], [(20, 24), (20, 4)]]),
    'P': (22, [[(4, 24), (4, 4)], [(4, 4), (12, 4), (18, 6), (18, 13), (12, 15.5), (4, 15.5)]]),
    'O': (26, [[(13, 4), (5, 7), (4, 14), (5, 21), (13, 24), (21, 21), (22, 14), (21, 7), (13, 4)]]),
    'D': (24, [[(4, 4), (4, 24)], [(4, 4), (11, 4), (18, 8), (20, 14), (18, 20), (11, 24), (4, 24)]]),
    'S': (22, [[(18, 7), (12, 4), (5, 6), (5, 11), (11, 14), (17, 17), (17, 22), (10, 24.5), (3.5, 21)]]),
    'E': (20, [[(4, 4), (4, 24)], [(4, 4), (16, 4)], [(4, 14), (14, 14)], [(4, 24), (16, 24)]]),
    'Y': (24, [[(3, 4), (12, 14)], [(21, 4), (12, 14)], [(12, 14), (12, 24)]]),
    'U': (24, [[(4, 4), (4, 16), (6, 22), (12, 24), (18, 22), (20, 16), (20, 4)]]),
    'X': (23, [[(3.5, 4), (19.5, 24)], [(19.5, 4), (3.5, 24)]]),
    'M': (28, [[(4, 24), (5, 4)], [(5, 4), (14, 17)], [(14, 17), (23, 4)], [(23, 4), (24, 24)]]),
    'A': (24, [[(3.5, 24), (12, 4)], [(12, 4), (20.5, 24)], [(7, 17.5), (17, 17.5)]]),
    'B': (22, [[(4, 4), (4, 24)], [(4, 4), (11, 4), (17, 6), (16.5, 11.5), (11, 13.5), (4, 13.5)], [(4, 13.5), (12, 13.5), (18.5, 16.5), (18, 22), (12, 24), (4, 24)]]),
    'C': (22, [[(18.5, 7.5), (13, 4), (6, 6.5), (4, 14), (6, 21.5), (13, 24), (18.5, 20.5)]]),
    'F': (19, [[(4, 4), (4, 24)], [(4, 4), (16, 4)], [(4, 14), (13.5, 14)]]),
    'G': (24, [[(19, 7.5), (13, 4), (6, 6.5), (4, 14), (6, 21.5), (13, 24), (19.5, 21.5), (19.5, 15.5)], [(19.5, 15), (13, 15)]]),
    'H': (23, [[(4, 4), (4, 24)], [(19, 4), (19, 24)], [(4, 14), (19, 14)]]),
    'K': (22, [[(4, 4), (4, 24)], [(18, 4), (5, 15)], [(9, 12.5), (18.5, 24)]]),
    'L': (18, [[(4, 4), (4, 24)], [(4, 24), (15, 24)]]),
    'R': (22, [[(4, 24), (4, 4)], [(4, 4), (12, 4), (18, 6), (18, 12), (12, 14.5), (4, 14.5)], [(11, 15), (18.5, 24)]]),
    'V': (24, [[(3, 4), (12, 24)], [(12, 24), (21, 4)]]),
}


def _cutout(fn, w, h):
    """draw on black and on white: the difference is the transparency"""
    r = []
    for bg in ('#000000', '#ffffff'):
        p = Pic(w, h)
        p.fill(p.m_poly((-1, -1), (w + 1, -1), (w + 1, h + 1), (-1, h + 1)), bg)
        fn(p)
        r.append(np.asarray(p.done().convert('RGB')).astype(float))
    al = 1 - (r[1] - r[0]).mean(2) / 255
    col = r[0] / np.maximum(al, .01)[..., None]
    return col.clip(0, 255), al > .5


def _letter(ch, lo, hi):
    def f(p):
        w, st = _L[ch]
        ox = (32 - w) / 2
        ms = lambda t, dy=0, dx=0: p.u(*[p.m_limb([(x + ox + dx, y + 1.5 + dy) for x, y in (s if len(s) < 3 else _smooth(s))], t) for s in st])
        p.fill(p.u(ms(9.6), ms(9.6, 1.5, .8)), '#28183c')
        p.fill(ms(6.2), lo)
        body = ms(6.2)
        p.fill(p.both(body, p.m_poly((0, 0), (32, 0), (32, 14.5), (0, 14.5))), hi)
        p.fill(p.both(body, p.sub(ms(6.2), ms(6.2, 1.2))), '#fffcec')
        p.fill(p.both(body, p.sub(ms(6.2), ms(6.2, -1.2))), shade(lo, .22, (150, 40, 60)))
    return f


def _smooth(s):
    from draw import spline
    return spline(s, 6)


def _pack(cells):
    """32x32 cells (colour, mask) -> sprite rows from tile 64, one palette"""
    n = len(cells)
    rows = (n + 3) // 4
    im = np.zeros((rows * 32, 128, 3))
    al = np.zeros((rows * 32, 128), bool)
    for i, (c, a) in enumerate(cells):
        y, x = i // 4 * 32, i % 4 * 32
        im[y:y + 32, x:x + 32], al[y:y + 32, x:x + 32] = c, a
    px = np.round(im[al] / 255 * 31)
    u, cnt = np.unique(px, axis=0, return_counts=True)
    # farthest-first with popularity, then settle
    c = [u[cnt.argmax()]]
    w = cnt ** .5
    while len(c) < min(15, len(u)):
        d = np.min([((u - q) ** 2).sum(1) for q in c], 0) * w
        c.append(u[d.argmax()])
    c = np.array(c)
    for _ in range(12):
        l = ((u[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        for k in range(len(c)):
            if (l == k).any():
                c[k] = (u[l == k] * cnt[l == k, None]).sum(0) / cnt[l == k].sum()
    c = np.round(c)
    ix = np.zeros(al.shape, np.uint8)
    ix[al] = ((px[:, None] - c[None]) ** 2).sum(-1).argmin(1) + 1
    pal = np.zeros((16, 3))
    pal[1:1 + len(c)] = c / 31 * 255
    from art_gallery import cut, tiles4
    return tiles4(cut(ix[..., None])[..., 0]).tobytes(), pal


def _word(lines, lo, hi, step=3):
    """lines: [(text, y, tracking)] -> tiles, sprite list, palettes"""
    chars = []
    for s, _, _ in lines:
        for c in s:
            if c != ' ' and c not in chars:
                chars.append(c)
    tiles, pal = _pack([_cutout(_letter(c, lo, hi), 32, 32) for c in chars])
    lst, k = [], 0
    for s, y, tr in lines:
        w = sum(11 if c == ' ' else _L[c][0] + tr for c in s) - tr
        x = (256 - w) / 2
        for c in s:
            if c == ' ':
                x += 11
                continue
            i = chars.index(c)
            lst.append((int(round(x - (32 - _L[c][0]) / 2)), y, 64 + i // 4 * 64 + i % 4 * 4, 0x38, 1, k * step))
            x += _L[c][0] + tr
            k += 1
    return tiles, lst, np.stack([pal, pal])


# ---------------------------------------------------------------- event names: whole words, one outline
def banner(lines, tilt=-.045):
    """lines [(text, x centre, y)] -> 256x224 colours and where they are solid:
    gold lettering on a slope, for the layer above the picture"""
    col, al = np.zeros((224, 256, 3)), np.zeros((224, 256), bool)
    for t, cx, y, *sq in lines:
        sq = sq[0] if sq else 1                           # a long one is drawn a little narrower
        w = (sum(11 if c == ' ' else _L[c][0] + 1 for c in t) - 1) * sq
        x0 = cx - w / 2
        up = 8                                            # room for the slope and the outline
        dy = lambda x: (x - cx) * tilt + up
        parts, x = [], x0
        for c in t:
            if c != ' ':
                for st in _L[c][1]:
                    parts.append([(x + px * sq, py + 1.5 + dy(x + px * sq)) for px, py in (st if len(st) < 3 else _smooth(st))])
            x += (11 if c == ' ' else _L[c][0] + 1) * sq

        def draw(p):
            L = lambda k, ddx=0, ddy=0: p.u(*[p.m_limb([(a + ddx, b + ddy) for a, b in s2], k) for s2 in parts])
            p.fill(p.u(L(10), L(10, 1.6, 1.8)), '#1c1030')
            body = L(6.4)
            p.fill(body, '#f07828')
            for a0, a1, c in ((-40, 7.5, '#fff4b0'), (7.5, 13, '#fcdc58'), (13, 18, '#fcb83c')):
                p.fill(p.both(body, p.m_poly((0, a0 + dy(0)), (256, a0 + dy(256)), (256, a1 + dy(256)), (0, a1 + dy(0)))), c)
            p.fill(p.both(body, p.sub(body, L(6.4, 0, 1.2))), '#fffef0')
            p.fill(p.both(body, p.sub(body, L(6.4, 0, -1.3))), '#b03c40')
        c, a = _cutout(draw, 256, 48)
        for r in range(48):
            if 0 <= y - up + r < 224:
                col[y - up + r][a[r]] = c[r][a[r]]
                al[y - up + r] |= a[r]
    return col, al


# ---------------------------------------------------------------- stickers
def _die(p, m, w=4.6):
    """white die-cut edge round a mask"""
    from PIL import ImageFilter
    e = m.filter(ImageFilter.MaxFilter(int(w * 4) | 1))
    p.fill(p.u(e, ), '#282038')
    e = m.filter(ImageFilter.MaxFilter(int((w - 1.6) * 4) | 1))
    p.fill(e, '#fffcf4')


def _ribbon(p):
    a = p.u(p.m_poly((9, 16), (15, 18), (12, 30), (9, 27), (5, 29)), p.m_poly((23, 16), (17, 18), (20, 30), (23, 27), (27, 29)))
    pet = p.u(*[p.m_ell(16 + math.cos(i * math.pi / 5) * 7.6, 12 + math.sin(i * math.pi / 5) * 7.6, 3.4, 3.4) for i in range(10)])
    _die(p, p.u(a, pet), 3)
    p.fill(a, '#b02840')
    p.fill(pet, '#e04050')
    p.ell(16, 12, 7, 7, '#f8d050', lw=.8, d=1.2)
    p.line([(14.4, 9.6), (16.6, 8), (16.6, 16)], 2, '#7c3820')


def _birdie(p):
    m = p.u(p.m_poly((4, 6), (14, 2), (26, 20), (19, 26)), p.m_ell(23.5, 24, 5.2, 5.2))
    _die(p, m, 3)
    p.poly([(4, 6), (14, 2), (26, 20), (19, 26)], '#d8e8f4', lw=.8, d=2)
    for a, b in (((6.5, 5), (20.6, 24.5)), ((11.5, 3), (24.4, 21.4))):
        p.line([a, b], .9, '#88a0c0')
    p.line([(9, 13.4), (18.8, 9)], 1.2, '#e86050')
    p.ell(23.5, 24, 4.8, 4.8, '#e84838', lw=.8, d=1.2)


def _paw(p):
    m = p.u(p.m_ell(16, 21, 10, 8), p.m_ell(16, 13, 12, 8.6))
    _die(p, m, 2.4)
    p.fill(m, '#f8f0dc')
    p.fill(p.u(p.m_ell(16, 21.6, 6.4, 4.8), p.m_ell(16, 18.6, 3.6, 3.4), *[p.m_ell(x, y, 2.2, 3) for x, y in ((6.6, 14.6), (12.4, 9.4), (19.6, 9.4), (25.4, 14.6))]), '#7c4834')
    p.fill(p.m_ell(14, 20, 2, 1.2), '#b07850')


def _flake(p):
    ms = []
    for i in range(6):
        a = i * math.pi / 3 + .26
        c, s = math.cos(a), math.sin(a)
        ms.append(p.m_limb([(16, 16), (16 + c * 11.5, 16 + s * 11.5)], 2.8))
        for q in (-.7, .7):
            ms.append(p.m_limb([(16 + c * 6.4, 16 + s * 6.4), (16 + c * 6.4 + math.cos(a + q) * 4.6, 16 + s * 6.4 + math.sin(a + q) * 4.6)], 2.0))
    m = p.u(*ms)
    _die(p, m, 3)
    p.fill(m, '#3890d0')
    p.fill(p.u(*[p.m_limb([(16, 16), (16 + math.cos(i * math.pi / 3 + .26) * 9, 16 + math.sin(i * math.pi / 3 + .26) * 9)], 1) for i in range(6)]), '#a8e4f8')


def _axe(p):
    h = p.m_limb([(8, 28), (21, 6)], 3.4)
    b = p.m_poly((14, 4), (24, 9.5), (20, 16), (12, 17), (8, 11))
    _die(p, p.u(h, b), 3)
    p.paint(h, '#c08848', lw=.7)
    p.paint(b, '#c83838', lw=.8, d=1.4)
    p.poly([(12, 17), (8, 11), (5.6, 12.6), (9, 19)], '#e8f0f8', lw=.7, d=.8)


def _flame(p):
    o = p.m_spline([(16, 28), (7, 22), (9, 13), (14, 8), (15, 2), (21, 9), (25, 17), (23, 25), (16, 28)], 2)
    f = lambda k, dy: p.m_poly(*[(16 + (x - 16) * k, 28 - (28 - y) * k + dy) for x, y in _smooth([(16, 28), (7.5, 23), (8.5, 15), (13, 9.5), (14.5, 2.5), (20.5, 9), (24.5, 17), (23, 25), (16, 28)])])
    m = p.u(o, f(1, 0))
    _die(p, m, 2.6)
    p.fill(m, '#d83020')
    p.fill(f(.78, 0), '#f07820')
    p.fill(f(.54, 0), '#f8c038')
    p.fill(f(.28, 0), '#fff4b8')


def _note(p):
    m = p.u(p.m_ell(9, 24, 4.6, 3.6, -20), p.m_ell(23, 21, 4.6, 3.6, -20), p.m_poly((11.4, 24), (11.4, 7), (27.4, 3.6), (27.4, 21), (24.6, 21), (24.6, 9.4), (14.2, 11.6), (14.2, 24)))
    _die(p, m, 3)
    p.fill(m, '#4838a0')
    p.fill(p.u(p.m_ell(8, 23, 2.2, 1.4, -20), p.m_ell(22, 20, 2.2, 1.4, -20), p.m_poly((12, 8.4), (27, 5.2), (27, 6.4), (12, 9.6))), '#9890e8')


def _heart(p):
    pts = []
    for i in range(48):
        t = i / 48 * 2 * math.pi
        pts.append((16 + 11 * math.sin(t) ** 3, 15 - (9.4 * math.cos(t) - 3.6 * math.cos(2 * t) - 1.5 * math.cos(3 * t) - .6 * math.cos(4 * t))))
    m = p.m_poly(*pts)
    _die(p, m, 3)
    p.paint(m, '#e03850', line=False, d=2.4)
    p.fill(p.m_ell(10.6, 10.4, 2.4, 1.8, -35), '#ffc8c8')


SPOT = {k: (6, 152) for k in ('ribbon', 'birdie', 'paw', 'flake', 'axe', 'flame', 'note', 'heart')}   # lower left: the date is on the right


def stickers():
    r = {'w_twin': _word([('TWIN', 8, 1), ('PONDS', 38, 1)], '#f8b838', '#f8e070')}
    for k, f in dict(ribbon=_ribbon, birdie=_birdie, paw=_paw, flake=_flake, axe=_axe, flame=_flame, note=_note, heart=_heart).items():
        tiles, pal = _pack([_cutout(f, 32, 32)])
        # keep whole sheet rows
        r[k] = (tiles, [(SPOT[k][0], SPOT[k][1], 64, 0x38, 1, 26)], np.stack([pal, pal]))
    return r
