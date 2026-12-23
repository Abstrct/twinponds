"""Garden furniture as solids: boards in 3-D, seen by the same camera as the title's cabin, so a chair turned any way
still stands on the ground. raster() gives a material level per pixel, cut along every board's edge."""
import math
import numpy as np

EYE, HOR, F = 1.6, 150., 150.                        # metres, the horizon's line, pixels per metre at one metre


def cam(p, cx=128.):
    x, y, z = p                                      # right, up, away
    return cx + F * x / z, HOR - F * (y - EYE) / z, z


def board(a, b, w, t, up):
    """a plank from a to b: w wide, t thick; up = the way its broad face looks"""
    a, b, up = (np.array(v, float) for v in (a, b, up))
    d = (b - a) / np.linalg.norm(b - a)
    s = np.cross(d, up); s /= np.linalg.norm(s)
    n = np.cross(s, d)
    s, n = s * w / 2, n * t / 2
    c = [q + i * s + j * n for q in (a, b) for i in (-1, 1) for j in (-1, 1)]
    return [(c[0], c[1], c[3], c[2]), (c[4], c[5], c[7], c[6]), (c[0], c[1], c[5], c[4]), (c[2], c[3], c[7], c[6]), (c[0], c[2], c[6], c[4]), (c[1], c[3], c[7], c[5])]


def chair():
    """an Adirondack: facing +z (away from us), feet on the ground, in metres"""
    B = []
    lean = math.radians(24)
    at = lambda h, x=0: (x, .30 + h * math.cos(lean), -.18 - h * math.sin(lean))
    look = (0, math.sin(lean), math.cos(lean))
    n = 7
    for k in range(n):                               # the fan
        u = (k - (n - 1) / 2) / ((n - 1) / 2)
        top = .80 - .17 * u * u
        B.append(board(at(-.04, u * .20), at(top, u * .30), .080, .025, look))
    B.append(board(at(.42, -.30), at(.42, .30), .06, .03, look))
    for k in range(5):                               # the seat, tipping back
        z = -.14 + k * .125
        y = .29 + (z + .14) * .16
        B.append(board((-.27, y, z), (.27, y, z), .11, .025, (0, 1, -.16)))
    for s in (-1, 1):
        B.append(board((s * .36, .54, -.46), (s * .36, .56, .46), .15, .028, (0, 1, 0)))    # arms
        B.append(board((s * .33, 0, .34), (s * .33, .55, .34), .10, .035, (s, 0, 0)))       # front legs
        B.append(board((s * .30, .02, -.62), (s * .30, .36, .38), .11, .035, (s, 0, 0)))    # the long rails: back legs
        B.append(board((s * .34, .20, -.30), (s * .34, .54, -.40), .06, .03, (s, 0, 0)))
    return B


def raster(boards, pos, turn, W, H, lights, cx=128., amb=1.0):
    """-> level (float, nan = nothing), board id. lights = [(point, strength, reach)]"""
    c, s = math.cos(turn), math.sin(turn)
    R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    Z = np.full((H, W), 1e9); L = np.full((H, W), np.nan); I = np.full((H, W), -1)
    eye = np.array([0, EYE, 0])
    for bi, b in enumerate(boards):
        for q in b:
            P = [R @ np.array(p) + np.array(pos) for p in q]
            n = np.cross(P[1] - P[0], P[2] - P[0]); m = np.linalg.norm(n)
            if m < 1e-9:
                continue
            n /= m
            mid = sum(P) / 4
            if n @ (eye - mid) < 0:
                n = -n
            l = amb + .5 * max(0, n[1])
            for lp, st, reach in lights:
                v = np.array(lp) - mid; d = np.linalg.norm(v)
                l += st * max(0, n @ v / d) / (1 + (d / reach) ** 2)
            S = [cam(p, cx) for p in P]
            for tri in ((0, 1, 2), (0, 2, 3)):
                (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = (S[k] for k in tri)
                D = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
                if abs(D) < 1e-6:
                    continue
                ya, yb = max(0, int(min(y0, y1, y2))), min(H - 1, int(max(y0, y1, y2)) + 1)
                xa, xb = max(0, int(min(x0, x1, x2))), min(W - 1, int(max(x0, x1, x2)) + 1)
                if ya > yb or xa > xb:
                    continue
                yy, xx = np.mgrid[ya:yb + 1, xa:xb + 1] + .5
                u = ((y1 - y2) * (xx - x2) + (x2 - x1) * (yy - y2)) / D
                v = ((y2 - y0) * (xx - x2) + (x0 - x2) * (yy - y2)) / D
                w = 1 - u - v
                z = 1 / (u / z0 + v / z1 + w / z2 + 1e-12)
                sub = (slice(ya, yb + 1), slice(xa, xb + 1))
                ok = (u >= -.001) & (v >= -.001) & (w >= -.001) & (z < Z[sub] - 1e-4)
                Z[sub][ok] = z[ok]; L[sub][ok] = l; I[sub][ok] = bi
    return L, I, Z
