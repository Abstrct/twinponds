"""SPC700 audio data: BRR samples + directory, pitch table, instruments, drums,
sound effects, and the songs (written in tools/songs.py), compiled to the
pattern format audio.s plays (its header comment has the byte codes).

Every sample is synthesised here (no recordings): additive plucked strings,
strummed chords, a honky piano, reeds, vowels, drums, and the dog, the goose,
the cough and the sunscreen bottle.

Song tokens, one 16th note each unless ':N' makes them last N steps:
  C#5     a note                  ~D5     legato: new pitch, no new attack
  .       hold      -  key off    k s ... drums (DRUMS below)
and settings that take no time, put before the note they should affect:
  @name   instrument              %n      volume (n+1)/16, 15 = full
  ^n      glide time for ~ notes: 2^n frames, ^0 snaps (auto-tune!)
  vN      vibrato depth 0-4       *n      tempo pair n of the song's list"""
import hashlib
import math
import os
import re
import struct
import numpy as np
from snes import out, BUILD

RATE = 32000
FPS_NOMINAL = 60.0988
DIR_ADDR = 0x3000
BLOB_MAX = 28 * 1024
GAIN = 0.88         # on every voice volume below: the DSP clamps the sum of the
                    # voices before the master volume, so leave it room there

# ---------------------------------------------------------------------------
# BRR


def _brr_step(n, shift, filt, p1, p2):
    """One sample through the DSP's BRR decoder (blargg's spc_dsp): nibble n,
    the two samples before it as stored (doubled, 16-bit) -> the new one."""
    s = (n << shift) >> 1
    q = p2 >> 1
    if filt == 1:
        s += (p1 >> 1) + ((-p1) >> 5)
    elif filt == 2:
        s += p1 - q + (q >> 4) + ((p1 * -3) >> 6)
    elif filt == 3:
        s += p1 - q + ((p1 * -13) >> 7) + ((q * 3) >> 4)
    s = max(-32768, min(32767, s))
    s = (s * 2) & 0xFFFF
    return s - 0x10000 if s & 0x8000 else s


def brr_encode(samples, loop=None):
    """BRR with the prediction filters: each block takes the filter and shift
    that track it best, decoded exactly as the DSP will, so the error never
    builds up. The first block, and the first block of the loop (a sample
    index, a multiple of 16), use filter 0: they have no history they can
    trust. samples: -32768..32767, kept under the decoder's 16-bit wrap."""
    s = [max(-30000, min(30000, int(round(v)))) for v in samples]
    while len(s) % 16:
        s.append(0)
    key = hashlib.sha1(struct.pack('<%dh' % len(s), *s) + repr(loop).encode() + b'v2').hexdigest()
    cache = os.path.join(BUILD, 'brr_cache', key)
    if os.path.exists(cache):
        with open(cache, 'rb') as f:
            return f.read()
    data = bytearray()
    p1 = p2 = 0
    nblocks = len(s) // 16
    for b in range(nblocks):
        blk = s[b * 16:(b + 1) * 16]
        best = None
        first = b == 0 or (loop is not None and b * 16 == loop)
        for filt in ((0,) if first else (0, 1, 2, 3)):
            for shift in range(0, 13):
                a1, a2 = p1, p2
                err = 0
                nibs = []
                for v in blk:
                    base = _brr_step(0, shift, filt, a1, a2)
                    n = int(round((v - base) / (1 << shift)))
                    n = max(-8, min(7, n))
                    got = _brr_step(n, shift, filt, a1, a2)
                    err += (got - v) ** 2
                    if best is not None and err >= best[0]:
                        break
                    nibs.append(n & 0xF)
                    a2, a1 = a1, got
                else:
                    best = (err, filt, shift, nibs, a1, a2)
        _, filt, shift, nibs, p1, p2 = best
        hdr = (shift << 4) | (filt << 2)
        if b == nblocks - 1:
            hdr |= 1 if loop is None else 3
        data.append(hdr)
        for i in range(0, 16, 2):
            data.append((nibs[i] << 4) | nibs[i + 1])
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    with open(cache, 'wb') as f:
        f.write(bytes(data))
    return bytes(data)


def brr_decode(brr):
    """BRR back to samples (what the DSP plays, before interpolation)."""
    pcm = []
    p1 = p2 = 0
    for b in range(0, len(brr), 9):
        sh, filt = brr[b] >> 4, (brr[b] >> 2) & 3
        for i in range(8):
            for n in (brr[b + 1 + i] >> 4, brr[b + 1 + i] & 15):
                v = _brr_step(n - 16 if n >= 8 else n, sh, filt, p1, p2)
                p2, p1 = p1, v
                pcm.append(v)
    return pcm


# ---------------------------------------------------------------------------
# synthesis helpers

RNG = np.random.RandomState


def norm(x, peak=17000):
    x = np.asarray(x, float)
    return x * (peak / np.abs(x).max())


def fft_filter(x, lo=None, hi=None, rate=RATE, order=2):
    """Smooth band limits: x through a high-pass at lo and a low-pass at hi (Hz)."""
    n = len(x)
    F = np.fft.rfft(np.concatenate([x, np.zeros(n)]))
    f = np.fft.rfftfreq(2 * n, 1 / rate)
    if lo:
        F *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** (2 * order)) ** .5
    if hi:
        F *= 1 / (1 + (f / hi) ** (2 * order)) ** .5
    return np.fft.irfft(F)[:n]


def resonate(x, bands, rate):
    """Formants: x through peaks (centre Hz, width Hz, gain), summed."""
    n = len(x)
    F = np.fft.rfft(np.concatenate([x, np.zeros(n)]))
    f = np.fft.rfftfreq(2 * n, 1 / rate)
    H = sum(g / (1 + ((f - c) / (w / 2)) ** 2) ** .5 for c, w, g in bands)
    return np.fft.irfft(F * H)[:n]


def fade(x, tail=0.2, head=0):
    """A one-shot: a DC blocker (one-pole high-pass, about 25 Hz) takes out
    the offset its first lobe leaves, and the last part fades to zero so the
    sample doesn't stop mid-swing (a click every beat)."""
    y = np.zeros(len(x))
    x1 = y1 = 0.0
    for i, v in enumerate(x):
        y1 = v - x1 + 0.995 * y1
        x1 = v
        y[i] = y1
    k = int(len(y) * tail)
    y[-k:] *= np.linspace(1, 0, k)
    if head:
        y[:head] *= np.linspace(0, 1, head)
    return y


def env_pts(n, *pts):
    """Piecewise-linear envelope: (fraction of n, level) points."""
    return np.interp(np.arange(n) / n, [p[0] for p in pts], [p[1] for p in pts])


# ---------------------------------------------------------------------------
# tones: one cycle, or an attack that runs into a seamless loop


def pulse(duty, n=32, amp=6800):
    k = int(n * duty)
    x = np.array([amp if i < k else -amp for i in range(n)], float)
    return x - x.mean()


def tri(n=32, amp=7500):
    p = np.arange(n) / n
    return amp * np.where(p < .5, 4 * p - 1, 3 - 4 * p)


def cycle(amps, n, seed=None, peak=8000):
    """One cycle of n samples from harmonic amplitudes (a dict or a list from
    harmonic 1), sine phase or, with a seed, scattered phases."""
    if not isinstance(amps, dict):
        amps = {k + 1: a for k, a in enumerate(amps)}
    t = np.arange(n) * 2 * np.pi / n
    r = RNG(seed or 0)
    x = np.zeros(n)
    for k, a in amps.items():
        if k < n // 2:
            x += a * np.sin(k * t + (r.rand() * 6.28 if seed else 0))
    return norm(x, peak)


