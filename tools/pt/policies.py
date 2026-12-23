"""Bot policies for `pt.py bot` / `pt.py balance`.

A policy decides the held buttons every `every` frames:
    act(t, telemetry, rng) -> joypad mask
`t` counts frames since the event took control; `telemetry` has frame, lag,
ev_score, ev_fail, cur_player, event_idx. `self.game` is the running Game, so
a policy can read event RAM with self.game.core.peek(addr, n). Trivial policies (idle, hold_*,
mash_*) are the exploit detectors: if one of them scores well, a player with
no skill will too.
"""
B, Y, SELECT, START, UP, DOWN, LEFT, RIGHT, A, X, L, R = (1 << i for i in range(12))


class Policy:
    every = 1

    def act(self, t, tel, rng):
        return 0


class idle(Policy):
    every = 60


class hold_a(Policy):
    def act(self, t, tel, rng):
        return A


class hold_b(Policy):
    def act(self, t, tel, rng):
        return B


class hold_up(Policy):
    def act(self, t, tel, rng):
        return UP


class hold_right(Policy):
    def act(self, t, tel, rng):
        return RIGHT


class mash_a(Policy):
    def act(self, t, tel, rng):
        return A if t % 6 < 3 else 0


class random_input(Policy):
    every = 8

    def act(self, t, tel, rng):
        m = 0
        for b in (A, B, UP, DOWN, LEFT, RIGHT):
            if rng.random() < 0.3:
                m |= b
        return m


POLICIES = {c.__name__: c for c in [idle, hold_a, hold_b, hold_up, hold_right, mash_a, random_input]}

# every event's own bots are in policies_<event>.py; these are the exploit
# detectors run against all of them
_BASE = ['idle', 'hold_a', 'mash_a', 'hold_right', 'random_input']
DEFAULTS = {e: list(_BASE) for e in ('badm', 'arch', 'fire', 'kite', 'penny', 'dive', 'sun')}


# the skilled bot `pt.py curve <event>` slows down to human reaction times;
# plug-ins may set CURVE = {'<event>': 'policy'}
CURVE = {}


# per-event bots live in policies_<event>.py next to this file; each may define
# POLICIES (name -> class) and DEFAULTS (event -> list) to add or replace
_OWNER = {}


def _plugins():
    import importlib
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    for f in sorted(os.listdir(here)):
        if f.startswith('policies_') and f.endswith('.py'):
            m = importlib.import_module(f[:-3])
            for name in getattr(m, 'POLICIES', {}):
                # two plugins defining the same bot silently replaced one with the other
                if name in _OWNER and _OWNER[name] != f:
                    raise ValueError('bot %r is defined in both %s and %s' % (name, _OWNER[name], f))
                _OWNER[name] = f
            POLICIES.update(getattr(m, 'POLICIES', {}))
            DEFAULTS.update(getattr(m, 'DEFAULTS', {}))
            CURVE.update(getattr(m, 'CURVE', {}))


_plugins()
