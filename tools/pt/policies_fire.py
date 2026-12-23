"""SMOKE FOLLOWS YOU bots.

fire_newbie   read the card and no more: stands still, holds A, lets go some time after it
              looks golden, walks off when the smoke's in their face, shouts late
fire_camper   the CURVE bot. Everything it uses is on screen: how done the marshmallow is,
              where the smoke is and which way it's swinging, the meter, the hot coals. It roasts,
              lets go in the PERFECT window, turns back under the smoke when it closes in, shouts
              when it's caught with a good one on the stick
fire_ace      the same plus what isn't on the card: s'mores, smoked friends, blowing one out
fire_careful  a careful newcomer: does what the lines on screen say, no faster than a person would
fire_box      exploit check: camps at the s'more box, ignores the smoke, mashes out of the fits
fire_rooted   exploit check: the same good hands, and never touches the d-pad
fire_circler  exploit check: runs round and round holding A
"""
from policies import Policy, A, B, X, LEFT, RIGHT, UP, DOWN

PERF, PERFE = 162, 170           # T_PERF, T_PERFE in src/ev_fire.s
IN_IT = 7                        # SMK_IN: spots of twelve on your face
G_STATE, G_TIME, P_ANG, P_VEL, P_COUGH, P_HEARTS, P_SHOUTS, P_SMOKE = 2, 6, 16, 18, 40, 42, 44, 46
M_T, M_STAGE, M_NONE = 50, 54, 60
S_ANG, S_VEL, S_MODE = 92, 94, 96
HOT = 144
FR_ST, FR_ANG, C_CD = 248, 240, 320
L_ANG, L_N, SPOT = 738, 740, 24  # where the last golden came off: nearer than SPOT to it, the next is worth less
CO_NOW = 714                     # the coach line that's up


class Eyes(Policy):
    def look(self):
        if not hasattr(self, 'ev'):
            self.ev = self.game.sym['ev_ram']
        r = self.game.core.peek(self.ev, L_N + 2)
        self.r = r
        w = lambda o: r[o] | r[o + 1] << 8
        self.state, self.time = r[G_STATE], w(G_TIME)
        self.ang, self.sm = w(P_ANG) >> 8, w(S_ANG) >> 8
        self.cough, self.smoke = r[P_COUGH + 1], r[P_SMOKE]
        self.t, self.stage, self.none = w(M_T), r[M_STAGE], w(M_NONE)
        self.shouts, self.hot = r[P_SHOUTS], w(HOT) >> 8
        v = w(S_VEL)
        self.sv = v - 65536 if v & 0x8000 else v
        self.mode = r[S_MODE]
        self.ccd = w(C_CD)
        self.last = w(L_ANG)
        self.same = self.last > 255 and abs(self.gap(self.ang, self.last & 255)) < SPOT + 4
        self.line = r[CO_NOW]

    def gap(self, a, b):
        """signed, -128..127: how far round from a to b"""
        d = (b - a) & 255
        return d - 256 if d > 127 else d

    def way(self, up):
        """the d-pad that moves the angle up (True) or down from here"""
        a = self.ang
        if 32 <= a < 96:
            return LEFT if up else RIGHT
        if 160 <= a < 224:
            return RIGHT if up else LEFT
        if 96 <= a < 160:
            return UP if up else DOWN
        return DOWN if up else UP


class fire_newbie(Eyes):
    late = 14

    def act(self, t, tel, rng):
        self.look()
        if not hasattr(self, 'run'):
            self.run = 0
            self.dir = True
            self.let = 0
        if self.run > 0:
            self.run -= 1
            return A | self.way(self.dir) if self.t > 20 else self.way(self.dir)
        if self.smoke >= IN_IT and self.cough > 60:
            if self.cough > 150 and self.shouts and rng.random() < .03:
                return B
            if rng.random() < .05:
                self.run = rng.randrange(40, 90)
                self.dir = rng.random() < .5
        if self.let:
            self.let -= 1
            return 0
        if self.none:
            return 0
        if self.stage >= 2 and rng.random() < 1. / self.late:
            self.let = 12
            return 0
        return A


