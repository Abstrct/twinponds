"""Rolling palettes for the album.

A SNES picture has eight palettes of fifteen colours; the album leaves a print six or seven. But colour memory can be
rewritten between scanlines (HDMA), so while tile row r is being drawn, one palette it doesn't use is reloaded for the
rows below. Every row sees S - 1 palettes, and a whole picture gets S + rows - 1 of them.

    row        0 1 2 3 4 5 6 7 ...
    slot 0     x b b b b b x c        x = being reloaded: nobody may use it on that row
    slot 1     a x b b b b b x
    slot 2     a a x b b b b b

`fit` picks them. Three things settle together: fifteen colours for every palette, a palette for every tile among the
ones alive on its row, and for each colour of the drawing one stand-in used everywhere. A colour may shift a little; it
may not differ from one tile to the next, which is what the eye sees as squares."""
import time

import numpy as np

M = np.array([[.299, .587, .114], [-.169, -.331, .5], [.5, -.419, -.081]]) * np.array([[1.0], [.9], [.9]])


def alive(S, rows):
    """(palettes, rows) bool. Palette p < S is there from the start; S + r is loaded while row r is drawn, into slot r % S"""
    L = np.zeros((S + rows - 1, rows), bool)
    for p in range(S):
        L[p, :p] = True
    for r in range(rows - 1):
        L[S + r, r + 1:r + S] = True
    return L


def slot(p, S):
    """which of the S hardware palettes palette p sits in"""
    return np.where(p < S, p, (p - S) % S)


