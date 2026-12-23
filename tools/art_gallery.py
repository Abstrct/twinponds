"""The photo album: turns the drawn pictures (art/photos/scenes.py) into SNES
tiles, palettes, animation streams, album pages, lettering and stickers, packs
them into the PHOTO banks and writes the item table src/gallery.s reads.

Bank layout: GAL_ITEMS ($9E8000) = 32-byte records, one per picture; everything
else is found through 24-bit pointers. All DMA work is stored as ready-made
dmaq records, cut into chunks that fit one vblank."""
import hashlib
import math
import os
import pickle
import re
import struct
import sys

os.environ.setdefault('OMP_NUM_THREADS', '1')            # one thread a picture: they run side by side
os.environ.setdefault('VECLIB_MAXIMUM_THREADS', '1')
import numpy as np  # noqa: E402
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, '..', 'art', 'photos')
sys.path[:0] = [HERE, ART]
from snes import BUILD, out  # noqa: E402
from paint import few_colours  # noqa: E402
import rollpal  # noqa: E402

BANK0, NBANKS = 0x9E, 82                 # $9E-$EF ($F0 up: the ceremony, spare room for events)
TAKEN = range(0xCE - BANK0, 0xEF - BANK0)  # the characters' heads live in $CE-$EE (snes.cfg)
CACHE = os.path.join(BUILD, 'gal_cache')
# VRAM words
V_BG1, V_BG3MAP, V_BG2MAP, V_CAP, V_OBJ, V_BG1MAP = 0x0000, 0x4800, 0x5000, 0x5800, 0x6000, 0x7000
SECS = float(os.environ.get('GAL_SECS', 200))            # how long a picture's palettes may think; GAL_SECS=15 for a draft
T_CAP, T_CARD = 768, (832, 928)          # BG3 tile numbers of the lettering buffers
CHUNK, MAXREC, COST = 4096, 18, 4800     # one vblank of the queue
F_FULL, F_WAVE, F_WIDE, F_CAST = 1, 2, 4, 8
SFX = dict(none=255, blip=0, select=1, back=2, jump=3, crash=4, coin=5, whistle=6, horn=7, bark=8, splash=9, bell=10, go=11,
           step=13, sip=14, cheer=15, tick=16, groan=17, loon=18, goose=19, firework=20, chomp=21, thwack=22, twang=23, thunk=24,
           cough=25, squirt=26, sizzle=27, can=28, yelp=29, whoosh=30, pop=31)
TR = dict(flash=0, slide=1, mosaic=2, iris=3, heart=4, fade=5)


# ---------------------------------------------------------------- ROM packer
class Rom:
    def __init__(self):
        self.b = [bytearray() for _ in range(NBANKS)]
        self.memo = {}

    def put(self, data, split=False):
        """-> [(addr24, length)]; one piece unless split"""
        data = bytes(data)
        if data in self.memo:
            return self.memo[data]
        r = []
        if not split:
            for i, b in enumerate(self.b):
                if i not in TAKEN and len(b) + len(data) <= 0x8000:
                    r = [(((BANK0 + i) << 16) | 0x8000 + len(b), len(data))]
                    b += data
                    break
            else:
                raise SystemExit('gallery: out of ROM')
        else:
            p = 0
            while p < len(data):
                for i, b in enumerate(self.b):
                    room = (0x8000 - len(b)) & ~31 if i not in TAKEN else 0
                    if room >= min(1024, len(data) - p):
                        n = min(room, len(data) - p)
                        r.append((((BANK0 + i) << 16) | 0x8000 + len(b), n))
                        b += data[p:p + n]
                        p += n
                        break
                else:
                    raise SystemExit('gallery: out of ROM')
        self.memo[data] = r
        return r

    def at(self, data):
        return self.put(data)[0][0]

    def used(self):
        return sum(map(len, self.b))


def p24(a):
    return bytes((a & 255, a >> 8 & 255, a >> 16))


def records(rom, ups):
    """[(vram word, bytes)] -> [(vram, addr, len)]"""
    r = []
    for v, d in ups:
        for a, n in rom.put(d, split=True):
            while n > CHUNK:
                r.append((v, a, CHUNK))
                v, a, n = v + CHUNK // 2, a + CHUNK, n - CHUNK
            r.append((v, a, n))
            v += n // 2
    return r


def chunks(recs, limit=CHUNK):
    """cut dmaq records into vblank-sized chunks (each record costs what sending 80 more bytes would: boot.s)"""
    res, cur, size = [], [], 0
    for v, a, n in recs:
        while n:
            k = min(n, limit - size)
            if k < min(n, 256) or len(cur) == MAXREC or size + k + 80 * (len(cur) + 1) > COST:
                res.append(cur)
                cur, size = [], 0
                continue
            cur.append((v, a, k))
            v, a, n, size = v + k // 2, a + k, n - k, size + k
    if cur:
        res.append(cur)
    return res


def chunk_bytes(c):
    return bytes((len(c) * 8,)) + b''.join(struct.pack('<H', v) + p24(a) + struct.pack('<HB', n, 0x80) for v, a, n in c)


