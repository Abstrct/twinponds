"""Who you can be. Two dozen of the people who turn up at Twin Ponds, by what they had on that day: no names here,
the players type those. The looks (hats, hair, beards, glasses, colours) come from the photographs."""
import hashlib
import inspect
import sys

import numpy as np

import headkit as K
from headkit import Who

FAIR = ('#fce0c4', '#f4bc98', '#d08464', '#90503c')
PALE = ('#fce8dc', '#f8ccb8', '#dc988c', '#9c5850')
RUDDY = ('#fcd0b0', '#f0a07c', '#c86850', '#883c34')
TAN = ('#f8cc9c', '#dc9c6c', '#ac6844', '#703c2c')
BROWN = ('#a07050', '#70452c', '#442818')
DARK = ('#604c50', '#382830', '#1c1420')
GINGER = ('#e89c50', '#b8602c', '#74341c')
GREY = ('#d0ccc8', '#908c90', '#54505c')
SILVER = ('#f8f4ec', '#c8c4c8', '#807c88')

CAST = [
    Who('STRAW HAT', wear='tee', cloth=('#ccc0b0', '#a49888', '#6c6060'), dab='#c83038', hat='straw', specs='sport', beard='goatee', hair='crop', look='flat', skin=RUDDY, hairc=GINGER, hatc=('#fce8a8', '#e4b85c', '#9c6c34'), trim='#7c5030', lens='#0c6c3c', glint='#54e87c', jaw=.62, wide=1.02),
    Who('PINK SHADES', wear='tee', cloth=('#5cc4f4', '#2c84d0', '#1c4888'), cloth2=('#fc8c84', '#e0545c', '#8c2c48'), hat='trucker', specs='visor', beard='full', hair='crop', look='smirk', skin=TAN, hairc=DARK, hatc=('#6c7cc8', '#2c3c90', '#181c50'), trim='#f0a0c8', lens='#b01c78', glint='#fcb03c'),
    Who('STRUMMER', wear='open', cloth=('#b88864', '#885c44', '#4c3430'), cloth2=('#8c8c94', '#5c5c68', '#383844'), hat='cap', specs='wire', hair='crop', look='smirk', skin=FAIR, hairc=BROWN, hatc=('#a8b0cc', '#707898', '#444860'), lens='#5c5c78', long=1.08, jaw=.52, nose=1.25),
    Who('HOME HOODIE', wear='plainhood', cloth=('#a43c54', '#74243c', '#401428'), dab='#fcf4ec', hat='cap', specs='shades', beard='full', hair='curly', look='grin', skin=FAIR, hairc=DARK, hatc=('#7c8890', '#485460', '#282c38')),
    Who('CREAM CAP', wear='shell', cloth=('#4c5484', '#2c3258', '#181a34'), dab='#8088b0', build=1.12, hat='cap', hair='crop', look='grin', skin=FAIR, cheek=2, hairc=SILVER, hatc=('#fcf8ec', '#d8d0bc', '#948870'), trim='#404c78', wide=1.08, jaw=.72, long=1.0),
    Who('BIG BEARD', wear='tee', cloth=('#cc90b0', '#a06888', '#643c5c'), dab='#f8e4ec', hat='cap', beard='big', hair='short', look='smile', skin=FAIR, hairc=DARK, hatc=('#50506c', '#282840', '#141420'), brow=1.4, long=1.05),
    Who('SPECS', wear='shirt', cloth=('#f4f0e4', '#c4c8cc', '#7c88a0'), cloth2=('#5c9cd8', '#2c5c9c', '#1c3868'), dab='#e0c044', specs='frames', hair='short', look='flat', skin=FAIR, hairc=BROWN, lens='#3c2c38', long=1.10, jaw=.52),
    Who('BUSH HAT', wear='vest', cloth=('#5c5c68', '#34343f', '#1c1c26'), dab='#8c8c98', hat='bush', specs='frames', hair='short', look='smirk', skin=FAIR, hairc=GREY, hatc=('#98949c', '#64606c', '#38343f'), trim='#2c2830', lens='#241c2c', long=1.08, jaw=.52),
    Who('BACKWARDS', wear='tank', cloth=('#fcfcfc', '#d4d8e0', '#8c90a4'), hat='back', beard='trim', hair='crop', look='grin', skin=RUDDY, hairc=GINGER, hatc=('#5cb0f8', '#1c6cd0', '#103c80')),
    Who('BANDANA', wear='tee', cloth=('#5c9464', '#346c48', '#1c4030'), dab='#f0883c', hat='bandana', specs='sport', hair='crop', look='grin', skin=FAIR, hairc=BROWN, hatc=('#fc9c6c', '#e45c34', '#94301c'), trim='#fce4d0', long=1.08, jaw=.52),
    Who('BUCKET HAT', wear='tank', cloth=('#e06048', '#a83434', '#601c28'), dab='#f0c84c', hat='bucket', specs='shades', beard='full', hair='short', look='smirk', skin=FAIR, hairc=GINGER, hatc=('#a0a070', '#686c44', '#3c4028'), trim='#4c5030'),
    Who('PONYTAIL', wear='shirt', cloth=('#f04848', '#b82434', '#681428'), dab='#fce0d8', hat='cap', hair='ponytail', look='smile', skin=TAN, hairc=DARK, hatc=('#fcfcfc', '#d0d8e4', '#8490ac'), trim='#38a848', lens='#d83848', glint='#3c78d8', jaw=.50, neck=.42),
    Who('TOPKNOT', wear='tee', cloth=('#b8e4e8', '#84b8c4', '#4c7c90'), dab='#4c8ca0', specs='up', hair='topknot', look='grin', skin=FAIR, hairc=BROWN, lens='#2848b8', glint='#78b8fc', jaw=.52, neck=.42),
    Who('COOL SHADES', wear='tee', cloth=('#fcfcfc', '#dcd8e4', '#9490a8'), cloth2=('#5c7850', '#3c5838', '#243424'), dab='#dc2c34', specs='big', hair='crop', look='grin', skin=PALE, hairc=BROWN, lens='#2c1c1c', glint='#b0683c', jaw=.52, neck=.42),
    Who('CAMO CAP', wear='tee', cloth=('#b04068', '#7c2448', '#48142c'), hat='camo', specs='sport', hair='long', look='smile', skin=TAN, hairc=DARK, hatc=('#c0b890', '#847c54', '#4c4830'), trim='#5ca050', lens='#94203c', glint='#f87c6c', jaw=.50, neck=.42),
    Who('THE BOB', wear='zip', cloth=('#4c4860', '#2c2838', '#181420'), dab='#d03850', hair='bob', look='smile', skin=PALE, hairc=('#6c5c84', '#30283c', '#181420'), jaw=.50, neck=.42),
    Who('WET HAIR', wear='towel', cloth=('#fcf8ec', '#d4ccc4', '#8c8494'), cloth2=('#3ca4dc', '#1c6cac', '#103c68'), dab='#f0b83c', hair='wet', look='laugh', skin=PALE, hairc=('#6c80ac', '#34446c', '#1c2440'), wide=1.04, jaw=.62, cheek=1),
    Who('ARMY CAP', wear='tee', cloth=('#c4c8cc', '#94989c', '#5c6068'), dab='#3c4860', hat='army', specs='shades', beard='goatee', hair='crop', look='grin', skin=TAN, hairc=BROWN, hatc=('#f4e8c0', '#ccb888', '#887850'), long=1.06, jaw=.54),
    Who('MINT TOQUE', wear='shirt', cloth=('#c03840', '#88202c', '#4c1420'), dab='#241820', hat='beanie', beard='full', hair='short', look='smirk', skin=RUDDY, hairc=GINGER, hatc=('#c4ecd8', '#84bca4', '#4c7c70'), trim='#a4d8c0'),
    Who('AXE ARM', wear='tee', cloth=('#48485c', '#282834', '#14141c'), cloth2=('#f0a838', '#a050b0', '#5c2c70'), dab='#48b0d8', build=1.12, hair='buzz', beard='trim', look='grin', skin=RUDDY, hairc=GINGER, wide=1.06, jaw=.68, neck=.62),
    Who('MOP TOP', wear='tee', cloth=('#c4ecd4', '#94c4b0', '#5c8c80'), hair='mop', look='smile', skin=FAIR, hairc=DARK, wide=1.05, jaw=.64, cheek=1),
    Who('GREEN CAP', wear='fleece', cloth=('#707480', '#484c58', '#2c2c38'), dab='#b0b4c0', build=1.06, hat='cap', beard='full', hair='crop', look='flat', skin=RUDDY, hairc=GINGER, hatc=('#4c9c70', '#1c5c44', '#103428'), trim='#e8d8a0'),
    Who('SILVER BUN', wear='hoodie', cloth=('#a09ca4', '#747078', '#48444f'), dab='#e06c98', hair='bun', look='laugh', skin=FAIR, hairc=('#c8bcb8', '#7c6c70', '#40343c'), jaw=.56, neck=.42, cheek=1),
    Who('SPF 100', wear='tee', cloth=('#fcd868', '#dca838', '#946824'), dab='#fcfcfc', beard='trim', hair='short', look='gulp', skin=('#fcf4f0', '#fce0d8', '#eca8a0', '#a86860'), hairc=GINGER, wide=1.02),
]


