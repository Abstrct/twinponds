"""GO FLY A KITE bots.

kite_ace      plays for variety: rides the gauge near the orange, eases off as a gust
              arrives, loops above the clouds, swerves for balloons, updrafts and geese,
              dives to kiss the pond, climbs again; wide of the lightning in the storm
kite_steady   only balances the gauge: A when it's low, B when it's high; never steers
kite_newbie   read the card: holds A until it's frightened, then B until it's
              limp, 20-frame hands, wanders about with the d-pad
kite_obey     does what the signs and the coin say, a third of a second late, and nothing else
kite_loops    holds RIGHT and balances: loops from anywhere (an exploit check)
kite_eights   the old exploit: figure eights for ever, one loop each way
kite_chain    the other one: a four-loop chain, straighten up, and again
kite_high     climbs as high as it can and stays there; no tricks (a look at the top)
kite_kiss     dives for the pond over and over
kite_tree     swings past the tree's mouth over and over
All of them read only what the screen shows (gauge, kite, front, geese, ring, balloon)."""
import os
import re
from policies import Policy, LEFT, RIGHT, A, B

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', 'ev_kite.s')


def layout():
    off, out, consts = 0, {}, {}
    for line in open(SRC):
        m = re.match(r'(N\w+)\s*=\s*(\d+)\s*(;|$)', line)
        if m:
            consts[m.group(1)] = int(m.group(2))
        m = re.match(r'VAR (\w+), ([\w*]+)', line)
        if m:
            out[m.group(1)] = off
            off += eval(m.group(2), {}, consts)
    return out, off


class _Kite(Policy):
    every = 1

    def read(self):
        if getattr(self, 'lay', None) is None:
            self.lay, self.n = layout()
            self.ev = self.game.sym['ev_ram']
        r = self.game.core.peek(self.ev, self.n)

        def w(name, d=0):
            o = self.lay[name] + d
            v = r[o] | r[o + 1] << 8
            return v - 65536 if v & 0x8000 else v
        self.w = w
        return dict(x=w('k_xq', 1), alt=w('k_aq', 1), th=(w('k_th') & 0xFFFF) >> 8, T=(w('k_t') & 0xFFFF) >> 8,
                    v=w('k_v') / 256, state=w('k_state'), st=w('k_st'), stall=w('k_stall'), ws=w('k_ws'), wf=w('k_wf'),
                    front=w('k_fx') / 16, time=w('k_time'), gon=w('k_gon'), gx=w('k_gx'), ga=w('k_ga'),
                    ron=w('k_ron'), rx=w('k_rx'), ra=w('k_ra'), av=w('k_av') / 256, kind=w('k_kind'), hat=w('k_hat'),
                    bal=w('k_bal'), bx=w('k_blx'), ba=w('k_bla'), storm=w('k_storm'), bolt=w('k_bt'), boltx=w('k_bx'), red=w('k_red'))

    def balance(self, s, lo, hi):
        """gauge inside lo..hi, ready for the front"""
        if s['ws'] == 1 and 0 < s['x'] - s['front'] < 70 or s['ws'] == 2:
            if s['wf'] > 0:
                lo, hi = lo - 35, hi - 35
            else:
                lo, hi = lo + 15, hi + 15
        if s['stall'] or s['T'] < lo:
            return A
        if s['T'] > hi:
            return B
        return 0

    def lead(self, s, n=8):
        """the needle where it's heading, not where it is"""
        h = self.hist = (getattr(self, 'hist', None) or [])[-n + 1:] + [s['T']]
        s['T'] = max(0, min(255, h[-1] + h[-1] - h[0]))

    def aim(self, s, dx):
        """lean the nose dx px to one side (or back upright)"""
        th = (s['th'] + 128) % 256 - 128
        want = max(-30, min(30, dx * 1.2))
        if abs(dx) < 7:
            return 0
        return RIGHT if th < want - 4 else LEFT if th > want + 4 else 0


class kite_steady(_Kite):
    def act(self, t, tel, rng):
        s = self.read()
        if s['state'] != 0:
            return 0
        return self.balance(s, 130, 170)


class kite_newbie(_Kite):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.mode, self.q, self.dir, self.dt = A, [], 0, 0

    def act(self, t, tel, rng):
        s = self.read()
        if s['state'] != 0:
            self.mode = A
            return 0
        self.q.append((s['T'], s['alt']))
        T, alt = self.q[max(0, len(self.q) - 20)]
        if T > 195:
            self.mode = B
        elif T < 105:
            self.mode = A
        self.dt -= 1
        if self.dt <= 0:
            self.dir = rng.choice([0, 0, 0, LEFT, RIGHT])
            self.dt = rng.randrange(10, 60)
        return self.mode | (self.dir if alt > 60 else 0)


