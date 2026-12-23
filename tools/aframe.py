"""The title: the A-frame at last light, big, from where the chairs are. Its proportions come from the photo of it
(crop units: X, Y); the light is ours: the sun just gone behind the maples, lamps on inside, a fire going out front."""
import math
import random
import numpy as np
from PIL import Image
from px import Canvas, leaves, conifer, bands, spread, TUFT, LEAF_S
import solid

W, H = 256, 224
# few colours, shared wherever two materials can (the picture has six palettes, one of them the logo's: 'wood')
P = {
    'sky': ['#101848', '#1c2460', '#343078', '#583c88', '#885090', '#c06888', '#f08c70', '#f8b868', '#f8d480'],
    'far': ['#302440', '#583c70', '#784478'],
    'bark': ['#180c28', '#302440', '#4c384c', '#745450', '#e09060'],
    'leaf': ['#302440', '#4c384c', '#686040', '#a08840', '#d8a858', '#f8d480'],
    'pine': ['#0c0c20', '#0c1c28', '#14302c', '#284830', '#586c38'],
    'wood': ['#180818', '#281020', '#381828', '#602c30', '#904830', '#c07038', '#e8a858', '#f8d890'],
    'grey': ['#180c28', '#302440', '#4c384c', '#745450', '#b08c68', '#e8c088'],
    'roof': ['#0c0c20', '#181830', '#282848', '#383860', '#505c88', '#8078a0'],
    'rust': ['#180c28', '#381828', '#602c30', '#884038', '#c07058'],
    'lamp': ['#c07038', '#e8a858', '#f8b868', '#f8d890', '#f8f0c8'],
    'white': ['#4c384c', '#745450', '#b08c68', '#e8c088', '#f8d890', '#f8f0c8'],
    'grass': ['#0c0c20', '#0c1c28', '#14302c', '#284830', '#586c38', '#a08840'],
    'gravel': ['#180c28', '#302440', '#4c384c', '#745450', '#b08058', '#d8a858', '#f8d480'],
    'red': ['#180c28', '#500c24', '#901c30', '#cc3034', '#f05c40', '#f8a068'],
    'teal': ['#0c0c20', '#0c3448', '#146070', '#209898', '#60ccb0', '#c0f0c0'],
    'steel': ['#0c0c20', '#383860', '#505c88', '#8078a0', '#e8c088'],
    'stone': ['#180c28', '#302440', '#4c384c', '#b08058', '#d8a858'],
}
K, OX, OY = .112, 112.4, 32.                       # photo crop -> screen: the peak goes between the two words


def X(x): return OX + (x - 390) * K
def Y(y): return OY + (y - 95) * K
def Q(*pts): return [(X(x), Y(y)) for x, y in pts]


PANE = (40, 112, 63, 127)                           # on the 8 px grid: title.s walks people past behind it
FIRE = (197, 198)                                   # its foot on the ground


def glow(x, y, reach=64.):
    return 1 / (1 + (np.hypot(x - FIRE[0], (y - FIRE[1] + 8) * 1.15) / reach) ** 2)


FONT = {'A': ('.#.', '#.#', '###', '#.#', '#.#'), 'N': ('#..#', '##.#', '#.##', '#..#', '#..#'), 'O': ('###', '#.#', '#.#', '#.#', '###'), 'T': ('###', '.#.', '.#.', '.#.', '.#.'),
        'H': ('#.#', '#.#', '###', '#.#', '#.#'), 'E': ('###', '#..', '##.', '#..', '###'), 'R': ('##.', '#.#', '##.', '#.#', '#.#'), 'W': ('#...#', '#...#', '#.#.#', '##.##', '#...#'),
        'L': ('#..', '#..', '#..', '#..', '###'), 'D': ('##.', '#.#', '#.#', '#.#', '##.')}


