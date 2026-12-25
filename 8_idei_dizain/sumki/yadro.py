"""Общее ядро сумок из TPU: плетёная стенка в две нити от дна до верха, узор выпуклыми цветными петлями, отверстия и край с толстым шнуром.
Модель — отдельный файл (sumka9.py …): форма, проём, отверстия, узор. SUMKA=sumka9 python3 yadro.py выход.gcode"""
import sys, os, math, functools, importlib, numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from multiprocessing import get_context
from scipy.spatial import cKDTree
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.abspath(__file__)) + '/../sumka_yurta', os.path.dirname(os.path.abspath(__file__)) + '/../klatch']
import gen_yurta as g, uzor as uz, puti, golova, vremya, uzor_k as uk
from gen_yurta import U, M, HL, KB, KISS, ss, bed, zamk, ploskoe, parts, scepki, vglub, aline, pr
from puti import Out, Tower, change, first_lines, finish, roll, length, rings, thin, matched
MD = importlib.import_module(os.environ['SUMKA']); HD = MD.HD                 # HD: головка стенки, потом головки цветов узора 1, 2, 3
CH, KR = HD[0], 2; COL = (1, 2, 3); IM = MD.IM; NR, RB = 7, getattr(MD, 'RB', 2.5)     # за сколько слоёв вырастает выпуклость узора, во сколько раз она больше клетки
W, WC = .42, .46                                              # ширина цветной нити и нити стенки
ZF, RC = .9, 1.6; CC = RC + .2; SH = MD.SH; H = MD.H; Z1 = getattr(MD, 'Z1', 1e3); ZM = getattr(MD, 'ZM', 1e3); ZL = H - RC if SH else 1e3; XL = getattr(MD, 'XL', 0)
g.ARK = tuple(q[:3] for q in MD.ARK); g.N = N = MD.N; g.BX, g.BY = MD.BX, MD.BY; uz.DW, uz.DH = MD.DW, MD.DH; NZ = MD.NZ; H1, H2 = 2.7, 2.4
NX, NY, NH, NP = getattr(MD, 'NIZF', (8., 3.5, 22., 2.))          # скругление низа: на сколько уже, глубина, высота, степень
if SH:
    PW = getattr(MD, 'PW', 2.1); YB = MD.YB; _t = np.linspace(0, math.pi, 1201); DUGA = LineString(np.c_[XL * np.sign(np.cos(_t)) * np.abs(np.cos(_t)) ** (2 / PW), Z1 + (ZL - Z1) * np.sin(_t) ** (2 / PW)])          # щель, вид спереди
    def xl(z): return XL - NX * max(0., 1 - z / NH) ** NP if z <= Z1 else XL * max(0., 1 - min(1., (z - Z1) / (ZL - Z1)) ** PW) ** (1 / PW)
    def dkr(x, z): return shapely.distance(DUGA, shapely.points(np.asarray(x, float), np.full(len(x), float(z))))
    def forma(z): t = min(1., max(0., (z - Z1) / (ZL - Z1))); return xl(z), YB - NY * max(0., 1 - z / NH) ** NP - (YB - CC - .3) * (MD.GLUB(t) if hasattr(MD, 'GLUB') else .7 * t + .3 * t * t), 2.5 - .5 * min(1., 1.5 * t)
def osn(z):
    """Точки контура на высоте z, от середины переда против часовой."""
    if not SH: return MD.pts(z)
    a, b, n = forma(z); t = np.linspace(0, 2 * math.pi, 7201) - math.pi / 2; c, s = np.cos(t), np.sin(t); return np.c_[a * np.sign(c) * np.abs(c) ** (2 / n), np.where(s >= 0, 1, -1) * (CC + (b - CC) * np.abs(s) ** (2 / n))]
@functools.lru_cache(8)
def krug0(z):
    """Середина стенки без выпуклостей, точки через равную длину; u=0 — середина кармана, 0,25 и 0,75 — торцы."""
    P = osn(z)
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; q = np.linspace(0, L[-1], M + 1)[:-1]; C = np.c_[np.interp(q, L, P[:, 0]), np.interp(q, L, P[:, 1])]; d = np.roll(C, -6, 0) - np.roll(C, 6, 0); d /= np.hypot(*d.T)[:, None] + 1e-12; return C, np.c_[d[:, 1], -d[:, 0]], L[-1]
def _dyrka(r, w=0., h=0.):
    """Отверстие каплей: снизу круг, сверху 45° — печатается без опоры. w, h — удлинение вбок и вверх."""
    return unary_union([Point(x, y).buffer(r, 24) for x in (-w, w) for y in (0, h)] + [Polygon([(-w - r * .707, h + r * .707), (w + r * .707, h + r * .707), (0, h + r * .707 + w + r * .707)])]).convex_hull
def _dyr():
    r = []
    for q in MD.DYR:                                            # (x, перёд −1 / зад +1 / торец 0, высота, радиус[, w, h])
        x, sg, z = q[:3]
        if hasattr(q[3], 'bounds'): P0 = krug0(z)[2]; Ck = krug0(z)[0]; e = np.where(np.sign(Ck[:, 1]) == sg, np.abs(Ck[:, 0] - x), 1e3); r.append((U[int(np.argmin(e))], z, q[3])); continue
        if sg == 'u': r.append((x, z, _dyrka(*q[3:]))); continue
        C, _, P = krug0(z); e = np.where(np.sign(C[:, 1]) == sg, np.abs(C[:, 0] - x), 1e3) if sg else np.hypot(C[:, 0] - math.copysign(1e4, x) , 0) + np.abs(C[:, 1]) * .01; r.append((U[int(np.argmin(e))], z, _dyrka(*q[3:])))
    return r