class kite_loops(_Kite):
    def act(self, t, tel, rng):
        s = self.read()
        return RIGHT | (self.balance(s, 130, 170) if s['state'] == 0 else 0)


class kite_ace(_Kite):
    home = 330                      # above the clouds
    spins = 4
    dives = 2                       # every other trick
    low = 28
    ride = (168, 196)

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.do, self.dir, self.turned, self.last, self.rest, self.n = 'climb', LEFT, 0, None, 0, 0

    def act(self, t, tel, rng):
        s = self.read()
        if s['state'] != 0:
            self.do, self.last, self.hist, self.rest = 'climb', None, None, 0
            return 0
        self.lead(s)
        th, last = s['th'], self.last
        self.last = th
        d = 0 if last is None else (th - last + 128) % 256 - 128
        up = th < 30 or th > 226
        gust = s['ws'] == 1 and s['x'] - s['front'] < 110 and s['wf'] > 0
        geese = s['gon'] == 1 and s['x'] - 85 < s['gx'] < 330
        self.rest -= 1
        if self.do == 'spin':
            self.turned += abs(d)
            low = 150 if s['alt'] > 100 else 95
            if self.turned > 256 * self.spins - 40 or geese and up or s['alt'] < low and (th < 60 or th > 196) or s['bolt'] and abs(s['boltx'] - s['x']) < 30 and up:
                self.do, self.rest = 'climb', 100
            return (self.dir if self.do == 'spin' else 0) | self.balance(s, 125, 165)
        if self.do == 'dive':                                   # nose over to the left, then straight down
            if s['alt'] < self.low or t - self.t0 > 200:
                self.do = 'pull'
            return (LEFT if not 112 < th < 170 else 0) | self.balance(s, 115, 165)
        if self.do == 'pull':
            if th > 232 or th < 40:
                self.do, self.rest = 'climb', 60
            return RIGHT | self.balance(s, 130, 180)
        m, (lo, hi) = 0, self.ride
        if geese:                                               # hold just above them
            e = s['ga'] + 36 - s['alt']
            lo, hi = (165, 195) if e > 4 else (90, 112) if e < -10 else (118, 140)
        elif s['bolt']:                                         # it dares you: go and get it
            m = self.aim(s, s['boltx'] - s['x'])
        elif s['ron'] and abs(s['ra'] - s['alt']) < 70:
            m = self.aim(s, s['rx'] - s['x'])
        elif s['bal'] < 0 and -90 < s['ba'] - s['alt'] < 20:
            m = self.aim(s, s['bx'] - s['x'])
        elif self.rest <= 0 and up and not gust and s['T'] < 205 and s['time'] > 90:
            if self.dives and self.n % self.dives == self.dives - 1 and 125 < s['x'] < 180 and s['ws'] == 0 and s['alt'] < 460 and s['storm'] == 0:
                self.do, self.t0 = 'dive', t
                self.n += 1
            elif s['alt'] > (self.home if s['storm'] == 0 else 240):
                self.do, self.turned = 'spin', 0
                self.n += 1
                self.dir = LEFT if self.dir == RIGHT else RIGHT     # the string unwinds
        return m | self.balance(s, lo, hi)


class kite_eights(kite_ace):
    """one loop right, one loop left, for ever"""
    def act(self, t, tel, rng):
        s = self.read()
        if s['state'] != 0:
            self.last, self.hist, self.turned = None, None, 0
            return 0
        self.lead(s)
        th, last = s['th'], self.last
        self.last = th
        d = 0 if last is None else (th - last + 128) % 256 - 128
        if self.do != 'spin':
            if s['alt'] > 260:
                self.do, self.turned, self.dir = 'spin', 0, RIGHT
            return self.balance(s, 160, 190)
        self.turned += d
        if self.dir == RIGHT and self.turned > 262:
            self.dir, self.turned = LEFT, 0
        elif self.dir == LEFT and self.turned < -262:
            self.dir, self.turned = RIGHT, 0
        if s['alt'] < 110 and (th < 50 or th > 206):
            self.do = 'climb'
        return self.dir | self.balance(s, 140, 180)


class kite_chain(kite_ace):
    """four loops one way, a breath, four the other way"""
    dives = 0

    def act(self, t, tel, rng):
        s = self.read()
        self.rest = min(self.rest, 40)
        s2 = dict(s)
        m = super().act(t, tel, rng)
        return m if s2['state'] == 0 else 0


