"""Как маска из PETG ложится на голову: упругий лист (жёсткость из G-code), упор в лоб, змейка тянет вокруг затылка.
PAPKA=папка_для_временных python3 izgib.py → таблица: обхват головы, сила, зазор у висков, растяжение листа."""
import sys, os, tempfile, math, io, contextlib, numpy as np, shapely, pickle
D0 = os.path.dirname(os.path.abspath(__file__)); PAPKA = os.environ.get('PAPKA') or tempfile.mkdtemp(); sys.path.insert(0, D0); os.chdir(D0); sys.argv = ['vid.py', PAPKA, '100', '100', '1', 'none']
import vid
B0 = sys.argv; sys.argv = ['gibkost.py'] + ([os.environ['FAIL']] if os.environ.get('FAIL') else []); b = io.StringIO()
with contextlib.redirect_stdout(b): import gibkost as K
sys.argv = B0
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
from scipy.optimize import minimize
P = K.P; E = K.E; att = P.XB + P.DL; G = vid.Golova(); y0 = G.Y1 - vid.Y0 - 2.9; hy = P.YB
n = 39; ds = att / n; sx = (np.arange(n) + .5) * ds; EI = E * np.array([1 / np.mean(1 / np.maximum(K.I[(K.x >= c - ds / 2) & (K.x < c + ds / 2)], 1e-3)) for c in sx])          # Н·мм²
from scipy.ndimage import map_coordinates
def pole(W):
    """Поле расстояний до головы: < 0 внутри. Шаг 1 мм."""
    X, Y = np.meshgrid(np.arange(-20., 131.), np.arange(-140., 141.)); q = shapely.points(X, Y); d = shapely.distance(W.exterior, q) * np.where(shapely.contains(W, q), -1, 1); gy, gx = np.gradient(d); return lambda p: [map_coordinates(a, [p[:, 1] + 140, p[:, 0] + 20], order=1, mode='nearest') for a in (d, gx, gy)]
def golova(m):                                              # m — во сколько раз голова больше манекена (обхват)
    c = [np.asarray(G.sech(y0 + hy + d, 0.)) * m for d in (-12, 0, 12, 24, 34)]; return c[1], unary_union([Polygon(q).buffer(0) for q in c]).convex_hull
def reshit(m, zp=1., vyvod=False):
    C, W = golova(m); C = np.asarray(Polygon(C).convex_hull.exterior.coords); W = W.buffer(.4); ring = np.asarray(shapely.segmentize(W.exterior, 1.).coords); zt = ring[:, 1].max(); PF = pole(W); back = C[C[:, 1].argmin()]
    dl = np.asarray(shapely.segmentize(shapely.LinearRing(C), .5).coords)[:-1]; i0 = int(np.argmin(np.hypot(dl[:, 0], dl[:, 1] - back[1]))); R = dl[(i0 + np.arange(len(dl))) % len(dl)]; R = R if R[len(R) // 4, 0] > 0 else np.r_[R[:1], R[:0:-1]]; R = R[:len(R) // 2 + 1]; ar = np.r_[0, np.cumsum(np.hypot(*np.diff(R, axis=0).T))]          # правая половина от затылка вперёд
    th = np.zeros(n); zc = zt + .01; T = .6; u = np.array([-.35, -.94]); kp = 40.
    def form(v):
        t, z = v[:n], v[n]; return np.c_[np.cumsum(np.cos(t)) * ds, z - np.cumsum(np.sin(t)) * ds]
    def f(v):
        t = v[:n]; q = form(v); kap = np.diff(np.r_[0., t]) / ds; kap[0] *= 2; e = .5 * (EI * 1. * kap ** 2).sum() * ds; g = np.zeros(n + 1); w = EI * kap; w[0] *= 2; g[:n] += w; g[:n - 1] -= w[1:]
        F = np.zeros((n, 2)); F[-1] -= T * u; e -= T * (u * q[-1]).sum(); d, gx, gy = PF(q); pen = np.minimum(d, 0.); e += .5 * kp * (pen ** 2).sum(); F[:, 0] += kp * pen * gx; F[:, 1] += kp * pen * gy
        h = max(0., zt - v[n]); e += .5 * kp * 5 * h * h; g[n] -= kp * 5 * h; S = np.cumsum(F[::-1], 0)[::-1]; g[:n] += ds * (-np.sin(t) * S[:, 0] - np.cos(t) * S[:, 1]); g[n] += F[:, 1].sum(); return e, g
    v = np.r_[np.linspace(0, .3, n), zc]
    for it in range(14):
        v = minimize(f, v, jac=True, method='L-BFGS-B', options=dict(maxiter=600, maxfun=900, ftol=1e-11, gtol=1e-6)).x; q = form(v); p = q[-1]; d = R - p; t = np.gradient(R, axis=0); cr = d[:, 0] * t[:, 1] - d[:, 1] * t[:, 0]; ok = np.where((np.sign(cr[1:]) != np.sign(cr[:-1])) & (R[1:, 0] > 5))[0]; j = int(ok[0]) if len(ok) else int(np.argmin(np.hypot(*d.T)))
        put = np.hypot(*(R[j] - p)) + ar[j]; un = (R[j] - p) / max(np.hypot(*(R[j] - p)), 1e-6); Tn = zp * max(0., 2 * put - K.Lk) / K.L0 * P.Zmeika.LM * E * K.J / K.y2; du = np.abs(un - u).max() + abs(Tn - T); u = .5 * u + .5 * un; u /= np.hypot(*u); T = .5 * T + .5 * Tn
        if du < .004: break
    zaz = W.exterior.distance(Point(*p)); kap = np.diff(np.r_[0., v[:n]]) / ds; kas = max([0] + [sx[i] for i in range(n) if W.exterior.distance(Point(*q[i])) < .6 or W.contains(Point(*q[i]))]); C0 = np.asarray(G.sech(y0 + hy, 0.)) * m; ob = shapely.LinearRing(C0).length; z0 = np.interp(sx, K.x, K.z0)
    return dict(ob=ob, T=T, q=q, v=v, zaz=zaz, kas=kas, rad=1 / np.abs(kap[1:]).max(), rast=100 * (np.abs(kap) * np.maximum(.5 - z0, z0)).max(), R=R[:j + 1], put=put, W=W, naz=zt - p[1], shir=p[0], it=it)
if __name__ == '__main__':
    import multiprocessing as mp
    with mp.Pool(4) as pool: r = pool.starmap(reshit, [(m, z) for z in (1., 2.) for m in (.987, 1.025, 1.063, 1.1, 1.139)])
    for i, a in enumerate(r): print('%s обхват %.0f мм: тянет %.2f Н (%3.0f г), назад у ушка %.0f мм, полуширина %.0f, лежит на лице до %.0f мм от носа, зазор у ушка %.1f мм, радиус %.0f мм, растяжение листа %.2f %%, итераций %d' % ('змейка  ' if i < 5 else 'вдвое туже', a['ob'], a['T'], a['T'] * 102, a['naz'], a['shir'], a['kas'], a['zaz'], a['rad'], a['rast'], a['it']))