@functools.lru_cache(16)
def otkr(z):
    """До края проёма или отверстия, мм: больше 0 — стенка есть, меньше — пусто."""
    C, _, P = krug0(z); D = np.full(M, 99.) if SH else np.minimum(99., MD.d(C, z))
    for u0, z0, p in DYR:
        if z0 + p.bounds[1] - 14 < z < z0 + p.bounds[3] + 14:
            s = (U - u0 + .5) % 1 - .5; i = np.nonzero(np.abs(s) * P < 30)[0]; q = shapely.points(s[i] * P, np.full(len(i), z - z0)); e = shapely.distance(q, p.exterior); D[i] = np.minimum(D[i], np.where(shapely.contains(p, q), -e, e))
    return D
DYR = _dyr()
def ryadom(z, C=None): return _ryad(z)
@functools.lru_cache(16)
def _ryad(z):
    """Расстояние до любого края, вместе со щелью: у края стенка ровная."""
    C = krug0(z)[0]; D = otkr(z); return np.minimum(D, dkr(C[:, 0], z)) if SH and z > Z1 - 12 else D
USH = getattr(MD, 'USH', 0)                                    # высота ушек на торцах, 0 — нет
NIZ = getattr(MD, 'NIZ', 0.)                                    # до этой высоты стенка как у сумки-юрты: цветная ткань, узор чёрными петлями сверху
VITR = getattr(MD, 'VITR', None)                                # (низ, верх, метка): ткань этого цвета по всему кругу, чёрные петли сверху везде, кроме узора
if NIZ or VITR:
    import importlib.util as _iu; _sp = _iu.spec_from_file_location('gy', g.__file__); gy = _iu.module_from_spec(_sp); _sp.loader.exec_module(gy); gy.C4 = True; [setattr(gy, q, w) for q, w in getattr(MD, 'GY', {}).items()]; gy.N = MD.N; gy.NZ = MD.NZ; gy.BX, gy.BY = MD.BX, MD.BY; uz.RAP = getattr(MD, 'RAPN', uz.RAP)
KA, KN, KZ = getattr(MD, 'KA', 1.05), MD.KN, getattr(MD, 'KZ', 7.)                                       # косое плетение стенки: выпуклость клетки, клеток по кругу, полвысоты
def korz(z, C, P):
    f = lambda x: np.tanh(1.4 * x) / math.tanh(1.4); w = min(1., max(0., (z - ZF - .3) / 2.5)); y = np.abs(C[:, 1])
    for a, b, *_ in getattr(MD, 'KARK', g.ARK): w *= min(1., max(0., a - z, z - b) / 2.5)
    e = 1.
    if USH: e = np.where(np.abs(C[:, 0]) > .8 * xl(z), np.clip((y - 7.5) / 5, 0, 1), 1.); e = 1 - (1 - e) * min(1., max(0., (z - USH + 63) / 10))
    e = np.minimum(e, np.clip((ryadom(z, C) - 4.5) / 6, 0, 1))
    v = 2 * math.pi * KN * U; q = math.pi * z / KZ; r = KA * w * e * f(np.sin(v + q)) * f(np.sin(v - q)); return r if not hasattr(MD, 'relief') else MD.relief(z, C, r)
def krug(z): C, n, P = krug0(z); return C + n * korz(z, C, P)[:, None], n, P
g.krug = krug
if NIZ or VITR: gy.krug = krug
def linza(z, q, P, A, vit=True):
    """Насколько нить отходит от середины: 0 в сцепке, A между ними. Сцепка у самой границы узора слабее — граница едет по слоям, а нить не прыгает."""
    x, f = q if isinstance(q, tuple) else (q, np.ones(len(q), bool))
    if not len(x): return np.full(M, A)
    b = x[f] if f.any() and not f.all() else None; c = np.ones(len(x)) if b is None else np.where(f, 1., np.clip((np.abs((x[:, None] - b[None] + .5) % 1 - .5).min(1) * P - 1.25) / 2.1, 0, 1)); i = np.argsort(x); x, c = x[i], c[i]; n = len(x); j = np.searchsorted(x, U, 'right') - 1; r = np.ones(M)
    for d in (-1, 0, 1, 2): e = (j + d) % n; s = np.abs((U - x[e] + .5) % 1 - .5) * P; r = np.minimum(r, 1 - c[e] * (1 - np.sin(np.pi / 2 * np.minimum(1, s / 1.62)) ** .8))
    if vit: r = r * (1 - .26 * (.5 + .5 * np.cos(2 * np.pi * (z / 3. - U * N))) ** 1.5)
    return A * r
def solid(p, w=W):
    """Сплошной кусок: кольца, а где уже двух нитей — одна нить подходящей ширины."""
    r = []; q = p
    for _ in range(60):
        if q.is_empty: break
        wd = q.buffer(-w / 2 - .16).buffer(w / 2 + .17).intersection(q)
        for t in parts(q.difference(wd.buffer(.02))):
            if t.interiors:                                       # узкое замкнутое кольцо — одна нить по его середине
                e = 2 * t.area / t.length
                if e > .2 and t.area > 3: r += [('ring', np.array(c.exterior.coords)[:-1], min(.6, max(.3, e))) for c in parts(Polygon(t.exterior).buffer(-e / 2))]
                continue
            if t.area > .15: L = thin(t, w); r += [('line', P, matched(t, L, w, .5)) for P in L]
        r += [('ring', P, w) for t in parts(wd) for P, _ in rings(t, w / 2)]; q = wd.buffer(-w)
    return r
def zub(h, H_): return np.abs((U * NZ) % 1 - .5) * 2 < .40 + .22 * h / H_
def chisto(L, P, mc=2.7, mk=2.5):
    """Убрать короткое: цветное короче mc и чёрное между цветным короче mk отходит соседу подлиннее."""
    L = L.copy()
    for _ in range(12):
        c = np.nonzero(L != np.roll(L, 1))[0]
        if len(c) < 2: break
        l = (np.roll(c, -1) - c) % M * P / M; v = L[c]; bad = l < np.where(v > 0, mc, mk)
        if not bad.any(): break
        i = int(np.argmin(np.where(bad, l, 1e9))); a, b = (i - 1) % len(c), (i + 1) % len(c); ix = np.arange(c[i], c[i] + (c[b] - c[i]) % M) % M; L[ix] = v[a] if l[a] >= l[b] else v[b]
    return L
