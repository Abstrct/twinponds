"""The A-frame, seen from where the chairs are: bunkie gable projecting on the
left with its side wall in shade, the long middle set back behind a railed
porch, the A-frame on the right with its dark roof sweeping away, stovepipe
and lean-to behind. Sun low from the left. Drawn with px.py; nothing here is
a photo.

    cabin(w, h, ground_y, mode='gold'|'night') -> RGB image
"""
import math
import random
import numpy as np
from PIL import Image
from px import Canvas, leaves, conifer, bands, cloud, spread, TUFT, LEAF_S

GOLD = {
    'sky': ['#5868b8', '#7888c8', '#a098c8', '#c8a8b8', '#e8b8a0', '#f8d0a0', '#f8e0b0'],
    'cloud': ['#c090b0', '#e8b8b0', '#f8e0c0', '#f8f0d8'],
    'far': ['#8078a8', '#9888a8', '#b89898'],
    'mid': ['#584868', '#705868', '#906c68', '#b08868'],
    'bark': ['#302038', '#503448', '#805850', '#b88860', '#e8c088'],
    'gold': ['#304838', '#58703c', '#98983c', '#c8b848', '#e8d868', '#f8f0a0'],
    'pine': ['#102030', '#183838', '#205038', '#387038', '#689038', '#a8b848'],
    'wood': ['#281828', '#482c38', '#704840', '#a06c4c', '#c89860', '#e8c080', '#f8e0a8'],
    'rust': ['#381c28', '#582c30', '#884038', '#b86044', '#e08c58'],
    'roof': ['#181828', '#242840', '#343c5c', '#4c5880', '#7080a8'],
    'glass': ['#283858', '#5078a0', '#98c0c8', '#f8e8a8', '#f8f8e0'],
    'white': ['#706888', '#a8a0b0', '#e0d8c8', '#f8f0d8'],
    'grass': ['#183830', '#285030', '#407038', '#689040', '#a0b048', '#d0c858'],
    'gravel': ['#584858', '#806868', '#a88c78', '#c8ac88', '#e8d0a0'],
    'red': ['#500c28', '#901830', '#d02c38', '#f05848', '#f8a078'],
    'teal': ['#083848', '#106070', '#189898', '#48c8b8', '#a0f0d0'],
    'steel': ['#383850', '#686880', '#a0a0a8', '#d8d0c0'],
}
NIGHT = {
    'sky': ['#080818', '#0c1028', '#101838', '#182048', '#202c58', '#2c3868', '#384878'],
    'cloud': ['#181c40', '#242c54', '#343c68', '#48507c'],
    'far': ['#202850', '#242c54', '#2c345c'],
    'mid': ['#10142c', '#141a38', '#1c2444', '#283054'],
    'bark': ['#0c0c20', '#181830', '#282848', '#403c58', '#605468'],
    'gold': ['#101c30', '#182840', '#20344c', '#2c4458', '#405868', '#587078'],
    'pine': ['#080c1c', '#0c1428', '#102034', '#183040', '#28444c', '#406058'],
    'wood': ['#100c1c', '#201828', '#382838', '#543c44', '#785450', '#a07058', '#c89068'],
    'rust': ['#180c20', '#281828', '#402834', '#5c3840', '#7c4c48'],
    'roof': ['#080818', '#101028', '#181c3c', '#283054', '#3c4870'],
    'glass': ['#502818', '#b86020', '#f0a030', '#f8d868', '#f8f8b8'],
    'white': ['#302838', '#584450', '#987058', '#d8a868'],
    'grass': ['#081420', '#0c2028', '#183034', '#28443c', '#405848', '#607050'],
    'gravel': ['#201828', '#342838', '#4c3844', '#684c50', '#886458'],
    'red': ['#200818', '#401028', '#701c30', '#a03038', '#d05848'],
    'teal': ['#081020', '#0c2838', '#144850', '#207070', '#409890'],
    'steel': ['#141428', '#282c44', '#404860', '#606880'],
}

