"""Penny vs Black Flies bots.

  penny_pro     sees what's on screen, leads the flies by how they've been moving,
                chomps when something will be in the jaws, minds the wasps
  penny_rookie  a first go: picks a fly, runs at it, jumps and chomps roughly
                on time, doesn't see wasps coming
  penny_spam    runs back and forth mashing A and B: how far no aim gets you
  penny_uphold  stands still, holds UP and mashes A
  penny_sting   chomps only wasps (for the TOO MANY STINGS card)

Every position comes from ev_ram; the offsets are read from src/ev_penny.s."""
import inspect
import os
import re

from policies import Policy, A, B, X, UP, DOWN, LEFT, RIGHT

_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', 'ev_penny.s')


k = dict(NF=24, NS=3, NP=20, NW=20)


def _layout():
    at, off = {}, 0
    src = open(_SRC).read()
    k.update((n, int(v)) for n, v in re.findall(r'^(N[A-Z]) +=\s*(\d+)', src, re.M))
    for m in re.finditer(r'^RAM (\w+), ([\w*]+)', src, re.M):
        at[m.group(1)] = off
        off += eval(m.group(2), {}, k)
    return at, off


try:
    AT, SIZE = _layout()
except OSError:
    AT, SIZE = {}, 0


def _up(name):
    f = inspect.currentframe()
    while f:
        g = f.f_locals.get('g')
        if g is not None and hasattr(g, 'core') and hasattr(g, 'sym'):
            if name == 'g':
                return g
            if name in f.f_locals:
                return f.f_locals[name]
        f = f.f_back
    return None


class See:
    def __init__(self, g):
        b = g.core.peek(g.sym['ev_ram'], SIZE)

        def w(n, i=0, s=True):
            o = AT[n] + 2 * i
            v = b[o] | b[o + 1] << 8
            return v - 0x10000 if s and v >= 0x8000 else v
        self.w = w
        self.x, self.y = w('p_x', 0, False) / 64., w('p_y') / 64.
        self.vx, self.vy = w('p_vx') / 64., w('p_vy') / 64.
        self.dir = -1 if w('p_dir') else 1
        self.air, self.st, self.ct, self.hit = w('p_air'), w('p_st'), w('p_ct'), w('p_hit')
        self.zoom, self.swell, self.cam = w('z_t'), w('p_swell'), w('cam')
        self.flies = {}
        for i in range(k['NF']):
            t = w('f_type', i)
            if 0 < t < 5:
                self.flies[i] = (t, w('f_x', i), w('f_y', i))
        if w('b_st') == 1 and not w('b_inv'):    # the big one, last ten seconds: as good as a fly
            self.flies[99] = (1, w('b_x') / 16., w('b_y') + 4)
        self.swarms = [(w('s_x', i), w('s_y', i)) for i in range(3) if w('s_type', i)]


