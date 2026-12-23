"""Bots for MEADOW ARCHERY.

They steer the way a thumb does: look at the gap, press for about as long as it takes, let the pin
coast, look again. They feel out their own
delay from how late the pin answers and call a moving target that much early; the sway they can only
take as it comes.
"""
import os
import re
from policies import Policy, A, UP, DOWN, LEFT, RIGHT

_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', 'ev_arch.s')


def _vars():
    v, o, npart = {}, 0, 14
    if os.path.exists(_SRC):
        for l in open(_SRC):
            m = re.match(r'NPART\s*=\s*(\d+)', l)
            if m:
                npart = int(m[1])
            m = re.match(r'\s+VAR (\w+), ([\w*]+)', l)
            if m:
                v[m[1]] = o
                o += eval(m[2].replace('NPART', str(npart)))
    return v


V = _vars()
AIM, DRAW, FLY = 0, 1, 2
FLIGHT = [24, 34, 28]


class _Archer(Policy):
    every = 1
    reads_wind = True
    leads = True
    tight = 1.0             # how fussy about letting go
    patience = 95           # frames at full draw before anything will do
    wobble = 0.0            # px of error in where they think the middle is
    plan = {}               # arrow number -> something else to shoot at

    def __init__(self):
        self.pulse = {0: [0, 0, 0], 1: [0, 0, 0]}
        self.bias = (0, 0)
        self.arrow = -1
        self.t0 = None          # their own delay, felt out from how late the pin answers
        self.delay = []

    def peek(self, name):
        b = self.game.core.peek(self.game.sym['ev_ram'] + V[name], 2)
        v = b[0] | b[1] << 8
        return v - 65536 if v & 0x8000 else v

    def u16(self, name):
        return self.peek(name) & 0xFFFF

    def goal(self):
        tx, ty = self.peek('tx') / 16, self.peek('ty') / 16
        end = self.peek('end_n')
        if end == 1 and self.reads_wind:
            tx -= self.peek('wind') / 4
        if end == 2:
            ty = 113.5
        return tx, ty

    def steer(self, ax, err, drawn, vel):
        """press for the time the gap needs, then wait and see"""
        p = self.pulse[ax]          # [frames left to press, sign, frames to wait]
        if p[0] > 0:
            p[0] -= 1
            return p[1]
        if p[2] > 0:
            p[2] -= 1
            return 0
        e = abs(err) * 256
        if e < (180 if drawn else 700):
            return 0
        a, vmax = (14, 232) if drawn else (26, 400)
        n = 0
        d = 0
        while d < e and n < 200:
            n += 1
            v = min(a * n, vmax)
            d = (a * n * n / 2 if a * n <= vmax else vmax * n - vmax * vmax / a / 2) + 7.5 * v
        p[0], p[1] = n - 1, (1 if err > 0 else -1)
        p[2] = 34 if drawn else 26
        return p[1]

    def act(self, t, tel, rng):
        st = self.peek('st')
        if st not in (AIM, DRAW):
            self.pulse = {0: [0, 0, 0], 1: [0, 0, 0]}
            return 0
        shot = self.peek('shot')
        if shot != self.arrow:
            self.arrow = shot
            self.bias = (rng.gauss(0, 1) * self.wobble, rng.gauss(0, 1) * self.wobble)
        end = self.peek('end_n')
        dt = self.peek('draw_t') if st == AIM else max(1, self.peek('draw_t'))
        ax, ay = self.u16('aimx') / 256, self.u16('aimy') / 256
        px, py = self.peek('px') / 16, self.peek('py') / 16
        gx, gy = self.goal()
        want_a = False
        moving = end == 2 and not self.plan.get(shot)
        if self.plan.get(shot):
            gx, gy = self.plan[shot](self) if callable(self.plan[shot]) else self.plan[shot]
        v = abs(self.peek('avx')) + abs(self.peek('avy'))
        if self.t0 is not None and v:
            self.delay.append(min(40, t - self.t0 - 1))
            self.t0 = None
        lead = sum(self.delay) / len(self.delay) if self.delay and self.leads else 0
        gx += self.bias[0]
        gy += self.bias[1]
        if moving:
            d, v = self.peek('tdir'), self.peek('tv') / 16
            n = FLIGHT[2] if self.leads else 6
            now = gx + d * v * (n + lead)   # where it'll be when an arrow called now gets there
            stand = 128 - 26 * d if self.leads else 128
            gap = (stand - now) * d             # px still to roll before it meets the pin
            eta = gap / v
            if dt == 0:
                want_a = 40 < eta < 92 and abs(ay - gy) < 14 and abs(ax - stand) < 60
            else:
                now_gap = (px - now) * d
                go = dt >= 40 - lead and now_gap <= 1.0
                if dt > 200:
                    go = True
                want_a = not go
            gx = stand
        else:
            close = abs(ax - gx) < 22 and abs(ay - gy) < 22
            if dt == 0:
                want_a = close and self.peek('st_t') > 20
            else:
                r = [7, 4, 5.5][end]
                e2 = (px - gx) ** 2 + (py - gy) ** 2
                lim = r * self.tight * (0.62 + max(0, dt - 60) / self.patience)
                want_a = not (dt >= 42 and e2 < lim * lim or dt > 185)
        m = 0
        sx = self.steer(0, gx - ax, dt > 0, 0)
        sy = self.steer(1, gy - ay, dt > 0, 0)
        if sx:
            m |= RIGHT if sx > 0 else LEFT
        if sy:
            m |= DOWN if sy > 0 else UP
        if m and not v and self.t0 is None:
            self.t0 = t
        if want_a:
            m |= A
        return m


class arch_master(_Archer):
    """reads the wind, leads the ATV, waits for the sway"""


class arch_newcomer(_Archer):
    """aims at the middle, lets go when the ring closes; no idea about wind or lead"""
    reads_wind = False
    leads = False
    tight = 2.6
    wobble = 3.5


class arch_show(_Archer):
    """the master, with an eye for what else is standing about"""
    plan = {1: (47, 123), 7: (242, 116)}


POLICIES = {c.__name__: c for c in (arch_master, arch_newcomer, arch_show)}
DEFAULTS = {'arch': ['idle', 'hold_a', 'mash_a', 'hold_right', 'random_input',
                     'arch_newcomer', 'arch_show', 'arch_master']}
CURVE = {'arch': 'arch_master'}
