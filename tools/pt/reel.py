"""Film a bot's run: reel.py EVENT POLICY OUT.png [--start F] [--every N] [--n COUNT] [--cols C] [--scale S] [--seed K] [--latency L]
A contact sheet of real play, for looking at art and motion (every=1 for back-to-back frames)."""
import argparse
import os
import random
import sys
import tempfile
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from PIL import Image, ImageDraw
from pt import Game, goto_target
from policies import POLICIES

p = argparse.ArgumentParser()
p.add_argument('event'); p.add_argument('policy'); p.add_argument('out')
for k, v in dict(start=0, every=240, n=16, cols=4, scale=1, seed=1, latency=0).items():
    p.add_argument('--' + k, type=int, default=v)
a = p.parse_args()
pol = POLICIES[a.policy]()
g = Game(); pol.game = g
goto_target(g, a.event)
rng = random.Random(a.seed)
g.core.poke(g.sym['rng'], bytes([rng.randrange(1, 256), rng.randrange(256)]))
shots, hold, late = [], 0, []
tmp = os.path.join(tempfile.mkdtemp(), 's.png')
for t in range(a.start + a.every * a.n):
    if t % pol.every == 0:
        late.append((t + a.latency, pol.act(t, g.last, rng)))
    while late and late[0][0] <= t:
        hold = late.pop(0)[1]
    g.step(1, hold)
    if t >= a.start and (t - a.start) % a.every == 0:
        g.core.shot(tmp)
        im = Image.open(tmp).convert('RGB')
        if im.width != 256 * a.scale:
            im = im.resize((256 * a.scale, 224 * a.scale), 0)
        ImageDraw.Draw(im).text((2, im.height - 11), '%d' % t, fill=(255, 255, 0))
        shots.append(im)
rows = -(-len(shots) // a.cols)
W, H = shots[0].size
o = Image.new('RGB', (W * a.cols, H * rows))
for i, im in enumerate(shots):
    o.paste(im, (i % a.cols * W, i // a.cols * H))
o.save(a.out)
print(g.state(full=False)['scene'], g.last['ev_score'], len(shots))
