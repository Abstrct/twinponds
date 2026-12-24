"""Write a tune out as a plain lead sheet with no title, so someone who hasn't seen it can try to name what it
nods to: key-neutral facts only (speed, chords, melody in beats, drums, instruments).

    python3 tools/leadsheet.py 0 --secs 40          one song
    python3 tools/leadsheet.py --all out_dir        every song, shuffled, with the answers in key.json
The instrument names are kept plain on purpose: "loon" or "robot" would give the game away."""
import argparse
import importlib.util
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from audio import FPS_NOMINAL as FPS, nname, CHORD_INST     # noqa: E402

PLAIN = {'thin': 'thin guitar', 'radio': 'thin guitar, close chord', 'ring': 'picked guitar', 'pick': 'picked guitar', 'pluck': 'muted guitar', 'robot': 'square wave',
         'robo': 'voice-like tone', 'tune': 'voice-like tone', 'tunee': 'voice-like tone', 'ah': 'voice-like tone', 'ee': 'voice-like tone', 'oo': 'voice-like tone', 'blip': 'square wave',
         'chip': 'square wave', 'chip2': 'square wave', 'sq25': 'square wave', 'sq50': 'square wave', 'high': 'triangle wave', 'loon': 'soft gliding tone', 'whistle': 'soft gliding tone',
         'strum': 'strummed guitar', 'strumm': 'strummed guitar', 'chick': 'chopped guitar', 'chickm': 'chopped guitar', 'crunch': 'distorted guitar chords', 'mute': 'muted distorted guitar',
         'piano': 'piano', 'honky': 'piano', 'harp': 'reed tone', 'pad': 'reed tone', 'fiddle': 'bowed tone', 'brass': 'brass', 'stab': 'short chord', 'lead': 'electric lead'}
DR = {'k': 'kick', 's': 'snare', 'S': 'big snare', 'h': 'hat', 'o': 'open hat', 'x': 'crash', 't': 'tom', 'T': 'tom', 'r': 'rim click', 'c': 'clap',
      'H': 'shout', 'b': 'brush', 'g': 'ghost snare', 'z': 'foot stomp', 'j': 'shaker', 'y': 'ride'}


def sheet(s, secs):
    fr = s.frames()
    beat = 4 if s.bar == 16 else 3
    n = next((i for i in range(0, len(fr) - 1, s.bar) if fr[i] / FPS >= secs), s.bars * s.bar)
    bars = n // s.bar
    o = ['Speed: about %d beats a minute, %s.' % (round(60 * bars * s.bar / beat / (fr[n] / FPS)),
                                                  '4/4 with straight 16ths' if s.bar == 16 else 'four beats to the bar with a triplet swing'), '']
    ch = getattr(s, 'chords', None)

    def line(c, b):
        out = []
        for at, ln, m, inst, vol, leg in s.ch[c].notes:
            if b * s.bar <= at < (b + 1) * s.bar and vol > 3:
                nm = nname(m)
                out.append('%.2f %s%s(%.2f)' % (1 + (at - b * s.bar) / beat, '~' if leg else '', nm, ln / beat))
        return ', '.join(out) or 'rest'

    def insts(c, a, b):
        seen = []
        for at, ln, m, inst, vol, leg in s.ch[c].notes:
            if a <= at < b and PLAIN.get(inst, inst) not in seen:
                seen.append(PLAIN.get(inst, inst))
        return ' + '.join(seen)
    last = None
    for b in range(bars):
        lab = (insts(0, b * s.bar, (b + 1) * s.bar), insts(1, b * s.bar, (b + 1) * s.bar))
        o.append('Bar %d  chord %s' % (b + 1, ' '.join(ch[b]) if ch else '?'))
        o.append('   lead [%s]: %s' % (lab[0] or '-', line(0, b)))
        o.append('   second part [%s]' % (lab[1] or '-') + (': ' + line(1, b) if lab[1] and not any(k in lab[1] for k in ('strum', 'chop', 'distorted', 'chopped')) and b < 8 else ''))
        d = [(at - b * s.bar, l) for at, l, v in s.ch[3].drums if b * s.bar <= at < (b + 1) * s.bar]
        t = '; '.join('%s on %s' % (DR[k], ' '.join('%g' % (1 + a / beat) for a, l in d if l == k)) for k in dict.fromkeys(l for _, l in d))
        if t != last:
            o.append('   drums: ' + (t or 'none'))
        last = t
    return '\n'.join(o) + '\n'


def load(path):
    if not path:
        import songs
        return songs
    sp = importlib.util.spec_from_file_location('songs_alt', path)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('song', nargs='?', type=int)
    ap.add_argument('--secs', type=float, default=40)
    ap.add_argument('--all')
    ap.add_argument('--songs', help='another songs.py to read')
    ap.add_argument('--seed', type=int, default=7)
    a = ap.parse_args()
    S = load(a.songs).all_songs()[:12]
    if a.all:
        os.makedirs(a.all, exist_ok=True)
        order = list(range(12))
        random.Random(a.seed).shuffle(order)
        with open(os.path.join(a.all, 'tunes.txt'), 'w') as f:
            for k, i in enumerate(order):
                f.write('=== TUNE %s ===\n%s\n' % ('ABCDEFGHIJKL'[k], sheet(S[i], a.secs)))
        json.dump({'ABCDEFGHIJKL'[k]: S[i].name for k, i in enumerate(order)}, open(os.path.join(a.all, 'key.json'), 'w'), indent=1)
        print(open(os.path.join(a.all, 'key.json')).read())
    else:
        print(sheet(S[a.song], a.secs))