@functools.lru_cache(16)
def metki(k):
    """Слой k: 0 — видна чёрная стенка, SI — синий аркан, ZE — зелёная линия, KR — красное внутри."""
    z = ZZ[k] - HL / 2; C, n, P = krug0(z); L = np.zeros(M, int); so = np.abs((U + .5) % 1 - .5) * P; D = ryadom(z, C)
    for a, b, _, c in MD.ARK:
        if a <= z <= b: L[:] = c; return L
        elif 0 < a - z < H1: L[zub(a - z, H1)] = c
        elif 0 < z - b < H2: L[zub(z - b, H2)] = c
    if hasattr(MD, 'DWz'): uz.DW = MD.DWz(z)
    q = MD.uzor(z, C, n, P, U); L = np.where(q > 0, q, L);
    if hasattr(MD, 'KRYLO') and z > MD.KRYLO[0][0][1] - 3: L[(np.abs(C[:, 1]) < 6) & (np.abs(C[:, 0]) > .7 * XL)] = 0
    L[D < RC + 1.9] = 0
    if uz.DH and z < uz.DH + 3.4: L[so < uz.DW + g.POL + 1.6] = 0
    return chisto(L, P)
def plavno(k, L, P):
    """Насколько чёрные нити убраны внутрь: 1 под цветной петлёй; над ней возвращаются за четыре слоя."""
    v = lambda Q, p: ss((vglub(np.where(Q > 0, -1, 1), p) + .45) / .9) if (Q > 0).any() else np.zeros(M); r = v(L, P)
    for d, w, w0 in ((1, .75, .5), (2, .5, .33), (3, .25, .17)):
        if ZZ[k - d] - HL / 2 > ZF: r = np.maximum(r, w * v(metki(k - d), krug0(ZZ[k - d] - HL / 2)[2]))
        if k + d < NU and ZZ[k + d] < min(ZL, H) - .3: r = np.maximum(r, w0 * v(metki(k + d), krug0(ZZ[k + d] - HL / 2)[2]))                  # и заранее, за три слоя до узора
    return r
def niti2(k, lens): return (1 - k) * (KISS + lens) + k * (-.21 + .45 * lens), -(1 - k) * (KISS + lens) - k * (.57 + .75 * lens)       # под петлёй между цветом и чёрным остаётся воздух: прозрачный цвет светлее
g.niti2 = niti2
def konec(d, ds, b0):
    """Концы петли прижаты к чёрной стенке и свариваются с ней, выпуклость — между ними."""
    i = np.arange(len(d)); u = np.minimum(i, i[::-1]) * ds; return b0 + (d - b0) * np.sin(np.pi / 2 * np.minimum(1, np.maximum(0, u - .25) / 1.2)) ** .8
def petli(B, n, m, do, di, ds, z):
    """Цветные петли на участках m: снаружи ровная нить, начало и конец — в середине задней. По всему кругу — два замкнутых кольца, швы сзади вразброс."""
    if m.all():
        r = []
        for q, o in enumerate((di, do)): i = int(M * (.5 + .16 * math.sin(z * 7.3 + 2 * q))); P = np.roll(B + n * o[:, None], -i, 0); r.append(('petlya', pr(np.vstack([P, P[:1]])), W))
        return r
    r = []; h_ = int(round(.36 / ds))
    for a in np.nonzero(m & ~np.roll(m, 1))[0]:
        e = a
        while m[(e + 1) % M]: e += 1
        ix = np.arange(a + h_, e - h_ + 1) % M
        if len(ix) * ds < 1.2: continue
        f = B[ix] + n[ix] * do[ix, None]; q = (B[ix] + n[ix] * di[ix, None])[::-1]; h = len(q) // 2; r.append(('petlya', pr(np.vstack([q[h:], f, q[:h + 1]])), W))
    return r
UZ = USH or 101.; UX, UR, UH, UT = (xl(UZ) if SH else 0.) + 5.6, 8.5, 3.4, 3.1                  # ушко: середина, радиус, отверстие, полутолщина
if USH: _UV = unary_union([Point(UX, UZ).buffer(UR, 32), Polygon([(xl(UZ - 14.5), UZ - 14.5), (xl(UZ + 7) - 1, UZ + 7.5), (UX, UZ)])]).convex_hull.difference(unary_union([Point(UX, UZ).buffer(UH, 32), Polygon([(UX - UH * .707, UZ + UH * .707), (UX + UH * .707, UZ + UH * .707), (UX, UZ + UH * 1.414)])]))
if hasattr(MD, 'KRYLO'): _UV = unary_union([Polygon([(xl(z0) - 1 if x is None else x, z0) for x, z0 in MD.KRYLO[0]])]).difference(Polygon(MD.KRYLO[1]))
def ushko(z):
    if not USH: return []
    q = _UV.intersection(LineString([(0, z), (150, z)])); return [(s.bounds[0], s.bounds[2]) for s in getattr(q, 'geoms', [q]) if s.length > .6] if not q.is_empty else []