class kite_high(_Kite):
    def act(self, t, tel, rng):
        s = self.read()
        if s['state'] != 0:
            self.hist = None
            return 0
        self.lead(s)
        m = 0
        if s['bolt'] and abs(s['boltx'] - s['x']) < 30:
            m = RIGHT if s['boltx'] <= s['x'] else LEFT
        return m | self.balance(s, 180, 205)


class kite_kiss(_Kite):
    """climbs a little, dives for the pond, pulls out, again and again"""
    low = 45

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.phase = 0

    def act(self, t, tel, rng):
        s = self.read()
        if s['state'] != 0:
            self.phase = 0
            return 0
        th = s['th']
        if self.phase == 0:
            if s['alt'] > 150 and 125 < s['x'] < 170 and s['T'] > 125 and s['ws'] == 0:
                self.phase = 1
            return self.balance(s, 145, 180)
        if self.phase == 1:                         # nose over, to the left
            if s['alt'] < self.low:
                self.phase = 2
            return (LEFT if not 110 < th < 170 else 0) | self.balance(s, 120, 170)
        if th > 235 or th < 40:
            self.phase = 0
        return RIGHT | self.balance(s, 130, 180)


class kite_tree(_Kite):
    """leans over to the tree at its height, and away again"""
    def act(self, t, tel, rng):
        s = self.read()
        if s['state'] != 0:
            self.hist, self.away = None, 0
            return 0
        self.lead(s)
        self.away = max(0, getattr(self, 'away', 0) - 1)
        w = max(0, 124 - s['alt']) * .4
        if s['x'] > 224 - w - 18 and s['alt'] < 128:
            self.away = 60
        if s['alt'] < 100:
            lo, hi = 150, 180
        elif s['alt'] > 135:
            lo, hi = 95, 118
        else:
            lo, hi = 118, 145
        m = self.aim(s, -40 if self.away else 220 - s['x']) if s['st'] > 150 else 0
        return m | self.balance(s, lo, hi)


class kite_obey(_Kite):
    """a beginner who trusts the game: A when it says A, B when it says B, both let go when it says
    nothing, and a loop when it asks for one"""
    late = 20

    def act(self, t, tel, rng):
        s, w = self.read(), self.w
        if s['state'] != 0:
            self.q = []
            return 0
        m = 0
        if w('k_hot'):
            m = B
        elif w('k_low') or s['stall']:
            m = A
        elif w('k_ca') < 24:                        # "TAP A: CLIMB"
            m = A if t % 24 < 8 else 0
        elif w('k_ease') == 0 and s['alt'] > 130 and w('k_loops') == 0 and s['st'] > 300 and s['T'] > 100:
            m = RIGHT
        q = self.q = getattr(self, 'q', []) + [m]
        return q.pop(0) if len(q) > self.late else 0


class kite_tapper(_Kite):
    """has read the first line and nothing else: tap, tap, tap"""
    def act(self, t, tel, rng):
        self.read()
        return A if t % 30 < 8 else 0


class kite_literal(_Kite):
    """taps when it climbs too little, lets go when the needle leaves the green: a careful first go"""
    def act(self, t, tel, rng):
        s = self.read()
        q = self.q = getattr(self, 'q', []) + [s['T']]
        T = q[max(0, len(q) - 18)]
        if s['state'] != 0:
            return 0
        if T > 185:
            return B
        return A if T < 120 and t % 24 < 12 or T < 70 else 0


class kite_oneway(_Kite):
    """up there, and then the same loop for ever, with a hand on the string"""
    dirs = (RIGHT,)

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.on, self.n, self.turned, self.last = False, 0, 0, None

    def act(self, t, tel, rng):
        s = self.read()
        if s['state'] != 0:
            self.on, self.last = False, None
            return 0
        th, last = s['th'], self.last
        self.last = th
        self.turned += 0 if last is None else abs((th - last + 128) % 256 - 128)
        up = th < 50 or th > 206
        if not self.on:
            if s['alt'] > 260 and up:
                self.on, self.turned = True, 0
        elif s['alt'] < 130 and up or self.turned > 256 * 4 - 30:
            self.on = False
            self.n += 1
        return (self.dirs[self.n % len(self.dirs)] if self.on else 0) | self.balance(s, 140, 180)