# Adirondack chairs: 0 outline-dark .. 4 catch-light
CHAIR_BACK = [   # from behind, a touch from the left
    '.....2332.33.2......', '...3343.4433.332....', '..23431343213321....', '..2343134321332.1...',
    '..234313432133211...', '..234313432133211...', '...3431343213321....', '...3431343213321....',
    '...3431343213321....', '334343134321332.3332', '244343134321332.3321', '.11111111111111.111.',
    '.21.3321332132.121..', '.21.332133213211.21.', '.21..00000000...21..', '.21..20.....20..21..',
    '.21..2.......2..21..', '.31..2.......2..31..', '.21.............21..', '.10.............10..']
CHAIR_SIDE = [   # facing right
    '...233..............', '..34432.............', '..344321............', '..2344321...........',
    '...3443211..........', '...23443211.........', '....3443211.........', '....23443211........',
    '.....3443211........', '..4444444444444443..', '..333333333333333311', '...110.23432.1131...',
    '....21..2343332231..', '....21..11233332231.', '...210....11222231..', '...21.......1100231.',
    '...21..........0231.', '..210...........231.', '..21............231.', '..10............110.']


def cabin(w, h, gy, mode='gold', seed=24, chairs=True, front=True, frame=True, low=False, moon=(38, 26), layer=None):
    """low: crowns kept under y 45, clear of a title. layer: None = everything; 'arr' returns (Canvas, palette) too"""
    P = GOLD if mode == 'gold' else NIGHT
    c = Canvas(w, h, P)
    R = random.Random(seed)
    night = mode != 'gold'
    # ---- sky
    bands(c, R, 'sky', 0, gy - 34, [0, 1, 2, 3, 4, 5, 6])
    c.fill(c.rect(0, gy - 36, w - 1, h - 1), 'sky', 6)
    if night:
        for _ in range(70):
            x, y = R.randrange(w), int(R.random() ** 1.4 * gy * .62)
            c.dot(x, y, *R.choice([('sky', 6), ('sky', 6), ('sky', 5), ('glass', 4)]))
        yy, xx = np.mgrid[0:h, 0:w]
        mx, my = moon
        full = np.hypot(xx - mx, yy - my) < 9.4
        c.fill(full & ~(np.hypot(xx - mx + 5, yy - my + 3) < 8.6), 'glass', 4)
    else:
        for x0, x1, y, l in ((-6, 46, 40, 1), (4, 62, 41, 2), (18, 50, 42, 1), (120, 196, 47, 1), (132, 184, 48, 2), (150, 176, 49, 3), (146, 200, 50, 1),
                             (206, 262, 57, 1), (214, 262, 58, 2), (226, 258, 59, 3), (218, 262, 60, 1), (60, 112, 60, 1), (72, 100, 61, 2)):
            c.fill(c.rect(x0, y, x1, y), 'cloud', l)
    # ---- far hills, a wooded ridge
    x = np.arange(w)
    far = gy - 47 - 7 * np.sin(x * .017 + .6) - 3 * np.sin(x * .049)
    for i in range(w):
        c.fill(c.rect(i, int(far[i]), i, gy), 'far', 0)
        if (i * 7) % 5 < 2:
            c.dot(i, int(far[i]) - 1, 'far', 0)
        c.fill(c.rect(i, int(far[i]) + 14, i, gy), 'far', 1)
    for px_, py in spread(R, lambda a, b: b > far[int(min(w - 1, max(0, a)))] + 4, (0, gy - 60, w - 1, gy - 26), 6):
        s = R.choice(LEAF_S)
        c.stamp(s, int(px_), int(py), 'far', -1, 0, 2)
    # the wooded hill behind the house: masses of leaves, hazy at the back
    def wood(name, top, amp, f, ph, base, gap, lo, hi, small, depth):
        lob = []
        x_ = -10
        while x_ < w + 12:
            rx = R.randrange(12, 20)
            y_ = top - amp * math.sin(x_ * f + ph) + R.randrange(-4, 5)
            lob.append((x_, y_, rx, rx * .72))
            x_ += int(rx * .95)
        for lx, ly, rx, ry in lob:                     # body under the crowns
            c.fill(c.rect(int(lx - rx * .8), int(ly), int(lx + rx * .8), gy), name, lo)
        R.shuffle(lob)
        for d_ in range(depth):
            for L in lob:
                leaves(c, R, name, [(L[0] + (d_ % 2) * 7, L[1] + d_ * 11, L[2], L[3])], base=base - (d_ > 0) - (d_ > 2), span=2, gap=gap, small=small, lo=lo, hi=hi)
    wood('mid', gy - 48, 7, .021, 2.2, 2, 5.4, 0, 3, True, 4)

    # ---- the maples: tall, thin, lit down the left, new leaves in clumps
    def maple(x, top, wid, lean, crown, dark):
        n = gy - top
        for k in range(n + 4):
            f = k / n
            xx = x + lean * max(0, 1 - f) ** 1.5
            ww = max(1, round(wid * (.35 + .65 * f)))
            for j in range(ww):
                v = (3 if j == 0 else 2 if j < ww - 1 else 1) - dark
                if (k * 3 + j * 5 + int(x)) % 17 < 2:
                    v -= 1
                c.dot(int(xx) + j, top + k, 'bark', max(0, v))
        for f, side, ln in crown:
            bx, by = x + lean * max(0, 1 - f) ** 1.5, top + f * n
            for k in range(ln):
                c.dot(int(bx + side * k * .72), int(by - k * .95), 'bark', 2 - dark)
                if k > ln * .5 and k % 3 == 0:
                    c.dot(int(bx + side * k * .72) + side, int(by - k * .95) - 1, 'bark', 2 - dark)
    # the far stand: bare poles catching the sun, the first haze of leaf
    for x, l, hh, dk in ((41, 3, 70, 1), (52, -2, 82, 0), (84, 3, 76, 0), (97, -2, 88, 1), (108, 3, 72, 0), (128, -3, 84, 0), (137, 2, 74, 1), (151, 2, 90, 0), (204, -2, 80, 1), (217, 3, 86, 0), (232, -3, 72, 1)):
        maple(x, gy - (hh - 10 if low else hh), 1, l, [(R.uniform(.1, .2), R.choice([-1, 1]), R.randrange(7, 12)), (R.uniform(.22, .36), R.choice([-1, 1]), R.randrange(6, 10))], dk)
    for x, y, rx, ry in ((50, 42, 15, 9), (84, 46, 13, 8), (100, 36, 15, 8), (128, 40, 16, 9), (150, 34, 13, 8), (206, 44, 14, 8), (222, 38, 16, 9)):
        leaves(c, R, 'gold', [(x, gy - 116 + y + (14 if low else 0), rx, ry)], base=1, span=2, gap=5, small=True, hi=3)
    crowns = ((66, 22, 1.05), (122, 18, 1.15), (224, 22, 1.1)) if not low else ((104, 48, 1.05), (136, 40, .8), (234, 42, 1.05), (52, 46, .8))
    # the near ones: whole crowns, built from a few overlapping boughs each
    for x, top, wid, l, dk in ((71, 104, 3, -7, 0), (117, 108, 3, 6, 0), (228, 104, 3, -5, 0)) if not low else ((107, 78, 3, -3, 0), (134, 84, 2, 3, 0), (237, 80, 3, -4, 0), (50, 74, 2, 2, 0)):
        maple(x, gy - top, wid, l, [(.16, -1, 14), (.2, 1, 15), (.34, -1, 12), (.4, 1, 10)], 0)
    ROUND = ((14, 9, 11, 6, 0), (4, 11, 10, 5, 0), (19, 4, 7, 5, 0), (10, 8, 12, 7, 1), (-13, 9, 11, 7, 1), (15, 0, 11, 7, 1), (-9, -2, 13, 8, 2), (3, -7, 12, 7, 2), (0, 5, 9, 5, 2))
    TALL = ((8, 15, 9, 5, 0), (-9, 14, 8, 5, 0), (13, 5, 7, 5, 0), (4, 9, 10, 6, 1), (-8, 5, 8, 6, 1), (9, -4, 8, 6, 1), (-3, -4, 9, 7, 2), (3, -13, 8, 6, 2), (-5, -16, 5, 4, 2), (0, 3, 7, 4, 2))
    WIDE = ((22, 7, 9, 5, 0), (-20, 11, 9, 4, 0), (8, 12, 11, 4, 0), (17, 2, 10, 6, 1), (-16, 5, 10, 6, 1), (2, 7, 9, 5, 1), (-14, -1, 9, 5, 2), (12, -5, 10, 6, 2), (-3, -3, 7, 5, 2), (22, -3, 5, 4, 2))
    for n_, (cx, cy, k) in enumerate(crowns):                 # by night, over the podium, no two alike
        for dx, dy, rx, ry, b in ((WIDE, TALL, ROUND)[n_ % 3] if night and not low else ROUND):
            leaves(c, R, 'gold', [(cx + dx * k, gy - 112 + cy + dy * k, rx * k, ry * k)], base=b, span=3, gap=4.4, hi=5)

    # ---- cedars either side, then undergrowth
    conifer(c, R, 'pine', 243, gy + 3, 74, 17, hi=4)
    conifer(c, R, 'pine', 228, gy + 2, 50, 12, hi=5)
    conifer(c, R, 'pine', 38, gy + 1, 46, 11, hi=5)
    leaves(c, R, 'pine', [(118, gy - 26, 12, 8), (214, gy - 14, 14, 9)], base=1, span=2, gap=5, hi=4)

    # ---- ground: grass, then gravel in front
    c.fill(c.rect(0, gy - 3, w - 1, h - 1), 'grass', 3)
    for yy0, l in ((gy - 3, 2), (gy - 2, 2), (gy - 1, 3)):
        c.fill(c.rect(0, yy0, w - 1, yy0), 'grass', l)
    for px_, py in spread(R, lambda a, b: True, (0, gy - 1, w, h), 6.5, 2600):
        near = (py - gy) / max(1, h - gy)
        s = TUFT[3] if near < .25 else R.choice(TUFT[1:])
        c.stamp(s, int(px_), int(py) - 2, 'grass', R.choice([0, 0, 1]) + (1 if near < .3 else 0), 1, 5)
    # gravel yard: an irregular patch with cluster pebbles
    if front:
        ga = gy + 5 + 1.6 * np.sin(x_ := np.arange(w) * .11) + 1.2 * np.sin(np.arange(w) * .31)
        gb = np.full(w, h if night else min(h, gy + 20)) - (0 if night else 2 * np.sin(np.arange(w) * .09))
        for i in range(w):
            e = 0
            y0, y1 = int(ga[i] + e), int(gb[i] - e)
            if y1 > y0:
                c.fill(c.rect(i, y0, i, y1), 'gravel', 2)
                c.dot(i, y0, 'gravel', 1)
        g = c.mat == c.m('gravel')
        # broad dapples of low sun first, then a scatter of stones, denser near us
        for _ in range(int(9 * (h - gy) / 30)):
            ex, ey, el = R.randrange(10, w - 40), R.randrange(gy + 7, max(gy + 8, h - 2)), R.randrange(18, 54)
            for k, sh in ((0, .7), (1, 1), (2, .5)):
                c.fill(g & c.rect(int(ex + el * (1 - sh) * .5), ey + k, int(ex + el * (1 + sh) * .5), ey + k), 'gravel', 3)
        for px_, py in spread(R, lambda a, b: True, (0, gy + 6, w, h), 9, 2600):
            ix, iy = int(px_), int(py)
            if ix < w - 5 and iy < h - 2 and g[iy, ix] and g[iy, min(w - 1, ix + 3)]:
                c.stamp(R.choice([['34', '21', '10'], ['.43', '321', '.10'], ['33', '11'], ['1.', '.1'], ['.1.1', '1...']]), ix, iy, 'gravel')

    # ==== the building ====
    def boards(mask, x0, step, lev, y0, y1, slope=0):
        c.fill(mask, 'wood', lev)
        n = 0
        for bx in range(x0, x0 + 130, step):
            n += 1
            v = [0, 0, -1, 0, 1, 0, 0, -1, 0, 1, 0][(n * 7) % 11]
            c.fill(mask & c.rect(bx + 1, 0, bx + step - 1, h - 1), 'wood', lev + v)
            c.fill(mask & c.rect(bx, 0, bx, h - 1), 'wood', lev - 1)
            for k in range(2):                       # grain and weathering
                yy = y0 + (n * 31 + k * 17) % max(1, y1 - y0)
                c.fill(mask & c.rect(bx + 1 + (n + k) % max(1, step - 2), yy, bx + 1 + (n + k) % max(1, step - 2), yy + 3 + n % 4), 'wood', lev + v - 1)
    S = gy + 1
    PT = 60 if low else 78
    # lean-to and stovepipe behind the A-frame
    lt = c.poly([(214, S - 30), (240, S - 24), (240, S - 2), (214, S - 1)])
    boards(lt, 214, 4, 2, S - 30, S)
    c.fill(c.poly([(210, S - 36), (243, S - 27), (243, S - 24), (210, S - 32)]), 'roof', 2)
    c.fill(c.line(210, S - 36, 243, S - 27), 'roof', 4)
    c.shade(c.poly([(214, S - 31), (240, S - 24), (240, S - 20), (214, S - 27)]), -1, ['wood'])
    c.fill(c.rect(208, S - PT, 211, S - 30), 'steel', 1)
    c.fill(c.rect(208, S - PT, 208, S - 30), 'steel', 3)
    c.fill(c.rect(209, S - PT, 209, S - 30), 'steel', 2)
    c.fill(c.rect(206, S - PT - 4, 213, S - PT - 2), 'steel', 1)
    c.fill(c.rect(206, S - PT - 4, 210, S - PT - 4), 'steel', 3)
    c.fill(c.rect(208, S - 50, 211, S - 50), 'steel', 0)
    # middle wall, deep under its eave
    mw = c.poly([(112, S - 32), (160, S - 32), (160, S - 6), (112, S - 6)])
    boards(mw, 113, 5, 3, S - 32, S - 6)
    # its door and window
    c.fill(c.rect(117, S - 25, 126, S - 6), 'white', 2)
    c.fill(c.rect(117, S - 25, 117, S - 6), 'wood', 1)
    c.fill(c.rect(119, S - 23, 124, S - 16), 'glass', 1)
    c.fill(c.rect(119, S - 23, 121, S - 20), 'glass', 2)
    c.fill(c.rect(133, S - 25, 147, S - 14), 'wood', 5)
    c.fill(c.rect(134, S - 24, 146, S - 15), 'glass', 1 if not night else 2)
    c.fill(c.poly([(134, S - 24), (139, S - 24), (134, S - 17)]), 'glass', 2 if not night else 3)
    c.fill(c.rect(140, S - 25, 140, S - 14), 'wood', 4)
    c.shade(c.rect(112, S - 32, 160, S - 27), -2, ['wood', 'white', 'glass'] if not night else ['wood', 'white'])
    # rust roof: middle, then the bunkie's right slope
    mr = c.poly([(90, S - 52), (166, S - 50), (166, S - 31), (108, S - 31)])
    c.fill(mr, 'rust', 2)
    br = c.poly([(68, S - 60), (90, S - 52), (117, S - 30), (94, S - 32)])

    def shingles(mask, lev, y0, dy, dxdy):
        for k in range(12):
            yy = y0 + k * dy
            for xx in range(60, 236):
                if 0 <= yy < h and mask[min(h - 1, yy), min(w - 1, xx)]:
                    c.dot(xx, yy, 'rust' if lev < 9 else 'roof', (lev if lev < 9 else lev - 9) - 1)
                    if (xx + k * 4) % 9 == 0 and yy > 2:
                        for q in range(1, dy):
                            if mask[yy - q, xx]:
                                c.dot(xx, yy - q, 'rust' if lev < 9 else 'roof', (lev if lev < 9 else lev - 9) - 1)
                    if (xx * 5 + k * 11) % 37 < 5 and mask[yy - 1, xx]:
                        c.dot(xx, yy - 1, 'rust' if lev < 9 else 'roof', (lev if lev < 9 else lev - 9) + 1)
    shingles(mr, 2, S - 47, 4, 0)
    c.fill(c.line(90, S - 52, 166, S - 50), 'rust', 4)
    c.fill(c.rect(108, S - 32, 166, S - 31), 'rust', 0)
    c.fill(br, 'rust', 1)
    shingles(br, 1, S - 56, 4, 0)
    c.fill(c.line(68, S - 60, 90, S - 52), 'rust', 3)
    # bunkie side wall, in shade
    sw = c.poly([(93, S - 32), (113, S - 30), (113, S - 5), (93, S + 1)])
    boards(sw, 94, 4, 2, S - 30, S)
    c.shade(c.poly([(93, S - 32), (117, S - 30), (117, S - 25), (93, S - 26)]), -1, ['wood'])
    # bunkie front
    c.fill(c.poly([(43, S - 30), (68, S - 58), (96, S - 30)]), 'wood', 1)
    fw = c.poly([(46, S - 32), (68, S - 56), (93, S - 32), (93, S + 1), (46, S + 1)])
    boards(fw, 46, 5, 4, S - 50, S)
    c.fill(c.rect(47, S - 33, 92, S - 33), 'wood', 2)
    c.fill(c.rect(47, S - 34, 92, S - 34), 'wood', 5)
    c.fill(c.rect(46, S - 32, 46, S + 1), 'wood', 6)
    c.fill(c.rect(92, S - 32, 93, S + 1), 'wood', 5)
    c.shade(c.rect(46, S - 1, 113, S + 1), -2, ['wood'])
    # shadow under the rake
    c.shade(c.poly([(68, S - 57), (93, S - 33), (93, S - 27), (68, S - 51), (46, S - 29), (46, S - 32)]) & fw, -1, ['wood'])
    for o, l in ((0, 4), (1, 3), (2, 3), (3, 1)):
        c.fill(c.line(40, S - 30 + o, 68, S - 61 + o), 'rust', l)
        c.fill(c.line(68, S - 61 + o, 97, S - 31 + o), 'rust', max(0, l - 1))
    # window
    c.fill(c.rect(60, S - 26, 74, S - 11), 'white', 3)
    c.fill(c.rect(74, S - 26, 74, S - 11), 'white', 1)
    c.fill(c.rect(62, S - 24, 72, S - 13), 'glass', 1 if not night else 2)
    c.fill(c.poly([(62, S - 24), (69, S - 24), (62, S - 16)]), 'glass', 2 if not night else 3)
    c.fill(c.rect(62, S - 19, 72, S - 19), 'white', 2)
    c.fill(c.rect(67, S - 24, 67, S - 13), 'white', 2)
    c.shade(c.rect(59, S - 10, 75, S - 9), -1, ['wood'])
    # ---- the A-frame
    pk, lf, rf = (170, S - 77), (139, S - 1), (201, S - 1)
    roof = c.poly([pk, (194, S - 71), (229, S - 6), rf])
    c.fill(roof, 'roof', 2)
    for k in range(17):                              # courses follow the slope back
        a, b = k / 17, (k + 1) / 17
        x0, y0 = pk[0] + (rf[0] - pk[0]) * b, pk[1] + (rf[1] - pk[1]) * b
        x1, y1 = 194 + 35 * b, S - 71 + 65 * b
        c.fill(c.line(x0, y0, x1, y1) & roof, 'roof', 1)
        for t in range(4):
            f = (t * .25 + (k % 2) * .12 + .06)
            ax_, ay_ = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
            c.fill(c.line(ax_, ay_ - 1, ax_ - 1, ay_ - 4) & roof, 'roof', 1)
            if (k * 5 + t * 3) % 7 < 2:
                c.fill(c.line(ax_ + 2, ay_ - 2, ax_ + 5, ay_ - 2) & roof, 'roof', 3)
    c.fill(c.line(pk[0], pk[1], 194, S - 71), 'roof', 4)
    c.fill(c.line(194, S - 71, 229, S - 6), 'roof', 3)
    c.fill(c.poly([(169, S - 79), (137, S - 3), (203, S - 3)]), 'wood', 1)
    wall = c.poly([(170, S - 69), (144, S - 6), (196, S - 6)])
    boards(wall, 143, 5, 4, S - 74, S - 8)
    # loft floor band, sign, little window, door, side windows
    c.fill(wall & c.rect(150, S - 34, 191, S - 33), 'wood', 2)
    c.fill(wall & c.rect(150, S - 35, 191, S - 35), 'wood', 6)
    c.fill(c.rect(163, S - 57, 177, S - 44), 'white', 2)
    c.fill(c.rect(164, S - 56, 176, S - 45), 'glass', 1 if not night else 2)
    c.fill(c.poly([(164, S - 56), (172, S - 56), (164, S - 47)]), 'glass', 3)
    c.fill(c.rect(170, S - 57, 170, S - 44), 'white', 2)
    c.fill(c.rect(161, S - 41, 179, S - 37), 'wood', 1)
    c.fill(c.rect(161, S - 42, 179, S - 38), 'wood', 5)
    for q in (164, 167, 168, 171, 174, 175):
        c.dot(q, S - 40, 'wood', 1)
    c.fill(c.rect(163, S - 29, 175, S - 6), 'wood', 1)
    c.fill(c.rect(164, S - 28, 174, S - 6), 'white', 3)
    c.fill(c.rect(174, S - 28, 174, S - 6), 'white', 1)
    c.fill(c.rect(166, S - 26, 172, S - 18), 'glass', 1 if not night else 3)
    c.fill(c.rect(166, S - 26, 168, S - 22), 'glass', 2 if not night else 4)
    c.fill(c.rect(166, S - 14, 172, S - 9), 'white', 2)
    c.dot(173, S - 15, 'steel', 0)
    c.fill(c.rect(180, S - 25, 187, S - 15), 'wood', 2)
    c.fill(c.rect(181, S - 24, 186, S - 16), 'glass', 1 if not night else 3)
    c.fill(c.rect(181, S - 24, 183, S - 21), 'glass', 2 if not night else 4)
    c.fill(c.rect(152, S - 25, 158, S - 15), 'wood', 2)
    c.fill(c.rect(153, S - 24, 157, S - 16), 'glass', 1 if not night else 3)
    # deep eave: its shadow across the front, then the soffit and fascia
    c.shade(c.poly([(170, S - 72), (143, S - 6), (149, S - 6), (171, S - 58)]) & wall, -2, ['wood', 'white'] + ([] if night else ['glass']))
    c.shade(c.poly([(170, S - 72), (197, S - 6), (194, S - 6), (170, S - 63)]) & wall, -1, ['wood'])
    for o, l in ((-2, 5), (-1, 5), (0, 4), (1, 3), (2, 1)):
        c.fill(c.line(136 + o, S, 169 + o, S - 79), 'rust' if o < 2 else 'wood', min(4, l))
    for o, l in ((-2, 1), (-1, 2), (0, 2), (1, 3), (2, 0)):
        c.fill(c.line(204 + o, S, 171 + o, S - 79), 'rust' if o > -2 else 'wood', l)
    c.fill(c.rect(168, S - 81, 172, S - 78), 'rust', 4)
    # ---- porch: floor, skirt, posts and rail, steps
    c.fill(c.rect(108, S - 6, 163, S - 5), 'wood', 5)
    c.fill(c.rect(177, S - 6, 206, S - 5), 'wood', 5)
    c.fill(c.rect(108, S - 4, 163, S + 2), 'wood', 0)
    c.fill(c.rect(177, S - 4, 206, S + 2), 'wood', 0)
    for q in list(range(110, 163, 7)) + [180, 188, 196, 204]:
        c.fill(c.rect(q, S - 4, q, S + 2), 'wood', 1)

    def rail(x0, x1):
        c.shade(c.rect(x0, S - 9, x1, S - 6), -1, ['wood', 'white'])
        for q in range(x0 + 2, x1, 4):
            c.fill(c.rect(q, S - 15, q, S - 7), 'wood', 5 if q % 3 else 4)
            c.fill(c.rect(q + 1, S - 15, q + 1, S - 7), 'wood', 1)
        c.fill(c.rect(x0, S - 17, x1, S - 17), 'wood', 6)
        c.fill(c.rect(x0, S - 16, x1, S - 16), 'wood', 3)
        for q in (x0, x1 - 1):
            c.fill(c.rect(q, S - 19, q + 1, S - 5), 'wood', 5)
            c.fill(c.rect(q + 1, S - 18, q + 1, S - 5), 'wood', 2)
    rail(127, 162)
    rail(178, 205)
    for k in range(3):
        c.fill(c.rect(162 - k * 2, S - 5 + k * 3, 178 + k * 2, S - 5 + k * 3), 'wood', 6)
        c.fill(c.rect(162 - k * 2, S - 4 + k * 3, 178 + k * 2, S - 3 + k * 3), 'wood', 2)
        c.fill(c.rect(162 - k * 2, S - 3 + k * 3, 178 + k * 2, S - 3 + k * 3), 'wood', 1)
    # the house's own shadow on the ground, away from the sun
    c.shade(c.poly([(93, S + 1), (113, S - 2), (138, S + 3), (228, S + 3), (252, S + 1), (252, S + 5), (150, S + 7), (100, S + 5)]), -1, ['grass', 'gravel'])
    for q in (50, 58, 84, 98, 106, 212, 221, 233):        # weeds against the walls
        c.stamp(R.choice(TUFT), q, S - 3, 'grass', 0, 0, 5)
    if chairs and front:
        for kind, col, x0, y0, fl in ((CHAIR_SIDE, 'teal', 66, 0, False), (CHAIR_SIDE, 'red', 116, -2, False), (CHAIR_BACK, 'red', 140, 2, False),
                                      (CHAIR_BACK, 'teal', 184, 3, True), (CHAIR_SIDE, 'red', 214, -1, True)):
            yb = gy + 1 + y0
            c.shade(c.poly([(x0 + 2, yb + 18), (x0 + 18, yb + 17), (x0 + 30, yb + 19), (x0 + 24, yb + 21), (x0 + 5, yb + 21)]), -1, ['grass', 'gravel'])
            c.stamp(kind, x0, yb, col, 0, 0, 4, fl)
    if frame:
        conifer(c, R, 'pine', 6, gy + 14, 128, 27, lo=0, hi=3 if not night else 2, lift=-1)
    im = c.image(P)
    return (im, c, P) if layer else im


if __name__ == '__main__':
    import sys
    a = cabin(256, 148, 118)
    b = cabin(256, 224, 168, 'night', chairs=False)
    if len(sys.argv) > 2:
        x, y, ww, hh, z = map(int, sys.argv[2:7])
        a.crop((x, y, x + ww, y + hh)).resize((ww * z, hh * z), 0).save(sys.argv[1])
    else:
        W = Image.new('RGB', (512, 224))
        W.paste(a, (0, 0))
        W.paste(b, (256, 0))
        W.resize((1536, 672), 0).save(sys.argv[1])