def torcy(z, out, inn):
    """Укрепление торцов: ребро изнутри, упор под концом щели, ушко. out, inn — чёрные нити стенки."""
    a = xl(z); A = Polygon(out).buffer(WC / 2 - .09); A_ = Polygon(out).buffer(WC / 2 - .2); I = Polygon(inn).buffer(-WC / 2 + .09); R = []
    zr = getattr(MD, 'ZREB', ZM - 67 if ZM > 80 else 6.)
    if zr < z < ZM: tr, yr = min(1.75, (z - zr) * .45), min(6.5, 2 + (z - zr) * .4); R.append(box(a - .9 - tr, -yr, a, yr).intersection(I))
    if ZM - 3.4 < z < ZM: r = min(RC, .5 + (z - ZM + 3.4) * .55); q = box(a - .3, -CC, a + .3, CC).buffer(r - .3 if r > .35 else .05); R += [q.difference(A), q.intersection(I).difference(R[0] if R else Point(0, 0).buffer(.01))]
    for x0, x1 in ushko(z): R.append(box(x0, -UT, x1, UT).buffer(-.8).buffer(.8).union(box(x0, -UT, min(x1, x0 + 2), UT)).difference(A if x1 - A.bounds[2] > 1. else A_))
    r = []
    for p in R:
        for s in (1, -1): r += [t for e in parts(shapely.transform(p, lambda q: q * [s, 1])) if e.area > .5 for t in solid(e, WC)]
    return r
def shnur(z, sg):
    """Сечение шнура по краю щели на высоте z (у передней или задней половины)."""
    x = np.linspace(-XL - RC, XL + RC, 2801); d = dkr(x, z); on = d < RC - 1e-3; a, b, n = forma(min(z, ZL)); yw = (b - CC) * np.maximum(0, 1 - np.minimum(1, np.abs(x) / max(a, .01)) ** n) ** (1 / n); yc = CC + .5 * np.minimum(yw, .6); t = np.sqrt(np.maximum(0, RC ** 2 - d ** 2)); r = []
    for i in np.nonzero(on & ~np.r_[False, on[:-1]])[0]:
        j = i
        while j + 1 < len(on) and on[j + 1]: j += 1
        if j - i > 3 and x[j] - x[i] > .5: r.append(Polygon(np.vstack([np.c_[x[i:j + 1], sg * (yc + t)[i:j + 1]], np.c_[x[i:j + 1], sg * (yc - t)[i:j + 1]][::-1]])).buffer(0))
    return r
NU = int(round(H / HL)); ZZ = HL * np.arange(1, NU + 1)
def gotov():
    """Шнуры передней половины, посчитаны сверху вниз: слой выступает над нижним не больше 0,26 мм, поэтому шнур вырастает из стенки, а не висит."""
    G = {}; pr_ = Polygon()
    for k in range(NU - 1, -1, -1):
        z = ZZ[k] - HL / 2
        if z < ZM:                                              # ниже щели утолщение сходит на нет: шнур растёт изнутри стенки, а не висит
            pr_ = pr_.buffer(-.26)
            if z < ZM - 16 or pr_.is_empty: break
            G[k] = unary_union([p for p in parts(pr_) if p.area > .5]); C, n, _ = krug0(z); i = np.nonzero(C[:, 1] > 0)[0]; pr_ = pr_.union(LineString(C[i[np.argsort(-C[i, 0])]]).buffer(.57, cap_style=2)); continue
        G[k] = unary_union(shnur(z, 1) + [pr_.buffer(-.26)]).buffer(0); pr_ = G[k]
        if z < ZL - .02: C, n, _ = krug0(z); i = np.nonzero((C[:, 1] > 0) & (dkr(C[:, 0], z) > .3))[0]; pr_ = pr_.union(LineString(C[i[np.argsort(-C[i, 0])]]).buffer(.57, cap_style=2))
    return G
SHN = gotov() if SH else {}
def lip(k, sg): return parts(SHN[k] if sg > 0 else shapely.transform(SHN[k], lambda q: q * [1, -1]))
def niz_shnura(k, C, Nn, d1, d2, lo):
    if k not in SHN or G_EMPTY(SHN[k]): return []
    w = Polygon(C + Nn * (d1 + lo)[:, None]).buffer(0).difference(Polygon(C + Nn * (d2 - lo)[:, None]).buffer(0)); I = Polygon(C + Nn * d1[:, None]).buffer(0)
    return [t for sg in (1, -1) for p in lip(k, sg) for e in parts(p.difference(w).intersection(I).buffer(-.12).buffer(.12)) if e.area > .8 for t in solid(e, WC)]
G_EMPTY = lambda g_: g_ is None or g_.is_empty
def peremychki(k, z):
    """Тонкие ниточки через щель, раз в четыре слоя: пока печатается, держат половинки вместе; первый раз щель открыть руками — порвутся."""
    if k % 4 or z > ZL + .8: return []
    x = np.linspace(-XL, XL, 1501); on = dkr(x, z) < .75; r = []
    for i in np.nonzero(on & ~np.r_[False, on[:-1]])[0]:
        j = i
        while j + 1 < len(on) and on[j + 1]: j += 1
        n = max(1, int((x[j] - x[i]) / 14)); r += [('line', np.array([[q, -.72], [q, .72]]), .4) for q in x[i] + (x[j] - x[i]) * (np.arange(n) + .5) / n]
    return r
def uklad(k, z, C, P):
    """Слой k: где какой цвет, где сцепки, насколько отходят нити."""
    Lr = 0.
    L = metki(k); ar = aline(z)
    if ar: a, b, h = next(t for t in g.ARK if t[0] <= z <= t[1]); c = (a + b) / 2; ar = (max(0., min(h * math.sqrt(1 - ((z - c) / ((b - a) / 2 + .35)) ** 2), .87 * min(z - a, b - z) - .05)), ar[1], max(0., min(1., (min(z - a, b - z) - .15) / 2.4)))
    q = scepki(z, L if L.any() and not L.all() else None, P); A = min(.74, .222 * P / N); lens = linza(z, q, P, A); y = np.abs(C[:, 1]); dk = ryadom(z, krug0(z)[0])
    pl = np.clip((6 - dk) / 3, 0, 1)
    if USH and z < ZM: pl = np.maximum(pl, np.where(np.abs(C[:, 0]) > .8 * xl(z), np.clip((11.5 - y) / 4, 0, 1), 0.) * min(1., max(0., (z - USH + 63) / 8)))
    l0 = lens * (1 - .55 * pl)
    if ar: Lr = np.maximum(0, linza(z, q, P, 1., False) ** ar[2] * linza(z, scepki(z, None, P, False), P, 1.) ** (1 - ar[2]) - .1) / .9 * (1 - .55 * pl); lens = A * Lr
    return L, ar, q, A, lens, y, dk, pl, l0, Lr
