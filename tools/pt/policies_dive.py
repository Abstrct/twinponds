"""POLAR DIVE bots. They read ev_ram (src/ev_dive.s, the first VARs).

The good ones play like a hand does: strokes and rungs on a beat of their own,
and in the air they watch the needle and let go when it should be in the green,
give or take a few frames. So latency costs them accuracy, not their minds.

dive_diver   the human yardstick (CURVE): a tuck each time, a twist on the
             second dive, lets go in the green, more or less. Like a person it
             learns its own lag (from its first step to the first movement) and
             presses that much early
dive_ace     the record chaser: right on the edge, right on the gold, and
             something extra in each
dive_first   a first-timer who read the card: holds RIGHT, jumps somewhere
             near the edge, one tuck, lets go near the green, swims and climbs
             too fast
dive_told    never read the card: holds RIGHT, and does what the sign says, a third of
             a second after it says so
dive_dawdle  dives like dive_diver, swims and climbs at half the pace; dive_flatout as fast as arms go
dive_flopper lies flat on purpose; dive_cannon holds the tuck all the way
dive_frozen  dives once properly, then floats there: the rescue, every time"""
from policies import Policy, A, B, X, Y, UP, LEFT, RIGHT

GROUND, CROUCH, AIR, SPLASH, GASP, SWIM, CLIMB, OUT, ICE, BOW, DONE = range(11)
OFF = ['st', 't', 'dive', 'hx', 'hy', 'vx', 'vy', 'ang', 'spin', 'tleft', 'power', 'swnext', 'gap', 'rung', 'cold', 'base',
       's0', 's1', 's2', 's3', 's4', 'omega', 'pose', 'perr', 'beer']
SIGNED = {'hy', 'vy', 'spin', 'omega', 'perr'}


class _Dive(Policy):
    jump_at = 98            # px, middle of the good zone
    every = 1
    beat, rungs = 15, 18    # frames a stroke, frames a rung
    settle = 8              # frames to wait and see after a correction
    lag = 0

    def read(self):
        r = self.game.core.peek(self.game.sym['ev_ram'], len(OFF) * 2)
        s = {}
        for i, n in enumerate(OFF):
            v = r[i * 2] | r[i * 2 + 1] << 8
            s[n] = v - 65536 if n in SIGNED and v & 0x8000 else v
        return s

    def act(self, t, tel, rng):
        s = self.read()
        f = {GROUND: self.ground, AIR: self.air, SWIM: self.swim, CLIMB: self.climb}.get(s['st'])
        return f(s, t, rng) if f else 0

    def ground(self, s, t, rng):
        self.push, self.wait = 0, 0
        x = s['hx'] / 64
        if s['t'] < 14:
            self.moved = False
            return 0
        if not self.moved and s['power']:
            self.moved = True
            self.lag = max(0, s['t'] - 15)
        if x + s['vx'] / 64 * (1 + self.lag) >= self.jump_at:
            return RIGHT | A
        return RIGHT if s['t'] % 9 < 6 else 0

    def aim(self, s):
        """one nudge, sized to the error, then hands off to see"""
        if self.push:
            self.push -= 1
            return self.side
        if self.wait:
            self.wait -= 1
            return 0
        e = s['perr']
        if abs(e) <= 8 or s['tleft'] < 6 + self.lag:
            return 0
        gain = 20 * min(28, max(6, s['tleft'] * .75)) / 256
        self.push = max(1, min(14, round(abs(e) / gain * .8)))
        self.side = LEFT if e > 0 else RIGHT
        self.wait = self.settle + self.push + self.lag
        self.push -= 1
        return self.side

    def swim(self, s, t, rng):
        k = s['t'] // self.beat
        return 0 if s['t'] % self.beat > self.beat * .6 else (RIGHT if k % 2 else LEFT)

    def climb(self, s, t, rng):
        return A if s['t'] % self.rungs > self.rungs - 7 else 0


