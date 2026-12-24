"""Record all twelve tunes to soundtrack/*.m4a: once through, then the loop
comes round and fades. Needs macOS (afconvert).
    python3 tools/soundtrack.py && python3 tools/listen_page.py"""
import glob
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import audio        # noqa: E402
import jukebox      # noqa: E402
import songs        # noqa: E402

OUT = os.path.join(HERE, '..', 'soundtrack')


def main():
    audio.build()
    p = jukebox.Player(jukebox.make_rom())
    os.makedirs(OUT, exist_ok=True)
    keep = set()
    for i, s in enumerate(songs.all_songs()[:12]):
        p.stop()
        p.run(60)
        p.play(i)
        pcm = p.run(s.frames()[-1] + 420).astype(float)
        n = 6 * jukebox.RATE
        pcm[-n:] *= np.linspace(1, 0, n)[:, None] ** 1.5
        wav = os.path.join(audio.BUILD, 'soundtrack.wav')
        jukebox.save(wav, pcm.astype('<i2'))
        f = os.path.join(OUT, '%02d %s.m4a' % (i + 1, s.name))
        subprocess.check_call(['afconvert', '-f', 'm4af', '-d', 'aac', '-b', '128000', wav, f])
        os.remove(wav)
        keep.add(os.path.basename(f))
        print('%-32s %5.1f s' % (os.path.basename(f), len(pcm) / jukebox.RATE))
    for f in glob.glob(os.path.join(OUT, '*.m4a')):     # a tune that changed its name
        if os.path.basename(f) not in keep:
            os.remove(f)


if __name__ == '__main__':
    main()