VYP = []                                                      # выпуклость цветных петель по слоям, мм; считается в vypukl()
def cel(k):
    """Какой выпуклости хочет узор в слое k: 0 — цвета нет."""
    z = ZZ[k] - HL / 2; T = np.zeros(M, np.float32)
    if z < ZF or z >= min(ZL - .02, H): return T
    C, _, P = krug(z); ds = P / M; L, ar, q, A, lens, y, dk, pl, l0, Lr = uklad(k, z, C, P)
    if ar: T[:] = np.maximum(.01, np.maximum(((.25 + .65 * ar[2]) * A + ar[0]) * Lr, (1 - .55 * pl) * RB * .72 * np.sin(np.pi / 2 * np.clip((.4 - np.abs((U * NZ) % 1 - .5) * 2) * P / NZ / 2 - .25, 0, 1.2) / 1.2) ** .8)); return T      # крестики проходят сквозь аркан
    h_ = int(round(.36 / ds))
    for c in COL:
        m = L == c
        for a in np.nonzero(m & ~np.roll(m, 1))[0]:
            e = a
            while m[(e + 1) % M]: e += 1
            ix = np.arange(a, e + 1) % M; i = np.arange(len(ix)); u = np.minimum(i, i[::-1]) * ds; T[ix] = .06 + np.maximum(0, RB * l0[ix] - .06) * np.sin(np.pi / 2 * np.clip((u - .6) / 1.2, 0, 1)) ** .8      # концы петли прижаты к чёрной стенке и свариваются с ней
    return T
def vypukl(p, up=.29, dn=.34):
    """Выпуклость растёт не быстрее up и спадает не быстрее dn мм за слой: петля всегда лежит на прошлой."""
    T = np.array(p.map(cel, range(NU), chunksize=4)); on = T > 0
    for k in range(1, NU): T[k] = np.minimum(T[k], np.where(T[k - 1] > 0, T[k - 1] + up, .15))
    for k in range(NU - 2, -1, -1): T[k] = np.where(on[k] & on[k + 1], np.minimum(T[k], T[k + 1] + dn), T[k])
    return T
TT = CUT = None
def _pr(k): z = ZZ[k] - HL / 2; D = otkr(min(z, H)); return np.where(np.abs(D) < RC, np.sqrt(np.maximum(0, RC ** 2 - D ** 2)), 0.).astype(np.float32), D
def shnury(p):
    """Полутолщина шнура по краям проёма, сверху вниз: слой шире нижнего не больше чем на 0,26 мм."""
    r = p.map(_pr, range(NU), chunksize=4); T = np.array([q[0] for q in r]); D = np.array([q[1] for q in r])
    for k in range(NU - 2, -1, -1): T[k] = np.where(D[k] > 0, np.maximum(T[k], T[k + 1] - .26), T[k])
    return T, D < 0
def otrezki(m):
    if m.all(): return [None]
    r = []
    for a in np.nonzero(m & ~np.roll(m, 1))[0]:
        e = a
        while m[(e + 1) % M]: e += 1
        r.append(np.arange(a, e + 1) % M)
    return r
def lenta(C, n, a, b, ix):
    if ix is None: return Polygon(C + n * a[:, None]).buffer(0).difference(Polygon(C + n * b[:, None]).buffer(0))
    return Polygon(np.vstack([C[ix] + n[ix] * a[ix, None], (C[ix] + n[ix] * b[ix, None])[::-1]])).buffer(0) if len(ix) > 3 else Polygon()
def steny_v(z):
    """+1 — видна цветная ткань, −1 — поверх чёрная петля"""
    if not VITR[0] <= z < VITR[1]: return None
    k = int(round((z + HL / 2) / HL)) - 1; return gy.ubrat(np.where(metki(k) > 0, 1, -1), krug0(z)[2], 2.4, 1.8)
if VITR: gy.uzor_steny = steny_v
def tkan(S, L, z):
    """Цвет ткани по кругу: под чёрным — цвет соседа, между разными соседями пополам."""
    if not (S > 0).any(): return np.full(M, MD.fon(z) if hasattr(MD, 'fon') else VITR[2])
    i = np.nonzero((S > 0) & (L > 0))[0]
    if not len(i): return np.full(M, VITR[2])
    j = np.searchsorted(i, np.arange(M)); a, b = i[(j - 1) % len(i)], i[j % len(i)]; x = np.arange(M); return np.where((x - a) % M < (b - x) % M, L[a], L[b])
def vitrazh(k, C, Nn, P):
    z = ZZ[k] - HL / 2; o = {}; ds = P / M; C = C - Nn * .34 * max(0., 1 - (z - VITR[0]) / (4 * HL)); S = steny_v(z); L = metki(k); lens = gy.linza(z, gy.scepki(z, S, P, False)[0], P, min(.74, .222 * P / N)); d1, d2 = gy.niti2(gy.plavno(z, S, P), lens)
    t = TT[k] if TT is not None else np.zeros(M); kr = bool(TT is not None and (CUT[k].any() or t.max() > .62)); m0 = ~CUT[k] & (t < .55) if kr else np.ones(M, bool); G = tkan(S, L, z)
    for c in np.unique(G[m0]):                                  # ткань: каждый цвет своими кусками, стык спрятан под чёрной петлёй
        for ix in otrezki((G == c) & m0):
            if ix is None: o.setdefault(HD[c], []).extend(('ring', zamk(C + Nn * d[:, None]), g.W) for d in (d1, d2)); continue
            if len(ix) * ds > 1.6: q = ix[1 if m0.all() else 0:]; o.setdefault(HD[c], []).append(('ring', pr(np.vstack([(C + Nn * d1[:, None])[q], (C + Nn * d2[:, None])[q][::-1]])), g.W))
    if not kr: o.setdefault(CH, []).extend(gy.petli(C, Nn, S, lens, ds, 0., z))
    else: do = KB + .9 * lens; o.setdefault(CH, []).extend(petli(C, Nn, (S < 0) & m0, do, do - .38, ds, z) + [q for ix in otrezki(t > .3) for p in parts(lenta(C, Nn, t, -t, ix)) if p.area > .3 for q in solid(p, WC)])       # проём: концы заходят в чёрный шнур по краю
    if SH and z < ZM: o[CH] += torcy(z, C + Nn * (KB + .9 * lens)[:, None], C + Nn * d2[:, None])
    if uz.DH and z < uz.DH + 3.4: karman(z, C, Nn, P, np.where(S < 0, KB + .9 * lens, d1), 0., lambda t, q: o.setdefault(t, []).extend(q), True)
    return o
