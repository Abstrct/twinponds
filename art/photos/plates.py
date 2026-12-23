"""The album's prints: one recipe per photo. Each names the photo, the framing,
the light we want and what gets painted over it by hand. Run
    python3 art/photos/plates.py [name ...]
to re-trace; the results live in art/photos/plates/ so the game builds without
the photos."""
import os
import sys

import numpy as np
from PIL import Image

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import faces as F
import roto as R

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'plates')
PLATES = {}
CARD, FULL = (240, 168), (256, 224)


def plate(name, photo, box, size=CARD, **k):
    def f(fn):
        PLATES[name] = (photo, box, size, k, fn)
        return fn
    return f


def add(name, photo, box, size=CARD, **k):
    PLATES[name] = (photo, box, size, k, None)


def key_sky(a, cols, y0, y1, lo=.80, sat=.05, top=None, area=None):
    """pale blown-out sky -> our own: a ramp from cols[0] at y0 to cols[-1] at y1;
    area: polygons (picture pixels) it stays inside"""
    o = R.lab(a)
    h = a.shape[0]
    y = np.arange(h)[:, None] / h
    m = ((o[..., 0] - lo) / .06).clip(0, 1) * (np.hypot(o[..., 1], o[..., 2]) < sat) * (y < (top or y1))
    if area:
        m = m * R.soft(a.shape[1] // 4, h // 4, area, 0, 4)
    sky = R.ramp(np.broadcast_to((y - y0) / (y1 - y0), a.shape[:2]), cols)
    return a * (1 - m[..., None]) + sky * m[..., None]


# ---------------------------------------------------------------- the prints
add('smoke', 'IMG_9996.jpeg', (0, .10, 1), g=dict(warm=.012, sat=1.4), fine=.4, focus=[(64, 88, 24, 26), (160, 92, 12, 12)])
add('manage', 'IMG_5190.jpeg', (.10, 0, .84), g=dict(sat=1.35), fine=.4, focus=[(80, 60, 22, 26)], dodge=[([(82, 62, 13, 14)], .09)])
add('trail', 'IMG_0728.jpeg', (.24, .50, .54), r=4, g=dict(sat=1.35, warm=.006), back=[[(0, 0), (240, 0), (240, 168), (0, 168)]])          # the dog is drawn: faces.trail
add('bag', 'IMG_5369.jpeg', (.18, .12, .80), g=dict(sat=1.4, warm=.006), fine=.4, focus=[(100, 56, 26, 30)])
add('archers', '47B24DDA-A9E6-48E4-98EE-FFD6AC973E67.jpeg', (.20, .13, .62), g=dict(sat=1.35), fine=.4, focus=[(54, 44, 9, 11), (86, 58, 9, 10), (113, 50, 9, 11), (142, 50, 9, 11), (178, 52, 9, 11)])
add('target', 'IMG_0584.jpeg', (0, .02, 1), g=dict(sat=1.35), fine=.4, focus=[(114, 26, 22, 24)])
@plate('badm', 'DSC_1392.jpeg', (.16, .06, .78), g=dict(sat=1.35), fine=.4, focus=[(107, 62, 18, 16), (154, 72, 10, 10)])
def _(a):
    return key_sky(a, ['#4c84d8', '#78a8e8', '#b0d0f0', '#f0e8d8', '#ffe4b8'], 0, .48, lo=.86, sat=.06, area=[[(0, 0), (240, 0), (240, 80), (0, 80)]])

add('chop', 'DEEFEACF-EC33-4D16-85A8-D505194120AD.jpeg', (.30, .02, .69), g=dict(sat=1.3, skinmax=.09), fine=.4, focus=[(72, 70, 10, 12)])
add('penny', 'IMG_0416.jpeg', (0, .08, .88), g=dict(sat=1.35, exposure=.05), fine=.4, focus=[(90, 70, 50, 50)])
@plate('surf', 'DSC_0803.jpeg', (.14, .15, .56), g=dict(sat=1.3, skinmax=.10), fine=.4, focus=[(113, 56, 16, 14), (154, 54, 12, 12), (182, 42, 12, 14)])
def _(a):
    m = R.soft(240, 168, [[(173.6, 37), (174.6, 32), (177, 28.6), (182, 27.6), (187, 27.8), (190.6, 31), (191.6, 36), (190.6, 42), (189.4, 46.5), (188, 40), (184.4, 38), (179, 36.8)]], .5, 4)[..., None]
    o = R.lab(a)                                          # the orange bandana: cloth, not forehead
    L = o[..., :1]
    c = np.concatenate([.30 + L * .52, .105 + 0 * L, .118 + 0 * L], -1)
    return R.unlab(o * (1 - m) + c * m)

add('cold', 'IMG_9899.jpeg', (0, .13, 1), g=dict(sat=1.25, contrast=1.0, gamma=.84), sharp=.4, amt=.35, fine=.4, focus=[(80, 70, 38, 44)], dodge=[([(84, 74, 24, 28)], .05)],
    glaze=[([[(44, 60), (62, 34), (100, 36), (112, 60), (110, 98), (150, 118), (206, 160), (200, 168), (0, 168), (0, 104), (50, 92)]], (.02, .006, .034))])
add('cold2', 'IMG_9901.jpeg', (0, .08, 1), g=dict(sat=1.25, contrast=1.0, gamma=.84), sharp=.4, amt=.35, fine=.4, focus=[(140, 54, 36, 44)], dodge=[([(142, 62, 24, 28)], .06)],
    glaze=[([[(110, 50), (130, 28), (166, 34), (170, 60), (160, 96), (172, 120), (170, 160), (150, 168), (0, 168), (0, 110), (60, 74), (108, 72)]], (.02, .006, .034))])
add('pals', '44ABBC7D-E40F-4666-BA2D-60C69351E31B.jpeg', (.25, .02, .75), g=dict(sat=1.3), fine=.4, focus=[(96, 70, 20, 28), (146, 78, 28, 34)])
add('mayor', 'IMG_5776.jpeg', (.08, .27, .86), g=dict(sat=1.4, hi=.995), fine=.4, focus=[(118, 58, 24, 36)])
add('selfie', 'IMG_5754.jpeg', (0, 0, 1), g=dict(sat=1.35), fine=.4, focus=[(20, 60, 34, 60), (130, 66, 60, 30)])
add('circle', 'IMG_9992.jpeg', (0, .42, 1), g=dict(sat=1.35), fine=.4, focus=[(74, 28, 12, 10), (130, 22, 12, 12), (196, 34, 14, 14)])
add('grin', 'IMG_9298.jpeg', (0, .13, 1), g=dict(sat=1.35), fine=.4, focus=[(136, 48, 28, 36), (172, 74, 16, 18)], dodge=[([(130, 50, 18, 24)], .07)])
add('dance', '782C1E47-80C6-41FA-BE58-C0AA3C37C6C1.jpeg', (.05, .02, .88), g=dict(sat=1.4), fine=.4, focus=[(90, 50, 24, 24)])
add('song', 'DSC_0923.jpeg', (.30, .18, .68), g=dict(sat=1.3, lo=.25, hi=.9985, gamma=.86, warm=.012), fine=.4, focus=[(74, 66, 24, 24), (160, 34, 16, 16)])
LET = {'H': '101101111101101', 'O': '111101101101111', 'M': '1000111011101011000110001', 'E': '111100110100111', 'I': '111010010010111', 'S': '111100111001111',
       'C': '111100100100111', 'A': '010101111101101', 'N': '10011101101110011001', 'D': '110101101101110'}


def letters(a, words, cx, y, col, step=8):
    """words set small and square, centred on cx, one line every `step` pixels"""
    for t in words:
        x = cx - (sum(len(LET[c]) // 5 + 1 for c in t) - 1) // 2
        for c in t:
            n = len(LET[c]) // 5
            for i, b in enumerate(LET[c]):
                if b == '1':
                    a[y + i // n, x + i % n] = col
            x += n + 1
        y += step
    return a


def leaves(a):
    """sunlit leaves held back so the people come forward"""
    o = R.lab(a)
    m = ((o[..., 0] - .66) / .14).clip(0, 1) * ((-o[..., 1] - .03) / .03).clip(0, 1) * ((o[..., 2] - .03) / .04).clip(0, 1)
    o[..., 0] -= m * (o[..., 0] - .66) * .55
    o[..., 1:] *= (1 - .22 * m)[..., None]
    return R.unlab(o)


def hoodie(a):
    """the words on the chest: wipe what the brush made of them, letter them again"""
    a = a.copy()
    box = a[54:90, 106:150].copy()
    L = R.lab(box)[..., 0]
    k = np.abs(L - np.median(L)) < .035
    for y in range(4, 31):
        for x in range(3, 38):
            if not k[y, x]:
                n = k[y - 4:y + 5, max(0, x - 5):x + 6]
                a[54 + y, 106 + x] = np.median(box[y - 4:y + 5, max(0, x - 5):x + 6][n], 0) if n.any() else np.median(box[k], 0)
    return letters(a, ('HOME', 'IS', 'CANADA'), 128, 61, (.97, .93, .90))


# everyone, in one long print the credits drift along (heads: left to right)
WIDE = (480, 168)
HEADS = [(60, 33, 15, 19), (134, 31, 14, 19), (203, 31, 13, 19), (238, 49, 12, 17), (267, 30, 12, 18), (306, 29, 13, 18), (328, 48, 17, 16), (369, 32, 13, 18), (409, 33, 15, 18)]

# what each picture cannot afford to get wrong (centre, half size): these tiles pick
# their colours before the leaves and the gravel do
FIRST = dict(gang=HEADS,
             crew=[(36, 87, 7, 9), (50, 82, 7, 9), (68, 79, 7, 9), (80, 83, 7, 9), (88, 79, 4, 8), (97, 79, 7, 10), (121, 91, 7, 8), (121, 76, 9, 10), (146, 88, 7, 9), (166, 88, 7, 9), (178, 82, 7, 9)],
             night=[(48, 72, 9, 10), (89, 79, 7, 8), (130, 86, 7, 7), (224, 84, 12, 12), (42, 94, 9, 7), (68, 158, 36, 14), (70, 52, 16, 22)],
             circle=[(76, 25, 8, 10), (131, 22, 13, 13), (195, 33, 16, 15), (145, 66, 9, 9)],
             grin=[(142, 46, 22, 26), (170, 74, 14, 16)], dance=[(96, 44, 13, 15), (172, 28, 16, 13), (98, 20, 8, 7), (202, 21, 8, 8)], badm=[(102, 66, 14, 14), (157, 78, 10, 10)], chop=[(73, 70, 10, 13)],
             smoke=[(48, 89, 18, 16), (157, 96, 15, 16), (73, 108, 15, 10), (135, 45, 12, 18)], manage=[(87, 50, 20, 28)], bag=[(102, 64, 34, 28), (96, 106, 14, 8)], penny=[(108, 78, 28, 34), (70, 72, 12, 10), (155, 40, 30, 16)], target=[(125, 24, 20, 25), (120, 96, 17, 10)], trail=[(107, 111, 10, 10)],
             archers=[(49, 36, 9, 12), (82, 50, 8, 11), (111, 41, 8, 11), (141, 43, 8, 12), (177, 45, 9, 11), (174, 98, 8, 8)],
             surf=[(116, 60, 16, 16), (156, 52, 12, 15), (182, 41, 12, 14)], cold=[(80, 70, 36, 54)], cold2=[(140, 58, 32, 46)],
             pals=[(98, 60, 20, 28), (142, 70, 30, 38), (114, 148, 26, 20)], mayor=[(124, 40, 18, 22)], selfie=[(24, 46, 34, 50), (83, 57, 7, 11), (117, 82, 7, 8), (121, 56, 7, 9), (136, 43, 6, 8), (145, 59, 7, 9), (136, 76, 7, 9), (156, 66, 7, 10), (166, 47, 9, 9), (177, 68, 8, 12), (118, 93, 9, 9), (31, 149, 12, 10), (130, 108, 10, 9), (76, 100, 4, 5)],
             song=[(83, 50, 16, 18), (160, 41, 13, 13), (64, 77, 9, 9), (102, 82, 6, 10)],
             ooh=[(118, 75, 4, 5), (134, 74, 4, 5), (142, 74, 4, 5), (159, 76, 5, 6), (171, 79, 5, 5), (178, 80, 5, 5), (211, 78, 5, 6)], ev_penny=[(98, 104, 40, 28), (188, 96, 36, 26)], ev_arch=[(201, 118, 18, 17), (99, 137, 9, 8)],
             rainbow=[(190, 62, 30, 40)], ev_fire=[(45, 79, 8, 8), (57, 86, 6, 7), (112, 77, 7, 8), (98, 83, 8, 6), (181, 83, 14, 12), (236, 96, 9, 12)],
             ev_badm=[(95, 109, 12, 15), (65, 99, 6, 7), (175, 151, 7, 8)])


@plate('gang', 'IMG_1573.jpeg', (.088, .253, .80), WIDE, g=dict(sat=1.25), r=3, fine=.5, n=120, focus=HEADS, post=hoodie)
def _(a):
    return leaves(a)


# full screen
add('crew', 'DBC5E83C-BC56-46B6-AEAC-28E408E8F37A.jpeg', (.140, .125, .68), FULL, g=dict(sat=1.3), r=3)          # everybody, and the house: drawn_crew.py

@plate('pond', '0BD7309A-9422-4A55-AE0A-05BD545272D8.jpeg', (.02, 0, .857), FULL, g=dict(sat=1.4, gamma=.82), r=3)
def _(a):
    # the pond takes the sky's blue; the shade under the bank stays dark
    m = R.soft(256, 224, [[(256, 128), (256, 224), (24, 224), (40, 186), (100, 156), (150, 142)]], 2, 4)[..., None]
    o = R.lab(a)
    L = o[..., 0:1]
    pond = R.ramp(((L[..., 0] - .2) / .55), ['#101c40', '#18346c', '#2c5c9c', '#5490c8', '#a8d4ec', '#f0fcff'])
    dock = R.soft(256, 224, [[(30, 152), (60, 152), (206, 176), (206, 190), (40, 172)]], .5, 4)[..., None]
    return a * (1 - m * (1 - dock)) + pond * m * (1 - dock)

@plate('rainbow', '89A01F8B-2066-42A3-AB45-CF8482B8D2E9.jpeg', (.14, 0, .857), FULL, g=dict(sat=1.5, contrast=1.1, tint=.05), r=4)
def _(a):
    # the storm still over the far hill: sink the sky and let the colours sing
    o = R.lab(a)
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w] / 4
    sky = ((o[..., 0] - .55) / .1).clip(0, 1) * (y < 160)
    base = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(R.ImageFilter.GaussianBlur(40)), float) / 255
    b = R.lab(base)
    bow = o[..., 1:] - b[..., 1:]
    d = np.hypot(*bow.transpose(2, 0, 1))
    bow = bow * .6
    v = (y / 150).clip(0, 1)
    storm = R.lab(R.ramp(v ** 1.2, ['#38406c', '#50588c', '#8078a4', '#c89c9c', '#f4c890']))
    L = storm[..., 0] + ((o[..., 0] - b[..., 0]) * 1.2).clip(-.08, .05)
    n = R.unlab(np.concatenate([L[..., None], storm[..., 1:] + bow], -1))
    return a * (1 - sky[..., None]) + n * sky[..., None]

@plate('ooh', '962054F7-786D-4E9D-BE69-D9B139348EEC.jpeg', (.0, .03, 1), g=dict(sat=1.25, gamma=.92, lo=.05, hi=.97, contrast=1.05, skinmax=.09), r=3, focus=[(160, 100, 50, 26), (220, 108, 14, 26)])
def _(a):
    return a                                              # (the crowd is drawn in faces.py: they are five pixels wide)


@plate('night', 'IMG_6440.jpeg', (0, 0, 1), FULL, g=dict(sat=1.35, contrast=1.05, tint=.05, gamma=.9), r=3,
       focus=[(46, 73, 14, 16), (89, 78, 9, 10), (131, 86, 9, 9), (222, 82, 12, 12), (38, 94, 12, 10)])
def _(a):
    """day for night: moon-blue shade, everyone lit by the fire we are about to
    paint into the ring; the ground runs on into the dark below the photo"""
    o = R.lab(a)
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w] / 4
    L = o[..., 0]
    k = .857                                            # (positions below were judged at the tighter framing)
    S = lambda *p: [(px * k, py * k) for px, py in p]
    sky = ((L - .80) / .06).clip(0, 1) * (np.hypot(o[..., 1], o[..., 2]) < .05) * R.soft(256, 224, [S((0, 0), (300, 0), (300, 60), (150, 90), (96, 60), (0, 56))], 0, 4)
    dark = np.stack([.10 + L ** 1.25 * .40, o[..., 1] * .35 - .004, o[..., 2] * .30 - .045], -1)
    d = np.hypot((x - 122) / 122, (y - 126) / 70)
    glow = (1 - d).clip(0, 1) ** .85
    far = R.soft(256, 224, [S((0, 0), (300, 0), (300, 84), (176, 84), (116, 70), (70, 60), (0, 70))], 5, 4)
    glow = glow * (1 - far * .75)
    lit = np.stack([.12 + L ** 1.05 * .95, o[..., 1] * .8 + .045, o[..., 2] * .75 + .085], -1)
    m = (glow * (1.05 + .5 * (L - .4)))
    # faces and hands turned to the fire
    for shp, v in (((46, 76, 9, 10), .75), ((89, 80, 7, 8), .7), ((131, 87, 7, 7), .75), ((222, 85, 10, 10), .7), ((38, 94, 10, 7), .6), ((24, 100, 22, 14), .25)):
        m = np.maximum(m, R.soft(256, 224, [shp], 3, 4) * v)
    m = m.clip(0, 1)[..., None]
    n = R.unlab(dark * (1 - m) + lit * m)
    s = R.ramp((y / 80).clip(0, 1), ['#0a0c28', '#10163c', '#1c2658', '#303c78', '#4c5490'])
    n = n * (1 - sky[..., None]) + s * sky[..., None]
    foot = ((y - 172) / 18).clip(0, 1)[..., None]
    grain = R.noise(h, w, 10, 44, 5)[..., None] * .05
    return n * (1 - foot) + (np.array([.035, .035, .10]) + grain * np.array([.5, .55, 1])) * foot


# ---------------------------------------------------------------- the event title pictures (full screen, name in the sky)
def resky(a, m, cols, y1, cloud=.0, src=None):
    """paint a sky where m (h, w at 4x) says: a ramp to line y1, clouds from noise or from the photo's own light"""
    h, w = a.shape[:2]
    y = np.mgrid[0:h, 0:w][0] / 4
    s = R.lab(R.ramp((y / y1).clip(0, 1), cols))
    if cloud:
        L = R.lab(np.asarray(Image.fromarray(((a if src is None else src) * 255).astype(np.uint8)).filter(R.ImageFilter.GaussianBlur(5)), float) / 255)[..., 0]
        s[..., 0] += ((L - np.median(L[m > .5])) * cloud).clip(-.22, .2)
    return a * (1 - m[..., None]) + R.unlab(s) * m[..., None]


@plate('ev_badm', 'DSC_1409.jpeg', (.10, -.075, .76), FULL, g=dict(sat=1.4, gamma=.74, contrast=1.05), r=3, fine=.4,
       focus=[(94, 101, 15, 18), (170, 144, 12, 10), (63, 92, 12, 14)], dodge=[([(94, 104, 10, 12)], .08)])
def _(a):
    # the storm goes gold behind the hill, and he keeps swinging
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w] / 4
    him = R.soft(256, 224, [
        [(61.8, 93.3), (64.6, 93), (66.6, 95), (67.6, 98), (68.4, 100.4), (70, 104), (70, 108), (76.8, 121.8), (84, 122.4), (87, 123.4), (83.4, 120), (82.8, 116), (85.3, 109), (85.3, 104.6), (88, 100.4), (92, 97.4),
         (96.4, 97.2), (99, 95), (102.6, 95.2), (104.4, 97.6), (105.8, 102), (106.4, 106), (106.2, 111), (105, 115.6), (102.8, 120), (102.4, 123.2), (108, 124.3), (118, 126.8), (124, 128.4), (131, 132), (138, 134.4), (145, 135.2),
         (155, 138.2), (165, 142.2), (174, 145.6), (179, 148.4), (181.2, 153.6), (179.6, 158.2), (176.6, 158.4), (172, 154.2), (168, 149.4), (160, 148.8), (150, 147.4), (142, 144.8), (135, 142.8), (128, 142.3), (120, 141.6), (116.6, 142.4),
         (116.4, 151), (115.4, 153.6), (110.4, 160), (105.4, 177), (102.2, 191), (100, 224), (30, 224), (58.2, 181.4), (61.8, 174), (65.8, 161), (69.8, 146), (71.8, 136), (68, 133.8), (62, 131.3), (56, 127.4), (50.8, 123.7),
         (50.2, 121), (52.2, 115), (55.7, 106), (58.8, 99.4), (59, 97.6)],
        [(243, 126), (248, 122), (256, 121), (256, 224), (238, 224), (239, 158), (240, 140)]], .35, 4)
    him = him * (1 - R.soft(256, 224, [[(63.4, 104), (68.8, 105.6), (75.4, 121.2), (66, 119.8), (61.4, 118.3), (61.1, 114), (62.3, 107)]], .35, 4) * (1 - R.soft(256, 224, [[(69, 107), (70.4, 107), (77, 122), (75.6, 122)]], .2, 4)))
    a = a.copy()
    top = 27 * 4                                          # above the photo: its own first clouds, mirrored
    a[:top] = a[top:2 * top][::-1]
    # the trees on the right are drawn in faces.py: clear sky for them, no seam
    e = (((x - 126) / 24).clip(0, 1) * ((y - 40) / 16).clip(0, 1) * (y < 178) * (1 - him))[..., None]
    a = a * (1 - e) + a[60 * 4:84 * 4, 130 * 4:180 * 4].mean((0, 1)) * e
    src = a
    o = R.lab(a)
    lum = o[..., 0]
    sky = np.maximum(np.maximum(((lum - .60) / .07).clip(0, 1) * (y < 178), (y < 40) * 1.0) * (1 - him), ((x > 150) & (y > 142 + (x - 150) * .5) & (y < 178) | (x > 176) & (y < 178)) * (1 - him))
    # against that sky the trees go dark and he catches the light
    wood = R.lab(R.ramp(((lum - .20) / .42).clip(0, 1), ['#120a20', '#1c1630', '#2c2c38', '#484c34', '#8c7c48']))
    k = (1 - him)[..., None] * .9
    o = o * (1 - k) + wood * k
    L = o[..., 0]
    o[..., 0] = L + him * ((L - .55) * .30 + .06)
    a = R.unlab(np.concatenate([o[..., :1].clip(0, .97), o[..., 1:]], -1))
    a = (a * (1 + him[..., None] * np.array([.05, -.03, -.16]))).clip(0, 1)
    return resky(a, sky, ['#2c2858', '#54407c', '#985c84', '#e88868', '#fcc070', '#fff0b0'], 158, 1.3, src)