class kite_mixer(kite_ace):
    """goes for whatever isn't in the row of stars yet"""
    def act(self, t, tel, rng):
        s = self.read()
        if s['state'] != 0:
            self.do, self.last, self.hist, self.rest = 'climb', None, None, 0
            return 0
        self.lead(s)
        w = self.w
        mix, lastk = w('k_mix'), w('k_last')
        th, last = s['th'], self.last
        self.last = th
        d = 0 if last is None else (th - last + 128) % 256 - 128
        up = th < 30 or th > 226
        gust = s['ws'] == 1 and s['x'] - s['front'] < 110 and s['wf'] > 0
        geese = s['gon'] == 1 and s['x'] - 85 < s['gx'] < 330
        self.rest -= 1
        if self.do == 'spin':
            self.turned += d if self.dir == RIGHT else -d
            low = 150 if s['alt'] > 100 else 95
            if self.eight and self.turned > 262:
                self.dir, self.turned, self.eight = LEFT if self.dir == RIGHT else RIGHT, 0, False
            elif self.turned > 256 * self.want - 8 or geese and up or s['alt'] < low and (th < 60 or th > 196) or s['bolt'] and abs(s['boltx'] - s['x']) < 30 and up:
                self.do, self.rest = 'climb', 45
            return (self.dir if self.do == 'spin' else 0) | self.balance(s, 125, 165)
        if self.do == 'dive':
            if s['alt'] < self.low2 or t - self.t0 > 200:
                self.do = 'pull'
            return (LEFT if not 112 < th < 170 else 0) | self.balance(s, 115, 165)
        if self.do == 'pull':
            if th > 232 or th < 40:
                self.do, self.rest = 'climb', 40
            return RIGHT | self.balance(s, 130, 180)
        if self.do == 'tree':
            wd = max(0, 124 - s['alt']) * .4
            if s['x'] > 224 - wd - 18 and s['alt'] < 128:
                self.away = 60
            self.away = max(0, self.away - 1)
            if mix & 64 or t - self.t0 > 420 or s['bolt'] or geese:
                self.do, self.rest = 'climb', 30
            lo, hi = (150, 180) if s['alt'] < 100 else (95, 118) if s['alt'] > 135 else (118, 145)
            return self.aim(s, -40 if self.away else 220 - s['x']) | self.balance(s, lo, hi)
        m, (lo, hi) = 0, self.ride
        if geese:
            e = s['ga'] + 36 - s['alt']
            lo, hi = (165, 195) if e > 4 else (90, 112) if e < -10 else (118, 140)
        elif s['bolt']:
            m = self.aim(s, s['boltx'] - s['x'])
        elif s['ron'] and abs(s['ra'] - s['alt']) < 70:
            m = self.aim(s, s['rx'] - s['x'])
        elif s['bal'] < 0 and -90 < s['ba'] - s['alt'] < 20:
            m = self.aim(s, s['bx'] - s['x'])
        elif self.rest <= 0 and up and not gust and s['T'] < 205 and s['time'] > 90:
            loops_last = lastk >= 0 and lastk < 8
            can = []
            if s['alt'] > 230:
                for bit, n, dr, e in ((1, 1, RIGHT, 0), (2, 1, LEFT, 0), (8, 1, LEFT, 1), (4, 3, RIGHT, 0)):
                    if not mix & bit:
                        can.append(('spin', n, dr, e))
            if 125 < s['x'] < 180 and s['ws'] == 0 and s['alt'] < 460 and s['storm'] == 0:
                if not mix & 32:
                    can.append(('dive', 28, 0, 0))
                if not mix & 16:
                    can.append(('dive', 47, 0, 0))
            if s['alt'] < 240 and not mix & 64 and s['st'] > 150 and s['ws'] == 0:
                can.append(('tree', 0, 0, 0))
            if can:
                c = can[rng.randrange(len(can))]
                self.do, self.t0, self.turned, self.away = c[0], t, 0, 0
                self.want, self.dir, self.eight, self.low2 = c[1], c[2], c[3], c[1]
        return m | self.balance(s, lo, hi)


class kite_mixer_soso(kite_mixer):
    """the same ideas with ordinary hands: a fifth of a second late, and slower to start the next one"""
    late = 9

    def act(self, t, tel, rng):
        m = super().act(t, tel, rng)
        if self.do == 'climb' and self.rest in (39, 44):
            self.rest += 70
        q = self.lq = getattr(self, 'lq', []) + [m]
        return q.pop(0) if len(q) > self.late else 0


POLICIES = {c.__name__: c for c in [kite_ace, kite_steady, kite_newbie, kite_obey, kite_loops, kite_eights, kite_chain, kite_high, kite_kiss, kite_tree, kite_tapper, kite_literal, kite_oneway, kite_mixer, kite_mixer_soso]}
DEFAULTS = {'kite': ['idle', 'hold_a', 'mash_a', 'hold_right', 'random_input', 'kite_loops', 'kite_eights', 'kite_chain', 'kite_steady', 'kite_newbie', 'kite_obey', 'kite_high', 'kite_kiss', 'kite_tree', 'kite_tapper', 'kite_literal', 'kite_oneway', 'kite_mixer_soso', 'kite_mixer', 'kite_ace']}
CURVE = {'kite': 'kite_ace'}