class dive_diver(_Dive):
    slack = 4.5             # frames, one sigma, off the middle of the green

    def ground(self, s, t, rng):
        self.off = rng.gauss(0, self.slack)
        return super().ground(s, t, rng)

    def air(self, s, t, rng):
        if s['dive'] == 1 and s['t'] < 26:
            return B | RIGHT if s['t'] < 5 else RIGHT
        return A | RIGHT if s['tleft'] > 24 + self.off + self.lag else 0


class dive_ace(dive_diver):
    jump_at = 102
    beat, rungs = 13, 15
    slack = 1.2

    def air(self, s, t, rng):
        d, el = s['dive'], s['t']
        if d >= 1 and el < 25:
            return B | RIGHT if el < 5 else RIGHT
        if d == 2 and el < 40:
            return Y | RIGHT
        return A | RIGHT if s['tleft'] > 24 + self.off + self.lag else 0


class dive_flopper(_Dive):
    def air(self, s, t, rng):
        e = s['perr']
        if s['tleft'] < 60:
            return X | ((RIGHT if e > 0 else LEFT) if abs(e) < 58 else 0)
        return A


class dive_cannon(_Dive):
    def air(self, s, t, rng):
        return A | RIGHT


class dive_first(_Dive):
    jump_at = 88
    o, lean = 24, False     # if it joins a run already under way
    beat, rungs = 11, 13

    def ground(self, s, t, rng):
        if s['t'] < 3:
            self.o = rng.gauss(24, 11)              # sees the needle, isn't quick about it
            self.lean = rng.random() < .5           # and may still have RIGHT held from the run
        self.push = self.wait = 0
        x = s['hx'] / 64
        if s['t'] < 40:
            return 0
        return RIGHT | (A if x >= self.jump_at and s['t'] % 2 else 0)

    def air(self, s, t, rng):
        return A | (RIGHT if self.lean else 0) if self.o < s['tleft'] < 80 else 0


class dive_dawdle(dive_diver):
    beat, rungs = 30, 36


class dive_flatout(dive_diver):
    beat, rungs = 10, 12


class dive_told(_Dive):
    late = 20
    beat, rungs = 12, 16

    def sign(self):
        r = self.game.core.peek(self.game.sym['txt_map'] + 5 * 64, 64)      # PILL_ROW
        return ''.join(chr(c - 96) if 128 <= c < 192 else ' ' for c in r[::2]).strip()

    def act(self, t, tel, rng):
        q = self.__dict__.setdefault('said', [])
        q.append(self.sign())
        self.now = q[-1 - self.late] if len(q) > self.late else ''
        return super().act(t, tel, rng)

    def ground(self, s, t, rng):
        self.o, self.got = None, 0
        return RIGHT | (A if self.now == 'PRESS A ON THE STRIPES' and s['t'] % 2 else 0)

    def air(self, s, t, rng):
        if self.now == 'HOLD A: TUCK AND SPIN':
            self.got = 1
        if self.now == 'LET GO OF A IN THE GREEN' and 12 < s['tleft'] < 30:     # ...once he's seen the needle get there
            self.got = 2
        return RIGHT | (A if self.got == 1 else 0)


class dive_frozen(dive_diver):
    def swim(self, s, t, rng):
        return 0


class dive_wiggle(Policy):
    """left, right, left, right, A: never looks"""

    def act(self, t, tel, rng):
        return (LEFT if t // 8 % 2 else RIGHT) | (A if t % 10 < 4 else 0)


class dive_run_a(Policy):
    """hold RIGHT, mash A"""

    def act(self, t, tel, rng):
        return RIGHT | (A if t % 6 < 3 else 0)


POLICIES = {c.__name__: c for c in (dive_diver, dive_ace, dive_flopper, dive_cannon, dive_first, dive_told, dive_dawdle, dive_flatout, dive_frozen, dive_wiggle, dive_run_a)}
DEFAULTS = {'dive': ['idle', 'hold_a', 'mash_a', 'hold_right', 'random_input', 'dive_run_a', 'dive_wiggle',
                     'dive_first', 'dive_told', 'dive_dawdle', 'dive_flatout', 'dive_frozen', 'dive_cannon', 'dive_flopper', 'dive_diver', 'dive_ace']}
CURVE = {'dive': 'dive_diver'}
