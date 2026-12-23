"""Round-one concept frames for the design canvas (art/concept/*.png). Not in the ROM."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(__file__))
from PIL import Image, ImageDraw
from figure import Figure, POSES, pal, rgba, ATHLETE
from paint import paint, posterize, ROOT
import font

OUT = os.path.join(ROOT, 'art', 'concept')
A = ATHLETE
B = pal(top='#2070d0', top_sh='#104080', hair='#c87830')
C = pal(skin='#a86840', skin_sh='#784828', hair='#181018', top='#30a050', top_sh='#186030')


def fig(im, x, y, pose, p=A, w=64, h=64, rot=0, flip=False, **k):
    f = Figure(w, h).draw(POSES[pose], **k)
    if rot:
        f.rotate(rot)
    r = rgba(f.cell(), p)
    if flip:
        r = r.transpose(Image.FLIP_LEFT_RIGHT)
    im.paste(r, (x - w // 2, y - h), r)


def text(im, x, y, s, col=(255, 255, 255)):
    px = im.load()
    for ch in s:
        g = font.G.get(ch)
        if g:
            for yy, row in enumerate(g):
                for xx, c in enumerate(row):
                    if c == '#':
                        for dx, dy, cc in ((1, 1, (16, 16, 32)), (0, 0, col)):
                            if 0 <= x + xx + dx < im.width and 0 <= y + yy + dy < im.height:
                                if (dx, dy) == (1, 1) and px[x + xx + 1, y + yy + 1] == col:
                                    continue
                                px[x + xx + dx, y + yy + dy] = cc
        x += 8


Y = (248, 208, 32)
R = (248, 72, 56)


def bar(d, x, y, w, f, col):
    d.rectangle([x, y, x + w, y + 6], fill=(16, 16, 32), outline=(248, 248, 248))
    d.rectangle([x + 1, y + 1, x + 1 + int((w - 2) * f), y + 5], fill=col)


def base(src, crop, h, y=0, ground=None, **g):
    im = Image.new('RGB', (256, 224), ground or (0, 0, 0))
    im.paste(posterize(paint(src, crop, (256, h), brush=3, **g), 48), (0, y))
    return im, ImageDraw.Draw(im)


def badminton():
    im, d = base('path', (0, .12, 1, .62), 224, sat=1.4, con=1.1, bri=1.3)
    d.rectangle([0, 176, 256, 224], fill=(168, 152, 128))
    random.seed(1)
    for _ in range(420):
        d.point((random.randrange(256), random.randrange(176, 224)), fill=random.choice([(136, 120, 104), (200, 184, 160), (112, 104, 88)]))
    d.line([128, 120, 128, 200], fill=(24, 24, 24), width=3)
    for i in range(0, 34, 4):
        d.line([124, 124 + i, 132, 124 + i], fill=(240, 240, 240))
    d.line([128, 120, 84, 206], fill=Y); d.line([128, 120, 172, 206], fill=Y)
    fig(im, 60, 206, 'wind', A, shirt=False, item='racket', item2='beer')
    fig(im, 204, 206, 'ready', B, flip=True, shirt=False, belly=3, beard=True, hat='backcap', item='racket', item2='beer')
    d.ellipse([86, 84, 90, 88], fill=(248, 72, 56)); d.polygon([(89, 85), (97, 78), (99, 84)], fill=(248, 248, 248))
    text(im, 8, 12, 'BEER', Y); bar(d, 44, 12, 50, .7, (240, 168, 32)); text(im, 112, 12, '3-2'); text(im, 184, 12, 'BUZZ X2', (96, 232, 120))
    text(im, 88, 44, 'NICE CLEAR!', Y)
    return im


def archery():
    im, d = base('archers', (.0, .23, .2, .463), 224, sat=1.5, con=1.1, bri=1.05)
    d.rectangle([98, 92, 158, 152], fill=(184, 232, 32), outline=(16, 16, 32))
    d.line([98, 92, 90, 160], fill=(216, 144, 40), width=3); d.line([158, 92, 166, 160], fill=(216, 144, 40), width=3)
    d.rectangle([104, 98, 152, 146], fill=(248, 248, 248))
    for r, c in ((23, (32, 32, 40)), (18, (64, 160, 232)), (12, (232, 40, 40)), (6, (248, 216, 32))):
        d.ellipse([128 - r, 122 - r, 128 + r, 122 + r], fill=c)
    for x, y in ((131, 119), (120, 128)):
        d.line([x, y, x - 9, y - 7], fill=(24, 24, 24)); d.line([x - 9, y - 7, x - 12, y - 11], fill=R, width=2)
    d.ellipse([114, 100, 142, 128], outline=(255, 255, 255)); d.line([128, 94, 128, 134], fill=(255, 255, 255)); d.line([108, 114, 148, 114], fill=(255, 255, 255))
    fig(im, 40, 220, 'draw', C, hat='cap', item='bow')
    text(im, 8, 12, 'WIND'); text(im, 44, 12, '>>>', (96, 216, 248)); text(im, 152, 12, 'ARROWS 7')
    text(im, 176, 200, 'DRAW'); bar(d, 176, 210, 64, .85, (248, 72, 56))
    text(im, 72, 44, 'ONE BULLSEYE: 300', Y)
    return im


def campfire():
    im, d = base('cabin', (0, 0, 1, .8), 120, sat=1.2, con=1.1, bri=.62, tint=(.62, .62, 1.0), ground=(56, 48, 56))
    random.seed(3)
    for _ in range(800):
        d.point((random.randrange(256), random.randrange(120, 224)), fill=random.choice([(72, 64, 72), (40, 32, 48), (88, 72, 72)]))
    cx, cy = 128, 164
    for i in range(18):
        a = i * math.tau / 18
        x, y = cx + math.cos(a) * 34, cy + math.sin(a) * 17
        d.ellipse([x - 6, y - 4, x + 6, y + 4], fill=(152, 136, 120), outline=(56, 48, 48))
    d.ellipse([cx - 28, cy - 12, cx + 28, cy + 12], fill=(48, 24, 16))
    for w, h, c in ((18, 40, (232, 72, 24)), (12, 30, (248, 152, 32)), (6, 18, (248, 232, 120))):
        d.polygon([(cx - w, cy + 6), (cx - w * .6, cy - h * .5), (cx - 2, cy - h), (cx + w * .5, cy - h * .6), (cx + w, cy + 6)], fill=c)
    for i in range(12):
        x, y, r = cx + 12 + i * 7, cy - 30 - i * 2 + 6 * math.sin(i), 7 + i * .8
        d.ellipse([x - r, y - r * .8, x + r, y + r * .8], fill=(136 + i * 4, 136 + i * 4, 152 + i * 4))
    fig(im, 212, 196, 'cough', A, shirt=True, flip=True)
    fig(im, 40, 190, 'sit', B, hat='straw', item='stick')
    fig(im, 84, 222, 'sit', C, hat='cap', item='guitar')
    text(im, 8, 12, 'COUGH', (200, 200, 216)); bar(d, 52, 12, 56, .8, (200, 200, 216)); text(im, 168, 12, 'MALLOWS 4', Y)
    text(im, 40, 36, 'I HATE WHITE RABBITS!')
    return im


def kite():
    im, d = base('meadow', (0, .0, 1, .95), 224, sat=1.5, con=1.12, bri=1.15)
    pts = [(58, 196), (100, 150), (146, 96), (184, 62)]
    d.line(pts, fill=(248, 248, 248))
    d.polygon([(184, 34), (200, 56), (184, 86), (168, 56)], fill=(232, 40, 40), outline=(16, 16, 32))
    d.polygon([(184, 34), (200, 56), (184, 56)], fill=(248, 216, 32)); d.polygon([(184, 86), (168, 56), (184, 56)], fill=(248, 216, 32))
    for i in range(5):
        d.polygon([(184 - i * 7, 90 + i * 5), (190 - i * 7, 88 + i * 5), (186 - i * 7, 95 + i * 5)], fill=(64, 160, 232))
    fig(im, 50, 224, 'pull', B, shirt=False, item='spool', hat='backcap')
    text(im, 8, 12, 'TENSION'); bar(d, 72, 12, 64, .62, (96, 232, 120)); text(im, 160, 12, '142 FT', Y)
    text(im, 80, 36, 'GUST! LET IT OUT', R)
    return im


def penny():
    im, d = base('yard', (0, .05, 1, 1), 224, sat=1.45, con=1.1)
    dog = ['...............kk.....kk....', '...............kbk...kbk....', '...............kbbk.kbbk....', '...............kbbbkbbbk....',
           '..k............kbbbbbbbbk...', '.kbk..........kbbbtbbtbbk...', '.kbk..........kbbbkbbkbbk...', '.kbbk.........kbbtttttbkkk..',
           '..kbbk........kbttttttttnnk.', '...kbbkkkkkkkkkbbttttkkkkk..', '...kbbbbbbbbbbbrrttrrwwk....', '...kbbbbbbbbbbbbrrrrkkkk....',
           '...kbbbbbbbbbbbbbttk........', '...kbbbbbbbbbbbbttk.........', '...kbbkkkkkkkbbbbtk.........', '...kbk......kbkkbk..........',
           '..kbtk......kbk.ktk.........', '..kttk......ktk.kttk........', '..kkkk......kkk.kkkk........']
    cols = dict(k=(16, 16, 24), b=(48, 40, 56), t=(200, 120, 48), n=(0, 0, 0), r=(216, 32, 48), w=(248, 248, 248))
    for yy, r in enumerate(dog):
        for xx, c in enumerate(r):
            if c in cols:
                d.rectangle([96 + xx * 2, 168 + yy * 2, 97 + xx * 2, 169 + yy * 2], fill=cols[c])
    random.seed(8)
    for _ in range(16):
        x, y = random.randrange(120, 230), random.randrange(110, 196)
        d.rectangle([x, y, x + 2, y + 1], fill=(16, 16, 24)); d.point((x - 1, y - 1), fill=(216, 224, 240)); d.point((x + 3, y - 1), fill=(216, 224, 240))
    text(im, 8, 12, 'TIME 42'); text(im, 96, 12, 'CHOMPS 31'); text(im, 192, 12, 'X6', Y)
    text(im, 156, 150, 'CHOMP!', R); text(im, 60, 40, 'GOOD GIRL! ZOOMIES!', Y)
    return im


def dive():
    im, d = base('raft', (0, 0, 1, .56), 136, sat=1.4, con=1.05, bri=1.35)
    for y in range(136, 224):
        t = (y - 136) / 88
        d.line([0, y, 256, y], fill=(int(40 - 24 * t), int(112 - 72 * t), int(128 - 56 * t)))
    for y in range(140, 224, 7):
        for x in range((y * 13) % 30, 256, 34):
            d.line([x, y, x + 9, y], fill=(96, 176, 184))
    d.polygon([(0, 150), (84, 150), (84, 162), (0, 162)], fill=(224, 208, 176), outline=(16, 16, 32))
    d.rectangle([0, 162, 84, 168], fill=(120, 112, 104))
    for x in (72, 80):
        d.arc([x - 6, 126, x + 6, 146], 180, 360, fill=(232, 240, 248), width=2); d.line([x + 6, 136, x + 6, 178], fill=(232, 240, 248), width=2)
    for i, (x, y, r) in enumerate(((112, 118, 0), (142, 92, 90), (174, 112, 215))):
        fig(im, x, y + 30, 'tuck' if i else 'jump', A, rot=r, shirt=False, bare_feet=True)
    for i, s in enumerate('7.0 9.5 2.0'.split()):
        d.rectangle([164 + i * 30, 190, 188 + i * 30, 208], fill=(248, 248, 248), outline=(16, 16, 32)); text(im, 165 + i * 30, 195, s, (200, 32, 32))
    text(im, 8, 12, 'DIVE 2/3'); text(im, 160, 12, 'POND 4 C', (96, 216, 248)); text(im, 40, 36, 'DOUBLE REGRET', Y)
    return im


def sunscreen():
    im, d0 = base('lane', (0, .05, 1, .65), 224, sat=1.4, con=1.1)
    K = 4
    big = Image.new('RGBA', (256 * K, 224 * K), (0, 0, 0, 0)); d = ImageDraw.Draw(big)
    e = lambda x0, y0, x1, y1, c, o=None, w=2: d.ellipse([x0 * K, y0 * K, x1 * K, y1 * K], fill=c, outline=o, width=w * K)
    O = (72, 32, 32)
    d.rounded_rectangle([60 * K, 186 * K, 196 * K, 260 * K], 30 * K, fill=(96, 104, 120), outline=O, width=2 * K)
    d.rectangle([108 * K, 170 * K, 148 * K, 200 * K], fill=(240, 200, 184))
    e(62, 96, 84, 130, (248, 208, 196), O); e(172, 96, 194, 130, (248, 208, 196), O)
    e(76, 34, 180, 192, (255, 226, 214), O)
    d.pieslice([74 * K, 26 * K, 182 * K, 126 * K], 178, 362, fill=(208, 112, 48))
    e(84, 60, 172, 150, (255, 226, 214))
    for x in (102, 154):
        e(x - 15, 88, x + 15, 118, (255, 255, 255), O); e(x - 4, 99, x + 5, 108, (40, 88, 120))
        d.line([(x - 14) * K, (84 - (4 if x < 128 else 0)) * K, (x + 14) * K, (84 - (0 if x < 128 else 4)) * K], fill=(168, 80, 32), width=4 * K)
    e(121, 116, 137, 134, (248, 200, 188), O); e(112, 144, 146, 178, (96, 24, 32), O); e(118, 164, 140, 178, (224, 88, 96))
    for x, y, r in ((92, 128, 12), (128, 72, 13), (112, 66, 9), (164, 132, 10)):
        e(x - r, y - r * .7, x + r, y + r * .7, (255, 255, 255), (208, 216, 224), 1)
    big = big.resize((256, 224), Image.BOX)
    im.paste(big, (0, 0), big.split()[3].point(lambda v: 255 if v > 127 else 0))
    d0 = ImageDraw.Draw(im)
    d0.rounded_rectangle([196, 128, 232, 190], 6, fill=(248, 152, 32), outline=(16, 16, 32)); d0.polygon([(196, 138), (180, 126), (184, 118), (204, 130)], fill=(248, 248, 248), outline=(16, 16, 32))
    text(im, 200, 150, 'SPF'); text(im, 204, 162, '60')
    d0.ellipse([156, 104, 176, 124], outline=R, width=2)
    text(im, 8, 12, 'COVERED 46%'); text(im, 152, 12, 'BURN'); bar(d0, 188, 12, 56, .3, R)
    d0.rounded_rectangle([8, 40, 66, 60], 4, fill=(255, 255, 255), outline=(16, 16, 32)); text(im, 14, 47, 'WH-WHY', (32, 32, 48))
    return im


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for f in (badminton, archery, campfire, kite, penny, dive, sunscreen):
        f().resize((768, 672), Image.NEAREST).save(os.path.join(OUT, f.__name__ + '.png'))
    for n, src, crop, h, g in (('title', 'cabin', (0, 0, 1, 1), 144, dict(sat=1.5, con=1.15, bri=1.1)),
                               ('gazebo', 'gazebo', (0, 0, 1, 1), 144, dict(sat=1.4, con=1.1, bri=1.1)),
                               ('pond', 'pond2', (0, 0, 1, 1), 144, dict(sat=1.5, con=1.1))):
        posterize(paint(src, crop, (256, h), **g), 48).resize((768, h * 3), Image.NEAREST).save(os.path.join(OUT, n + '.png'))