def vowel(formants, n=64, f0=300, tilt=1.0, peak=8500):
    """One cycle of a sung vowel: a buzz whose harmonics peak at the formants
    (Hz, width, gain) when it is sung at f0."""
    amps = {}
    for k in range(1, n // 2 - 1):
        f = k * f0
        amps[k] = k ** -tilt * (0.06 + sum(g / (1 + ((f - c) / w) ** 2) for c, w, g in formants))
    return cycle(amps, n, seed=3, peak=peak)


def string(parts, attack, loop, seed=1, noise=0.0, noise_len=200, peak=16000):
    """Plucked strings, struck and then ringing into a seamless loop.
    parts: (period in samples, amplitude, start sample, pluck point 0-1,
    brightness, decay): every period must divide the loop length evenly.
    Each partial k starts at sin(pi k p) / k^bright and dies at decay * k,
    and from the loop point on the levels are frozen: the ADSR fades the rest."""
    n = attack + loop
    t = np.arange(n)
    x = np.zeros(n)
    r = RNG(seed)
    for period, amp, start, pluck, bright, decay in parts:
        assert abs(loop / period - round(loop / period)) < 1e-9, (period, loop)
        on = np.clip((t - start) / 10, 0, 1)
        age = np.clip(np.minimum(t, attack) - start, 0, None)
        k = 1
        while k < period / 2 - .5:
            a = amp * abs(math.sin(math.pi * k * pluck)) / k ** bright
            d = np.exp(-age * decay * (.35 + .1 * k + .012 * k * k) / 1000)
            x += on * a * d * np.sin(2 * np.pi * k * t / period + r.rand() * 6.28)
            k += 1
    if noise:
        burst = r.randn(n) * np.exp(-t / noise_len)
        burst[attack:] = 0
        x += noise * fft_filter(burst, 1500, 9000) * np.abs(x).max()
    return norm(x, peak)


def guitar():
    """Acoustic guitar, 64 samples a cycle: a bright pick, then the ring."""
    return string([(64, 1, 0, .17, 1.0, .8)], 2432, 64, seed=5, noise=.16, noise_len=80), 2432


def strum_major():
    """A whole open major chord, 128 samples a cycle at the root: root, fifth,
    root, third, fifth, root, raked low to high."""
    u = 512
    ps = [(u / 4, 1, 0), (u / 6, .8, 110), (u / 8, .8, 215), (u / 10, .75, 315), (u / 12, .6, 410), (u / 16, .5, 500)]
    return string([(p, a, s, .16, .95, .55) for p, a, s in ps], 3072, u, seed=9, noise=.1, noise_len=260), 3072


def strum_minor():
    """The minor one: its third is 19/16, dead on the tempered pitch."""
    u = 1024
    ps = [(u / 8, 1, 0), (u / 12, .8, 110), (u / 16, .8, 215), (u / 19, .75, 315), (u / 24, .6, 410), (u / 32, .5, 500)]
    return string([(p, a, s, .16, .95, .55) for p, a, s in ps], 2816, u, seed=9, noise=.1, noise_len=260), 2816


def radio():
    """A guitar on a car radio: a close major chord (4:5:6:8, 128 samples a
    cycle at the root) through a little overdriven speaker with no bottom to
    it. Over E, G or A in the bass, a G chord is Em7, G and A7sus4: the same
    two fingers never leave the strings."""
    u, atk = 512, 1536
    ps = [(u / 4, 1, 0, .14, .7, .5), (u / 5, .9, 90, .14, .7, .5), (u / 6, .9, 170, .14, .7, .5), (u / 8, .9, 250, .14, .7, .5)]
    x = string(ps, atk, u, seed=9, noise=.12, noise_len=160, peak=1.0)

    def speaker(y, step):                           # frequencies as heard with the root at G3
        F = np.fft.rfft(y)
        f = np.arange(len(F)) * step
        return np.fft.irfft(F * (f / 420) ** 2 / (1 + (f / 420) ** 2) / (1 + (f / 3400) ** 4), len(y))
    y = np.tanh(1.8 * x)
    ring = speaker(y[-u:], 196 / 4)                 # the loop on its own closes exactly
    lead = speaker(np.concatenate([y, np.tile(y[-u:], 2)]), 196 / 4 * u / (atk + 3 * u))[:atk]
    k = np.clip((np.arange(atk) - (atk - u)) / u, 0, 1)
    lead = lead * (1 - k) + np.resize(ring, atk) * k  # atk is whole turns of the loop
    return norm(np.concatenate([lead, ring]), 16000), atk


def crunch():
    """A fuzzy power chord, 128 samples a cycle at the root: root, fifth and
    octave into the same overdriven amp."""
    n = 512 + 256
    t = np.arange(n)
    x = np.zeros(n)
    for ratio, a in ((1, 1), (1.5, .8), (2, .5)):
        for k in range(1, 7):
            x += a / k * np.sin(2 * np.pi * t * ratio * k / 128 + k * ratio)
    y = np.tanh(x * 2.2 + .25)
    # the amp's speaker, applied to the periodic wave so the loop stays closed
    F = np.fft.rfft(y[-256:])
    f = np.arange(len(F)) / 256 * 128            # in units of the root
    F *= 1 / (1 + (f / 22) ** 4)
    F[0] = 0
    per = np.fft.irfft(F)
    y = np.tile(per, 4)[-n:] if n % 256 == 0 else np.resize(per, n)
    pick = RNG(4).randn(n) * np.exp(-t / 60) * np.abs(per).max() * .5
    pick[512:] = 0
    return norm(y * (1 + .35 * np.exp(-t / 120) * (t < 512)) + fft_filter(pick, 2000, 10000), 15000), 512


def piano():
    """A pub piano with two strings a note, a quarter-semitone apart: 32
    samples a cycle, and a loop long enough for the honk to beat."""
    n, loop = 768, 2048
    t = np.arange(n + loop)
    x = np.zeros(n + loop)
    r = RNG(12)
    for cyc, amp in ((64, 1), (65, .8)):
        for k in range(1, 15):
            a = amp * abs(math.sin(math.pi * k * .12)) / k ** .75
            age = np.minimum(t, n)
            x += a * np.exp(-age * (.3 + .2 * k) / 1500) * np.sin(2 * np.pi * k * cyc * t / loop + r.rand() * 6.28)
    burst = r.randn(n + loop) * np.exp(-t / 50)
    burst[n:] = 0
    x += .2 * fft_filter(burst, 500, 6000) * np.abs(x).max()
    return norm(x, 15000), n


def block():
    """Both hands on the pub piano: a whole major chord (4:5:6:8) at once.
    With its fifth-below or its relative minor in the bass it's three chords."""
    u = 512
    ps = [(u / 4, 1, 0, .12, .8, .9), (u / 5, .8, 12, .12, .8, .9), (u / 6, .8, 20, .12, .8, .9), (u / 8, .7, 30, .12, .8, .9)]
    return string(ps, 1024, u, seed=5, noise=.25, noise_len=60, peak=15500), 1024


def reeds():
    """Two reeds a little apart, 32 samples a cycle (64 against 65 in the
    loop): a harmonica, or with a slow attack an accordion pad."""
    loop = 2048
    t = np.arange(loop)
    x = np.zeros(loop)
    r = RNG(21)
    amps = [1, .75, .9, .55, .6, .35, .3, .22, .18, .12, .1, .07]
    for cyc, amp in ((64, 1), (65, .55)):
        for k, a in enumerate(amps, 1):
            x += amp * a * np.sin(2 * np.pi * k * cyc * t / loop + r.rand() * 6.28)
    return norm(x, 13000), 0


def e_bass():
    """Fingered electric bass, 64 samples a cycle."""
    return string([(64, 1, 0, .22, .9, 3.0)], 704, 64, seed=2, noise=.08, noise_len=50, peak=15000), 704


def wow_bass():
    """A squelchy synth bass: a saw whose top closes like a filter."""
    n, loop = 960, 64
    t = np.arange(n + loop)
    x = np.zeros(n + loop)
    for k in range(1, 28):
        age = np.minimum(t, n)
        cut = 4 + 22 * np.exp(-age / 260)
        x += np.sin(2 * np.pi * k * t / 64) / k ** .8 / (1 + (k / cut) ** 4) * (1 + 1.5 * np.exp(-((k - cut) / 2) ** 2))
    return norm(x, 14000), n


# ---------------------------------------------------------------------------
# drums (played back at 16 kHz)


def kick():
    n = 1600
    t = np.arange(n) / 16000
    ph = 2 * np.pi * np.cumsum(46 + 170 * np.exp(-t * 42)) / 16000
    x = np.sin(ph) * np.exp(-t * 19) + .25 * np.sin(ph * 2) * np.exp(-t * 45)
    x += .12 * RNG(1).randn(n) * np.exp(-t * 400)
    return norm(fade(x), 19000)


def tom():
    n = 1920
    t = np.arange(n) / 16000
    ph = 2 * np.pi * np.cumsum(98 + 95 * np.exp(-t * 26)) / 16000
    x = np.sin(ph) * np.exp(-t * 14) + .3 * np.sin(ph * 1.6) * np.exp(-t * 30)
    x += .1 * RNG(2).randn(n) * np.exp(-t * 200)
    return norm(fade(x), 18000)


def snare():
    n = 2048
    t = np.arange(n) / 16000
    r = RNG(7)
    head = np.sin(2 * np.pi * np.cumsum(185 + 90 * np.exp(-t * 90)) / 16000) * np.exp(-t * 30)
    head += .5 * np.sin(2 * np.pi * 331 * t) * np.exp(-t * 38)
    wires = fft_filter(r.randn(n), 1300, 6500, 16000) * (np.exp(-t * 26) + .8 * np.exp(-t * 160))
    return norm(fade(head * .8 + wires * 1.0), 19000)


def clap():
    n = 1600
    t = np.arange(n) / 16000
    r = RNG(8)
    e = np.zeros(n)
    for s, a in ((0, .7), (.009, .8), (.019, 1.0)):     # three pairs of hands
        e += a * np.where(t >= s, np.exp(-(t - s) * 260), 0)
    e += .32 * np.where(t >= .019, np.exp(-(t - .019) * 34), 0)
    return norm(fade(resonate(r.randn(n), [(1150, 700, 1), (2300, 1500, .45)], 16000) * e), 19000)


def voices(rate, n, singers, formants, breath, env, seed=1):
    """A few people making the same noise: (f0 Hz, delay s, level, pitch curve
    of t) buzzes through formant frames [(fraction, [(Hz, width, gain)..])..]."""
    t = np.arange(n) / rate
    r = RNG(seed)
    buzz = np.zeros(n)
    for f0, delay, level, curve in singers:
        f = f0 * curve(np.clip(t - delay, 0, None)) * (1 + .012 * np.sin(2 * np.pi * (5 + r.rand()) * t + r.rand() * 6))
        ph = 2 * np.pi * np.cumsum(f) / rate + r.rand() * 6
        v = np.zeros(n)
        for k in range(1, int(rate * .45 / f.max()) + 1):
            v += np.sin(k * ph) / k ** .75
        buzz += level * v * (t >= delay)
    src = buzz + breath * r.randn(n) * np.abs(buzz).max()
    x = np.zeros(n)
    pts = [f[0] for f in formants]
    for i, (_, bands) in enumerate(formants):
        w = np.interp(np.arange(n) / n, pts, [1.0 if j == i else 0.0 for j in range(len(pts))])
        x += w * resonate(src, bands, rate)
    return x * env


EH = [(560, 130, 1), (1850, 200, .7), (2600, 300, .4)]
EE = [(330, 90, 1), (2250, 250, .7), (3000, 300, .4)]
AH = [(760, 150, 1), (1200, 180, .8), (2600, 300, .3)]
OO = [(340, 100, 1), (820, 160, .4), (2300, 300, .06)]
UH = [(600, 160, 1), (1050, 200, .7), (2400, 300, .3)]


def hey():
    """Five friends round a fire: HEY!"""
    rate, n = 11000, 2992
    c = lambda t: 1.06 - .5 * np.clip(t - .10, 0, None)
    crew = [(147, 0, 1, c), (185, .012, .9, c), (220, .006, .9, c), (294, .02, .7, c), (370, .016, .6, c)]
    env = env_pts(n, (0, .15), (.04, .55), (.12, 1), (.45, .85), (1, 0))
    return norm(fade(voices(rate, n, crew, [(0, EH), (.45, EH), (.85, EE)], .10, env, seed=4)), 19000)


# ---------------------------------------------------------------------------
# effects samples


def bark():
    """Penny, a small dog with a big opinion."""
    rate, n = 11000, 1600
    c = lambda t: 1 + .55 * np.exp(-((t - .035) / .03) ** 2) - 1.6 * np.clip(t - .07, 0, None)
    env = env_pts(n, (0, 0), (.05, .7), (.2, 1), (.5, .8), (1, 0))
    x = voices(rate, n, [(390, 0, 1, c)], [(0, UH), (.25, AH), (1, OO)], .35, env, seed=2)
    return norm(np.tanh(fade(x) / np.abs(x).max() * 2.5), 18000)


def honk():
    """A goose with a grievance: a reedy double-pitched HAWNK."""
    rate, n = 11000, 2800
    c = lambda t: np.where(t < .055, .72 + 2 * t, 1.17 - .9 * np.clip(t - .055, 0, None))
    env = env_pts(n, (0, 0), (.04, .8), (.2, .75), (.24, 1), (.7, .8), (1, 0))
    x = voices(rate, n, [(430, 0, 1, c)], [(0, OO), (.25, [(950, 200, 1), (1500, 200, .9), (2900, 400, .5)]),
                                            (1, [(800, 200, 1), (1300, 200, .7), (2700, 400, .3)])], .12, env, seed=6)
    return norm(np.tanh(fade(x) / np.abs(x).max() * 2.2), 17000)


def chomp():
    """Teeth: a quick wet opening, then CLACK and a little hollow 'omp'."""
    rate, n = 16000, 1760
    t = np.arange(n) / rate
    r = RNG(5)
    at = .022
    u = np.clip(t - at, 0, None)
    on = t >= at
    open_ = .30 * resonate(r.randn(n), [(900 + 0 * n, 500, 1), (2600, 600, .5)], rate) * np.exp(-((t - .012) / .006) ** 2)
    clack = on * (np.sin(2 * np.pi * 2350 * u) * np.exp(-u * 330) + .8 * np.sin(2 * np.pi * 3420 * u) * np.exp(-u * 420) +
                  .8 * r.randn(n) * np.exp(-u * 700))
    f = 175 + 330 * np.exp(-u * 55)
    omp = on * np.sin(2 * np.pi * np.cumsum(f) / rate) * np.exp(-u * 42)
    omp += on * .4 * np.sin(4 * np.pi * np.cumsum(f) / rate) * np.exp(-u * 60)
    return norm(fade(open_ + 1.15 * clack + 1.1 * omp, .15), 21000)


def thwack():
    """Racket on birdie: the strings ping, the cork pops."""
    rate, n = 16000, 1120
    t = np.arange(n) / rate
    r = RNG(3)
    x = 1.0 * fft_filter(r.randn(n), 900, 6000, rate) * np.exp(-t * 190)
    x += .9 * np.sin(2 * np.pi * (540 * t + 9 * (1 - np.exp(-t * 60)) / 60 * 10)) * np.exp(-t * 75)
    x += .5 * np.sin(2 * np.pi * 1390 * t) * np.exp(-t * 95)
    return norm(fade(x), 20000)


def thunk():
    """An arrow in a straw bale: a woody thud, and the shaft quivers after."""
    rate, n = 11000, 2000
    t = np.arange(n) / rate
    r = RNG(6)
    x = 1.2 * np.sin(2 * np.pi * np.cumsum(120 + 170 * np.exp(-t * 70)) / rate) * np.exp(-t * 32)
    x += .8 * fft_filter(r.randn(n), 300, 2500, rate) * np.exp(-t * 110)
    quiver = np.sin(2 * np.pi * 232 * t + 1.5 * np.sin(2 * np.pi * 31 * t))
    x += .45 * quiver * (.5 + .5 * np.sin(2 * np.pi * 31 * t)) * np.exp(-t * 15) * (t > .02)
    return norm(fade(x), 20000)


def cough():
    """Campfire smoke, right in the face: hack, HACK-hhh."""
    rate, n = 9000, 3920
    t = np.arange(n) / rate
    r = RNG(9)
    x = np.zeros(n)
    for s, amp, dur, f0 in ((0, .75, .12, 190), (.17, 1, .24, 165)):
        u = np.clip(t - s, 0, None)
        on = (t >= s) & (t < s + dur)
        e = on * (np.exp(-u * 13) + 1.2 * np.exp(-u * 130)) * np.clip((s + dur - t) / .04, 0, 1)
        f = f0 * (1.3 - 2.0 * u)
        ph = 2 * np.pi * np.cumsum(np.maximum(f, 50)) / rate
        rasp = sum(np.sin(k * ph) / k ** .6 for k in range(1, 18)) * (.6 + .4 * np.sin(2 * np.pi * 58 * t))
        src = rasp * .5 + r.randn(n) * 1.5 * (.5 + np.exp(-u * 40))
        x += amp * e * resonate(src, [(620, 200, 1), (1350, 300, .8), (2500, 500, .45)], rate)
    return norm(np.tanh(fade(x, .05) / np.abs(x).max() * 2.4), 19000)


def squirt():
    """The last of the sunscreen: a rude, bubbling, ascending raspberry."""
    rate, n = 9000, 3760
    t = np.arange(n) / rate
    r = RNG(14)
    d = n / rate
    wob = np.interp(t, np.linspace(0, d, 24), r.rand(24))
    f = (62 + 60 * (t / d) ** 1.6) * (.75 + .5 * wob)
    ph = np.cumsum(f) / rate
    frac = ph % 1
    flap = np.exp(-frac * 7) * (1 + .3 * r.randn(n))           # each slap of the lips
    src = flap + .25 * np.sin(2 * np.pi * ph) + .06 * r.randn(n)
    env = env_pts(n, (0, 0), (.02, 1), (.32, .7), (.40, .25), (.46, 1), (.80, .8), (.86, .2), (.9, .75), (1, 0))
    x = resonate(src - src.mean(), [(280, 200, 1), (720, 350, .7), (1900, 900, .5)], rate) * env
    return norm(np.tanh(fade(x, .05) / np.abs(x).max() * 1.8), 18000)


# ---------------------------------------------------------------------------
# the sample directory: name -> (samples, loop start or None)

def sample_list():
    return [
        ('SQ50', pulse(.5), 0),
        ('SQ25', pulse(.25), 0),
        ('SQ12', pulse(.125), 0),
        ('TRI', tri(), 0),
        ('LOON', cycle([1, .10, .16, .02, .03], 32, peak=9000), 0),
        ('BRASS', cycle({k: 1 / k ** .7 / (1 + (k / 9) ** 4) for k in range(1, 28)}, 64, seed=17), 0),
        ('FIDDLE', cycle({k: (1 + 1.2 * (k in (3, 4, 5, 9, 10))) / k ** .95 for k in range(1, 26)}, 64, seed=8), 0),
        ('AH', vowel(((800, 200, 1), (1250, 250, .9), (2700, 400, .5))), 0),
        ('EE', vowel(((330, 150, 1), (2300, 350, 1.6), (3100, 400, .9)), tilt=.7), 0),
        ('OO', vowel(((360, 180, 1), (850, 250, .35), (2400, 400, .08)), f0=360), 0),
        ('BASS',) + e_bass(),
        ('WOW',) + wow_bass(),
        ('GUITAR',) + guitar(),
        ('STRUM',) + strum_major(),
        ('STRUMM',) + strum_minor(),
        ('CRUNCH',) + crunch(),
        ('RADIO',) + radio(),
        ('ROBO', vowel(((520, 160, 1), (1500, 260, 1.3), (2500, 300, .9)), f0=220, tilt=.45), 0),
        ('PIANO',) + piano(),
        ('BLOCK',) + block(),
        ('REEDS',) + reeds(),
        ('KICK', kick(), None),
        ('SNARE', snare(), None),
        ('TOM', tom(), None),
        ('CLAP', clap(), None),
        ('HEY', hey(), None),
        ('BARK', bark(), None),
        ('HONK', honk(), None),
        ('CHOMP', chomp(), None),
        ('THWACK', thwack(), None),
        ('THUNK', thunk(), None),
        ('COUGH', cough(), None),
        ('SQUIRT', squirt(), None),
    ]


SAMPLES = sample_list()
SRC = {s[0]: i for i, s in enumerate(SAMPLES)}


def build_samples():
    directory = bytearray()
    body = bytearray()
    base = DIR_ADDR + 4 * len(SAMPLES)
    sizes = {}
    for name, pcm, loop in SAMPLES:
        if loop is not None:
            assert len(pcm) % 16 == 0 and loop % 16 == 0, name
        brr = brr_encode(pcm, loop)
        start = base + len(body)
        directory += struct.pack('<HH', start, start + (loop or 0) // 16 * 9)
        body += brr
        sizes[name] = len(brr)
    blob = directory + body
    assert len(blob) <= BLOB_MAX, 'spc_blob is %d bytes, over %d' % (len(blob), BLOB_MAX)
    assert DIR_ADDR + len(blob) <= 0xE000, 'SPC RAM: the echo buffer starts at $E000'
    out('spc_blob.bin', blob)
    return sizes, len(blob)


def pitch_table():
    """C2 .. B7 for a sample with 128 samples a cycle; an instrument's 'tune'
    halves it for 64 (1) or 32 (2)."""
    data = bytearray()
    for i in range(72):
        f = 440.0 * 2 ** ((36 + i - 69) / 12)
        data += struct.pack('<H', int(round(f * 128 * 4096 / RATE)))
    out('pitch.bin', data)


# ---------------------------------------------------------------------------
# instruments: name -> (sample, samples a cycle, ADSR1, ADSR2, volume, vibrato)
# ADSR1 $80 | decay << 4 | attack, ADSR2 sustain level << 5 | fade rate.
# Fade rate time constants: $0A 2 s, $0C 1.3 s, $0E .77 s, $10 .5 s, $12 .32 s,
# $14 .19 s, $16 .13 s, $18 .08 s.

INST = {
    'drums':   ('KICK',   32, 0xFF, 0xE0, 0x40, 0),
    'sq25':    ('SQ25',   32, 0xFF, 0xE8, 0x34, 0),
    'sq50':    ('SQ50',   32, 0xFF, 0xE8, 0x2C, 0),
    'thin':    ('SQ12',   32, 0xFF, 0xEA, 0x36, 2),   # a radio with no bass
    'robot':   ('SQ25',   32, 0xFF, 0xF2, 0x34, 0),   # robot, clipped
    'blip':    ('SQ12',   32, 0xFF, 0xF4, 0x3E, 0),   # binary
    'bass':    ('BASS',   64, 0xFF, 0xEC, 0x6A, 0),
    'bassp':   ('BASS',   64, 0xFF, 0xF2, 0x6A, 0),   # picked, shorter
    'tribass': ('TRI',    32, 0xFF, 0xE0, 0x3C, 0),
    'wow':     ('WOW',    64, 0xFF, 0xF0, 0x3A, 0),
    'pick':    ('GUITAR', 64, 0xFF, 0xEE, 0x56, 0),   # fingerpicked, ringing
    'pluck':   ('GUITAR', 64, 0xFF, 0xF4, 0x5E, 0),   # muted
    'strum':   ('STRUM', 128, 0xFF, 0xF0, 0x50, 0),
    'strumm':  ('STRUMM', 128, 0xFF, 0xF0, 0x50, 0),
    'chick':   ('STRUM', 128, 0xFF, 0xF7, 0x68, 0),   # a chop
    'chickm':  ('STRUMM', 128, 0xFF, 0xF7, 0x68, 0),
    'crunch':  ('CRUNCH', 128, 0xFF, 0xE9, 0x23, 0),
    'mute':    ('CRUNCH', 128, 0xFF, 0xF6, 0x34, 0),  # palm muted
    'piano':   ('PIANO',  32, 0xFF, 0xEE, 0x4C, 0),
    'honky':   ('PIANO',  32, 0xFF, 0xF3, 0x50, 0),   # short, stompy
    'block':   ('BLOCK', 128, 0xFF, 0xF2, 0x54, 0),   # both hands, stomping
    'harp':    ('REEDS',  32, 0xFB, 0xE4, 0x36, 2),   # harmonica
    'pad':     ('REEDS',  32, 0xF6, 0xE4, 0x20, 0),   # accordion, breathed in
    'fiddle':  ('FIDDLE', 64, 0xFB, 0xE5, 0x42, 3),
    'loon':    ('LOON',   32, 0xF9, 0xE6, 0x34, 3),
    'whistle': ('LOON',   32, 0xFB, 0xE8, 0x38, 2),
    'ah':      ('AH',     64, 0xFB, 0xE4, 0x40, 2),
    'ee':      ('EE',     64, 0xFB, 0xE4, 0x38, 2),
    'oo':      ('OO',     64, 0xF9, 0xE4, 0x3E, 3),
    'tune':    ('AH',     64, 0xFE, 0xE6, 0x3C, 0),   # auto-tuned: no wobble at all
    'tunee':   ('EE',     64, 0xFE, 0xE6, 0x3C, 0),
    'brass':   ('BRASS',  64, 0xFB, 0xE6, 0x36, 1),
    'stab':    ('BRASS',  64, 0xFD, 0xF1, 0x3A, 0),
    # the tune itself: plain chip voices that hold their notes, always on top
    'chip':    ('SQ25',   32, 0xEE, 0xCC, 0x58, 2),
    'chip2':   ('SQ50',   32, 0xEE, 0xCC, 0x4C, 2),
    'high':    ('TRI',    32, 0xED, 0xCA, 0x7F, 3),   # a falsetto
    'robo':    ('ROBO',   64, 0xFF, 0xEE, 0x74, 0),   # talks on one note
    'radio':   ('RADIO', 128, 0xFF, 0xF0, 0x44, 0),   # a guitar on the car radio
    'ring':    ('GUITAR', 64, 0xFF, 0xEB, 0x54, 0),   # an open string left alone
    'lead':    ('BRASS',  64, 0xFD, 0xE4, 0x3C, 3),   # an electric guitar, singing
}
# the same voices turned up, for a tune that stands in front of its band (songs.make front=True)
FRONT = {'chip': 0x70, 'chip2': 0x64, 'fiddle': 0x54, 'loon': 0x3C, 'ring': 0x66, 'lead': 0x50, 'block': 0x48,
         'high': 0x7F, 'robo': 0x7F, 'tune': 0x5C, 'blip': 0x4E, 'ah': 0x54, 'brass': 0x48, 'harp': 0x44}
INST.update({n + '+': INST[n][:4] + (v,) + INST[n][5:] for n, v in FRONT.items()})
# and in front, a long note is held to its end instead of dying away under the band
for _n, _r in (('chip', 0xC6), ('chip2', 0xC6), ('high', 0xE2)):
    INST[_n + '+'] = INST[_n + '+'][:3] + (_r,) + INST[_n + '+'][4:]
INST_ID = {n: i for i, n in enumerate(INST)}
TUNE = {128: 0, 64: 1, 32: 2}
CHORD_INST = {'strum': (0, 7, 12, 16, 19, 24), 'chick': (0, 7, 12, 16, 19, 24),
              'strumm': (0, 7, 12, 15, 19, 24), 'chickm': (0, 7, 12, 15, 19, 24),
              'crunch': (0, 7, 12), 'mute': (0, 7, 12), 'radio': (0, 4, 7, 12), 'block': (0, 4, 7, 12), 'block+': (0, 4, 7, 12)}


BAND = 0.88         # the music against the effects: a chomp or a thwack has to cut through it


def gain(vol, k=1):
    return max(1, round(vol * GAIN * k)) if vol else 0


def instruments():
    data = bytearray()
    for name, (smp, period, ad1, ad2, vol, vib) in INST.items():
        assert 0 < vol < 128, name
        data += bytes((SRC[smp], ad1, ad2, gain(vol, BAND), TUNE[period], vib, 0, 0))
    out('instruments.bin', data)


# drums: token -> (sample or None for noise, playback Hz or noise clock,
# ADSR1, ADSR2, volume). A capital is the louder or bigger one.
DRUMS = {
    'k': ('KICK', 16000, 0xFF, 0xE0, 0x46),
    's': ('SNARE', 16000, 0xFF, 0xE0, 0x3A),
    'h': (None, 0x1F, 0xFF, 0x1C, 0x1C),
    'o': (None, 0x1F, 0xFF, 0x36, 0x1B),       # open hat
    'x': (None, 0x1E, 0xFF, 0x4F, 0x24),       # crash
    't': ('TOM', 13500, 0xFF, 0xE0, 0x46),
    'T': ('TOM', 19500, 0xFF, 0xE0, 0x40),
    'r': ('TOM', 52000, 0xFF, 0xE0, 0x2C),     # rim click
    'c': ('CLAP', 16000, 0xFF, 0xE0, 0x3C),
    'H': ('HEY', 11000, 0xFF, 0xE0, 0x54),     # HEY!
    'b': (None, 0x1B, 0xFB, 0x18, 0x1C),       # brush
    'g': ('SNARE', 17500, 0xFF, 0xF4, 0x18),   # ghost note
    'z': ('KICK', 12500, 0xFF, 0xE0, 0x5A),    # a boot on a wooden floor
    'j': (None, 0x1F, 0xFC, 0x1A, 0x13),       # shaker
    'S': ('SNARE', 14000, 0xFF, 0xE0, 0x4A),   # fat snare
    'y': (None, 0x1F, 0xFF, 0x38, 0x15),       # ride
}
DRUM_CODE = {d: 0x80 + i for i, d in enumerate(DRUMS)}
assert len(DRUMS) <= 32


# ---------------------------------------------------------------------------
# sound effects, in SFX_* order (globals.inc). Each is
#   (sample or 'NOISE', ADSR1, ADSR2, volume, [script lines], options)
# Script line: (frames, pitch, slide per frame, and optionally options):
# pitch is Hz of a tone for looped samples, playback rate in Hz for one-shots,
# clock (0-31, fractions allowed) for noise, None = carry on; the slide is in
# the same units. Line options: 'again' strikes the note again, vol=n.
# Effect options: echo=True, also='name' plays a hidden layer with it.
SFX_NAMES = ('BLIP SELECT BACK JUMP CRASH COIN WHISTLE HORN BARK SPLASH BELL GO READY STEP SIP CHEER TICK GROAN '
             'LOON GOOSE FIREWORK CHOMP THWACK TWANG THUNK COUGH SQUIRT SIZZLE CAN YELP WHOOSH POP ROLL').split()


def L(frames, pitch=None, slide=0, vol=0, again=False):
    return (frames, pitch, slide, vol, again)


def dies(vol, frames=2):
    """A soft end: the volume steps down to nothing (a cut would click)."""
    return [L(frames, None, 0, max(1, vol * k // 16)) for k in (11, 7, 4, 2, 1)]


def wobble(f, depth, cycles, period=8, drift=0):
    """Vibrato as script lines: around f by +/- depth Hz, drifting."""
    q = period // 4
    ls = []
    for c in range(cycles):
        base = f + drift * c
        ls += [L(q, base, depth / q), L(2 * q, None, -depth / q), L(q, None, (depth + drift) / q)]
    return ls


SFX = {
    'BLIP':   ('SQ25', 0xFF, 0xF4, 0x34, [L(3, 1319)]),
    'SELECT': ('GUITAR', 0xFF, 0xF2, 0x60, [L(4, 1047), L(14, 1568, again=True)]),
    'BACK':   ('GUITAR', 0xFF, 0xF4, 0x60, [L(4, 784), L(10, 523, again=True)]),
    'JUMP':   ('SQ50', 0xFF, 0xF0, 0x30, [L(11, 440, 34)]),
    'CRASH':  ('NOISE', 0xFF, 0x54, 0x40, [L(3, 27), L(24, 24, -.35)], dict(also='CRASH2')),
    'COIN':   ('PIANO', 0xFF, 0xF2, 0x54, [L(4, 988), L(18, 1319, again=True)]),
    'WHISTLE': ('SQ12', 0xFC, 0xE4, 0x32, [L(2, 2093, 40)] + wobble(2140, 70, 5, 4) + [L(3, 2100, -90)]),
    'HORN':   ('SQ12', 0xFD, 0xE2, 0x48, [L(6, 622), L(3, None, 0, 1), L(9, 622, vol=0x48)], dict(also='HORN2')),
    'BARK':   ('BARK', 0xFF, 0xE0, 0x48, [L(10, 11000)]),
    'SPLASH': ('NOISE', 0xFF, 0x2D, 0x3C, [L(2, 23), L(5, 28, -.8), L(8, 25, -.3), L(26, 22, .22)], dict(also='SPLASH2')),
    'BELL':   ('LOON', 0xFF, 0xF0, 0x54, [L(34, 2093)], dict(also='BELL2', echo=True)),
    'GO':     ('SQ25', 0xFF, 0xEC, 0x34, [L(20, 1047)], dict(also='GO2')),
    'READY':  ('SQ25', 0xFF, 0xF0, 0x34, [L(10, 523)]),
    'STEP':   ('NOISE', 0xFF, 0x1B, 0x20, [L(3, 24)]),
    'SIP':    ('LOON', 0xFC, 0xEA, 0x3C, [L(3, 420, 38), L(2, None, 0, 1), L(3, 500, 44, 0x3C), L(2, None, 0, 1), L(4, 600, 60, 0x3C)]),
    'CHEER':  ('HEY', 0xFF, 0xE0, 0x54, [L(17, 11600), L(24, 10200, again=True)], dict(also='CHEER2')),
    'TICK':   ('TOM', 0xFF, 0xF8, 0x40, [L(4, 56000)]),
    'GROAN':  ('AH', 0xFA, 0xE4, 0x40, [L(12, 262, -.8), L(8, 262, -3.2), L(28, 236, -3.2)], dict(also='GROAN2')),
    # the wail: a long low note leaping to a high one that hangs, wavers and
    # falls back, then the answer, higher still, dying across the pond
    'LOON':   ('LOON', 0xF9, 0xE4, 0x50,
               [L(18, 587, .6), L(7, None, 29)] + wobble(800, 9, 5, 8, -2) + [L(9, 790, -21), L(14, 600, -1.2)] + dies(0x50)
               + [L(4, None, 0, 1), L(8, 587, 4, 0x46, True), L(6, None, 52)] + wobble(932, 12, 5, 8, -5)
               + [L(12, 905, -24), L(18, 615, -2)] + dies(0x46), dict(echo=True)),
    'GOOSE':  ('HONK', 0xFF, 0xE0, 0x4C, [L(17, 11000)]),
    'FIREWORK': ('NOISE', 0xFF, 0x34, 0x28, [L(3, 18), L(6, 22, .3), L(30, 26, .12)], dict(also='FIREWORK2')),
    'CHOMP':  ('CHOMP', 0xFF, 0xE0, 0x74, [L(8, 16000)]),
    'THWACK': ('THWACK', 0xFF, 0xE0, 0x72, [L(6, 16000)]),
    'TWANG':  ('GUITAR', 0xFF, 0xEF, 0x68, [L(2, 247, -14)] + wobble(208, 14, 7, 4, -2)),
    'THUNK':  ('THUNK', 0xFF, 0xE0, 0x6C, [L(14, 11000)]),
    'COUGH':  ('COUGH', 0xFF, 0xE0, 0x5C, [L(26, 9000)]),
    'SQUIRT': ('SQUIRT', 0xFF, 0xE0, 0x5C, [L(26, 9000)]),
    'SIZZLE': ('NOISE', 0xFC, 0xE8, 0x14, [L(4, 30), L(3, 28), L(6, 31), L(2, 27), L(7, 30), L(3, 28.5), L(9, 31), L(12, 30, vol=0x0C)]),
    'CAN':    ('NOISE', 0xFF, 0x8F, 0x34, [L(2, 26), L(3, None, 0, 1), L(20, 31, vol=0x22, again=True)], dict(also='CAN2')),
    'YELP':   ('AH', 0xFD, 0xE8, 0x48, [L(4, 620, 95), L(5, 1000, 12), L(9, 1060, -58)], dict(also='YELP2')),
    'WHOOSH': ('NOISE', 0xF9, 0x72, 0x30, [L(7, 19, 1.0), L(11, 26, -.75)]),
    'POP':    ('LOON', 0xFF, 0xF4, 0x7C, [L(4, 420, 190), L(2, None, -60)]),
    # a snare roll out of the hush, and the crash it was all for
    'ROLL':   ('NOISE', 0xFF, 0xF8, 0x10, [L(3 if i % 2 else 2, 28 if i % 4 else 27, vol=int(0x0C + 0x38 * (i / 47) ** 1.5), again=True) for i in range(48)]
               + [L(3, 27, vol=0x50, again=True), L(40, 25, -.05, vol=0x44)], dict(also='ROLL2')),
}
assert list(SFX) == SFX_NAMES
# hidden layers (ids after the 33)
SFX.update({
    'CRASH2':  ('TOM', 0xFF, 0xE0, 0x54, [L(6, 11000), L(16, 14500, again=True)]),
    'HORN2':   ('SQ12', 0xFD, 0xE2, 0x44, [L(6, 784), L(3, None, 0, 1), L(9, 784, vol=0x44)]),
    'SPLASH2': ('KICK', 0xFF, 0xE0, 0x54, [L(16, 9500, -120)], dict(also='SPLASH3')),
    'SPLASH3': ('LOON', 0xFC, 0xEE, 0x28, [L(11, 300, 0, 1), L(3, 500, 60, 0x28, True), L(4, None, 0, 1), L(3, 640, 70, 0x24, True),
                                         L(5, None, 0, 1), L(3, 460, 55, 0x20, True)]),
    'BELL2':   ('LOON', 0xFF, 0xF4, 0x34, [L(28, 3520)]),
    'GO2':     ('SQ25', 0xFF, 0xEC, 0x28, [L(20, 1319)]),
    'CHEER2':  ('AH', 0xFA, 0xE6, 0x38, [L(6, 392, 14), L(18, 480, 4), L(16, 550, -8)], dict(also='CHEER3')),
    'CHEER3':  ('OO', 0xFA, 0xE6, 0x44, [L(9, 494, 0, 1), L(12, 494, 26, 0x44, True), L(20, 800, -6)]),
    'GROAN2':  ('OO', 0xFA, 0xE4, 0x40, [L(12, 196, -.6), L(8, 196, -2.4), L(28, 177, -2.4)]),
    'FIREWORK2': ('KICK', 0xFF, 0xE0, 0x48, [L(18, 8500, -60)]),
    'CAN2':    ('THWACK', 0xFF, 0xF4, 0x50, [L(5, 30000)]),
    'ROLL2':  ('KICK', 0xFF, 0xE0, 0x10, [L(5, 7000, vol=int(0x08 + 0x30 * (i / 23) ** 1.6), again=True) for i in range(24)] + [L(18, 8500, -60, vol=0x58, again=True)]),
    'YELP2':   ('EE', 0xFD, 0xE8, 0x2C, [L(4, 624, 95), L(5, 1006, 12), L(9, 1066, -58)]),
})
SFX_ID = {n: i for i, n in enumerate(SFX)}


def sfx_tables():
    """The effect rows and scripts, the drum rows, and each song's master
    volume, as assembly for audio.s."""
    period = {s[0]: len(s[1]) - (s[2] or 0) for s in SAMPLES if s[2] is not None}
    period.update(BASS=64, WOW=64, GUITAR=64, STRUM=128, STRUMM=128, CRUNCH=128, RADIO=128, BLOCK=128, PIANO=32, REEDS=32)
    rows, scripts = [], []
    frames = {}
    for name, fx in SFX.items():
        smp, ad1, ad2, vol, lines = fx[:5]
        opt = fx[5] if len(fx) > 5 else {}
        flags = (0x80 if smp == 'NOISE' else 0) | (0x40 if opt.get('echo') else 0)
        also = SFX_ID[opt['also']] if 'also' in opt else 0
        rows.append('    .byte %3d, $%02X, $%02X, $%02X, $%02X, %d\n    .word fxs_%s - sfx_scripts   ; %d %s' % (
            0 if smp == 'NOISE' else SRC[smp], ad1, ad2, gain(vol), flags, also, name, SFX_ID[name], name.lower()))
        scripts.append('fxs_%s:' % name)

        def unit(v):
            if smp == 'NOISE':
                return v * 256
            if smp in period:
                return v * period[smp] * 4096 / RATE
            return v * 4096 / RATE
        total = 0
        cur = 0
        for fr, pitch, slide, vol_, again in lines:
            assert 0 < fr < 128
            p = 0 if pitch is None else max(1, int(round(unit(pitch))))
            sl = int(round(unit(slide)))
            cur = p or cur
            cur += sl * (fr - 1)
            assert 0 < cur <= (0x1FFF if smp == 'NOISE' else 0x3FFF), (name, hex(cur))
            cur += sl
            scripts.append('    .byte $%02X, $%02X\n    .word %d, %d & $FFFF' % (fr | (0x80 if again else 0), gain(vol_), p, sl))
            total += fr
        scripts.append('    .byte 0, 0\n    .word 0, 0')
        frames[name] = total
    t = ['; generated by tools/audio.py: do not edit', '.segment "AUDIO"', 'sfx_table:'] + rows
    t += ['.assert * - sfx_table = %d * 8, error, "sfx_table rows are 8 bytes"' % len(SFX),
          '.assert NUM_SFX = %d, error, "tools/audio.py SFX_NAMES out of step with globals.inc"' % len(SFX_NAMES)]
    t += ['.assert SFX_%s = %d, error, "SFX_%s"' % (n, i, n) for i, n in enumerate(SFX_NAMES)]
    t += ['sfx_scripts:'] + scripts + ['drum_tab:']
    for d, (smp, hz, ad1, ad2, vol) in DRUMS.items():
        if smp is None:
            t.append('    .byte $FF, $%02X, 0, 0, $%02X, $%02X, $%02X, 0   ; %s' % (hz, ad1, ad2, gain(vol, BAND), d))
        else:
            t.append('    .byte %d, 0\n    .word %d\n    .byte $%02X, $%02X, $%02X, 0   ; %s' % (
                SRC[smp], round(hz * 4096 / RATE), ad1, ad2, gain(vol, BAND), d))
    return t, frames


# ---------------------------------------------------------------------------
# songs: text -> patterns

NOTE = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
NAMES = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']
NOTE_RE = re.compile(r'^(~?)([A-G])([#b]?)(\d)$')


def midi(tok):
    m = NOTE_RE.match(tok)
    assert m, tok
    return 12 * (int(m.group(4)) + 1) + NOTE[m.group(2)] + {'#': 1, 'b': -1, '': 0}[m.group(3)]


def nname(m):
    return NAMES[m % 12] + str(m // 12 - 1)


def tokens(text):
    """Channel text -> [(token, steps)], settings with 0 steps."""
    out_ = []
    for t in text.replace('|', ' ').split():
        n = 1
        if ':' in t:
            t, n = t.split(':')
            n = int(n)
        if t[0] in '@%^*' or re.match(r'^v\d$', t):
            n = 0
        out_.append((t, n))
    return out_


def length(text):
    return sum(n for _, n in tokens(text))


class Channel:
    """One channel parsed: per step, the settings before it, what it does,
    and the state in force (instrument, volume, ...), for the compiler and
    for the checks in songs.py."""

    def __init__(self, text, inst):
        self.steps = []             # (settings bytes, code byte)
        self.state = []             # state before each step's settings
        self.notes = []             # (step, length, midi, instrument, volume, legato)
        self.drums = []             # (step, letter, volume)
        self.first = inst
        st = dict(inst=inst, vol=15, glide=0, vib=INST[inst][5], tempo=0)
        pend = bytearray()
        before = dict(st)
        for t, n in tokens(text):
            c = t[0]
            if n == 0:
                if c == '@':
                    st['inst'] = t[1:]
                    st['vib'] = INST[t[1:]][5]
                    pend += bytes((0x59, INST_ID[t[1:]]))
                elif c == '%':
                    st['vol'] = int(t[1:])
                    pend.append(0xF0 + st['vol'])
                elif c == '^':
                    st['glide'] = int(t[1:])
                    pend.append(0x60 + st['glide'])
                elif c == 'v':
                    st['vib'] = int(t[1:])
                    pend.append(0x68 + st['vib'])
                elif c == '*':
                    st['tempo'] = int(t[1:])
                    pend.append(0xE8 + st['tempo'])
                continue
            at = len(self.steps)
            if t == '.':
                code = 0
            elif t == '-':
                code = 1
                self.end_note(at)
            elif t in DRUM_CODE:
                code = DRUM_CODE[t]
                self.end_note(at)
                self.drums.append((at, t, st['vol']))
            else:
                m = midi(t)
                idx = m - 36
                assert 0 <= idx < 72, t
                per = INST[st['inst']][1]
                assert 440 * 2 ** ((m - 69) / 12) * per * 4096 / RATE < 0x3FFF, 'too high: %s %s' % (t, st['inst'])
                code = (0xA0 if t[0] == '~' else 2) + idx
                self.end_note(at)
                self.notes.append([at, None, m, st['inst'], st['vol'], t[0] == '~'])
            self.steps.append((bytes(pend), code))
            self.state.append(before)
            pend = bytearray()
            before = dict(st)
            for _ in range(n - 1):
                self.steps.append((b'', 0))
                self.state.append(before)
        assert not pend, 'settings after the last note'
        self.last = st                          # state at the end
        self.end_note(len(self.steps))

    def end_note(self, at):
        if self.notes and self.notes[-1][1] is None:
            self.notes[-1][1] = at - self.notes[-1][0]


def state_bytes(st, end, tempo):
    """Settings that take state end back to state st."""
    b = bytearray()
    if st['vol'] != end['vol']:
        b.append(0xF0 + st['vol'])
    if st['inst'] != end['inst']:
        b += bytes((0x59, INST_ID[st['inst']]))
    if st['glide'] != end['glide']:
        b.append(0x60 + st['glide'])
    if st['vib'] != end['vib'] or st['inst'] != end['inst']:
        b.append(0x68 + st['vib'])
    if tempo and st['tempo'] != end['tempo']:
        b.append(0xE8 + st['tempo'])
    return bytes(b)


class Song:
    """tempos: list of (frames per even 16th, per odd 16th), token *n picks
    one (*0 to start); insts: 4 starting instruments; chans: 4 channel texts;
    loop: the bar it goes back to (None: a jingle, fades out after its last
    step); mvol: master volume; swell: the level it climbs from at the start;
    echo: (volume, feedback, voice mask)."""

    def __init__(self, name, tempos, insts, chans, loop=0, bar=16, mvol=0x70, swell=0, echo=(0x24, 0x38, 3)):
        self.name = name
        self.tempos = tempos
        self.bar = bar
        self.loop = loop
        self.mvol = mvol
        self.swell = swell
        self.echo = echo
        self.ch = [Channel(c, i) for c, i in zip(chans, insts)]
        lens = [len(c.steps) for c in self.ch]
        assert len(set(lens)) == 1 and lens[0] % bar == 0, (name, lens)
        self.bars = lens[0] // bar
        assert bar % 2 == 0 and len(tempos) <= 8
        assert loop is None or loop < self.bars

    def frames(self):
        """Frame each step starts on, plus the end."""
        at, t, out_ = 0, 0, []
        for i in range(self.bars * self.bar):
            for c in self.ch:
                for b in c.steps[i][0]:
                    pass
            for c in self.ch:
                t = self._tempo_at(c, i, t)
            out_.append(at)
            at += self.tempos[t][i % self.bar % 2]
        return out_ + [at]

    @staticmethod
    def _tempo_at(c, i, t):
        s = c.steps[i][0]
        k = 0
        while k < len(s):
            if s[k] == 0x59:
                k += 2
                continue
            if 0xE8 <= s[k] < 0xF0:
                t = s[k] - 0xE8
            k += 1
        return t

    def pattern(self, c, bar):
        """One bar of one channel as bytes."""
        o = bytearray()
        i = bar * self.bar
        end = i + self.bar
        if bar == self.loop:            # coming round: put back whatever the end left different
            o += state_bytes(c.state[i], c.last, c is self.ch[3])
        while i < end:
            pre, code = c.steps[i]
            o += pre
            if code == 0:
                n = 1
                while i + n < end and c.steps[i + n] == (b'', 0) and n < 16:
                    n += 1
                o.append(0 if n == 1 else 0x48 + n)
                i += n
            else:
                o.append(code)
                i += 1
        return bytes(o)


def pack(songs_):
    data = bytearray()
    table = bytearray()
    pool = {}
    fix = []
    for s in songs_:
        table += struct.pack('<H', len(data))
        t = b''.join(bytes(p) for p in s.tempos) + bytes(2) * (8 - len(s.tempos))
        data += struct.pack('<HH', s.bars, 0xFFFF if s.loop is None else s.loop)
        data += bytes((s.bar,) + tuple(s.echo)) + bytes(INST_ID[c.first] for c in s.ch) + t
        for b in range(s.bars):
            for c in s.ch:
                fix.append((len(data), s.pattern(c, b)))
                data += b'\0\0'
    for at, p in fix:
        if p not in pool:
            pool[p] = len(data)
            data += p
        data[at:at + 2] = struct.pack('<H', pool[p])
    assert len(data) <= 0x8000, 'music is %d bytes, over its bank' % len(data)
    return data, table


def build():
    import songs as tracks
    sizes, blob = build_samples()
    pitch_table()
    instruments()
    S = tracks.all_songs()
    data, table = pack(S)
    out('music.bin', data)
    out('songs.bin', table)
    t, _ = sfx_tables()
    t += ['song_mvol:'] + ['    .byte $%02X   ; %d %s' % (s.mvol, i, s.name) for i, s in enumerate(S)]
    t += ['song_swell:'] + ['    .byte $%02X' % s.swell for s in S]
    t += ['.assert %d = SONG_JINGLE_RECORD + 1, error, "songs.py out of step with globals.inc"' % len(S), '']
    out('audio_tables.inc', '\n'.join(t).encode())
    return 'spc blob %d, music %d bytes' % (blob, len(data))


if __name__ == '__main__':
    print(build())
    for n, k in build_samples()[0].items():
        print('  %-8s %5d' % (n, k))
