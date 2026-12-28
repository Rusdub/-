"""Камень лампы «Танцовщица» послойно: стенка звёздным плетением снаружи и изнутри (приёмы ../lampy_10/gen.py), девушка — гладкими нитями на плетении, большие белые поля — мелким плетением.
nitki(j) → список слоёв [(цвет, точки мм)], ось X посередине. Для вида; файлы печати — отдельно."""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); A_ = sys.argv; sys.argv = ['x', 'y']; sys.path[:0] = [HERE, HERE + '/../lampy_10']
import gen as B, karta as K
from gen import nd, LH, W, GLB, GLM, PI2, Polygon, LineString, SHAG
NAR = 1.6; _u = np.linspace(-1, 1, 41); GL = .5 + .5 * (1 - np.abs(_u) ** 2.6) ** (1 / 2.2); GLUB = 70.      # NAR — на сколько мм слой может быть шире соседнего (нижний край стоит на опоре); глубина — галькой
class Kam(B.Fig):
    def __init__(s, j, C=None, Rl=None, lv=None, H=None, ugol=2.5, gl=None):
        if C is None: C, Rl, lv, H, _ = K.karta(j)
        s.NZ = NZ = int(round(H / LH)); s.H = H; B.ZO, B.ZF = 0., H; s.C, s.R = C, Rl; s.M = B.KS * K.P; s.d = dict(gl=GL * GLUB if gl is None else gl, ugol=ugol, os=C.shape[1] / 2 / B.KS, niz=C.shape[0] / B.KS, melko='w'); n = len(lv); g = [lv[min(n - 1, int((H - (k + .5) * LH) / K.P))] for k in range(NZ)]; s.gr = [tuple(q) for q in g]
        for k in range(1, NZ): a0, b0 = s.gr[k - 1]; s.gr[k] = min(max(s.gr[k][0], a0 - NAR), a0 + NAR), max(min(s.gr[k][1], b0 + NAR), b0 - NAR)
        s.kont, s.rel, s.cv = {}, {}, {}; pr = None
        for k in range(NZ):
            P, N, c, u, S = s.kont[k] = s.forma(k, H); y = min(n - 1, int((H - (k + .5) * LH) / K.P)); t = Rl[y][c] * (k >= 3); h = np.zeros(len(P)); cv = C[y][c]
            if pr is not None:
                P0, h0, u0 = pr; f = u / S; q = np.c_[np.interp(f, u0, P0[:, 0], period=1), np.interp(f, u0, P0[:, 1], period=1)]; ro = np.clip(.3 - ((P - q) * N).sum(1), .08, .3); p = nd.maximum_filter1d(np.interp(f, u0, h0, period=1), 5, mode='wrap'); h = np.where(p > .01, p + ro, .02)
            h = np.where(t > .05, np.maximum(np.minimum(h, t), .02), 0); s.rel[k] = h; pr = (P, h, u / S); s.cv[k] = cv
        s.plavno()                                                      # контуры без полочек (владелец, 28.12.2026)
        s.NZub = int(round(np.mean([s.kont[k][4] for k in s.kont]) / SHAG))
    def forma(s, k, H):
        a, b = s.gr[k]; g = s.d['gl']; D = np.interp((k + .5) * LH / H, np.linspace(0, 1, len(g)), g); n = s.d['ugol']; t = np.linspace(0, PI2, 4001); P = np.c_[(a + b) / 2 + (b - a) / 2 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / n), D / 2 * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / n)]; q = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; m = int(round(q[-1] / .2)); u = np.linspace(0, q[-1], m + 1)[:-1]
        P = np.c_[np.interp(u, q, P[:, 0]), np.interp(u, q, P[:, 1])]; T = np.roll(P, -2, 0) - np.roll(P, 2, 0); N = np.c_[T[:, 1], -T[:, 0]]; N /= np.hypot(*N.T)[:, None]; return P, N, np.clip((P[:, 0] / s.M + s.d['os']) * B.KS, 0, s.C.shape[1] - 1).astype(int), u, q[-1]
    def sloy(s, k):
        P, N, c, u, S = s.kont[k]; g = nd.gaussian_filter1d(np.where(s.cv[k] == 'w', GLM, GLB), 6, mode='wrap'); O = [(c_, L) for c_, L in B.zub(P, N, s.rel[k], s.cv[k], g, u, S, s.NZub, k)]
        sos = [Polygon(s.kont[i][0]).buffer(0) for i in (k - 1, k + 1) if 0 <= i < s.NZ]; f = max(set(s.cv[k]), key=list(s.cv[k]).count)
        for q in sos:                                                                    # пологие края — сплошные кольца, пока сосед уже этого слоя
            if Polygon(P).difference(q).area > .45 * S: O += [(f, np.array(r.exterior.coords)) for i in range(1, 6) for r in B.chasti(Polygon(P).buffer(-GLB - W * i)) if i * W < 3]
        if k in (0, s.NZ - 1):
            q = Polygon(P - N * (W + GLB)).buffer(0); x0, y0, x1, y1 = q.bounds; O += [(f, l) for d in np.arange(y0, y1, W) for l in B.lin(LineString([(x0 - 9, d), (x1 + 9, d)]).intersection(q))]
        return O
def podstavka():
    n = 210; lv = np.tile([-77.5, 77.5], (n, 1)); C = np.full((n, K.WM), 'k', '<U1'); return Kam(-1, C, np.zeros(C.shape, np.float32), lv, 21., ugol=14., gl=np.full(11, 95.))
def abazhur():
    HA, O = 162., []
    for k in range(int(HA / LH)):
        z = (k + .5) * LH; r = 126.6 - 24. * z / HA; s = np.linspace(0, PI2, 240 * 10 + 1); q = r + .45 * np.sin(240 * s + math.pi * (k // 4 % 2)) * (3 < z < HA - 3); O.append([('r', np.c_[q * np.cos(s), q * np.sin(s)])])
    return O
