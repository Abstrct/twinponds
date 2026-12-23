"""The Twin Ponds soundtrack: twelve loops and three jingles. Each is an
original tune written in the spirit of a favourite from the cabin stereo: the
tempo, the groove and the sort of chords are the wink, the melodies are ours.
You should almost recognise them.

Four channels: lead (leans left), harmony (right), bass, drums; 16 steps to
the bar (12 where the song shuffles). Chords are written once per section and
the helpers below turn them into strums, picking and bass lines, so the
checks (python3 tools/songs.py) know what every melody note is sitting on."""
import re
from audio import Song, midi, nname, tokens, length, CHORD_INST, NOTE, FPS_NOMINAL as FPS

# ---------------------------------------------------------------------------
# chords

QUAL = {'': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'm7': (0, 3, 7, 10), 'maj7': (0, 4, 7, 11),
        '6': (0, 4, 7, 9), 'm6': (0, 3, 7, 9), 'add9': (0, 4, 7, 14), 'sus': (0, 5, 7), '5': (0, 7), '9': (0, 4, 7, 10, 14),
        'm9': (0, 3, 7, 10, 14), '7sus': (0, 5, 7, 10), 'dim': (0, 3, 6)}
CHORD = re.compile(r'^([A-G][#b]?)(maj7|m7|m9|m6|m|7sus|sus|add9|dim|7|6|9|5)?(?:/([A-G][#b]?))?$')


def pc(name):
    return (NOTE[name[0]] + {'#': 1, 'b': -1}.get(name[1:], 0)) % 12


def chord(name):
    """-> (root pitch class, intervals, bass pitch class)"""
    m = CHORD.match(name)
    assert m, name
    r = pc(m.group(1))
    return r, QUAL[m.group(2) or ''], pc(m.group(3)) if m.group(3) else r


def bars_of(chords):
    """'G D+A Em' -> one list of chords per bar."""
    return [b.split('+') for b in chords.split()]


def place(p, lo):
    """The lowest note of pitch class p at or above lo (a note name)."""
    m = midi(lo)
    return m + (p - m) % 12