# ------------------------------------------------------------------ what's on the hats
def pat(name):
    def f(g):
        K.PATTERNS[name] = g
        return g
    return f


def words(c, m, x, y, rows, x0, y0, u, col):
    """block letters printed on a chest: rows of # at (x0, y0), one cell = u"""
    i, j = np.floor((x - x0) / u).astype(int), np.floor((y0 - y) / u).astype(int)
    a = np.array([[ch == '#' for ch in r.ljust(max(map(len, rows)))] for r in rows])
    ok = m & (i >= 0) & (j >= 0) & (i < a.shape[1]) & (j < a.shape[0])
    c[ok] = np.where(a[j[ok], i[ok]], col, c[ok])


def plaid(c, m, x, y, lev, a, b, line=None, step=.52):
    """woven: bands of b across a, darker where they cross"""
    p, q = (x / step) % 1 < .46, (y / step) % 1 < .46
    c[m] = np.where((p & q)[m], np.array((b[1], b[2], b[2], b[2]))[lev[m]], np.where((p ^ q)[m], np.array((b[0], b[1], b[2], b[2]))[lev[m]], c[m]))
    if line is not None:
        l = (np.abs((x / step + .27) % 1) < .10) | (np.abs((y / step + .27) % 1) < .10)
        c[m & l & (lev < 3)] = line