@plate('ev_arch', '10F6F728-CB69-4D78-8BE5-AC96A1BFBCA9.jpeg', (0, .03, 1), FULL, g=dict(sat=1.4), r=3, fine=.4,
       focus=[(202, 116, 20, 18), (104, 130, 14, 40), (150, 140, 40, 10), (122, 74, 16, 36)])
def _(a):
    return a


@plate('ev_fire', 'IMG_3591.heic', (0, 0, .86), FULL, g=dict(sat=1.35, gamma=.72, lo=.05, contrast=1.05, skinmax=.10), r=3, fine=.35,
       focus=[(50, 90, 26, 30), (112, 90, 24, 28), (184, 92, 26, 32), (238, 96, 18, 26)])
def _(a):
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w] / 4
    o = R.lab(a)
    sky = ((.36 - o[..., 0]) / .10).clip(0, 1) * ((74 - y) / 20).clip(0, 1)
    return resky(a, sky, ['#0a0c28', '#141a48', '#283068', '#3c4078'], 78)


@plate('ev_kite', 'DSC_0774.jpeg', (.47, -.135, .53), FULL, g=dict(sat=1.45, gamma=.92), r=4)
def _(a):
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w] / 4
    top = int(.135 / .53 * 256 * 4) + 4
    a = a.copy()
    a[:top] = a[top + 4]
    o = R.lab(a)
    sky = np.maximum(((o[..., 0] - .70) / .06).clip(0, 1) * (o[..., 2] < -.005) * (y < 104), (y < top / 4 - 1) * 1.0)
    a = resky(a, sky, ['#2c70d0', '#4c98e8', '#84c4f4', '#c8ecf8'], 96)
    n = R.noise(h, w, 52, 190, 11) * .55 + R.noise(h, w, 24, 84, 4) * .3 + R.noise(h, w, 11, 34, 9) * .15     # fair-weather cloud, flat underneath
    band = np.exp(-((y - 58) / 26) ** 2)
    c = ((n * (.55 + .6 * band) - .50) / .07).clip(0, 1) * sky
    lit = ((n - np.roll(n, -14, 0)) * 9 + .55).clip(0, 1)
    col = R.ramp(lit, ['#a8c4e8', '#d8e8f8', '#fffdf4'])
    return a * (1 - c[..., None]) + col * c[..., None]


