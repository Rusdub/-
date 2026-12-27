"""Сила защёлок кольца: рама из 720 брусков, толщина стенки по слоям взята из самой фигуры кольца. python3 sila.py [модуль упругости, МПа]"""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); E = float(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1][0].isdigit() else 2500.; sys.argv = ['x', 'y', 'pla']
import gen_kolco as K
from shapely.geometry import LineString
N = 360; F = [K.figura(K.HU - (i + .5) * K.LH) for i in range(K.NL)]; th = K.c0 + np.arange(N) * 2 * math.pi / N; I = np.zeros(N); A = np.zeros(N); C = np.zeros(N); tm = np.zeros(N)
for q in range(N):
    a = th[q] + math.pi / N; L = LineString([(50 * math.cos(a), 50 * math.sin(a)), (66 * math.cos(a), 66 * math.sin(a))]); r = []
    for f in F:
        g = L.intersection(f)
        for h in getattr(g, 'geoms', [g]):
            if h.length > .05: c = np.hypot(*np.array(h.coords).T); r.append((c.min(), c.max()))
    r = np.array(r); t = r[:, 1] - r[:, 0]; m = r.mean(1); A[q] = (t * K.LH).sum(); C[q] = (t * m).sum() / t.sum(); I[q] = K.LH * (t ** 3 / 12 + t * (m - C[q]) ** 2).sum(); tm[q] = max(r[:, 1].max() - C[q], C[q] - r[:, 0].min())
P = np.c_[C * np.cos(th), C * np.sin(th)]; M = np.zeros((3 * N, 3 * N))
for q in range(N):
    p = (q + 1) % N; d = P[p] - P[q]; l = math.hypot(*d); c, s = d / l; e = E * A[q] / l; b = E * I[q]; k = np.array([[e, 0, 0, -e, 0, 0], [0, 12 * b / l ** 3, 6 * b / l ** 2, 0, -12 * b / l ** 3, 6 * b / l ** 2], [0, 6 * b / l ** 2, 4 * b / l, 0, -6 * b / l ** 2, 2 * b / l], [-e, 0, 0, e, 0, 0], [0, -12 * b / l ** 3, -6 * b / l ** 2, 0, 12 * b / l ** 3, -6 * b / l ** 2], [0, 6 * b / l ** 2, 2 * b / l, 0, -6 * b / l ** 2, 4 * b / l]]); T = np.zeros((6, 6))
    for w in (0, 3): T[w:w + 2, w:w + 2] = [[c, s], [-s, c]]; T[w + 2, w + 2] = 1
    ix = [3 * q, 3 * q + 1, 3 * q + 2, 3 * p, 3 * p + 1, 3 * p + 2]; M[np.ix_(ix, ix)] += T.T @ k @ T
M += np.eye(3 * N) * 1e-6
def nazhat(g0, nuzhno, imya, ugol):
    f = np.zeros(3 * N); J = [int(round((g0 + 60 * j) % 360 / 360 * N)) % N for j in range(6)]
    for j in J: f[3 * j:3 * j + 2] = -np.array([math.cos(th[j]), math.sin(th[j])])
    u = np.linalg.solve(M, f).reshape(-1, 3); r = u[:, 0] * np.cos(th) + u[:, 1] * np.sin(th); y = -r[J].mean(); F1 = nuzhno / y; k = np.diff(np.r_[u[:, 2], u[:1, 2]]) / np.hypot(*(np.roll(P, -1, 0) - P).T); sg = (abs(k) * E * tm).max() * F1; mu = .3; t = math.radians(ugol); w = math.tan(t + math.atan(mu)); jz = [int(round((K.AT + 60 * j) % 360 / 360 * N)) % N for j in range(6)]
    print('%s: отжать на %.2f мм — %.1f Н на зуб, нажать всего %.0f Н (%.1f кг), у язычков кольцо выходит наружу на %.2f мм, напряжение %.0f МПа' % (imya, nuzhno, F1, 6 * F1 * w, .6 * F1 * w, r[jz].mean() * F1, sg)); return F1
print('стенка: момент инерции %.2f…%.1f мм⁴' % (I.min(), I.max())); a = nazhat(K.AU, .8 + K.NV, 'верх на кольцо', math.degrees(math.atan(.2 / .3))); nazhat(K.AD, .95 + .05, 'кольцо в низ', 45.)
print('сорвать верх с кольца: %.0f Н (%.1f кг)' % (6 * a * math.tan(math.radians(45) + math.atan(.3)), .6 * a * math.tan(math.radians(45) + math.atan(.3))))
