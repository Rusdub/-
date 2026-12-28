"""Ваза «Беркут» 24 см, один цвет: python3 gen.py выход.gcode [слот=2] [высота=240]. Корпус первой лампы-беркута (2_svetilniki/lampy_4/risunki.py), рисунок с двух сторон.
Стенка — звёздное плетение и гладкое кольцо изнутри, линии рисунка — выпуклый круглый шнур, клюв сплошной с мелкими зубцами, верх — кромка, дно — строчки. Приёмы стенки — из ../vaza_krasavica/gen.py.
Под клювом опора того же пластика: стоит на груди, до клюва зазор в один слой, отламывается. Шёлк PLA 220/60."""
import sys, os, math, importlib.util, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); A = sys.argv
sp = importlib.util.spec_from_file_location('krasavica', HERE + '/../vaza_krasavica/gen.py'); V = importlib.util.module_from_spec(sp); sp.loader.exec_module(V)
G, r, nd = V.G, V.r, V.nd
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
G.T0, G.QM = 220, 7.
LH, W, H, C0 = .3, .45, float(A[3]) if len(A) > 3 else 240., 128.; Y0, Y1 = 796., 94.; M = H / (Y0 - Y1); XC = 263.5; NL = int(round(H / LH)); SHAG, GL, GLL, RELM, KRAI = 3.4, 2.0, 1.3, 1.7, 1.5
D_ = np.array([62, 68, 76, 84, 92, 90, 82, 74, 68, 60, 52.]) * H / 240; XK = (374 - XC) * M              # толщина снизу вверх; отсюда вперёд — клюв (сплошной)
SIL = Polygon(r.MOD[1]()[0]).buffer(0); U = lambda k: Y0 - (k + .5) * LH / M
def chasti(g, a=.1): return [p for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon' and p.area > a]
def kont(k):
    """Контуры слоя: [(точки через 0,2 мм от спины, нормали, длина)], главный первым."""
    y = U(k); g = SIL.intersection(LineString([(-50, y), (650, y)])); o = []
    for q in getattr(g, 'geoms', [g]):
        if q.length < 4: continue
        a, b = (q.bounds[0] - XC) * M, (q.bounds[2] - XC) * M; D = min(np.interp(k / NL, np.linspace(0, 1, 11), D_), 9. if a > XK else 999); n = 2.7; t = np.linspace(np.pi, 3 * np.pi, 6001)
        P = np.c_[(a + b) / 2 + (b - a) / 2 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / n), D / 2 * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / n)]
        if y < 400 and a < XK:                                             # голова вперёд сужается в клюв
            h = np.interp(P[:, 0] / M + XC, [330, 352, 378, 420, 450, 478], [60, 24, 13, 8.5, 5.5, 4.5]) + 1.2 * M * max(0., y - 262); P[:, 1] /= (1 + (np.abs(P[:, 1]) / h) ** 4) ** .25
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; m = int(round(s[-1] / .2)); u = np.linspace(0, s[-1], m + 1)[:-1]; P = np.c_[np.interp(u, s, P[:, 0]), np.interp(u, s, P[:, 1])]
        T = np.roll(P, -2, 0) - np.roll(P, 2, 0); N = np.c_[T[:, 1], -T[:, 0]]; N /= np.hypot(*N.T)[:, None]; o.append((P, N, s[-1], (a + b) / 2))
    return sorted(o, key=lambda q: q[0][0, 0])
def relief():
    m, R, C, lab = r.karta(1, 8.); K = r.K; ln = R.copy(); n = m.shape; px = M / K
    for P, c in r.MOD[1]()[3]:                                              # бровь, зрачок и ноздря выпуклые, белок глаза — нет
        g = Image.new('L', n[::-1], 0); ImageDraw.Draw(g).polygon([tuple(q) for q in np.asarray(P) * K], fill=255); g = (np.asarray(g) > 0) & m; ln = ln | g if c == 'd' else ln & ~g
    zak = nd.distance_transform_edt(nd.distance_transform_edt(~ln) * px <= .8) * px > .8; ln = (zak | ln) & m
    e = np.clip(nd.distance_transform_edt(ln) * px / KRAI, 0, 1); return nd.gaussian_filter(RELM * np.sqrt(1 - (1 - e) ** 2), 1.5) * ln, K       # шнур круглый, края сходят на нет
