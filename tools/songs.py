"""The Twin Ponds soundtrack: twelve loops and three jingles. The key, the
speed, the chords, the groove and the way the backing is played follow the
song each one nods to, from the first bar, and the lead comes in where the
singer does, on the same sort of phrase. The notes it sings are ours. You
should almost recognise them. (docs/MUSIC.md has the table.)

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


def fig(shapes, pattern):
    """A guitar or piano figure played over hand-picked shapes, one pattern
    each: 'E3 G3 B3 D4' are strings 1-4, a trailing + is an octave up."""
    o = []
    for sh in shapes:
        notes = sh.split()
        for t, n in tokens(pattern):
            if t[0].isdigit():
                t = nname(midi(notes[int(t[0]) - 1]) + 12 * t.count('+'))
            o.append(tok(t, n) if n else t)
    return ' '.join(o)


def quiet(text, vol):
    return '%%%d %s' % (vol, text)


# ---------------------------------------------------------------------------
# 0 title - "Wheat Kin" (after The Tragically Hip, "Wheat Kings"). G at 80:
# a loon on the lake, one acoustic guitar rocking from G to C and back
# every bar, and somebody singing quietly over it as the sun goes down.

def wheat_kin():
    va = ' '.join(['G+C'] * 8)
    pn = ['%15 1 %11 3 4 5 %14 3 %11 4 5 4 %15 1 %11 3 4 5 %14 3 %11 4 3 4', '%15 1 %11 3 4 5 %14 3 %11 4 5 4 %15 1 %11 3 5 4 %14 3 %11 4 5 4']
    g = lambda c: '@ring ' + pick(c, pn, 'E2')
    lake = Sec('lake', 'G+C G+C', '@loon %14 D5:3 ~G5:7 ~E5:6 | -:2 %11 D5:2 ~G5:6 ~E5:4 -:2', '-:16 ' + g('G+C').replace('@ring ', '@ring ', 1), '.:32', '.:32')
    # SUN - DOWN on the first of the long week-ends ... / the TALL BOYS have all gone in the water
    v1 = ('D5:4 B4:4 A4:2 G4:2 C5:4 | B4:2 A4 A4 G4:4 ~E4:6 -:2 | D5:4 E5:4 D5:2 B4:2 C5:4 | A4:2 B4:2 G4:8 -:4 |'
          ' D5:4 G5:4 E5:2 D5:2 E5:4 | D5:2 B4 B4 D5:4 ~C5:6 -:2 | B4:4 D5:4 E5:2 D5:2 C5:4 | A4:2 B4:2 G4:8 -:4')
    v2 = ('D5:4 B4:4 A4:2 G4:2 C5:4 | B4:2 A4 A4 G4:4 ~E4:6 -:2 | D5:4 E5:4 G5:2 E5:2 C5:4 | D5:2 E5:2 C5:8 -:4 |'
          ' D5:4 G5:4 F#5:2 D5:2 E5:4 | G5:2 E5 E5 D5:4 ~G5:6 -:2 | B4:4 D5:4 E5:2 D5:2 C5:4 | A4:2 B4:2 G4:6 -:2 E5:2 F#5:2')
    walk = ['R:6 R:2 R:6 <:2', 'R:6 R:2 R:4 R:2 <:2']
    one = Sec('verse', va, '@chip %14 ' + v1, g(va), '%12 ' + bass(va, walk, 'E2'), '.:128')
    brush = '%11 k . . . r . . h k . k . r . h .'
    two = Sec('verse2', va, '@chip %15 ' + v2, g(va), '%14 ' + bass(va, walk, 'E2'), rep(brush, 7) + ' %11 k . . . r . . . r . r . %12 s . s s')
    cc = 'D G C G D G C G'
    ch = ('F#5:4 ~A5:6 F#5:2 E5:2 D5:2 | ~B4:4 D5:4 G5:8 | E5:4 ~G5:6 E5:2 D5:2 C5:2 | ~B4:4 ~D5:12 |'
          ' F#5:4 ~A5:6 F#5:2 E5:2 F#5:2 | ~G5:4 D5:4 B4:8 | E5:4 E5:2 D5:2 C5:2 D5:2 E5:2 C5:2 | ~D5:4 ~B4:4 G4:8')
    amb = '%13 k . h . s . h k k . k . s . h .'
    chorus = Sec('chorus', cc, '@chip %15 ' + ch, strum(cc, '%14 D . . . D . u . D . u . D . u u', 'E2'), bass(cc, ['R:6 R:2 5_:4 R:4'], 'E2'),
                 '%13 x . h . s . h k k . k . s . h . ' + rep(amb, 6) + ' %13 k . h . s . . . %11 r . . . r . . .')
    call = Sec('loon', 'G+C G+C G+C G+C', '@loon %14 D5:4 ~G5:8 ~E5:4 | -:16 | @loon %11 D5:4 ~A5:4 ~G5:8 | -:8 @chip %14 B4:2 D5:2 E5:2 D5:2',
               g('G+C G+C G+C G+C'), '%12 ' + bass('G+C G+C G+C G+C', ['R:8 R:8'], 'E2'), '.:64')
    return make('Wheat Kin', [(11, 12)], ['loon', 'ring', 'bass', 'drums'], [lake, one, two, chorus, call], loop=2, mvol=0x7F,
                echo=(0x24, 0x40, 3))


# ---------------------------------------------------------------------------
# 1 menu - "Wagon Heel" (after "Wagon Wheel"). A major at 150, a bar each of
# A E F#m D, A E D D. Fiddle first, then straight to the chorus: two lines
# that trot, then one long HEY.

def wagon_heel():
    loop = 'A E F#m D A E D D'
    boom = ['R:4 5_:4 R:4 5_:2 6_:2', 'R:4 5_:4 R:4 5_:4']
    trot = 'D . . . c . u . D . . . c . u u'
    train = '%15 z . g . %11 S . g . %15 z . g g %11 S . g .'
    fill_ = '%15 z . g . %11 S . g . %15 S . S S T T t t'
    ci = 'A E F#m D'
    intro = Sec('intro', ci,
                '@fiddle %15 E5:2 F#5:2 A5:4 E5:2 C#5:2 E5:4 | B4:2 C#5:2 E5:4 B4:2 G#4:2 B4:4 |'
                ' C#5:2 E5:2 F#5:4 E5:2 C#5:2 A4:4 | D5:2 E5:2 F#5:2 A5:2 F#5:4 E5:4',
                strum(ci, trot, 'E2'), bass(ci, boom, 'E2'), '%15 x . g . %11 S . g . %15 z . g g %11 S . g . ' + rep(train, 2) + ' ' + fill_)
    #       trot along with me now, like a ...            heel
    line = ('E5:4 E5:2 C#5:4 B4:2 C#5:2 E5:2 | E5:4 B4:4 B4:6 -:2 | C#5:4 C#5:2 A4:4 F#4:2 A4:2 C#5:2 | D5:4 C#5:4 A4:6 -:2 |'
            ' %15 A5:10 ~F#5:2 ~E5:4 | -:4 E5:4 F#5:4 E5:4 | D5:4 B4:4 A4:8 | ')
    ch1 = line + '-:16'
    ch2 = line + '-:4 D5:2 E5:2 F#5:4 E5:4'
    hey = 'H . g . %11 S . g . %15 z . g g %11 S . g .'
    beat = '%15 x . g . %11 S . g . %15 z . g g %11 S . g . ' + rep(train, 3) + ' %15 ' + hey + ' ' + rep(train, 2) + ' ' + fill_
    ch = strum(loop, trot, 'E2')
    chorus = Sec('chorus', loop, '@chip ' + ch1, ch, bass(loop, boom, 'E2'), beat)
    twice = Sec('chorus twice', loop, '@chip ' + ch2, below(ch2, loop, 'A', 'chip2', 9), bass(loop, ['R:2 8:2 5:2 8:2 R:2 8:2 5:2 6:2'], 'E2'), beat)
    ve = ('C#5:4 C#5:2 B4:2 A4:4 B4:2 C#5:2 | B4:4 G#4:2 F#4:2 E4:8 | A4:4 A4:2 B4:2 C#5:4 A4:2 C#5:2 | D5:4 A4:2 F#4:2 A4:8 |'
          ' C#5:4 C#5:2 D5:2 E5:4 D5:2 C#5:2 | B4:4 C#5:2 B4:2 G#4:8 | A4:4 F#4:2 A4:2 B4:4 A4:2 F#4:2 | A4:12 -:4')
    verse = Sec('verse', loop, '@chip2 ' + ve, ch, bass(loop, boom, 'E2'), rep('%15 z . j . %11 g . j . %15 z . j . %11 g . j g', 7) + ' ' + fill_)
    brk = Sec('fiddle', loop,
              '@fiddle E5:2 F#5:2 A5:4 E5:2 C#5:2 E5:4 | B4:2 C#5:2 E5:4 G#5:2 E5:2 B4:4 | C#5:2 E5:2 F#5:4 A5:2 F#5:2 E5:4 | D5:2 E5:2 F#5:2 A5:2 F#5:4 D5:4 |'
              ' C#6:4 A5:2 B5:2 C#6:2 B5:2 A5:4 | B5:4 G#5:2 E5:2 B5:4 A5:2 G#5:2 | F#5:2 A5:2 F#5:2 E5:2 D5:4 F#5:4 | A5:8 -:8',
              ch, bass(loop, boom, 'E2'), rep('%15 z . g . c . g . z . g g c . g .', 7) + ' ' + fill_)
    return make('Wagon Heel', [(6, 6)], ['fiddle', 'strum', 'bass', 'drums'], [intro, chorus, twice, verse, brk], loop=1, mvol=0x7F, echo=(0x14, 0x20, 3))


# ---------------------------------------------------------------------------
# 2 badminton - "El Birdio" (after Weezer, "El Scorcho"). A flat at 75, half
# a bar of A flat and half of D flat, slouching. A verse that mutters and a
# room that yells back, a chorus that climbs with both hands up, and then it
# all goes double time.

def el_birdio():
    def slouch(bars):                               # hit it, forget, remember late and bend into it; the second time it sags
        a = '%15 Ab3:3 -:2 %13 Eb4 ~F4:2 %15 Db4:3 - %13 Ab4:2 ~F4:2'
        b = '%15 Ab3:3 -:2 %13 Eb4 ~F4:2 %15 F4:2 ~Db4:2 ~Ab3:3 -'
        return '@ring ^3 ' + ' '.join((a, b)[i % 2] for i in range(bars))
    lurch = '%14 k . . h S . . k . k . h S . h .'
    lurch2 = '%14 k . . h S . . k . k . h S . S S'
    yell = '%14 k . . h S . . k %15 H . . . S . s s'
    v = 'Ab+Db Ab+Db Ab+Db Ab+Db'
    bv = ['R:3 R:1 R:2 5_:2 R:3 R:1 R:2 <:2']
    intro = Sec('intro', 'Ab+Db Ab+Db', '-:16 | -:16', slouch(2), '.:16 ' + bass('Ab+Db', bv, 'Eb2'), '*0 %14 k . . h S . . k %11 H . . . S . . k ' + yell)
    # YOU late, line-calling SQUIRRELS / ... do it to me ev-ry game
    mutter = ('-:1 Eb5:2 Eb5 Db5 Db5 C5 Db5 F5:4 -:4 | -:2 C5 C5 C5 Db5 C5 Ab4 C5:4 -:4 |'
              ' -:1 Eb5:2 Eb5 Db5 Db5 C5 Db5 Ab5:4 -:4 | -:2 C5 C5 C5 Eb5 Db5 C5 Ab4:4 -:4')
    mutter2 = ('-:1 Eb5:2 Eb5 Db5 Db5 Eb5 F5 Ab5:4 -:4 | -:2 C5 C5 C5 Db5 Eb5 C5 F5:4 -:4 |'
               ' -:1 Ab5:2 Ab5 F5 F5 Eb5 F5 Ab5:4 -:4 | -:2 Eb5 Eb5 Eb5 F5 Eb5 C5 Eb5:4 -:2 C5 C5')
    v1 = Sec('verse', v, '@chip2 %15 ' + mutter, slouch(4), bass(v, bv, 'Eb2'), ' '.join((yell, yell, yell, lurch2)))
    v2 = Sec('verse2', v, '@chip %15 ' + mutter2, slouch(4), bass(v, bv, 'Eb2'), ' '.join((yell, yell, yell, lurch2)))
    cc = 'Ab+Db Ab+Db Ab+Db Ab+Eb Ab+Db Ab+Db Ab+Eb Db+B'
    # my racket's like YOURS, so THERE ... so GO on ... it's OUT ... it LAND-ed (I saw it land in, and you saw it too)
    a = 'C5 C5 C5:2 Eb5:2 Ab5:4 -:2 Eb5:2 F5:2 | '
    b = '~F5:4 -:2 Eb5:2 Bb5:4 -:2 Ab5:2 | '
    ch = (a + b + '~Ab5:4 -:2 C5:2 C6:4 ~Bb5:2 F5:2 | Eb5 Eb5 Eb5:2 F5:2 Ab5:2 G5:2 Bb5:4 -:2 | ' + a + b +
          '~Ab5:4 -:2 C5:2 Bb5:4 ~G5:4 | Ab5:4 F5:4 ~Eb5:8')
    roar = '%15 k . h . S . h k k . h . S . h .'
    chorus = Sec('chorus', cc, '@chip %15 ' + ch, strum(cc, 'D:3 D D:2 D:2 D:3 D D:2 D:2', 'Eb2', 'crunch'), bass(cc, ['R . R . R . R . R . R . R . < .'], 'Eb2'),
                 '%15 x . h . S . h k k . h . S . h . ' + rep(roar, 2) + ' k . h . S . h . H . . . S S T t ' + rep(roar, 2) + ' k . h . S . h . S . S . T T t t x . . . S . . . S S S S S S S S')
    cd = 'Ab Db Bbm Eb Ab Db Bbm Eb'
    fast = ('Eb5:4 Eb5:2 Ab5:4 Eb5:2 Ab5:4 | F5:4 F5:2 Ab5:4 F5:2 Db5:4 | Db5:4 Db5:2 F5:4 Db5:2 F5:4 | Eb5:4 G5:4 Bb5:4 G5:4 |'
            ' Ab5:4 Ab5:2 C6:4 Ab5:2 C6:4 | Bb5:4 Ab5:2 F5:4 Ab5:2 F5:4 | Db5:2 Db5:2 F5:2 Db5:2 Bb5:4 F5:4 | G5:4 Bb5:4 Eb5:8')
    punk = '%15 k . S . k k S . k . S . k k S .'
    gas = Sec('gas', cd, '@chip ' + fast, strum(cd, 'D . D . D . D . D . D . D . D .', 'Eb2', 'crunch'), bass(cd, 'R . R . R . R . R . R . R . R .', 'Eb2'),
              '*1 %15 x . S . k k S . k . S . k k S . ' + rep(punk, 6) + ' S . S S S . S S S S T T T t t t')
    return make('El Birdio', [(13, 11), (6, 6)], ['ring', 'ring', 'bassp', 'drums'], [intro, v1, chorus, v2, chorus, gas], loop=1, mvol=0x74, echo=(0x10, 0x18, 1))


# ---------------------------------------------------------------------------
# 3 archery - "The Arrows Are Dead" (after Flight of the Conchords,
# "Robots"). A minor at 139: one muted acoustic guitar and a robot reading
# out the news. Five syllables, said twice, then the explanation. The solo is
# in binary: arrows in the target, 1, 3, 7, 15.

def binary(rows, one, zero):
    return ' '.join((one if c == '1' else zero) + ':2' for r in rows for c in r)


def the_arrows_are_dead():
    hard = {'Am': '@strumm %15 A2:2', 'Dm': '@strumm %15 D3:2', 'C': '@strum %15 C3:2', 'E7': '@strum %15 E3:2'}
    low = {'Am': 'A3', 'Dm': 'D3', 'C': 'C3', 'E7': 'E3'}

    def muted(chords):                              # hit it, then the heel of the hand
        return ' '.join('%s @pluck %%11 %s %s %%14 %s:2 %%11 %s %s %s @pluck %%11 %s %s %%14 %s:2 %%11 %s %%14 %s' % (
            hard[c], n, n, n, n, n, hard[c], n, n, n, n, n) for c in chords.split() for n in [low[c]])
    bot = '%15 k . h . c . h h k . k h c . h .'
    bot2 = '%15 k . h . c . h h k . k h c . r r'
    lb = lambda c: bass(c, ['R . 8 . . R 7 . R . . R 5 . 7 .'], 'C2')
    ci = 'Am C Am Am'
    # the dis-tant fu-ture. it is the year of the tall-boy.
    intro = Sec('intro', ci,
                '-:2 A4 A4:2 A4 A4 A4:3 -:6 | -:2 E5 E5:2 E5 E5 E5:3 -:6 | -:2 A4 A4 A4 A4 C5:2 C5 A4 A4:2 -:4 | @blip %15 A4 - A4 - A4 - A5 - A4 - A5 - @robo A4:2 A4:2',
                muted(ci), '.:32 ' + lb('Am Am'), '%15 r . . . r . . . r . . . r . . . r . . . r . . . r . r . r . r . ' + bot + ' ' + bot2)
    cc = 'Am Dm C Dm Am Dm C Am'
    # THE AR-rows are DEAD.  the ar-rows are dead.  we shot at the hay bale, and we missed, but it's okay
    say = ('C5:4 A4:2 C5:2 E5:6 A4:2 | D5:4 A4:2 D5:2 F5:6 -:2 | C5:2 C5 C5 A4:2 C5 C5 C5:2 A4 A4 C5:2 E5:2 | D5:2 D5 D5 A4:2 D5 D5 D5:2 A4:2 F5:2 A4:2 |'
           ' C5:4 A4:2 C5:2 E5:6 A4:2 | D5:4 A4:2 D5:2 F5:6 -:2 | C5:2 C5 C5 A4:2 C5 C5 C5:2 A4 A4 C5:2 E5:2 | C5:4 ~A4:8 -:4')
    chorus = Sec('chorus', cc, '@robo %15 ' + say, muted(cc), lb(cc), '%15 x . h . c . h h k . k h c . h . ' + rep(bot, 2) + ' ' + bot2 + ' ' + rep(bot, 3) + ' k . h . c . h . c . c . c c c c')
    twice = Sec('chorus twice', cc, '@chip %15 ' + say, '@robo ' + below(say, cc, 'C', 'robo', 11), lb(cc),
                '%15 x . o . c . o . k . k o c . o . ' + rep('%15 k . o . c . o . k . k o c . o .', 6) + ' k . h . c . c . T . T T t t t t')
    cv = 'Am Am Am Am Am Am Dm E7'
    news = ('A4 A4 A4:2 A4 A4 A4:2 C5:2 A4:2 -:4 | -:16 | A4 A4 A4:2 A4 A4 A4:2 G4:2 A4:2 -:4 | -:16 |'
            ' A4 A4 A4 A4 C5:2 A4:2 E5:2 E5 E5 C5:2 A4:2 | A4 A4 A4 A4 C5:2 A4:2 G4:2 A4:2 -:4 | D5 D5 D5:2 F5:2 D5:2 A4:2 D5:2 -:4 | E5 E5 E5:2 G#4:2 B4:2 E5:4 -:4')
    verse = Sec('verse', cv, '@robo %15 ' + news.replace('| -:16 |', '| @blip %12 A4 - A4 - A4 - A5 - A4 - A4 - A5 - A5 - @robo %15 |', 1).replace('| -:16 |', '| @blip %12 A4 - A5 - A5 - A5 - A5 - A5 - A5 - A5 - @robo %15 |', 1),
                muted(cv), lb(cv), rep(bot, 3) + ' ' + bot2 + ' ' + rep(bot, 3) + ' k . h . c . h . r . r r c c c c')
    cs = 'C Dm Am Dm C Dm Am E7'
    rows = ('00000001', '00000011', '00000111', '00001111')
    solo = Sec('binary', cs, '@blip %15 ' + binary(rows, 'A5', 'A4') + ' ' + binary(rows, 'A5', 'A4'),
               muted(cs), '%13 ' + lb(cs), rep('%14 k . . . r . . . k . . . r . . .', 4) + ' ' + rep(bot, 3) + ' k . h . c . c . c . c . c c c c')
    return make('The Arrows Are Dead', [(7, 6)], ['robo', 'pluck', 'wow', 'drums'], [intro, chorus, verse, solo, twice], loop=1, mvol=0x7F,
                echo=(0x14, 0x24, 3))


# ---------------------------------------------------------------------------
# 4 fire - "Wish You Were Smoke-Free" (after Pink Floyd, "Wish You Were
# Here"). G major at 62. A guitar on a car radio: four notes up, then the
# chord, over and over. Then somebody in the room picks up a real one and
# answers it.

def smoke_free():
    up = '@thin %11 D4 E4 G4:2 A4:2 B4:2 @radio %15 G3:3 %11 G3:1 %15 G3:2 %12 G3:2'
    down = '@thin %11 B4:2 A4:2 G4:2 E4:2 @radio %15 G3:3 %11 G3:1 %15 G3:2 %12 G3:2'
    hang = '@thin %11 G4:2 A4:2 G4:2 E4:2 @radio %15 G3:3 %11 G3:1 %15 G3:2 %12 G3:2'
    ci = 'Em7 G Em7 G Em7 A7sus G'
    hush = '.:16'
    intro = Sec('radio', ci,
                '-:16 | -:16 | -:4 @ring %15 B4:2 D5:2 ^2 ~E5:4 D5:2 B4:2 | D5:4 B4:2 ~A4:2 G4:4 -:4 |'
                ' -:4 E5:2 G5:2 ~A5:4 G5:2 E5:2 | G5:4 ~E5:2 D5:2 E5:4 D5:2 B4:2 | D5:4 B4:4 G4:4 -:4',
                ' '.join((up, down, up, down, up, hang, down)),
                '.:32 %11 E2:16 G2:16 E2:16 A2:16 G2:8 G2:4 B2:4',
                ' '.join([hush] * 6) + ' .:8 %10 k . t . t . s .')
    cv = 'C D/F# Am G D/F# C Am G'
    ve = ('@chip %15 G5:6 ~E5:4 -:2 C5:2 D5:2 | F#5:4 E5:2 D5:2 A4:8 | -:4 C5:4 B4:2 A4:2 E5:4 | ~D5:4 ~B4:4 -:8 |'
          ' -:4 D5:4 E5:2 D5:2 F#5:4 | ~E5:6 -:2 C5:2 D5:2 E5:2 G5:2 | A5:4 G5:2 E5:2 C5:4 E5:4 | D5:4 ~B4:8 -:4')
    ve2 = ('G5:6 ~E5:4 -:2 E5:2 G5:2 | A5:4 F#5:2 D5:2 A4:8 | -:2 C5:2 E5:2 C5:2 A5:4 G5:2 E5:2 | ~D5:4 ~B4:4 -:4 B4:2 D5:2 |'
           ' F#5:4 A5:4 F#5:2 E5:2 D5:4 | ~E5:6 -:2 E5:2 F#5:2 G5:2 E5:2 | A5:4 C6:2 A5:2 G5:2 E5:2 C5:2 E5:2 | D5:4 ~B4:4 ~G4:4 -:4')
    st = ['%13 D . . u D . u u D . . u D . u .']
    slow = '%12 k . . . s . . h k . k . s . h .'
    b_ = ['R:6 R:2 5:4 R:4']
    verse = Sec('verse', cv, ve, strum(cv, st, 'E2'), '%15 ' + bass(cv, b_, 'E2'), '%11 x . . . s . . h k . k . s . h . ' + rep(slow, 7))
    v2 = Sec('verse2', cv, ve2, strum(cv, st, 'E2'), bass(cv, b_, 'E2'), '%13 x . h . s . h h k . k . s . h . ' + rep('%13 k . h . s . h h k . k . s . h .', 6) + ' %13 k . h . s . . . %10 k . . . . . . .')
    co = 'Em7 G Em7 G Em7 A7sus Em7 G'
    band = Sec('band', co,
               '@lead -:4 B4:2 D5:2 ^2 ~E5:4 D5:2 B4:2 | D5:4 B4:2 ~A4:2 G4:4 -:4 | -:4 E5:2 G5:2 ~A5:4 G5:2 E5:2 | G5:4 ~E5:2 D5:2 B4:4 -:4 |'
               ' -:4 B5:2 ~A5:2 G5:4 E5:2 G5:2 | A5:6 G5:2 E5:4 D5:4 | B4:2 D5:2 E5:4 G5:2 E5:2 D5:2 B4:2 | G4:12 -:4',
               ' '.join((up, down, up, down, up, hang, up, down)), bass(co, b_, 'E2'),
               '%13 x . h . s . h h k . k . s . h . ' + rep('%13 k . h . s . h h k . k . s . h .', 6) + ' k . . . . . . . . . . . . . . .')
    return make('Wish You Were Smoke-Free', [(15, 14)], ['ring', 'thin', 'bass', 'drums'], [intro, verse, v2, band], loop=0, mvol=0x7F,
                echo=(0x20, 0x38, 3))


# ---------------------------------------------------------------------------
# 5 kite - "High and Not Dry" (after Radiohead, "High and Dry"). E major at
# 87, F#m11 A E E all the way through with the same two strings ringing on
# top. The drummer starts alone; three words down low, a leap to the falsetto,
# and hold on: twice in every four bars.

def high_and_not_dry():
    loop = 'F#m7 A E E'
    low = ('F#2', 'A2', 'E2', 'E2')
    # down on the chord, the top two strings (B and E) left to ring, and the push into three
    st = '@%s %%15 %s:2 @ring %%12 B4 E5 @%s %%13 %s @ring %%12 E5 @%s %%15 %s:2 @ring %%12 B4 E5 @%s %%15 %s @ring %%12 E5 @%s %%14 %s:2 @ring %%12 B4 E5'
    kinds = ('strumm', 'strum', 'strum', 'strum')
    def chime(n):
        return ' '.join(st % ((k, r) * 5) for _ in range(n) for k, r in zip(kinds, low))
    kit = '%14 k . h g s . h k g k h g s . h g'
    kit2 = '%14 k . h g s . h k g k h g s . s s'
    b1 = ['R:6 R:2 -:2 R:2 5:4', 'R:6 R:2 -:2 R:2 5:4', 'R:6 R:2 -:2 R:2 5_:4', 'R:6 R:2 R:2 R:2 5_:2 w:2']
    pick_ = '-:10 @high %15 G#4:2 G#4:2 B4:2'
    intro = Sec('drums', 'E A E', '-:16 | -:16 | ' + pick_,
                '-:16 ' + ' '.join(st % ((k, r) * 5) for k, r in zip(kinds[1:3], low[1:3])), '.:48', '%14 x . h g s . h k g k h g s . h g ' + kit + ' ' + kit2)
    # don't let it drop ... don't let it stop (three words, then the jump, and hold on; twice)
    p1 = 'A5:8 ~G#5:4 ~F#5:4 | ~E5:8 -:2 %15 A4:2 A4:2 B4:2 | G#5:8 ~F#5:4 ~E5:4 | ~B4:8 -:2 %15 G#4:2 G#4:2 B4:2'
    p2 = 'A5:8 ~B5:4 ~A5:4 | ~E5:8 -:2 %15 A4:2 A4:2 B4:2 | E5:8 ~F#5:4 ~G#5:4 | ~B4:8 -:8'
    cc = loop + ' ' + loop
    chorus = Sec('chorus', cc, '@high %15 ' + p1 + ' | ' + p2, chime(2), '%15 ' + bass(cc, b1, 'E2'),
                 '%14 x . h g s . h k g k h g s . h g ' + rep(kit, 2) + ' ' + kit2 + ' ' + rep(kit, 3) + ' ' + kit2)
    ve = ('B4 B4 B4:2 A4:2 B4:4 -:6 | -:2 A4 A4 A4 B4 C#5:2 B4:2 A4:2 B4 A4 F#4:2 | G#4:2 ~E4:6 -:8 | -:16 |'
          ' B4 B4 B4:2 A4:2 C#5:4 -:6 | -:2 A4 A4 A4 B4 C#5:2 B4:2 C#5:2 E5 C#5 B4:2 | ~G#4:8 -:8 | ' + pick_)
    verse = Sec('verse', cc, '@chip2 %15 ' + ve, chime(2), bass(cc, b1, 'E2'), rep(kit, 3) + ' ' + kit2 + ' ' + rep(kit, 3) + ' ' + kit2)
    big = Sec('chorus2', cc, '@high %15 ' + p2.replace('~B4:8 -:8', '~B4:8 -:2 %15 G#4:2 G#4:2 B4:2') + ' | ' + p1.replace('~B4:8 -:2 %15 G#4:2 G#4:2 B4:2', '~B4:8 -:8'),
              chime(2), bass(cc, b1, 'E2'), '%15 x . h g S . h k g k h g S . h g ' + rep('%15 k . h g S . h k g k h g S . h g', 6) + ' k . h . S . S S T . T t t t s s')
    return make('High and Not Dry', [(10, 11)], ['high', 'ring', 'bass', 'drums'], [intro, chorus, verse, big], loop=1, mvol=0x7F,
                echo=(0x20, 0x38, 3))


# ---------------------------------------------------------------------------
# 6 penny - "Hide Yo Flies" (after the Bed Intruder Song). G minor at 150,
# claps on three, Gm Gm Cm Dm. Three notes, three notes, three notes, three
# notes, and then everybody out here.

def hide_yo_flies():
    loop = 'Gm Gm Cm Dm'
    c2 = loop + ' ' + loop
    pad = ['G3 Bb3 D4 G4', 'G3 Bb3 D4 G4', 'G3 C4 Eb4 G4', 'A3 D4 F4 A4']
    pf = '%13 1 . 3 . 4 . 3 . 2 . 3 . 4 . 3 .'
    trap = '%15 k . h . h . h k c . h . k . h h'
    trap2 = '%15 k . h . h . h k c . h . c h h h'
    bl = ['R:6 R:2 -:2 R:2 8:2 R:2', 'R:6 R:2 -:2 R:2 5:2 <:2']
    hide = ('^0 D5:2 D5:2 G5:4 D5:2 D5:2 F5:4 | D5:2 D5:2 G5:4 D5:2 D5:2 Bb5 ~A5 ~G5 ~F5 |'
            ' Eb5:2 Eb5:2 Eb5 Eb5 C5 C5 Eb5 Eb5 F5 F5 G5:2 Eb5:2 | F5 F5 D5:2 F5:2 A5:2 ~G5 ~F5 ~D5:2 -:4')
    hide2 = ('D5:2 D5:2 G5:4 D5:2 D5:2 F5:4 | D5:2 D5:2 Bb5:4 D5:2 D5:2 Bb5 ~C6 ~Bb5 ~G5 |'
             ' Eb5:2 Eb5:2 Eb5 Eb5 G5 G5 Bb5 Bb5 G5 G5 F5:2 Eb5:2 | F5 F5 A5:2 F5:2 D5:2 ~F5 ~A5 ~D5:2 -:4')
    intro = Sec('intro', 'Gm Dm', '@tune %15 ^0 -:2 G4 Bb4:2 Bb4 Bb4 Bb4 C5:2 D5 ~C5 ~Bb4 -:3 | -:1 D5 F5:2 F5 F5 D5 D5 F5:2 A5 ~G5 ~F5 ~D5:2 -:1', '@piano ' + fig([pad[0], pad[3]], pf),
                '.:16 D2:4 -:4 D2:2 D2:2 F2:2 F#2:2', '%15 k . . . . . . . c . . . . . . . k . . . c . . . c . c . c c c c')
    hook = Sec('hook', c2, '@chip %15 ' + hide + ' | ' + hide2, '@piano ' + fig(pad * 2, pf), bass(c2, bl, 'D2'),
               '%15 x . h . h . h k c . h . k . h h ' + trap + ' ' + trap + ' ' + trap2 + ' ' + rep(trap, 3) + ' ' + trap2)
    v = ('G4:2 G4:2 G4 Bb4:2 G4 Bb4:2 C5:2 D5 ~C5 ~Bb4:2 | -:4 G4:2 Bb4:2 C5:2 D5:2 Bb4 ~G4:3 |'
         ' G4 G4 G4 C5:2 C5 Eb5:2 D5:2 C5:2 Bb4 ~C5 ~G4:2 | A4:2 A4:2 D5:2 F5:2 ~D5 ~C5 ~A4:2 -:4')
    verse = Sec('verse', c2, '@chip2 ' + v + ' | ' + v.replace('-:4 G4:2 Bb4:2 C5:2 D5:2 Bb4 ~G4:3', '-:4 G4:2 Bb4:2 D5:2 F5:2 D5 ~Bb4:3'), '@piano ' + fig(pad * 2, pf), bass(c2, bl, 'D2'),
                rep(trap, 3) + ' ' + trap2 + ' ' + rep(trap, 3) + ' ' + trap2)
    cc = 'Eb Dm Cm Gm Eb Dm Cm F'
    conf = ('G5:3 G5:3 F5:2 G5:4 -:4 | F5:3 F5:3 Eb5:2 D5:4 -:4 | Eb5:2 Eb5:2 F5:2 G5:2 ~F5 ~Eb5 ~C5:2 Eb5:4 | D5:6 ~Bb4:2 G4:4 -:4 |'
            ' G5:3 G5:3 F5:2 G5:4 Bb5:4 | A5:3 A5:3 F5:2 D5:4 -:4 | Eb5:2 Eb5:2 F5:2 G5:2 ~Bb5 ~G5 ~Eb5:2 C5:4 | F5 F5 F5 F5 A5 A5 A5 A5 C6 ~Bb5 ~A5 ~F5 C5:4')
    four = '%15 k . o . c . o . k . o . c . o .'
    chorus = Sec('chorus', cc, '@tune ' + conf, '@stab ' + fig(['Eb3 G3 Bb3 Eb4', 'D3 F3 A3 D4', 'C3 Eb3 G3 C4', 'D3 G3 Bb3 D4', 'Eb3 G3 Bb3 Eb4', 'D3 F3 A3 D4', 'C3 Eb3 G3 C4', 'C3 F3 A3 C4'],
                                                              '%13 . . 4 . . . 3 . . . 4 . . . 2 3'), bass(cc, ['R . R . 8 . R . R . R . 8 . 5 .'], 'C2'),
                 '%15 x . o . c . o . k . o . c . o . ' + rep(four, 6) + ' k . o . c . o . c . c . c c c c')
    return make('Hide Yo Flies', [(6, 6)], ['tune', 'piano', 'wow', 'drums'], [intro, hook, verse, hook, chorus], loop=1, mvol=0x78, echo=(0x18, 0x28, 3))


# ---------------------------------------------------------------------------
# 7 dive - "O-Freeze-Lia" (after The Lumineers, "Ophelia"). F major at 75, half
# a bar each of Dm and B flat and a whole one of F. Boots on the beat, both
# hands of a pub piano between them; one long OH, the name, then the story.

def o_freeze_lia():
    loop = 'Dm+Bb F Dm+Bb F'
    # the right hand: whole chords between the boots (an F over the D is a D minor with company)
    df, dfe = '@block %15 F3 @honky %14 A4 - @block %15 F3 @honky %14 F4 - A4:2 @block %15 A#3 @honky %14 A#4 - @block %15 A#3 @honky %14 F4 - A#4:2', None
    ff = '@block %15 F3 @honky %14 C5 - @block %15 F3 @honky %14 A4 - C5:2 @block %15 F3 @honky %14 D5 - @block %15 F3 @honky %14 C5 - A4 F4'
    df, ff = df.replace('A#', 'Bb'), ff
    p = lambda n: ' '.join([df, ff] * n)
    b = lambda c: bass(c, ['R:4 R:4 R:4 R:4', 'R:4 5_:4 R:4 5_:2 <:2'], 'E2')
    stomp = '%15 z . h . c . h z z . h . c . h .'
    stomp2 = '%15 z . h . c . h z z . h . c . c c'
    intro = Sec('intro', 'Dm+Bb F', '-:32', p(1), 'D2:4 D2:4 Bb1:4 Bb1:4 F2:4 C2:4 F2:4 F2:4'.replace('Bb1', 'Bb2'), '%15 z . . . z . . . z . . . z . . . ' + stomp2)
    # OH -     o - FREEZE - lia ... (you went off the end of my dock, too SOON)
    ch = ('F5:6 -:2 C5:2 F5:4 D5:2 | ~C5:6 -:2 A4:2 A4:2 C5:2 C5:2 | D5:4 F5:4 C5:2 D5:2 F5:4 | ~C5:6 -:10 |'
          ' F5:6 -:2 C5:2 F5:4 D5:2 | ~C5:6 -:2 A4:2 A4:2 C5:2 C5:2 | D5:4 F5:4 F5:2 G5:2 Bb5:4 | ~A5:6 -:10')
    c2 = loop + ' ' + loop
    roar = '%15 z . h . S . h z z . h . S . h .'
    hey = '%15 z . h . S . h z H . . . S . S S'
    big = Sec('chorus', c2, '@chip %15 ' + ch, p(4), b(c2), '%15 x . h . S . h z z . h . S . h . ' + rep(roar, 2) + ' ' + hey + ' ' + rep(roar, 3) + ' ' + hey)
    # I ... I ... when I was colder
    ve = ('A4:3 -:1 A4:3 -:5 D5:2 D5:2 | F5:2 D5:2 C5:4 A4:4 -:4 | A4:3 -:1 A4:3 -:5 D5:2 D5:2 | C5:2 D5:2 C5:4 F4:4 -:4 |'
          ' A4:3 -:1 A4:3 -:5 D5:2 D5:2 | F5:2 D5:2 C5:4 A4:4 -:4 | D5:2 D5:2 F5:2 D5:2 F5:2 D5:2 Bb4:4 | C5:6 -:10')
    verse = Sec('verse', c2, '@chip2 %15 ' + ve, p(4), b(c2), rep(stomp, 3) + ' ' + stomp2 + ' ' + rep(stomp, 3) + ' z . h . c . h . %13 s . s . s s s s')
    cs = 'F+Bb F+C F+Bb F'
    brk = Sec('break', cs, '@harp %15 A5:4 F5:4 D5:4 F5:4 | A5:4 F5:4 G5:4 E5:4 | F5:8 D5:4 F5:4 | C5:8 -:8',
              '@block ' + ' '.join('%%15 -:2 %s:2 -:2 %s:2 -:2 %s:2 -:2 %s:2' % t for t in (('F3', 'F3', 'Bb3', 'Bb3'), ('F3', 'F3', 'C4', 'C4'), ('F3', 'F3', 'Bb3', 'Bb3'), ('F3', 'F3', 'F3', 'F3'))),
              b(cs), '%15 z . . . z . . . z . . . z . . . ' + stomp + ' ' + stomp + ' z . z . z . z . %13 s . s . %15 S S S S')
    return make('O-Freeze-Lia', [(12, 12)], ['chip', 'block', 'bass', 'drums'], [intro, big, verse, big, brk], loop=2, mvol=0x7F, echo=(0x18, 0x28, 3))


# ---------------------------------------------------------------------------
# 8 sunscreen - "Too Pale for Everyone" (after "She's Too Good for Everyone",
# a comedy song by Break). B major at 130, three chords, one acoustic guitar
# and a very sincere young man: B E B F#, a bar each.

def too_pale():
    loop = 'B E B F#'
    c2 = loop + ' ' + loop
    st = '%14 D . . . D . u . . u D . D . u .'
    b_ = ['R:6 R:2 5_:4 R:4', 'R:6 R:2 5_:4 5_:4']
    soft = '%12 k . j . r . j . k k j . r . j .'
    kit = '%14 k . h . s . h . k k h . s . h .'
    intro = Sec('intro', 'B F#', '-:16 | -:14 @chip %15 B4:2', strum('B F#', st, 'E2'), '.:16 ' + bass('F#', 'R:6 R:2 5_:4 R:4', 'E2'), '.:16 ' + soft)
    #      here he comes ...      it's mister   too pale for ev-ery-one
    ve = ('F#5:8 -:4 D#5:2 C#5:2 | B4:4 G#4:4 B4:2 C#5:2 B4:4 | ~F#4:8 -:4 F#4:2 B4:2 | C#5:4 C#5:2 D#5:2 C#5:6 -:2 |'
          ' F#5:4 D#5:2 F#5:4 D#5:2 B4:4 | E5:4 B4:2 G#4:2 B4:6 -:2 | D#5:2 D#5:2 C#5:2 B4:2 F#4:4 B4:4 | C#5:8 -:6 B4:2')
    verse = Sec('verse', c2, '@chip %15 ' + ve, strum(c2, st, 'E2'), bass(c2, b_, 'E2'), rep(soft, 7) + ' %12 k . j . r . r . %13 s . s . t . t .')
    # (too) PALE for EV-ry-ONE / and he for-got to do his ears
    hook = ('D#5:4 F#5:4 D#5:2 F#5:2 G#5:4 | E5:8 -:4 B4:2 B4:2 | D#5:2 D#5:2 C#5:2 D#5:2 F#5:4 D#5:4 | C#5:8 -:6 B4:2 |'
            ' D#5:4 F#5:4 D#5:2 F#5:2 G#5:4 | B5:8 -:4 G#5:2 G#5:2 | F#5:2 F#5:2 E5:2 D#5:2 C#5:2 D#5:2 B4:4 | C#5:4 F#5:4 -:6 B4:2')
    chorus = Sec('chorus', c2, '@chip ' + hook, strum(c2, '%15 D . u . D . u u . u D . D . u u', 'E2'), bass(c2, ['R . R . R . R . R . R . 5 . R .', 'R . R . R . R . R . R . 5 . < .'], 'E2'),
                 '%15 x . h . S . h . k k h . S . h . ' + rep(kit, 6) + ' %15 k . h . S . h . S . S . T T t t')
    # but not me. (not me.) ... because he thinks he might have a chance of a tan
    cs = 'B E B F#'
    stop = Sec('not me', cs, 'D#5:4 C#5:4 ~B4:4 -:4 | -:4 G#4:4 ~E4:4 -:4 | @high D#5:4 E5:4 ~F#5:8 | ~G#5:4 ~F#5:8 -:2 @chip %15 B4:2',
               strum('B E', '%14 D:4 D:4 D:4 -:4', 'E2') + ' ' + strum('B F#', '%10 D . . . . . . . D . . . . . . .', 'E2'), 'B2:12 -:4 E2:12 -:4 B2:16 F#2:16',
               '%13 k . . . r . . . . . . . . . r . . . . . r . . . . . . . . . . . ' + '.:24 %12 s . s . s s s s')
    return make('Too Pale for Everyone', [(7, 7)], ['chip', 'strum', 'bass', 'drums'], [intro, chorus, verse, chorus, stop], loop=1, mvol=0x7F, echo=(0x14, 0x24, 3))


# ---------------------------------------------------------------------------
# 9 standings - "Decent Times" (after Marcy Playground, "Good Times"). D at
# 75 with the bass walking down under it: D, C#, B, F#, G, then the odd one
# (B flat) and home by A.

def decent_times():
    fall = 'D+A/C# Bm+F# G Bb+A'
    f2 = fall + ' ' + fall
    amble = '%14 1 . 3 4 -:2 3 4 1 . 3 4 -:2 %11 4 3'
    lazy = '%13 k . . h s . h . . k k . s . h .'
    lazy2 = '%13 k . . h s . h k . k . h s . h h'
    b_ = ['R:6 R:2 R:6 <:2', 'R:6 R:2 R:4 R:2 <:2', 'R:6 5_:2 R:4 5:4', 'R:6 R:2 R:4 R:2 5_:2']
    ve = ('@chip %15 F#5:6 ~E5:6 -:4 | -:2 D5:2 D5:2 D5:2 C#5:2 C#5:2 A#4:4 | B4:6 ~G4:6 -:4 | -:2 D5:2 D5:2 F5:2 E5:2 C#5:2 A4:4 |'
          ' F#5:6 ~A5:6 -:4 | -:2 D5:2 D5:2 F#5:2 C#5:2 C#5:2 A#4:4 | B4:6 ~D5:6 -:4 | -:2 F5:2 F5:2 D5:2 E5:2 C#5:2 A4:4')
    verse = Sec('verse', f2, ve, '@ring ' + pick(f2, amble, 'E2'), bass(f2, b_, 'E2'), '.:56 %12 s . s . t . t . ' + rep(lazy + ' ' + lazy2, 1) + ' ' + lazy + ' %13 k . . h s . h k s . s . T . t .')
    cc = 'D+A Bm+G D+A Bm+G D+A Bm+G Bm+F# G+A'
    #    de-cent times                    de-cent times ...
    co = ('F#5:3 A5:3 F#5:2 ~E5:6 -:2 | D5:3 F#5:3 D5:2 ~B4:6 -:2 | F#5:3 A5:3 B5:2 ~A5:4 E5:4 | D5:2 E5:2 F#5:2 D5:2 G5:6 -:2 |'
          ' F#5:3 A5:3 F#5:2 ~E5:6 -:2 | D5:3 F#5:3 A5:2 ~G5:6 -:2 | F#5:4 D5:4 C#5:4 F#5:4 | G5:4 F#5:2 G5:2 A5:4 ~E5:4')
    chorus = Sec('chorus', cc, '@chip ' + co, strum(cc, '%13 D . . u D . u u D . . u D . u .', 'E2'), bass(cc, ['R:3 R:3 R:2 R:3 R:3 R:2'], 'E2'),
                 '%14 x . h . S . h k . k h . S . h . ' + rep('%14 k . h . S . h k . k h . S . h .', 6) + ' %14 k . h . S . h k S . S . T T t t')
    return make('Decent Times', [(12, 12)], ['chip', 'ring', 'bass', 'drums'], [verse, chorus], loop=0, mvol=0x7F, echo=(0x1C, 0x30, 3))


# ---------------------------------------------------------------------------
# 10 podium - "The Old A-Frame" (after Barenaked Ladies, "The Old
# Apartment"). B flat at 80: B flat and F for half a bar each, a bar of E
# flat, eight syllables a bar and seven to answer. Then the questions: three
# short ones, and one that won't stop. The door first,
# then the questions, and the brass has its say when everybody's out of breath.

def the_old_a_frame():
    loop = 'Bb+F Eb Bb+F Eb'
    c2 = loop + ' ' + loop
    # broke in-to the old A-frame lodge / this is where we used to sleep
    a1 = 'D5:2 D5:2 C5:2 Bb4:2 C5:2 C5:2 F5:2 C5:2 | Eb5:2 D5:2 C5:2 Bb4:2 C5:2 Bb4:2 G4:2 -:2'
    a2 = 'D5:2 D5:2 F5:4 C5:2 C5:2 F5:2 A5:2 | G5:2 F5:2 Eb5:2 D5:2 Eb5:2 C5:2 Bb4:2 -:2'
    drv = '%15 k . h . S . h . k k h . S . h .'
    drv2 = '%15 k . h . S . h k . k h . S . S S'
    # the guitar: one hit, then the scratch
    hit = '%15 D . . u D . u u D . . u D . u u'
    eight = lambda c: bass(c, ['R . R . R . R . R . R . R . < .', 'R . R . R . R . R . R . 5 . 5 .'], 'E2')
    st = lambda c: strum(c, hit, 'E2')
    jab = lambda c: strum(c, ['%15 D:3 D -:4 D:3 D -:4', '%15 D:3 D -:4 D:2 D:2 d d D:2'], 'E2', 'crunch')
    fan = Sec('door', loop, '@chip %15 ' + a1 + ' | ' + a2, jab(loop), eight(loop), '%15 x . h . S . h . k k h . S . h . ' + drv + ' ' + drv + ' %15 k . h . S . S S S . S . T T t t')
    verse = Sec('verse', c2, '@chip %15 ' + ' | '.join((a1, a2, a1, a2)), st(c2), eight(c2),
                '%15 x . h . S . h . k k h . S . h . ' + drv2 + ' ' + rep(drv + ' ' + drv2, 3))
    cc = 'Gm+F Eb Gm+F Eb Gm+F Eb Bb+F Eb'
    # why did you paint the porch? / why did you mow the moss? / why did you ... (and then all in one breath)
    why = ('Bb4:2 Bb4 Bb4 D5:4 ~C5:2 A4:4 -:2 | Bb4:2 Bb4 Bb4 Eb5:4 ~D5:2 Bb4:4 -:2 |'
           ' G5:2 G5 G5 F5:2 D5:2 F5:2 F5 F5 C5:2 D5:2 | Eb5:2 Eb5 Eb5 G5:2 F5:2 Eb5:2 F5:2 G5:4 |'
           ' Bb4:2 Bb4 Bb4 G5:4 ~F5:2 C5:4 -:2 | Bb4:2 Bb4 Bb4 Eb5:4 ~F5:2 G5:4 -:2 |'
           ' Bb5:2 Bb5 Bb5 A5:2 F5:2 A5:2 A5 A5 F5:2 C5:2 | Eb5:2 D5:2 C5:2 Bb4:2 C5:2 D5:2 Bb4:2 -:2')
    chorus = Sec('chorus', cc, '@chip ' + why, strum(cc, ['%15 D:4 -:4 D:4 -:4', '%15 D:4 -:4 D:2 D:2 -:4'] * 2 + ['D . D . d . D . D . D . d . D D'] * 4, 'E2', 'crunch'), bass(cc, ['R . R . 8 . R . R . R . 8 . < .'], 'E2'),
                 '%15 x . h . S . h . k k h . S . h H ' + rep('%15 k . h . S . h . k k h . S . h .', 5) + ' ' + drv + ' k . h . S . S S S . S . T T t t')
    ck = 'Gm+F Bb+Eb Eb+F Bb+Eb'
    brk = Sec('hole in the door', ck, '@brass %15 D5:4 ~G5:4 ~F5:4 C5:4 | D5:4 F5:4 ~Eb5:8 | G5:4 Bb5:4 ~A5:4 F5:4 | F5:4 D5:4 ~Eb5:4 -:4',
              '@ring ' + pick(ck, '%15 1 3 4 5 6 5 4 3 1 3 4 5 6 5 4 5', 'E2'), bass(ck, ['R:8 R:8'], 'E2'),
              '%13 x . . . r . . . k . . . r . . . k . . . r . . . k . . . r . . . k . . . r . . . k . . . r . . . %14 s . s . s . s . %15 S S S S T T t t')
    return make('The Old A-Frame', [(11, 11)], ['chip', 'strum', 'bassp', 'drums'], [fan, chorus, verse, chorus, brk], loop=0, mvol=0x7F, swell=0x40,
                echo=(0x18, 0x24, 3))


# ---------------------------------------------------------------------------
# 11 credits - "Brief Chapter" (after Mother Mother, "Grief Chapter"). C at
# 139 for the photo album: C C F G, twice, and then the bass goes down the
# cellar stairs a half step at a time, A G# G F# F, with everyone looking
# down after it, and comes up smiling. A piano first, then the whole porch.

def brief_chapter():
    va = 'C C F G C C F G'
    vd = 'Am E/G# Am/G F#dim F Fm C C'
    pn = ['%14 1 . 3 . 4 . 3 . 5 . 3 . 4 . 3 .', '%14 1 . 3 . 4 . 3 . 5 . 4 . 3 . 4 .']
    t1 = ('E5:3 E5:3 D5:2 E5:2 G5:4 -:2 | E5:3 E5:3 D5:2 C5:4 -:4 | F5:3 F5:3 E5:2 F5:2 A5:4 ~G5:2 | ~D5:8 -:4 D5:2 D5:2 |'
          ' E5:3 E5:3 D5:2 E5:2 G5:4 -:2 | C6:3 B5:3 G5:2 E5:4 -:4 | F5:3 F5:3 E5:2 D5:2 C5:4 ~D5:2 | ~D5:8 -:4 D5:2 E5:2')
    t2 = ('A5:8 E5:4 C5:4 | G#5:8 E5:4 B4:4 | G5:8 E5:4 C5:4 | F#5:8 C5:4 A4:4 | F5:4 F5:2 E5:2 F5:4 A5:4 | Ab5:8 ~F5:4 C5:4 | G5:6 ~E5:6 -:4 |')
    t2a, t2b = t2 + ' -:16', t2 + ' -:4 C5:4 D5:4 E5:4'
    stairs = lambda c: bass(c, ['R:6 R:2 R:4 R:4'], 'E2')
    alone = Sec('piano', 'C C F G', '@high %14 ' + ' | '.join(t1.split(' | ')[:3] + ['~D5:8 -:8']), '@piano ' + pick('C C F G', pn, 'E2'), '.:64', '.:64')
    down = Sec('stairs', vd, '@high %14 ' + t2a, '@piano ' + pick(vd, pn, 'E2'), '%13 ' + stairs(vd),
               '.:64 ' + rep('%10 k . . . r . . . k . . . r . . .', 3) + ' %11 k . k . r . r . %13 s . s . s s s s')
    march = '%14 k . h . s . h . k . h k s . h .'
    march2 = '%14 k . h . s . h . k . h k s . s s'
    kit = '%14 x . h . s . h . k . h k s . h . ' + rep(march, 2) + ' ' + march2 + ' ' + rep(march, 3) + ' ' + march2
    st = 'D . . . D . u . D . u . D . u u'
    band = Sec('band', va, '@chip %15 ' + t1, strum(va, st, 'E2'), '%15 ' + bass(va, ['R:4 5_:4 R:4 5_:4', 'R:4 5_:4 R:4 5_:2 <:2'], 'E2'), kit)
    down2 = Sec('stairs2', vd, '@chip %15 ' + t2b, '@piano %15 ' + pick(vd, ['%15 1 . 3 4 5 . 4 3 1 . 3 4 5 . 4 3'], 'E2'), bass(vd, ['R . R . R . R . R . R . R . R .'], 'E2'), kit)
    cg = 'Gm Gm C/E C Gm Gm C/E G'
    br = Sec('clouds part', cg,
             '@ah %15 Bb4:4 D5:4 G5:8 | ~F5:4 ~D5:4 Bb4:8 | C5:4 E5:4 G5:8 | ~E5:12 -:4 | Bb4:4 D5:4 G5:4 Bb5:4 | ~A5:4 ~G5:4 D5:8 | E5:4 G5:4 C6:8 | ~B5:8 D5:4 E5:4',
             '@ring ' + pick(cg, '%15 1 3 4 5 6 5 4 3 1 3 4 5 6 5 4 5', 'E2'), bass(cg, ['R:12 5:4'], 'E2'),
             '%13 x . . . r . . . k . . . r . . . ' + rep('%13 k . . . r . . . k . . . r . . .', 5) + ' z . . . c . . . z . . . c . . . %14 s . s . s . s . %15 S S S S T T t t')
    porch = '%15 z . h . S . h . z . h z S . h c'
    pk = '%15 x . h . S . h . z . h z S . h H ' + rep(porch, 2) + ' z . h . S . h . H . . . S . S S ' + rep(porch, 3) + ' z . h . S . h . S . S . T T t t'
    allin = Sec('porch', va, '@chip %15 ' + t1, below(t1, va, 'C', 'ah', 14), bass(va, ['R . R . R . R . R . 5 . R . 8 .'], 'E2'), pk)
    down3 = Sec('stairs3', vd, '@chip ' + t2b, strum(vd, 'D . . u D . u . D . u . D . u u', 'E2'), bass(vd, ['R . R . R . R . R . R . R . R .'], 'E2'), pk)
    ce = 'F Fm C C'
    end = Sec('home', ce, '@high %14 A5:6 ~G5:2 F5:8 | Ab5:6 ~G5:2 F5:4 C5:4 | E5:6 ~D5:2 ~C5:8 | -:16', '@piano ' + pick(ce, ['%13 1 . 3 . 4 . 5 . 6 . 5 . 4 . 3 .'], 'E2'),
              '%12 ' + bass(ce, 'R:16', 'E2'), '%12 x:16 %9 r:16 r:16 r:8 r:8')
    return make('Brief Chapter', [(7, 6)], ['high', 'piano', 'bass', 'drums'], [alone, down, band, down2, br, allin, down3, end], loop=0, mvol=0x7F,
                echo=(0x20, 0x34, 3))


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
    return [wheat_kin(), wagon_heel(), el_birdio(), the_arrows_are_dead(), smoke_free(), high_and_not_dry(), hide_yo_flies(), o_freeze_lia(), too_pale(), decent_times(), the_old_a_frame(), brief_chapter()] + jingles()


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