@pat('*')
def _(who, k, c, x, y, z, lev, s):
    """what's on everybody's front"""
    m = np.isin(k, (K.BUST, K.BAND + 20))
    if not m.any():
        return c
    f = (k == K.BUST) & (z > 0) & (lev < 3)
    y = y - .34
    n = who.name
    W, V = (K.W1, K.W2, K.W3), (K.V1, K.V2, K.V3)
    if n == 'PINK SHADES':
        r = m & (x > .16 * np.sin(5 * y) - .1)
        c[r] = np.array(V + (K.V3,))[lev[r]]
        w = np.sin(7 * x + 2 * np.sin(5 * y)) + np.sin(8 * y + 3 * x)
        c[f & (np.abs(w) < .16)] = np.where(x > 0, K.V3, K.W3)[f & (np.abs(w) < .16)]
    if n == 'SPECS':
        plaid(c, m, x, y, lev, W, V, K.U1, .62)
    if n == 'PONYTAIL':
        plaid(c, m, x, y, lev, W, (K.W2, K.W3, K.W3), K.U1, .58)
    if n == 'MINT TOQUE':
        plaid(c, m, x, y, lev, W, (K.W3, K.U1, K.U1), None, .62)
    if n == 'BANDANA':
        words(c, f, x, y, ['#####.#####', '##....##.##', '#####.##.##', '...##.##.##', '...##.##.##', '#####.#####'], -.62, -2.40, .115, K.U1)
    if n == 'BIG BEARD':
        w = np.sin(3.1 * x + 1.4 * np.sin(3.7 * y)) + .8 * np.sin(4.3 * y + x)
        c[f & (np.abs(w) < .13) & (np.abs(x) < .85) & (y < -2.2)] = K.U1
    if n == 'COOL SHADES':
        dx, dy = x - .42, y + 2.72
        a, r = np.arctan2(dy, dx), np.sqrt(dx * dx + dy * dy)
        c[f & (np.abs(dx + .05 - .22 * dy) < .035) & (dy < 0) & (dy > -.9)] = K.V2
        c[f & (r < .33 + .07 * np.sin(4 * a + .6))] = K.U1
        c[f & (r < .10)] = K.V3
    if n == 'STRAW HAT':
        c[f & (np.abs(x - .5) + np.abs(y + 2.48) < .15)] = K.U1
    if n in ('ARMY CAP', 'TOPKNOT'):
        r = np.sqrt(x * x + (y + 2.78) ** 2)
        c[f & (np.abs(r - .42) < .05)] = K.U1
        c[f & (r < .30) & (np.sin(17 * x + 4) * np.sin(15 * y) > -.05)] = K.U1
    if n == 'AXE ARM':
        r = np.sqrt((x * 1.1) ** 2 + (y + 2.86) ** 2)
        w = np.sin(9 * x + 2 * y) + np.sin(8 * y - 3 * x)
        c[f & (r < .55)] = np.where(w > .6, K.V1, np.where(w > -.2, K.V2, np.where(w > -1.1, K.U1, K.V3)))[f & (r < .55)]
    if n == 'WET HAIR':
        t = m & ((y * 1.7 + .3 * np.abs(x)) % 1 < .42)
        c[t] = np.array(V + (K.V3,))[lev[t]]
    if who.wear in ('shell', 'fleece', 'zip', 'vest'):
        c[m & (z > 0) & (np.abs(x) < .055) & (y < -1.7)] = K.U1
    if who.wear == 'vest':
        c[f & ((y * 2.6) % 1 < .16)] = K.W3
    if who.wear == 'open':
        t = f & (np.abs(x) < .34 + .12 * (-2 - y))
        c[t] = np.array(V + (K.V3,))[lev[t]]
    if n == 'BUCKET HAT':
        c[f & (np.abs((y * 1.9) % 1) < .18)] = K.U1
    if n == 'SPF 100':
        c[f & ((((x + .3) / .22) ** 2 + ((y + 2.6) / .10) ** 2) < 1)] = K.U1
    return c