@plate('ev_penny', '8EFE4F22-99DE-439D-908C-FE5D5C854E44.jpeg', (.02, .372, .735), FULL, g=dict(sat=1.3), r=3, fine=.35,
       focus=[(92, 118, 44, 54), (184, 72, 54, 50)], back=[[(0, 0), (150, 0), (148, 60), (110, 74), (60, 72), (40, 100), (60, 190), (0, 190)]])
def _(a):
    return a


@plate('ev_dive', 'IMG_6858.jpeg', (.04, 0, .86), FULL, g=dict(sat=1.5, gamma=.86, contrast=1.1), r=3, fine=.3, focus=[[(116, 126), (138, 126), (138, 180), (116, 180)], [(82, 176), (166, 176), (180, 222), (68, 222)]])
def _(a):
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w] / 4
    o = R.lab(a)                                          # colder: this is May
    cold = (o[..., 0] > .45)[..., None] * ((y < 80) | (y > 112))[..., None] * .9
    o[..., 1:] += cold * np.array([-.012, -.030]) * (np.hypot(o[..., 1], o[..., 2]) < .07)[..., None]
    return R.unlab(o)


DOGS = [('IMG_9162.jpeg', (.08, .24, .46)), ('IMG_9162.jpeg', (.46, .23, .54)), ('IMG_9885.jpeg', (.0, .12, .66)),
        ('DSC_0765.jpeg', (.18, .10, .54)), ('219B14C0-A238-4F83-B4F3-FED5ACF485AF.jpeg', (.06, .10, .88)), ('DC16979B-0A0F-4141-86FA-A987DF3F129C.jpeg', (.10, .30, .80)),
        ('IMG_5702.jpeg', (.12, .24, .30)), ('DSC_1324.jpeg', (.425, .150, .25))]                      # (the ninth is Jasmine: drawn_dogs.dog8, no photo under her)