def polosa(k, C, n, d1, d2):
    """Слой с проёмом: куски стенки и шнуры по краям — одним телом."""
    t = TT[k]; T = [lenta(C, n, d1 + WC / 2, d2 - WC / 2, ix) for ix in otrezki(~CUT[k])] if not CUT[k].all() else []; T += [lenta(C, n, t, -t, ix) for ix in otrezki(t > .3)] if (t > .3).any() else []
    r = []; bl = otkr(min(ZZ[k] - HL / 2, H)) < 4.; B = unary_union([lenta(C, n, np.full(M, 2.8), np.full(M, -2.8), ix) for ix in otrezki(bl)]) if bl.any() else Polygon()       # сплошь — только у самого края, дальше обычная плетёная стенка
    for p in parts(unary_union(T).buffer(.05).buffer(-.05)):
        if p.area < .4: continue
        r += [('ring', P, WC) for P, _ in rings(p, WC / 2)]; r += [t for e in parts(p.buffer(-WC / 2 - .16).buffer(.16 - WC / 2).buffer(.02).intersection(B)) if e.area > .2 for t in solid(e, WC)]
    return r
def plan(k):
    z = ZZ[k] - HL / 2; UH_ = getattr(MD, 'USHKI_DNA', None)
    if hasattr(MD, 'DWz'): uz.DW = MD.DWz(z)
    if NIZ and ZF <= z < NIZ:
        o = gy.plan(k)
        if UH_ is not None and z < 2.1: C, Nn, _ = krug(z); o.setdefault(CH, []).extend(q for p in parts(UH_.difference(Polygon(C + Nn * 1.75).buffer(0))) for q in solid(p, WC))
        return o
    if NIZ and z < ZF:
        C, Nn, P = krug(z); V = gy.KB + .9 * gy.linza(ZF + .15, gy.scepki(ZF + .15, None, P)[0], P, .222 * P / N); d = gy.os_dveri(z, C, Nn, P, V); so = ((U + .5) % 1 - .5) * P; i = np.nonzero(np.abs(so) < uz.DW + gy.POL)[0]; i = i[np.argsort(-so[i])]
        q = Polygon(C + Nn * (.85 + .35 * min(1., z / .9))).union(Polygon(np.vstack([d, C[i]])).buffer(.62)).union(UH_ if UH_ is not None else Point(0, 0).buffer(.1)).buffer(0); return {CH: ploskoe(q, (45, -45)[k % 2])}
    """Слой k: {головка: [(вид, точки, ширина)]}"""
    z = ZZ[k] - HL / 2; o = {}; add = lambda t, q: o.setdefault(t, []).extend(q) if len(q) else None; C, Nn, P = krug(min(z, ZL - .05)); ds = P / M
    if k == 0 and hasattr(MD, 'ZNAK'): add(HD[2], [t for p in parts(MD.ZNAK) for t in solid(p)]); [add(CH, ploskoe(p, 45) if p.area > 80 else solid(p)) for p in parts(Polygon(C + Nn * .87).buffer(0).difference(MD.ZNAK))]; return o
    if z < ZF and not uz.DH: add(CH, ploskoe(Polygon(C + Nn * (.85 + .35 * min(1., z / .9))).buffer(0), (45, -45)[k % 2])); return o
    if z < ZF:
        q = scepki(ZF + .15, None, P); V = KISS + linza(ZF + .15, q, P, .222 * P / N); d = g.os_dveri(z, C, Nn, P, V); s = ((U + .5) % 1 - .5) * P; i = np.nonzero(np.abs(s) < uz.DW + g.POL)[0]; i = i[np.argsort(-s[i])]
        add(CH, ploskoe(Polygon(C + Nn * (.85 + .35 * min(1., z / .9))).union(Polygon(np.vstack([d, C[i]])).buffer(.62)).buffer(0), (45, -45)[k % 2])); return o
    if VITR and VITR[0] <= z < VITR[1]: return vitrazh(k, C, Nn, P)
    if z >= ZL - .02:
        for sg in (-1, 1): add(CH, [t for p in lip(k, sg) for t in solid(p)])
        add(CH, peremychki(k, z)); return o
    L, ar, q, A, lens, y, dk, pl, l0, Lr = uklad(k, z, C, P); T = VYP[k] if len(VYP) else np.zeros(M)
    lens = lens * (1 - pl) + .16 * pl
    kk = plavno(k, L, P); d1, d2 = niti2(kk, lens); d2 = d2 - .5 * (1 - kk) * np.maximum(0, korz(min(z, ZL - .05), krug0(min(z, ZL - .05))[0], P))      # изнутри выпуклости вдвое ниже: слой шире лежит на прошлом
    do = KB + T; di = do - .42 - (.16 * Lr if ar else 0.)
    if TT is not None and z < ZM and (CUT[k].any() or TT[k].max() > .62): add(CH, polosa(k, C, Nn, d1, d2) + (torcy(z, C + Nn * d1[:, None], C + Nn * d2[:, None]) if SH else []))
    elif z < ZM:
        f, b = C + Nn * d1[:, None], C + Nn * d2[:, None]; add(CH, [('ring', zamk(f), WC), ('ring', zamk(b), WC)]); add(CH, torcy(z, f, b) + niz_shnura(k, C, Nn, d1, d2, WC / 2 - .06) if SH else [])
        for h, e in ((3.3, .42), (1.8, .84)):
            if z < h: add(CH, [('ring', zamk(C + Nn * (d2 - e)[:, None]), WC)])                                             # угол дна и стенки: лишние нити изнутри
    else:
        for sg in (-1, 1):
            pol = np.sign(C[:, 1]) == sg; m = pol & ((dkr(C[:, 0], z) > .75) | (y > CC + .6)); T = [p.buffer(-WC / 2) for p in lip(k, sg)]; pu = pol & CUT[k]
            if pu.any(): e = unary_union([lenta(C, Nn, np.full(M, 3.), np.full(M, -3.), ix) for ix in otrezki(pu)]); T = [p.difference(e) for p in T]
            T += [lenta(C, Nn, d1, d2, ix) for ix in otrezki(m & ~CUT[k])] if (m & ~CUT[k]).any() else []; sh = pol & (TT[k] > .3); T += [lenta(C, Nn, np.maximum(TT[k] - WC / 2, .05), -np.maximum(TT[k] - WC / 2, .05), ix) for ix in otrezki(sh)] if sh.any() else []
            T = unary_union(T).buffer(.02); bl = pol & (ryadom(z) < 3.6); B_ = unary_union([lenta(C, Nn, np.full(M, 2.8), np.full(M, -2.8), ix) for ix in otrezki(bl)] + lip(k, sg)) if bl.any() else unary_union(lip(k, sg)); add(CH, [('ring', zamk(np.array(p.exterior.coords)[:-1]), WC) for p in parts(T) if p.area > .2]); add(CH, [t for e in parts(T.buffer(-WC / 2 - .16).buffer(.16).intersection(B_)) if e.area > .25 for t in solid(e)])
    if z >= ZM: add(CH, peremychki(k, z))
    for c in COL:
        if (L == c).any(): add(HD[c], petli(C, Nn, L == c, do, di, ds, z))
    if uz.DH and z < uz.DH + 3.4:
        karman(z, C, Nn, P, np.where(L > 0, do, d1), .16 if ar and min(z - g.ARK[0][0], g.ARK[0][1] - z) < .2 else 0., add)
    return o
