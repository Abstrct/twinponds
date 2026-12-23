"""Dev helper: a 'notegram' of a recording (jukebox.py --gram makes them):
energy at each semitone C2..C8 over time, one row per semitone, C rows marked,
to eyeball the music.
    python3 tools/notegram.py song.wav|song.raw out.png"""
import sys
import wave
import numpy as np
from PIL import Image

RATE = 32040
LOW, ROWS, ROW_H = 36, 73, 6
COLS = 24                       # columns a second


def main(path, out):
    if path.endswith('.wav'):
        with wave.open(path) as w:
            raw = w.readframes(w.getnframes())
    else:
        raw = open(path, 'rb').read()
    x = np.frombuffer(raw, '<i2').reshape(-1, 2).mean(axis=1) / 32768
    freqs = 440 * 2 ** ((np.arange(ROWS) + LOW - 69) / 12)
    hop = RATE // COLS
    grid = np.zeros((ROWS, max(1, len(x) // hop)))
    for size, sel in ((8192, freqs < 260), (4096, (freqs >= 260) & (freqs < 700)), (2048, freqs >= 700)):
        win = np.hanning(size)
        bins = np.rint(freqs[sel] / RATE * size * 2).astype(int)
        pad = np.concatenate([np.zeros(size // 2), x, np.zeros(size)])
        for c in range(grid.shape[1]):
            grid[sel, c] = np.abs(np.fft.rfft(pad[c * hop:c * hop + size] * win, size * 2))[bins] / size
    db = np.clip(1 + np.log10(grid / grid.max() + 1e-9) / 2, 0, 1)
    img = np.zeros((ROWS * ROW_H, grid.shape[1] * 3, 3), np.uint8)
    big = np.repeat(np.repeat(db[::-1], ROW_H, axis=0), 3, axis=1)
    img[..., 0] = big * 255
    img[..., 1] = big ** 2 * 230
    img[..., 2] = 40 + big ** 4 * 120
    for r in range(0, ROWS, 12):
        img[(ROWS - 1 - r) * ROW_H + ROW_H - 1, :, 2] = 140
    Image.fromarray(img).save(out)
    print('%.1f s -> %s' % (len(x) / RATE, out))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
