"""Backyard Badminton bots.

They look at the birdie, the ring and the can the way a player does (through
ev_ram; the offsets are read out of src/ev_badm.s, so they can't go stale).
`badm_ace` is the skilled one. The others are people: they stand a few pixels
off, swing a few frames off, and don't think of everything.
"""
import os
import re

from policies import Policy, A, B, X, UP, LEFT, RIGHT

_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', 'ev_badm.s')


def _offsets():
    out, n, nq = {}, 0, 14
    for line in open(_SRC):
        m = re.match(r'NUM_Q\s*=\s*(\d+)', line)
        if m:
            nq = int(m.group(1))
        m = re.match(r'\s+VAR\s+(\w+),\s*([\w*]+)', line)
        if m:
            out[m.group(1)] = n
            n += eval(m.group(2), {'NUM_Q': nq})
    return out, n


V, SIZE = _offsets()


class _Badm(Policy):
    pos = 0             # stands this far off, px
    swing = 0           # swings this far off, frames
    drops = 0.0         # how often it plays a drop / goes for the smash
    smash = 0.0
    sips = 0            # sips a rally it's willing to take
    low_can = 60        # ...and when it stops
    jump = 0.0
    dives = 0.0
    lost = 0.0          # how often it just doesn't see it

    def __init__(self):
        self.hit = -1
        self.held = 0
        self.plan = None
        self.lag = 0.0          # how late its own hands are: people learn that
        self.sent = []
        self.swung = None

    def w(self, name, i=0):
        o = V[name] + i
        v = self.r[o] | self.r[o + 1] << 8
        return v - 65536 if v & 0x8000 else v

    def act(self, t, tel, rng):
        m = self.think(t, tel, rng)
        # watch the pad come true, and get used to how long it takes
        pad = self.r[V['PAD1P']] | self.r[V['PAD1P'] + 1] << 8
        pad = sum(1 << i for i in range(12) if pad >> (15 - i) & 1)
        if not self.sent or self.sent[-1][1] != m:
            self.sent.append((t, m))
        for i, (t0, q) in enumerate(self.sent):
            if q == pad and i and t > t0:
                self.lag += (min(40, t - t0 - 1) - self.lag) * .2
                self.sent = self.sent[i:]
                break
        return m

    def think(self, t, tel, rng):
        g = self.game
        self.r = g.core.peek(g.sym['ev_ram'], SIZE)
        w = self.w
        st = self.r[V['R_ST']]
        me = (w('A_D') - w('LEAN')) / 256.                  # (at the net the ring goes in with your arm)
        soon = me + w('A_V') / 256. * self.lag
        if self.r[V['R_HITS']] != self.hit:                 # somebody hit it: think again
            self.hit = self.r[V['R_HITS']]
            self.plan = None
            if w('B_BY'):
                self.sipped = 0
        if st == 0:                                         # serve
            self.swung = None
            if self.r[V['R_SRV']] == 0:
                return A if t % 40 < 3 else 0
            return self.go(soon, 62)
        if st != 1:
            return 0
        if self.r[V['N_ST']] == 3 and w('B_BY') == 0:       # a can on the gravel
            return self.go(soon, 128 - (w('N_X') & 0xFFFF) / 256.)
        if self.r[V['N_ST']] == 2 and w('B_BY') == 0:
            m = self.go(soon, 128 - (w('N_X') & 0xFFFF) / 256. + 6)
            nh = w('N_H') / 256.
            if w('N_VH') < 0 and nh < 70 and t % 8 < 3:
                m |= A
            return m
        if w('B_BY') == 0 or self.r[V['B_ON']] != 1:        # his to hit
            if self.sips and w('BEER') > self.low_can and w('BUZZ') < 170 and self.r[V['A_ST']] == 0 \
                    and w('A_H') == 0 and not self.r[V['A_SW']] and self.sipped < self.sips and w('B_AGE') > 4:
                self.sipped += 1
                return X
            return self.go(soon, 60)
        # one coming in
        if self.plan is None:
            hi = rng.random()
            self.plan = dict(off=rng.gauss(0, self.pos), t=rng.gauss(0, self.swing), kind=None,
                             jump=rng.random() < self.jump, dive=rng.random() < self.dives, lost=rng.random() < self.lost)
            if hi < self.smash:
                self.plan['kind'] = RIGHT
            elif hi < self.smash + self.drops:
                self.plan['kind'] = LEFT
        p = self.plan
        if p['lost'] or self.r[V['P_ON']]:
            return 0
        age = w('B_AGE')
        over = w('P_TOV') and w('P_TOV') > age
        if over:
            left = w('P_TOV') - age
            want = 128 - (w('P_XOV') - 12)
            if abs(want - me) > left * 1.7 + 8:
                over = False
        if not over:
            left = w('P_TUN') - age
            want = 128 - (w('P_XUN') - 24)
        m = self.go(soon, want + p['off'])
        # can't get there: throw yourself at it
        land = (w('P_TG') - age)
        gap = me - (128 - w('B_LAND'))                       # + = lands ahead
        if p['dive'] and 6 < land < 26 and 44 <= gap < 90 and t % 6 < 3 and self.r[V['A_ST']] == 0:
            return A | RIGHT
        lead = 2.5 + self.lag + p['t']
        dx = (w('P_XOV') if over else w('P_XUN')) - (128 - soon) - (12 if over else 24)
        if left <= lead and abs(dx - w('SWX')) < 30 and left > -8:
            if self.r[V['A_SW']] == 0 and not self.held and self.swung != self.hit:
                self.held = 3
                self.swung = self.hit
        if self.held:
            self.held -= 1
            m = A
        gord = w('A_D', 2) / 256.
        if self.reads and over:                             # looks where he is before choosing
            p['kind'] = LEFT if gord > 72 else RIGHT if me < 84 else 0
        if self.r[V['A_SW']] or m & A:
            if p['kind']:
                m = (m & A) | p['kind']
            else:
                m &= A
        return m

    sipped = 0
    reads = False

    def go(self, me, want, near=3):
        if me - want > near:
            return RIGHT
        if want - me > near:
            return LEFT
        return 0