def fit(t, row, S, rows, area, secs=40, seed=1, alpha=.25, heat=.05, flat=.3, skin=3, still=False):
    """t (n,64,3) uint8 tiles, row (n,) -> index 1..15 (n,64), palette (n,), palettes (P,15,3) in 0..31.
    still: no rolling, S palettes for the whole picture"""
    n = len(t)
    q = np.clip(np.round(t / 255 * 31), 0, 31).astype(int)
    code = q[..., 0] << 10 | q[..., 1] << 5 | q[..., 2]
    cols, ix = np.unique(code, return_inverse=True)
    ix = ix.reshape(n, 64)
    N = len(cols)
    rgb5 = np.stack([cols >> 10, cols >> 5 & 31, cols & 31], 1)
    lab = (rgb5 * 255 / 31) @ M.T
    D = np.sqrt(((lab[:, None] - lab[None]) ** 2).sum(-1))
    D += 45 * ((lab[:, 2] > 6)[:, None] & (lab[:, 2] < -2)[None])     # a brown eyebrow may turn grey or black, never leaf green
    D **= 1.9
    H = np.zeros((n, N))
    np.add.at(H, (np.repeat(np.arange(n), 64), ix.ravel()), 1)
    H = H ** .75 + H * flat                              # small accents count, flat areas too
    r, g, b = rgb5.T                                     # faces first
    H = H * np.where((r >= 18) & (r > g) & (g > b) & (r - b >= 7) & (r - b <= 19) & (g >= 11), skin, 1) * area[:, None]
    W = H.sum(0)
    rng = np.random.default_rng(seed)
    I = np.arange(N)
    L = np.ones((S, rows), bool) if still else alive(S, rows)
    NP = len(L)
    can = L[:, row].T                                    # tile, palette
    K = min(15, N)

    def swaps(w, P, most=12):
        """better colours for one palette, a swap at a time"""
        P = list(P)
        act = np.where(w > 0)[0]
        if not len(act):
            return P
        Da, wa = D[act], w[act]
        for _ in range(most):
            d = Da[:, P]
            o = np.argsort(d, 1)[:, :2]
            k = np.arange(len(act))
            d1, d2, near = d[k, o[:, 0]], d[k, o[:, 1]], o[:, 0]
            base, gain, bi = wa @ d1, 1e-6, None
            for j in range(K):
                tot = wa @ np.minimum(np.where(near == j, d2, d1)[:, None], Da)
                c = tot.argmin()
                if base - tot[c] > gain:
                    gain, bi = base - tot[c], (j, c)
            if bi is None:
                break
            P[bi[0]] = int(bi[1])
        return P

    def start(w):
        P = [int((w @ D).argmin())]
        while len(P) < K:
            P.append(int((w @ np.minimum(D[:, P].min(1)[:, None], D)).argmin()))
        return P

    def fold(R):
        F = np.zeros((N, N))
        F[I, R] = 1
        return H @ F

    # a first guess: each palette in turn takes what the others left worst
    R, P, e = I.copy(), [None] * NP, np.full(n, 1e9)
    E = np.full((n, NP), 1e18)
    for p in range(NP):
        m = can[:, p]
        if not m.any():
            P[p] = start(W)
            continue
        s = np.minimum(e[m], np.sort(e[m])[len(e[m]) // 2] + 1)
        P[p] = start((H[m] * (s / max(s.max(), 1e-9) + .02)[:, None]).sum(0))
        E[m, p] = H[m] @ D[:, P[p]].min(1)
        e = E.min(1)
    Hr = H
    lb = E.argmin(1)

    def settle(R, P, lb, Hr, E, ps, its):
        """palettes ps and the tiles that can see them"""
        see = np.where(can[:, ps].any(1))[0]
        last = E[see, lb[see]].sum()
        for _ in range(its):
            for p in ps:
                m = lb == p
                if m.any():
                    P[p] = swaps(Hr[m].sum(0), P[p])
                    c = can[:, p]
                    E[c, p] = Hr[c] @ D[:, P[p]].min(1)
            lb[see] = E[see].argmin(1)
            now = E[see, lb[see]].sum()
            if now > last * .9995:
                break
            last = now
        return lb

    def recolour(lb, P):
        Wk = np.stack([H[lb == p].sum(0) for p in range(NP)], 1)
        Dm = np.stack([D[:, p].min(1) for p in P])
        A = alpha * W[:, None] * D + Wk @ Dm
        R = A.argmin(1)
        Hr = fold(R)
        E = np.where(can, np.stack([Hr @ D[:, p].min(1) for p in P], 1), 1e18)
        lb = E.argmin(1)
        return R, Hr, E, lb

    every = list(range(NP))
    for _ in range(6):
        lb = settle(R, P, lb, Hr, E, every, 4)
        R, Hr, E, lb = recolour(lb, P)
    whole = lambda: alpha * (W * D[I, R]).sum() + E[np.arange(n), lb].sum()
    best = whole()
    t0, tries, kept = time.time(), 0, 0
    keep = (best, R.copy(), [list(p) for p in P], lb.copy())
    while time.time() - t0 < secs:
        tries += 1
        T = max(0, 1 - (time.time() - t0) / secs / .85) ** 2 * heat * best / NP      # a little downhill is allowed, less and less
        e = E[np.arange(n), lb]
        if rng.random() < .7:                            # somewhere that hurts
            i = rng.choice(n, p=e / e.sum()) if e.sum() > 0 else rng.integers(n)
            p = int(rng.choice(np.where(can[i])[0]))
            sv = (lb.copy(), E.copy(), [list(z) for z in P])
            near = can[:, p] & ((lb == p) | (e > np.quantile(e, .7)))
            w = (Hr[near] * (rng.random(near.sum()) < rng.uniform(.3, 1))[:, None]).sum(0) + Hr[i] * 3
            if rng.random() < .5:
                P[p] = start(w)
            else:
                for j in rng.integers(K, size=rng.integers(1, 5)):
                    P[p][j] = int(rng.choice(np.where(Hr[i] > 0)[0])) if rng.random() < .6 else int(rng.integers(N))
        else:
            p = int(rng.integers(NP))
            sv = (lb.copy(), E.copy(), [list(z) for z in P])
            for j in rng.integers(K, size=rng.integers(1, 6)):
                P[p][j] = int(rng.integers(N))
        c = can[:, p]
        E[c, p] = Hr[c] @ D[:, P[p]].min(1)
        see = np.where(c)[0]
        lb[see] = E[see].argmin(1)
        ps = [int(z) for z in np.where((L & L[p]).any(1))[0]]
        old = sv[1][np.arange(n), sv[0]].sum()
        lb = settle(R, P, lb, Hr, E, ps, 3)
        if E[np.arange(n), lb].sum() - old >= -1e-9 + T * -np.log(rng.random() + 1e-12):
            lb, E, P = sv
        else:
            kept += 1
        if tries % 20 == 0:
            R, Hr, E, lb = recolour(lb, P)
            v = whole()
            if v < keep[0]:
                keep = (v, R.copy(), [list(z) for z in P], lb.copy())
    v = whole()
    if v < keep[0]:
        keep = (v, R.copy(), [list(z) for z in P], lb.copy())
    v, R, P, lb = keep
    # a colour sits at the same place in every palette that has it, when it can: flat tiles then share their pixels
    order = np.argsort(-W)
    rank = {int(c): k % 15 for k, c in enumerate(order)}
    out = []
    for p in P:
        used = np.unique(R[ix[lb == len(out)]]) if (lb == len(out)).any() else []
        p = sorted(set(p), key=lambda c: -W[c])
        s = [None] * 15
        for c in p:
            k = rank[c]
            while s[k] is not None:
                k = (k + 1) % 15
            s[k] = c
        out.append([p[0] if c is None else c for c in s])
    to = np.stack([D[:, p].argmin(1) for p in out])
    got = (to[lb][np.arange(n)[:, None], R[ix]] + 1).astype(np.uint8)
    return got, lb, np.array([rgb5[p] for p in out], float), (best, v, tries, kept)