def each(chords, tmpl, bar=16):
    """Walk a bar template (or a list of them, taken in turn) over the bars of
    a chord list: yields (token, length text, chord, next chord)."""
    bars = bars_of(chords)
    flat = [c for b in bars for c in b]
    tm = [tmpl] if isinstance(tmpl, str) else tmpl
    k = 0
    for i, b in enumerate(bars):
        at = 0
        text = tm[i % len(tm)]
        assert length(text) == bar, (length(text), text)
        for t, n in tokens(text):
            h = min(at * len(b) // bar, len(b) - 1)
            nxt = flat[(k + h + 1) % len(flat)]
            yield t, n, b[h], nxt
            at += n
        k += len(b)


def tok(t, n):
    return t if n <= 1 else '%s:%d' % (t, n)


def pick(chords, tmpl, lo='E2', bar=16):
    """Fingerpicking: 1 root, 2 third, 3 fifth, 4 octave, 5 tenth, 6 twelfth,
    7 the seventh (or the octave), 9 the ninth; a trailing + is an octave up."""
    o = []
    for t, n, c, _ in each(chords, tmpl, bar):
        if t[0] in '1234567' or t[0] == '9':
            r, q, b = chord(c)
            root = place(r, lo)
            iv = {'1': 0, '2': q[1] if len(q) > 1 else 7, '3': 7 if 7 in q else q[2], '4': 12,
                  '5': 12 + (q[1] if len(q) > 2 else 7), '6': 19, '7': q[3] if len(q) > 3 and q[3] < 12 else 12, '9': 14}[t[0]]
            m = root + iv + 12 * t.count('+')
            if t[0] == '1' and b != r:
                m = place(b, lo) + 12 * t.count('+')
            t = nname(m)
        o.append(tok(t, n) if n else t)
    return ' '.join(o)


def strum(chords, tmpl, lo='E2', kind='strum', bar=16):
    """Whole-chord strums: D down, u up (softer), c a chop, others literal."""
    o = []
    cur = None
    for t, n, c, _ in each(chords, tmpl, bar):
        if t in ('D', 'u', 'c', 'd'):
            r, q, _b = chord(c)
            minor = 'm' if q[1] == 3 else ''
            want = ('chick' if t == 'c' else kind) + (minor if kind not in ('crunch', 'mute') else '')
            vol = {'D': 15, 'd': 12, 'u': 9, 'c': 14}[t]
            if cur is None or cur[0] != want:
                o.append('@' + want)
            if cur is None or cur[1] != vol:
                o.append('%%%d' % vol)
            cur = (want, vol)
            t = nname(place(r, lo))
        o.append(tok(t, n) if n else t)
    return ' '.join(o)


def bass(chords, tmpl, lo='E2', bar=16):
    """Bass lines: R root (or the slash note), 2 3 4 5 6 7 8 above it, a
    trailing _ an octave down; < and > step into the next chord's root from a
    semitone below / above, w a tone below; anything else is literal."""
    o = []
    for t, n, c, nx in each(chords, tmpl, bar):
        s = t.lstrip('~')
        sl = t[:len(t) - len(s)]
        if s[0] in 'R2345678' and s[1:] in ('', '_', '+'):
            r, q, b = chord(c)
            root = place(b, lo)
            third = q[1] if len(q) > 1 and q[1] < 5 else 4
            iv = {'R': 0, '2': 2, '3': third, '4': 5, '5': 7, '6': 9, '7': 10 if 11 not in q else 11, '8': 12}[s[0]]
            if b != r and s[0] in '3567':            # over an inversion, stay on chord tones
                iv = {'3': 3, '5': 3 if (r - b) % 12 not in (5, 9) else 5, '6': 8, '7': 12}[s[0]]
                if (b + iv) % 12 not in [(r + i) % 12 for i in q]:
                    iv = min(((r + i - b) % 12 for i in q if (r + i - b) % 12), key=lambda v: abs(v - 7))
            m = root + iv + 12 * (s.count('+') - s.count('_'))
            t = sl + nname(m if m >= 36 else m + 12)
        elif s in ('<', '>', 'w'):
            m = place(chord(nx)[2], lo)
            if s == 'w':                             # a tone, unless that rubs on this chord
                r, q, _ = chord(c)
                here = [(r + i) % 12 for i in q]
                rub = lambda v: v % 12 not in here and ((v + 1) % 12 in here or (v - 1) % 12 in here)
                m -= 2 if not rub(m - 2) or rub(m - 1) else 1
            else:
                m += {'<': -1, '>': 1}[s]
            t = sl + nname(m if m >= 36 else m + 12)
        o.append(tok(t, n) if n else t)
    return ' '.join(o)


def below(lead, chords, key, inst, vol, bar=16):
    """A second singer under a melody: the nearest chord tone a third to a
    sixth down on notes that matter, thirds in the key (a major scale's name)
    on the quick ones."""
    bars = bars_of(chords)
    scale = {(pc(key) + v) % 12 for v in (0, 2, 4, 5, 7, 9, 11)}
    o = ['@' + inst, '%%%d' % vol]
    at = 0
    for t, n in tokens(lead.replace('|', ' ')):
        if n == 0:
            if t[0] == '^':
                o.append(t)
            continue
        m = re.match(r'^(~?)([A-G][#b]?\d)$', t)
        if m:
            b = bars[at // bar]
            r, q, _ = chord(b[at % bar * len(b) // bar])
            tones = {(r + v) % 12 for v in q}
            top = midi(m.group(2))
            down = [d for d in (4, 3, 5, 7, 8, 9) if (top - d) % 12 in tones]
            third = [d for d in (3, 4) if (top - d) % 12 in scale]
            d = down[0] if down and (n > 1 or top % 12 in tones) else (third or down)[0]
            t = m.group(1) + nname(top - d)
        o.append(tok(t, n))
        at += n
    return ' '.join(o)


def rep(text, n):
    return ' '.join([text] * n)


class Sec:
    def __init__(self, name, chords, lead, harm, bass_, drums, bar=16):
        self.name = name
        self.bars = bars_of(chords)
        self.ch = (lead, harm, bass_, drums)
        want = len(self.bars) * bar
        lens = [length(c) for c in self.ch]
        for part, c in zip(('lead', 'harm', 'bass', 'drums'), self.ch):
            if '|' in c:                        # bar lines, if drawn, must fall on bars
                for i, b in enumerate(x for x in c.split('|')):
                    assert length(b) % bar == 0, '%s %s bar %d: %d steps: %s' % (name, part, i + 1, length(b), b)
        assert lens == [want] * 4, '%s: %s, want %d' % (name, lens, want)


ALL_SECS = {}


def make(name, tempos, insts, secs, loop=0, bar=16, **kw):
    """loop: the index of the section it goes back to."""
    s = Song(name, tempos, insts, [' '.join(x.ch[i] for x in secs) for i in range(4)],
             loop=None if loop is None else sum(len(x.bars) for x in secs[:loop]), bar=bar, **kw)
    s.chords = [b for x in secs for b in x.bars]
    s.marks = [x.name for x in secs for _ in x.bars]
    return s


# ---------------------------------------------------------------------------
# 0 title - "Wheat Kin" (after The Tragically Hip, "Wheat Kings")
# D major, dusk, 86 BPM. One picked guitar, a loon across the water, then a
# tune that starts as a murmur and ends standing up.

def wheat_kin():
    pk = '%13 1 . 5 4 3 . 6 4 1 . 5 4 3 5 6 4'
    pk2 = '1 . 5 4 3 . 6 4 1 . 5 4 3 6 5 4'
    pick_ = lambda c: pick(c, [pk, pk2], 'E2')
    ci = 'D D D G'
    intro = Sec('intro', ci,
                '.:16 | .:16 | %11 -:4 ^4 A4:4 ~F#5:8 | ~D5:10 -:6',
                pick_(ci),
                '.:48 G2:16',
                '.:64')
    cv = 'D D/F#+G D A Bm G D+A D'
    va = ('%13 -:4 A4:2 B4:2 D5:6 C#5:2 | A4:6 D5:2 B4:4 G4:4 | A4:10 F#4:2 G4:2 A4:2 | E4:12 -:4 |'
          ' -:4 B4:2 C#5:2 D5:6 F#5:2 | E5:4 D5:4 B4:8 | A4:4 D5:4 C#5:4 E5:4 | D5:12 -:4')
    verse = Sec('verse', cv, '@whistle ' + va, pick_(cv),
                bass(cv, ['R:12 5:4', 'R:8 R:8', 'R:8 5:4 <:4', 'R:12 >:4', 'R:12 >:4', 'R:12 5_:4', 'R:8 R:8', 'R:10 5:6'], 'D2'),
                '%8 ' + rep('k . . j b . . j . . k j b . . j', 3) + ' k . . j b . . j . . k j b . j j ' +
                rep('k . . j b . . j . . k j b . . j', 3) + ' k . . j b . . j %7 T . T . %8 t . %9 t .')
    cc = 'G D A Bm G D/F# G+A D'
    ch = ('%15 B4:4 D5:4 G5:6 F#5:2 | F#5:4 E5:2 D5:2 A4:8 | C#5:4 E5:4 A5:6 E5:2 | F#5:8 D5:4 F#5:4 |'
          ' G5:6 F#5:2 E5:2 D5:6 | F#5:6 E5:2 D5:4 A4:4 | B4:4 D5:4 E5:4 C#5:4 | D5:14 -:2')
    beat = 'k . h . s . h . k . h k s . h .'
    chorus = Sec('chorus', cc, '@fiddle ' + ch, pick(cc, '%12 1 5 3 4 6 5 4 3 1 5 3 4 6 5 6 4', 'E2'),
                 bass(cc, ['R:6 R:2 5:4 >:4', 'R:6 R:2 5:4 <:4', 'R:6 R:2 5_:4 w:4', 'R:6 R:2 5:4 >:4',
                           'R:6 R:2 5:4 <:4', 'R:6 R:2 R:4 <:4', 'R:6 R:2 R:6 R:2', 'R:8 5:4 5_:4'], 'D2'),
                 '%11 x . h . s . h . k . h k s . h . ' + rep(beat, 6) + ' k . h . s . h . %10 k . T . t . t .')
    cm = 'Bm G D A'
    mid = Sec('loons', cm,
              '@loon %12 F#4:4 ^4 ~D5:8 ~B4:4 | -:8 %7 F#4:2 ~D5:4 ~B4:2 | %12 A4:4 ~F#5:8 ~D5:4 | -:8 %7 A4:2 ~E5:4 ~C#5:2',
              pick_(cm), bass(cm, ['R:16'], 'D2'),
              '%8 k . . j . . . j . . . j . . . j ' + rep('. . . j . . . j . . . j . . . j', 2) + ' . . . j . . . j k . k . %9 T . t .')
    cw = 'D D/F#+G D A Bm G D+A D+G'
    v2 = ('%15 -:4 A4:2 B4:2 D5:4 F#5:4 | A5:6 F#5:2 D5:4 B4:4 | A4:8 -:2 D5:2 E5:2 F#5:2 | E5:12 -:4 |'
          ' F#5:6 D5:2 B4:4 D5:4 | G5:4 F#5:2 E5:2 D5:6 B4:2 | A4:4 F#5:4 E5:4 C#5:4 | D5:10 -:6')
    verse2 = Sec('verse2', cw, '@harp ' + v2, pick(cw, '%12 1 5 3 4 6 5 4 3 1 5 3 4 6 5 6 4', 'E2'),
                 bass(cw, ['R:6 R:2 5:4 <:4', 'R:8 R:4 <:4', 'R:6 R:2 5:4 <:4', 'R:6 R:2 5_:4 w:4', 'R:6 R:2 5:4 >:4',
                           'R:6 R:2 5:4 <:4', 'R:8 R:8', 'R:8 R:8'], 'D2'),
                 '%11 x . h . s . h . k . h k s . h . ' + rep(beat, 6) + ' k . . . . . . . %9 b . . . . . . .')
    return make('Wheat Kin', [(11, 10)], ['loon', 'pick', 'bass', 'drums'], [intro, verse, chorus, mid, verse2],
                loop=0, echo=(0x30, 0x48, 3), mvol=0x7F)


# ---------------------------------------------------------------------------
# 1 menu - "Wagon Heel" (after "Wagon Wheel")
# G major at 150: stomp, boom-chick and a fiddle that has had two beers.

def wagon_heel():
    chick = '- . . . c . . . . . . . c . u .'
    chop = lambda c: strum(c, chick, 'E2')
    boom = ['R:6 R:2 5_:4 5_:2 6_:2', 'R:6 R:2 5_:4 w:4']
    train = '%15 z . g . %11 S . g . %15 z . g g %11 S . g .'
    fill = '%15 z . g . %11 S . g . %15 S . S S T T t t'
    ci = 'G D C G'
    intro = Sec('intro', ci,
                '-:16 | -:16 | -:16 | -:8 @fiddle D5:2 E5:2 F#5:2 A5:2',
                strum(ci, ['D . . . c . . . D . . . c . u .'], 'E2'),
                '.:32 ' + bass('C G', boom),
                '%12 z . . . . . . . z . . . . . . . z . . . c . . . z . . . c . . . ' + train + ' ' + fill)
    ca = 'G D Em C G D C D'
    fid = ('G5:4 B5:4 A5:2 G5:2 D5:2 E5:2 | F#5:4 A5:2 F#5:2 D5:4 F#5:2 A5:2 | G5:2 F#5:2 E5:4 B4:4 E5:2 G5:2 | E5:6 D5:2 C5:4 D5:2 E5:2 |'
           ' G5:4 B5:4 D6:4 B5:2 G5:2 | A5:4 B5:2 A5:2 F#5:4 D5:4 | E5:2 G5:2 E5:2 D5:2 C5:4 E5:4 | D5:4 F#5:4 A5:4 -:4')
    tune = Sec('tune', ca, fid, chop(ca), bass(ca, boom), '%13 x . g . %11 S . g . %15 z . g g %11 S . g . ' + rep(train, 6) + ' ' + fill)
    cv = 'G D Em C G D C C'
    ve = ('-:4 B4:4 D5:4 B4:4 | A4:6 B4:2 A4:4 F#4:4 | G4:4 B4:4 E5:6 D5:2 | E5:4 D5:2 C5:2 G4:4 -:4 |'
          ' -:4 B4:4 D5:4 G5:4 | F#5:6 E5:2 D5:4 A4:4 | C5:4 E5:4 G5:4 E5:4 | C5:8 -:4 D5:2 E5:2')
    verse = Sec('verse', cv, '@harp ' + ve, strum(cv, '- . . . c . . . - . u . c . u .', 'E2'), bass(cv, boom),
                rep('%15 z . j . %11 g . j . %15 z . j . %11 g . j g', 7) + ' %15 z . j . %11 g . j . %12 s . s . s s s s')
    cc = 'G D Em C G D C G'
    co = ('G5:6 G5:2 A5:4 B5:4 | A5:10 F#5:2 A5:4 | G5:6 G5:2 F#5:4 E5:4 | G5:8 E5:4 D5:4 |'
          ' B4:2 D5:2 G5:4 G5:4 A5:2 B5:2 | A5:6 F#5:2 D5:8 | E5:4 G5:4 E5:4 C5:4 | D5:4 B4:4 G4:4 -:4')
    clapb = '%15 z . g . c . g . z . z g c . g .'
    chorus = Sec('chorus', cc, '@fiddle ' + co, strum(cc, 'D . . . c . u . D . . . c . u u', 'E2'), bass(cc, ['R:4 8:2 R:2 5:4 5:2 6:2', 'R:4 8:2 R:2 5:4 w:4'], 'E2'),
                 '%14 x . g . c . g . z . z g c . g . ' + rep(clapb, 2) + ' %15 z . g . c . g . z . H . . . c c ' + rep(clapb, 3) + ' z . g . c . g . z . H:4 c c')
    cb = 'G C G D'
    brk = Sec('hoedown', cb,
              'D5 E5 G5 A5 B5 A5 G5 E5 D5 E5 D5 B4 G4:4 | -:16 | B5 A5 G5 A5 B5 D6 B5 A5 G5 A5 G5 E5 D5:4 | -:16',
              '-:16 | @harp E5:2 E5 D5 E5:2 G5:2 E5 D5 C5 D5 E5:4 | -:16 | A5:2 A5 G5 A5:2 F#5:2 A5 F#5 E5 F#5 D5:4',
              bass(cb, ['R:4 5_:4 R:4 5_:4'], 'E2'),
              rep('%15 z . . . c . . . z . . . c . c .', 3) + ' z . . . c . . . %11 s s s s %13 T T t t')
    c2 = co.replace('B4:2 D5:2 G5:4 G5:4 A5:2 B5:2', 'B5:4 D6:4 B5:4 G5:2 A5:2').replace('D5:4 B4:4 G4:4 -:4', 'G5:8 -:8')
    out_ = Sec('chorus2', cc, '@fiddle ' + c2, below(c2, cc, 'G', 'harp', 14), bass(cc, ['R:4 8:2 R:2 5:4 5:2 6:2', 'R:4 8:2 R:2 5:4 w:4'], 'E2'),
               '%14 x . g . c . g . z . z g c . g . ' + rep(clapb, 6) + ' z . . . c . . . z . H . . . . .')
    return make('Wagon Heel', [(6, 6)], ['fiddle', 'strum', 'bass', 'drums'], [intro, tune, verse, chorus, brk, out_], loop=1, mvol=0x7F,
                echo=(0x1C, 0x28, 3))


# ---------------------------------------------------------------------------
# 2 badminton - "El Birdio" (after Weezer, "El Scorcho")
# A major. A slouching verse with holes in it for shouting, a chorus for
# the whole lawn, and then somebody steps on the gas.

def el_birdio():
    riff = ['@crunch D:3 - @mute d:2 d:2 @crunch D:2 -:2 @pluck 5 4 3 4', '@crunch D:3 - @mute d:2 d:2 @crunch D:2 -:2 @pluck 6 5 4 5']

    def slouch(c):
        o = []
        for t, n, ch, _ in each(c, riff):
            r, q, _b = chord(ch)
            if t in 'Dd':
                t = nname(place(r, 'E2'))
            elif t in '3456':
                t = nname(place(r, 'E2') + 12 + {'3': 7, '4': 12, '5': 12 + q[1], '6': 19}[t] - 12)
            o.append(tok(t, n) if n else t)
        return ' '.join(o)
    lurch = '*0 k . . h S . . k . k . h S . h .'
    ci = 'A D'
    intro = Sec('intro', ci, '-:32', slouch(ci), '.:16 ' + bass('D', 'R:3 -:1 R:2 R:2 R:2 -:2 5_ 6_ <:2'),
                '*0 r . r . r . r . r . r . %12 s s t t | %15 x . . h S . . k . k . . s s S .')
    cv = 'A D A E'
    lines = ('C#5:2 C#5:2 C#5 D5 C#5:2 A4:2 -:6 | -:4 F#4:2 A4:2 B4:2 A4:2 F#4:2 -:2 |'
             ' C#5:2 C#5:2 E5:2 C#5:2 ^3 ~A4:4 -:4 | B4:2 B4:2 B4 C#5 B4:2 ~G#4:4 E4:2 -:2')
    lines2 = ('E5:2 E5:2 E5 F#5 E5:2 C#5:2 -:6 | -:2 D5:2 F#5:2 D5:2 B4:2 A4:2 F#4:2 -:2 |'
              ' C#5 C#5 C#5 C#5 E5:2 F#5:2 ~E5:2 C#5:2 A4:2 -:2 | G#4:2 B4:2 E5:2 F#5:2 G#5:6 -:2')
    vb = ['R:3 -:1 R:2 R:2 R:2 -:2 5_ 6_ <:2']
    v1 = Sec('verse', cv, '@sq25 ' + lines, slouch(cv), bass(cv, vb), 'x . . h S . . k . k . h S . h . ' + lurch + ' ' + lurch + ' k . . h S . . H . . . . %13 s s T t')
    cc = 'A E F#m D A E D D+E'
    big = ('E5:4 C#5:2 E5:2 A5:6 G#5:2 | G#5:4 F#5:2 E5:2 B4:6 -:2 | C#5:4 C#5:2 D5:2 C#5:4 A4:4 | F#5:6 E5:2 D5:4 -:4 |'
           ' E5:4 C#5:2 E5:2 A5:4 B5:4 | G#5:6 E5:2 B4:4 E5:4 | F#5:4 A5:4 F#5:4 E5:2 D5:2 | A4:4 D5:4 E5:4 -:4')
    pw = strum(cc, 'D:4 D:2 D:4 D:2 D:4', 'E2', 'crunch')
    drive = '%15 k . h . S . h k k . h . S . h .'
    chorus = Sec('chorus', cc, '@lead ' + big, pw, bass(cc, 'R . R . R . R . R . R . R . < .'),
                 '*1 x . h . S . h k k . h . S . h . ' + rep(drive, 2) + ' k . h . S . h . H . . . S S T t ' + rep(drive, 3) + ' k . h . S . h . S . S . T T t t')
    v2 = Sec('verse2', cv, '@sq25 ' + lines2, slouch(cv), bass(cv, vb),
             '*0 x . . h S . . k . k . h S . h . ' + lurch + ' ' + lurch + ' *2 k . . . S . S . S S S S S S S S')
    cd = 'F#m D A E F#m D A E'
    fast = ('A5:2 A5:2 G#5:2 F#5:2 C#5:4 F#5:4 | F#5:2 F#5:2 E5:2 D5:2 A4:4 D5:4 | E5:2 E5:2 C#5:2 E5:2 A5:4 E5:4 | G#5:4 F#5:4 E5:8 |'
            ' A5:2 A5:2 G#5:2 F#5:2 C#5:4 F#5:4 | F#5:2 F#5:2 E5:2 D5:2 A4:4 D5:4 | E5:2 E5:2 C#5:2 E5:2 A5:4 C#6:4 | B5:4 A5:4 G#5:4 E5:4')
    punk = 'k . S . k k S . k . S . k k S .'
    gas = Sec('gas', cd, '@lead ' + fast, strum(cd, 'D . D . D . D . D . D . D . D .', 'E2', 'crunch'),
              bass(cd, 'R . R . R . R . R . R . R . R .'), '*3 x . S . k k S . k . S . k k S . ' + rep(punk, 6) + ' S . S S S . S S S S T T T t t t')
    ce = 'A A'
    stop = Sec('stop', ce, 'A5:4 -:12 | -:8 @sq25 E5:2 C#5:2 A4:2 -:2', 'A2:4 -:12 | .:8 A3:2 E3:2 A2:2 -:2', 'A2:4 -:12 | .:8 A2:2 E2:2 A2:2 -:2',
               '*4 x . . . . . . . . . . . H . . . | *0 . . . . r . r . %14 S . S . S . s s')
    return make('El Birdio', [(12, 10), (10, 9), (13, 13), (6, 6), (10, 10)], ['sq25', 'crunch', 'bassp', 'drums'],
                [intro, v1, chorus, v2, gas, stop], loop=1, mvol=0x72, echo=(0x18, 0x20, 1))


# ---------------------------------------------------------------------------
# 3 archery - "The Arrows Are Dead" (after Flight of the Conchords, "Robots")
# D minor electro at 139. The verse is one note, because feelings are
# inefficient. The solo is in binary: it spells BEER.

def binary(word, one, zero):
    """Each character is a bar of eight 8ths, most significant bit first."""
    return ' '.join((one if ord(c) >> (7 - b) & 1 else zero) + ':2' for c in word for b in range(8))


def the_arrows_are_dead():
    rb = ['D2 . D3 . . D2 C3 . D2 . . F2 G2 . A2 C3', 'D2 . D3 . . D2 C3 . D2 . . A2 C3 . D3 .']
    bot = '%15 k . h . c . h h k . k h c . h .'
    bot2 = '%15 k . h . c . h h k . k h c . r r'
    two = lambda n: ' '.join(rb[i % 2] for i in range(n))
    clav = '-:2 %12 D4 D4 -:3 F4 - D4 -:2 C4 - D4 -'
    intro = Sec('intro', 'Dm Dm', '-:32', '-:16 | @blip D5 D5 - D5 - D5 - - D5 D5 - A5 - D6 - -', two(2), bot + ' ' + bot2)
    cv = 'Dm Dm Dm Dm Dm Dm Gm A7'
    say = ('D5 D5 - D5 - D5 D5 - F5:2 D5 - -:4 | D5 D5 - D5 - C5 D5 - -:8 | D5 - D5 - D5 D5 F5:2 E5:2 D5:2 -:4 | -:16 |'
           ' D5 D5 - D5 - D5 D5 - F5:2 D5 - -:4 | D5 D5 D5 D5 F5 - F5 - A5:2 -:6 | G5 - G5 - G5 F5 D5:2 F5:2 D5:2 -:4 | E5 - E5 - E5 E5 G5 - C#5:4 -:4')
    reply = ('@robot ' + clav + ' | -:8 @blip A5 D6 A5 F5 D5:2 -:2 | @robot ' + clav + ' | -:4 @blip D5 E5 F5 G5 A5 - A5 - D6:2 -:2 |'
             ' @robot ' + clav + ' | ' + clav + ' | -:2 %12 G4 G4 -:3 Bb4 - G4 -:2 F4 - G4 - | -:2 A4 A4 -:3 C#5 - A4 -:2 G4 - E4 - ')
    vbass = two(6) + ' G2 . G3 . . G2 F3 . G2 . . D3 F3 . G3 . A2 . A3 . . A2 G3 . A2 . G2 . E2 . C#3 .'
    verse = Sec('verse', cv, '@robot ' + say, reply, vbass, 'x . h . c . h h k . k h c . h . ' + rep(bot, 2) + ' ' + bot2 + ' ' + rep(bot, 3) + ' k . h . c . h . r . r r c c c c')
    cc = 'Bb C Dm Dm Bb C Dm A7'
    choir = ('@tunee D5:6 F5:2 Bb5:6 -:2 | C5:6 E5:2 G5:6 -:2 | F5 ~E5 ~D5:10 -:4 | -:16 |'
             ' D5:6 F5:2 Bb5:6 -:2 | C6:4 Bb5:2 G5:2 E5:6 -:2 | F5 ~E5 ~D5:6 A5:6 -:2 | G5:4 E5:4 C#5:4 -:4')
    under = ('@tune Bb4:6 D5:2 F5:6 -:2 | G4:6 C5:2 E5:6 -:2 | D5 ~C5 ~A4:10 -:4 | @blip D5 D5 - A5 A5 - F5 F5 - E5 D5 C5 D5 - - - |'
             ' @tune Bb4:6 D5:2 F5:6 -:2 | G5:4 E5:2 E5:2 C5:6 -:2 | D5 ~C5 ~A4:6 F5:6 -:2 | E5:4 C#5:4 A4:4 -:4')
    chorus = Sec('chorus', cc, choir, under, bass(cc, 'R . 8 . . R 7 . R . . R 5 . 8 .', 'C2'),
                 'x . o . c . o . k . k o c . o . ' + rep('k . o . c . o . k . k o c . o .', 6) + ' k . h . c . c . T . T T t t t t')
    cs = 'Dm Dm Dm Dm Dm C Bb A7'
    solo = Sec('binary', cs, '@blip ' + binary('BEER', 'D6', 'D5') + ' @robot ' + binary('BE', 'A5', 'D5').replace('A5', 'A5') + ' ' +
               'F5:2 D5:2 F5:2 D5:2 F5 F5 D5 D5 F5:2 D5:2 | E5 E5 A4 A4 E5 E5 A4 A4 G5 G5 A4 A4 C#5 C#5 E5 E5',
               '-:64 @robot ' + ' '.join('%s:4 -:12' % n for n in ('A4', 'G4', 'D4', 'E4')),
               '.:32 ' + two(3) + ' C3 . C2 . . C2 G2 . C2 . . G2 Bb2 . C3 . Bb2 . Bb3 . . Bb2 F2 . Bb2 . . F2 A2 . Bb2 . A2 . A3 . . A2 E2 . A2 . G2 . E2 . C#3 .',
               'r . . . r . . . r . . . r . . . r . . . r . . . r . . . r . r . ' + rep('k . . . r . . . k . . . r . . .', 2) + ' ' + rep(bot, 3) + ' k . h . c . h . c . c . c c c c')
    v2 = Sec('verse2', 'Dm Dm Gm A7',
             'D5 D5 - D5 - D5 D5 - F5:2 D5 - -:4 | A5 A5 - A5 - G5 F5 - D5:2 -:6 | G5 - G5 - G5 F5 D5:2 Bb5:2 G5:2 -:4 | A5 - - - - - - - ^4 A5:2 ~A4:4 -:2',
             ' '.join(['@robot ' + clav, clav]) + ' | -:2 %12 G4 G4 -:3 Bb4 - G4 -:2 F4 - G4 - | A4:2 -:14',
             two(2) + ' G2 . G3 . . G2 F3 . G2 . . D3 F3 . G3 . A2:2 -:14',
             'x . h . c . h h k . k h c . h . ' + rep(bot, 2) + ' x . . . - . . . . . . . . . . .')
    return make('The Arrows Are Dead', [(7, 6)], ['robot', 'robot', 'wow', 'drums'], [intro, verse, chorus, solo, v2], loop=0, mvol=0x78,
                echo=(0x18, 0x30, 3))


# ---------------------------------------------------------------------------
# 4 fire - "Wish You Were Smoke-Free" (after Pink Floyd, "Wish You Were Here")
# D major, 62 BPM, night. A guitar in the next room, a radio that can't quite
# hold the station, and then the band is right there beside you.

def smoke_free():
    p12 = ['%13 1 3 4 3 5 4 3 4 1 3 4 6 5 4 3 4', '1 3 4 5 6 5 4 3 1 3 4 5 4 3 1 3']
    ci = 'Bm7 D Bm7 G+A'
    intro = Sec('intro', ci,
                '-:16 | -:16 | -:4 %7 F#5:2 ^2 A5:2 ~B5:4 A5:2 F#5:2 | D5:4 E5:2 D5:2 ^2 C#5:2 ~E5:4 -:2',
                pick(ci, p12, 'E2'), '.:48 G2:8 A2:8',
                '%6 . . . . y . . . . . . . y . . . . . . . y . . . . . . . y . . . . . . . y . . . . . . . y . . . %8 . . . . y . . . %9 t . . . t . t .')
    cv = 'G D/F# Em7 D G A Bm A'
    ve = ('%15 -:2 D5:2 D5:2 E5:2 D5:4 B4:4 | A4:8 -:2 F#4:2 A4:2 D5:2 | ^3 E5:2 ~G5:4 E5:2 D5:4 B4:4 | A4:10 -:2 A4:2 B4:2 |'
          ' D5:4 B4:2 D5:2 G5:6 F#5:2 | E5:8 C#5:4 E5:4 | F#5:2 ~A5:4 F#5:2 E5:2 D5:2 C#5:2 D5:2 | C#5:12 -:4')
    slow = '%12 k . . . s . . h k . k . s . h .'
    verse = Sec('verse', cv, '@lead ' + ve, pick(cv, p12, 'E2'),
                bass(cv, ['R:6 R:2 5:4 <:4', 'R:6 R:2 5:4 >:4', 'R:6 R:2 5:4 >:4', 'R:6 R:2 5:4 5_:4',
                          'R:6 R:2 5:4 w:4', 'R:6 R:2 5_:4 w:4', 'R:6 R:2 5:4 >:4', 'R:6 R:2 5_:2 6_:2 <:4'], 'E2'),
                '%10 x . . . s . . h k . k . s . h . ' + rep(slow, 6) + ' %12 k . . . s . . . s . T . T . t t')
    cr = 'Em G D A Em G A D'
    so = ('^2 B4:2 ~E5:6 G5:4 F#5:2 E5:2 | D5:4 B4:2 D5:2 G5:4 ~A5:2 ~G5:2 | F#5:6 D5:2 A4:4 D5:2 F#5:2 | E5:4 ~C#5:4 A4:6 -:2 |'
          ' G5:2 ~B5:6 A5:2 G5:2 F#5:2 E5:2 | D5:2 ~B4:4 G4:2 B4:2 D5:2 G5:4 | E5:2 ~A5:6 G5:2 E5:2 C#5:2 E5:2 | D5:12 -:4')
    solo = Sec('solo', cr, so, pick(cr, ['%13 1 3 4 3 5 4 3 4 1 3 4 6 5 4 3 4', '1 3 4 5 6 5 4 3 1 3 4 5 4 3 1 3'], 'E2'),
               bass(cr, ['R:4 R:2 5:2 8:4 5:4', 'R:4 R:2 5:2 8:4 <:4', 'R:4 R:2 5:2 8:4 5:4', 'R:4 R:2 5_:2 R:4 w:4'], 'D2'),
               '%13 x . h . s . h h k . k . s . h . ' + rep('%13 k . h . s . h h k . k . s . h .', 6) + ' k . . . %10 y . . . . . . . y . . .')
    return make('Wish You Were Smoke-Free', [(15, 14)], ['thin', 'pick', 'bass', 'drums'], [intro, verse, solo], loop=0, mvol=0x78,
                echo=(0x2C, 0x44, 3))


# ---------------------------------------------------------------------------
# 5 kite - "High and Not Dry" (after Radiohead, "High and Dry")
# D major, 90 BPM: brushes, one strummed guitar, and a voice that keeps
# floating up off the end of its string.

def high_and_not_dry():
    st = ['D . . u . u D . . u D . . u u .', 'D . . u . u D . . u D . u . u u']
    ci = 'Em7 G'
    brush = '%12 k . j . b . j k . . k . b . j j'
    intro = Sec('intro', ci, '-:16 | -:8 %10 B4:2 D5:2 E5:4', strum(ci, st), '.:16 ' + bass('G', 'R:8 5:4 6:4'),
                '%10 . . j . b . j . . . j . b . j . ' + '%11 k . j . b . j k . . k . b . b b')
    cv = 'Em7 G D D Em7 G D D'
    ve = ('%13 -:4 B4:4 D5:6 B4:2 | G4:2 B4:6 -:4 G4:2 A4:2 | A4:8 F#4:4 A4:4 | F#4:10 -:6 |'
          ' -:4 B4:2 D5:2 E5:6 D5:2 | D5:2 B4:6 -:4 A4:2 B4:2 | D5:4 C#5:2 A4:2 F#4:4 A4:4 | A4:10 -:6')
    verse = Sec('verse', cv, '@oo ' + ve, strum(cv, st),
                bass(cv, ['R:6 R:2 5:4 7:4', 'R:6 R:2 5:4 w:4', 'R:6 R:2 5:4 6:4', 'R:6 R:2 5:4 w:4'], 'D2'),
                rep(brush, 7) + ' %12 k . j . b . j . b . b . T . t .')
    cc = 'Em7 G D D Em7 G A D'
    ch = ('%15 E5:4 ^3 ~B5:8 A5:2 G5:2 | A5:2 ~G5:6 D5:4 B4:4 | A5:4 ~F#5:8 E5:2 D5:2 | E5:2 ~D5:10 -:4 |'
          ' E5:4 ~B5:6 D6:4 B5:2 | A5:2 ~G5:6 B5:4 G5:4 | A5:4 ~E5:6 C#5:2 E5:4 | F#5:2 ~D5:10 -:4')
    open_ = '%13 k . y . s . y k . . k . s . y .'
    chorus = Sec('chorus', cc, ch, strum(cc, 'D . D . u . D u . u D . D . u u'),
                 bass(cc, ['R:4 R:2 R:4 5:2 7:4', 'R:4 R:2 R:4 5:2 w:4', 'R:4 R:2 R:4 5:2 6:4', 'R:4 R:2 R:4 5:2 w:4'], 'D2'),
                 '%12 x . y . s . y k . . k . s . y . ' + rep(open_, 6) + ' %13 k . y . s . y . s s T . T . t .')
    cb = 'Bm A G A'
    lift = Sec('gust', cb,
               '@whistle %13 D5:2 F#5:2 B5:4 ^2 ~A5:2 ~F#5:2 D5:4 | C#5:2 E5:2 A5:4 ~F#5:2 ~E5:2 C#5:4 | B4:2 D5:2 G5:4 ~F#5:2 ~D5:2 B4:4 | C#5:4 E5:4 A5:8',
               '@pick ' + pick(cb, '%14 1 3 4 5 6 5 4 3 1 3 4 5 6 5 4 5'),
               bass(cb, ['R:16', 'R:16', 'R:16', 'R:8 R:4 5_:4'], 'D2'),
               '%9 x . . . . . . . y . . . y . . . ' + rep('y . . . y . . . y . . . y . . .', 2) + ' %8 b . b . %9 b . b . %10 b b b b %12 s s s s')
    cd = 'Em7 G D D Em7 G A D'
    last = Sec('chorus2', cd, '@oo ' + ch.replace('F#5:2 ~D5:10 -:4', 'F#5:4 ~D5:6 -:6'), strum(cd, 'D . D . u . D u . u D . D . u u'),
               bass(cd, ['R:4 R:2 R:4 5:2 7:4', 'R:4 R:2 R:4 5:2 w:4', 'R:4 R:2 R:4 5:2 6:4', 'R:4 R:2 R:4 5:2 w:4'], 'D2'),
               '%12 x . y . s . y k . . k . s . y . ' + rep(open_, 6) + ' %12 k . y . b . . . . . j . j . j .')
    return make('High and Not Dry', [(10, 10)], ['oo', 'strum', 'bass', 'drums'], [intro, verse, chorus, lift, last], loop=0, mvol=0x78,
                echo=(0x2C, 0x48, 3))


# ---------------------------------------------------------------------------
# 6 penny - "Hide Yo Flies" (after the Bed Intruder auto-tune)
# F minor, 128. The pitch correction is turned all the way up and nobody has
# told the dog.

def hide_yo_flies():
    cv = 'Fm Db Ab Eb Fm Db Ab Eb'
    v1 = ('C5 C5 - C5 C5 - Eb5 ~F5 ~Eb5 ~C5 C5:2 Ab4:2 -:2 | F5 F5 - F5 ~Eb5 ~Db5 F5:2 ~Ab5:2 ~F5 ~Eb5 Db5:2 -:2 |'
          ' C5 C5 - C5 C5 - Eb5 ~F5 ~Eb5 ~C5 ~Bb4 ~Ab4 C5:2 -:2 | Bb4:2 Eb5 ~G5 ~F5 ~Eb5 ~Bb4 ~G4 Bb4:4 -:4 |'
          ' C5 C5 C5 C5 - C5 Eb5 ~F5 Ab5:2 ~F5 ~Eb5 C5:2 -:2 | F5 F5 - F5 F5 - Ab5 ~Bb5 ~Ab5 ~F5 F5:2 Db5:2 -:2 |'
          ' Eb5 Eb5 - Eb5 Eb5 - C5 ~Eb5 ~F5 ~Eb5 ~C5 ~Ab4 C5:2 -:2 | Eb5:2 G5 ~Bb5 ~Ab5 ~G5 ~F5 ~Eb5 Eb5:4 -:4')
    arp = '%13 1+ 2+ 3+ 4+ 3+ 2+ 1+ 2+ 3+ 4+ 5+ 4+ 3+ 2+ 1+ 3+'
    hop = '%15 k . h . c . h k . k h . c . h h'
    hop2 = '%15 k . h h c . h k . k h . c . c h'
    bl = ['R:3 R:3 -:2 R:2 8:2 R:2 5:2', 'R:3 R:3 -:2 R:2 8:2 5:2 <:2']
    intro = Sec('intro', 'Fm Eb', '@tune C5 C5 C5 C5 C5 C5 C5 C5 C5 ~Eb5 ~F5 ~Ab5 C6:4 | Bb5 Bb5 - Bb5 Bb5 - G5 ~F5 ~Eb5:4 -:4',
                '-:32', 'F2:2 -:14 | Eb2:2 -:6 Eb2:2 Eb3:2 G2:2 Bb2:2',
                '%14 c . . . c . . . c . c . c c c c %15 k . . . c . . k . k . . %13 s s T t')
    verse = Sec('verse', cv, v1, '@blip ' + pick(cv, arp, 'E2'), bass(cv, bl, 'Eb2'),
                'x . h . c . h k . k h . c . h h ' + hop2 + ' ' + rep(hop + ' ' + hop2, 2) + ' ' + hop + ' k . h . c . h . c . c . c c c c')
    cp = 'Bbm Bbm Db Eb'
    pre = Sec('pre', cp,
              'Db5:4 F5:2 Db5:2 Bb4:4 -:4 | Db5:2 Db5:2 F5:2 Ab5:2 ~F5:4 -:4 | F5:4 Ab5:2 F5:2 Db5:4 -:4 | Eb5 Eb5 Eb5 Eb5 G5 G5 G5 G5 Bb5 Bb5 Bb5 Bb5 ~C6 ~Bb5 ~G5 ~Eb5',
              '@tunee %11 -:12 F5 ~Db5 Bb4:2 | -:12 F5 ~Ab5 F5:2 | -:12 Ab5 ~F5 Db5:2 | -:16',
              bass(cp, ['R:2 -:2 R:2 -:2 R:2 -:2 R:2 -:2'], 'Eb2'),
              rep('%15 k . . . c . . . k . . . c . h h', 3) + ' %11 s . s . s . s . %13 s s s s %15 S S S S')
    cc = 'Fm Db Ab Eb Fm Db Ab Eb'
    ho = ('F5:2 F5:2 Ab5:2 F5:2 C5:2 Eb5:2 F5:4 | F5:2 F5:2 Ab5:2 F5:2 Db5:2 Eb5 ~F5 ~Eb5 ~Db5 -:2 |'
          ' Eb5:2 Eb5:2 C5:2 Eb5:2 Ab5:4 ~Bb5 ~Ab5 ~G5 ~Eb5 | G5:4 ~Ab5 ~G5 ~F5 ~Eb5 Bb4:4 -:4 |'
          ' F5:2 F5:2 Ab5:2 F5:2 C5:2 Eb5:2 F5:4 | Ab5:2 Ab5:2 Bb5:2 Ab5:2 F5:2 Eb5 ~F5 ~Eb5 ~Db5 -:2 |'
          ' Eb5:2 Eb5:2 C5:2 Eb5:2 Ab5:2 Bb5:2 C6:4 | Bb5:2 ~C6 ~Bb5 ~G5 ~Bb5 ~G5 ~Eb5 Eb5:4 -:4')
    saw = '%13 . . 4 . . . 5 . . . 4 . . 5 6 .'
    chorus = Sec('chorus', cc, '@tunee ' + ho, '@stab ' + pick(cc, saw, 'E2'), bass(cc, ['R . R . 8 . R . R R 8 . 5 . 8 .'], 'Eb2'),
                 '%15 x . o . c . o k . k o . c . o . ' + rep('%15 k . o . c . o k . k o . c . o c', 2) + ' k . o . c . o . H . . . c . c c ' +
                 rep('%15 k . o . c . o k . k o . c . o c', 3) + ' k . o . c . o . H . . . S S S S')
    cb = 'Fm Fm Db Eb'
    st = Sec('stutter', cb,
             '@tune F5 - F5 - F5 F5 F5 - ~Ab5 ~F5 ~Eb5 ~C5 F5:2 -:2 | -:16 | Db5 - Db5 - Db5 Db5 Db5 - ~F5 ~Ab5 ~F5 ~Db5 F5:2 -:2 | G5 G5 - G5 G5 - Bb5 Bb5 - Bb5 Bb5 - Eb5 ~G5 ~Bb5 ~Eb6',
             '-:16 | @tunee %13 C5 C5 - C5 ~Eb5 ~C5 ~Ab4 - F5 F5 F5 F5 ~Ab5 ~F5 C5:2 | -:16 | @stab G4:2 -:4 Bb4:2 -:4 Eb5:2 G5:2',
             'F2:2 -:14 | F2:2 -:4 F2:2 -:2 F2:2 Ab2:2 C3:2 | Db3:2 -:14 | Eb2:2 -:4 Eb2:2 -:2 Eb2:2 G2:2 Bb2:2',
             '%15 k . . . c . . . . . . . c . . . k . . . c . . k . k . . c . c . k . . . c . . . . . . . c . . . c . c . c . c . c c c c S S S S')
    duet = Sec('duet', cc, chorus.ch[0], below(ho, cc, 'Ab', 'tune', 12), chorus.ch[2], chorus.ch[3])
    lift = lifted('chorus up', 'Gm Eb Bb F Gm Eb Bb F', duet, 2)
    return make('Hide Yo Flies', [(7, 7)], ['tune', 'blip', 'wow', 'drums'], [intro, verse, pre, chorus, st, lift], loop=1, mvol=0x74,
                echo=(0x20, 0x30, 1))


# ---------------------------------------------------------------------------
# 7 dive - "Coldpatra" (after The Lumineers)
# F major, a 12/8 barroom stomp at 133: boots, claps, HEY, and a held breath
# before the jump.

def coldpatra():
    rh = '%14 4 . 5 6 . 5 4 . 6 5 . 4'
    lh = ['R . 8 5 . 5_ R . 8 5 . 5_', 'R . 8 5 . 5_ R . R 5 . <']
    stomp = '%15 z . . c . z z . z c . .'
    p = lambda c, t=rh, **k: pick(c, t, bar=12, **k)
    b = lambda c, t=lh: bass(c, t, 'E2', bar=12)
    ci = 'F C Bb F'
    intro = Sec('intro', ci, '-:12 | -:12 | -:12 | -:6 @ah C5:3 A4:2 C5', p(ci), '.:24 ' + b('Bb F'),
                '%14 z . . . . . z . . . . . z . . c . . z . . c . . ' + stomp + ' %15 z . . c . . z . H . . .', bar=12)
    cv = 'F C Dm Bb F C Bb C'
    ve = ('C5:3 A4:2 C5 C5:3 A4:2 G4 | G4:3 E4:3 -:3 G4:2 G4 | A4:3 F4:2 A4 D5:3 C5:2 A4 | Bb4:6 -:3 A4:2 Bb4 |'
          ' C5:3 A4:2 C5 F5:3 E5:2 D5 | C5:5 G4 G4:6 | D5:3 C5:2 Bb4 D5:3 F5:2 D5 | C5:6 -:6')
    verse = Sec('verse', cv, ve, p(cv, ['%11 4 . 5 6 . 5 4 . 6 5 . 4']), b(cv),
                rep(stomp, 3) + ' z . . c . z z . H . . . ' + rep(stomp, 3) + ' z . . c . . %12 s . s s . s', bar=12)
    cc = 'F C Dm Bb F C Bb F'
    ch = ('%15 F5:5 C5 A5:6 | G5:5 E5 C5:6 | F5:3 E5:2 F5 A5:3 F5:3 | D5:6 -:6 |'
          ' F5:5 C5 A5:3 C6:3 | G5:3 E5:2 G5 C6:6 | D6:3 C6:2 Bb5 F5:3 D5:3 | F5:6 -:6')
    roar = '%15 z . h S . z z . z S . h'
    big = Sec('chorus', cc, '@brass ' + ch, p(cc, '%15 4 4 5 6 6 5 4 4 6 5 5 4'), b(cc),
              '%15 x . h S . z z . z S . h ' + rep(roar, 2) + ' z . h S . . H . . c . c ' + rep(roar, 3) + ' z . h S . . H . . %13 T . t', bar=12)
    cs = 'Dm Dm Bb Bb F F C C7'
    hush = Sec('hush', cs,
               '@oo %9 A4:9 -:3 | D5:6 F5:6 | %10 F5:9 -:3 | D5:6 Bb4:6 | %11 C5:9 -:3 | %12 F5:6 A5:6 | %13 G5:9 -:3 | %14 E5:3 G5:3 %15 Bb5:6',
               '@piano ' + pick(cs, ['%6 4 . . 5 . . 6 . . 5 . .', '%6 4 . . 5 . . 6 . . 5 . .', '%8 4 . . 5 . . 6 . . 5 . .', '%8 4 . . 5 . . 6 . . 5 . .',
                                '%10 4 . 4 5 . 5 6 . 6 5 . 5', '%11 4 . 4 5 . 5 6 . 6 5 . 5', '%13 4 4 4 5 5 5 6 6 6 5 5 5', '%15 6 6 6 7+ 7+ 7+ 5+ 5+ 5+ 6 6 6'], bar=12),
               '%8 D3:12 | D3:12 | Bb2:12 | Bb2:12 | %10 F2:6 F2:6 | F2:3 F2:3 F2:3 F2:3 | %13 C3 C3 C3 C3 C3 C3 C3 C3 C3 C3 C3 C3 | %15 C3 C3 C3 C3 C3 C3 C3 C3 C3 C3 C3 C3',
               '%8 z . . . . . . . . . . . z . . . . . z . . . . . %9 z . . . . . z . . . . . z . . z . . z . . z . . '
               '%10 z . . c . . z . . c . . z . . c . . z . . c . . %9 T . T T . T t . t t . t %11 t t t T T T %13 s s s %15 S S S', bar=12)
    end = Sec('chorus2', cc, '@brass ' + ch, '@honky ' + p(cc, '%15 4 4 5 6 6 5 4 4 6 5 5 4'), b(cc),
              '%15 x . h S . z z . z S . H ' + rep(roar, 2) + ' z . h S . . H . . c . c ' + rep(roar, 3) + ' z . . c . . z . H . . .', bar=12)
    return make('Coldpatra', [(9, 9)], ['ah', 'honky', 'bass', 'drums'], [intro, verse, big, hush, end], loop=0, bar=12, mvol=0x74,
                echo=(0x20, 0x34, 3))


# ---------------------------------------------------------------------------
# 8 sunscreen - "Too Pale for Everyone" (after a CollegeHumor slow jam)
# E flat, 70 BPM, a drink with an umbrella in it. Every note is slid into.
# It changes key at the end because of course it does.

def too_pale():
    ep = ['%13 1 . 3 7 . 5 7 . 3 . 7 5 . 7 3 .', '1 . 3 7 . 5 7 . 6 . 5 7 . 3 7 .']
    snap = '%12 k . . h %14 c . . h . . %12 k . %14 c . h .'
    lb = ['R:3 -:3 5:2 8:4 ^2 ~7:2 5:2', 'R:3 -:3 5:2 R:4 6:2 <:2']
    ci = 'Fm7 Bb7'
    intro = Sec('intro', ci, '-:8 ^4 Eb5:2 ~C6:4 ~Ab5:2 | ^5 F5:2 ~D6:8 -:6', pick(ci, ep, 'E2'), bass(ci, lb, 'E2'),
                '%12 . . . . r . . . . . . . r . r . %12 k . . . %14 c . . h . . k . %12 T . t t')

    def tune(k):
        v = ('%15 -:4 ^3 G4:2 ~Bb4:4 G4:2 F4:2 Eb4:2 | -:2 G4:2 ~C5:6 Bb4:2 G4:4 | -:4 Ab4:2 ~C5:4 Eb5:2 C5:2 Ab4:2 | ^4 D5:2 ~F5:6 D5:2 ~Bb4:4 -:2 |'
             ' -:4 ^3 G4:2 ~Bb4:4 Eb5:2 D5:2 Bb4:2 | C5:2 ~Eb5:6 G5:4 ~Eb5:4 | Ab5:4 G5:2 F5:2 Eb5:4 C5:4 | ^5 Bb4:2 ~Bb5:8 -:6')
        return shift(v, k)
    cv = 'Ebmaj7 Cm7 Fm7 Bb7 Ebmaj7 Cm7 Fm7 Bb7'
    verse = Sec('verse', cv, '@lead ' + tune(0), pick(cv, ep, 'E2'), bass(cv, lb, 'E2'),
                rep(snap, 3) + ' %12 k . . h %14 c . . h . . %12 k . %14 c . %12 r r ' + rep(snap, 3) + ' %12 k . . h %14 c . . . %12 r . r . t t T T')
    cc = 'Abmaj7 Gm7 Fm7 Bb7'
    croon = ('Eb5:4 C5:2 Eb5:2 G5:6 -:2 | F5:4 D5:2 F5:2 Bb5:4 ^4 ~F5:2 -:2 | Ab5:4 G5:2 F5:2 C5:4 Eb5:2 F5:2 | ^5 D5:2 ~Ab5:6 ~F5:4 -:4')
    bridge = Sec('croon', cc, '@ee ' + croon, '@harp %9 ' + ' '.join(('C5:8 G4:6 -:2', 'D5:8 Bb4:6 -:2', 'C5:8 Ab4:6 -:2', 'D5:4 D5:4 F5:6 -:2')),
                 bass(cc, ['R:4 5:2 8:2 R:4 5:2 >:2'], 'E2'),
                 rep('%13 k . . h %15 c . h h k . k h %15 c . h .', 3) + ' %13 k . . h %15 c . . . %13 T . T . t . %15 S S')
    cu = 'Emaj7 C#m7 F#m7 B7 Emaj7 C#m7 F#m7 B7'
    up = Sec('up', cu, '@lead ' + tune(1), '@piano ' + pick(cu, ep, 'E2'), bass(cu, lb, 'E2'),
             '%13 x . . h %15 c . . h . . k . c . h . ' + rep('%13 k . . h %15 c . . h . . k . c . h .', 6) + ' %13 k . . . %15 c . . . . . . . . . . .')
    return make('Too Pale for Everyone', [(14, 12)], ['lead', 'piano', 'bass', 'drums'], [intro, verse, bridge, up], loop=0, mvol=0x78,
                echo=(0x2C, 0x44, 3))


def lifted(name, chords, sec, k):
    """The same section k semitones up."""
    return Sec(name, chords, *[shift(c, k) for c in sec.ch])


def shift(text, k):
    """Transpose a channel by k semitones."""
    o = []
    for t in text.split():
        d = ''
        if ':' in t:
            t, d = t.split(':')
            d = ':' + d
        m = re.match(r'^(~?)([A-G][#b]?\d)$', t)
        if m:
            t = m.group(1) + nname(midi(m.group(2)) + k)
        o.append(t + d)
    return ' '.join(o)


# ---------------------------------------------------------------------------
# 9 standings - "Decent Times" (after Marcy Playground)
# A, 82 BPM, feet on the coffee table. The hook is the first thing you hear:
# result tables don't stay up long.

def decent_times():
    lazy = '%13 k . . h s . h . . k k . s . h .'
    lazy2 = '%13 k . . h s . h k . k . h s . h h'
    ch = 'A C G D'
    hk = '%14 -:2 E5:2 E5:2 C#5:2 A4:4 -:2 A4:2 | G4:2 E4:2 G4:2 C5:6 -:4 | -:2 D5:2 D5:2 B4:2 G4:4 -:2 A4:2 | F#4:2 A4:2 D5:2 A4:4 -:6'
    gtr = '%14 1 . 3 4 . 3 5 . 4 . 3 . 1 . 3 .'
    gtr2 = '%14 1 . 3 4 . 5 6 . 5 . 4 . 3 . 4 .'
    lb = ['R:3 R:3 5_:2 R:4 -:2 <:2', 'R:3 R:3 5:2 R:4 -:2 >:2']
    hook = Sec('hook', ch, hk, pick(ch, [gtr, gtr2]), bass(ch, lb),
               '%12 k . . h s . h . . k k . s . h . ' + lazy2 + ' ' + lazy + ' %13 k . . h s . h . . k . . s . s t')
    cv = 'A A C G A A C D'
    ve = ('%13 -:4 C#5:2 C#5:2 B4:2 A4:4 -:2 | -:2 A4:2 B4:2 C#5:2 E5:4 C#5:2 A4:2 | G4:6 E4:2 G4:4 C5:4 | B4:8 -:8 |'
          ' -:4 C#5:2 C#5:2 E5:2 C#5:4 -:2 | -:2 A4:2 C#5:2 E5:2 F#5:4 E5:4 | G5:6 E5:2 C5:4 E5:4 | D5:8 -:8')
    reply = ('@pick ' + pick('A A C', [gtr]) + ' -:4 %13 B3:2 D4:2 G4:4 D4:4 ' + pick('A A C', [gtr]) + ' -:4 %13 A3:2 D4:2 F#4:2 A4:2 F#4:2 D4:2')
    verse = Sec('verse', cv, '@ah ' + ve, reply, bass(cv, lb), rep(lazy + ' ' + lazy2, 3) + ' ' + lazy + ' %13 k . . h s . . . r . r . %11 s s T t')
    cc = 'F G A A F G A E'
    co = ('%15 A4:4 C5:4 F5:6 E5:2 | D5:8 B4:4 D5:4 | C#5:4 E5:8 -:4 | -:8 E5:2 F#5:2 E5:2 C#5:2 |'
          ' A4:4 C5:4 F5:4 A5:4 | G5:6 D5:2 B4:4 D5:4 | E5:12 -:4 | -:4 B4:2 D5:2 B4:4 G#4:4')
    chorus = Sec('chorus', cc, '@lead ' + co, strum(cc, 'D:3 D:3 D:2 -:2 D:2 D:4', 'E2', 'crunch').replace('%15', '%11'),
                 bass(cc, ['R:3 R:3 R:2 R:2 R:2 5:2 <:2']),
                 '%13 x . h . s . h k . k h . s . h . ' + rep('%14 k . h . s . h k . k h . s . h .', 6) + ' %13 k . h . s . h . r . . . %11 b . b .')
    tail = Sec('hook2', ch, '@fiddle ' + hk.replace('-:2 E5:2 E5:2 C#5:2 A4:4', '-:2 E5:2 E5:2 C#5:2 A5:4').replace('D5:2 A4:4 -:6', 'D5:2 F#5:4 -:6'),
               '@pick ' + pick(ch, [gtr, gtr2]), bass(ch, lb), lazy + ' ' + lazy2 + ' ' + lazy + ' %12 k . . h r . . . . . r . r . . .')
    return make('Decent Times', [(11, 11)], ['ah', 'pick', 'bass', 'drums'], [hook, verse, chorus, tail], loop=0, mvol=0x74, echo=(0x24, 0x38, 3))


# ---------------------------------------------------------------------------
# 10 podium - "The Old A-Frame" (after Barenaked Ladies, "The Old Apartment")
# E major. A fanfare on whatever brass was in the shed at 128, then the door
# comes off its hinges at 164.

def the_old_a_frame():
    cf = 'E A B B'
    fan = Sec('fanfare', cf,
              '@brass E5:2 E5 E5 E5:2 G#5:2 B5:6 -:2 | C#6:2 C#6 C#6 C#6:2 B5:2 A5:6 -:2 | B5:2 B5 B5 B5:2 C#6:2 D#6:4 F#5:2 A5:2 | B5:10 -:2 B4 C#5 D#5 F#5',
              '@brass G#4:2 G#4 G#4 G#4:2 B4:2 E5:6 -:2 | E5:2 E5 E5 E5:2 E5:2 C#5:6 -:2 | D#5:2 D#5 D#5 D#5:2 E5:2 F#5:4 D#5:2 D#5:2 | D#5:10 -:6',
              'E2:6 E2:2 E3:4 B2:4 | A2:6 A2:2 A3:4 E3:4 | B2:6 B2:2 B3:4 F#3:4 | B2:4 F#2:4 B2:4 B2 B2 B2 B2',
              '%9 s . s s s . s . %11 s . s . s s s s %14 x . s s S . s . t . t . s s s s %14 x . s s S . s . T . T . s s s s %15 x . T . T T t t S . S . S S S S')
    cv = 'E E A A C#m B A B'
    dr = '%15 k . h . S . h . k k h . S . h .'
    dr2 = '%15 k . h . S . h k . k h . S . h h'
    ve = ('G#4:2 G#4:2 B4:2 E5:4 D#5:2 B4:4 | G#4:2 B4:2 E5:2 F#5:4 E5:2 B4:4 | A4:2 A4:2 C#5:2 E5:4 D#5:2 C#5:4 | A4:2 C#5:2 E5:4 -:8 |'
          ' E5:2 E5:2 G#5:2 E5:4 D#5:2 C#5:4 | D#5:2 D#5:2 F#5:2 D#5:4 C#5:2 B4:4 | C#5:4 E5:4 A5:4 G#5:2 E5:2 | F#5:8 -:8')
    chug = '%13 @mute D . D . @crunch D . @mute D D D . D . @crunch D . @mute D .'

    def mutes(c):
        o = []
        for t, n, ch_, _ in each(c, chug):
            o.append(nname(place(chord(ch_)[0], 'E2')) if t == 'D' else tok(t, n) if n else t)
        return ' '.join(o)
    verse = Sec('verse', cv, '*1 @lead ' + ve, mutes(cv), bass(cv, 'R . R . R . R . R . R . R . 5 .'),
                'x . h . S . h . k k h . S . h . ' + rep(dr2 + ' ' + dr, 3) + ' k . h . S . h . S . S S T T t t')
    cc = 'E B C#m A E B A A+B'
    ch = ('B5:6 G#5:2 E5:4 G#5:4 | F#5:6 D#5:2 B4:8 | E5:4 C#5:2 E5:2 G#5:6 E5:2 | C#5:4 E5:4 A5:4 -:4 |'
          ' B5:6 G#5:2 E5:4 B5:4 | D#6:4 C#6:2 B5:2 F#5:8 | A5:4 C#6:4 B5:2 A5:2 E5:4 | C#5:4 E5:4 F#5:4 D#5:4')
    stomp = '%15 z . h . S . h z . z h . S . h c'
    chorus = Sec('chorus', cc, '@brass ' + ch, strum(cc, 'D:4 D:2 D:4 D:2 D:4', 'E2', 'crunch'), bass(cc, 'R . R . R . 8 . R . R . 5 . < .'),
                 '%15 x . h . S . h z . z h . S . h c ' + rep(stomp, 2) + ' z . h . S . h . H . . . S . S S ' + rep(stomp, 3) + ' z . h . S . h . S S S S T T t t')
    cb = 'C#m A E B C#m A F#m B'
    mem = Sec('memory', cb,
              '@oo %13 E5:6 D#5:2 C#5:8 | E5:4 C#5:4 A4:8 | G#4:4 B4:4 E5:8 | D#5:6 C#5:2 B4:8 | %14 G#5:6 F#5:2 E5:4 C#5:4 | E5:4 A5:4 C#6:8 | %15 A5:4 G#5:2 F#5:2 C#5:4 F#5:4 | B4:2 D#5:2 F#5:2 B5:10',
              '@pick ' + pick(cb, '%14 1 3 4 5 6 5 4 3 1 3 4 5 6 5 4 5'), bass(cb, ['R:12 5:4', 'R:12 5:4', 'R:12 5:4', 'R:12 >:4', 'R:8 5:8', 'R:8 5:8', 'R:4 R:4 R:4 R:4', 'R . R . R . R . R R R R R R R R']),
              '%10 x . . . . . . . r . . . . . . . ' + rep('k . . . r . . . k . . . r . . .', 3) + ' ' + rep('%12 z . . . c . . . z . . . c . . .', 2) +
              ' z . . . c . z . z . c . z . c . %11 s s s s %13 s s s s %14 T T T T %15 t t t t')
    c3 = Sec('chorus2', cc, '@brass ' + ch.replace('C#5:4 E5:4 F#5:4 D#5:4', 'C#6:4 A5:4 F#5:4 -:4'), strum(cc, 'D:4 D:2 D:4 D:2 D:4', 'E2', 'crunch'),
             bass(cc, 'R . R . R . 8 . R . R . 5 . < .'),
             '%15 x . h . S . h z . z h . S . h H ' + rep(stomp, 2) + ' z . h . S . h . H . . . S . S S ' + rep(stomp, 3) + ' x . h . S . h . S S S S T T t t')
    return make('The Old A-Frame', [(7, 7), (6, 5)], ['brass', 'brass', 'bassp', 'drums'], [fan, verse, chorus, mem, c3], loop=1, mvol=0x7F, swell=0x40,
                echo=(0x1C, 0x28, 3))


# ---------------------------------------------------------------------------
# 11 credits - "Brief Chapter" (after Mother Mother, "Grief Chapter")
# For the photo album. A minor and a piano in an empty room; everybody else
# comes in one at a time, and it picks up from 100 to 139 as they do; it ends
# in A major with the whole porch singing.

def brief_chapter():
    pn = '%12 1 . 3 . 4 . 5 . 6 . 5 . 4 . 3 .'
    ca = 'Am F C G Am F G E'
    a_ = ('%12 -:4 C5:4 B4:2 A4:6 | -:4 A4:2 C5:2 F5:8 | E5:6 D5:2 C5:4 G4:4 | B4:12 -:4 |'
          ' -:4 C5:4 E5:4 A5:4 | A5:6 G5:2 F5:4 C5:4 | D5:6 E5:2 D5:4 B4:4 | G#4:12 -:4')
    empty = Sec('empty', ca, '@oo ' + a_, pick(ca, pn, 'E2'), '.:64 ' + '%12 ' + bass('Am F G E', ['R:16'], 'E2'), '.:128')
    cb = 'F G Am Am/G F G C C/B'
    b_ = ('%13 A4:4 C5:4 A5:6 G5:2 | G5:4 D5:4 B4:8 | C5:4 E5:4 A5:4 B5:2 C6:2 | B5:4 A5:4 E5:8 |'
          ' F5:4 A5:4 C6:6 A5:2 | B5:4 G5:4 D5:4 G5:4 | E5:12 -:4 | -:4 E5:2 F5:2 G5:4 D5:4')
    tick = '%10 k . . . r . . . k . k . r . . .'
    walk = Sec('walk', cb, '@ah ' + b_, pick(cb, '%13 1 . 3 4 5 . 4 . 6 . 5 4 3 . 4 .', 'E2'),
               '%14 ' + bass(cb, ['R:6 R:2 5:4 >:4', 'R:6 R:2 5:4 w:4', 'R:6 R:2 5:4 8:4', 'R:12 >:4', 'R:6 R:2 5:4 w:4', 'R:6 R:2 5_:4 <:4', 'R:12 5:4', 'R:12 <:4'], 'E2'),
               rep('%10 k . . . . . . . r . . . . . . .', 2) + ' ' + rep(tick, 5) + ' %10 k . . . r . . . %9 T . T . t . t .')
    cw = 'Am E Am E F C Dm E'
    w_ = ('*1 @sq50 %12 A4:2 -:2 E5:2 -:2 E5:2 D#5:2 E5:2 -:2 | G#4:2 -:2 E5:2 -:2 E5:2 D5:2 B4:2 -:2 | A4:2 -:2 C5:2 E5:2 A5:2 G#5:2 A5:2 -:2 | B5:2 -:2 G#5:2 -:2 E5:4 -:4 |'
          ' A5:2 -:2 F5:2 -:2 C5:2 D5:2 F5:2 -:2 | G5:2 -:2 E5:2 -:2 C5:2 D5:2 E5:2 -:2 | F5:2 E5:2 D5:2 E5:2 F5:2 G5:2 A5:4 | %14 G#5:4 B5:4 E5:4 -:4')
    oom = '-:2 %11 4 5 -:2 4 5 -:2 4 5 -:2 6 5'
    show = Sec('theatre', cw, w_, '@honky ' + pick(cw, oom, 'E2'), '@bassp %15 ' + bass(cw, ['R:2 -:2 5_:2 -:2 R:2 -:2 5_:2 <:2', 'R:2 -:2 5:2 -:2 R:2 -:2 5:2 <:2'], 'E2'),
               rep('%12 k . j . r . j . k . j . r . j r', 7) + ' %11 r . r . %12 s . s . s s s s %14 s s s s')
    cc = 'C G Am F C G F G'
    c_ = ('%15 G5:6 E5:2 C5:4 E5:4 | D5:6 B4:2 G4:4 B4:2 D5:2 | E5:6 C5:2 A5:6 E5:2 | F5:4 A5:4 C6:4 -:4 |'
          ' G5:6 E5:2 C5:4 G5:4 | B5:6 A5:2 G5:4 D5:4 | A5:4 F5:4 C6:4 A5:4 | B5:8 G5:4 -:4')
    big = '%14 k . h . S . h k . k h . S . h .'
    band = Sec('band', cc, '*2 @fiddle ' + c_, strum(cc, 'D . . u D . u . D . u . D . u u', 'E2'), '@bass %15 ' + bass(cc, ['R . R . R . R . 5 . R . R . < .'], 'E2'),
               '%13 x . h . S . h k . k h . S . h . ' + rep(big, 6) + ' %14 k . h . S . . . S . S . T T t t')
    ch = 'F F C/E C/E Dm Dm E E7'
    h_ = ('*0 @oo %11 C5:12 -:4 | A4:4 C5:4 F5:8 | E5:12 -:4 | C5:4 E5:4 G5:8 | %12 F5:12 -:4 | %13 D5:4 F5:4 A5:8 | %14 G#5:8 B5:8 | %15 D6:8 B5:4 G#5:4')
    hold = Sec('hold', ch, h_, '@piano ' + pick(ch, ['%9 1 . 3 . 4 . 5 . 6 . 5 . 4 . 3 .'] * 4 + ['%11 1 . 3 . 4 . 5 . 6 . 5 . 4 . 3 .', '%12 1 3 4 5 6 5 4 3 1 3 4 5 6 5 4 3',
                                        '%13 1 3 4 5 6 5 4 3 1 3 4 5 6 5 4 3', '%15 4 5 6 5 4+ 6 5 6 4 5 6 5 4+ 6 5 6'], 'E2'),
               '%9 F2:16 | F2:16 | E2:16 | E2:16 | %11 D3:8 D3:8 | %12 D3:4 D3:4 D3:4 D3:4 | %14 E2 . E2 . E2 . E2 . E2 . E2 . E2 . E2 . | %15 E2 E2 E2 E2 E2 E2 E2 E2 E2 E2 E2 E2 E2 E2 E2 E2',
               '%9 x:32 %8 r . . . . . . . r . . . . . . . r . . . . . . . r . . . r . . . %9 z . . . r . . . z . . . r . . . z . . . c . . . z . . . c . . . '
               '%10 z . c . z . c . %11 T . T . T . T . %11 t t t t T T T T %13 s s s s %15 S S S S')
    cj = 'A E F#m D A E D E'
    j_ = ('%15 E5:6 C#5:2 A5:6 E5:2 | G#5:6 E5:2 B4:4 E5:2 G#5:2 | A5:6 F#5:2 C#6:6 A5:2 | F#5:4 A5:4 D6:4 -:4 |'
          ' C#6:6 A5:2 E5:4 A5:4 | B5:6 G#5:2 E5:4 G#5:4 | A5:4 F#5:4 D6:4 A5:4 | B5:8 G#5:4 -:4')
    joy = '%15 z . h . S . h z . z h . S . h c'
    k_ = ('E5:4 A5:4 C#6:6 B5:2 | B5:4 G#5:4 E5:8 | C#6:4 A5:4 F#5:4 A5:4 | A5:6 F#5:2 D5:4 F#5:4 | E5:4 A5:4 C#6:4 E6:4 | D6:4 B5:4 G#5:4 B5:4')
    porch = Sec('porch', cj, '*2 @brass ' + j_, strum(cj, 'D . . u D . u . D . u . D . u u', 'E2'), bass(cj, ['R . R . R . R . 5 . R . 8 . < .'], 'E2'),
                '%15 x . h . S . h z . z h . S . h H ' + rep(joy, 2) + ' z . h . S . h . H . . . c . c c ' + rep(joy, 3) + ' z . h . S . h . H . . . S S T t')
    ck = 'A E F#m D A E7'
    last = Sec('porch2', ck, '@fiddle ' + k_, below(k_, ck, 'A', 'ah', 15), bass(ck, ['R . R . R . R . 5 . R . 8 . < .'], 'E2'),
               '%15 x . h . S . h z . z h . S . h H ' + rep(joy, 4) + ' z . S . S . S . S S S S T T t t')
    ce = 'D+E A A/G F+E'
    home = Sec('home', ce, 'A5:4 F#5:4 G#5:4 B5:4 | A5:16 | *0 @oo %11 C#5:6 B4:2 A4:8 | %10 A4:8 G#4:6 -:2',
               strum('D+E', 'D . . u D . u . D . u . D . . .', 'E2') + ' @strum %15 A2:16 @piano ' + pick('A/G F+E', ['%11 1 . 3 . 4 . 5 . 6 . 5 . 4 . 3 .', '%10 1 . 3 . 4 . 5 . 1 . 3 . 4 . . .'], 'E2'),
               bass('D+E', 'R . R . R . R . R . R . R . R .') + ' A2:16 %11 G2:16 F2:8 E2:8',
               '%15 x . S . S . S . x . S . S S S S %15 x . . . . . . . . . . . H . . . %8 r:16 r:8 r:8')
    return make('Brief Chapter', [(9, 9), (8, 8), (7, 6)], ['oo', 'piano', 'bass', 'drums'], [empty, walk, show, band, hold, porch, last, home], loop=0, mvol=0x7F,
                echo=(0x2C, 0x40, 3))


# ---------------------------------------------------------------------------
# 12-14 result jingles (audio.s sfx_result): under two seconds each, on the
# music voices when a result card comes up; they fade out by themselves (the
# last chord rings until the fade).

def jingles():
    def j(name, tempo, insts, *ch):
        return Song(name, [tempo], insts, ch, loop=None, mvol=0x7F, echo=(0x24, 0x38, 3))
    # finished: a pickup, a run and a ringing C major ta-da
    done = j('Finish', (3, 3), ['fiddle', 'pluck', 'bassp', 'drums'],
             'G4:2 C5:2 E5:2 G5:2 E5:4 C6:20', 'E4:2 G4:2 C5:2 E5:2 C5:4 @strum C3:20', 'C3:4 E3:4 G2:4 C3:20',
             'r:2 r:2 r:2 s:2 s:2 s:2 %15 x:4 H:16')
    # failed: a kazoo and a trombone share the blame, sliding down
    fail = j('Fail', (3, 3), ['thin', 'brass', 'bassp', 'drums'],
             'v0 G4:5 -:1 F#4:5 -:1 F4:5 -:1 v4 ^4 E4:3 ~Eb4:11', 'v0 Eb4:5 -:1 D4:5 -:1 Db4:5 -:1 v4 ^4 C4:3 ~B3:11', 'C3:6 B2:6 Bb2:6 A2:3 ^4 ~Ab2:11',
             'k:6 k:6 k:6 t:4 r:10')
    # new record: brass up the stairs to a top C and the whole porch shouts
    best = j('Record', (3, 3), ['brass', 'brass', 'bassp', 'drums'],
             'G4 C5 E5 G5 C6:3 G5:3 C6:3 E5 F5 G5 A5 B5 C6:14', 'E4 G4 C5 E5 G5:3 E5:3 G5:3 C5 D5 E5 F5 G5 E5:14',
             'C3:2 G2:2 C3:3 G2:3 C3:3 G2:2 B2:3 C3:14', 'k . s . k . s . . k . . s s s s T t x:3 H:11')
    return [done, fail, best]


def all_songs():
    """In SONG_* order (globals.inc)."""
    return [wheat_kin(), wagon_heel(), el_birdio(), the_arrows_are_dead(), smoke_free(), high_and_not_dry(), hide_yo_flies(),
            coldpatra(), too_pale(), decent_times(), the_old_a_frame(), brief_chapter()] + jingles()


# ---------------------------------------------------------------------------
# checks: python3 tools/songs.py [song id ...]

def sounding(s):
    """Per step, per channel 0-2: (pitches sounding, age in steps, instrument)."""
    from audio import INST
    n = s.bars * s.bar
    grid = [[None] * 3 for _ in range(n)]
    # how many steps a struck note stays audible, by its ADSR fade rate
    for c in range(3):
        for at, ln, m, inst, vol, leg in s.ch[c].notes:
            rate = INST[inst][3] & 31
            ring = 99 if rate < 12 else {14: 8, 15: 7, 16: 6, 17: 5, 18: 4, 19: 3, 20: 3}.get(rate, 2 if rate > 20 else 10)
            ps = [m + i for i in CHORD_INST.get(inst, (0,))]
            for k in range(min(ln, ring)):
                grid[at + k][c] = (ps, k, inst, vol)
    return grid


def check(i, s):
    """Print anything a pair of ears might object to; return the count."""
    bad = 0
    frames = s.frames()
    dur = frames[-1] / FPS
    ls = 0 if s.loop is None else frames[s.loop * s.bar] / FPS
    print('%2d %-26s %2d bars  %5.1f s, loops to %4.1f s' % (i, s.name, s.bars, dur, ls))
    ch = getattr(s, 'chords', None)
    if not ch:
        return 0

    def where(st):
        return '%s bar %d.%d (%s)' % (s.marks[st // s.bar], st // s.bar + 1, st % s.bar, '+'.join(ch[st // s.bar]))

    def chord_at(st):
        b = ch[st // s.bar]
        return b[(st % s.bar) * len(b) // s.bar]
    beat = 4 if s.bar == 16 else 3
    # melody against the chord on strong beats
    notes = s.ch[0].notes
    for k, (at, ln, m, inst, vol, leg) in enumerate(notes):
        r, q, _ = chord(chord_at(at))
        tones = {(r + v) % 12 for v in q}
        if at % (2 * beat) == 0 and ln >= 3 and m % 12 not in tones:
            nx = notes[k + 1][2] if k + 1 < len(notes) else m
            ok = nx % 12 in tones and abs(nx - m) <= 2
            print('   %s %s over %s, %s' % (where(at), nname(m), chord_at(at), 'resolves to ' + nname(nx) if ok else 'HANGS (then %s)' % nname(nx)))
            bad += not ok
    # bass on the downbeats
    for at, ln, m, *_ in s.ch[2].notes:
        if at % s.bar == 0:
            r, q, b = chord(chord_at(at))
            if m % 12 != b:
                print('   %s bass %s, not the root' % (where(at), nname(m)))
                bad += 1
    # semitone rubs held longer than an 8th, between channels
    g = sounding(s)
    for a, b in ((0, 1), (0, 2), (1, 2)):
        run = 0
        for st in range(len(g) + 1):
            hit = None
            if st < len(g) and g[st][a] and g[st][b]:
                for x in g[st][a][0]:
                    for y in g[st][b][0]:
                        if abs(x - y) in (1, 13):
                            hit = (x, y)
            if hit:
                run += 1
                last = hit
            else:
                if run > beat // 2:
                    print('   %s ch%d %s rubs ch%d %s for %d steps' % (where(st - run), a, nname(last[0]), b, nname(last[1]), run))
                    bad += 1
                run = 0
    return bad


if __name__ == '__main__':
    import sys
    S = all_songs()
    want = [int(a) for a in sys.argv[1:]] or range(len(S))
    total = sum(check(i, S[i]) for i in want)
    print('%d things to look at' % total)