class fire_camper(Eyes):
    tricks = False

    def act(self, t, tel, rng):
        self.look()
        if not hasattr(self, 'run'):
            self.run, self.dir, self.keep = 0, True, 0
        g = self.gap(self.ang, self.sm)              # where the smoke is from you
        near = abs(g)
        closing = self.sv * (1 if g < 0 else -1) > 40
        hold = A if (self.t > 0 or self.run == 0) else 0
        if self.state != 0:
            return 0
        done = PERF <= self.t < PERFE
        if self.stage == 2 and not self.none:
            if self.tricks and self.ccd == 0 and self.r[FR_ST + 2] != 1 and self.t < 196:
                d = self.gap(self.ang, 234)
                if abs(d) < 17:
                    if done or self.run or self.t > 170:
                        return 0
                elif abs(d) < 100 and self.t >= 126 and self.time > 200:
                    return A | self.way(d > 0)
            if done or (self.t >= 128 and near < 20 and self.cough > 170):
                return 0
        if self.stage == 3:
            return 0
        if self.stage == 4 and self.tricks:
            return A | X if t % 8 < 4 else A
        if self.run:
            self.run -= 1
            if near > 90 and self.run < 40:
                self.run = 0
            return hold | self.way(self.dir)
        # caught with a good one on the stick: say the words
        if self.smoke >= IN_IT and self.shouts and self.cough > 60 and near < 20 and (self.t > 40 or self.cough > 130):
            return A | B if t % 8 < 4 else A
        left = max(0, PERF - self.t) / .57
        # stay if the meter will last; otherwise double back under it
        if self.smoke >= IN_IT and near < 34 and self.cough + left * 1.4 > 200:
            self.dir = g < 0 if self.sv == 0 else self.sv < 0
            self.run = 80
            return hold | self.way(self.dir)
        # nothing on the stick yet: off this spot (NEW SPOT PAYS MORE), to the hot coals if they're
        # near and clear, else a few steps out of the smoke
        if self.none or self.t < 15:
            d = self.gap(self.ang, self.hot)
            clear = abs(self.gap(self.hot, self.sm)) > 40
            if 14 < abs(d) < 70 and clear and (near > 30 or (d > 0) == (g < 0)):
                return self.way(d > 0)
            if self.same or (self.none and near < 40 and abs(d) > 14):
                return self.way(g < 0)
        return A if not self.none else 0


class fire_ace(fire_camper):
    tricks = True


class fire_careful(Eyes):
    """reads every line, half a second behind; lets go somewhere in the gold; walks out of the smoke"""

    def act(self, t, tel, rng):
        self.look()
        if not hasattr(self, 'run'):
            self.run, self.dir, self.let, self.see, self.aim = 0, True, 0, 0, rng.randrange(8, 60)
        if self.state == 2:                          # the fit: MASH A BUTTON
            return A if t % 12 < 6 else 0
        if self.run > 0:
            self.run -= 1
            return A | self.way(self.dir) if self.t > 20 else self.way(self.dir)
        self.see = self.see + 1 if self.smoke >= IN_IT else 0
        if self.see > 34:                            # SMOKE! WALK ROUND THE FIRE
            self.see = 0
            self.run = rng.randrange(45, 80)
            self.dir = self.gap(self.ang, self.sm) < 0 if rng.random() < .75 else rng.random() < .5
            return self.way(self.dir)
        if self.line in (6, 7, 8) and self.shouts and rng.random() < .03:
            return B
        if self.let:
            self.let -= 1
            return 0
        if self.none:
            return 0
        if self.stage == 2:
            self.aim -= 1
            if self.aim <= 0:
                self.let, self.aim = 10, rng.randrange(8, 60)
                return 0
        elif self.stage > 2:
            self.let = 10
            return 0
        return A


class fire_rooted(Eyes):
    spot = None

    def act(self, t, tel, rng):
        self.look()
        if self.state == 2:
            return A if t % 6 < 3 else 0
        if self.state != 0:
            return 0
        if self.spot is not None and t < 400 and self.t < 5:
            d = self.gap(self.ang, self.spot)
            if abs(d) > 4:
                return self.way(d > 0)
        if self.none:
            return 0
        if self.stage == 2 and PERF <= self.t < PERFE:
            return 0
        if self.stage == 3:
            return 0
        if self.smoke >= IN_IT and self.shouts and self.cough > 60:
            return A | B if t % 8 < 4 else A
        return A


class fire_box(fire_rooted):
    spot = 234


class fire_circler(Policy):
    trivial = True

    def act(self, t, tel, rng):
        return A | (RIGHT if (t // 180) % 2 == 0 else LEFT)


class fire_pulse(Policy):
    """exploit check: hold A two seconds, let go, never look, never move"""
    trivial = True

    def act(self, t, tel, rng):
        return A if t % 230 < 216 else 0


POLICIES = {c.__name__: c for c in (fire_newbie, fire_careful, fire_camper, fire_ace, fire_circler, fire_pulse,
                                     fire_rooted, fire_box)}
DEFAULTS = {'fire': ['idle', 'hold_a', 'mash_a', 'hold_right', 'random_input', 'fire_circler', 'fire_pulse',
                     'fire_rooted', 'fire_box', 'fire_newbie', 'fire_careful', 'fire_camper', 'fire_ace']}
CURVE = {'fire': 'fire_camper'}
