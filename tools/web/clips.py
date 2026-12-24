"""The seven clips on the website: a bot plays each event on the real ROM, and the page gets a few seconds of it.

    python3 tools/web/clips.py [EVENT ...]     -> web/img/EVENT.webp (moving), web/img/EVENT.png (still)
                                          and web/img/title.png, what a phone sees on the sheet

Every fourth frame, 256 x 224, lossless: the page draws them at 4:3, as a television would."""
import os
import random
import sys
import tempfile
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
sys.path[:0] = [os.path.join(HERE, '..', 'pt')]
from PIL import Image  # noqa: E402
from policies import POLICIES  # noqa: E402
from pt import Game, goto_target  # noqa: E402

EVERY = 4
CLIP = dict(          # who plays, the first and last picture kept, and the one that stands still
    badm=('badm_good', 414, 490, 470), arch=('arch_master', 398, 462, 440), fire=('fire_camper', 352, 424, 372), kite=('kite_ace', 216, 276, 252),
    penny=('penny_pro', 396, 462, 420), dive=('dive_ace', 146, 212, 158), sun=('sun_casual', 380, 464, 440))


def film(ev):
    bot, a, b, still = CLIP[ev]
    pol, g = POLICIES[bot](), Game()
    pol.game = g
    goto_target(g, ev)
    rng = random.Random(4)
    g.core.poke(g.sym['rng'], bytes([77, 31]))
    shot = os.path.join(tempfile.mkdtemp(), 's.png')
    hold, pics = 0, []
    for t in range(b * EVERY):
        if t % pol.every == 0:
            hold = pol.act(t, g.last, rng)
        g.step(1, hold)
        if t % EVERY == 0 and t >= a * EVERY:
            g.core.shot(shot, 1)
            im = Image.open(shot).convert('RGB')
            pics.append(im if im.width == 256 else im.resize((256, 224), 0))
    out = os.path.join(ROOT, 'web', 'img', ev)
    pics[0].save(out + '.webp', save_all=True, append_images=pics[1:], duration=round(1000 * EVERY / 60.0988), loop=0, lossless=True,
                 quality=90, method=6, minimize_size=True)
    pics[still - a].save(out + '.png', optimize=True)
    return ev, len(pics), os.path.getsize(out + '.webp') // 1024


def title():
    g = Game()
    g.step(570)                                  # PRESS START is blinked off: the page's Play button goes there
    g.core.shot(os.path.join(ROOT, 'web', 'img', 'title.png'), 1)


if __name__ == '__main__':
    title()
    with Pool(7) as p:
        for r in p.imap_unordered(film, sys.argv[1:] or list(CLIP)):
            print('%-6s %3d pictures %4d KB' % r, flush=True)