@pat('STRAW HAT')
def _(who, k, c, x, y, z, lev, s):
    m = np.isin(k, (K.HAT, K.BRIM)) & (lev < 2)
    r = np.sqrt(x * x + z * z)
    a = np.arctan2(x, z)
    w = np.where(k == K.BRIM, r * 5.2, y * 5.2) % 1
    c[m & (w < .30)] = K.C2
    c[m & (w > .84) & ((a * 9) % 1 < .5)] = K.C3 if s > 9 else K.C2
    return c


@pat('PINK SHADES')
def _(who, k, c, x, y, z, lev, s):
    m = (k == K.HAT) & (lev < 3)
    n = np.sin(5.1 * x + 1.7 * y) + np.sin(4.3 * z - 3 * y + 1) + np.sin(6 * y + 2.2 * x)
    c[m & (n > .75)] = K.TRIM
    c[m & (n < -1.0)] = K.WHITE
    p = np.maximum(np.abs(x) - .46, np.abs(y - .84) - .24)
    c[m & (z > .2) & (p < .07)] = K.C3
    c[m & (z > .2) & (p < 0)] = K.WHITE
    if s > 9:
        c[m & (z > .2) & (np.abs(y - .90 - .06 * np.sin(14 * x)) < .055) & (np.abs(x) < .36)] = K.LENS
        c[m & (z > .2) & (np.abs(y - .72) < .045) & (np.abs(x) < .24)] = K.C2
    sh = k == K.SHADES                       # the glass goes from gold to pink
    return c