for _i, (_p, _b) in enumerate(DOGS):
    add('dog%d' % _i, _p, _b, (78, 54), g=dict(sat=1.35), r=3, n=40)


def make_sun(look=0, by=0, drop=None):
    """Colin's title picture is the event's own drawing of him: no photograph"""
    sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools'))
    import art_sun as A
    a, h, zone, rows = A.head_cells()
    im = A.backdrop().convert('RGBA')
    A.put(im, A.friend(1), A.FRIEND_PAL, 8, 150)
    q = A.face_rgba(a, h, rows).crop((10, 9, 256, 233))
    im.paste(q, (0, 0), q)
    X, D = 118, 9
    f = A.fx()
    A.put(im, A.mouth('scream'), A.P_FACE, X - 24, A.MOUTH_Y - D - 18)
    A.put(im, A.nose('bare'), A.P_NOSE, X - 16, A.NOSE_Y - D - 16)
    for s in (0, 1):
        ex = X + (A.EYE_DX if s else -A.EYE_DX)
        A.put(im, A.eye('wide'), A.P_FACE, ex - 16, A.EYE_Y - D - 16, s)
        A.put(im, f['pupil2'], A.P_FACE, ex - (2 if look else 7), A.EYE_Y - D - (4 if look else 6))
        A.put(im, A.brow('worry'), A.P_FACE, ex - 12 + (1 if s else -1), A.BROW_Y - D - 8, s)
    A.put(im, A.bottle(1), A.P_BOT, 198, 92 + by)
    return im.convert('RGB').crop((0, 0, 256, 224))