class Model: pass
def model():
    s = Model(); R, K = relief(); s.K_ = [kont(k) for k in range(NL)]; s.Q = [unary_union([Polygon(q[0]).buffer(0) for q in L]) for L in s.K_]; s.rel = []; pr = None
    for k in range(NL):
        L = []; y = min(R.shape[0] - 1, int(U(k) * K))
        for P, N, S, c in s.K_[k]:
            t = R[y][np.clip((((P[:, 0] - c) * .985 + c) / M + XC) * K, 0, R.shape[1] - 1).astype(int)] * (k > 5); h = np.zeros(len(P))
            if pr is not None: d, i = pr[0].query(P); ro = np.clip(.3 - ((P - pr[1][i]) * N).sum(1), .08, .3); p = pr[2][i]; h = np.where(p > .01, p + ro, .02)
            if L: t = t * 0                                               # кончик клюва без шнура: иначе прирастёт к опоре
            L.append(np.where(t > 0, np.maximum(np.minimum(h, t), .02), 0))
        s.rel.append(L); P = np.vstack([q[0] for q in s.K_[k]]); h = np.concatenate([nd.maximum_filter1d(q, 5, mode='wrap') for q in L]); pr = (cKDTree(P), P, h)
    sys.path.append(os.path.dirname(os.path.abspath(__file__)) + '/../../2_svetilniki/lampy_10'); from gladko import gladko; gladko([[q[0] for q in L] for L in s.K_], s.rel)      # контуры без полочек (владелец, 28.12.2026)
    # шаг зубцов: счёт от спины, клюв не сбивает его при своём появлении
    kj = next(k for k in range(NL) if s.K_[k][0][0][:, 0].max() > XK + 8 and U(k) < 300); L = np.zeros(NL)
    def dl(k): P, N, S, c = s.K_[k][0]; i = np.flatnonzero(P[:len(P) // 2, 0] < XK - 1); return (i[-1] + 1) * .2 if len(i) else 0
    c = s.K_[kj - 1][0][2] / 2 - dl(kj)
    for k in range(NL): L[k] = s.K_[k][0][2] / 2 if k < kj else min(s.K_[k][0][2] / 2, dl(k) + c)
    s.NZ = int(round(L[::40].mean() * 2 / SHAG / 2)) * 2; s.sh = nd.gaussian_filter1d(L, 3, mode='nearest') / (s.NZ / 2); s.kj = kj
    # внутренний скос: где стенка уходит внутрь полого, под ней наращивается материал
    s.dob = {}; s.kl = {}; zona = box(XK, -90, 200, 90); m_ = None
    for k in range(NL - 1, 5, -1):
        q = s.Q[k]; kl = q.buffer(-(GLL + W)).intersection(zona) if U(k) < 300 else Polygon(); s.kl[k] = kl; vn = q.buffer(-(GL + W)); B = unary_union([q.difference(vn), kl]); m_ = B if m_ is None else unary_union([B, m_.buffer(-.24).intersection(q)])
        e = m_.difference(B).buffer(-.05).buffer(.05); e = unary_union(chasti(e, .3)); m_ = unary_union([B, e.buffer(.02)]); s.dob[k] = chasti(unary_union([e, e.buffer(-.04).buffer(.22)]).intersection(q).difference(B).buffer(-.1).buffer(.1), .4)
    # опора под клювом
    s.op = {}; S = Polygon(); zo = box((366 - XC) * M, -40, 200, 40)
    for k in range(NL - 2, 5, -1):
        if not 200 < U(k) < 470: continue
        z = .45 if U(k) < 340 else .2; j = 2.6 if U(k) > 262 else .9; S = unary_union([S, s.Q[k + 1].difference(s.Q[k].buffer(z)).intersection(zo).buffer(-.3).buffer(.3)]).buffer(j).buffer(-j)     # один столбик, а не пластинки
        S = unary_union(chasti(S.difference(s.Q[k].buffer(z)).buffer(-.5).buffer(.5), 2.)); s.op[k - 1] = S
    return s
def linii(g, a, sh, f=0.):
    v = np.array((-math.sin(a), math.cos(a))); u = np.array((math.cos(a), math.sin(a))); o = []
    for j, d in enumerate(np.arange(-99, 99, sh) + f):
        for q in getattr(t := LineString([v * d - u * 120, v * d + u * 120]).intersection(g), 'geoms', [t]):
            if q.geom_type == 'LineString' and q.length > .5: o.append(np.array(q.coords)[::1 if j % 2 else -1])
    return o
def kolca(g, n=99):
    o = []
    for j in range(n):
        q = g.buffer(-(j + .5) * W, join_style=2)
        if q.is_empty: break
        for p in chasti(q, .02): o += [np.array(e.coords) for e in [p.exterior, *p.interiors]]
    return o
def opora(s, k):
    S = s.op.get(k)
    if S is None or S.is_empty: return []
    v = lambda i: s.op.get(i) or Polygon(); verh = S.difference(v(k + 2)).buffer(-.3).buffer(.6).intersection(S); o = kolca(S, 1) + linii(S.buffer(-.4), math.pi / 2, 3.2)
    if not verh.is_empty: o += linii(verh.buffer(-.4), 0, 1.0)              # два верхних слоя чаще: клюв ложится ровнее
    return o
def nabor(o, L, v):
    L = list(L)
    while L:
        e = np.array([(l[0], l[-1]) for l in L]) + C0; j, t = divmod(int(np.hypot(e[..., 0] - o.x, e[..., 1] - o.y).argmin()), 2); l = L.pop(j); l = l[::-1] if t else l
        if np.hypot(*(l[0] - l[-1])) < .01: i = int(np.hypot(*(l + C0 - (o.x, o.y)).T).argmin()); l = np.vstack([l[i:-1], l[:i + 1]])
        o.go([tuple(l[0] + C0)]); [o.ext(x, y, 1., v, W) for x, y in np.array(LineString(l).simplify(.012).coords)[1:] + C0]
def nit(o, q, v, first): q = np.array(LineString(q).simplify(.012).coords); o.go([tuple(q[0] + C0)]) if first else o.ext(*(q[0] + C0), 1., v, W); [o.ext(x, y, 1., v, W) for x, y in q[1:] + C0]
def main(fn, slot=2):
    s = model(); o = G.Out(); o.w = W; VID = {'k': 50., 'z': 45., 's': 34.}; g_op = 0
    for k in range(NL):
        o.layer((k + 1) * LH); o.blow(0 if k == 0 else 120 if k < 3 else 235); E = NL - k
        if k < 6: q = s.Q[k]; nabor(o, kolca(q, 5) + linii(q.buffer(-5.2 * W), math.radians(45 if k % 2 else 135), W), 20. if k == 0 else 45.); continue
        v0 = o.vol; nabor(o, opora(s, k), 40.); g_op += o.vol - v0
        for i, (P, N, S, c) in enumerate(s.K_[k]):
            h = s.rel[k][i]; m = len(P); u = np.arange(m) * S / m; f = np.minimum(u, S - u) / s.sh[k]; kl = (P[:, 0] > XK) & (U(k) < 300); g = nd.gaussian_filter1d(np.where(kl, GLL, GL).astype(float), 6, mode='wrap')
            at = lambda d: (lambda q: np.vstack([q, q[:1]]))(P + N * np.broadcast_to(np.asarray(d, float), (m,))[:, None])
            if i == 0 and E <= 32:                                          # верх: последние 7 мм гладкий поясок
                n = min(4, 2 + (32 - E) // 3) if E > 24 else 5; L = [(at(-GL - W / 2 + j * GL / 4), 'k') for j in range(n)] + ([] if n == 5 else V.zub(k, P, N, h, np.minimum(g, GL - (n - 1) * GL / 4), f, 1., 1, GL - (n - 1) * GL / 4))
                for j, (q, t) in enumerate(L): nit(o, q, VID[t], j == 0)
            else:
                if i == 0: nabor(o, [np.array(p.exterior.coords) for p in chasti(s.Q[k].buffer(-(GL + W / 2)).difference(s.kl[k].buffer(.02)), 3.)], 50.)
                for j, (q, t) in enumerate(V.zub(k, P, N, h, g, f, 1., 1, g)): nit(o, q, VID[t], j == 0)
        nabor(o, linii(s.kl[k].buffer(-.1), math.radians(45 if k % 2 else 135), W), 45.) if E > 24 else None; nabor(o, [q for p in s.dob[k] for q in kolca(p)], 40.) if E > 24 else None
    g, sec = G.write(o, fn, slot, o.zl); T = open(fn).read().replace('string star tree (elka)', 'star weave vase (berkut)'); open(fn, 'w').write(T); P = s.K_[-1][0][0]
    print('ваза: %.0f г (опора %.1f г), %d ч %d мин, зубцов %d, верх снаружи %.0f×%.0f, ширина %.0f, глубина %.0f, МБ %.0f' % (g, g_op / 1000 * G.RO, sec // 3600, sec % 3600 // 60, s.NZ, *np.ptp(P, 0), max(q[0][:, 0].max() for L in s.K_ for q in L) - min(L[0][0][:, 0].min() for L in s.K_), max(np.ptp(L[0][0][:, 1]) for L in s.K_), len(T) / 1e6))
if __name__ == '__main__': main(A[1], int(A[2]) if len(A) > 2 else 2)