# ---------------------------------------------------------------- pixels
def tiles4(ix):
    """(n,64) indices -> (n,32) bytes, 4bpp"""
    t = ix.reshape(-1, 8, 8)
    o = np.zeros((len(t), 32), np.uint8)
    w = 1 << np.arange(7, -1, -1)
    for p in range(4):
        o[:, (p // 2) * 16 + (p & 1):(p // 2) * 16 + 16:2] = (((t >> p) & 1) * w).sum(2)
    return o


def tiles2(ix):
    t = ix.reshape(-1, 8, 8)
    o = np.zeros((len(t), 16), np.uint8)
    w = 1 << np.arange(7, -1, -1)
    for p in range(2):
        o[:, p::2] = (((t >> p) & 1) * w).sum(2)
    return o


def cut(a):
    h, w = a.shape[:2]
    return a.reshape(h // 8, 8, w // 8, 8, -1).swapaxes(1, 2).reshape(h * w // 64, 64, -1)


def pal555(rgb):
    v = np.clip(np.round(np.asarray(rgb, float) / 255 * 31), 0, 31).astype(int)
    return (v[..., 0] | v[..., 1] << 5 | v[..., 2] << 10).astype('<u2')


M = np.array([[.299, .587, .114], [-.169, -.331, .5], [.5, -.419, -.081]]) * np.array([[1.0], [.9], [.9]])


def snap31(p):
    return np.clip(np.round(p / 255 * 31), 0, 31)


# ---------------------------------------------------------------- pictures
def _src():
    s = open(os.path.join(ART, 'scenes.py')).read()
    parts = re.split(r'(?m)^(?=@scene\()', s)
    fns, rest = {}, parts[0]
    for q in parts[1:]:
        # a scene runs to the next top-level def that isn't its own
        m = re.match(r"@scene\('(\w+)'[^\n]*\n(def .*?)(?=^(?:def |[A-Z]\w* = |# -{20})|\Z)", q, re.S | re.M)
        fns[m[1]] = q[:m.end()]
        rest += q[m.end():]
    base = rest + open(os.path.join(ART, 'draw.py')).read() + open(os.path.join(HERE, 'scene.py')).read() + open(os.path.join(HERE, 'px.py')).read() + open(os.path.join(ART, 'land.py')).read()
    return {k: hashlib.md5((base + v).encode()).hexdigest()[:16] for k, v in fns.items()}


def _render(name):
    import scenes
    ts = []
    for t, _ in scenes.PLAY[name]:
        if t not in ts:
            ts.append(t)
    fr = [np.asarray(scenes.SCENES[name](t).done().convert('RGB')) for t in ts]
    return name, ts, scenes.PLAY[name], fr


def frames(names):
    """rendered frames. Drawn scenes are cached by the hash of the code that
    draws them; prints are quick to make and are keyed by their pixels."""
    import prints
    os.makedirs(CACHE, exist_ok=True)
    h = _src()
    hand = set()
    prints.register(lambda n, *a, **k: (hand.add(n), lambda f: f)[1], lambda n, k: None)
    file = lambda n: os.path.join(CACHE, '%s_%s.pkl' % (n, h[n]))
    todo = [n for n in names if n in hand or not os.path.exists(file(n))]
    res = {}
    if todo:
        from multiprocessing import get_context
        with get_context('spawn').Pool(min(len(todo), os.cpu_count() or 4)) as p:
            for r in p.imap_unordered(_render, todo):
                n = r[0]
                if n in hand:
                    h[n] = hashlib.md5(b''.join(f.tobytes() for f in r[3])).hexdigest()[:16]
                    res[n] = r[1:]
                    continue
                for old in os.listdir(CACHE):
                    if old.rsplit('_', 1)[0] == n:
                        os.remove(os.path.join(CACHE, old))
                with open(file(n), 'wb') as f:
                    pickle.dump(r, f)
    for n in names:
        if n not in res:
            with open(file(n), 'rb') as f:
                res[n] = pickle.load(f)[1:]
    return res, h


def _conv(a):
    return a[0], convert(*a)


def convert(name, key, ts, play, fr):
    """-> dict(tiles, maps per frame (tile id, pal, flips), pal)"""
    from plates import FIRST
    first_ = FIRST.get(name, [])
    me = open(__file__).read().split('def tiles4(ix')[1].split('# ---- layout')[0] + open(rollpal.__file__).read() + repr(first_)
    path = os.path.join(CACHE, 'q%s_%s.pkl' % (name, key + hashlib.md5(me.encode()).hexdigest()[:8]))
    if os.path.exists(path):
        with open(path, 'rb') as f:
            r = pickle.load(f)
        if r['secs'] >= SECS:
            return dict(r, ts=ts, play=play)
    h, w = fr[0].shape[0] // 8, fr[0].shape[1] // 8
    T = np.concatenate([cut(a) for a in fr])
    T = T.reshape(len(T), -1)
    row = np.tile(np.repeat(np.arange(h), w), len(fr))            # the same tile further down has other palettes to choose from
    u, inv = np.unique(np.concatenate([T, row[:, None].astype(T.dtype)], 1), axis=0, return_inverse=True)
    row, u = u[:, -1].astype(int), u[:, :-1]
    inv = inv.reshape(len(fr), -1)
    # few, deliberate colours first (all of them the drawing's own), then palettes
    area = np.minimum(np.bincount(inv.ravel(), minlength=len(u)) / len(fr), 24)
    many = np.repeat(np.arange(len(u)), np.maximum(1, np.round(area)).astype(int))
    first = np.searchsorted(many, np.arange(len(u)))
    strip = np.asarray(few_colours(Image.fromarray(u[many].reshape(-1, 64, 3).astype(np.uint8)), 160)).reshape(-1, 64, 3)[first]
    area = np.maximum(area, .25) ** .8
    face = np.zeros(inv.shape[1], bool)
    if first_:
        yy, xx = np.mgrid[0:h, 0:w] * 8 + 4
        face = np.any([(abs(xx - x) < a + 3) & (abs(yy - y) < b + 3) for x, y, a, b in first_], 0).ravel()
        area[np.unique(inv[:, face])] *= 3
    S = 7 if w >= 32 else 6
    ix, lab, pal, log = rollpal.fit(strip, row, S, h, area / area.mean(), SECS, heat=.3)
    got = pal[lab][np.arange(len(u))[:, None], ix - 1] * 255 / 31
    print('   %s: %d tiles by row, rms %.1f, cost %d to %d' % (name, len(u), ((got - u.reshape(-1, 64, 3)) ** 2).mean() ** .5, log[0], log[1]), flush=True)
    # exact duplicates after quantising, counting flips; flat black = tile 0
    seen, tiles, ref = {}, [], []
    for i in range(len(u)):
        a = ix[i].reshape(8, 8)
        c = (pal[lab[i]][ix[i] - 1]).max()
        if c == 0:
            ref.append((-1, 0, 0))
            continue
        for fl, b in ((0, a), (1, a[:, ::-1]), (2, a[::-1]), (3, a[::-1, ::-1])):
            k = b.tobytes()
            if k in seen:
                ref.append((seen[k], lab[i], fl))
                break
        else:
            seen[a.tobytes()] = len(tiles)
            ref.append((len(tiles), lab[i], 0))
            tiles.append(a.reshape(64))
    ref = np.array(ref)
    if w > 32:
        c = ref[inv[0]][face, 0]
        ref, tiles = merge(ref, tiles, pal, row, rollpal.alive(S, h), set(c[c >= 0].tolist()), 980)      # (the film round it takes the rest)
    ref[:, 1] = rollpal.slot(ref[:, 1], S) + 1                    # hardware palettes 1..S
    r = dict(tiles=np.array(tiles), maps=[ref[inv[i]].reshape(h, w, 3) for i in range(len(fr))], pal=pal[:S], roll=pal[S:], ts=ts, play=play, size=(w, h), secs=SECS)
    for old in os.listdir(CACHE):
        if old.startswith('q%s_' % name):
            os.remove(os.path.join(CACHE, old))
    with open(path, 'wb') as f:
        pickle.dump(r, f)
    return r


def merge(ref, tiles, pal, row, live, keep, budget):
    """a picture too wide for the tile memory: the most alike tiles (any flip,
    either one's palette, if it is there on those rows) become one, cheapest pair
    first, never a tile in keep"""
    ref = ref.copy()
    if len(set(int(v) for v in ref[:, 0] if v >= 0)) <= budget:
        return ref, tiles
    unit = sorted({(int(t), int(p)) for t, p, _ in ref if t >= 0})       # one drawing in two palettes is two pictures
    tid, lab = np.array(unit).T
    T = np.array(tiles)[tid]
    rows = np.zeros((len(unit), live.shape[1]), bool)
    at = {u: i for i, u in enumerate(unit)}
    for (a, p, _), y in zip(ref, row):
        if a >= 0:
            rows[at[int(a), int(p)], y] = True
    rgb = (pal[lab][np.arange(len(T))[:, None], T - 1] * 255 / 31) @ M.T
    v = rgb.reshape(-1, 8, 8, 3)

    def feat(a):                                     # half on the pixels, half on a blur: the eye forgives moved leaves, not moved light
        b = a.reshape(-1, 4, 2, 4, 2, 3).mean((2, 4))
        return np.concatenate([a.reshape(len(a), -1) * .5, b.reshape(len(a), -1) * 1.6], 1)
    A = feat(v)
    D = []
    for b in (v, v[:, :, ::-1], v[:, ::-1], v[:, ::-1, ::-1]):
        B = feat(b)
        D.append((A ** 2).sum(1)[:, None] + (B ** 2).sum(1)[None] - 2 * A @ B.T)
    D = np.array(D)
    best = D.min(0)
    np.fill_diagonal(best, 1e18)
    best[(rows.astype(int) @ (~live[lab]).T.astype(int)) > 0] = 1e18
    best[np.isin(tid, list(keep))] = 1e18            # row = the tile that goes, column = its stand-in
    gone, held = {}, set()
    uses = np.bincount(tid, minlength=len(tiles))
    for o in np.argsort(best, axis=None):
        i, j = divmod(int(o), len(T))
        if (uses > 0).sum() <= budget or best[i, j] >= 1e17:
            break
        if i in gone or j in gone or i in held:
            continue
        gone[i] = (j, int(D[:, i, j].argmin()))
        held.add(j)
        rows[j] |= rows[i]
        uses[tid[i]] -= 1
    left = [t for t in range(len(tiles)) if uses[t]]
    new = {t: k for k, t in enumerate(left)}
    for r in ref:
        if r[0] >= 0:
            i, fl = at[int(r[0]), int(r[1])], 0
            if i in gone:
                i, fl = gone[i]
            r[:] = new[int(tid[i])], lab[i], r[2] ^ fl
    print('   %d tiles folded into others' % len(gone), flush=True)
    return ref, [tiles[t] for t in left]


# ---- layout
def bg1_map(cm, slot, full):
    """32x32 map words; tile ids -> slots (slot 0 = blank). A wide picture takes two maps"""
    h, w = cm.shape[:2]
    if w > 32:
        s = np.array([slot.get(i, 0) for i in cm[..., 0].ravel()]).reshape(h, w)
        m = np.zeros((32, 64), '<u2')
        m[2:2 + h, :w] = s | cm[..., 1] << 10 | (cm[..., 2] & 1) << 14 | (cm[..., 2] >> 1) << 15
        return np.concatenate([m[:, :32], m[:, 32:]])
    m = np.zeros((32, 32), '<u2')
    y0, x0 = (0, 0) if full else (1, 1)
    s = np.array([slot.get(i, 0) for i in cm[..., 0].ravel()]).reshape(h, w)
    m[y0:y0 + h, x0:x0 + w] = s | cm[..., 1] << 10 | (cm[..., 2] & 1) << 14 | (cm[..., 2] >> 1) << 15
    return m


def film(m, slot0):
    """the long print is a strip off the roll: sprocket holes above and below, and what
    the film says along its edge, going by with the picture. In the text's colours"""
    from lettering import small
    BASE, HOLE, SAYS, EDGE = 6, 5, 11, 1
    def words(s, w):
        a = np.full((8, w), BASE)
        a[small(s, w, y=1, x=2) == 1] = SAYS
        return a
    hole = np.full((8, 16), BASE)
    hole[1:7, 4:12] = EDGE
    hole[1:6, 4:12] = HOLE
    hole[(1, 1, 6, 6), (4, 11, 4, 11)] = BASE
    top, foot = words('TWIN PONDS SAFETY FILM', 160), words('> 24         > 24A', 160)
    foot[7] = EDGE
    top[0] = EDGE
    seen, tiles = {}, []
    for y, a in ((0, top), (1, hole), (23, hole[::-1]), (24, foot)):
        for x in range(64):
            t = a[:, x * 8 % a.shape[1]:][:, :8]
            for f, b in ((0, t), (1, t[:, ::-1]), (2, t[::-1]), (3, t[::-1, ::-1])):
                if b.tobytes() in seen:
                    break
            else:
                f = 0
                seen[t.tobytes()] = len(tiles)
                tiles.append(t.reshape(64))
                b = t
            m[y + (32 if x > 31 else 0), x % 32] = slot0 + seen[b.tobytes()] | f << 14
    assert slot0 + len(tiles) <= 1024, (slot0, len(tiles))
    return np.array(tiles)


ROLL_CH = 4                              # HDMA channels 1-4 share the work


def roll_tables(q, pal, y0):
    """the palette of 256 colours, then the HDMA tables that reload one BG1 palette per row of tiles while it is not
    in use: 2 bytes of table length, then ROLL_CH tables. Mode 3: address twice, colour twice. Row r of the picture is
    lines 8(y0+r)+1 on; its load runs in four of them and leaves room for the picture to jump 3 lines up or 2 down."""
    S = len(q['pal'])
    w = pal555(np.asarray(q['roll']) * 255 / 31)              # (rows - 1, 15)
    base = pal555(pal)
    wr = lambda a, c: bytes((a, a, int(c) & 255, int(c) >> 8))
    tabs = []
    for ch in range(ROLL_CH):
        b = bytes((8 * y0 + 2,)) + wr(0, base[0])             # nothing yet: the backdrop, as it was
        for r in range(len(w)):
            at = 16 * (r % S + 1) + 1
            e = [min(ch * 4 + k, 14) for k in range(4)]
            b += bytes((0x84,)) + b''.join(wr(at + k, w[r, k]) for k in e) + bytes((4,)) + wr(at + e[3], w[r, e[3]])
        tabs.append(b + b'\0')
    return base.tobytes() + struct.pack('<H', len(tabs[0])) + b''.join(tabs)


def animate(rom, name, q, full, sfx):
    """Plan the loop. New tiles go to slots the shown frame isn't using, the
    longest-unused first; tiles every frame shares never move; the last step
    puts step 0's tiles back in their first slots, so the loop closes."""
    ids = [set(int(v) for v in np.unique(m[..., 0]) if v >= 0) for m in q['maps']]
    idx = [q['ts'].index(t) for t, _ in q['play']]
    data = tiles4(q['tiles'])
    pin = sorted(ids[idx[0]])
    if len(pin) > 1023:
        raise SystemExit('%s: %d tiles in frame 0' % (name, len(pin)))
    slot = {t: i + 1 for i, t in enumerate(pin)}
    # when the whole loop fits it is loaded with the picture and only maps move
    extra = sorted(set().union(*ids) - set(pin))
    if len(pin) + len(extra) <= 1023:
        slot.update({t: len(pin) + 1 + i for i, t in enumerate(extra)})
    else:
        extra = []
    first = bg1_map(q['maps'][idx[0]], slot, full)
    load = [(V_BG1, np.vstack([np.zeros((1, 32), np.uint8), data[pin + extra]]).tobytes()), (V_BG1MAP, first.tobytes())]
    if len(idx) == 1:
        return load, None, len(slot)
    held = {s: t for t, s in slot.items()}
    still = set.intersection(*ids)
    pinned = {slot[t] for t in still}
    home = {t: slot[t] for t in pin}
    last = {s: 0 for s in range(1, 1024)}
    steps, cur, cmap, worst = [], idx[0], first, 0
    vram = dict(held)
    log = []
    for n in range(1, len(idx) + 1):
        i = idx[n % len(idx)]
        ups = []
        wrap = n == len(idx)
        need = sorted(t for t in ids[i] if (slot.get(t) != home[t] if wrap else t not in slot))
        if n == len(idx) - 1:                       # keep step 0's slots clear for the wrap
            hs = set(home.values())
            need = sorted(set(need) | {t for t in ids[i] if t in slot and slot[t] in hs and home.get(t) != slot[t]})
        busy = {slot[t] for t in ids[cur]} | {slot[t] for t in ids[i] if t in slot and t not in need} | pinned
        if need:
            if wrap:
                need.sort(key=home.get)
                free = [home[t] for t in need]
                shown = {slot[t] for t in ids[cur]}
                if shown & set(free):
                    raise SystemExit('%s: loop cannot close' % name)
            else:
                if n == len(idx) - 1:
                    busy |= set(home.values())
                free = sorted(s for s in range(1, 1024) if s not in busy)
            if len(free) < len(need):
                print('  !! %s step %d: needs %d tiles, %d slots free' % (name, n, len(need), len(free)))
                return load, None, len(slot)
            # the longest-unused slots, then in order so runs stay long
            if not wrap:
                free = sorted(sorted(free, key=lambda s: (last[s], s))[:len(need)])
            for t, s in zip(need, free):
                if s in held and slot.get(held[s]) == s:
                    del slot[held[s]]
                held[s] = t
                slot[t] = s
            a = 0
            while a < len(need):
                b = a + 1
                while b < len(need) and free[b] == free[b - 1] + 1:
                    b += 1
                ups.append((V_BG1 + free[a] * 16, data[need[a:b]].tobytes()))
                a = b
        for t in ids[i]:
            last[slot[t]] = n
        m = bg1_map(q['maps'][i], slot, full)
        rows = np.where((m != cmap).any(1))[0]
        mp = []
        a = 0
        while a < len(rows):
            b = a + 1
            while b < len(rows) and rows[b] - rows[b - 1] <= 2:
                b += 1
            mp.append((V_BG1MAP + int(rows[a]) * 32, m[rows[a]:rows[b - 1] + 1].tobytes()))
            a = b
        cs = chunks(records(rom, ups)) + (chunks(records(rom, mp), 2048) if mp else [[]])
        assert not mp or len(chunks(records(rom, mp), 2048)) == 1
        tick = q['play'][n - 1][1]                  # how long the frame before this one stays
        if len(cs) > tick:
            tick = len(cs)
            worst = max(worst, tick)
        steps.append((tick, sfx.get(n % len(idx), 255), cs))
        log.append((ups, m))
        cur, cmap = i, m
    # prove it: play the stream twice round and compare every frame with the art
    vr = np.zeros((1024, 32), np.uint8)
    vr[1:1 + len(pin + extra)] = data[pin + extra]
    for rnd in range(2):
        for n, (ups, m) in enumerate(log, 1):
            for v, d in ups:
                d = np.frombuffer(d, np.uint8).reshape(-1, 32)
                vr[v // 16:v // 16 + len(d)] = d
            cm = q['maps'][idx[n % len(idx)]]
            h, w = cm.shape[:2]
            o = 0 if full else 1
            got = vr[m[o:o + h, o:o + w] & 1023]
            want = np.where((cm[..., 0] >= 0)[..., None], data[np.maximum(cm[..., 0], 0)], 0)
            assert (got == want).all(), (name, rnd, n)
    blob = struct.pack('<H', len(steps))
    for tick, s, cs in steps:
        blob += bytes((tick, s, len(cs))) + b''.join(chunk_bytes(c) for c in cs)
    if worst:
        print('  %s: a frame needs %d ticks to stream' % (name, worst))
    return load, rom.at(blob), len(slot)


# ---- pages: the album paper around each print
def page(style):
    """256x224 RGB, transparent (magenta key) where the picture goes"""
    from draw import mix, rgb
    a = np.zeros((224, 256, 3), np.uint8)
    yy, xx = np.mgrid[0:224, 0:256]
    if style == 'kraft':
        base, dk, lt = '#b08050', '#9c6c44', '#bc9060'
        a[:] = rgb(base)
        for i in range(0, 224, 8):                       # laid-paper fibres, long and calm
            a[i + 3, (xx[0] + i * 5) % 64 < 22] = rgb(lt)
            a[i + 6, (xx[0] + i * 3 + 30) % 64 < 14] = rgb(dk)
    elif style == 'plaid':
        r, k, m = rgb('#a82030'), rgb('#28141e'), rgb('#681828')
        A, B = (xx // 8) % 4 < 2, (yy // 8) % 4 < 2
        a[A & B] = k
        a[A ^ B] = m
        a[~A & ~B] = r
        a[(A & B) & ((xx + yy) % 8 == 0)] = rgb('#3c1c28')
    elif style == 'night':
        a[:] = rgb('#1c2448')
        for x, y, c in ((5, 3, '#8c98d0'), (21, 13, '#50609c'), (13, 26, '#50609c'), (29, 21, '#c8d0f0')):
            a[(yy % 32 == y) & (xx % 32 == x)] = rgb(c)
    elif style == 'wood':
        a[:] = rgb('#7c4c34')
        a[yy % 16 == 15] = rgb('#4c2c28')
        a[yy % 16 == 0] = rgb('#986444')
        for o, y in ((0, 5), (24, 8), (40, 11)):
            a[(yy % 16 == y) & ((xx + o + (yy // 16) * 24) % 64 < 26)] = rgb('#6c4030')
    elif style == 'moss':
        a[:] = rgb('#3c6848')
        a[((xx % 16 == 4) | (xx % 16 == 5)) & ((yy % 16 == 4) | (yy % 16 == 5))] = rgb('#588460')
        a[((xx % 16 == 12) | (xx % 16 == 13)) & ((yy % 16 == 12) | (yy % 16 == 13))] = rgb('#588460')
    elif style == 'pond':
        a[:] = rgb('#28607c')
        for o, y in ((0, 3), (18, 11)):
            w = (xx + o + (yy // 16) * 8) % 32
            a[(yy % 16 == y) & (w < 12)] = rgb('#4888a0')
            a[(yy % 16 == y + 1) & (w > 11) & (w < 17)] = rgb('#4888a0')
    # the print: soft shadow, white border, a hair of shade on the lower right
    sh = (xx >= 6) & (xx < 255) & (yy >= 6) & (yy < 198)
    a[sh] = (a[sh] * .55).astype(np.uint8)
    pr = (xx >= 3) & (xx < 253) & (yy >= 3) & (yy < 195)
    a[pr] = rgb('#f8f4e8')
    a[pr & ((yy == 194) | (xx == 252))] = rgb('#c8bcb0')
    a[(xx >= 7) & (xx < 249) & (yy >= 7) & (yy < 177)] = rgb('#d8d0c4')
    # masking tape over the top corners
    for x0, s in ((-4, 1), (228, -1)):
        for y in range(0, 18):
            for x in range(32):
                u = x if s > 0 else 31 - x
                k = u + y
                if 14 <= k < 26 and 0 <= x0 + x < 256 and u < 26 and y < 22:
                    c = '#e8d8a0' if k < 24 else '#d0b880'
                    if k == 14:
                        c = '#f8ecc0'
                    a[y, x0 + x] = rgb(c)
    hole = (xx >= 8) & (xx < 248) & (yy >= 8) & (yy < 176)
    tape = np.zeros_like(hole)
    for x0, s in ((-4, 1), (228, -1)):
        for y in range(0, 18):
            for x in range(32):
                u = x if s > 0 else 31 - x
                if 14 <= u + y < 26 and 0 <= x0 + x < 256 and u < 26:
                    tape[y, x0 + x] = True
    return a, hole & ~tape


def page_data(style):
    """-> tiles bytes (tile 0 clear, 1 black), 32x32 map, palette of 16"""
    if style is None:
        a = np.zeros((224, 256), int)
        cols = [(0, 0, 0), (0, 0, 0)]
    else:
        im, hole = page(style)
        im = (im >> 3).astype(int)
        code = im[..., 0] << 10 | im[..., 1] << 5 | im[..., 2]
        u = [v for v in np.unique(code[~hole])]
        assert len(u) <= 14, (style, len(u))
        cols = [(0, 0, 0), (0, 0, 0)] + [((v >> 10) * 8, (v >> 5 & 31) * 8, (v & 31) * 8) for v in u]
        a = np.searchsorted(u, code.clip(u[0], u[-1])) + 2
        a[hole] = 0
    T = [np.zeros(64, int), np.ones(64, int) * (1 if style else 4)]
    seen = {T[0].tobytes(): 0, T[1].tobytes(): 1}
    m = np.zeros((32, 32), '<u2')
    m[28:] = 1 | (0x3C00 if style else 0x2000)       # full pictures own palette 7: black is entry 4 of palette 0
    for i, t in enumerate(cut(a[..., None])[..., 0]):
        t = t.reshape(8, 8)
        for fl, b in ((0, t), (1, t[:, ::-1]), (2, t[::-1]), (3, t[::-1, ::-1])):
            k = np.ascontiguousarray(b).tobytes()
            if k in seen:
                n = seen[k]
                break
        else:
            n, fl = len(T), 0
            seen[np.ascontiguousarray(t).tobytes()] = n
            T.append(t.reshape(64))
        m[i // 32, i % 32] = n | 0x3C00 | (fl & 1) << 14 | (fl >> 1) << 15
    assert len(T) <= 64, (style, len(T))
    return tiles4(np.array(T).astype(np.uint8)).tobytes(), m, cols + [(0, 0, 0)] * (16 - len(cols))


# ---- lettering
TXTPAL = [(0, 0, 0), (0x40, 0x30, 0x48), (0xA8, 0x98, 0xA0), (0xD0, 0x38, 0x40),       # ink on the print
          (0, 0, 0), (0xF8, 0xF4, 0xDC), (0x20, 0x14, 0x28), (0xD0, 0xB8, 0x90),       # cream on the page
          (0, 0, 0), (0xF8, 0xD0, 0x58), (0x20, 0x14, 0x28), (0xE0, 0x98, 0x38),       # headings
          (0, 0, 0), (0xF0, 0x58, 0x58), (0x20, 0x14, 0x28), (0xF8, 0xF4, 0xDC)]


def letter(rows, base, room):
    """rows: [(index image 256 wide, BG3 palette)] -> tile bytes, map words"""
    T, m = [], []
    for a, pal in rows:
        for t in cut(a[..., None])[..., 0]:
            if not t.any():
                m.append(0x2000)
                continue
            k = t.tobytes()
            keys = [x.tobytes() for x in T]
            if k in keys:
                n = keys.index(k)
            else:
                n = len(T)
                T.append(t)
            m.append((base + n) | pal << 10 | 0x2000)
    assert len(T) <= room, (len(T), room)
    return tiles2(np.array(T)).tobytes(), np.array(m, '<u2').tobytes()


def shade_letters(a, c=3):
    """the lower half of each stroke in the third colour"""
    a = a.copy()
    y = np.where((a == 1).any(1))[0]
    if len(y):
        lo = a[y[0] + 7:]
        lo[lo == 1] = c
    return a


def ring(a):
    """small capitals over a picture: dark all the way round, not just below"""
    o = np.pad(a == 1, 1)
    r = np.zeros_like(o)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            r |= np.roll(o, (dy, dx), (0, 1))
    return np.where(o, 1, np.where(r, 2, 0))[1:-1, 1:-1].astype(np.uint8)


# ---- the programme
from album import BEST_HEADS, CAST_HEADS, EVENTS, ITEMS, banner, stickers  # noqa: E402


TXT_FREE = (1, 2, 3, 4, 8, 12, 13, 14, 15)   # palette 0 entries a title picture's lettering doesn't use


def title_layer(name):
    """an event's name for BG2 -> [(vram, bytes)], the 16 colours it shares with the lettering at the foot"""
    col, al = banner(name)
    px = np.round(col[al] / 255 * 31)
    u, cnt = np.unique(px, axis=0, return_counts=True)
    pal = np.round(np.array(TXTPAL, float) / 255 * 31)
    have = [i for i in range(1, 16) if i not in TXT_FREE]
    for i in TXT_FREE:
        d = np.min([((u - pal[j]) ** 2).sum(1) for j in have], 0) * cnt ** .5
        pal[i] = u[d.argmax()]
        have.append(i)
    a = np.zeros(al.shape, np.uint8)
    a[al] = ((px[:, None] - pal[None, 1:]) ** 2).sum(-1).argmin(1) + 1
    # tiles 1-255 sit under the picture's map at $7000, 320 on above it
    room = [i for i in range(1, 256)] + list(range(320, 512))
    seen, m = {}, np.zeros((64, 32), '<u2')
    for i, t in enumerate(cut(a[..., None])[..., 0]):
        t = t.reshape(8, 8)
        if not t.any():
            continue
        for fl, b in ((0, t), (1, t[:, ::-1]), (2, t[::-1]), (3, t[::-1, ::-1])):
            k = np.ascontiguousarray(b).tobytes()
            if k in seen:
                break
        else:
            fl, k = 0, np.ascontiguousarray(t).tobytes()
            seen[k] = room[len(seen)]
        m[i // 32, i % 32] = seen[k] | 0x2000 | (fl & 1) << 14 | (fl >> 1) << 15
    T = np.zeros((512, 64), np.uint8)
    for k, n in seen.items():
        T[n] = np.frombuffer(k, np.uint8)
    d = tiles4(T)
    lo = min(len(seen) + 1, 256)
    r = [(V_BG2MAP, m.tobytes()), (V_OBJ, d[:lo].tobytes())]
    if len(seen) > 255:
        r.append((V_OBJ + 320 * 16, d[320:320 + len(seen) - 255].tobytes()))
    return r, pal * 255 / 31, len(seen)


def iris():
    """HDMA window tables: 16 steps of a circle, then 16 of a heart"""
    res = []
    for shape in (0, 1):
        cx, cy = 128, 96
        for k in range(16):
            r = (k / 15) ** 1.35 * (172 if shape == 0 else 210)
            L = []
            for y in range(224):
                d = y + .5 - cy
                if shape == 0:
                    w = math.sqrt(max(0, r * r - d * d))
                    a, b = cx - w, cx + w
                else:                                # (x^2+y^2-1)^3 = x^2 y^3, solved by scanning
                    v = -(d / max(r, .1)) * 1.22 + .12
                    xs = np.linspace(0, 1.3, 90)
                    ok = (xs ** 2 + v * v - 1) ** 3 - xs ** 2 * v ** 3 <= 0
                    w = xs[ok].max() * r if ok.any() else 0
                    a, b = cx - w, cx + w
                if b - a < 1:
                    L += [255, 0]
                else:
                    L += [int(max(0, a)), int(min(255, b))]
            res.append(bytes([0x80 | 112]) + bytes(L[:224]) + bytes([0x80 | 112]) + bytes(L[224:]) + b'\0')
    return res


def build():
    from lettering import small, text, width
    rom = Rom()
    n = len(ITEMS)
    rom.b[0] += bytes(32 * (n + len(EVENTS)))                     # the item table, filled in at the end
    fr, h = frames([i['pic'] for i in ITEMS + EVENTS])
    pages, items, info = {}, [], []
    black = (np.ones((32, 32), '<u2') | 0x3C00).tobytes()
    black0 = (np.ones((32, 32), '<u2') | 0x2000).tobytes()
    sheet = stickers()
    from multiprocessing import get_context
    with get_context('spawn').Pool(min(18, max(2, (os.cpu_count() or 4) - 2))) as p:
        conv = dict(p.map(_conv, [(i['pic'], h[i['pic']], *fr[i['pic']]) for i in ITEMS + EVENTS], chunksize=1))
    for k, it in enumerate(ITEMS):
        name = it['pic']
        q = conv[name]
        wide = q['size'][0] > 32
        full = q['size'][0] >= 32
        load, anim, nt = animate(rom, name, q, full, {a: SFX[b] for a, b in it.get('sfx', {}).items()})
        if wide:
            m = np.frombuffer(load[1][1], '<u2').reshape(64, 32).copy()
            ft = film(m, nt + 1)
            load[1] = (V_BG1MAP, m.tobytes())
            load.append((V_BG1 + (nt + 1) * 16, tiles4(ft).tobytes()))
        st = None if full else it.get('page', 'kraft')
        if st not in pages:
            pages[st] = page_data(st)
        pt, pm, pp = pages[st]
        load += [(V_BG2MAP, pm.tobytes()), (V_BG2MAP + 1024, black0 if full else black), (V_OBJ, pt)]
        # stickers / word art: sprite sheet rows from tile 64
        spr = b''
        opal = np.zeros((2, 16, 3))
        if it.get('art'):
            tiles, lst, opal = sheet[it['art']]
            load.append((V_OBJ + 64 * 16, tiles))
            spr = bytes((len(lst),)) + b''.join(bytes(e) for e in lst)
        # caption on the print, or on the picture's own dark foot
        ct, cm = letter([(text(it['cap'], y=4), 0)], T_CAP, 64)
        if not full:
            load.append((V_CAP, ct))
        def mv(a):                                     # shift: words that step aside for something in the picture
            k = it.get('shift', 0)
            x = np.where(a.any(0))[0]
            assert not k or not len(x) or 0 <= x[0] + k and x[-1] + k < 256, it['cap']
            return np.roll(a, k, 1)
        cards = []
        for j, c in enumerate(it['cards']):
            hd, ln = c[0], c[1]
            assert width(ln) <= 236, ln
            tt, tm = letter([(mv(ring(small(hd))), 2), (mv(shade_letters(text(ln, y=1, shadow=True))), 1)], T_CARD[j & 1], 96)
            cards.append((tt, tm, c[2] if len(c) > 2 else 215))
        nav = '< %d OF %d >' % (k + 1, n)
        if full:
            tt, tm = letter([(mv(ring(small(nav))), 2), (mv(shade_letters(text(it['cap'], y=1, shadow=True))), 1)], T_CARD[0], 96)
        else:
            tt, tm = letter([(small(''), 2), (shade_letters(text(nav, y=1, shadow=True)), 1)], T_CARD[0], 96)
        ent = lambda tt, tm, d: p24(rom.at(chunk_bytes(records(rom, [((T_CARD[0] if d[1] == 0 else T_CARD[1]) * 8 + 0x4000, tt)])))) + p24(rom.at(tm)) + struct.pack('<H', d[0])
        cb = b''.join(ent(tt, tm, (d, j & 1)) for j, (tt, tm, d) in enumerate(cards))
        cs = chunks(records(rom, load))
        lb = bytes((len(cs),)) + b''.join(chunk_bytes(c) for c in cs)
        pal = np.zeros((256, 3))
        pal[:16] = TXTPAL
        pal[112:128] = pp
        k = len(q['pal'])
        pal[16:16 + 16 * k] = np.concatenate([np.zeros((k, 1, 3)), q['pal'] * 255 / 31], 1).reshape(-1, 3)
        pal[192:224] = np.asarray(opal).reshape(32, 3)
        pan = it.get('pan', (0xFFFF, 0xFFFF))
        if wide:                                                   # starts here, stops there (bg1x)
            pan = 0, q['size'][0] * 8 - 256
        rec = bytes((full * F_FULL | wide * F_WIDE | bool(it.get('cast')) * F_CAST | (F_WAVE if it.get('art', '').startswith('w_') else 0), TR[it.get('tr', 'flash')], SFX[it.get('snd', 'none')], len(cards)))
        rec += p24(rom.at(lb)) + p24(rom.at(roll_tables(q, pal, 2 if wide else 0 if full else 1))) + p24(anim or 0) + p24(rom.at(cm)) + p24(rom.at(cb)) + p24(rom.at(ent(tt, tm, (0, 0))))
        rec += p24(rom.at(spr) if spr else 0) + bytes((SFX['thunk'] if spr else 255,)) + struct.pack('<HH', *pan) + bytes((full and not wide, it.get('best', -1) + 1))
        assert len(rec) == 32
        items.append(rec)
        info.append((name, nt, len(q['maps']), len(q['tiles']), sum(c[2] for c in cards)))
    # the title picture before each event: records n, n + 1, ...
    for e in EVENTS:
        q = conv[e['pic']]
        load, anim, nt = animate(rom, e['pic'], q, True, {})
        ups, pal16, tn = title_layer(e['name'])
        cs = chunks(records(rom, load + ups))
        lb = bytes((len(cs),)) + b''.join(chunk_bytes(c) for c in cs)
        pal = np.zeros((256, 3))
        pal[:16] = pal16
        k = len(q['pal'])
        pal[16:16 + 16 * k] = np.concatenate([np.zeros((k, 1, 3)), q['pal'] * 255 / 31], 1).reshape(-1, 3)
        assert width(e['cap']) <= 236
        tt, tm = letter([(ring(small(e['place'])), 2), (shade_letters(text(e['cap'], y=1, shadow=True)), 1)], T_CARD[0], 96)
        rec = bytes((F_FULL, TR['fade'], SFX[e['snd']], 0)) + p24(rom.at(lb)) + p24(rom.at(roll_tables(q, pal, 0))) + p24(anim or 0) + p24(0) + p24(0)
        rec += p24(rom.at(ent(tt, tm, (0, 0)))) + p24(0) + bytes((255,)) + struct.pack('<HH', 0xFFFF, 0xFFFF) + bytes((1, 0))
        assert len(rec) == 32
        items.append(rec)
        info.append((e['pic'], nt, len(q['maps']), len(q['tiles']), tn))
    # the credits' own letters, for names nobody knew when this was baked:
    # ascii 32-90 -> offset, advance; then 16 rows of two planes, left-aligned words
    from lettering import GLYPH
    glyphs, index = b'', b''
    for c in range(32, 91):
        ch = chr(c)
        if ch not in GLYPH:
            index += struct.pack('<HH', 0, 4)
            continue
        gw = GLYPH[ch].shape[1]
        a = shade_letters(text(ch, w=16, x=1, y=1, shadow=True))
        assert gw + 2 <= 9 and not a[:, gw + 2:].any(), ch
        bits = 1 << np.arange(15, -1, -1)
        index += struct.pack('<HH', len(glyphs) + 236, gw + 1)
        glyphs += b''.join(struct.pack('<HH', int(((r & 1) * bits).sum()), int(((r >> 1) * bits).sum())) for r in a.astype(int))
    font_at = rom.at(index + glyphs)
    heads = b''
    steps = {it['best']: it.get('shift', 0) for it in ITEMS if 'best' in it}
    for q, h in enumerate(CAST_HEADS + BEST_HEADS):
        for s in (0, 1):
            tt, tm = letter([(np.roll(ring(small(h)), steps.get(q - len(CAST_HEADS), 0), 1), 2), (text('', y=1), 1)], T_CARD[s], 32)
            heads += ent(tt, tm, (0, s))
    heads_at = rom.at(heads)
    ir = iris()
    ia = rom.at(b''.join(ir))
    rom.b[0][:32 * len(items)] = b''.join(items)
    used = [i for i, b in enumerate(rom.b) if b]
    inc = ['; generated by tools/art_gallery.py', 'GAL_N = %d' % n, 'GAL_ITEMS = $%06X' % (BANK0 << 16 | 0x8000), 'GAL_IRIS = $%06X' % ia,
           'GAL_IRIS_SIZE = %d' % len(ir[0]), 'GAL_FONT = $%06X' % font_at, 'GAL_HEADS = $%06X' % heads_at, 'GAL_HEAD_N = %d' % len(CAST_HEADS), 'GAL_BEST_X = %d' % steps[6], 'T_CARD0 = %d' % T_CARD[0], 'T_CARD1 = %d' % T_CARD[1]]
    for i in used:
        out('gal_%02X.bin' % (BANK0 - 0x80 + i), rom.b[i])
        inc += ['.segment "PHOTO%02X"' % (BANK0 - 0x80 + i), '.incbin "gal_%02X.bin"' % (BANK0 - 0x80 + i)]
    with open(os.path.join(BUILD, 'gal_data.inc'), 'w') as f:
        f.write('\n'.join(inc) + '\n')
    with open(os.path.join(BUILD, 'gal_info.txt'), 'w') as f:
        for i in info:
            f.write('%-10s slots %4d  frames %2d  tiles %4d  hold %d\n' % i)
    return '%d pictures, %d KB in %d banks, %d s of credits' % (n, rom.used() // 1024, len(used), sum(i[4] for i in info[:n]) // 60)


if __name__ == '__main__':
    print(build())
    print(open(os.path.join(BUILD, 'gal_info.txt')).read())