def make(name):
    if name == 'ev_sun':
        im = make_sun(1)
        im.save(os.path.join(OUT, name + '.png'))
        return name, im
    if name in ('dog8', 'ev_map'):                         # no photo under these
        import drawn_dogs, drawn_ev_map
        a = drawn_dogs.dog8(np.zeros((54, 78, 3))) if name == 'dog8' else drawn_ev_map.draw(np.zeros((224, 256, 3)))
        im = Image.fromarray((np.clip(a, 0, 1) * 255).round().astype(np.uint8))
        im.save(os.path.join(OUT, name + '.png'))
        return name, im
    photo, box, size, k, before = PLATES[name]
    im = R.load(photo, box, size)
    a = F.finish(name, R.paint(im, before=before, **k))
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray((a * 255).round().astype(np.uint8)).save(os.path.join(OUT, name + '.png'))
    return name, im.resize(size, Image.LANCZOS)


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    names = [n for n in sys.argv[1:] if not n.startswith('-')] or list(PLATES) + ['ev_sun', 'ev_map']
    with ProcessPoolExecutor() as ex:
        r = list(ex.map(make, names))
    v = os.environ.get('S')
    if v:                                                 # a proof: print over photo
        k = 5 if len(r) < 2 else 4
        c = 1 if len(r) < 2 else 2
        W, H = max(i.width for _, i in r) * k + 8, max(i.height for _, i in r) * k + 8
        s = Image.new('RGB', (W * c, H * ((len(r) + c - 1) // c)), (30, 30, 30))
        for i, (n, p) in enumerate(r):
            q = Image.open(os.path.join(OUT, n + '.png'))
            s.paste(q.resize((q.width * k, q.height * k), 0), (i % c * W, i // c * H))
        s.save(v + '/o.png')
