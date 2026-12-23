"""Every still picture on the website (`make webart`): web/img/*.png, the icons, and the picture a shared link shows.
The moving ones are clips.py's. None of it comes from a photograph."""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, '..', '..', 'web')
sys.path[:0] = [HERE, os.path.join(HERE, '..')]
import yard as Y  # noqa: E402  (puts art/photos on the path)
import aframe  # noqa: E402
import art_menu  # noqa: E402
import art_title  # noqa: E402
import cast  # noqa: E402
import signs  # noqa: E402
from art_ceremony import FIRE_H, FIRE_N, FIRE_W, FLAME  # noqa: E402
from px import fire  # noqa: E402

SIGNS = dict(off='off', steamwhistle='steam', fireball='fireball', belmonts='belmont', martin='martin', kaboom='kaboom', reynolds='reynolds', nuts='nuts',
             redbull='redbull')
TINY = '''
................
.......oo.......
......oooo......
......oyyo......
.....orrrro.....
.....oryyro.....
....orryyrro....
....orrrrrro....
...orrrrrrrro...
...orrrwwrrro...
..orryrwwryrro..
..orryrwwryrro..
.orrrrrwwrrrrro.
.orrrrrwwrrrrro.
gggggggggggggggg
gggggggggggggggg'''


def save(im, name):
    p = os.path.join(WEB, name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if im.mode == 'RGB' and len(im.getcolors(1 << 24)) <= 256:
        im = im.quantize(256, dither=0)
    im.save(p, optimize=True)
    print('%-22s %4d x %-4d %4d KB' % (name, *im.size, os.path.getsize(p) // 1024))


def logo():
    im = art_title.logo_layer()
    return im.crop(im.getbbox())


def the_map():
    """the album's map (docs/map.png) without its lettering; what the big letters leave along the top becomes sky"""
    im = Image.open(os.path.join(WEB, '..', 'docs', 'map.png')).convert('RGB').resize((256, 224), 0).crop((0, 38, 256, 196))
    px = im.load()
    ink = lambda c: sum(c) < 240 or c[0] > c[2] + 40
    for y in range(6):
        for x in range(200):
            if ink(px[x, y]):
                px[x, y] = next(px[q, y] for d in range(1, 200) for q in (x - d, x + d) if 0 <= q < 256 and not ink(px[q, y]))
    return im


def flames():
    o = np.zeros((FIRE_H, FIRE_W * FIRE_N, 4), np.uint8)
    pal = np.array([(0, 0, 0, 0)] + [(*(int(c[i:i + 2], 16) for i in (1, 3, 5)), 255) for c in FLAME], np.uint8)
    for k in range(FIRE_N):
        o[:, k * FIRE_W:(k + 1) * FIRE_W] = pal[fire(FIRE_W, FIRE_H, k, FIRE_N).astype(int)]
    return Image.fromarray(o, 'RGBA')


def crew():
    o = Image.new('RGBA', (8 * cast.PORT_W, 3 * cast.PORT_H))
    for i, w in enumerate(cast.CAST):
        p = cast.portrait(i)
        a = np.dstack([cast.rgb(p, w), np.where(p > 0, 255, 0)]).astype(np.uint8)
        o.paste(Image.fromarray(a, 'RGBA'), (i % 8 * cast.PORT_W, i // 8 * cast.PORT_H))
    return o


def tiny():
    pal = dict(zip('.oyrwg', ((24, 32, 72), (224, 128, 72), (248, 216, 104), (112, 48, 48), (248, 224, 176), (40, 68, 60))))
    im = Image.new('RGB', (16, 16))
    for y, r in enumerate(TINY.strip().split('\n')):
        for x, c in enumerate(r):
            im.putpixel((x, y), pal[c])
    return im


if __name__ == '__main__':
    night = Y.yard()
    save(night, 'img/yard.png')
    save(Y.pond(), 'img/ponds.png')
    save(flames(), 'img/fire.png')
    save(logo(), 'img/logo.png')
    save(crew(), 'img/crew.png')
    save(art_menu.pattern_layer().convert('RGB').crop((0, 0, 128, 128)), 'img/blanket.png')
    save(the_map(), 'img/map.png')
    for name, f in SIGNS.items():
        save(getattr(signs, f)().convert('RGB'), 'img/sign_%s.png' % name)

    house = aframe.paint()
    house = house if isinstance(house, Image.Image) else house.image(aframe.P)
    gable = house.convert('RGB').crop((48, 28, 176, 156))
    save(gable.resize((512, 512), 0), 'play/icon-512.png')
    save(gable.crop((16, 0, 112, 96)).resize((192, 192), 0), 'play/icon-192.png')
    save(gable.crop((19, 0, 109, 90)).resize((180, 180), 0), 'icon.png')
    save(tiny().resize((32, 32), 0), 'favicon.png')

    # the link's picture: the yard with badminton on the sheet
    game = Image.open(os.path.join(WEB, 'img', 'badm.png')).convert('RGB')
    og = night.crop((180, 0, 780, 315)).resize((1200, 630), 0)
    game = game.resize((256 * 8, 224 * 8), 0).resize((Y.SHEET[0] * 2, Y.SHEET[1] * 2), Image.LANCZOS)
    og.paste(game, ((Y.CX - Y.SHEET[0] // 2 - 180) * 2, Y.TOP * 2))
    lg = logo()
    lg = lg.resize((lg.width * 2, lg.height * 2), 0)
    og.paste(lg, ((Y.CX - 180) * 2 - lg.width // 2, 6), lg)
    f = flames().crop((0, 0, FIRE_W, FIRE_H)).resize((FIRE_W * 2, FIRE_H * 2), 0)
    og.paste(f, ((Y.FIRE[0] - 180 - FIRE_W // 2) * 2, (Y.FIRE[1] + 8 - FIRE_H) * 2), f)
    save(og, 'og.png')
