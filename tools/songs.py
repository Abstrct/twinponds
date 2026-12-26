"""The Twin Ponds soundtrack: twelve loops and three jingles. The key, the
speed, the chords, the groove and the way the backing is played follow the
song each one nods to, from the first bar, and within a few seconds each one
gets to the part everybody sings: when the notes come, how long they hang and
where the gaps are follow the singer, and then the tune takes a wrong turn.
You should almost recognise them. Every tune stands well ahead of its band.
(docs/MUSIC.md has the table.)

Four channels: lead (leans left), harmony (right), bass, drums; 16 steps to
the bar (12 where the song shuffles). Chords are written once per section and
the helpers below turn them into strums, picking and bass lines, so the
checks (python3 tools/songs.py) know what every melody note is sitting on."""
import re
from audio import Song, midi, nname, tokens, length, CHORD_INST, FRONT, NOTE, FPS_NOMINAL as FPS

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


def under(text, k=.72):
    """A channel at k of its written volume, so the tune sits on top of it."""
    return '%%%d ' % round(15 * k) + re.sub(r'%(\d+)', lambda m: '%%%d' % max(1, round(int(m.group(1)) * k)), text)


def make(name, tempos, insts, secs, loop=0, bar=16, front=False, **kw):
    """loop: the index of the section it goes back to. front: the tune well
    ahead of the band (louder voices for it, everything else held under)."""
    ch = [[x.ch[i] for x in secs] for i in range(4)]
    if front:
        ch = [[re.sub(r'@(%s)(?= )' % '|'.join(FRONT), r'@\1+', under(c) if i else c) for c in p] for i, p in enumerate(ch)]
        insts = [n + '+' * (n in FRONT) for n in insts]
    s = Song(name, tempos, insts, [' '.join(p) for p in ch],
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
# one call from a loon, straight into the chorus, then the verse over one
# guitar rocking from G to C and back every bar as the sun goes down.

def wheat_kin():
    g = lambda c: '@ring ' + pick(c, ['%13 1 %9 3 4 5 %12 3 %9 4 5 4 %13 1 %9 3 4 5 %12 3 %9 4 3 4', '%13 1 %9 3 4 5 %12 3 %9 4 5 4 %13 1 %9 3 5 4 %12 3 %9 4 5 4'], 'E2')
    lake = Sec('loon', 'G+C', '@loon %14 D5:3 ~G5:7 ~E5:6', g('G+C'), '.:16', '.:16')
    cc = 'D G C G D G C G'
    # WHEAT KIN ... and pret-ty things / let's just see what the morn-ing brings
    ch = ('D5:10 B4:4 A4:2 | A4:3 G4:7 -:6 | -:4 B4:3 B4:3 A4:2 B4:2 C5:2 | A4:4 A4:4 ~G4:6 -:2 |'
          ' D5:10 B4:4 A4:2 | A4:3 ~B4:2 ~D5:7 -:4 | -:4 C5:3 B4:3 A4:2 B4:2 A4:2 | ~G4:12 -:4')
    amb = '%11 k . h . r . h k k . k . r . h .'
    fill_ = '%11 k . h . r . . . r . . . r . . .'
    walk = ['R:6 R:2 5_:4 R:4']
    chorus = Sec('chorus', cc, '@chip %15 ' + ch, g(cc), '%13 ' + bass(cc, walk, 'E2'), rep(amb, 7) + ' ' + fill_)
    va = ' '.join(['G+C'] * 8)
    vv = ['R:6 R:2 R:6 <:2', 'R:6 R:2 R:4 R:2 <:2']
    # SUN-down in the par-is of the prair-ies / all their trea-sures bur-ied
    ve = ('-:1 A4:3 A4:3 - A4 ~G4:4 -:3 | -:4 B4:2 A4:2 A4 G4 A4:3 ~G4:3 | B4:4 ~A4:4 A4:3 G4:3 -:2 | -:4 B4:2 D5:3 D5 ~B4:5 A4 |'
          ' A4:3 -:2 A4:3 G4:4 -:4 | -:2 D5:4 B4:2 C5:2 A4:2 G4:4 | @loon %13 D5:3 ~G5:7 ~E5:6 | -:10 @chip %15 B4:2 C5:2 D5:2')
    verse = Sec('verse', va, '@chip %15 ' + ve, g(va), '%12 ' + bass(va, vv, 'E2'), rep('%10 k . . . r . . h k . k . r . h .', 8))
    return make('Wheat Kin', [(11, 12)], ['loon', 'ring', 'bass', 'drums'], [lake, chorus, verse], loop=1, front=True, mvol=0x7F, echo=(0x24, 0x40, 3))


# ---------------------------------------------------------------------------
# 1 menu - "Wagon Heel" (after "Wagon Wheel"). A major at 150, a bar each of
# A E F#m D, A E D D. A bar to breathe in, then the chorus twice: two lines
# that trot, always a little early, then one long HEY sitting down low. The
# second time it starts underneath. Then the fiddle.

def wagon_heel():
    loop = 'A E F#m D A E D D'
    boom = ['R:4 5_:4 R:4 5_:2 6_:2', 'R:4 5_:4 R:4 5_:4']
    trot = 'd . . . c . u . d . . . c . u u'
    train = '%12 z . g . %9 S . g . %12 z . g g %9 S . g .'
    fill_ = '%12 z . g . %9 S . g . %13 S . S S T T t t'
    pick_ = Sec('so', 'A', '-:12 @chip %15 A4:2 B4:2', strum('A', trot, 'E2'), bass('A', boom[:1], 'E2'), '%13 x . g . %9 S . g . %13 S . S S T T t t')
    l1 = 'C#5:4 B4:2 C#5:6 C#5:2 C#5:2 | C#5:3 B4:4 B4:3 -:2 ~B4:4 | '
    l2 = '~B4:2 -:2 A4:2 A4:2 C#5:4 C#5:4 | D5:3 B4:3 C#5:2 B4:2 A4:4 -:2 | '
    l3 = '-:2 A4:2 A4:4 A4:4 A4:2 A4:2 | A4:3 -:3 B4:4 B4:4 B4:2 | '
    l4 = '~B4:3 C#5:3 C#5:4 E5:4 C#5:2 | C#5:3 B4:3 C#5:2 B4:2 A4:4 -:2 | '
    hey = '-:4 ^3 F#4 ~G#4:3 ~A4:8 | .:16 | A4:4 G#4:2 G#4:4 ~F#4:6 | '
    beat = '%13 x . g . %9 S . g . %12 z . g g %9 S . g . ' + rep(train, 3) + ' %13 H . g . %9 S . g . %12 z . g g %9 S . g . ' + rep(train, 2) + ' ' + fill_
    ch = strum(loop, trot, 'E2')
    c1 = Sec('chorus', loop, '@chip %15 ' + l1 + l2 + hey + '-:12 A4:2 A4:2', ch, bass(loop, boom, 'E2'), beat)
    c2 = Sec('chorus2', loop, '@chip %15 ' + l3 + l4 + hey.replace('~F#4:6', '~B4:6') + '~A4:4 -:12', ch, bass(loop, boom, 'E2'), beat)
    brk = Sec('fiddle', loop,
              '@fiddle %15 E5:2 F#5:2 A5:4 E5:2 C#5:2 E5:4 | B4:2 C#5:2 E5:4 G#5:2 E5:2 B4:4 | C#5:2 E5:2 F#5:4 A5:2 F#5:2 E5:4 | D5:2 E5:2 F#5:2 A5:2 F#5:4 D5:4 |'
              ' C#6:4 A5:2 B5:2 C#6:2 B5:2 A5:4 | B5:4 G#5:2 E5:2 B5:4 A5:2 G#5:2 | F#5:2 A5:2 F#5:2 E5:2 D5:4 F#5:4 | A5:8 -:4 @chip A4:2 B4:2',
              ch, bass(loop, boom, 'E2'), rep('%12 z . g . %9 c . g . %12 z . g g %9 c . g .', 7) + ' ' + fill_)
    return make('Wagon Heel', [(6, 6)], ['chip', 'strum', 'bass', 'drums'], [pick_, c1, c2, brk], loop=1, front=True, mvol=0x7F, echo=(0x14, 0x20, 3))


# ---------------------------------------------------------------------------
# 2 badminton - "El Birdio" (after Weezer, "El Scorcho"). A flat at 75, half
# a bar of A flat and half of D flat, slouching. One bar of that and then the
# chorus: up, hang, and down to a long one; a mumble; the same again from below.
# A verse that talks and a room that yells back, and then it all goes double time.

def el_birdio():
    def slouch(bars):
        a = '%15 Ab3:3 -:2 %13 Eb4 ~F4:2 %15 Db4:3 - %13 Ab4:2 ~F4:2'
        b = '%15 Ab3:3 -:2 %13 Eb4 ~F4:2 %15 F4:2 ~Db4:2 ~Ab3:3 -'
        return '@ring ^3 ' + ' '.join((a, b)[i % 2] for i in range(bars))
    lurch2 = '%14 k . . h S . . k . k . h S . S S'
    yell = '%14 k . . h S . . k %15 H . . . S . s s'
    bv = ['R:3 R:1 R:2 5_:2 R:3 R:1 R:2 <:2']
    intro = Sec('intro', 'Ab+Db', '-:16', slouch(1), bass('Ab+Db', bv, 'Eb2'), '%14 x . . h S . . k k . . . S S T t')
    cc = 'Ab+Db Ab+Db Ab+Db Ab+Eb Ab+Db Ab+Db Ab+Eb Db+Ab'
    # five words: up, hang, and down to the long one; a mumble; then the same idea from underneath, and an answer
    ch = ('- C5 Db5 F5:4 Eb5 ~Db5 C5:6 - | Bb4:2 Ab4:3 - Ab4:2 Ab4 Bb4:2 Ab4:2 F4 Eb4:2 | -:3 Ab4:2 Ab4 Ab4:2 Bb4:3 C5:5 | ~C5:2 - Bb4:2 Bb4:2 Bb4 C5:2 Ab4:2 C5:3 - |'
          ' - C5 Db5 F5:4 ~Ab5:2 ~F5 C5:5 - | Bb4:2 Ab4:3 - Ab4:2 Ab4 Bb4:2 Ab4:2 Bb4 C5:2 | -:2 C5:2 Db5:2 Eb5:2 ~F5:4 ~G5:4 | ~Ab5:6 ~F5:4 ')
    roar = '%15 k . h . S . h k k . h . S . h .'
    drm = '%15 x . h . S . h k k . h . S . h . ' + rep(roar, 2) + ' k . h . S . h . H . . . S S T t ' + rep(roar, 2) + ' k . h . S . h . S . S . T T t t '
    st = lambda: strum(cc, 'D:3 D D:2 D:2 D:3 D D:2 D:2', 'Eb2', 'crunch')
    bb = lambda: bass(cc, ['R . R . R . R . R . R . R . < .'], 'Eb2')
    chorus = Sec('chorus', cc, '@chip %15 ' + ch + '-:6', st(), bb(), drm + 'x . . . S . . . k . . h S S t t')
    v = 'Ab+Db Ab+Db Ab+Db Ab+Db'
    # half talking, in bursts, and the room yells back
    mut = ('-:1 Eb5 Eb5 Eb5 Db5:2 C5 Db5 ~C5:2 -:6 | -:2 C5 C5 Db5:2 Eb5 F5 ~Eb5:2 -:6 | -:1 Eb5 Eb5 Eb5 Db5:2 C5 Db5 Eb5:2 C5:2 -:4 | -:2 C5 C5 Db5:2 C5 Ab4 Bb4:2 -:2 %15 ')
    v1 = Sec('verse', v, '@chip2 %15 ' + mut + '-:4', slouch(4), bass(v, bv, 'Eb2'), ' '.join((yell, yell, yell, lurch2)))
    cd = 'Ab Db Bbm Eb Ab Db Bbm Eb'
    fast = ('Eb5:4 Eb5:2 Ab5:4 Eb5:2 Ab5:4 | F5:4 F5:2 Ab5:4 F5:2 Db5:4 | Db5:4 Db5:2 F5:4 Db5:2 F5:4 | Eb5:4 G5:4 Bb5:4 G5:4 |'
            ' Ab5:4 Ab5:2 C6:4 Ab5:2 C6:4 | Bb5:4 Ab5:2 F5:4 Ab5:2 F5:4 | Db5:2 Db5:2 F5:2 Db5:2 Bb5:4 F5:4 | G5:4 Bb5:4 Eb5:8')
    punk = '%15 k . S . k k S . k . S . k k S .'
    gas = Sec('gas', cd, '@chip ' + fast, strum(cd, 'D . D . D . D . D . D . D . D .', 'Eb2', 'crunch'), bass(cd, 'R . R . R . R . R . R . R . R .', 'Eb2'),
              '*1 %15 x . S . k k S . k . S . k k S . ' + rep(punk, 6) + ' S . S S S . S S S S T T T t t t')
    chorus0 = Sec('chorus', cc, '@chip %15 ' + ch + '-:6', st(), bb(), '*0 ' + drm + 'x . . . S . . . k . . h S S t t')
    chorus2 = Sec('chorus again', cc, '@chip %15 ' + ch + '-:6', st(), bb(), drm + 'x . . . S . . . S S S S S S S S')
    return make('El Birdio', [(13, 11), (6, 6)], ['ring', 'ring', 'bassp', 'drums'], [intro, chorus0, v1, chorus2, gas], loop=1, front=True, mvol=0x7F, echo=(0x10, 0x18, 1))


# ---------------------------------------------------------------------------
# 3 archery - "The Arrows Are Dead" (after Flight of the Conchords,
# "Robots"). A minor at 139: one muted acoustic guitar and a robot reading
# out the news. The date, twice; then five syllables, said twice, then the
# explanation. The solo is in binary: arrows in the target, 1, 3, 7, 15.

def binary(rows, one, zero):
    return ' '.join((one if c == '1' else zero) + ':2' for r in rows for c in r)


def the_arrows_are_dead():
    hard = {'Am': '@strumm %15 A2:2', 'Dm': '@strumm %15 D3:2', 'C': '@strum %15 C3:2', 'E7': '@strum %15 E3:2'}
    low = {'Am': 'A3', 'Dm': 'D3', 'C': 'C3', 'E7': 'E3'}

    def muted(chords):
        return ' '.join('%s @pluck %%11 %s %s %%14 %s:2 %%11 %s %s %s @pluck %%11 %s %s %%14 %s:2 %%11 %s %%14 %s' % (
            hard[c], n, n, n, n, n, hard[c], n, n, n, n, n) for c in chords.split() for n in [low[c]])
    bot = '%15 k . h . c . h h k . k h c . h .'
    bot2 = '%15 k . h . c . h h k . k h c . r r'
    lb = lambda c: bass(c, ['R . 8 . . R 7 . R . . R 5 . 7 .'], 'C2')
    # the dis-tant fu-ture. the year two THOU-sand.
    intro = Sec('intro', 'Am C', '@robo %15 -:2 A4 A4:2 A4 A4 A4:3 -:6 | -:1 C5 C5:2 C5 C5:2 C5:2 C5:3 A4:2 A4:2', muted('Am C'), '.:16 ' + lb('C'), bot + ' ' + bot2)
    cc = 'Am Dm C Dm Am Dm C Am'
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
    return make('The Arrows Are Dead', [(7, 6)], ['robo', 'pluck', 'wow', 'drums'], [intro, chorus, verse, solo, twice], loop=1, front=True, mvol=0x7F, echo=(0x14, 0x24, 3))


# ---------------------------------------------------------------------------
# 4 fire - "Wish You Were Smoke-Free" (after Pink Floyd, "Wish You Were
# Here"). G major at 62. A guitar on a car radio: four notes up, then the
# chord, over and over. Then somebody in the room picks up a real one and
# bends a slow answer over it. Then the chorus: one long word, a gap, a lot of
# quick ones on two notes, and a sigh.

def smoke_free():
    up = 'D4 E4 G4:2 A4:2 B4:2 -:8'
    down = 'B4:2 A4:2 G4:2 E4:2 -:8'
    ans = '-:8 %15 G3:3 %11 G3:1 %15 G3:2 %12 G3:2'
    r4 = 'Em7 G Em7 G'
    hush = '.:16'
    walk = '@ring %15 ' + ' | '.join((up, down, up, down))
    intro = Sec('walk', r4, walk, '@radio ' + ' '.join([ans] * 4), '.:32 %10 E2:16 G2:16', ' '.join([hush] * 3) + ' .:8 %11 k . t . t . s .')
    # the second guitar over the walk: bend up to it, hang there, and come down in no hurry
    solo = ('@lead %15 -:6 ^2 A4:2 ~B4:2 ~D5:4 E5:2 | D5:4 -:2 B4:2 ~A4 ~G4:3 D5:4 | -:3 A4 ~B4:3 ~A4:2 -:2 B4 ~A4 ~G4:3 | .:5 -:3 E4:2 G4:2 ~A4:4')
    duo = ' '.join(x.replace('-:8', '@radio ' + ans[4:] + ' @ring %12') for x in (up, down, up, down))
    b_ = ['R:6 R:2 5:4 R:4']
    one = Sec('two guitars', r4, solo, '@ring %15 ' + duo, bass(r4, b_, 'E2'), '%11 k . t . s . t t k . k . s . t . ' + rep('%12 k . h . s . h h k . k . s . h .', 2) + ' k . h . s . h h k . k . s s t t')
    cv = 'C D/F# Am G D/F# C Am G'
    #  ... how I / WISH ... then the quick ones, all on two notes, and a sigh at the end of each
    ch = ('C5:3 B4 C5 ~B4:2 C5:2 B4:2 C5:2 B4:2 ~A4 | .:8 -:6 B4 D5 | E5:2 D5:2 E5 D5 E5:2 E5:2 G5:2 E5:2 D5 C5 | -:2 D5:2 D5:2 C5 D5:3 ~B4:4 -:2 |'
          ' -:2 D5:2 C5 D5:3 D5:2 F#5:2 D5 C5 -:2 | -:2 C5 D5 E5:3 D5 C5:4 D5:2 C5:2 | ~C5:5 -:3 B4:2 C5:4 B4:2 | D5:4 ~B4:8 -:4')
    st = ['%13 D . . u D . u u D . . u D . u .']
    slow = '%13 k . h . s . h h k . k . s . h .'
    chorus = Sec('chorus', cv, '@chip %15 ' + ch, strum(cv, st, 'E2'), '%15 ' + bass(cv, b_, 'E2'), '%12 x . . . s . . h k . k . s . h . ' + rep(slow, 6) + ' k . . . . . . . . . . . . . . .')
    return make('Wish You Were Smoke-Free', [(15, 14)], ['ring', 'radio', 'bass', 'drums'], [intro, one, chorus], loop=0, front=True, mvol=0x7F, echo=(0x20, 0x38, 3))


# ---------------------------------------------------------------------------
# 5 kite - "High and Not Dry" (after Radiohead, "High and Dry"). E major at
# 87, F#m11 A E E all the way through with the same two strings ringing on
# top. A bar of drums; two small steps up, a leap to the falsetto, and hold on,
# and again two bars later, and again.

def high_and_not_dry():
    loop = 'F#m7 A E E'
    low = ('F#2', 'A2', 'E2', 'E2')
    st = '@%s %%15 %s:2 @ring %%8 B4 E5 @%s %%13 %s @ring %%8 E5 @%s %%15 %s:2 @ring %%8 B4 E5 @%s %%15 %s @ring %%8 E5 @%s %%14 %s:2 @ring %%8 B4 E5'
    kinds = ('strumm', 'strum', 'strum', 'strum')

    def chime(n):
        return ' '.join(st % ((k, r) * 5) for _ in range(n) for k, r in zip(kinds, low))
    kit = '%14 k . h g s . h k g k h g s . h g'
    kit2 = '%14 k . h g s . h k g k h g s . s s'
    b1 = ['R:6 R:2 -:2 R:2 5:4', 'R:6 R:2 -:2 R:2 5:4', 'R:6 R:2 -:2 R:2 5_:4', 'R:6 R:2 R:2 R:2 5_:2 w:2']
    intro = Sec('drums', 'E', '-:12 @high %15 A4:2 B4:2', st % (('strum', 'E2') * 5), '.:16', '%14 x . h g s . h k g k h g s . s s')
    # two little steps, the leap, and hold it; every other bar, until it goes somewhere else
    p1 = 'B4:3 ~F#5 ~G#5:12 | .:9 ~F#5:3 A4:2 B4:2 | B4:3 ~F#5 ~G#5:12 | .:7 ~F#5:5 A4:2 B4:2'
    p2 = 'B4:3 ~F#5 ~G#5:12 | .:9 ~F#5:3 A4:2 B4:2 | B4:3 ~F#5 ~G#5:4 ~A5:4 ~B5:4 | .:6 ~G#5:4 ~E5:6'
    p3 = 'B4:3 ~F#5 ~G#5:12 | .:9 ~F#5:3 A4:2 B4:2 | B4:3 ~F#5 ~G#5:6 ~A5:3 ~G#5:3 | ~E5:9 -:3 A4:2 B4:2'
    cc = loop + ' ' + loop
    first = '%14 x . h g s . h k g k h g s . h g '
    chorus = Sec('chorus', cc, '@high %15 ' + p1 + ' | ' + p2, chime(2), '%15 ' + bass(cc, b1, 'E2'), first + rep(kit, 2) + ' ' + kit2 + ' ' + rep(kit, 3) + ' ' + kit2)
    # and down low, every line starts late and slides off its own end
    ve = ('-:4 E5:2 C#5:2 C#5 C#5 ~B4:6 | -:4 E5:2 C#5:2 C#5 ~A4:3 -:4 | -:2 A4:2 ~G#4:8 -:4 | -:16 |'
          ' -:4 E5:2 C#5:4 ~B4:2 ~A4:4 | -:4 E5:2 C#5:2 B4:2 ~C#5:2 ~A4:4 | -:2 B4:2 ~G#4:8 -:4 | -:12 @high %15 A4:2 B4:2')
    verse = Sec('verse', cc, '@chip2 %15 ' + ve, chime(2), bass(cc, b1, 'E2'), rep(kit, 3) + ' ' + kit2 + ' ' + rep(kit, 3) + ' ' + kit2)
    last = Sec('chorus again', loop, '@high %15 ' + p3, chime(1), bass(loop, b1, 'E2'), rep(kit, 3) + ' k . h . S . S S T . T t t t s s')
    return make('High and Not Dry', [(10, 11)], ['high', 'ring', 'bass', 'drums'], [intro, chorus, verse, last], loop=1, front=True, mvol=0x7F, echo=(0x20, 0x38, 3))


# ---------------------------------------------------------------------------
# 6 penny - "Hide Yo Flies" (after the Bed Intruder Song). G minor at 150,
# claps on three, Gm Gm Cm Dm. Three notes down, three notes up, three notes
# down, three notes up, and then everybody out here.

def hide_yo_flies():
    loop = 'Gm Gm Cm Dm'
    c2 = loop + ' ' + loop
    pad = ['G3 Bb3 D4 G4', 'G3 Bb3 D4 G4', 'G3 C4 Eb4 G4', 'A3 D4 F4 A4']
    pf = '%13 1 . 3 . 4 . 3 . 2 . 3 . 4 . 3 .'
    trap = '%15 k . h . h . h k c . h . k . h h'
    trap2 = '%15 k . h . h . h k c . h . c h h h'
    bl = ['R:6 R:2 -:2 R:2 8:2 R:2', 'R:6 R:2 -:2 R:2 5:2 <:2']
    # down three, up three; down three, up three; and one long tangle for everybody out here
    kids = 'C5:2 Bb4:3 G4:3 C5:3 Eb5:2 D5:3'
    wife = 'C5:2 Bb4:3 G4:3 C5:3 F5:2 ~D5:3'
    hide = kids + ' | ' + wife + ' | C5:2 Bb4:3 G4:3 -:2 G4 G4 Bb4:2 C5:2 | D5 D5 D5 C5 D5 D5 C5 A4 F4:2 A4 ~G4:3 -:2'
    hide2 = kids + ' | ' + wife + ' | Eb5:2 D5:3 C5:3 -:2 C5 C5 Eb5:2 G5:2 | F5 F5 F5 D5 F5 F5 D5 C5 A4:2 C5 ~D5:3 -:2'
    intro = Sec('intro', 'Gm Dm', '@tune %15 ^0 -:5 Bb4:2 C5 D5:8 | C5:4 Bb4:4 A4:2 C5 ~A4:3 -:2', '@piano ' + fig([pad[0], pad[3]], pf),
                '.:16 D2:4 -:4 D2:2 D2:2 F2:2 F#2:2', '%15 k . . . . . . . c . . . . . . . k . . . c . . . c . c . c c c c')
    hook = Sec('hook', c2, '@chip %15 ^0 ' + hide + ' | ' + hide2, '@piano ' + fig(pad * 2, pf), bass(c2, bl, 'D2'),
               '%15 x . h . h . h k c . h . k . h h ' + trap + ' ' + trap + ' ' + trap2 + ' ' + rep(trap, 3) + ' ' + trap2)
    v = ('Bb4:5 -:3 C5:2 Bb4:2 G4:2 -:2 | Bb4:5 -:3 C5:2 Bb4:3 ~G4:3 | Eb5:2 D5:2 C5:3 Bb4 ~G4:4 -:4 | A4:2 A4:2 D5:3 C5:3 ~A4:4 -:2')
    verse = Sec('verse', c2, '@tune ' + v + ' | ' + v.replace('Bb4:5 -:3 C5:2 Bb4:3 ~G4:3', 'D5:5 -:3 F5:2 D5:3 ~Bb4:3'), '@piano ' + fig(pad * 2, pf), bass(c2, bl, 'D2'),
                rep(trap, 3) + ' ' + trap2 + ' ' + rep(trap, 3) + ' ' + trap2)
    cc = 'Eb Dm Cm Gm Eb Dm Cm F'
    conf = ('Eb5:2 Bb4:3 C5 D5:4 G5:3 ~F5:3 | D5:3 Bb4:2 C5:3 A4:4 A4:2 -:2 | Eb5:2 Eb5:2 F5:2 G5:2 ~F5 ~Eb5 ~C5:2 Eb5:4 | D5:6 ~Bb4:2 G4:4 -:4 |'
            ' Eb5:2 Bb4:3 C5 D5:4 G5:3 ~Bb5:3 | A5:3 F5:2 G5:3 D5:4 D5:2 -:2 | Eb5:2 Eb5:2 F5:2 G5:2 ~Bb5 ~G5 ~Eb5:2 C5:4 | F5 F5 F5 F5 A5 A5 A5 A5 C6 ~Bb5 ~A5 ~F5 C5:4')
    four = '%15 k . o . c . o . k . o . c . o .'
    chorus = Sec('chorus', cc, '@tune ' + conf, '@stab ' + fig(['Eb3 G3 Bb3 Eb4', 'D3 F3 A3 D4', 'C3 Eb3 G3 C4', 'D3 G3 Bb3 D4', 'Eb3 G3 Bb3 Eb4', 'D3 F3 A3 D4', 'C3 Eb3 G3 C4', 'C3 F3 A3 C4'],
                                                              '%13 . . 4 . . . 3 . . . 4 . . . 2 3'), bass(cc, ['R . R . 8 . R . R . R . 8 . 5 .'], 'C2'),
                 '%15 x . o . c . o . k . o . c . o . ' + rep(four, 6) + ' k . o . c . o . c . c . c c c c')
    return make('Hide Yo Flies', [(6, 6)], ['tune', 'piano', 'wow', 'drums'], [intro, hook, verse, hook, chorus], loop=1, front=True, mvol=0x7F, echo=(0x18, 0x28, 3))


# ---------------------------------------------------------------------------
# 7 dive - "O-Freeze-Lia" (after The Lumineers, "Ophelia"). F major at 75, half
# a bar each of Dm and B flat and a whole one of F. Boots on the beat, both
# hands of a pub piano between them; one long OH that comes in late, two steps
# down onto the boot for the name, then the story.

def o_freeze_lia():
    loop = 'Dm+Bb F Dm+Bb F'
    df = '@block %15 F3 @honky %14 A4 - @block %15 F3 @honky %14 F4 - A4:2 @block %15 A#3 @honky %14 A#4 - @block %15 A#3 @honky %14 F4 - A#4:2'
    ff = '@block %15 F3 @honky %14 C5 - @block %15 F3 @honky %14 A4 - C5:2 @block %15 F3 @honky %14 D5 - @block %15 F3 @honky %14 C5 - A4 F4'
    df = df.replace('A#', 'Bb')
    p = lambda n: ' '.join([df, ff] * n)
    b = lambda c: bass(c, ['R:4 R:4 R:4 R:4', 'R:4 5_:4 R:4 5_:2 <:2'], 'E2')
    stomp = '%15 z . h . c . h z z . h . c . h .'
    stomp2 = '%15 z . h . c . h z z . h . c . c c'
    intro = Sec('intro', 'F', '-:16', ff, 'F2:4 C2:4 F2:4 F2:4', stomp2)
    # OH -     o - FREEZE - lia: in late, held, two steps down, and it lands on the boot
    ch = ('-:6 F5:6 D5:4 | C5:5 -:7 A4:2 C5:2 | D5:2 D5:2 C5:3 C5:3 A4:2 D5:4 | C5:4 ~A4:4 -:8 |'
          ' -:6 F5:6 D5:4 | C5:5 -:7 A4:2 C5:2 | D5:2 D5:2 C5:2 D5:3 F5:5 D5:2 | F5:3 ~G5:2 ~A5:5 -:6')
    c2 = loop + ' ' + loop
    roar = '%15 z . h . S . h z z . h . S . h .'
    hey = '%15 z . h . S . h z H . . . S . S S'
    big = Sec('chorus', c2, '@chip %15 ' + ch, p(4), b(c2), '%15 x . h . S . h z z . h . S . h . ' + rep(roar, 2) + ' ' + hey + ' ' + rep(roar, 3) + ' ' + hey)
    # I ...... I ...... (and the room goes up at the end of it) when I was colder
    ve = ('-:6 D5:6 ~C5 ~A4:3 | .:2 -:9 F5 ~G5:2 ~A5:2 | -:5 D5:7 ~C5 ~A4:3 | .:2 -:14 | D5:4 C5:4 A4:4 -:2 C5:2 | D5:5 -:5 A4:2 C5:2 D5:2 |'
          ' D5:4 C5:4 A4:3 -:3 C5:2 | D5:4 ~F5:6 -:6')
    verse = Sec('verse', c2, '@chip2 %15 ' + ve, p(4), b(c2), rep(stomp, 3) + ' ' + stomp2 + ' ' + rep(stomp, 3) + ' z . h . c . h . %13 s . s . s s s s')
    cs = 'F+Bb F+C F+Bb F'
    brk = Sec('break', cs, '@harp %15 A5:4 F5:4 D5:4 F5:4 | A5:4 F5:4 G5:4 E5:4 | F5:8 D5:4 F5:4 | C5:8 -:8',
              '@block ' + ' '.join('%%15 -:2 %s:2 -:2 %s:2 -:2 %s:2 -:2 %s:2' % t for t in (('F3', 'F3', 'Bb3', 'Bb3'), ('F3', 'F3', 'C4', 'C4'), ('F3', 'F3', 'Bb3', 'Bb3'), ('F3', 'F3', 'F3', 'F3'))),
              b(cs), '%15 z . . . z . . . z . . . z . . . ' + stomp + ' ' + stomp + ' z . z . z . z . %13 s . s . %15 S S S S')
    return make('O-Freeze-Lia', [(12, 12)], ['chip', 'block', 'bass', 'drums'], [intro, big, verse, big, brk], loop=1, front=True, mvol=0x7F, echo=(0x18, 0x28, 3))


# ---------------------------------------------------------------------------
# 8 sunscreen - "Too Pale for Everyone" (after "She's Too Good for Everyone",
# a comedy song by Break). B major at 130, three chords, one acoustic guitar
# and a very sincere young man who mostly has the one note: B E B F#, a bar each.

def too_pale():
    loop = 'B E B F#'
    c2 = loop + ' ' + loop
    st = '%14 D . . . D . u . . u D . D . u .'
    b_ = ['R:6 R:2 5_:4 R:4', 'R:6 R:2 5_:4 5_:4']
    soft = '%12 k . j . r . j . k k j . r . j .'
    kit = '%14 k . h . s . h . k k h . s . h .'
    intro = Sec('intro', 'B F#', '-:16 | -:16', strum('B F#', st, 'E2'), '.:16 ' + bass('F#', 'R:6 R:2 5_:4 R:4', 'E2'), '.:16 ' + soft)
    # too pale for ev-ery-one: nearly all of it on one note, very sincerely
    hook = ('F#4:2 -:3 F#4:3 -:2 F#4:2 F#4:4 | -:4 G#4:4 A#4 ~B4:5 -:2 | F#4:2 -:6 F#4:3 ~F4 ~F#4:4 | G#4 ~A#4:6 - A#4:3 G#4:3 -:2 |'
            ' D#4:3 -:3 F#4:3 -:3 F#4:2 F#4:2 | -:4 G#4:4 B4:4 ~D#5:4 | F#4:2 F#4:2 G#4:2 B4:2 D#5:6 -:2 | ~C#5:10 -:6')
    chorus = Sec('chorus', c2, '@chip %15 ' + hook, strum(c2, st, 'E2'), bass(c2, b_, 'E2'), rep(soft, 7) + ' %12 k . j . r . r . %13 s . s . t . t .')
    ve = ('B4 B4 B4:2 B4:2 A#4:2 B4:3 -:5 | B4 B4 B4:2 C#5:2 B4:2 G#4:3 -:5 | F#4 F#4 F#4:2 B4:2 B4:2 D#5:3 ~C#5:2 -:3 | C#5:2 B4:2 A#4:2 ~F#4:6 -:4 |'
          ' B4 B4 B4:2 B4:2 A#4:2 B4:3 -:5 | B4 B4 B4:2 C#5:2 D#5:2 E5:3 -:5 | D#5 D#5 D#5:2 C#5:2 B4:2 D#5:3 ~B4:2 -:3 | C#5:4 F#5:8 -:4')
    verse = Sec('verse', c2, '@chip %15 ' + ve, strum(c2, '%15 D . u . D . u u . u D . D . u u', 'E2'), bass(c2, ['R . R . R . R . R . R . 5 . R .', 'R . R . R . R . R . R . 5 . < .'], 'E2'),
                '%15 x . h . S . h . k k h . S . h . ' + rep(kit, 6) + ' %15 k . h . S . h . S . S . T T t t')
    cs = 'B E B F#'
    stop = Sec('not me', cs, 'D#5:4 C#5:4 ~B4:4 -:4 | -:4 G#4:4 ~E4:4 -:4 | @high D#5:4 E5:4 ~F#5:8 | ~G#5:4 ~F#5:8 -:4',
               strum('B E', '%14 D:4 D:4 D:4 -:4', 'E2') + ' ' + strum('B F#', '%10 D . . . . . . . D . . . . . . .', 'E2'), 'B2:12 -:4 E2:12 -:4 B2:16 F#2:16',
               '%13 k . . . r . . . . . . . . . r . . . . . r . . . . . . . . . . . ' + '.:24 %12 s . s . s s s s')
    return make('Too Pale for Everyone', [(7, 7)], ['chip', 'strum', 'bass', 'drums'], [intro, chorus, verse, chorus, stop], loop=1, front=True, mvol=0x7F, echo=(0x14, 0x24, 3))


# ---------------------------------------------------------------------------
# 9 standings - "Decent Times" (after Marcy Playground, "Good Times"). D at
# 75. The chorus slides up into every note, falls off it, and then climbs a
# step at a time (D A, G F#, twice; Bm F#, G). The verse comes down the stairs
# with the bass under it: D, C#, B, F#, G, then the odd one (B flat) and home by A.

def decent_times():
    amble = '%14 1 . 3 4 -:2 3 4 1 . 3 4 -:2 %11 4 3'
    lazy = '%13 k . . h s . h . . k k . s . h .'
    lazy2 = '%13 k . . h s . h k . k . h s . h h'
    b_ = ['R:6 R:2 R:6 <:2', 'R:6 R:2 R:4 R:2 <:2', 'R:6 5_:2 R:4 5:4', 'R:6 R:2 R:4 R:2 5_:2']
    cc = 'D+A G+F# D+A G+F# Bm+F# G D+A Bm+G'
    # good times: over the top and down, a shrug; again; and then every one a step higher than the last
    co = ('^2 G4 ~A4:2 F#4:3 ~E4:2 E4:5 D4:3 | .:4 -:4 E4:4 ~F#4:4 | G4 ~A4:2 - F#4:3 ~E4 E4:5 D4:3 | .:4 -:5 E4:4 ~D4:2 E4 |'
          ' ~F#4:5 - G#4:2 ~A#4:6 -:2 | A4 ~B4:4 - C#5 ~D5:7 F#5:2 | .:4 ~E5:3 ~D5:5 -:4 | B4:4 A4:2 F#4:2 G4:6 -:2')
    amb = lambda c: strum(c, '%13 D . . u D . u u D . . u D . u .', 'E2')
    chorus = Sec('chorus', cc, '@chip %15 ' + co, amb(cc), bass(cc, ['R:3 R:3 R:2 R:3 R:3 R:2'], 'E2'),
                 '%14 x . h . S . h k . k h . S . h . ' + rep('%14 k . h . S . h k . k h . S . h .', 6) + ' %14 k . h . S . h k S . S . T T t t')
    fall = 'D+A/C# Bm+F# G Bb+A'
    f2 = fall + ' ' + fall
    # one line down the stairs, a flat one, and home; then again, late, and not quite
    ve = ('@chip2 %15 -:2 D5:2 C#5:2 B4:2 G#4:2 B4:2 F#4:4 | -:5 F#4:2 F#4:2 F#4:2 F#4:3 - E4 | ~D4:7 -:9 | -:5 A4:3 D5:2 B4 ~D5 C#5:2 B4:2 |'
          ' A4 ~B4:3 F#4:5 -:3 C#4:2 D4 E4 | F#4:6 E4:3 ~D4:4 -:3 | -:4 E4:2 F#4:2 A4:4 ~B4:4 | Bb4:6 ~A4:6 -:4')
    verse = Sec('verse', f2, ve, '@ring ' + pick(f2, amble, 'E2'), bass(f2, b_, 'E2'), lazy + ' ' + lazy2 + ' ' + lazy + ' ' + lazy2 + ' ' + lazy + ' ' + lazy2 + ' ' + lazy + ' %13 k . . h s . h k s . s . T . t .')
    door = Sec('in', 'D+A', '-:16', '@ring ' + pick('D+A', amble, 'E2'), bass('D+A', b_, 'E2'), '.:8 %12 s . s . t . t .')
    return make('Decent Times', [(12, 12)], ['chip', 'ring', 'bass', 'drums'], [door, chorus, verse], loop=1, front=True, mvol=0x7F, echo=(0x1C, 0x30, 3))


# ---------------------------------------------------------------------------
# 10 podium - "The Old A-Frame" (after Barenaked Ladies, "The Old
# Apartment"). B flat at 80: B flat and F for half a bar each, a bar of E
# flat. One bar of words, one bar of band, all the way down the hall. Then the
# questions: two short ones with a hole after each, and one that won't stop.
# The brass has its say when everybody's out of breath.

def the_old_a_frame():
    loop = 'Bb+F Eb Bb+F Eb'
    c2 = loop + ' ' + loop
    # one bar of words, one bar of band
    l1 = 'D5:2 D5:2 C5:2 C5 C5 ~D5:3 C5:2 Bb4:3 | -:16'
    l2 = 'D5 Eb5 F5:2 F5:2 C5 C#5 Bb4:7 - | -:16'
    l4 = 'C#5 Eb5 F5:2 F5:2 C5 C5 D5:2 ~F5:5 - | -:16'
    l3 = 'D5:2 D5:2 C5:2 C5 C5 ~D5:3 F5:2 D5:3 | -:16'
    drv = '%15 k . h . S . h . k k h . S . h .'
    drv2 = '%15 k . h . S . h k . k h . S . S S'
    hit = '%15 D . . u D . u u D . . u D . u u'
    eight = lambda c: bass(c, ['R . R . R . R . R . R . R . < .', 'R . R . R . R . R . R . 5 . 5 .'], 'E2')
    st = lambda c: strum(c, hit, 'E2')
    jab = lambda c: strum(c, ['%15 D:3 D -:4 D:3 D -:4', '%15 D:3 D -:4 D:2 D:2 d d D:2'], 'E2', 'crunch')
    fan = Sec('door', loop, '@chip %15 ' + l1 + ' | ' + l2, jab(loop), eight(loop), '%15 x . h . S . h . k k h . S . h . ' + drv2 + ' ' + drv + ' %15 k . h . S . S S S . S . T T t t')
    verse = Sec('verse', loop, '@chip %15 ' + l3 + ' | ' + l4, st(loop), eight(loop), '%15 x . h . S . h . k k h . S . h . ' + drv2 + ' ' + drv + ' ' + drv2)
    cc = 'Gm+F Eb Gm+F Eb Gm+F Eb Bb+F Eb'
    # WHY did you ... / WHY did you ... / and one that forgets to stop, all the way back to the first line
    why = ('C5 ~D5:3 ~C5 Bb4:3 -:2 Bb4:5 - | -:16 | C5 ~D5:3 ~C5:4 C5 ~D5 Bb4:4 G4:2 | -:16 | C5 ~Eb5:3 ~C5:3 - C5:2 C5:2 C5:4 |'
           ' C5:2 Bb4:2 Bb4:2 C5:2 Eb5:4 ~D5:2 Bb4:2 | ' + l2.replace('| -:16', '| -:8 Bb4:2 C5:2 D5:4'))
    chorus = Sec('chorus', cc, '@chip %15 ' + why, strum(cc, ['%15 D:4 -:4 D:4 -:4', '%15 D:4 -:4 D:2 D:2 -:4'] * 2 + ['D . D . d . D . D . D . d . D D'] * 4, 'E2', 'crunch'), bass(cc, ['R . R . 8 . R . R . R . 8 . < .'], 'E2'),
                 '%15 x . h . S . h . k k h . S . h H ' + rep('%15 k . h . S . h . k k h . S . h .', 5) + ' ' + drv + ' k . h . S . S S S . S . T T t t')
    ck = 'Gm+F Bb+Eb Eb+F Bb+Eb'
    brk = Sec('hole in the door', ck, '@brass %15 D5:4 ~G5:4 ~F5:4 C5:4 | D5:4 F5:4 ~Eb5:8 | G5:4 Bb5:4 ~A5:4 F5:4 | F5:4 D5:4 ~Eb5:4 -:4',
              '@ring ' + pick(ck, '%15 1 3 4 5 6 5 4 3 1 3 4 5 6 5 4 5', 'E2'), bass(ck, ['R:8 R:8'], 'E2'),
              '%13 x . . . r . . . k . . . r . . . k . . . r . . . k . . . r . . . k . . . r . . . k . . . r . . . %14 s . s . s . s . %15 S S S S T T t t')
    return make('The Old A-Frame', [(11, 11)], ['chip', 'strum', 'bassp', 'drums'], [fan, verse, chorus, verse, chorus, brk], loop=0, front=True, mvol=0x7F, swell=0x40, echo=(0x18, 0x24, 3))


# ---------------------------------------------------------------------------
# 11 credits - "Brief Chapter" (after Mother Mother, "Grief Chapter"). C at
# 139 for the photo album: F G C C, twice, and then the bass goes down the
# cellar stairs a half step at a time, A G# G F# F, and comes up smiling. The
# tune sighs twice, runs up the scale and tips over the top. A piano first, then
# the whole porch.

def brief_chapter():
    va = 'F G C C F G C C'
    vd = 'Am E/G# Am/G F#dim F Fm C C'
    pn = ['%14 1 . 3 . 4 . 3 . 5 . 3 . 4 . 3 .', '%14 1 . 3 . 4 . 3 . 5 . 4 . 3 . 4 .']
    # a sigh, another, then the run up the scale and off the top of it
    run = '-:4 C5:4 B4:4 ~Bb4:2 - G4 | G4 D5:4 - C5:2 B4:2 ~G4:4 -:2 | G4:2 G4:4 A4:3 B4:3 C5:4 | D5:4 ~E5:3 - C5:4 ~B4:2 -:2'
    t1 = run + ' | -:4 G#4 A4 B4 C5:2 B4:3 ~Bb4:3 - | G4 D5:2 A4:3 G4:3 B4:5 -:2 | G4:2 G4:2 A4:3 B4:3 C5:2 D5:4 | ~E5:4 ~G5:6 -:6'
    # down the cellar stairs without looking down once, and the swoop at the bottom of them
    t2 = ('A4:4 G#4:2 A4 B4:3 A4:2 B4 C5:3 | G#4:2 A4:3 ~B4:3 - B4:3 ~A4:2 G#4:2 | G4:3 A4:2 - B4:2 C5 D5:2 ~A4:5 | A4:3 A4 -:2 A4 C5:2 A4:5 F#4:2 |'
          ' C5:2 A4 C5:6 - C5:4 C5:2 | C5:4 ~Ab4:6 -:6 | -:4 D5:3 E5 ~D5:2 ~C5:6 | .:6 -:10')
    alone = Sec('piano', 'F G C C', '@high %14 ' + run, '@piano ' + pick('F G C C', pn, 'E2'), '.:32 %12 ' + bass('C C', ['R:6 R:2 R:4 R:4'], 'E2'),
                rep('%10 k . . . r . . . k . . . r . . .', 3) + ' %11 k . k . r . r . %13 s . s . s s s s')
    march = '%14 k . h . s . h . k . h k s . h .'
    march2 = '%14 k . h . s . h . k . h k s . s s'
    kit = '%14 x . h . s . h . k . h k s . h . ' + rep(march, 2) + ' ' + march2 + ' ' + rep(march, 3) + ' ' + march2
    st = 'D . . . D . u . D . u . D . u u'
    band = Sec('band', va, '@chip %15 ' + t1, strum(va, st, 'E2'), '%15 ' + bass(va, ['R:4 5_:4 R:4 5_:4', 'R:4 5_:4 R:4 5_:2 <:2'], 'E2'), kit)
    down2 = Sec('stairs2', vd, '@chip %15 ' + t2, '@piano %15 ' + pick(vd, ['%15 1 . 3 4 5 . 4 3 1 . 3 4 5 . 4 3'], 'E2'), bass(vd, ['R . R . R . R . R . R . R . R .'], 'E2'), kit)
    cg = 'Gm C/E Gm C C/E C Gm G'
    # one long one, and it falls the whole way down and climbs back out
    br = Sec('clouds part', cg,
             '@ah %15 D5:13 -:1 D5:2 | ~C5:2 ~G4:8 A4:3 ~Bb4:3 | .:12 -:4 | G5:4 ~E5:12 | .:8 -:8 | -:4 C5:4 E5:4 G5:4 | ~Bb5:8 ~A5:4 ~G5:4 | ~D5:10 -:6',
             '@ring ' + pick(cg, '%15 1 3 4 5 6 5 4 3 1 3 4 5 6 5 4 5', 'E2'), bass(cg, ['R:12 5:4'], 'E2'),
             '%13 x . . . r . . . k . . . r . . . ' + rep('%13 k . . . r . . . k . . . r . . .', 5) + ' z . . . c . . . z . . . c . . . %14 s . s . s . s . %15 S S S S T T t t')
    porch = '%15 z . h . S . h . z . h z S . h c'
    pk = '%15 x . h . S . h . z . h z S . h H ' + rep(porch, 2) + ' z . h . S . h . H . . . S . S S ' + rep(porch, 3) + ' z . h . S . h . S . S . T T t t'
    allin = Sec('porch', va, '@chip %15 ' + t1, below(t1, va, 'C', 'ah', 14), bass(va, ['R . R . R . R . R . 5 . R . 8 .'], 'E2'), pk)
    down3 = Sec('stairs3', vd, '@chip %15 ' + t2, strum(vd, 'D . . u D . u . D . u . D . u u', 'E2'), bass(vd, ['R . R . R . R . R . R . R . R .'], 'E2'), pk)
    ce = 'F Fm C C'
    end = Sec('home', ce, '@high %14 C5:2 A4 C5:6 - C5:4 C5:2 | C5:4 ~Ab4:6 -:6 | -:4 D5:3 E5 ~D5:2 ~C5:6 | .:8 -:8', '@piano ' + pick(ce, ['%13 1 . 3 . 4 . 5 . 6 . 5 . 4 . 3 .'], 'E2'),
              '%12 ' + bass(ce, 'R:16', 'E2'), '%12 x:16 %9 r:16 r:16 r:8 r:8')
    return make('Brief Chapter', [(7, 6)], ['high', 'piano', 'bass', 'drums'], [alone, band, down2, br, allin, down3, end], loop=0, front=True, mvol=0x7F, echo=(0x20, 0x34, 3))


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
