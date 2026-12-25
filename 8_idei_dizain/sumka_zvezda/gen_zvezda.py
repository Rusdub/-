"""Сумка-полумесяц со звездой из TPU, одной деталью, без опор: чёрная вязаная стенка в две нити идёт цельной от дна до верха, узор — выпуклые цветные петли снаружи (как у напечатанной чёрной сумки).
Спереди и сзади карманы: крышка со звездой печатается закрытой, вокруг неё щель и тонкие перемычки, внутри пусто. Вдоль верхней дуги — толстая полоса с дырочками под молнию, на рогах — отверстия под кольца.
python3 gen_zvezda.py выход.gcode   Слоты: 1 чёрный, 2 синий, 3 красный, 4 зелёный — всё TPU."""
import sys, os, math, time, numpy as np, shapely
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
from multiprocessing import get_context
from scipy.spatial import cKDTree
Z_ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [Z_, Z_ + '/../sumka_yurta']
import puti, golova, vremya, forma as f, uzor_zv as u
from puti import Out, Tower, change, first_lines, finish, roll, length, rings, thin, matched, parts, infill
CH, SI, KR, ZE = 0, 1, 2, 3; IM = 'slot 1 black TPU 95A, slot 2 blue TPU (stars), slot 3 red TPU 85A, slot 4 green TPU'
M, HL, NU, ZZ, ZM, H, HH = f.M, f.HL, f.NU, f.ZZ, f.ZM, f.H, f.HH; BX, BY, BASH = 128., 67., (223.5, 218., 19., 24.)      # сумка вдоль переднего края, башня в заднем углу
W, WC, KISS, KB = .42, .46, .18, .55; NF = 6                    # ширина цветной и чёрной нити, полразноса чёрных нитей, начало цветной петли, слоёв дна
SL, ST, SF = 1.05, 1.38, .92                                    # откос низа кармана, толщина его боков и передней стенки
U = np.arange(M) / M
def ss(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def pr(P, tol=.024): return np.array(LineString(P).simplify(tol).coords)
def hr(z): return f.hf(z) + .95                                # наружная сторона ободка кармана
def po(x, z):
    """Наружная поверхность кармана: выступ от середины стенки; снизу откос, чтобы печатался без опоры."""
    return np.minimum(hr(z), (z - f.zo(x)) * SL + hr(z))
def verevka(d, s, hw, h, shag, tw):
    """Витой шнур: d — поперёк, s — вдоль, hw — полуширина, h — высота, tw — глубина витка."""
    p = np.clip(1 - (d / hw) ** 2, 0, 1) ** .8; t = ((s / shag + d / (2.4 * hw)) % 1 - .5) * 2; return h * p * (1 - tw + tw * np.sqrt(np.clip(1 - .9 * t * t, 0, 1)))
def vyaz(c, z, p, q):
    """Вязка: столбики «косичкой». -> (выпуклость поперёк столбика, петля по высоте)"""
    v = np.abs((c / p) % 1 - .5) * 2; return np.sin(np.pi * v) ** .6, np.abs(np.sin(np.pi * (z / q - .62 * v))) ** .8
def chisto(L, P, mc=2., mk=1.9):
    """Убрать короткое: цветное короче mc, чёрное между цветным короче mk."""
    L = L.copy()
    for _ in range(60):
        c = np.nonzero(L != np.roll(L, 1))[0]
        if len(c) < 2: break
        l = (np.roll(c, -1) - c) % M * P / M; v = L[c]; bad = l < np.where(v > 0, mc, mk)
        if not bad.any(): break
        i = int(np.argmin(np.where(bad, l, 1e9))); a, b = (i - 1) % len(c), (i + 1) % len(c); ix = np.arange(c[i], c[i] + (c[b] - c[i]) % M) % M; L[ix] = v[a] if l[a] >= l[b] else v[b]
    return L
def do_kraya(L, P):
    """Сколько мм вдоль нити до границы своего цвета."""
    c = np.nonzero(L != np.roll(L, 1))[0]
    if len(c) < 2: return np.full(M, 99.)
    x = c - .5; i = np.arange(M); j = np.searchsorted(x, i); a = np.abs(i - x[(j - 1) % len(x)]); b = np.abs(i - x[j % len(x)]); return np.minimum(np.minimum(a, M - a), np.minimum(b, M - b)) * P / M
SHV, SHD, SHR = 4.0, 5.0, .8                                    # дырочки под молнию: от края, шаг, радиус
def pole(k):
    """Слой k: что где на стенке и на крышке."""
    z = float(ZM[k]); C, n, P = f.krug0(z); per, zad, bok, du = f.storony(z); x, y = C[:, 0], C[:, 1]; ax = np.abs(x); lic = ~bok; Zv = np.full(M, z); r = {}
    d = du.copy(); sk = np.full(M, float(f.KS(z))); q = f.kant_xy(x[lic], z); d[lic] = q[0]; d[bok] += f.ugol(z) if z < 60 else 0.; sk[lic] = np.abs(q[1]); dz = np.where(bok, -d, d); tw = .10 + .66 * float(ss((z - 9) / 14)); D = f.verh(z)
    kr = np.clip((D - 1.5) / 5, 0, 1); ni = np.where(bok, 1., np.clip((sk - 58) / 14, 0, 1)); R = verevka(dz, sk, 4.4, 2.7, 8.6, tw) * kr + verevka(dz - 8.3 * np.where(bok, -1, 1), sk, 1.8, 1.1, 4.6, tw) * kr * ni
    zon = np.zeros(M, bool); zl = np.zeros(M, bool)
    if z < f.OT + 1.2: zon[lic] = po(np.maximum(ax[lic] - 3.4, 0), min(z, f.OT)) > -3.2; zl[lic] = po(np.maximum(ax[lic] - 2.4, 0), min(z + 1.4, f.OT)) > .3
    if z > f.OT + .9: zl[:] = False
    leg, b = vyaz(np.where(bok, y, x), z, 5.4, 4.4); w = np.clip((d - 10.) / 1.5, 0, 1) * np.clip((D - 7.2) / 2, 0, 1) * (~zon) * min(1., max(0., (z - 1.5) / 3)); r['R'] = np.where(zon, 0, R); r['lo'] = .03 + .92 * w * leg * (.34 + .66 * b); r['li'] = .03 + .36 * w * leg
    L = np.zeros(M, int); u.REL[0] = np.ones(M); m = (d > np.where(bok, 10.2, 4.8 + 5.4 * ni)) & (D > 5.) & ~zl
    if z > 6.: u.verh_uz(L, x, Zv, m & lic); u.per_uz(L, x, Zv, m & lic); u.bok_uz(L, y, Zv, m & bok); L = chisto(L, P)
    r['L'] = L; r['st'] = u.REL[0].copy()
    # край сверху, отверстия, дырочки под молнию
    wo, wi = np.full(M, -9.), np.full(M, 9.); cut = np.zeros(M, bool)
    if z > 140:
        e = np.full(M, 99.); disk = np.zeros(M)
        for sel, X, zc, rr in ((lic, ax - f.UGX, f.UGZ, f.UGR), (bok, y, f.BKZ, f.BKR)): q = np.hypot(X, z - zc); t = np.where(z > zc, np.minimum(q - rr, np.maximum((np.abs(X) + z - zc) / 1.4142 - rr, zc - z)), q - rr); e = np.where(sel, t, e); disk = np.where(sel, np.clip((rr + 5.8 - q) / 1.2, 0, 1), disk)
        D2 = np.minimum(D, e); po_ = D < 6.8; wo[po_] = .72; wi[po_] = -.72; sh = D2 < 2.55; wo[sh] = .72 + .85 * np.sqrt(np.clip(1 - ((D2[sh] - 1.05) / 1.55) ** 2, 0, 1)); wi[sh] = -.72; q = disk > 0; wo[q] = np.maximum(wo[q], .5 + 1.25 * disk[q]); wi[q] = np.minimum(wi[q], -.5 - .8 * disk[q]); cut = D2 < 0
        ro = np.hypot(x, z - f.PZ) - f.PR; te = np.arctan2(ax, f.PZ - z) * (f.PR + SHV) / SHD; cut |= lic & (np.hypot(ro - SHV, ((te % 1) - .5) * SHD) < SHR) & (z < H - 9) & (e > 4.4)
        wo[D2 < 0] = -9; wi[D2 < 0] = 9
    r['wo'], r['wi'], r['cut'] = wo, wi, cut
    # крышка
    xf = f.xo(z, f.RIM + f.SHCH) if z <= f.OT else -1.; fm = lic & (ax <= xf); Lf = np.zeros(M, int); Rf = np.zeros(M); lf = np.zeros(M); li = np.zeros(M); Tf = np.zeros(M); sf = np.ones(M)
    if fm.sum() > 20:
        o, s = f.karm_xy(x[fm], z); Rf[fm] = verevka(o - 6.35, np.abs(s), 1.8, 2.0, 5.4, .82); zv, zu, zp = f.zvezda(x[fm], z); q = u.kaima(o, s, z); sf[fm] = u.REL[0]; q = np.where(zv > .02, SI, q); leg, b = vyaz(x[fm], z, 4., 3.3); w = np.clip((o - 17.) / 1.2, 0, 1) * min(1., max(0., (127.5 - z) / 3)); lf[fm] = .03 + .60 * w * leg * (.34 + .66 * b); li[fm] = .03 + .22 * w * leg; Lf[fm] = q; Lf = chisto(Lf, P); kr_ = zv * f.ZVC - .75; zv = np.maximum(kr_, 0) / f.ZVC; Tf[fm] = np.where(Lf[fm] == SI, 1.2 * (1 - np.exp(-np.maximum(zv, 0) * f.ZVC / .8)) + (f.ZVH - 1.2) * np.maximum(zv, 0) + .95 * np.exp(-(zp / .75) ** 2) * np.clip(kr_ / 1.5, 0, 1) + .75 * np.exp(-((kr_ - 1.) / .6) ** 2) - .42 * (1 - np.abs(np.sin(np.pi * (zu + .75 * zp) / 1.9)) ** .7) * np.clip((kr_ - 1.7) / .6, 0, 1), 0)      # грани, рёбра и край шнурком, стежки гладью
    r['Lf'], r['Rf'], r['fo'], r['fi'], r['fm'], r['Tf'], r['sf'] = Lf, Rf, lf, li, fm, Tf, sf
    Q = np.full(M, -9.)                                        # карман снаружи: откос, бока, витой ободок
    if 29 < z < f.OT + .3: xk = f.xo(z) if z > f.OZ else f.OA; o, so = f.karm_xy(x[lic], z); pal = np.where(np.abs(so) < 16, np.cos(np.pi / 32 * np.clip(so, -16, 16)) ** 2, 0) if z < 60 else 0.; pal = np.minimum(1., 1.6 * pal); q = np.where(ax[lic] <= xk, po(ax[lic], z), -9.) - .45 * pal; Q[lic] = np.where(q > .35, q + np.where((o > -.6) & (o < f.RIM + .6), verevka(o - 2.0, np.abs(so), 2.5, 2.4, 6.4, .82), 0.) * min(1., max(0., (f.OT + .3 - z) / 4)) * np.clip((q - 1.) / 3, 0, 1) * (1 - pal), q)          # pal — внизу посередине шнур сходит на нет: место, чтобы подцепить крышку пальцем
    r['Q'] = Q
    return {a: (v.astype(np.int8) if v.dtype.kind == 'i' else v if v.dtype.kind == 'b' else v.astype(np.float32)) for a, v in r.items()}
G = {}
def cel(k):
    """Выпуклость цветных петель: концы прижаты к чёрному, посередине — вышивка."""
    P = f.krug0(float(ZM[k]))[2]; o = []
    for L, st in ((G['L'][k], G['st'][k]), (G['Lf'][k], G['sf'][k])): dk = do_kraya(L, P); o.append(np.where(L > 0, .06 + 1.10 * np.sin(np.pi / 2 * np.clip((dk - .5) / 1.2, 0, 1)) ** .8 * st, 0).astype(np.float32)); o.append(np.where(L > 0, ss((dk + .45) / .9), ss((.45 - dk) / .9) if (L > 0).any() else 0.).astype(np.float32))
    return o
def rost(T, on, up=.29, t0=.15, dn=.34):
    """Петля набирает высоту постепенно; up и t0 — сколько можно за слой и с чего начинать (на откосе меньше, чтобы нить не висела)."""
    up, t0 = np.broadcast_to(up, T.shape), np.broadcast_to(t0, T.shape)
    for k in range(1, NU): T[k] = np.where(on[k], np.minimum(T[k], np.where(on[k - 1], T[k - 1] + up[k], t0[k])), 0)
    for k in range(NU - 2, -1, -1): T[k] = np.where(on[k] & on[k + 1], np.minimum(T[k], T[k + 1] + dn), T[k])
    return T
def sgl(R, a=.24, b=.27):
    """Рельеф от слоя к слою меняется плавно: нить всегда лежит на прошлой."""
    for k in range(1, NU): R[k] = np.clip(R[k], R[k - 1] - b, R[k - 1] + a)
    return R
def ostrovki(L, S=5.):
    """Цветные крошки меньше S мм² убрать: на печати от них одни волоски."""
    from scipy.ndimage import label
    pl = np.array([f.krug0(float(z))[2] for z in ZM[::8]]).repeat(8)[:NU] / M * HH; n0 = 0
    for c in (1, 2, 3):
        q, n = label(L == c)
        for a, b in {(a, b) for a, b in zip(q[:, 0], q[:, -1]) if a and b and a != b}: q[q == b] = a
        w = np.bincount(q.ravel(), np.repeat(pl, L.shape[1]), n + 1); bad = (w < S) & (np.arange(n + 1) > 0) & (w > 0); L[bad[q]] = 0; n0 += int(bad.sum())
    return n0
def vysoko(L):
    """Цветное ниже трёх слоёв убрать."""
    for c in (1, 2, 3):
        m = L == c; q = m.copy(); a = m[:-2] & m[1:-1] & m[2:]; q[:] = False; q[:-2] |= a; q[1:-1] |= a; q[2:] |= a; L[m & ~q] = 0
    return L
def vglub(K):
    """Насколько чёрные нити убраны внутрь: под цветом — совсем, выше и ниже — плавно."""
    r = K.copy()
    for d, v in ((1, .75), (2, .5), (3, .25)): r[d:] = np.maximum(r[d:], v * K[:-d])
    for d, v in ((1, .5), (2, .33), (3, .17)): r[:-d] = np.maximum(r[:-d], v * K[d:])
    return r
def polya(p):
    D = p.map(pole, range(NU), chunksize=6); [G.__setitem__(a, np.array([q[a] for q in D])) for a in D[0]]; del D; print('крошек убрано', ostrovki(G['L']), ostrovki(G['Lf'], 3.), flush=True); vysoko(G['L']); vysoko(G['Lf']); sgl(G['R']); sgl(G['Rf'])
    Q = G['Q']
    for k in range(1, NU): Q[k] = np.where(Q[k] > .35, np.maximum(np.minimum(Q[k], np.where(Q[k - 1] > .36, Q[k - 1] + .355, .56)), Q[k - 1] - .5), Q[k])
    FO, FI = G['wo'], G['wi']
    for k in range(NU - 2, -1, -1): FO[k] = np.maximum(FO[k], FO[k + 1] - .26); FI[k] = np.minimum(FI[k], FI[k + 1] + .26)
def polya2(p):
    q = p.map(cel, range(NU), chunksize=6); sa, sb = [np.clip(np.gradient([f.ab(float(z))[i] for z in ZM]) / HL, 0, 1.3)[:, None] for i in (0, 1)]; bk = np.array([f.storony(float(z))[2] for z in ZM[::8]]).repeat(8, 0)[:NU]; sl = np.where(bk, sa, sb); G['T'] = rost(np.array([a[0] for a in q]), G['L'] > 0, np.clip(.40 - .3 * sl, .035, .29), np.where(HH < .25, 0., .08)[:, None] - .23 * np.clip(sl * .3 / HH[:, None] / 1.2, 0, 1)); del bk, sl
    G['K'] = vglub(np.array([a[1] for a in q])); T = np.array([a[2] for a in q]); G['Tf'] = rost(np.where(G['Lf'] == SI, G['Tf'], T), G['Lf'] > 0); G['Kf'] = vglub(np.array([a[3] for a in q])); del G['wo'], G['wi']
def na_stol(C, n, ds):
    """(вдоль стенки, от стенки) -> точки"""
    def g(Q):
        Q = np.asarray(Q, float); i = Q[:, 0] / ds; a = np.floor(i).astype(int); t = (i - a)[:, None]; b = (a + 1) % M; a = a % M; return C[a] * (1 - t) + C[b] * t + (n[a] * (1 - t) + n[b] * t) * Q[:, 1:2]
    return g
def solid(p, w=WC, sh=1.):
    """Сплошной кусок: кольца, а где уже двух нитей — одна нить подходящей ширины."""
    r = []; q = p
    for _ in range(60):
        if q.is_empty: break
        wd = q.buffer(-w / 2 - .16).buffer(w / 2 + .17).intersection(q)
        for t in parts(q.difference(wd.buffer(.02))):
            if t.area > .15: L = thin(t, w); r += [('line', P, matched(t, L, w, .5)) for P in L]
        r += [('ring', P, w) for t in parts(wd) for P, _ in rings(t, w / 2)]; q = wd.buffer(-sh * w)
    return r
def ploskoe(poly, ang, w=W):
    r = [('ring', P, w) for g in (w / 2, 1.5 * w) for P, _ in rings(poly, g)]
    for p in parts(poly.buffer(-2 * w + .14)):
        if p.area > 1.: L = infill(p, w, ang); r += [('line', P, matched(p, L, w, .85, 1.2)) for P in L]
    return r
def lenta(a, b, s): return Polygon(np.vstack([np.c_[s, a], np.c_[s, b][::-1]])).buffer(0)
def kontur(s, a, b):
    """Нить по обеим сторонам полосы одним замкнутым ходом: не рвётся на крутых местах, где отступ от многоугольника рвал её у шнура (25.12.2026)."""
    e = WC / 2; m = (s >= s[0] + e) & (s <= s[-1] - e); return np.vstack([np.c_[s[m], (a - e)[m]], np.c_[s[m], (b + e)[m]][::-1]]) if m.sum() > 2 else np.array([[s[0], (a[0] + b[0]) / 2], [s[-1], (a[-1] + b[-1]) / 2]])
def kuski(m):
    """Куски подряд, индексы могут идти через ноль."""
    if m.all(): return [np.arange(M + 1)]
    r = []
    for a in np.nonzero(m & ~np.roll(m, 1))[0]:
        e = a
        while m[(e + 1) % M]: e += 1
        r.append(np.arange(a, e + 1))
    return r
def petli(C, n, m, do, ds):
    """Цветные петли: снаружи ровная нить, начало и конец — в середине задней."""
    r = []; h_ = int(round(.36 / ds)); gr = np.gradient(do) / ds; gr[~m] = 0; di = do - W * np.minimum(1.3, np.sqrt(1 + gr ** 2))
    for ix in kuski(m):
        i = ix[h_:len(ix) - h_] % M
        if len(i) * ds < 1.: continue
        a = C[i] + n[i] * do[i, None]; q = (C[i] + n[i] * di[i, None])[::-1]; h = len(q) // 2; r.append(('petlya', pr(np.vstack([q[h:], a, q[:h + 1]])), W))
    return r
def bed(P): return np.asarray(P) + [BX, BY]
ZREG = int((ZM < 145.9).sum())                                           # отсюда стенка кусками: дуга, дырочки, рога
def karman(z, ii, s, sc, xs, per):
    """Карман без крышки: откос снизу, бока, ободок шнуром, утопленная передняя стенка. Многоугольник в координатах (вдоль, от стенки)."""
    q = G['Q'][int(np.abs(ZM - z).argmin())][ii % M].astype(float); on = q > .36
    if on.sum() < 12: return None
    i = np.nonzero(on)[0]; i = np.arange(i[0], i[-1] + 1); A = lenta(q[i], np.full(len(i), .35), s[i]); P_ = s[1] - s[0]; s0, s1 = s[i[0]], s[i[-1]]; ug = min(1.2, max(0., min(q[i][:int(1.3 / P_)].max(), q[i][-int(1.3 / P_):].max()) - .9)); A = A if ug < .5 else unary_union([A, Polygon([(s0 - ug, .35), (s0 + .3, .35), (s0 + .3, .44 + ug), (s0, .44 + ug), (s0 - ug, .5)]), Polygon([(s1 + ug, .35), (s1 - .3, .35), (s1 - .3, .44 + ug), (s1, .44 + ug), (s1 + ug, .5)])]).buffer(0)
    hf = f.hf(z); x1 = lambda v: abs(np.interp(v, *( (xs, s) if per else (xs[::-1], s[::-1]) )) - sc); tol = SF + min(.7, max(0., (z - f.ZOT + 3.) * .6)) if z < f.ZOT else 0.; Ae = unary_union([A, box(s0, -6, s1, .4)]); hv = hf - 1.84
    kav = Ae.buffer(-ST).intersection(box(-1e3, -9, 1e3, hv - (tol or SF))); A = A.difference(kav)
    x2 = f.xo(z + HL, f.RIM + f.SHCH) if z + HL <= f.OT else f.xo(z, f.RIM + f.SHCH)
    if x2 > 0: w = x1(x2) + f.SHCH; A = A.difference(box(sc - w, hv, sc + w, 99))
    if z >= f.ZOT: w = x1(f.xo(z) - f.RIM); A = A.difference(box(sc - w, -9, sc + w, 99))
    return A.buffer(-.1).buffer(.1)
def plan(k):
    """Слой k: {головка: [(вид, точки, ширина, где)]}; где: s — стенка, p и z — крышка спереди и сзади."""
    z = float(ZM[k]); C, n, P = f.krug0(z); ds = P / M; o = {}; g = na_stol(C, n, ds); R, lo, li, K = (G[a][k].astype(float) for a in ('R', 'lo', 'li', 'K')); add = lambda t, q, w='s': o.setdefault(t, []).extend((a, bed(p), b, w) for a, p, b in q) if q else None
    kar = lambda q: [(a, pr(g(shapely.segmentize(LineString(np.vstack([p, p[:1]]) if a == 'ring' else p), .7).coords)), w) for a, p, w in q]; kr = lambda q: [(a, p[:-1] if a == 'ring' and np.allclose(p[0], p[-1]) else p, w) for a, p, w in kar(q)]
    d1 = R + (1 - K) * (KISS + lo) + K * (-.21 + .45 * lo); d2 = R - (1 - K) * (KISS + li) - K * (.57 + .75 * li)
    if k < NF: add(CH, ploskoe(Polygon(C + n * (d1 + WC / 2)[:, None]).buffer(0), (45, -45)[k % 2])); return o
    kol = lambda d: ('ring', np.array(Polygon(C + n * d[:, None]).exterior.simplify(.024).coords)[:-1], WC)
    if k < ZREG:
        add(CH, [kol(d2), kol(d1)])
        for h, e in ((3.9, .44), (2.4, .88)):
            if z < h: add(CH, [kol(d2 - e)])                    # угол дна и стенки: лишние нити изнутри
        kr_ = float(f.naklon(z))                                    # крутой низ боков: на откосе две нити дают всего .5 мм толщины, изнутри добавлены ещё одна-две
        for h, e, lim in ((3.9, .43, .72), (2.4, .86, 1.2)):
            if z >= h and kr_ > lim:
                bk = f.storony(z)[2]; q = int(2.6 / ds)
                for j in kuski(np.convolve(np.r_[bk[-q:], bk, bk[:q]], np.ones(2 * q + 1), 'valid') > 0): add(CH, [('line', np.array(LineString((C + n * (d2 - e)[:, None])[j % M]).simplify(.024).coords), WC)])
    else:
        FO, FI, cut = G['FO'][k - ZREG].astype(float), G['FI'][k - ZREG].astype(float), G['cut'][k]; a, b = np.maximum(d1 + WC / 2, FO), np.minimum(d2 - WC / 2, FI); tolst = (FO > d1 + WC / 2 + .04) | (FI < d2 - WC / 2 - .04); Q = []
        for ix in kuski(~cut):
            if len(ix) * ds < .6: continue
            i = ix % M; s = ix * ds
            if len(ix) > M: Q += [('ring', p, WC) for p in ()]; add(CH, [kol(b + WC / 2), kol(a - WC / 2)]); T = [lenta((a - WC)[j % M], (b + WC)[j % M], j * ds) for j in kuski(tolst & (a - b > 2 * WC + .16)) if len(j) > 6]; Q += [q for t in T for p in parts(t.buffer(-.02)) if p.area > .3 for q in solid(p)]; continue
            p = lenta(a[i], b[i], s); q = kontur(s, a[i], b[i]); Q.append(('ring' if len(q) > 2 else 'line', q, WC)); vn = p.buffer(-WC / 2 - .16).buffer(.16 - WC / 2).buffer(.02)
            if tolst[i].any(): B = unary_union([box(j[0] * ds - .3, -9, j[-1] * ds + .3, 9) for j in np.split(ix, np.nonzero(np.diff(tolst[i].astype(int)))[0] + 1) if tolst[j[len(j) // 2] % M]]); Q += [q for t in parts(vn.intersection(B)) if t.area > .2 for q in solid(t)]
        add(CH, kr(Q))
    if z < f.OT + .01:
        per, zad, bok, _ = f.storony(z); hf = f.hf(z); Lm = int(77. / ds); fo, fi, Rf, Kf, fm = (G[a][k].astype(float) if a != 'fm' else G[a][k] for a in ('fo', 'fi', 'Rf', 'Kf', 'fm'))
        for storona, ic, pe in (('p', 0, True), ('z', M // 2, False)):
            ii = np.arange(ic - Lm, ic + Lm + 1); s = ii * ds; sc = ic * ds; xs = C[ii % M, 0]
            if z > 29: A = karman(z, ii, s, sc, xs, pe); add(CH, kr([q for p in parts(A) if p.area > .4 for q in solid(p, sh=.93)]) if A is not None else [])
            j = ii[fm[ii % M]]
            if len(j) * ds < 2.: continue
            i = j % M; sj = j * ds; e1 = hf + Rf + (1 - Kf) * (KISS + fo) + Kf * (-.21 + .45 * fo); e2 = hf + .5 * Rf - (1 - Kf) * (KISS + fi) - Kf * (.57 + .75 * fi); a, b = e1[i] + WC / 2, e2[i] - WC / 2; svar = (b.min() - .44 < .32) or hf < 1.8      # у самого верха крышка сплошь приварена к стенке
            if svar: b = np.full(len(i), .35)
            p = lenta(a, b, sj); Q = [('ring', kontur(sj, a, b), WC)]
            if svar: Q += [q for t in parts(p.buffer(-WC / 2 - .16).buffer(.16 - WC / 2).buffer(.02)) if t.area > .2 for q in solid(t)]
            add(CH, kr(Q), storona); kp = lambda *q: pr(g(np.array(q, float)))
            if 48 < z < 122:                                    # тонкие перемычки держат крышку, пока печатается; рвутся, когда открываешь первый раз
                if k % 14 == 0: add(CH, [('line', kp((sj[0] + .2, hf), (sj[0] - f.SHCH - .3, hf)), .32), ('line', kp((sj[-1] - .2, hf), (sj[-1] + f.SHCH + .3, hf)), .32)], storona)
                if k % 21 == 7 and z < f.ZOT - 4: add(CH, [('line', kp((sc + t, hf - .5), (sc + t, hf - 2.1)), .32) for t in (-34., 0., 34.)], storona)
            Lf, Tf = G['Lf'][k], G['Tf'][k].astype(float); do = hf + Rf + KB + Tf; mask = np.zeros(M, bool); mask[i] = True
            for c in (SI, KR, ZE):
                m = (Lf == c) & mask
                if m.any(): add(c, petli(C, n, m, do, ds), storona)
    L, T = G['L'][k], G['T'][k].astype(float); do = R + KB + T
    for c in (SI, KR, ZE):
        if (L == c).any(): add(c, petli(C, n, L == c, do, ds))
    return o
def krugom(o, K, put, st):
    """Петли по порядку вдоль стенки, без возвратов; между ними сопло едет по верху стенки, а не по воздуху. st — откуда начать."""
    n = max(200, int(length(np.vstack([put, put[:1]])) / .5)); R = LineString(np.vstack([put, put[:1]])); W_ = shapely.get_coordinates(shapely.line_interpolate_point(R, np.arange(n) * R.length / n)); T_ = cKDTree(W_); s = np.array([T_.query(P[0])[1] for _, P, _ in K]); i = np.argsort(s); K = [K[j] for j in i]; s = s[i]
    if st is None: e = (np.roll(s, -1) - s) % n; j = (int(np.argmax(e)) + 1) % len(K)
    else: j = int(np.argmin([np.hypot(*(P[0] - st)) for _, P, _ in K]))
    K = K[j:] + K[:j]
    if st is None and len(K) > 1 and math.hypot(K[-1][1][0][0] - o.x, K[-1][1][0][1] - o.y) < math.hypot(K[0][1][0][0] - o.x, K[0][1][0][1] - o.y): K = K[::-1]
    for i, (_, P, w) in enumerate(K):
        o.RET = Out.RET
        if i:
            (r0, i0), (r1, i1) = T_.query((o.x, o.y)), T_.query(P[0]); d = (i1 - i0 + n // 2) % n - n // 2
            if r0 < 11 and r1 < 11:
                o.RET = .6; o.retract(); o.zto(max(o.top, o.zl) + .12)
                for x, y in [W_[(i0 + q) % n] for q in range(int(math.copysign(2, d)), d, int(math.copysign(4, d)))] + [P[0]]: q = math.hypot(x - o.x, y - o.y); o.w('G0 X%.2f Y%.2f%s' % (x, y, o._f(180)), q / 180 + .002); o.x, o.y = x, y
                o.zto(o.zl)
        q = P.copy(); e = np.hypot(*(q[-1] - q[-2])); q[-1] += (q[-2] - q[-1]) * min(.8, .15 / max(e, .01)); o.ext(q, w, 30, wipe=min(4., max(.8, length(P) / 4 - .4)))
    o.sled(); o.RET = Out.RET; o.retract()
class Bash(Tower):
    """Башня чистки: низ широкий, сужается до самого верха — мягкая не качается."""
    def shire(s, z):
        if not hasattr(s, 'b0'): s.b0 = (s.x, s.y, s.a, s.b)
        e = 9. * max(0., 1 - z / 180.); x, y, a, b = s.b0; s.x, s.y, s.a, s.b = x - e, y - e, a + 2 * e, b + 2 * e
    def part(s, o, i, n):
        s.shire(o.zl); P = np.array(s.ring(.3)); P[-1] = P[-1] + [0, .35]; L = LineString(P); a, b = L.length * i / n, L.length * (i + 1) / n; t = [a] + [q for q in np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))] if a + .05 < q < b - .05] + [b]
        o.ext([L.interpolate(q).coords[0] for q in t], .6, 40, wipe=12, hop=True)
def main(fn, tmin=16.):
    t0 = time.time(); puti.TEMP = 235; puti.QT[KR] = 2.8
    with get_context('fork').Pool(4) as p: polya(p)
    G['FO'], G['FI'] = G['wo'][ZREG:].copy(), G['wi'][ZREG:].copy()
    with get_context('fork').Pool(4) as p: polya2(p)
    print('поля %.0f с' % (time.time() - t0), flush=True)
    with get_context('fork').Pool(4) as p: PL = p.map(plan, range(NU), chunksize=4)
    print('пути %.0f с' % (time.time() - t0), flush=True)
    golova.HEAD = golova.HEAD.replace('woven yurt bag', 'star crescent bag, two closed pockets'); o = Out(CH); tw = Bash(*BASH); need = [set(q) for q in PL]; last = max(k for k in range(1, len(PL)) if len(need[k]) > 1); o.layer(HL, HL); o.blow(0); first_lines(o, sorted(set().union(*need) - {CH}, reverse=True) + [CH], 20., 200.); tw.shire(0.); tw.pad(o); nv = 0
    for k, L in enumerate(PL):
        if k: o.layer(ZZ[k], HH[k])
        z = ZZ[k]; C, n_, P = f.krug0(float(ZM[k])); o.blow(0 if k < 3 else 75); od = ([o.T] if o.T in need[k] else []) + sorted((t for t in need[k] if t != o.T), key=lambda t: t != CH if o.T != CH else t); n = sum(a != b for a, b in zip([o.T] + od, od))
        tl = sum(length(q[1]) * q[2] * HH[k] / puti.QMAX for t in od for q in L[t]) + n * 10; o.slow = .72 if k == 0 else 1. if tl > tmin else max(.3, tl / tmin); o.slow *= .65 if 0 < k <= 150 else 1.; i = 0; r = [q[1] for q in L.get(CH, []) if q[0] == 'ring' and q[3] == 's']; put = max(r, key=length) if r else bed(C)
        if n == 0 and 0 < k <= last: tw.part(o, 0, 1)
        for t in od:
            pri = t != o.T
            if pri: change(o, tw, t, i, n); i += 1; nv += 1
            cel_ = bed(C[int(M * (.27 + .46 * ((nv * .6180) % 1)))])                                                      # куда прилетать с башни: каждый раз в другое место зада
            Q = [q for q in L[t] if q[0] != 'petlya']; o.x0 = None
            while Q:
                tut = cel_ if pri else (o.x, o.y); j = min(range(len(Q)), key=lambda j: (Q[j][3] != 's', ((Q[j][1] if Q[j][0] == 'ring' else Q[j][1][[0, -1]]) - tut).__pow__(2).sum(1).min()) if pri else ((Q[j][1] if Q[j][0] == 'ring' else Q[j][1][[0, -1]]) - tut).__pow__(2).sum(1).min()); a, P_, w, _ = Q.pop(j); pri = False
                if a == 'ring': i0 = int(((P_ - tut) ** 2).sum(1).argmin()); X = np.vstack([roll(P_, i0), P_[i0:i0 + 1]]); e = np.hypot(*(X[-1] - X[-2])); X[-1] += (X[-2] - X[-1]) * min(.8, .2 / max(e, .01)); o.ext(X, w, 32, wipe=min(4., length(X) / 3))
                else:
                    if ((P_[-1] - (o.x, o.y)) ** 2).sum() < ((P_[0] - (o.x, o.y)) ** 2).sum(): P_ = P_[::-1]
                    o.ext(P_, w, 32, wipe=3. if length(P_) > 4 else 0)
            for g_ in ('s', 'z', 'p'):
                Kp = [q[:3] for q in L[t] if q[0] == 'petlya' and q[3] == g_]
                if Kp: b = [q[1] for q in L.get(CH, []) if q[0] == 'ring' and q[3] == g_]; krugom(o, Kp, max(b, key=length) if b else put, cel_ if pri else None); pri = False
    o.retract(); finish(o, fn, IM, int(o.t)); T, tc = vremya.est(fn); s = sum(T.values()) + 9. * tc + 60; gr = finish(o, fn, IM, int(s))
    print('слоёв %d, верх %.1f мм, смен %d, время %d ч %02d мин, г (чёрный, синий, красный, зелёный): %s, вместе %.0f, МБ %.1f, считалось %.0f с' % (len(PL), ZZ[len(PL) - 1], len(o.chg), s // 3600, s % 3600 // 60, ', '.join('%.0f' % x for x in gr), sum(gr), os.path.getsize(fn) / 1e6, time.time() - t0), {a: round(b / 60) for a, b in T.items()})
if __name__ == '__main__': main(sys.argv[1])
