"""1.3 «Рог и лицо» — арка на двух ногах, без круглого основания: python3 gen_arka.py выход.gcode. Рисунок — figury.f3, приёмы стенки, полки и гнезда — gen.py.
Наверху те же полка и гнездо E14 и та же высота, что у остальных ламп на основании: абажур общий. Провод: из гнезда вниз внутри, по левой ноге, окошко сзади у пола.
Ноги снизу открыты посередине: туда кладут мешочек с песком. Под сводом арки золотая опора: стоит на столе, до свода зазор в слой, вынимается вниз."""
import sys, os, math, numpy as np
os.environ['ARKA'] = '1'; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gen as B
from gen import G, nd, Polygon, Point, LineString, box, unary_union, LH, W, ZF, GLB, GLM, SHAG, RH, KS, TOOL, PI2, chasti, lin, kolca, kolco, shtrih, makushka
from scipy.spatial import cKDTree
G.PX, G.PY = 118.5, 100.; K0 = 4; OKNO = 4.                                      # слоёв дна; полуширина окошка под провод
def rings(p): return [np.array(q.exterior.coords) for q in chasti(p, 3.)]
class Arka(B.Fig):
    def __init__(s, i):
        s.karta(i); d = s.d; HI = s.C.shape[0]; s.L = []; s.Q = []; s.rel = []; s.cv = []; s.faz = []; s.kont = {}; s.i = 0; pr = None; gr = None; cx, a_, yc, yt = d['shchel']; s.x0 = (cx - d['os']) * s.M; F = {}; NK = int(ZF / LH)
        for k in range(NK):
            g = s.kray(k)
            if g is None: break
            a, b = g
            if gr: a, b = min(max(a, gr[0] - .29), gr[0] + .5), max(min(b, gr[1] + .29), gr[1] - .5)
            gr = a, b; F[k] = (a, b)
        s.K = len(F); D = lambda k: np.interp(k / s.K, np.linspace(0, 1, 11), d['gl']); n = d['ugol']; t = np.linspace(math.pi, 3 * math.pi, 4001); lv, pv = [], []
        for k, (a, b) in F.items():                                           # длина полуобвода от левого и от правого края до середины: одинаковое число зубцов на любой высоте
            P = np.c_[(a + b) / 2 + (b - a) / 2 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / n), D(k) / 2 * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / n)]; h = P[:2001]; e = np.r_[0, np.cumsum(np.hypot(*np.diff(h, axis=0).T))]; j = np.interp(s.x0, h[:, 0], e); lv.append(j); pv.append(e[-1] - j); F[k] = Polygon(P).buffer(0), (a + b) / 2, a, b
        s.nl, s.np_ = (int(round(np.mean(q) / SHAG)) for q in (lv, pv))
        for k in range(s.K):
            Q, mid, a, b = F[k]; y = d['niz'] - (k + .5) * LH / s.M; hw = 0 if y <= yt else a_ if y >= yc else a_ * math.sqrt(1 - ((yc - y) / (yc - yt)) ** 2); hw *= s.M; s.hw = getattr(s, 'hw', []) + [hw]
            if hw: Q = Q.difference(box(s.x0 - hw, -99, s.x0 + hw, 99)).buffer(-3).buffer(3, 24)
            pol = sorted(chasti(Q, 50), key=lambda p: p.bounds[0]); s.Q.append(unary_union(pol)); L = []; RL = []; CV = []; FZ = []; yy = min(HI - 1, int(y * KS))
            for j, p in enumerate(pol):
                P = np.array(p.exterior.coords)[:-1]; P = P if p.exterior.is_ccw else P[::-1]; e = P[:, 0].max() if j else P[:, 0].min(); c = np.flatnonzero(np.abs(P[:, 0] - e) < .02); i0 = c[np.abs(P[c, 1]).argmin()]; P = np.vstack([P[i0:], P[:i0 + 1]])
                u = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; m = int(round(u[-1] / .2)); U = np.linspace(0, u[-1], m + 1)[:-1]; P = np.c_[np.interp(U, u, P[:, 0]), np.interp(U, u, P[:, 1])]; Sd = u[-1]
                T = np.roll(P, -2, 0) - np.roll(P, 2, 0); N = np.c_[T[:, 1], -T[:, 0]]; N /= np.hypot(*N.T)[:, None]; v = np.minimum(U, Sd - U); x = (P[:, 0] - mid) * .985 + mid; c = np.clip((x / s.M + d['os']) * KS, 0, s.C.shape[1] - 1).astype(int)
                if j: f = v / (pv[k] / s.np_)
                elif hw: f = v / (lv[k] / s.nl)
                else: ur = U[P[:, 0].argmax()]; r = np.abs(U - ur); f = np.where(P[:, 0] < s.x0, v / (lv[k] / s.nl), s.nl + s.np_ - r / (pv[k] / s.np_))
                t_ = s.R[yy][c] * (k >= 4); h = np.zeros(m)
                if hw: t_ = np.where(N[:, 0] * np.sign(s.x0 - P[:, 0]) > .5, 0, t_)      # внутренние бока ног без шнура
                if pr is not None: di, ix = pr[0].query(P); ro = np.clip(.3 - ((P - pr[1][ix]) * N).sum(1), .08, .3); q = pr[2][ix]; h = np.where(q > .01, q + ro, .02)
                L.append((P, N, c, U, Sd)); RL.append(np.where(t_ > 0, np.maximum(np.minimum(h, t_), .02), 0)); CV.append(s.C[yy][c]); FZ.append(f)
            s.L.append(L); s.rel.append(RL); s.cv.append(CV); s.faz.append(FZ); s.__dict__.setdefault('_', 0); pr = (cKDTree(A_ := np.vstack([q[0] for q in L])), A_, np.concatenate([nd.maximum_filter1d(q, 5, mode='wrap') for q in RL]))
            if not hw: s.kont[k] = L[0]
        B.gladko([[q[0] for q in L] for L in s.L], s.rel)
        s.svod_(); s.svod = np.zeros(G.NZ); s.op = {}; s.ka = min(s.kont); print('свод закрывается на слое', s.ka, 'рёбра полки до слоя', min(s.reb), 'зубцов слева/справа', s.nl, s.np_)
        c = s.L[10][0][0]; s.xn = (c[:, 0].min() + c[:, 0].max()) / 2            # окошко провода: посередине левой ноги, сзади
        s.pol = {}
        for k in range(s.ka - 60, s.ka + 4):                                      # пол над сводом
            h0 = s.hw[k - 4]
            if h0 > s.hw[k]: s.pol[k] = box(s.x0 - h0 - 1.5, -99, s.x0 + h0 + 1.5, 99).intersection(s.Q[k].buffer(-(2 * GLB + W + .3)))
        s.opora = {}; q = Polygon(); core = box(s.x0 - 14, -21, s.x0 + 14, 21).buffer(-3).buffer(3)
        for k in range(s.ka + 3, 1, -1):
            nov = s.Q[k].difference(s.Q[k - 1].buffer(.32)).intersection(box(s.x0 - 27, -60, s.x0 + 27, 60)).buffer(-.02); q = unary_union([q, nov.buffer(.3)]).buffer(2).buffer(-2)
            q = unary_union([q.buffer(-.09), core]) if k < s.ka - 8 and not q.is_empty else q; q = q.difference(unary_union([s.Q[k - 2].buffer(.5), s.Q[k - 1].buffer(.3)])); q = unary_union(chasti(q.buffer(-.5).buffer(.5), 4.)); s.opora[k - 2] = q
        s.verhushka(gr)
    def verhushka(s, gr):
        """Рисунок и плетение до самого горлышка, а не гладкие кольца (владелец, 28.12.2026)."""
        d = s.d; s.dg = {}; y0 = s.sil.bounds[1]; s.NZub = 2 * (s.nl + s.np_); P0 = s.L[-1][0][0]; h0 = s.rel[-1][0]; s.gr = {}; D0 = float(np.ptp(P0[:, 1]))
        for k in range(s.K, int(G.ZL / LH)):
            g = s.kray(k)
            if g is None: break
            y = d['niz'] - (k + .5) * LH / s.M; gr = s.gr[k] = min(max(g[0], gr[0] - .29), gr[0] + .95), max(min(g[1], gr[1] + .29), gr[1] - .95); D0 = s.dg[k] = min(D0, max(d['gl'][-1] * max(0., (y - y0) / (d['verh'] - y0)) ** .35, 6., D0 - 1.9))
            P, N, c, u, S_ = s.kont[k] = s.forma(k); yy = min(s.C.shape[0] - 1, int(y * KS)); s.cv[k:] = [s.C[yy][c]]; e, ix = cKDTree(P0).query(P); q = nd.maximum_filter1d(h0, 5, mode='wrap')[ix]; t = s.R[yy][c]
            h = np.where(t > 0, np.maximum(np.minimum(np.where(q > .01, q + np.clip(.3 - ((P - P0[ix]) * N).sum(1), .08, .22), .02), t), .02), 0); s.rel[k:] = [h]; P0, h0 = P, h
        s.K = min(s.K, len(s.L))
        n = len(s.L); q = sorted(k for k in s.kont if k >= n); R = [np.concatenate(s.rel[n - 1])] + [s.rel[k] for k in q]; B.gladko([np.vstack([x[0] for x in s.L[-1]])] + [s.kont[k][0] for k in q], R)
        for k, h in zip(q, R[1:]): s.rel[k] = h
        s.opora_n()
    def opora_n(s, st=.25, most=17):
        """Шнур опирается на напечатанное ниже — то же, что Fig.opora_ в gen.py, но слой из нескольких кусков (29.12.2026)."""
        s.nar = {}; s.narL = {}; pr = None; niz = -GLB + 2 * W + .2; n = len(s.L)
        for k in range(max(max(s.kont) + 1, n)):
            if k < s.K: K_ = [(P, N, h, cv, f) for (P, N, c, u, Sd), h, cv, f in zip(s.L[k], s.rel[k], s.cv[k], s.faz[k])]
            elif k in s.kont: P, N, c, u, S_ = s.kont[k]; K_ = [(P, N, s.rel[k], s.cv[k], u / S_ * s.NZub)]
            else: break
            TP, PP, o = [], [], []
            for P, N, h, cv, f in K_:
                pol = h > 0; g = nd.gaussian_filter1d(np.where(cv == s.d['melko'], GLM, GLB), 6, mode='wrap'); tr = 1 - np.abs(2 * ((f + .5 * ((k // B.POL) % 2)) % 1) - 1); pole = (-g + .13) * (1 - tr); d = h.copy()
                if k < K0: pole = np.zeros(len(P))
                elif pr is not None:
                    di, ix = pr[0].query(P); dv = np.clip(st - ((P - pr[1][ix]) * N).sum(1), .03, st); a = pr[2][ix] + dv; a = np.where(pol, a, -9.); a = np.maximum(a, np.where(pol, nd.grey_closing(a, most, mode='wrap'), -9.)); d = np.where(pol, np.minimum(h, a), h)
                o.append(np.where(pol & (d < niz), niz, d)); TP.append(nd.maximum_filter1d(np.where(pol, np.maximum(d, -1.75), pole), 3, mode='wrap')); PP.append(P)
            if k < s.K: s.narL[k] = o
            else: s.nar[k] = o[0]
            A_ = np.vstack(PP); pr = (cKDTree(A_), A_, np.concatenate(TP))
F = None
def vyrez(L, k):
    """Окошко под провод сзади у пола, верх домиком."""
    z = (k + .5) * LH; h = OKNO if z < 5.5 else OKNO - (z - 5.5)
    if k < K0 or h <= .3: return L
    b = box(F.xn - h, 0, F.xn + h, 90); o = []
    for a, P, w in L:
        P = np.vstack([P, P[:1]]) if a == 'ring' else P; l = LineString(P)
        if not l.intersects(b): o.append((a, P[:-1] if a == 'ring' else P, w)); continue
        q = l.difference(b); g = [np.array(x.coords) for x in getattr(q, 'geoms', [q]) if x.length > .6]
        if len(g) > 1 and np.hypot(*(g[0][0] - g[-1][-1])) < .01: g[0] = np.vstack([g[-1], g[0]]); g.pop()
        o += [('l', x, w) for x in g]
    return o
def linii(g, os_, sh): return [('l', l, W) for d in np.arange(-120, 120, sh) for l in lin(LineString([(d, -99), (d, 99)] if os_ else [(-120, d), (120, d)]).intersection(g))]
def plan(k):
    z = (k + .5) * LH
    if k >= F.K: B.F = F; return B.plan(k)
    O = {t: [] for t in range(4)}; Q = F.Q[k]
    for (P, N, c, u, Sd), h, cv, f, dd in zip(F.L[k], F.rel[k], F.cv[k], F.faz[k], F.narL[k]):
        if k < K0: continue
        g = nd.gaussian_filter1d(np.where(cv == F.d['melko'], GLM, GLB), 6, mode='wrap'); O[2].append(('ring', B.vnutri(P, N, h, g, f, 1., 1, k)[:-1], W))
        for c_, L_ in B.zub(P, N, h, cv, g, f, 1., 1, k, None, dd): O[TOOL[c_]].append(('l', L_, W))
    if k < K0: O[2] += [('ring', r[:-1], W) for j in range(29) for p in chasti(Q.buffer(-W * (j + .5)), 1.) for r in rings(p)]
    if k == 0: O[2] += [('ring', r[:-1], W) for j in range(9, -1, -1) for q in chasti(Q.buffer(.02 + W * (j + .5), join_style=1)) for r in [np.array(q.exterior.coords)]]
    S = F.opora.get(k)
    if S is not None and not S.is_empty:
        if k == 0: S = S.buffer(5 * W).difference(Q.buffer(10.5 * W)); O[2] += kolca(S, 99)
        else:
            v = F.opora.get(k + 2, Polygon()); top = S.difference(v).buffer(-.3).buffer(.7).intersection(S); O[2] += kolca(S, 1) + linii(S.buffer(-.4), 1, 4.) + (linii(top.buffer(-.4), 0, 1.) if not top.is_empty else [])
    if k in F.pol: O[2] += [x for p in chasti(F.pol[k], .5) for x in linii(p, k % 2, W)]
    if k in F.verh: O[2] += shtrih(F.verh[k].buffer(.5).difference(Point(0, 0).buffer(RH, 24)), 0) if k == F.kp else kolca(F.verh[k], 1) + shtrih(F.verh[k].buffer(-.85 * W), k - F.kp)
    O[2] += [('l', L_, .48) for L_ in F.reb.get(k, ())]
    return {t: vyrez(v, k) for t, v in O.items()}
if __name__ == '__main__':
    G.na_pla(); F = B.F = Arka(3); print('поля без цвета:', F.nezad); G.plan = plan; G.Fig = lambda _: F; G.r.IMYA[0] = F.d['imya']; G.golova.HEAD = G.golova.HEAD.replace('table lamp body', 'star weave lamp'); G.main(0, B.A[1])
