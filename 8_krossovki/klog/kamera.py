"""Камера картинки владельца для ближнего клога: точки моей формы <-> точки картинки. x формы зеркальный (на картинке ближний — левый)."""
import numpy as np
from scipy.optimize import least_squares
PT = [((57.5, -20, 55), (897, 430), 1), ((-43, -20, 55), (688, 373), 1), ((33.5, 138, 29), (545, 705), 1), ((-50, 125, 30), (367, 655), .7), ((0, 11, 90), (640, 324), 1), ((30, 132, 0), (590, 765), .5), ((55, 60, 0), (800, 685), .5), ((38, -70, 0), (915, 557), .6), ((38, -112, 0), (1020, 462), .4), ((0, -132, 72), (985, 285), .3)]
def proj(q, P):
    P = np.asarray(P, float) * (-1, 1, 1); a, b, d, f, tx, ty, tz = q; c = np.array([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), np.sin(b)]); T = np.array([tx, ty, tz]); r = np.array([-np.sin(a), np.cos(a), 0]); u = np.cross(c, r); v = P - T; z = d - v @ c; return np.stack([576 + f * (v @ r) / z, 432 - f * (v @ u) / z], -1)
def fit():
    P = np.array([p[0] for p in PT], float); I = np.array([p[1] for p in PT], float); w = np.array([p[2] for p in PT]); best = None
    for a in np.radians(range(0, 360, 30)):
        for b in (.5, .7):
            r = least_squares(lambda q: ((proj(q, P) - I) * w[:, None]).ravel(), [a, b, 700, 1800, 0, 0, 40], x_scale=[.1, .1, 100, 200, 20, 20, 20], bounds=([-9, .1, 200, 300, -400, -400, -200], [9, 1.4, 3000, 9000, 400, 400, 200]))
            if best is None or r.cost < best.cost: best = r
    return best.x, (proj(best.x, P) - I).round(0)
if __name__ == '__main__': q, e = fit(); print(q.round(3), np.degrees(q[:2]).round(1)); print(np.c_[[p[1] for p in PT], e]); np.save('/tmp/claude-0/s/129253375569/scratchpad/klog/kam.npy', q)