@pat('PONYTAIL')
def _(who, k, c, x, y, z, lev, s):
    m = (k == K.HAT) & (lev < 3)
    for a, b, q in ((-.35, .85, K.TRIM), (.36, .78, K.LENS), (.02, 1.04, K.GLINT), (.75, .72, K.TRIM), (-.78, .72, K.GLINT), (-.10, .74, K.INK)):
        c[m & (z > -.6) & (np.abs(x - a) < .11) & (np.abs(y - b) < .12)] = q
    return c


@pat('SILVER BUN')
def _(who, k, c, x, y, z, lev, s):
    m = (k == K.HAIR) & (y < 1.12)
    a = np.arctan2(x, y - 1.3)
    c[m & ((a * 5.5) % 1 < .30)] = K.H2                       # combed up, grey over dark
    b = (k == K.HAIR) & (y >= 1.12)
    c[b] = np.where(np.sin(9 * x + 5 * y) > .3, K.H2, K.H3)[b]
    return c


@pat('CAMO CAP')
def _(who, k, c, x, y, z, lev, s):
    m = np.isin(k, (K.HAT, K.BRIM)) & (lev < 3)
    n = np.sin(6 * x + 2 * y) + np.sin(5 * z - 4 * y + 1) + np.sin(7 * y + 3 * x + z)
    c[m & (n > .7)] = K.C3
    c[m & (n < -.8)] = K.C1
    return c


@pat('GREEN CAP')
def _(who, k, c, x, y, z, lev, s):
    m = (k == K.HAT) & (z > .2) & (lev < 3)
    c[m & (((x / .30) ** 2 + ((y - .80) / .17) ** 2) < 1)] = K.TRIM
    e = (k == K.BRIM) & (z > 1.62 - .35 * x * x)
    c[e] = K.TRIM
    return c


@pat('HOME HOODIE')
def _(who, k, c, x, y, z, lev, s):
    m = (k == K.HAT) & (z > .2) & (lev < 3)
    c[m & (((x / .24) ** 2 + ((y - .80) / .16) ** 2) < 1)] = K.TRIM
    return c


@pat('BANDANA')
def _(who, k, c, x, y, z, lev, s):
    m = (k == K.HAT) & (lev < 3)
    a = np.arctan2(x, z)
    c[m & (((a * 2.6) % 1 - .5) ** 2 * 3 + ((y * 3.2 + np.floor(a * 2.6) * .5) % 1 - .5) ** 2 < .035)] = K.TRIM
    return c


@pat('MINT TOQUE')
def _(who, k, c, x, y, z, lev, s):
    a = np.arctan2(x, z)
    m = np.isin(k, (K.HAT, K.BAND))
    c[m & (lev < 2) & ((a * 4.2) % 1 < .24)] = K.C2
    c[(k == K.BAND) & (lev == 1)] = K.C2
    return c


@pat('BUSH HAT')
def _(who, k, c, x, y, z, lev, s):
    m = (k == K.HAT) & (z > -.2)
    c[m & ((np.abs(x) - .80) ** 2 + (y - .95) ** 2 < .008)] = K.C3
    return c


PORT_W, PORT_H = 64, 72
STAMPS = {'HOME HOODIE': (18, 54, K.U1, ['#.#..#..#.#.###', '#.#.#.#.###.#..', '###.#.#.###.##.', '#.#.#.#.#.#.#..', '#.#..#..#.#.###', '...............', '....###..##....', '.....#..#......', '.....#...#.....', '.....#....#....', '....###.##.....'])}