KARMY = getattr(MD, 'KARMY', None) or [(getattr(MD, 'KARM', 1), uz.dver)]                                # узоры кармана: (метка цвета, рисунок)
def karman(z, C, Nn, P, V, ex, add, vit=False):
    if vit and hasattr(MD, 'KARV'):
        if hasattr(MD, 'DWz'): uz.DW = MD.DWz(z)
        c, f = MD.KARV; c = c(z) if callable(c) else c; uz.dver = f; D, kr = gy.dver(z, C, Nn, P, V, ex)
        if kr is not None: add(CH, solid(kr))
        else: add(HD[c], D[gy.KR]); add(CH, D[gy.CH])
        return
    if hasattr(MD, 'DWz'): uz.DW = MD.DWz(z)
    _Z[0] = z; uz.dver = lambda x, y: np.minimum.reduce([f(x, y) for _, f in KARMY]); D, kr = g.dver(z, C, Nn, P, V, ex)
    if kr is not None: add(CH, solid(kr)); return
    add(CH, D[g.KR])
    for c, f in KARMY: uz.dver = f; q = g.dver(z, C, Nn, P, V, ex)[0][g.CH]; add(HD[c], q) if q else None
def petli_k(B, n, S, lens, ds, D=0., z0=None):
    """Узор кармана: такой же выпуклый шнур, вырастает за NR слоёв."""
    F0 = uz.DW - g.R2; s = np.linspace(-F0, F0, len(S)); r = sum((uz.dver(s, _Z[0] - d * HL) < 0).astype(float) for d in range(1, NR + 1)) / NR; do = D + KB + (.4 + 3. * r) * lens; m = S < 0; out = []; h_ = int(round(.36 / ds))
    for a in np.nonzero(m & ~np.r_[False, m[:-1]])[0]:
        e = a
        while e + 1 < len(m) and m[e + 1]: e += 1
        ix = np.arange(a + h_, e - h_ + 1)
        if len(ix) * ds < 1.2: continue
        d = konec(do[ix], ds, D + KB + .06); f = B[ix] + n[ix] * d[:, None]; q = (B[ix] + n[ix] * (d - .4)[:, None])[::-1]; h = len(q) // 2; out.append(('petlya', pr(np.vstack([q[h:], f, q[:h + 1]])), W))
    return out
