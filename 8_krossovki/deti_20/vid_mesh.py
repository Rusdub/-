"""Гладкая модель щитка (те же размеры, цвета и гребни, что в gen_lico.py) на условной шлёпке — для рендера."""
import math, sys, numpy as np
sys.argv = sys.argv[:1]
import gen_lico as g, forma as f, mesh
from scipy import ndimage
MC = np.array([3, 1, 0, 2]); KD = g.KD; V, F, C = [], [], []; n0 = 0
def add(P, c, cl):
    global n0; q, F_ = mesh.grid(P); V.append(q); F.append(F_ + n0); C.append(np.broadcast_to(cl if cl is not None else c, (P.shape[0] - 1, P.shape[1] - 1)).reshape(-1)); n0 += len(q)
def fr(k):
    a = np.array([k * f.P]); p = f.surf(a, f.yfold(a))[0]; n = f.normal(a)[0]; t = np.cross(n, f.AX); t = t if t @ (f.surf(a + .1, f.yfold(a))[0] - p) > 0 else -t; return (p - f.AX * (p @ f.AX)) * KD, n, t
Z0 = .3; NT = 27 * .2; HM = 28 * .2
for k in g.RIB:
    p, n, t = fr(k); v0, v1 = g.LIM[k]; v = np.arange(v0, v1, .10); top = g.HR * np.minimum(1, np.minimum(v - v0, v1 - v) / 5)
    for s in (-1, 1):
        h = np.r_[np.linspace(0, NT, 80), NT + .001, HM, HM + .001]; X = []; Cc = []
        for i, q in enumerate(h):
            hh = np.minimum(q, np.maximum(top - .02, 0)); d = np.maximum(g.BW * (top - hh) / g.HR, 0) if i < 80 else np.minimum(np.maximum(g.BW * (top - hh) / g.HR, 0), .225)
            if i == 82: d = 0 * d
            X.append(p + np.outer(v, f.AX) + np.outer(hh + Z0 + .4, n) + np.outer(s * d, t)); c = MC[g.CODE[g.code(k, s, s * d, v, q)]] if i < 80 else np.full(len(v), 1); Cc.append(c)
        Cc = np.array(Cc); add(np.array(X), None, Cc[:-1, :-1] if 1 else 0)
def lift(poly, z0, z1):                                    # плоская деталь -> на подъём
    import trimesh
    global n0
    for P in (poly.geoms if hasattr(poly, 'geoms') else [poly]):
        m = trimesh.creation.extrude_polygon(P.simplify(.02), z1 - z0, engine='triangle') if 0 else None
        x0, y0, x1, y1 = P.bounds; st = .22; xs = np.arange(x0 - st, x1 + 2 * st, st); ys = np.arange(y0 - st, y1 + 2 * st, st); from shapely import contains_xy
        gx, gy = np.meshgrid(xs, ys, indexing='ij'); ins = contains_xy(P, (gx + st / 2), (gy + st / 2))[:-1, :-1]; k = gx / g.PP * f.P; fl = k.ravel(); u, inv = np.unique(fl, return_inverse=True); pt = f.surf(u, f.yfold(u)); base = (pt - np.outer(pt @ f.AX, f.AX)) * KD; nn = f.normal(u)
        for z in (z0, z1):
            q = base[inv] + np.outer(gy.ravel(), f.AX) + nn[inv] * z; idx = np.arange(gx.size).reshape(gx.shape); qd = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)[ins]; V.append(q); F.append(qd + n0); C.append(np.full(len(qd), 1)); n0 += len(q)
        E = [(np.pad(ins, 1)[1:-1, 1:-1] & ~np.pad(ins, 1)[1 + a:ins.shape[0] + 1 + a, 1 + b:ins.shape[1] + 1 + b], a, b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]; N = gx.size; b0 = n0 - 2 * N
        for M_, a, b in E:
            i, j = np.nonzero(M_); idx = np.arange(N).reshape(gx.shape); e1 = idx[i + (a > 0), j + (b > 0)]; e2 = idx[i + (1 if a >= 0 else 0) if b else i + (a > 0), j + 1 if a else j + (b > 0)]; e2 = idx[i + 1, j + (b > 0)] if b else idx[i + (a > 0), j + 1]; e1 = idx[i, j + (b > 0)] if b else idx[i + (a > 0), j]; F.append(np.stack([e1, e2, e2 + N, e1 + N], -1) + b0); C.append(np.full(len(i), 1))
lift(g.FLM, Z0, Z0 + .4); lift(g.BARS, Z0, Z0 + 1.2)
f.HR = .02; a, b, c = mesh.build(); V.append(a * KD); F.append(b + n0); C.append(np.where(c == 4, 5, c)); np.savez('/tmp/claude-0/s/129253375569/scratchpad/mul/detv.npz', V=np.concatenate(V) / KD, F=np.concatenate(F), C=np.concatenate(C)); print(n0)
