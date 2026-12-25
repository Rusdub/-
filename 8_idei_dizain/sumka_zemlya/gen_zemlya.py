"""Сумка «Земля» из TPU: печатается стоя, крышка закрыта, внутри пусто. Нити по слоям -> G-code.
python3 gen_zemlya.py выход.gcode   Слоты: 1 белый (сухой!), 2 синий, 4 зелёный. Башня справа.
Части: каркас (белая нить от дна до верха), океан — плетение в две цветные нити, берега и канты — белая нить под одной синей,
суша — зелёная в три нити или белая; крышка — отдельный лист от верхнего ребра, между ней и корпусом зазор."""
import sys, os, math, numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from scipy.ndimage import distance_transform_edt as edt
from multiprocessing import get_context
Z_ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [Z_, Z_ + '/../sumka_yurta']
import puti, golova, vremya, forma as f, uzor_z as u, relief as rl
from puti import Out, Tower, change, first_lines, finish, length, rings, roll, parts, matched, infill, thin
from uzor_z import NET, GOL, SVE, ZOK, BER, ZEM, BEL, SHN
BE, SI, ZE = 0, 1, 3                                            # головки: слот 1 белый, 2 синий, 4 зелёный
IM = 'slot 1 white (dry), slot 2 blue, slot 4 green (all TPU)'
BX, BY, BASH = 103.6, 130., (223.5, 118., 19., 24.)
ZAM = 8                                                       # метка замка
HD = {GOL: SI, SVE: SI, BER: SI, ZAM: SI, ZOK: ZE, ZEM: ZE, SHN: ZE, BEL: BE}; NP = {GOL: 2, SVE: 1, BER: 1, ZAM: 1, ZOK: 2, ZEM: 3, SHN: 3, BEL: 2}
WF, WC, WP = .46, .48, .42                                    # ширина: каркас, цвет, подкладка крышки
REC, ZAZ, RAMP, KAN = 2.4, 1.0, 5., 4.4                       # утопление стенки под крышкой, просвет между серединами нитей по краю крышки, длина перехода, кайма
ZPOL = 1.35                                                   # толщина дна
RO = (f.IB[f.NF // 2] + np.arange(f.M)) % f.M                 # порядок точек с середины зада: перёд посередине массива
def proem(z):
    """Полуширина входа под крышкой на высоте z; 0 — стенка ещё сплошная."""
    z -= 8.
    if z < 112.5: return 0.
    if z < 115.: return 62. * math.sqrt((z - 112.5) / 2.5)
    if z < 122.: return 62. + 14. * math.sqrt(1 - ((122. - z) / 7.) ** 2)
    return 76. - 1.2 * (z - 122.)
# замок: ширина, низ, верх кармана, низ язычка, верх накладки
ZK = dict(w=14.6, z0=35., z1=61.8, pol=49.6, yz=10.1, z2=74.6, vyl=6.2)
def zamok_zona(D):
    """Место замка в узоре: ровная стенка в одну синюю нить."""
    ix = np.r_[f.I4, f.IF, f.I1]
    for k in range(f.NL):
        z = f.ZM[k]
        if ZK['z0'] - .3 < z < ZK['z2']:
            hw = zam_w(z); x = np.abs(D['X'][k, ix]); q = ix[x < hw + .25]; D['L'][k, q] = ZAM; D['F'][k, q] = 0.; D['O'][k, q] = .48; a, b = zam_bel(z)      # где белый сердечник входит в стенку, цвета нет
            if b > a: D['L'][k, ix[(x < b + .24) & (x >= a - .24 if a else x < 99)]] = NET
_zn = lambda x: ZK['z0'] + 11.5 * (1 - np.maximum(0, 1 - (np.abs(x) / (ZK['w'] + .1)) ** 2.4) ** (1 / 2.4))                                                                                    # низ кармана круглый
SK_ = 1.35                                                    # синяя рубашка поверх белого сердечника
def zam_bel(z):
    """Белый сердечник замка у стенки: от |x| до |x|."""
    if z < ZK['z0'] + 3.4: return 0., 0.
    if z < ZK['pol'] - .7: return 0., max(0., zam_w(z - 1.9) - SK_)
    if z < ZK['pol'] + .3: return 11.1, ZK['w'] - SK_
    if z < ZK['z1'] - 1.3: return 11.1, ZK['w'] - SK_
    if 65.2 < z < ZK['z2'] - 1.1: return 0., zam_w(z) - SK_
    return 0., 0.
def zam_w(z):
    if z < ZK['z1']: return ZK['w'] * max(0., 1 - max(0., 1 - max(0., z - ZK['z0']) / 11.5) ** 2.4) ** (1 / 2.4)
    return min(ZK['w'], ZK['yz'] + max(0., z - 62.6)) if z < 72 else ZK['w'] - 2.2 * (1 - math.sqrt(max(0., 1 - ((z - 72) / 2.8) ** 2)))
# петли сбоку: низ перекладины у ножек
USH, UY, UL, UZ, UB, UT = (84., 110.), 10., 4.4, 5.9, 5.2, 12.   # высоты, полупросвет, ножка, просвет от стенки, толщина перекладины, высота
def ushi_zona(D):
    """Под петлями бок без выпуклостей; где ножка входит в стенку — цвета нет, белое на белом."""
    for ic in (f.IR, f.IL):
        for k in range(f.NL):
            z = f.ZM[k]
            for z0 in USH:
                if z0 - UZ - UB - 1 < z < z0 + UT + 1.5:
                    y = np.abs(D['C'][k, ic, 1]); q = ic[y < UY + UL + .7]; g = D['L'][k, q]; D['L'][k, q] = np.where(g == SHN, GOL, g); D['F'][k, q] = 0.; D['O'][k, q] = .96
                    if z0 - UZ - UB + 1.2 < z < z0 + UT - 1.4: q = ic[np.abs(y - UY - UL / 2) < .95 + .24]; D['L'][k, q] = NET
def podgot():
    D = rl.soberi(); C, X, Xs = D['C'], D['X'], D['Xs']
    # у ребра рельеф сходит на нет, чтобы обе стороны сошлись без пустоты
    t = np.linspace(-1, 1, f.NF); D['ap'] = np.zeros(f.M)
    for I, tt in ((f.IF, t), (f.IB, t)): D['ap'][I] = f.ZV - 3 * tt ** 2
    for I in (f.I1, f.IR, f.I2, f.I3, f.IL, f.I4): D['ap'][I] = f.ZV - 3.
    h = D['ap'][None] - f.ZM[:, None]; rm = np.clip((h - .4) / 5., 0, 1); mi = np.array([rl.NN.get(a, .5) for a in range(8)])[D['L']]; D['F'] = (D['F'] * rm).astype(np.float32); D['O'] = (D['F'] + mi + np.maximum(0, D['O'] - D['F'] - mi) * rm).astype(np.float32)
    n = f.ZM < .8; D['F'][n] = np.minimum(D['F'][n], .12); D['O'][n] = D['F'][n] + mi[n]
    zamok_zona(D); ushi_zona(D); rl.NN[ZAM] = .48; rl.predely(D)
    for a in ('C', 'N'): D[a] = D[a][:, RO]
    for a in ('L', 'F', 'O', 'KR', 'X'): D[a] = D[a][:, RO]
    D['ap'] = D['ap'][RO]; NL = f.NL; P = D['C']; ds = np.hypot(*np.moveaxis(np.diff(P, axis=1), 2, 0)); S = np.concatenate([np.zeros((NL, 1)), np.cumsum(ds, 1)], 1); D['S'] = S; kr = D['KR']; bv = np.ones_like(kr); op = np.zeros_like(kr)
    pered = np.zeros(f.M, bool); pered[np.isin(RO, np.r_[f.I4, f.IF, f.I1])] = True
    for k in range(NL):
        q = np.nonzero(kr[k])[0]
        if len(q): a, b = q[0], q[-1]; kr[k, a:b + 1] = True; bv[k] = (S[k] < S[k, a] - ZAZ) | (S[k] > S[k, b] + ZAZ)
        if k + 1 < NL and kr[k + 1].any(): q = np.nonzero(D['KR'][k + 1])[0]; bv[k, q[0]:q[-1] + 1] = False
        xo = proem(f.ZM[k]); op[k] = pered & (np.abs(D['X'][k]) < xo) & ~bv[k] if xo > 0 else False
    D['bv'], D['op'] = bv, op; d = edt(bv, sampling=(.3, .238)); ta = np.clip(1 - d / RAMP, 0, 1); ta[~bv] = 1.
    rd = edt(~op, sampling=(.3, .238)); kay = ~bv & (rd < KAN); D['kay'] = kay                       # кайма вокруг входа
    r = np.where(bv, D['F'] * (1 - ta) - REC * ta, -REC + .48 * kay); D['ta'] = ta; D['r0'] = r.copy(); pred1(D, r); D['r'] = r
    LP = np.full_like(D['L'], GOL)
    for k in range(NL):
        q = np.nonzero(~bv[k])[0]
        if len(q): ab, _, _, _ = u.pletenie(D['X'][k, q], np.full(len(q), f.ZM[k]), *u.FAZ['f']); LP[k, q] = u.cvet_kletok(ab, 0, 0, 'p')
    LP[kay] = BER; D['LP'] = LP; D['L'] = chisto(D['L'], S); D['LP'] = chisto(LP, S); return D
def pred1(D, A, a=.27):
    from scipy.ndimage import minimum_filter1d as mn, maximum_filter1d as mx
    C, N = D['C'], D['N']
    for k in range(1, f.NL):
        d = ((C[k] - C[k - 1]) * N[k]).sum(1); p = A[k - 1]; A[k] = np.clip(A[k], mn(p, 5, mode='wrap') - a - np.maximum(d, -.29), mx(p, 5, mode='wrap') + a - np.minimum(d, .0))
def chisto(L, S, mi=1.25):
    """Крошки цвета короче 1,25 мм отдать соседу."""
    for k in range(len(L)):
        for _ in range(80):
            j = np.nonzero(np.diff(L[k]) != 0)[0] + 1; a = np.r_[0, j]; b = np.r_[j, L.shape[1]]; dl = S[k][np.minimum(b, L.shape[1] - 1)] - S[k][a]; q = [i for i in np.nonzero(dl < mi)[0] if 0 < i < len(a) - 1 and L[k, a[i]] != NET]
            if not q: break
            i = min(q, key=lambda i: dl[i]); L[k, a[i]:b[i]] = L[k, a[i] - 1] if dl[i - 1] > dl[i + 1] else L[k, min(b[i], L.shape[1] - 1)]
    return L
D = None
def otr(m):
    """Куски подряд идущих точек: [(первая, последняя)]"""
    e = np.diff(np.r_[False, m, False].astype(int)); return list(zip(np.nonzero(e == 1)[0], np.nonzero(e == -1)[0] - 1))
def pr(P, tol=.018): return np.array(LineString(P).simplify(tol).coords)
def solid(p, w=WF):
    """Сплошной кусок: кольца там, где помещаются хотя бы две нити, узкие места — одной нитью нужной ширины."""
    r = []
    for q in parts(p):
        if q.area < .12: continue
        W = [g for g in parts(q.buffer(-w * .93).buffer(w * .93)) if g.area > 1.5 * w]; r += [('ring', P, w) for g in W for P, _ in rings(g, w / 2)]
        for g in W: v = g.buffer(-w); r += solid(v, w) if v.area > .12 else []
        for t in parts(q.difference(unary_union(W).buffer(.04)) if W else q):
            if t.area > .12: L = thin(t, w); r += [('line', P, matched(t, L, w, .6, 1.7)) for P in L]
    return r
class Sloy:
    def __init__(s, k): s.k = k; s.z = f.ZM[k]; s.C, s.N, s.S, s.X = D['C'][k], D['N'][k], D['S'][k], D['X'][k]; s.o = {}
    def add(s, t, q): s.o.setdefault(t, []).extend(q) if q else None
    def p(s, a, i0=0, i1=None): i1 = f.M - 1 if i1 is None else i1; a = np.broadcast_to(a, (f.M,)); return s.C[i0:i1 + 1] + s.N[i0:i1 + 1] * a[i0:i1 + 1, None]
    def lin(s, a, i0, i1, w, mi=.9):
        P = s.p(a, i0, i1); return [('line', pr(P), w)] if len(P) > 1 and length(P) > mi else []
    def polosa(s, a, b, i0, i1):
        """Кусок стенки между отступами a и b."""
        P = np.vstack([s.p(a, i0, i1), s.p(b, i0, i1)[::-1]]); return Polygon(P).buffer(0) if len(P) > 4 else Polygon()
    def krug(s, a): P = s.p(a); return Polygon(P).buffer(0)
def cveta(s, L, F, O, m):
    """Цвет полосы m одной нитью без разрывов: где нитей две — вперёд вплотную к каркасу, назад по рельефу; где три — змейкой. Концы прижаты к каркасу и свариваются с ним."""
    H = np.array([HD.get(a, -1) for a in range(9)]); n = np.array([NP.get(a, 0) for a in range(9)]); h = np.where(m, H[L], -1); nn = n[L]; C, N = s.C, s.N; pt = lambda a, i: C[i] + N[i] * a[i][:, None]
    for t in (SI, ZE, BE):
        w = WC if t == SI else WF; vn = np.minimum(F + .47, O - .92 * w)
        for a, b in otr(h == t):
            c = np.r_[a, np.nonzero(np.diff(nn[a:b + 1]))[0] + a + 1, b + 1]; pt_ = [(p, q - 1, nn[p]) for p, q in zip(c[:-1], c[1:])]; put = []; ot = lambda i: C[i:i + 1] + N[i:i + 1] * min(O[i], F[i] + .5 + (.46 if nn[i] == 2 else 0.)); vse = []
            for p, q, k in pt_:
                i = np.arange(p, q + 1); dl = s.S[q] - s.S[p]
                if k > 1 and dl < 1.6: put += [pt(vn if k == 2 else np.minimum(F + .46, O - .86), i), pt(O, i[::-1])] + ([pt((np.minimum(F + .46, O - .86) + O) / 2, i)] if k == 3 else [])
                elif k == 1: put += ([ot(p)] if not put and O[p] - F[p] > 1. and k == 1 else []) + [pt(O, i)]
                elif k == 2: vse.append(put + [pt(vn, i), pt(O, i[::-1]), ot(p)]); put = []
                else: v3 = np.minimum(F + .46, O - .86); put += [pt(v3, i), pt((v3 + O) / 2, i[::-1]), pt(O, i)]
            if put: k = pt_[-1][1]; vse.append(put + ([ot(k)] if O[k] - F[k] > 1. and nn[k] == 1 else []))
            for q in vse:
                P = np.vstack(q); P = P[np.r_[True, np.hypot(*np.diff(P, axis=0).T) > 1e-3]]
                if len(P) > 1 and length(P) > .8: s.add(t, [('line', pr(P), w)])
def zamok(s):
    """Карман на корпусе, язычок и накладка на крышке: снаружи синий, внутри белый сердечник — одно целое со стенкой."""
    z = s.z
    if not ZK['z0'] < z < ZK['z2']: return
    i = np.nonzero(np.abs(s.X) < 16.)[0]; i = i[np.isin(RO[i], np.r_[f.I4, f.IF, f.I1])]; xs, P, N = s.X[i], s.C[i], s.N[i]; kp = lambda q: np.c_[[np.interp(q[:, 0], xs, P[:, j]) + np.interp(q[:, 0], xs, N[:, j]) * q[:, 1] for j in (0, 1)]].T
    tr = lambda g: shapely.transform(shapely.segmentize(g, 1.), kp).buffer(0)
    def mm(G, K=None, w=.47):
        K = Polygon() if K is None else unary_union([q for q in parts(K.buffer(-.21).buffer(.21)) if q.area > .5])
        if not K.is_empty: [s.add(BE, solid(q)) for q in parts(tr(K))]; G = G.difference(K.union(K.buffer(.02))).buffer(-.05).buffer(.05)
        [s.add(SI, solid(p, w)) for p in parts(tr(G)) if p.area > .3]
    hw, V, kar, b0 = zam_w(z), ZK['vyl'], 10.6, .73; a_, b_ = zam_bel(z); x = np.linspace(-hw, hw, 241)
    if z < ZK['z1']:
        v = np.minimum(V, b0 + .3 + np.maximum(0, z - _zn(x)) * .95) - max(0., z - (ZK['z1'] - .75)) * .9; r = 1.2; v = np.minimum(v, V - r + np.sqrt(np.maximum(0, r * r - np.maximum(0, np.abs(x) - ZK['w'] + r) ** 2)))
        zc = 51.; ru = 8.6; du = np.abs(np.where(z > zc, np.abs(np.abs(x) - ru), np.abs(np.hypot(x, z - zc) - ru))); gl = np.clip(.85 - du * 1.1, 0, None) * (v > V - .05)                    # канавка подковой, как на картинке
        pod = lambda t, n: Polygon(np.r_[np.c_[x, np.maximum(t, n)], [[hw, n], [-hw, n]]]).buffer(0); G = pod(v - gl, b0); K = None
        if z > ZK['pol']: G = G.difference(box(-kar, b0 - .5, kar, 3.83))
        if b_ > a_: K = pod(v - gl - SK_, .22).intersection(box(-b_, 0, b_, 9)); K = K.difference(box(-a_, -1, a_, 4.31)) if a_ else K; G = G.union(K)
        mm(G, K)
    if z > ZK['pol'] + .3 and z < 63.4:                         # язычок: клином вниз, пола кармана касается одной короткой ниткой
        e = z - ZK['pol'] - .3; w = min(ZK['yz'], 2.6 + e * .98); t = min(1.1, .25 + e * .9); mm(box(-w, 2.28 - t, w, 2.28 + t))
        if e < .7: [s.add(SI, [('line', kp(np.array([[g * (w - .1), 2.28], [g * 10.8, 2.28]])), .4)]) for g in (-1, 1)]     # две нитки держат кончик, пока печатается
    if z >= 63.4:
        e = z - 63.4; v = min(V, 3.38 + e * .95); y = max(.25, 1.18 - e * .95); r = 1.3; K = None
        if z > 72: v = min(v, V - 3.2 * (1 - math.sqrt(max(0., 1 - ((z - 72) / 2.8) ** 2))))
        G = unary_union([box(-hw, y, hw, v - r), box(-hw + r, y, hw - r, v), Point(-hw + r, v - r).buffer(r), Point(hw - r, v - r).buffer(r)])
        if b_ > 0: K = box(-b_, .22, b_, v - SK_); K = K.difference(box(-ZK['yz'], 1.18, ZK['yz'], 3.38)) if z < 68 else K; G = G.union(K)      # корень язычка заходит в сердечник
        mm(G, K)
def ushi(s):
    """Петли для ремешков: белый сердечник — одно целое со стенкой, снаружи три синие нити."""
    z = s.z
    for I, sg in ((f.IR, 1), (f.IL, -1)):
        i = np.nonzero(np.isin(RO, I))[0]; P, N = s.C[i], s.N[i]; y = P[:, 1]; j = np.argsort(y); kp = lambda q: np.c_[[np.interp(q[:, 0], y[j], P[j, c]) + np.interp(q[:, 0], y[j], N[j, c]) * q[:, 1] for c in (0, 1)]].T
        for z0 in USH:
            e = z - z0; vy = UZ + UB
            if not -vy + 1.2 < e < UT: continue
            v = min(vy, 1.2 + e + vy - 1.2 + 0.) if e < 0 else vy; fa = max(0., e - (UT - 1.2)) * .8; T = 1.22
            if e < 0: G = unary_union([box(g * (UY + UL / 2) - UL / 2, T, g * (UY + UL / 2) + UL / 2, v) for g in (-1, 1)])
            else:
                ya = max(3., UY - e) if e < 7. else 0.; G = unary_union([box(g * (UY + UL / 2) - UL / 2, T, g * (UY + UL / 2) + UL / 2, vy) for g in (-1, 1)] + ([box(-UY - .1, UZ, UY + .1, vy)] if not ya else [box(-UY - .1, UZ, -ya, vy), box(ya, UZ, UY + .1, vy)]))
            G = G.buffer(-1.4).buffer(1.4) if G.buffer(-1.4).area > 2 else G; G = G.union(unary_union([box(g * (UY + UL / 2) - UL / 2, T, g * (UY + UL / 2) + UL / 2, min(v, 3.)) for g in (-1, 1)])).buffer(.8).buffer(-.8); G = G.buffer(-fa) if fa else G
            K = Polygon()
            if -vy + 1.2 + 1.6 < e < UT - 1.3:
                K = G.buffer(-1.25); K = K if e < 0 or e > 8.1 else K.difference(box(-UY + .9, 0, UY - .9, 20)); K = K.union(unary_union([box(g * (UY + UL / 2) - .95, .22, g * (UY + UL / 2) + .95, min(v - 1.25, 3.2)) for g in (-1, 1)])) if v > 2.6 else K
                K = unary_union([q for q in parts(K.buffer(-.3).buffer(.3)) if q.area > .8])
            tr = lambda g: shapely.transform(shapely.segmentize(g, 1.), kp).buffer(0)
            if not K.is_empty: [s.add(BE, solid(q)) for q in parts(tr(K))]
            if K.is_empty: [s.add(SI, solid(q, .44)) for q in parts(tr(G))]
            else:
                KK = K.buffer(.2)
                for g in (.21, .63, 1.05):
                    for q in parts(G.buffer(-g)):
                        l = q.exterior.difference(KK)
                        l = shapely.line_merge(l) if l.geom_type == 'MultiLineString' else l
                        for e_ in getattr(l, 'geoms', [l]):
                            if e_.geom_type != 'LineString' or e_.length < 1.: continue
                            P_ = kp(np.array(shapely.segmentize(e_, 1.).coords)); s.add(SI, [('ring', pr(P_)[:-1], .43)] if e_.is_closed else [('line', pr(P_), .43)])
                rest = G.buffer(-1.26).difference(K.buffer(.03)).buffer(-.12).buffer(.12); [s.add(SI, solid(q, .44)) for q in parts(tr(rest)) if q.area > .5]
        if 69 < z < 125.5:                                    # за петлями стенка изнутри толще на две белые нити
            a = min(.92, (z - 69) * .9, (125.5 - z) * .9); m = i[np.abs(y) < min(16.5, np.abs(y).max() - .3)]
            if a > .32: n = max(1, int(round(a / .46))); [s.add(BE, s.lin(D['r'][s.k] - .46 * (c + .5) * (a / n / .46) - .23, m[0], m[-1], a / n)) for c in range(n)]
def ploskoe(poly, ang, w=.5):
    r = [('ring', P, w) for g in (w / 2, 1.5 * w) for P, _ in rings(poly, g)]
    for p in parts(poly.buffer(-2 * w + .14)):
        if p.area > 1.: L = infill(p, w, ang); r += [('line', P, matched(p, L, w, .85, 1.2)) for P in L]
    return r
def verh(k): return f.ZM[k] > f.ZV - 4.
def plan(k):
    s = Sloy(k); z = s.z; L, F, O, bv, op, kr, r, ta, LP = (D[a][k] for a in ('L', 'F', 'O', 'bv', 'op', 'KR', 'r', 'ta', 'LP')); M = f.M
    if verh(k): return plan_verh(s)
    bu = ~bv & ~op; tel = bv | bu                             # стенка корпуса есть
    # белый каркас корпуса
    if tel.all(): s.add(BE, [('ring', np.array(Polygon(s.p(r)).exterior.simplify(.018).coords)[:-1], WF)])
    else: a, b = np.nonzero(~tel)[0][[0, -1]]; ix = np.r_[np.arange(b + 1, M), np.arange(0, a)]; s.add(BE, [('line', pr(s.C[ix] + s.N[ix] * r[ix, None]), WF)])
    # наклонный низ боков: чем положе, тем толще изнутри
    nk = 3 if z < ZPOL + .8 else 2 if z < ZPOL + 1.6 else 1       # сколько колец изнутри уже лежит
    if k and ZPOL <= z < 24:
        d = ((D['C'][k] - D['C'][k - 1]) * s.N).sum(1) / f.HS[k]; e = 1.5 * (np.sqrt(1 + d * d) - 1)
        for c in range(nk, 5):
            for a, b in otr(np.roll(e, M // 4) > .46 * (c - .5)):
                ix = (np.arange(a, b + 1) - M // 4) % M; s.add(BE, [('line', pr(s.C[ix] + s.N[ix] * (r[ix] - .46 * c)[:, None]), WF)] if len(ix) > 20 else [])
    if z < ZPOL:
        [s.add(BE, ploskoe(p, (45, -45)[k % 2])) for p in parts(s.krug(r - .21))]
    elif z < ZPOL + 1.6: s.add(BE, [('ring', P, WF) for c in range(1, nk) for P, _ in rings(s.krug(r), .46 * c)])
    # клин под краем крышки: сплошной белый между каркасом и узором
    for a, b in otr(bv & (r < F - .34)): [s.add(BE, solid(p)) for p in parts(s.polosa(r + .22, F + .22, a, b)) if p.area > .4]
    cveta(s, L, F, O, bv)
    if bu.any(): cveta(s, LP, r, np.where(LP == BER, r + .48, r + .96), bu)
    if kr.any():
        a, b = np.nonzero(kr)[0][[0, -1]]; dk = np.minimum(s.S - s.S[a], s.S[b] - s.S); niz = ~D['KR'][k - 1]; n2 = ~D['KR'][k - 2]      # первый слой края — одна синяя нить, потом каркас, потом подкладка
        for i0, i1 in otr(kr & niz): fn = np.clip(D['F'][min(k + 1, f.NL - 1)], .05, 1.6); P = [s.p(fn, i0, i1), s.p(fn + .47, i0, i1)[::-1]]; s.add(SI, [('line', pr(np.vstack(P)), .46)] if s.S[i1] - s.S[i0] > .5 else [])
        q = kr & ~niz
        if q.any(): i0, i1 = np.nonzero(q)[0][[0, -1]]; s.add(BE, s.lin(F, i0, i1, WF)); cveta(s, L, F, O, q)
        q = kr & ~niz & ~n2
        if q.any(): i0, i1 = np.nonzero(q)[0][[0, -1]]; s.add(SI, s.lin(np.full(M, -.44), i0, i1, WP))
        if k % (12 if z < 121 else 7) == 0 and z > 66:            # тонкие перемычки: держат лист, пока печатается; рвутся при первом открытии
            xt = min(proem(z) + 3.5, float(D['Xs'][k]) - 3.5)
            for x in ((-xt, xt) if z > 121 else (-60, -25, 25, 60) if k % 24 else (-74, -42, 42, 74)):
                j = np.nonzero(kr & bu & (np.abs(s.X - x) < .3) & (np.arange(M) > M // 4) & (np.arange(M) < 3 * M // 4))[0]
                if len(j) and dk[j[0]] > 3: j = j[0]; s.add(SI, [('line', np.array([s.C[j] + s.N[j] * -.5, s.C[j] + s.N[j] * -1.4]), .32)])
    if z > 118.6:
        t2 = .46 * min(1., (z - 118.) * .4); q = ~kr & bv; j = np.nonzero(~q)[0]; ix = np.r_[np.arange(j[-1] + 1, M), np.arange(0, j[0])]; s.add(BE, [('line', pr(s.C[ix] + s.N[ix] * (r[ix] - .23 - t2 / 2)[:, None]), max(.3, t2))])
    zamok(s); ushi(s); return s.o
def shir_r(e): return 4.2 * (1 - np.clip(e / 1.8, 0, 1) ** 1.35)      # полширины ребра на высоте e над аркой
HR, HB = 1.62, .75                                            # высота ребра, из неё белым внутри
def plan_verh(s):
    """У ребра: белые стенки, вход и просвет под крышкой; сверху сплошное ребро — белое внутри, цвет карты снаружи."""
    k, z = s.k, s.z; L, F, O, kr = (D[a][k] for a in ('L', 'F', 'O', 'KR')); M = f.M; ap = D['ap']; e = z - ap; m = e < 0.; rebro(s, L, e)
    if m.sum() < 40: return s.o
    kryt = np.nonzero(kr)[0]; a, b = kryt[0], kryt[-1]; Fr = np.where(kr | (D['ta'][k] > 0), F, D['r'][k]); W0 = Polygon(s.p(Fr + .22)).buffer(0); t2 = .46 * min(1., max(0., (z - 118.) * .4)); zad = -.24 - t2
    hol = unary_union([s.polosa(np.full(M, -.2) if kr[i0] else F - t2 - .2, F - .24, i0, i1) for i0, i1 in otr(kr & (F > .62))]) if (kr & (F > .62)).any() else Polygon(); yi = np.where(kr, -.66, zad + Fr); K = Polygon(s.p(yi)).buffer(0); vh = K.buffer(-1.15).buffer(1.15); xo = proem(z); vhod = vh.intersection(box(-xo, -50, xo, 50)); fl = Polygon(s.p(np.where(kr, -2.63, zad + Fr))).buffer(0); vb = unary_union([q for q in parts(fl.buffer(-1.15).buffer(1.15))]).difference(box(-xo + .01, -50, xo - .01, 50))
    g = np.nonzero(kr & (e < -.7))[0]; shch = (s.polosa(np.full(M, -.66), np.full(M, -1.2), g[0], g[-1]) if len(g) > 8 else Polygon()).difference(box(-xo, -50, xo, 50))                                # просвет между крышкой и бортиком входа
    kon = float((z - ap[a])) < -.7; bok = unary_union([s.polosa(np.full(M, 4.), np.full(M, -1.2), *sorted((i0, i1))) for i0, i1 in ((max(0, int(np.searchsorted(s.S, s.S[a] - .75))), a - 1), (b + 1, min(M - 1, int(np.searchsorted(s.S, s.S[b] + .75)))))]) if kon else Polygon()
    xm = np.abs(s.C[m, 0]).max() + .05 + (.8 if kon else 0.); W = W0.difference(unary_union([vhod, vb, shch, bok, hol]).buffer(0)).intersection(box(-xm, -50, xm, 50)); [s.add(BE, solid(p)) for p in parts(W.buffer(-.1).buffer(.1)) if p.area > .4]
    nb = (s.S >= s.S[a] - .75) & (s.S < s.S[a]) | (s.S > s.S[b]) & (s.S <= s.S[b] + .75) if kon else np.zeros(M, bool); cveta(s, L, F, O, m & ~nb); return s.o
def krohi(c, x, mi=1.6):
    """Крошки цвета короче mi отдать соседу."""
    c = c.copy()
    while True:
        j = np.r_[0, np.nonzero(np.diff(c))[0] + 1, len(c)]; d = x[np.minimum(j[1:], len(c) - 1)] - x[j[:-1]]; u_ = int(d.argmin())
        if len(j) < 3 or d[u_] > mi: return c
        c[j[u_]:j[u_ + 1]] = c[j[u_] - 1] if u_ else c[j[1]]
def rebro(s, L, e):
    """Ребро: первые слои — короткие мостики поперёк, дальше сплошь; цвет спереди и сзади свой."""
    CC = []; n = 14; q = np.linspace(0, 1, n + 1)[1:]
    for I in (f.IF, f.IB):
        i = np.nonzero(np.isin(RO, I))[0]; i = i[np.argsort(s.C[i, 0])]; x, ee, c = s.C[i, 0], e[i], np.array([HD.get(a, SI) for a in L[i]]); hw = shir_r(ee); r = max(2., 78.6 - x[-1]); kr = hw[-1] * np.sqrt(np.clip(1 - q ** 2, 0, 1)); xx = np.r_[x[0] - r * q[::-1], x, x[-1] + r * q]; CC.append(krohi(np.r_[np.full(n, SI), c, np.full(n, SI)], xx))
    x, hw, ee = xx, np.r_[kr[::-1], hw, kr], np.r_[np.full(n, ee[0]), ee, np.full(n, ee[-1])]; cf, cb = CC; yad = (ee < HB) & (hw > 1.3)
    for a, b in otr((ee >= 0) & (ee < HR) & (hw > .12)):
        T = cf[a:b + 1] * 100 + cb[a:b + 1] * 10 + yad[a:b + 1]; j = np.r_[0, np.nonzero(np.diff(T))[0] + 1, len(T)]
        for c0, c1 in zip(j[:-1], j[1:]):
            q_ = np.arange(a + c0, min(b, a + c1) + 1); t = int(T[c0])
            if len(q_) < 3: continue
            G = lambda u, v: Polygon(np.vstack([np.c_[x[q_], u * hw[q_]], np.c_[x[q_], v * hw[q_]][::-1]])).buffer(0)
            if t % 10: [s.add(tt, [('line', pr(np.r_[np.c_[x[q_], sg * (hw[q_] - .24)], np.c_[x[q_], sg * (hw[q_] - .72)][::-1]]), .48)]) for tt, sg in ((t // 100, -1), (t // 10 % 10, 1))]
            elif t // 100 == t // 10 % 10: s.add(t // 100, solid(G(-1, 1), .47))
            else: s.add(t // 100, solid(G(-1, 0), .47)); s.add(t // 10 % 10, solid(G(0, 1), .47))
    for a, b in otr((ee >= 0) & yad):
        if b - a < 3: continue
        P = Polygon(np.vstack([np.c_[x[a:b + 1], .95 - hw[a:b + 1]], np.c_[x[a:b + 1], hw[a:b + 1] - .95][::-1]])).buffer(0)
        for p in parts(P):
            if ee[a:b + 1].min() < .3 and p.area > 3: Q = infill(p, .46, 90); s.add(BE, [('line', q, matched(p, Q, .46, .9, 1.15)) for q in Q])
            elif p.area > .4: s.add(BE, solid(p))
def De_(k): return float(D['De'][k])
def bed(P): return np.asarray(P) + [BX, BY]
class Bash(Tower):
    """Башня до верха сумки: низ широкий, сужается кверху — мягкая не качается."""
    def shire(s, z):
        if not hasattr(s, 'b0'): s.b0 = (s.x, s.y, s.a, s.b)
        e = 9. * max(0., 1 - z / 130.); x, y, a, b = s.b0; s.x, s.y, s.a, s.b = x - e, y - e, a + 2 * e, b + 2 * e
    def part(s, o, i, n):
        s.shire(o.zl); P = np.array(s.ring(.3)); P[-1] = P[-1] + [0, .35]; L = LineString(P); a, b = L.length * i / n, L.length * (i + 1) / n; t = [a] + [q for q in np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))] if a + .05 < q < b - .05] + [b]
        o.ext([L.interpolate(q).coords[0] for q in t], .6, 40, wipe=12, hop=True)
def init(d): global D; D = d
def raschet():
    global D; D = podgot()
    with get_context('fork').Pool(4) as p: PL = p.map(plan, range(f.NL), chunksize=4)
    while not PL[-1]: PL.pop()
    return PL
def main(fn):
    PL = raschet(); puti.TEMP = 235; golova.HEAD = golova.HEAD.replace('woven yurt bag', 'woven bag Earth')
    o = Out(BE); tw = Bash(*BASH); need = [set(q) for q in PL]; last = max(k for k in range(1, len(PL)) if len(need[k]) > 1); o.layer(f.ZB[0], f.HS[0]); o.blow(0); first_lines(o, [SI, ZE, BE], 190., 15.2); tw.shire(0.); tw.pad(o); vh = np.array([BX + 88., BY - 8.])      # первая нить после башни — на ближнем боку, не на лице
    for k, L in enumerate(PL):
        if k: o.layer(f.ZB[k], f.HS[k])
        z = f.ZB[k]; o.blow(0 if k < 3 else 90 if z < 16 else 70 if z < 138 else 100); od = ([o.T] if o.T in need[k] else []) + sorted(t for t in need[k] if t != o.T); n = sum(a != b for a, b in zip([o.T] + od, od)); tl = sum(length(q[1]) * q[2] * f.HS[k] / puti.QMAX for t in od for q in L[t]) + n * 10; o.slow = .72 if k == 0 else 1. if tl > 16 else max(.3, tl / 16); i = 0
        if n == 0 and 0 < k <= last: tw.part(o, 0, 1)
        for t in od:
            v0 = t != o.T
            if v0: change(o, tw, t, i, n); i += 1
            Q = [(a, bed(P), w) for a, P, w in L[t]]; ends = [q[1] if q[0] == 'ring' else q[1][[0, -1]] for q in Q]; c = np.array([o.x, o.y]) if not v0 else vh; live = list(range(len(Q)))
            while live:
                j = min(live, key=lambda j: ((ends[j] - c) ** 2).sum(1).min()); live.remove(j); a, P, w = Q[j]
                if a == 'ring': i0 = int(((P - c) ** 2).sum(1).argmin()); R = np.vstack([roll(P, i0), P[i0:i0 + 1]]); e = np.hypot(*(R[-1] - R[-2])); R[-1] += (R[-2] - R[-1]) * min(.8, .2 / max(e, .01)); o.ext(R, w, 32, wipe=min(4., length(R) / 3))
                else:
                    if ((P[-1] - c) ** 2).sum() < ((P[0] - c) ** 2).sum(): P = P[::-1]
                    o.ext(P, w, 32, wipe=min(3., length(P) / 3) if length(P) > 2 else 0)
                c = np.array([o.x, o.y])
    o.retract(); finish(o, fn, IM, int(o.t)); T, tc = vremya.est(fn); q = sum(T.values()) + 9. * tc + 60; g = finish(o, fn, IM, int(q))
    print('слоёв %d, верх %.1f мм, смен %d, время %d ч %02d мин, г (белый, синий, –, зелёный): %s, вместе %.0f, МБ %.1f' % (len(PL), f.ZB[len(PL) - 1], len(o.chg), q // 3600, q % 3600 // 60, ', '.join('%.0f' % x for x in g), sum(g), os.path.getsize(fn) / 1e6), {a: round(b / 60) for a, b in T.items()})
if __name__ == '__main__': main(sys.argv[1])