_Z = [0.]; g.petli = petli_k
def krugom(o, K, put):
    """Петли по порядку вдоль стенки, без возвратов; между ними сопло едет по верху стенки, а не по воздуху."""
    n = max(200, int(length(np.vstack([put, put[:1]])) / .5)); R = LineString(np.vstack([put, put[:1]])); W_ = shapely.get_coordinates(shapely.line_interpolate_point(R, np.arange(n) * R.length / n)); T_ = cKDTree(W_); s = np.array([T_.query(P[0])[1] for _, P, _ in K]); i = np.argsort(s); K = [K[j] for j in i]; s = s[i]
    e = (np.roll(s, -1) - s) % n; j = int(np.argmax(e)) if len(K) > 1 else 0; K = K[j + 1:] + K[:j + 1]
    if len(K) > 1 and math.hypot(K[-1][1][0][0] - o.x, K[-1][1][0][1] - o.y) < math.hypot(K[0][1][0][0] - o.x, K[0][1][0][1] - o.y): K = K[::-1]
    for i, (_, P, w) in enumerate(K):
        o.RET = Out.RET
        if i:
            (r0, i0), (r1, i1) = T_.query((o.x, o.y)), T_.query(P[0]); d = (i1 - i0 + n // 2) % n - n // 2
            if r0 < 3.4 and r1 < 3.4:
                o.RET = .6; o.retract(); o.zto(max(o.top, o.zl) + .12)
                for x, y in [W_[(i0 + q) % n] for q in range(int(math.copysign(2, d)), d, int(math.copysign(4, d)))] + [P[0]]: q = math.hypot(x - o.x, y - o.y); o.w('G0 X%.2f Y%.2f%s' % (x, y, o._f(180)), q / 180 + .002); o.x, o.y = x, y
                o.zto(o.zl)
        q = P.copy(); e = np.hypot(*(q[-1] - q[-2])); q[-1] += (q[-2] - q[-1]) * min(.8, .15 / max(e, .01)); o.ext(q, w, 30, wipe=min(4., max(.8, length(P) / 4 - .4)))
    o.sled(); o.RET = Out.RET; o.retract()
class Bash(Tower):
    """Башня до верха узора на куполе, 14 см: низ широкий, сужается до самого верха — мягкая не качается."""
    def shire(s, z):
        if not hasattr(s, 'b0'): s.b0 = (s.x, s.y, s.a, s.b)
        e = 9. * max(0., 1 - z / 130.); x, y, a, b = s.b0; s.x, s.y, s.a, s.b = x - e, y - e, a + 2 * e, b + 2 * e
    def part(s, o, i, n):
        s.shire(o.zl); P = np.array(s.ring(.3)); P[-1] = P[-1] + [0, .35]; L = LineString(P); a, b = L.length * i / n, L.length * (i + 1) / n; t = [a] + [q for q in np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))] if a + .05 < q < b - .05] + [b]
        o.ext([L.interpolate(q).coords[0] for q in t], .6, 40, wipe=12, hop=True)
def main(fn, tmin=16.):
    puti.TEMP = 235; puti.QT[KR] = 2.8
    global VYP, TT, CUT
    with get_context('fork').Pool(4) as p: TT, CUT = shnury(p)
    with get_context('fork').Pool(4) as p: VYP = vypukl(p)
    with get_context('fork').Pool(4) as p: PL = p.map(plan, range(NU), chunksize=4)
    while not PL[-1]: PL.pop()
    golova.HEAD = golova.HEAD.replace('woven yurt bag', 'woven bag ' + MD.NAME); print('петель', sum(q[0] == 'petlya' for L in PL for t in L for q in L[t]), 'на слой до', max(sum(q[0] == 'petlya' for t in L for q in L[t]) for L in PL))
    o = Out(CH); tw = Bash(*getattr(MD, 'BASH', (223.5, g.BY - 12, 19., 24.))); need = [set(q) for q in PL]; last = max(k for k in range(1, len(PL)) if len(need[k]) > 1); o.layer(HL, HL); o.blow(0); first_lines(o, sorted(set().union(*need) - {CH}, reverse=True) + [CH], 190., 15.2); tw.shire(0.); tw.pad(o)
    for k, L in enumerate(PL):
        if k: o.layer(ZZ[k], HL)
        z = ZZ[k]; o.blow(0 if k < 3 else 70 if z < min(Z1, 110) else 90); od = ([o.T] if o.T in need[k] else []) + sorted((t for t in need[k] if t != o.T), key=lambda t: t != CH if o.T != CH else t); n = sum(a != b for a, b in zip([o.T] + od, od))
        tl = sum(length(q[1]) * q[2] * HL / puti.QMAX for t in od for q in L[t]) + n * 10; o.slow = .72 if k == 0 else 1. if tl > tmin else max(.3, tl / tmin); i = 0
        if n == 0 and 0 < k <= last: tw.part(o, 0, 1)
        for t in od:
            if t != o.T: change(o, tw, t, i, n); i += 1
            Q = [(a, bed(P), w) for a, P, w in L[t]]; K = [q for q in Q if q[0] == 'petlya']; Q = [q for q in Q if q[0] != 'petlya']
            while Q:
                j = min(range(len(Q)), key=lambda j: ((Q[j][1] if Q[j][0] == 'ring' else Q[j][1][[0, -1]]) - (o.x, o.y)).__pow__(2).sum(1).min()); a, P, w = Q.pop(j)
                if a == 'ring': i0 = int(((P - (o.x, o.y)) ** 2).sum(1).argmin()); R = np.vstack([roll(P, i0), P[i0:i0 + 1]]); e = np.hypot(*(R[-1] - R[-2])); R[-1] += (R[-2] - R[-1]) * min(.8, .2 / max(e, .01)); o.ext(R, w, 32, wipe=min(4., length(R) / 3))
                else:
                    if ((P[-1] - (o.x, o.y)) ** 2).sum() < ((P[0] - (o.x, o.y)) ** 2).sum(): P = P[::-1]
                    o.ext(P, w, 32, wipe=3. if length(P) > 4 else 0)
            if K: r = [q[1] for c in L for q in L[c] if q[0] == 'ring']; krugom(o, K, bed(max(r, key=length) if z < ZM else min(r, key=lambda p: p[:, 1].min())))
    o.retract(); finish(o, fn, IM, int(o.t)); T, tc = vremya.est(fn); s = sum(T.values()) + 9. * tc + 60; gr = finish(o, fn, IM, int(s))
    print('слоёв %d, верх %.1f мм, смен %d, время %d ч %02d мин, г (чёрный, синий, красный, зелёный): %s, вместе %.0f, МБ %.1f' % (len(PL), ZZ[len(PL) - 1], len(o.chg), s // 3600, s % 3600 // 60, ', '.join('%.0f' % x for x in gr), sum(gr), os.path.getsize(fn) / 1e6), {a: round(b / 60) for a, b in T.items()})
if __name__ == '__main__': main(sys.argv[1])
