"""Bots for SPF COLIN (event `sun`). They read the first block of ev_ram, whose
offsets are listed at the top of src/ev_sun.s."""
from policies import A, B, DOWN, LEFT, RIGHT, UP, Policy

HEAD_X = 118
# dabs, then the box a hand wanders over; pixels from the head's centre line / on screen at rest
ZONES = {
    0: ([(-24, 71), (8, 73), (30, 79)], (-46, 65, 46, 95)),
    1: ([(-40, 135), (-34, 157), (-50, 149)], (-54, 111, -16, 171)),
    2: ([(40, 135), (34, 157), (50, 149)], (16, 111, 54, 171)),
    3: ([(-6, 185)], (-30, 177, 30, 191)),
    4: ([(-60, 111)], (-64, 103, -56, 127)),
    5: ([(60, 111)], (56, 103, 64, 127)),
    6: ([(-14, 205), (20, 205)], (-36, 199, 36, 206)),
    7: ([(0, 127)], (-7, 123, 7, 135)),
}


class SunBot(Policy):
    """dab, rub, next zone; deals with hats, hands and towels"""
    order = (7, 0, 1, 2, 3, 6, 4, 5)
    aim_err = 7
    pranks = True

    def __init__(self):
        self.zone = None
        self.t0 = 0
        self.way = 0
        self.press = 0
        self.wait = 0
        self.mode = 'dab'
        self.aim = None
        self.lat = None
        self.sent = []
        self.was = (0, 0)

    def w(self, o):
        return self.m[o] | self.m[o + 1] << 8

    def s(self, o):
        v = self.w(o)
        return v - 65536 if v > 32767 else v

    def look(self, t):
        """where the crosshair will be when a decision made now gets to the pad:
        run the game's own aiming on what the hands are still busy sending"""
        x, y = self.w(0) / 256, self.w(2) / 256
        vx, vy = self.s(4) / 256, self.s(6) / 256
        if self.lat is None:                         # the first nudge measures the hands
            self.lat = t - 1 if vx > 0 and t > 1 else None
        n = self.lat or 0
        for k in self.sent[-n:] if n else ():
            vx, vy = self.vel(vx, k, LEFT, RIGHT), self.vel(vy, k, UP, DOWN)
            x, y = x + vx, y + vy
        self.px, self.py, self.vx, self.vy = x, y, vx, vy

    @staticmethod
    def vel(v, k, neg, pos):
        if k & neg:
            return max(-3.19, v - .344)
        if k & pos:
            return min(3.19, v + .344)
        return v * .75 if abs(v) > .25 else 0

    def go(self, x, y, slack=None):
        """steer; True when there"""
        k = 0
        d = 2.5 if slack is None else slack * .6
        for e, v, neg, pos in ((x - self.px, self.vx, LEFT, RIGHT), (y - self.py, self.vy, UP, DOWN)):
            e -= v * 3                                # it glides on this far
            if abs(e) > d:
                k |= pos if e > 0 else neg
        s = self.aim_err if slack is None else slack
        return k, abs(x - self.px) < s and abs(y - self.py) < s

    def shoot(self, t, x, y, gap=16, slack=None):
        k, on = self.go(x, y, slack=slack)
        if on and t > self.press + gap:
            self.press = t
        if 0 <= t - self.press < 3:
            k |= A
        return k

    def act(self, t, tel, rng):
        k = self.think(t, rng)
        self.sent += [k] * self.every
        return k

    def think(self, t, rng):
        self.m = self.game.core.peek(self.game.sym['ev_ram'], 156)
        hx, hy = self.s(8) / 256, self.s(10) / 256
        self.look(t)
        if self.lat is None and t < 40:
            return RIGHT if t < 5 else 0
        n, was = self.lat or 0, self.was             # and where the head will be
        self.was = hx, hy
        hx += max(-9, min(9, (hx - was[0]) / self.every * n * .7))
        hy += max(-9, min(9, (hy - was[1]) / self.every * n * .7))
        st, hat = self.w(12), self.w(128)
        if st >= 5:
            self.zone = None
            return 0
        done = [self.w(20 + 2 * z) or (z == 7 and self.w(144) == 2) for z in range(8)]
        if hat == 2:
            return self.shoot(t, self.w(116), self.w(118) - 12, 22)
        if st == 3:                                  # STOP: high five
            x, y = self.w(120), self.w(122)
            k, on = self.go(x, y - 6)
            return k | (B if on and t % 10 < 5 else 0)
        busy = {1, 2, 3, 6, 7} if st == 4 else ()
        if self.zone is None or done[self.zone] or self.zone in busy:
            left = [z for z in self.order if not done[z] and z not in busy]
            if not left:
                if st == 4:
                    return self.shoot(t, self.w(124), self.w(126) + 24, 18)
                return 0
            # whichever is hottest, near enough
            self.zone = max(left, key=lambda z: (self.m[53 + 2 * z] // 48, -left.index(z)))
            self.mode, self.way, self.t0 = 'dab', 0, t
            self.n0 = self.w(68 + 2 * self.zone)
        if self.mode == 'dab':
            self.aim = None
        dabs, box = ZONES[self.zone]
        if self.mode == 'dab':
            if t - self.t0 > 260:
                self.mode, self.way = 'rub', 0
            if self.way >= len(dabs):
                if t - self.press > 14:
                    self.mode, self.way, self.t0 = 'rub', 0, t
                return 0
            x, y = dabs[self.way]
            p = self.press
            k = self.shoot(t, HEAD_X + x + hx, y + hy, 14)
            if self.press != p:
                self.way += 1
                self.t0 = t
            return k
        if self.aim is None:
            # the far corner of the box from here, more or less: long strokes
            x0, y0, x1, y1 = box
            q = self.way % 4
            fx, fy = ((.1, .2), (.9, .4), (.1, .6), (.9, .9))[q]
            self.aim = (x0 + (x1 - x0) * min(1, max(0, fx + rng.uniform(-.1, .1))), y0 + (y1 - y0) * min(1, max(0, fy + rng.uniform(-.25, .25))))
        x, y = self.aim
        k, on = self.go(HEAD_X + x + hx, y + hy, slack=9)
        if on:
            self.way += 1
            self.aim = None
        if self.way > 9 or t - self.t0 > 300:
            self.mode, self.way, self.t0 = 'dab', 0, t
        return k | B


class SunPlan(SunBot):
    """a careful person with one idea: a dab on every bit, then rub it all in,
    then round again. If the game points somewhere, that's where it goes next"""
    aim_err = 10
    every = 2
    coach_var, dry = 406, 0                          # and of the strip that's up
    phase, todo, hint_at = 'rub', None, None         # (the first list it makes is one to dab)
    hint_var = 990                                   # offset in ev_ram of hintz (zone * 2 + 1, 0 = no arrow)

    def think(self, t, rng):
        self.m = self.game.core.peek(self.game.sym['ev_ram'], 156)
        st, hat = self.w(12), self.w(128)
        if st in (3, 4) or st >= 5 or hat == 2 or (self.lat is None and t < 40):
            self.todo = None
            return super().think(t, rng)
        hx, hy = self.s(8) / 256, self.s(10) / 256
        self.look(t)
        done = [self.w(20 + 2 * z) or (z == 7 and self.w(144) == 2) for z in range(8)]
        left = [z for z in self.order if not done[z]]
        if not left:
            return 0
        h = 0
        if self.hint_var is not None:
            h = self.game.core.peek(self.game.sym['ev_ram'] + self.hint_var, 1)[0]
            if h and self.hint_at is None:
                self.hint_at = t
            if h and t - self.hint_at > 40 and self.phase != 'fix':     # (people take a moment to see it)
                self.phase, self.todo, self.n, self.t0 = 'fix', [h // 2], 0, t
            if not h:
                self.hint_at = None
            c = self.game.core.peek(self.game.sym['ev_ram'] + self.coach_var, 1)[0]
            self.dry = self.dry + self.every if c in (7, 8) and self.phase == 'rub' else 0
            if self.dry > 40:                        # "DRY HAND!": to the blue bits, or back to the bottle
                b = self.game.core.peek(self.game.sym['ev_ram'] + self.hint_var + 18, 16)
                blue = [z for z in left if b[2 * z] or b[2 * z + 1]] if c == 8 else []
                self.todo, self.n, self.t0, self.aim, self.dry = blue, 0, t, None, 0
        if not self.todo:
            self.phase = {'dab': 'rub', 'rub': 'dab', 'fix': 'dab'}[self.phase]
            self.todo, self.n, self.t0, self.aim = list(left), 0, t, None
        z = self.todo[0]
        if done[z]:
            self.todo.pop(0)
            self.n, self.t0, self.aim = 0, t, None
            return 0
        dabs, box = ZONES[z]
        want = 1 if self.phase == 'dab' else len(dabs)
        if self.phase != 'rub' and self.n < want:
            x, y = dabs[(self.n + (len(dabs) > 1 and want == 1)) % len(dabs)]
            p = self.press
            k = self.shoot(t, HEAD_X + x + hx, y + hy, 14)
            if self.press != p or t - self.t0 > 200:
                self.n += 1
                self.t0 = t
            return k
        if self.phase == 'dab':
            if t - self.press > 10:
                self.todo.pop(0)
                self.n, self.t0 = 0, t
            return 0
        if t - self.t0 > (110 if self.phase == 'rub' else 200):
            self.todo.pop(0)
            self.n, self.t0, self.aim = 0, t, None
            return 0
        if self.aim is None:
            self.aim = rng.uniform(box[0], box[2]), rng.uniform(box[1], box[3])
        k, on = self.go(HEAD_X + self.aim[0] + hx, self.aim[1] + hy, slack=9)
        if on:
            self.aim = None
        return k | B


class SunCasual(SunBot):
    """a first-timer: sloppy aim, never notices the hat, slow to change plan"""
    aim_err = 16
    every = 4

    def think(self, t, rng):
        if rng.random() < .3:
            return 0
        k = super().think(t, rng)
        if rng.random() < .15:
            k ^= rng.choice([LEFT, RIGHT, UP, DOWN])
        return k


class SunSpray(Policy):
    """hold A and wave it about"""
    def act(self, t, tel, rng):
        return A | (LEFT if t // 40 % 2 else RIGHT) | (UP if t // 70 % 2 else DOWN)


class SunScrub(Policy):
    """squirt and scrub blindly, in turns"""
    def act(self, t, tel, rng):
        k = (LEFT if t // 23 % 2 else RIGHT) | (UP if t // 61 % 2 else DOWN)
        return k | (A if t % 12 < 3 else 0) if t // 90 % 2 == 0 else k | B


POLICIES = {'sun_bot': SunBot, 'sun_casual': SunCasual, 'sun_plan': SunPlan, 'sun_spray': SunSpray, 'sun_scrub': SunScrub}
DEFAULTS = {'sun': ['idle', 'hold_a', 'hold_b', 'mash_a', 'hold_right', 'random_input', 'sun_spray', 'sun_scrub', 'sun_casual', 'sun_plan', 'sun_bot']}
CURVE = {'sun': 'sun_bot'}