def paint():
    c = Canvas(W, H, P)
    R = random.Random(12)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    gl = glow(xx, yy)
    rect = lambda a, b, d, e: c.rect(int(round(a)), int(round(b)), int(round(d)), int(round(e)))

    # ---- the sky: blue overhead, the sun just gone
    bands(c, R, 'sky', 0, 124, [0, 0, 1, 2, 3, 4, 5, 6, 7, 8])
    c.fill(c.rect(0, 122, W, H), 'sky', 8)
    # ---- the hill of trees behind, hazy, then the maples' poles
    for i in range(W):
        t = 104 - 9 * math.sin(i * .02 + .4) - 3 * math.sin(i * .07)
        c.fill(c.rect(i, int(t), i, 170), 'far', 1)
        if (i * 7) % 5 < 2:
            c.dot(i, int(t) - 1, 'far', 1); c.dot(i, int(t) - 2, 'far', 2)
    for px_, py in spread(R, lambda a, b: b > 100, (0, 98, W, 150), 7):
        c.stamp(R.choice(LEAF_S), int(px_), int(py), 'far', -1, 0, 2)

    def pole(x, top, wid, lean, foot=168, limbs=(), v0=1):
        n = foot - top
        for k in range(n):
            f = k / n
            x_ = x + lean * (1 - f) ** 1.6
            ww = max(1, round(wid * (.4 + .6 * f)))
            for j in range(ww):
                c.dot(int(x_) + j, top + k, 'bark', max(0, v0 + (1 if j == 0 and ww > 1 else 0) - ((k * 3 + j * 5 + int(x)) % 19 < 2)))
        for f, side, ln in limbs:
            bx, by = x + lean * (1 - f) ** 1.6, top + f * n
            for k in range(ln):
                q = k / ln
                X_, Y_ = bx + side * k * (.85 - .35 * q), by - k * (.7 + .5 * q)
                c.dot(int(X_), int(Y_), 'bark', v0)
                if k in (ln // 2, ln * 3 // 4):
                    for m in range(ln // 3):
                        c.dot(int(X_ + side * m * .9 + side), int(Y_ - m * .5), 'bark', v0)
    for x, top, l in ((6, 46, 3), (19, 58, -2), (31, 44, 2), (47, 52, -3), (58, 47, 2), (71, 60, 3), (79, 50, -2), (88, 63, 2), (150, 58, 2), (163, 48, -3), (171, 60, 2), (182, 45, 2), (193, 56, -2), (214, 47, 3), (226, 60, -2), (236, 50, 2), (248, 57, -3)):
        pole(x, top, 1 + (x % 3 == 0), l, limbs=[(R.uniform(.1, .2), R.choice([-1, 1]), R.randrange(8, 13)), (R.uniform(.22, .4), R.choice([-1, 1]), R.randrange(7, 12))], v0=1 + (x % 4 == 0))
    # the young leaves, the last sun coming through them
    for x, y, k in ((10, 62, 1), (38, 58, 1.15), (66, 66, .95), (171, 66, .9), (186, 60, 1.05), (240, 64, 1.1)):
        for dx, dy, rx, ry, b in ((12, 9, 9, 5, 1), (-11, 10, 9, 5, 1), (0, 9, 10, 5, 1), (10, 0, 9, 6, 2), (-10, 1, 9, 6, 2), (0, -6, 9, 6, 3), (3, 2, 7, 4, 2)):
            leaves(c, R, 'leaf', [(x + dx * k, y + dy * k, rx * k, ry * k)], sun=(.2, .95), base=b - 1, span=3, gap=4.8, hi=5, lo=0)
    for x, top, wid, l in ((40, 40, 3, -4), (190, 42, 3, 4), (244, 41, 2, -3), (9, 43, 2, 3)):
        pole(x, top, wid, l, limbs=[(.12, -1, 13), (.17, 1, 14), (.28, -1, 11), (.33, 1, 12)], v0=0)
    # the spruce by the stovepipe, a cedar in at the left
    conifer(c, R, 'pine', 226, 166, 78, 17, sun=-1, hi=3)
    conifer(c, R, 'pine', 246, 172, 126, 25, sun=-1, hi=4)

    # ---- the ground: lawn behind, and the yard
    c.fill(c.rect(0, 152, W, H), 'grass', 1)
    for px_, py in spread(R, lambda a, b: True, (0, 152, W, H), 5.5, 4000):
        c.stamp(R.choice(TUFT), int(px_), int(py) - 3, 'grass', -1 + int(gl[min(H - 1, int(py)), min(W - 1, max(0, int(px_)))] * 2.6) + R.choice([-1, 0, 0]), 0, 4)

    # ==== boards: upright planks, each its own piece, lit by the fire where it reaches
    def planks(mask, name, step, base, x0=0, lit=2.6, grain=True, reach=64., cap=7):
        g = glow(xx, yy, reach)
        for n, bx in enumerate(np.arange(x0, x0 + 300, step)):
            a, b = int(round(bx)), int(round(bx + step)) - 1
            m = mask & c.rect(a, 0, b, H)
            if not m.any():
                continue
            j = [0, .3, -.45, .1, .55, -.2, .4, -.6, .15, -.1, .35][(n * 7 + int(x0)) % 11]
            v = base + j + lit * g
            c.mat[m] = c.m(name)
            c.lev[m] = np.clip(np.floor(v + .5), 0, cap)[m]
            c.shade(mask & c.rect(a, 0, a, H), -1, [name])
            if grain:
                r2 = random.Random(n * 91 + int(x0))
                ys = np.where(m.any(1))[0]
                for _ in range(max(1, len(ys) // 13)):
                    y_ = r2.randrange(ys[0], ys[-1] + 1); x_ = r2.randrange(a + 1, max(a + 2, b + 1))
                    c.shade(m & c.rect(x_, y_, x_, y_ + r2.randrange(2, 6)), -1, [name])

    # ---- the middle of the house, running off left: rust shingles, a deep eave, the wall behind the porch
    rf = c.poly([(0, 78), (92, 76.5), (81, 97), (0, 98)])
    c.fill(rf, 'rust', 2)
    for n, y_ in enumerate(range(77, 99, 3)):
        c.fill(rf & c.rect(0, y_, W, y_), 'rust', 1)
        for x_ in range(-4 + (n * 5) % 8, 96, 8):
            c.fill(rf & c.rect(x_, y_, x_, y_ + 2), 'rust', 1)
            if (x_ * 3 + n * 5) % 11 < 4:
                c.fill(rf & c.rect(x_ + 1, y_ + 1, x_ + 6, y_ + 2), 'rust', 3 if (x_ + n) % 3 else 1)
    c.fill(c.rect(0, 77, 92, 77) & rf, 'rust', 4)
    wall = c.rect(0, 101, 92, 164)
    planks(wall, 'wood', 5.4, 1.4, 1, lit=3.0, reach=80)
    c.shade(c.rect(0, 98, 92, 110), -1, ['wood']); c.shade(c.rect(0, 98, 92, 104), -1, ['wood'])
    c.fill(c.rect(0, 98, 84, 100), 'rust', 1); c.fill(c.rect(0, 98, 84, 98), 'rust', 3); c.fill(c.rect(0, 101, 86, 101), 'wood', 0)
    # its window (somebody's in) and its white door, half off the screen
    def window(x0, y0, x1, y1, bars, sash='wood', sl=4, curtain=False):
        c.fill(rect(x0 - 2, y0 - 2, x1 + 2, y1 + 2), sash, sl)
        c.fill(rect(x0 - 2, y1 + 2, x1 + 2, y1 + 2), sash, sl - 2); c.fill(rect(x1 + 2, y0 - 2, x1 + 2, y1 + 2), sash, sl - 1)
        c.fill(rect(x0 - 1, y0 - 1, x1 + 1, y1 + 1), 'wood', 1)
        k = rect(x0, y0, x1, y1)
        cx, cy = (x0 + x1) / 2, y0 + (y1 - y0) * .42
        d = np.hypot((xx - cx) / (x1 - x0), (yy - cy) / (y1 - y0))
        for lim, l in ((9, 1), (.60, 2), (.42, 3), (.2, 4)):
            c.fill(k & (d < lim), 'lamp', l)
        for b in bars:
            c.fill(rect(*b), 'wood', 2)
    window(PANE[0], PANE[1], PANE[2], PANE[3], [(51, 112, 51, 127), (40, 119, 63, 119)])
    c.fill(c.rect(0, 107, 11, 164), 'wood', 1); c.fill(c.rect(0, 109, 9, 164), 'white', 1); c.fill(c.rect(0, 112, 6, 128), 'white', 0); c.fill(c.rect(9, 109, 9, 164), 'white', 2)

    # ---- the lean-to on the right, its low roof, the stovepipe
    lt = c.poly(Q((920, 650), (1395, 735), (1372, 1290), (1060, 1290)))
    planks(lt, 'grey', 4.6, 1.0, 172, lit=3.0, reach=58, cap=5)
    c.shade(c.poly(Q((960, 680), (1385, 760), (1385, 850), (960, 770))), -1, ['grey'])
    c.fill(c.poly(Q((920, 628), (1405, 712), (1412, 772), (920, 690))), 'roof', 2)
    c.fill(c.line(X(968), Y(638), X(1405), Y(714)), 'roof', 5)
    c.fill(c.poly(Q((1400, 712), (1428, 876), (1372, 876), (1372, 770))), 'roof', 1)
    # shingles in long courses, sweeping back and down
    A, B_, C_, D_, E_ = (390, 95), (758, 402), (892, 612), (1062, 924), (926, 892)
    roof = c.poly(Q(A, B_, C_, D_, E_))
    c.fill(roof, 'roof', 2)
    front = np.array([X(E_[0]) - X(A[0]), Y(E_[1]) - Y(A[1])])
    for n in range(0, 34):                             # course lines run from the barge board back to the skyline
        f = n / 33
        x0_, y0_ = X(A[0]) + front[0] * f, Y(A[1]) + front[1] * f
        # the far end of the same course, along the skyline
        g = f * 3
        pts = [A, B_, C_, D_]
        i = min(2, int(g)); q = g - i
        x1_, y1_ = X(pts[i][0] + (pts[i + 1][0] - pts[i][0]) * q), Y(pts[i][1] + (pts[i + 1][1] - pts[i][1]) * q)
        c.fill(roof & c.line(x0_, y0_, x1_, y1_), 'roof', 1)
        ln = math.hypot(x1_ - x0_, y1_ - y0_)
        r2 = random.Random(n * 7)
        t = r2.uniform(1, 6)
        while t < ln - 2:                              # a tab lit here and there
            if r2.random() < .5:
                xa, ya = x0_ + (x1_ - x0_) * t / ln, y0_ + (y1_ - y0_) * t / ln
                for m in range(r2.randrange(2, 5)):
                    xm, ym = int(xa + m), int(ya + (y1_ - y0_) / ln * m) + 2
                    if 0 <= xm < W and roof[ym, xm] and c.lev[ym, xm] == 2:
                        c.lev[ym, xm] = 3
            t += r2.uniform(5, 9)
    sk = Q(A, B_, C_, D_)
    for a, b in zip(sk, sk[1:]):                       # the sky along its edge
        c.fill(c.line(a[0] + 1, a[1] + 1, b[0], b[1]) & roof, 'roof', 5)
    # the pipe
    px0, px1, pt, pb = 170, 176, 46, Y(600)
    c.fill(rect(px0, pt, px1, pb), 'steel', 1)
    c.fill(rect(px0, pt, px0, pb), 'steel', 4); c.fill(rect(px0 + 1, pt, px0 + 1, pb), 'steel', 2); c.fill(rect(px0 + 3, pt, px0 + 4, pb), 'steel', 2); c.fill(rect(px1, pt, px1, pb), 'steel', 0)
    for y_ in (Y(385), Y(520)):
        c.fill(rect(px0, y_, px1, y_), 'steel', 0)
    c.fill(rect(px0 - 1, pt - 1, px1 + 1, pt + 1), 'steel', 2); c.fill(rect(px0 - 1, pt - 1, px1 + 1, pt - 1), 'steel', 4); c.fill(rect(px0, pt + 2, px1, pt + 2), 'steel', 0)
    c.fill(rect(px0 - 2, Y(600), px1 + 2, Y(625)), 'steel', 2); c.fill(rect(px0 - 2, Y(600), px1 + 2, Y(600)), 'steel', 4)
    c.fill(c.poly([(px0 - 1, Y(632)), (px1 + 1, Y(632)), (px1 + 3, Y(690)), (px0 - 3, Y(690))]), 'steel', 1)      # its skirt, down on the roof
    c.fill(c.line(px0 - 1, Y(632), px0 - 3, Y(690)), 'steel', 3); c.fill(c.line(px0 + 2, Y(640), px0 + 1, Y(688)), 'steel', 2)
    c.fill(c.line(px0 - 3, Y(694), px1 + 3, Y(694)), 'steel', 0)
    c.fill(c.line(X(640), Y(300), 169, Y(340)), 'steel', 0)

    # ---- the front of the A-frame
    gable = c.poly(Q((390, 100), (932, 900), (1000, 1000), (1000, 1290), (100, 1290), (100, 690)))
    planks(gable, 'wood', 5.0, 2.0, 82, lit=2.9, reach=74)
    # shade under the overhang: deepest up in the peak
    L0, L1 = (390, 120), (100, 700); R1 = (926, 900)
    def off(a, b):                                    # distance inside an edge, in pixels
        ax, ay, bx, by = X(a[0]), Y(a[1]), X(b[0]), Y(b[1])
        n = math.hypot(bx - ax, by - ay)
        return np.abs((xx + .5 - ax) * (by - ay) - (yy + .5 - ay) * (bx - ax)) / n
    dr, dl = off(A, R1), off(A, L1)
    c.shade(gable & (dr < 13), -1, ['wood']); c.shade(gable & (dr < 8), -1, ['wood'])
    c.shade(gable & (yy < Y(400)), -1, ['wood'])
    # the overhang's boards on the left, warm underneath, then the barge boards
    sof = c.poly(Q((390, 95), (392, 190), (182, 660), (108, 672)))
    for n in range(13):
        f0, f1 = n / 13, (n + 1) / 13
        seg = c.poly([(X(390 + (108 - 390) * f0), Y(95 + 577 * f0)), (X(392 + (182 - 392) * f0), Y(190 + 470 * f0)), (X(392 + (182 - 392) * f1), Y(190 + 470 * f1)), (X(390 + (108 - 390) * f1), Y(95 + 577 * f1))])
        c.fill(seg & sof, 'wood', 3 + (n > 5) + ((n * 5) % 3 == 0) - (n % 2 == 0))
    c.fill(c.line(X(392), Y(180), X(186), Y(655), 2), 'wood', 5); c.fill(c.line(X(392) + 1, Y(190), X(186) + 1, Y(660)), 'wood', 2)
    c.fill(c.line(X(388), Y(92), X(106), Y(674), 2), 'grey', 4); c.fill(c.line(X(388) - 1, Y(92), X(106) - 1, Y(674)), 'grey', 5)
    for d_, l_ in ((-2, 0), (-1, 1), (0, 3), (1, 4)):
        for y_ in range(int(Y(92)), int(Y(905))):
            f_ = (y_ - Y(92)) / (Y(905) - Y(92))
            x_ = int(X(392) + (X(934) - X(392)) * f_) + d_
            if d_ > -2 or f_ > .05:
                c.dot(x_, y_, 'grey' if d_ > -2 else 'wood', l_ + (1 if d_ > 0 and glow(x_, y_, 60) > .42 else 0))
    c.fill(c.rect(int(X(384)), int(Y(88)), int(X(398)), int(Y(100))), 'grey', 5)
    # the loft window, lit; driftwood over it; the beam
    window(X(415), Y(425), X(548), Y(588), [(X(481), Y(425), X(481), Y(588)), (X(415), Y(505), X(548), Y(505))], sl=4)
    c.stamp(['..3..4....', '.344443.3.', '3233443343', '..12.221..'], int(X(395)), int(Y(345)), 'grey')
    bm = c.poly(Q((192, 628), (680, 588), (684, 612), (186, 658)))
    c.fill(bm, 'wood', 4); c.fill(c.line(X(192), Y(628), X(680), Y(588)), 'wood', 5); c.fill(c.line(X(186), Y(662), X(684), Y(616)), 'wood', 0)
    # the narrow windows either side, and the white door
    window(X(232), Y(800), X(300), Y(1010), [(X(232), Y(905), X(300), Y(905))], sl=3)
    window(X(682), Y(770), X(752), Y(960), [(X(682), Y(868), X(752), Y(868))], sl=3)
    dx0, dy0, dx1, dy1 = X(392), Y(738), X(580), Y(1256)
    c.fill(rect(dx0 - 2, dy0 - 2, dx1 + 2, dy1), 'wood', 4); c.fill(rect(dx0 - 1, dy0 - 1, dx1 + 1, dy1), 'wood', 0)
    dk = rect(dx0, dy0, dx1, dy1)
    c.mat[dk] = c.m('white'); c.lev[dk] = np.clip(np.floor(2.5 + 2.6 * gl), 0, 5)[dk]
    dw = dx1 - dx0
    for a, b in ((.05, .17), (.22, .52), (.57, .93)):   # six panels, each a groove and a lit lip
        for s in (.12, .56):
            q0, q1, r0, r1 = dx0 + dw * s, dx0 + dw * (s + .32), dy0 + (dy1 - dy0) * a, dy0 + (dy1 - dy0) * b
            c.shade(rect(q0, r0, q1, r0) | rect(q0, r0, q0, r1), -1, ['white']); c.shade(rect(q0, r1, q1, r1) | rect(q1, r0, q1, r1), 1, ['white'])
    c.fill(rect(dx0 + 2, Y(1005), dx0 + 3, Y(1015)), 'lamp', 3)
    # the sign
    sx, sy, sw = 104, 89, 37
    c.shade(c.rect(sx + 2, sy + 14, sx + sw, sy + 15) | c.rect(sx + sw, sy + 3, sx + sw + 1, sy + 14), -1, ['wood'])
    pl = c.rect(sx, sy + 1, sx + sw - 1, sy + 12) | c.rect(sx + 2, sy, sx + sw - 4, sy + 13) | c.rect(sx - 1, sy + 4, sx + sw, sy + 9)
    c.fill(pl, 'grey', 4)
    c.fill(c.rect(sx + 2, sy, sx + sw - 4, sy) | c.rect(sx, sy + 1, sx + 1, sy + 1) | c.rect(sx, sy + 1, sx, sy + 3) | c.rect(sx - 1, sy + 4, sx - 1, sy + 8), 'grey', 5)
    c.fill(c.rect(sx + 1, sy + 13, sx + sw - 3, sy + 13) | c.rect(sx + sw - 1, sy + 9, sx + sw - 1, sy + 12) | c.rect(sx + sw, sy + 4, sx + sw, sy + 9), 'grey', 3)
    for a_, b_, n_ in ((3, 1, 9), (25, 1, 6), (1, 7, 4), (31, 7, 4), (30, 11, 5), (2, 11, 4)):
        c.fill(c.rect(sx + a_, sy + b_, sx + a_ + n_, sy + b_), 'grey', 5 if b_ == 1 else 3)
    for word, tx, ty in (('ANOTHER', sx + 4, sy + 2), ('WORLD', sx + 7, sy + 8)):
        for ch in word:
            for j, r_ in enumerate(FONT[ch]):
                for i, v in enumerate(r_):
                    if v == '#':
                        c.dot(tx + i, ty + j, 'wood', 0)
            tx += len(FONT[ch][0]) + 1

    # ---- the deck: floor, joists' dark, steps, rails
    fl, fb = int(Y(1262)), int(Y(1340))
    def post(x0, y0, x1, y1, l):
        c.fill(rect(x0, y0, x1, y1), 'grey', l); c.fill(rect(x0, y0, x0, y1), 'grey', max(0, l - 1)); c.fill(rect(x1, y0, x1, y1), 'grey', min(5, l + 1)); c.fill(rect(x0, y0, x1, y0), 'grey', min(5, l + 1))
    def rail(x0, x1, top, gap=5.2, w_=2):
        for bx in np.arange(x0, x1 - 1, gap):          # balusters against the lit wall
            l = 1 + int(2.7 * glow(bx, 150, 62))
            c.fill(rect(bx, top + 3, bx + w_ - 1, fl), 'grey', l); c.fill(rect(bx + w_ - 1, top + 3, bx + w_ - 1, fl), 'grey', l + 1); c.fill(rect(bx - 1, top + 3, bx - 1, fl) , 'wood', 0)
        l = 2 + int(2.7 * glow((x0 + x1) / 2, 140, 66))
        c.fill(rect(x0 - 1, top, x1, top + 2), 'grey', l); c.fill(rect(x0 - 1, top, x1, top), 'grey', min(5, l + 1)); c.fill(rect(x0 - 1, top + 3, x1, top + 3), 'wood', 0)
    # the barbecue under its cover, behind the right-hand rail
    bb = (((xx - X(840)) / 13.5) ** 2 + ((yy - Y(960)) / 9.) ** 2 < 1) & (yy < Y(975)) | rect(X(735), Y(965), X(945), fl)
    c.fill(bb, 'roof', 1); c.fill(bb & (((xx - X(850)) / 13) ** 2 + ((yy - Y(975)) / 9.5) ** 2 > .72) & (yy < Y(950)), 'roof', 4); c.fill(bb & rect(X(915), Y(965), X(945), fl), 'roof', 2)
    rtop = int(Y(935))
    c.fill(rect(22, fl - 12, 40, fl - 1), 'teal', 2); c.fill(rect(22, fl - 12, 40, fl - 11), 'teal', 1); c.fill(rect(21, fl - 15, 41, fl - 13), 'white', 2); c.fill(rect(21, fl - 15, 41, fl - 15), 'white', 4)
    rail(X(640), X(975), int(Y(920)))
    rail(0, X(205), rtop)
    c.fill(c.rect(0, fl, int(X(1010)), fl + 1), 'grey', 3); c.fill(c.rect(0, fl + 2, int(X(1010)), fb), 'grey', 1); c.fill(c.rect(0, fl + 2, int(X(1010)), fl + 2), 'grey', 0)
    for a_ in range(-3, int(X(1010)), 13):                # its face, a board at a time
        k_ = c.rect(a_, fl + 3, min(int(X(1010)), a_ + 12), fb)
        c.fill(k_, 'grey', 1 + int(2.6 * glow(a_ + 6, 165, 44))); c.fill(c.rect(a_, fl + 3, a_, fb), 'grey', 0)
        c.fill(c.rect(a_, fl, min(int(X(1010)), a_ + 12), fl + 1), 'grey', 3 + int(2.2 * glow(a_ + 6, 163, 44)))
    c.fill(c.rect(0, fb + 1, int(X(1010)), int(Y(1420))), 'wood', 0)
    post(X(962), Y(912), X(1005), Y(1400), 3)
    # steps, coming down to us between two sloping rails
    st = [(1262, 215, 560, 0), (1330, 205, 540, 1), (1400, 192, 520, 2), (1470, 180, 505, 3)]
    for n, (y_, a, b, k_) in enumerate(st):
        c.fill(rect(X(a), Y(y_), X(b), Y(y_) + 7), 'wood', 0)
        l = 3 + (n in (1, 2))
        c.fill(rect(X(a), Y(y_), X(b), Y(y_) + 2), 'grey', min(5, l + 1)); c.fill(rect(X(a), Y(y_) + 2, X(b), Y(y_) + 2), 'grey', l - 1)
    for (x0_, y0_), (x1_, y1_), side in (((222, 945), (100, 1195), 0), ((585, 945), (465, 1195), 1)):
        l = 3 + side
        c.fill(c.poly([(X(x0_ - 6), Y(y0_)), (X(x0_ + 26), Y(y0_)), (X(x1_ + 28), Y(y1_)), (X(x1_ - 8), Y(y1_))]), 'grey', l)
        c.fill(c.line(X(x0_ - 6), Y(y0_), X(x1_ - 8), Y(y1_)), 'grey', min(5, l + 1)); c.fill(c.line(X(x0_ + 26), Y(y0_), X(x1_ + 28), Y(y1_)), 'grey', 1)
        for q in (.3, .55, .8):
            bx, by = X(x0_ + (x1_ - x0_) * q + 14), Y(y0_ + (y1_ - y0_) * q) + 4
            c.fill(rect(bx, by, bx + 1, by + 24 + q * 6), 'grey', l - 1); c.fill(rect(bx + 1, by, bx + 1, by + 24 + q * 6), 'grey', l)
        post(X(x0_ - 4), Y(y0_ - 12), X(x0_ + 28), Y(1290), 2 + side)
        post(X(x1_ - 10), Y(y1_ - 8), X(x1_ + 34), Y(1500), 3 + side)

    # ---- the yard: gravel from the steps to the fire, warm where the fire is
    e0 = 186 + 3 * np.sin(np.arange(W) * .06 + 1) + 1.5 * np.sin(np.arange(W) * .21)
    e0 = np.where(np.arange(W) < 34, e0 + (34 - np.arange(W)) * .5, e0); e0[86:128] = 184
    gm = yy >= e0[None, :]
    gm[:184] = False
    keep = np.isin(c.mat, [c.m('grey')]) & (yy < 190)
    gm &= ~keep
    c.mat[gm] = c.m('gravel')
    g2 = glow(xx, yy, 46)
    ed = np.sin(xx * .31 + yy * 1.7) * .16 + np.sin(xx * .083 - yy * .9) * .14
    c.lev[gm] = np.clip(np.floor(1.35 + 4.6 * g2 + ed - .5 * (yy > 214)), 0, 6)[gm]
    door = gm & (np.abs(xx - 104 + (yy - 184) * .18) < 13 + (yy - 184) * .35) & (yy < 206)
    for px_, py in spread(R, lambda a, b: True, (0, 186, W, H), 6.5, 4000):
        ix, iy = int(px_), int(py)
        if ix < W - 4 and iy < H - 2 and gm[iy, ix] and gm[iy, ix + 3]:
            l = int(c.lev[iy, ix])
            for j, r_ in enumerate(R.choice([['34', '21', '10'], ['.43', '321', '.10'], ['33', '11'], ['1.', '.1'], ['.1.1', '1...'], ['3']])):
                for i, v in enumerate(r_):
                    if v != '.':
                        c.dot(ix + i, iy + j, 'gravel', max(0, min(6, l + int(v) - 2)))
    # grass leaning in along the gravel's edge
    for x in range(-2, W, 4):
        if not 80 < x < 126:
            c.stamp(R.choice(TUFT), x + R.randrange(-1, 2), int(e0[min(W - 1, max(0, x))]) - R.randrange(3, 5), 'grass', -1 + int(3 * glow(x, 186, 50)), 0, 5)

    # ---- the pit and the chairs, solid (title/solid.py)
    fp = (2.1, .25, 4.6)
    fx = solid.cam((fp[0], 0, fp[2]))
    lights = [(fp, 5.2, 1.5), ((-.2, 2.2, 7.6), 1.0, 3.0)]
    def sit(pos, turn, name, amb=1.0, edge=False):
        L, I, Z = solid.raster(solid.chair(), pos, turn, W, H, lights, amb=amb)
        on = ~np.isnan(L)
        sh = np.zeros((H, W), bool)                    # its shadow, thrown away from the fire
        dx, dz = pos[0] - fp[0], pos[2] - fp[2]
        cx, cy, _ = solid.cam((pos[0] + dx * .18, 0, pos[2] + dz * .18))
        sh = ((xx - cx) / 19) ** 2 + ((yy - cy) / 4.2) ** 2 < 1
        c.shade(sh, -1, ['gravel', 'grass']); 
        c.mat[on] = c.m(name); c.lev[on] = np.clip(np.floor(L[on]), 0, 5)
        ed = on & ((np.roll(I, 1, 1) != I) & (np.roll(I, 1, 1) >= 0) & (np.roll(Z, 1, 1) < Z + .5))
        c.lev[ed] = np.maximum(0, c.lev[ed] - 1)
        if edge:                                       # its boards nearest the fire have the light along them
            e = on & ~np.roll(on, 1, 1) | on & ((np.roll(I, 1, 1) != I) & (np.roll(Z, 1, 1) > Z + .12))
            e &= (xx < edge); e &= np.roll(e, 1, 0) | np.roll(e, -1, 0)
            c.lev[e] = np.maximum(c.lev[e], 4)
        rim = np.zeros((H, W), bool)
        for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            rim |= np.roll(on, (a, b), (0, 1))
        rim &= ~on; rim[:, 0] = rim[:, -1] = rim[0] = rim[-1] = False
        c.mat[rim] = c.m(name); c.lev[rim] = 0
    # stones round the fire, back ones first
    def stones(front):
        for k in range(11):
            a = k / 11 * 6.283 + .2
            if (math.sin(a) > 0) != front:
                continue
            x_, y_ = FIRE[0] + math.cos(a) * 16, FIRE[1] + math.sin(a) * 5.4 + 1
            r_ = 3.4 + (k * 7 % 3) * .5
            d = np.hypot((xx - x_) / r_, (yy - y_) / (r_ * .72))
            c.fill(d < 1.22, 'stone', 0); c.fill(d < 1, 'stone', 1 if front else 3)
            tx, ty = (FIRE[0] - x_) / 16, (FIRE[1] - 5 - y_) / 9
            c.fill(np.hypot((xx - x_ - tx * 1.3) / r_, (yy - y_ - ty * 1.2) / (r_ * .72)) < .62, 'stone', 3 if front else 4)
            if front:
                c.fill((d < 1) & (yy < y_ - r_ * .3), 'stone', 4)
    sit((3.95, 0, 5.75), -2.05, 'teal', 1.6)
    stones(False)
    pit = ((xx - FIRE[0]) / 14) ** 2 + ((yy - FIRE[1]) / 4.6) ** 2 < 1
    c.fill(pit, 'wood', 1); c.fill(((xx - FIRE[0]) / 10) ** 2 + ((yy - FIRE[1]) / 3) ** 2 < 1, 'lamp', 0); c.fill(((xx - FIRE[0]) / 6) ** 2 + ((yy - FIRE[1]) / 2) ** 2 < 1, 'lamp', 2)
    stones(True)
    sit((-2.24, 0, 5.15), math.pi / 2 - .15, 'red', 1.9)
    sit((-3.12, 0, 4.55), math.pi / 2 - .30, 'teal', 1.9)
    sit((2.72, 0, 3.55), -.50, 'red', 1.5, edge=232)
    # first stars
    for x, y in ((6, 6), (109, 13), (113, 25), (252, 9), (3, 27), (250, 34), (107, 4), (131, 3), (238, 3), (66, 2), (17, 45), (152, 43), (204, 44)):
        if c.mat[y, x] == c.m('sky'):
            c.fill(c.rect(x, y, x, y), 'steel', 3)
    return c



def house(c):
    """tiles that are mostly building (geese and smoke go behind them), but never the porch window's pane"""
    m = ~np.isin(c.mat, [c.m(n) for n in ('sky', 'far', 'bark', 'leaf', 'pine')])
    t = m.reshape(H // 8, 8, W // 8, 8).mean((1, 3)) > .5
    t[PANE[1] // 8:PANE[3] // 8 + 1, PANE[0] // 8:PANE[2] // 8 + 1] = False
    return t


def firelit(c):
    """the colours only the fire lights: they flicker"""
    return set(P['gravel'][4:] + P['stone'][3:] + P['grass'][5:] + P['red'][4:])