class penny_pro(Policy):
    aim = 14            # how much of the 18 px half-box it trusts
    bees = True
    slip = 0.0          # chance a frame of seeing the shot and not taking it

    def __init__(self):
        self.old = None
        self.a = self.b = 0
        self.hold_b = 0
        self.tgt = None
        self.sent, self.last = {}, 0

    def act(self, t, tel, rng):
        g = _up('g')
        lead = int(_up('latency') or 0)
        s = See(g)
        old, self.old = self.old, s
        if s.st == 5:
            return 0
        self.a = max(0, self.a - 1)
        self.b = max(0, self.b - 1)
        vel = {}
        for i, (k, x, y) in s.flies.items():
            if old and i in old.flies and old.flies[i][0] == k:
                vel[i] = (x - old.flies[i][1], y - old.flies[i][2])
                p = getattr(self, 'vel', {}).get(i, vel[i])
                vel[i] = (p[0] * .7 + vel[i][0] * .3, p[1] * .7 + vel[i][1] * .3)
        self.vel = vel
        m = 0

        def fly(i, n):
            k, x, y = s.flies[i]
            v = vel.get(i, (0, 0))
            return x + v[0] * n, y + v[1] * n

        # what the buttons already on their way will do to her
        lat = int(_up('latency') or 0)
        path = [(s.x, s.y)]
        x, y, vx, vy, air, face = s.x, s.y, s.vx, s.vy, s.air, s.dir
        jaws = 0                # frames until she can bite again
        for q in range(lat + 9):
            k = self.sent.get(t + q - lat, self.last)
            was = self.sent.get(t + q - lat - 1, self.last)
            ax = 1 if k & RIGHT else -1 if k & LEFT else 0
            if q < lat:
                face = ax or face
                jaws = 14 if k & A and not was & A else max(0, jaws - 1)
            if s.st == 0 or q > 6:
                if air:
                    vx = max(-2.88, min(2.88, vx + .17 * ax))
                elif ax:
                    vx = max(-2.88, min(2.88, vx + (.2 if vx * ax >= 0 else .375) * ax))
                else:
                    vx -= max(-.17, min(.17, vx))
            if not air and k & B and not was & B:
                air, vy = 1, -5.9
            if air:
                vy += .19 if vy < 0 and k & B else .45 if vy < 0 else .27
                y += vy
                if y >= 200:
                    y, vy, air = 200, 0, 0
            x = max(26, min(486, x + vx))
            path.append((x, y))

        def me(n):
            return path[min(n, len(path) - 1)]

        ready = s.st == 0 or (s.st == 1 and s.hit > 2)
        seen = [i for i, f in s.flies.items() if f[0] in (1, 2) and s.cam - 8 < f[1] < s.cam + 264]
        bees = [i for i, f in s.flies.items() if f[0] == 3]
        if not s.zoom and (ready or lat > 6) and not jaws and not s.swell and not self.a and rng.random() >= self.slip:
            for up in (0, 1):
                n0 = 0
                for n in range(lead + 2, lead + 8):
                    mx, my = me(n)
                    if up:
                        cx, cy = mx + 13 * face, my - 50
                    else:
                        cx, cy = mx + 25 * face + (n - lead) * 1.5 * face, my - 27
                    if self.bees and any(abs(fly(i, n)[0] - cx) < 24 and abs(fly(i, n)[1] - cy) < 22 for i in bees):
                        n0 = -99
                    n0 += sum(abs(fly(i, n)[0] - cx) < self.aim and abs(fly(i, n)[1] - cy) < self.aim for i in seen)
                if n0 > 0:
                    self.a = 8
                    self.up = up
                    break
        if self.a > 4:
            m |= A | (UP if self.up else 0)
        # go somewhere useful
        best = None
        for i in seen:
            fx, fy = fly(i, lead + 8)
            c = abs(fx - s.x) + (40 if fy < 100 else 0) - (60 if s.flies[i][0] == 2 else 0) - (15 if i == self.tgt else 0)
            c += sum(30 for b in bees if abs(fly(b, lead)[0] - fx) < 30 and abs(fly(b, lead)[1] - fy) < 30) if self.bees else 0
            if best is None or c < best[0]:
                best = (c, i, fx, fy)
        if best:
            _, self.tgt, fx, fy = best
            dx = fx - s.x
            if abs(dx) > 30:
                m |= RIGHT if dx > 0 else LEFT
            elif abs(dx) < 12 and s.dir * dx < 0:
                m |= RIGHT if dx > 0 else LEFT
            elif dx * s.dir < 0:
                m |= RIGHT if dx > 0 else LEFT
            if fy < 150 and abs(dx) < 46 and not s.air and not self.b:
                self.b = 26
        elif s.swarms:
            sx = min(s.swarms, key=lambda q: abs(q[0] - s.x))[0]
            m |= RIGHT if sx > s.x else LEFT
        elif abs(s.x - 256) > 40:
            m |= RIGHT if s.x < 256 else LEFT
        if self.b > 6:
            m |= B
        self.sent[t], self.last = m, m
        return m


class penny_ace(penny_pro):
    aim = 16


class penny_rookie(penny_pro):
    """decides four times a second, misses shots, forgets about bees"""
    aim = 17
    bees = False
    slip = 0.8

    def act(self, t, tel, rng):
        m = super().act(t, tel, rng)
        if t % 14 == 0:
            self.keep = m & (LEFT | RIGHT)
        return (m & ~(LEFT | RIGHT)) | getattr(self, 'keep', 0)


class penny_spam(Policy):
    def act(self, t, tel, rng):
        return (RIGHT if t // 150 % 2 == 0 else LEFT) | (A if t % 10 < 4 else 0) | (B if t % 44 < 20 else 0)


class penny_uphold(Policy):
    def act(self, t, tel, rng):
        return UP | (A if t % 8 < 4 else 0)


class penny_sting(Policy):
    def __init__(self):
        self.p = penny_pro()

    def act(self, t, tel, rng):
        s = See(_up('g'))
        bee = [f for f in s.flies.values() if f[0] == 3]
        if not bee:
            return RIGHT if s.x < 250 else LEFT
        _, x, y = bee[0]
        m = 0
        dx = x - s.x
        if abs(dx) > 26 or dx * s.dir < 0:
            m |= RIGHT if dx > 0 else LEFT
        if y < 156 and abs(dx) < 40 and t % 40 < 20:
            m |= B
        cx, cy = s.x + 25 * s.dir, s.y - 27
        if abs(x - cx) < 14 and abs(y - cy) < 14 and t % 8 < 4:
            m |= A
        return m


POLICIES = {c.__name__: c for c in (penny_pro, penny_ace, penny_rookie, penny_spam, penny_uphold, penny_sting)}
DEFAULTS = {'penny': ['idle', 'hold_a', 'mash_a', 'hold_right', 'random_input', 'penny_uphold', 'penny_spam', 'penny_rookie', 'penny_pro']}
CURVE = {'penny': 'penny_pro'}