class badm_ace(_Badm):
    """places it, sips when it's safe, puts away the short ones"""
    pos, swing, drops, smash, sips, dives = 2, .5, .35, .45, 2, 1
    reads = True


class badm_good(_Badm):
    pos, swing, drops, smash, sips, dives, lost = 5, 1.6, .25, .35, 1, .6, .02


class badm_casual(_Badm):
    pos, swing, drops, smash, sips, dives, lost = 9, 3, .12, .25, 1, .3, .06


class badm_first(_Badm):
    """thirty seconds in: chases the ring, hits A, doesn't know about the rest"""
    pos, swing, drops, smash, sips, dives, lost = 13, 4.5, 0, .1, 0, .15, .12


class badm_right(badm_ace):
    """the same hands, one idea: RIGHT, every single time"""
    reads, smash, drops = False, 1.0, 0


class badm_same(badm_good):
    """good hands, RIGHT every time"""
    smash, drops = 1.0, 0


class _Plan(_Badm):
    """One pair of hands, any plan. aim: where every shot goes. drink: when"""
    pos, swing, dives, lost, jump = 3, 1.1, .8, .02, 0.
    aim, drink = 'read', 'sips'
    tip = 0

    def think(self, t, tel, rng):
        m = super().think(t, tel, rng)
        w = self.w
        if self.aim == 'mix' and self.plan is not None and self.plan.get('mix') is None:
            self.plan['mix'] = 1
            self.plan['kind'] = rng.choice((RIGHT, LEFT, None))
        if m & (LEFT | RIGHT | A) == A or (self.r[V['A_SW']] and self.r[V['B_ON']] == 1 and w('B_BY')):
            k = self.shot(w)
            if k is not None:
                m = (m & A) | k
        if self.tip:                                        # X down for a moment
            self.tip -= 1
            return X
        if self.drink != 'dry' and m & A == 0 and w('B_BY') == 0 and self.r[V['B_ON']] == 1 and self.r[V['R_ST']] == 1 \
                and self.r[V['A_ST']] == 0 and w('A_H') == 0 and not self.r[V['A_SW']] and w('BEER') > 0 \
                and 3 < w('B_AGE') < 34 and self.r[V['R_HITS']] > 1 and self.sipped < 1:
            if self.drink == 'drain' or w('BUZZ') < 44:     # one every time, or only when the last one's gone
                self.sipped += 1
                self.tip = 3
                return X
        return m

    def shot(self, w):
        if self.r[V['R_ST']] != 1:
            return None
        gord = w('A_D', 2) / 256.
        return {'right': RIGHT, 'left': LEFT, 'clear': 0, 'read': LEFT if gord > 72 else RIGHT, 'mix': None}[self.aim]


def _plan(hands, aim, drink):
    d = dict(aim=aim, drink=drink)
    if hands == 'ok':                                   # ordinary hands
        d.update(pos=7, swing=2.4, dives=.4, lost=.05)
    n = 'badm_%s_%s_%s' % (hands, aim, drink)
    return type(n, (_Plan,), d)


PLANS = [_plan(h, a, d) for h in ('pro', 'ok') for a in ('read', 'right', 'left', 'mix') for d in ('dry', 'sips', 'drain')]

POLICIES = {c.__name__: c for c in (badm_first, badm_casual, badm_good, badm_ace, badm_right, badm_same, *PLANS)}
DEFAULTS = {'badm': ['idle', 'hold_a', 'mash_a', 'hold_right', 'random_input',
                     'badm_first', 'badm_casual', 'badm_good', 'badm_ace', 'badm_right', 'badm_same']}
CURVE = {'badm': 'badm_ace'}