def portrait(i, face=None):
    """head and shoulders, 64 x 72, in what they had on. Slots 1-15 the head's, 16-22 the clothes'"""
    w = CAST[i]
    o = K.head(w, s=15, yaw=26, pitch=7, W=PORT_W, H=PORT_H, cx=31, cy=32, bust=True, sun=(.42, .62, .62), face=face)
    if w.name in STAMPS:
        x0, y0, c, rows = STAMPS[w.name]
        o = o.copy()
        for j, r in enumerate(rows):
            for k, ch in enumerate(r):
                if ch == '#' and y0 + j < PORT_H:
                    o[y0 + j, x0 + k] = c
    return o


# what the board says about them (28 letters at most)
TAGS = ['ARMS CROSSED. WOOD SPLIT.', 'SHIRT VISIBLE FROM SPACE.', 'KNOWS ONE MORE SONG.', 'SAYS IT ON THE FRONT.', 'HAS SEEN A FEW MAY 24S.', 'BLACK FLIES LIVE IN THERE.',
        'READS THE RULES. ALOUD.', 'THE HAT HAS A PERMIT.', 'SMASHES FIRST, ASKS LATER.', 'NUMBER 50. ALWAYS.', 'FULL BRIM. NO RUSH.', 'DRAWS A MEAN BOW.',
        'SHADES UP. GAME ON.', 'POPPY ON. SMILE ON.', 'YOU NEVER SAW THIS HAT.', 'DANCES BEFORE THE SONG.', 'FIRST ONE IN THE POND.', 'POINTS AT THE BULLSEYE.',
        'TOQUE STAYS ON TILL JULY.', 'WHO ORDERED KINDLING?', 'READY IN THE GOOD CHAIR.', 'THINKING. DO NOT DISTURB.', 'LAUGH CARRIES BOTH PONDS.', "YOU KNOW WHAT'S COMING."]
# who keeps a shirt on in the pond and on the badminton court
SHIRTS = {'PONYTAIL', 'TOPKNOT', 'COOL SHADES', 'CAMO CAP', 'THE BOB', 'SILVER BUN'}
assert len(TAGS) == len(CAST) and max(map(len, TAGS)) <= 28


# what each does when you pick them
CHEER = {'flat': 'grin', 'smirk': 'grin', 'smile': 'laugh', 'grin': 'laugh', 'laugh': 'happy', 'gulp': 'ow'}


K.PATTERN_KEY = hashlib.md5(inspect.getsource(sys.modules[__name__]).encode()).hexdigest()


def rgb(o, who):
    return np.array(who.palette(), np.uint8)[o]


if __name__ == '__main__':
    from PIL import Image
    out, mode = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else 'big')
    pick = [int(v) for v in sys.argv[3].split(',')] if len(sys.argv) > 3 else range(len(CAST))
    if mode in ('big', 'cheer'):
        jobs = [(i, f) for i in pick for f in ((None, CHEER[CAST[i].look]) if mode == 'cheer' else (None,))]
        cols, cw, ch, z = 6, 66, 74, 5
    else:
        A = [dict(yaw=35), dict(yaw=35, face='yell'), dict(yaw=80), dict(yaw=180 - 25), dict(yaw=35, s=5.6), dict(yaw=80, s=5.6), dict(yaw=170, s=12)]
        jobs = [(i, dict(W=40, H=40, **a)) for i in pick for a in A]
        cols, cw, ch, z = len(A) * 2, 40, 40, 3
    R = [K.head(CAST[i], **k) if isinstance(k, dict) else portrait(i, k) for i, k in jobs]
    im = Image.new('RGB', (cols * cw, (len(jobs) + cols - 1) // cols * ch), (92, 140, 84))
    for n, ((i, k), o) in enumerate(zip(jobs, R)):
        im.paste(Image.fromarray(rgb(o, CAST[i])), (n % cols * cw, n // cols * ch), Image.fromarray(np.where(o > 0, 255, 0).astype(np.uint8)))
    im.resize((im.width * z, im.height * z), 0).save(out)
