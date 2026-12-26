"""Слипон из TPU одной деталью, под сводом носка вынимаемая опора из PLA: python3 gen_slipon.py [выход.gcode]; LEV=1 — левый, STOPA=215 NOSOK=100 — другая стопа (длина и ширина в пальцах, мм), VES=32 — вес хозяина, кг.
Слоты: 1 чёрный (подошва), 3 красный (верх, уходит внутрь борта до высоты 20 мм), 4 синий (косы, шнур, молнии, петля); 2 PLA — только опора в носке, вынимается через вход для ноги.
Под стелькой стенки ячеек расширяются (navershie), крыша борта ложится на полки: закрытые места держит сам TPU.
Подошва мягкая: под стопой ячейки-пружинки (гироид; под пяткой и пальцами нить толще, в своде тоньше), борт внутри пустой, с рёбрышками, у стопы стенка в одну нить."""
import sys, math, os, numpy as np, shapely
from multiprocessing import get_context
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
from functools import lru_cache
from shapely.affinity import translate
import shapely.ops, uzor as f, sloi, puti
from sloi import parts, pol, opn, Z, H, K
from puti import W, ring_pts, roll, rings, infill, core, thin, matched, length, Out, Tower, change, first_lines, finish
LEV = os.environ.get('LEV') == '1'; TOOL = {'S': 0, 'R': 2, 'C': 3}
SLOT = 'slot1 black TPU, slot2 PLA (support only), slot3 red TPU, slot4 blue TPU'
UG = math.radians(-45); CA, SA = math.cos(UG), math.sin(UG); CX = CY = 0.
VES = float(os.environ.get('VES', 80 if f.STOPA > 235 else 32)); MY = (.55, .45) if VES > 55 else (.5, .4)          # нить ячеек под пяткой и подушечками; под пальцами
GP, KZ, ZR = 8.4, 1.6, (20. - f.DZ) * K                               # ячейки: период, вытянутость вверх; с высоты ZR нить у стопы красная
W2 = .42                                                    # вторая нить борта тоньше: легче
PIT = 1.25                                                  # змейка в толще
L = []
def bed(P): P = np.asarray(P, float); x = -P[:, 0] if LEV else P[:, 0]; return np.c_[x * CA - P[:, 1] * SA + CX, x * SA + P[:, 1] * CA + CY]
def center():
    global CX, CY
    CX = CY = 0.; B = np.vstack([bed(np.array(p.exterior.coords)) for l in L[::5] for p in parts(l['A'])]); CX, CY = 128. - (B.min(0) + B.max(0)) / 2; return B.min(0) + (CX, CY), B.max(0) + (CX, CY)
def vel(k): return (24., 27., 27., 22.) if H[k] > .25 else (28., 36., 36., 24.) if H[k] > .19 else (34., 46., 46., 24.)     # наружная, внутренние, заливка, край свода
def cut_ok(P, ext, k):
    """Вершины, где можно спрятать начало нити: внутри обуви или в глубине рисунка."""
    x, y, z = P[:, 0] / K, P[:, 1] / K, (Z[k] - H[k] / 2) / K + f.DZ
    if z < 47: 
        if not ext: return np.ones(len(P), bool)
        d = -f.SDC(x, y)[0]
    else: d = f.inner(x, y, np.full(len(P), z))
    return d < max(np.percentile(d, 12) + .1, d.min() + .15)
def ring_(p, k, v, vh=None):
    r = []
    for P, ext in rings(p, W / 2): r.append(('ring', P, W, vh if (vh and not ext) else v, cut_ok(P, ext, k)))
    return r
def cover(k, n=0):
    """Что закрыто сверху ближайшими n слоями и что лежит на сплошном снизу."""
    n = n or (3 if H[k] > .25 else 4 if H[k] > .19 else 5); nx = L[k + 1]['A'] if k + 1 < len(L) else Polygon(); n1 = nx; q = 'A' if L[k]['S'].is_empty else 'G'
    if k + 1 < len(L): nx = L[k + 1][q]
    for j in range(2, n + 1): nx = pol(nx.intersection(L[k + j][q])) if k + j < len(L) else Polygon()
    n2 = pol(n1.intersection(L[k + 2]['A'])) if k + 2 < len(L) else Polygon(); return nx, pol(n1.difference(n2)) if k >= 3 else Polygon()
# ---------- подошва ----------
SLED = Polygon(f.C0 * K); _t = np.roll(f.C0, -9, 0) - np.roll(f.C0, 9, 0); NRM = np.c_[-_t[:, 1], _t[:, 0]] / np.hypot(*_t.T)[:, None]; NRM *= 1 if SLED.contains(shapely.Point(f.C0[0] * K + NRM[0] * 2)) else -1
def _sektora():
    """Борт по кругу: куда класть строчки, чтобы шли поперёк борта и не висели. -> [(угол, область)]"""
    a = (np.round(np.degrees(np.arctan2(NRM[:, 1], NRM[:, 0])) / 22.5) * 22.5) % 180; s0 = int(np.argmax(a != np.roll(a, 1))); a = np.roll(a, -s0); C, N = np.roll(f.C0 * K, -s0, 0), np.roll(NRM, -s0, 0); cut = [0] + list(np.where(np.diff(a))[0] + 1) + [len(a)]; r = []
    for i, j in zip(cut, cut[1:]): c, n = np.r_[C, C[:1]][i:j + 1], np.r_[N, N[:1]][i:j + 1]; r.append((float(a[i]), Polygon(np.vstack([c - n * 9, (c + n * 7)[::-1]])).buffer(0)))
    return r
SEKT = _sektora(); _i = np.linspace(0, len(f.C0), round(f.LC * K / 16.), endpoint=False).astype(int); REBRA = shapely.MultiLineString([LineString([f.C0[i] * K - NRM[i] * 8, f.C0[i] * K + NRM[i] * 6]) for i in _i])
def _korka():
    """Первый слой над канавками: у «ёлочки» строчки вдоль стопы, у звезды — поперёк лучей: каждая канавка перекрыта коротко. -> [(угол, область)]"""
    c = np.array([.5, -84.]) * K; zv = Polygon([c + 58 * K * np.array([math.cos(a), math.sin(a) * (1.05 if math.sin(a) < 0 else .66)]) for a in np.linspace(0, 2 * math.pi, 73)[:-1]]); r = [(90., box(-90, -160, 90, 160).difference(zv))]
    for i in range(12): a = [math.radians(30 * i + d) for d in (-15, 0, 15)]; r.append(((30. * i + 90) % 180, Polygon([c] + [c + 90 * np.array([math.cos(b), math.sin(b)]) for b in a]).intersection(zv)))
    return r
KORKA = _korka()
def shir(x, y):
    """Ширина нити ячеек: пятка и подушечки .55 (взрослый, шаг 600 Н) или .5 (ребёнок 32 кг, 350 Н) — проседают примерно на треть; свод и края .4."""
    x, y = np.asarray(x) / K, np.asarray(y) / K; return np.round(np.where(f.SDC(x, y)[0] < 5., .4, np.interp(y, [-160, -66, -44, 4, 24, 98, 112, 160], [MY[0], MY[0], .40, .40, MY[0], MY[0], MY[1], MY[1]])) / .05) * .05
def giroid(k, reg):
    """Ячейки-пружинки в слое k: линии одной поверхности, каждая лежит на такой же слоем ниже. -> [(точки, ширина)]"""
    from skimage.measure import find_contours
    if reg.is_empty: return []
    x0, y0, x1, y1 = reg.bounds; st = .42; q = 2 * math.pi / GP; z = (Z[k] - H[k] / 2) * q / KZ; x, y = np.arange(x0 - 1, x1 + 1.5, st), np.arange(y0 - 1, y1 + 1.5, st); F = np.sin(x * q)[None] * np.cos(y * q)[:, None] + np.sin(y * q)[:, None] * math.cos(z) + math.sin(z) * np.cos(x * q)[None]; g = shapely.MultiLineString([LineString(np.c_[x0 - 1 + c[:, 1] * st, y0 - 1 + c[:, 0] * st]).simplify(.025) for c in find_contours(F, 0.) if len(c) > 2]).intersection(reg.buffer(.15)); out = []
    for l in getattr(g, 'geoms', [g]):
        if l.geom_type != 'LineString' or l.length < 1.: continue
        P = np.array(l.coords); w = shir((P[1:, 0] + P[:-1, 0]) / 2, (P[1:, 1] + P[:-1, 1]) / 2); c = [0] + list(np.where(np.diff(w))[0] + 1) + [len(w)]; out += [(P[a:b + 1], float(w[a])) for a, b in zip(c, c[1:])]
    return out
def dotyanut(M, inn, sol, U, top=1.6, far=5.4):
    """Концы строчек стельки, которые заканчиваются дальше top мм от опоры, — до следующей ячейки или борта: разворот нити не висит."""
    out = []; st = np.arange(0, top + .01, .16); fr = np.arange(.2, far, .1)
    for P in M:
        P = np.array(P); q = P[np.arange(len(P)) ^ 1]; ln = np.hypot(*(P - q).T); d = (P - q) / np.maximum(ln, 1e-6)[:, None]; t = np.minimum(st[None], ln[:, None]); held = shapely.contains_xy(U, P[:, :1] - d[:, :1] * t, P[:, 1:] - d[:, 1:] * t).any(1); E = P.copy(); cut = [0]
        for j in np.where(~held)[0]:
            X = P[j] + d[j] * fr[:, None]; on = shapely.contains_xy(U, X[:, 0], X[:, 1]); stop = on | ~shapely.contains_xy(inn, X[:, 0], X[:, 1]) | shapely.contains_xy(sol, X[:, 0], X[:, 1])
            if stop.any(): i = int(stop.argmax()); E[j] = X[min(i + 1, len(X) - 1) if on[i] else max(0, i - 2)]
        for j in range(2, len(E), 2):
            if math.dist(E[j], E[j - 1]) > 2.4: cut.append(j)
        out += [E[a:b] for a, b in zip(cut, cut[1:] + [len(E)])]
    return out
def linii(g, m=1.5):
    """Куски линий длиннее m."""
    g = shapely.ops.linemerge(g) if g.geom_type == 'MultiLineString' else g; return [np.array(l.coords) for l in getattr(g, 'geoms', [g]) if l.geom_type == 'LineString' and l.length > m]
def zona(k):
    """Где слой k ещё под стелькой (здесь ячейки); дальше — пустой борт с рёбрышками."""
    y = np.arange(-160., 160.1, .5); m = f.zin(y) + 2.5 > Z[k] / K + f.DZ; e = np.flatnonzero(np.diff(np.r_[0, m, 0])); return unary_union([box(-90 * K, (y[a] - .25) * K, 90 * K, (y[b - 1] + .25) * K) for a, b in zip(e[::2], e[1::2])]) if m.any() else Polygon()
def polost(k): return unary_union([Polygon(r) for a in parts(L[k]['A']) for r in a.interiors if Polygon(r).area > 1500]) if k >= 9 else Polygon()
_g = {}
def kr(k): return 3 if H[k] > .25 else 4
KR = 4                                                      # слоёв в стельке и крыше борта (0,8 мм)
NJ, NS = 9, .24                                             # навершия ячеек: слоёв под стелькой и прирост стенки за слой
NAV = {}
def _nit(k): S = L[k]['S'].buffer(-W); g = giroid(k, pol(S.intersection(zona(k)))); return unary_union([LineString(P).buffer(w / 2) for P, w in g]) if g else Polygon()
def _pod(k):
    if k < 9 or k + KR + NJ >= len(L) or L[k]['S'].is_empty: return Polygon()
    r = L[k + 1]['G']
    for j in range(2, KR + NJ + 1): r = pol(r.intersection(L[k + j]['G']))
    return pol(L[k]['S'].intersection(zona(k)).intersection(SLED.buffer(3)).difference(r.buffer(-.5)))
def navershiya(p):
    """Стенки ячеек к стельке расходятся, как капители: каждый слой на NS шире — стелька ложится на опору, а не на мостики."""
    n = next(k for k in range(9, len(L)) if zona(k).is_empty or L[k]['S'].is_empty); Q = p.map(_pod, range(n)); G = p.map(_nit, range(n)); F = Polygon()
    for k in range(9, n):
        F = pol(G[k].union(F.buffer(NS).intersection(Q[k]))) if not F.is_empty else G[k]; F = F.simplify(.02)
        if Q[k].area > 1: NAV[k] = (Q[k], F)
def yach(k, reg):
    """Ячейки слоя: внизу одной нитью, под стелькой — расширенные."""
    if k not in NAV: return giroid(k, reg)
    Q, F = NAV[k]; out = giroid(k, pol(reg.difference(Q)))
    for p in parts(pol(F.intersection(reg).intersection(Q))):
        if p.area < .25: continue
        R = [np.vstack([P, P[:1]]) for P, _ in rings(p, W / 2)]; out += [(P, W) for P in R]; z = unary_union([LineString(P).buffer(W / 2 + .01) for P in R]) if R else Polygon()
        for q in parts(p.difference(z)):
            if q.area > .3 and not q.buffer(-.1).is_empty: out += [(P, w) for P, w in core(q, 45 if k % 2 else -45) if length(P) > .7]
    return out
def geo(k):
    """Подошва в слое k по кускам: контур, вторая нить, что внутри сплошное, где стелька начинается редкой, ячейки, пустой борт."""
    if k in _g: return _g[k]
    S = L[k]['S']; res = []; n3 = cover(k, kr(k))[0]; px = S; zn, hv = zona(k), polost(k)
    if 3 <= k < 9:
        for j in (1, 2): px = pol(px.intersection(L[k - j]['A']))             # над канавками протектора — сплошь, два слоя
    for p in parts(S):
        if p.area < .4: continue
        i1 = p.buffer(-W); r2 = []; r2o = []
        if k < 3:
            th = opn(i1, .8); th = unary_union([a for a in parts(th) if a.area > 6]); inn = th.buffer(-W) if not th.is_empty else Polygon(); r2 = [P for P, _ in rings(th, W / 2)] if not th.is_empty else []; tonk = i1.difference(th.buffer(.02)) if not th.is_empty else i1; sol, fs, sp = inn, Polygon(), Polygon()
        else:
            ok = i1.buffer(-W2 / 2 + .05).difference(hv.buffer(W + W2 / 2 + .3)); tonk = Polygon()              # вторая нить — только снаружи, у стопы стенка одна
            for q in parts(Polygon(p.exterior).buffer(-W - W2 / 2)):
                if ok.covers(q.exterior): r2.append(ring_pts(q.exterior))
                else: r2o += linii(LineString(q.exterior.coords).intersection(ok))
            b2 = unary_union([LineString(np.vstack([P, P[:1]])).buffer(W2 / 2 + .01) for P in r2] + [LineString(P).buffer(W2 / 2 + .01, cap_style=2) for P in r2o]); inn = pol(i1.difference(b2))
            sol = opn(inn.difference(n3.buffer(-.7)).union(inn.difference(px.buffer(-.7))), .25).buffer(.45).intersection(inn); sol = pol(sol.union(polki(k, inn))) if k >= 9 else sol; sol = unary_union([a for a in parts(sol) if a.distance(inn.boundary) < .06 or a.intersects(SLED.buffer(-1.))]) if k >= 9 else sol; sp = opn(inn.difference(pol(sol)), .4); sp = unary_union([a for a in parts(sp) if a.area > 3]); sol = pol(inn.difference(sp)); fs = Polygon()
        wd = pol(sp.intersection(zn)) if not sp.is_empty else sp; res.append(dict(p=p, i1=i1, r2=r2, r2o=r2o, inn=inn, sol=sol, fs=fs, wd=wd, bort=sp.difference(wd.buffer(.02)) if not wd.is_empty else sp, tonk=tonk))
    _g[k] = res; return res
@lru_cache(None)
def krysha(k):
    """Слой k между стенками: что сплошное под верхом, что пустое (без полок)."""
    S = L[k]['S'] if k < len(L) else Polygon()
    if S.is_empty: return S, S
    i = pol(S.buffer(-W - .2)); s = pol(opn(i.difference(cover(k, kr(k))[0].buffer(-.7)), .25)); return s, pol(i.difference(s.buffer(.02)))
@lru_cache(None)
def visit(k):
    """Где сплошное слоя k в борту легло бы в пустоту."""
    s, h = krysha(k)[0], krysha(k - 1)[1]
    if s.is_empty or h.is_empty: return Polygon()
    r = opn(pol(s.intersection(h.buffer(-.5)).difference(SLED.buffer(.2))), .25); return unary_union([a for a in parts(r) if a.area > .5])
def polki(k, inn, J=10, s=.25):
    """Полки в борту под плоской крышей: от стенок внутрь, в каждом слое на s дальше, — крыше остаётся короткий мостик (TPU длинный не держит)."""
    p = pol(inn.difference(krysha(k)[0])); r = []
    if p.is_empty: return p
    for j in range(1, J + 1):
        R = visit(k + j) if k + j < len(L) else Polygon()
        if R.is_empty: continue
        B = []                                                  # полоса поперёк борта, от стенки до стенки
        for a, sk in SEKT:
            n = 7.5 * math.cos(math.radians(a)), 7.5 * math.sin(math.radians(a)); B += [unary_union([translate(c, *n), translate(c, -n[0], -n[1])]).convex_hull.intersection(sk.buffer(.3)) for c in parts(R.intersection(sk)) if c.area > .1]
        h = opn(krysha(k + j)[1], .6); q = pol(unary_union(B).buffer(.2).intersection(p)).difference(p.buffer(-(J + 1 - j) * s)); r.append(q.difference(h.buffer(j * s)) if not h.is_empty else q)
    return pol(unary_union(r)) if r else Polygon()
def rebra(q): g = REBRA.intersection(q.buffer(.15)); return [np.array(l.coords) for l in getattr(g, 'geoms', [g]) if l.geom_type == 'LineString' and l.length > .7]
def opora(k):
    """Что напечатано в слое k подошвы — на это ложится следующий."""
    r = []
    for q in geo(k): r += [q['p'].difference(q['i1']), q['sol']] + [LineString(np.vstack([P, P[:1]])).buffer(W / 2) for P in q['r2']] + [LineString(P).buffer(W / 2) for P in q['r2o'] + rebra(q['bort'])] + [LineString(P).buffer(w / 2) for P, w in yach(k, q['wd'])]
    return unary_union(r)
def zalit(q, ang, pit=W, fn=None):
    """Строчки под углом ang; узкое место — одной нитью."""
    it = []; wide = opn(q, .4)
    for r in parts(wide): M = infill(r, pit, ang); w = matched(r, M, W, .8, 1.25) if pit < 1.05 * W else W; it += [(P, w) for P in (fn(M) if fn else M)]
    for r in parts(q.difference(wide.buffer(.02))):
        if r.area > .4: M = thin(r, W); w = matched(r, M, W, .5); it += [(P, w) for P in M]
    return it
def podoshva(k):
    """-> чёрное, красное (нить у стопы внутри борта)"""
    v0, v1, v2, vh = vel(k); ch, kr = [], []; ang = 45 if k % 2 else -45; hv = polost(k).buffer(W / 2 + .14) if Z[k] >= ZR else Polygon(); q = (Z[k - 1] - H[k - 1] / 2) * 2 * math.pi / GP / KZ; a1 = 0 if 48 <= math.degrees(q) % 180 < 138 else 90       # мостики стельки — поперёк ячеек: пролёт не больше 5 мм (по расчёту для каждой высоты)
    if L[k]['S'].is_empty: return ch, kr
    U = opora(k - 1) if k >= 9 else None
    if U is not None: shapely.prepare(U)
    for q in geo(k):
        p = q['p']; r1o = []; g = [('ring', P, W if k < 3 else W2, v1, np.ones(len(P), bool)) for P in q['r2']]
        for P, ext in rings(p, W / 2):
            r = ('ring', P, W, v0 if ext else v1, cut_ok(P, ext, k)); c = LineString(np.vstack([P, P[:1]]))
            if hv.is_empty or hv.disjoint(c): g.append(r)
            elif hv.covers(c): kr.append((p, [r]))
            else: kr.append((p, [('line', a, W, v1) for a in linii(c.intersection(hv), .8)])); r1o += [('line', a, W, v0) for a in linii(c.difference(hv), .8)]
        it = r1o + [('line', P, W2, v1) for P in q['r2o']]; sol, fs, inn = q['sol'], q['fs'], q['inn']; shapely.prepare(inn); shapely.prepare(sol); fn = (lambda M: dotyanut(M, inn, sol, U)) if U is not None else None; fb = (lambda M: dotyanut(M, inn, sol, U, far=4.5)) if U is not None else None; big_ = opn(pol(sol.intersection(zona(k))), 2.9) if k >= 3 else sol; uz = sol.difference(big_.buffer(.3)) if k >= 3 else Polygon(); sh = sol.difference(uz); st = []
        if k == 3: st = [t for a, s in KORKA for r in parts(pol(sol.intersection(s))) for t in zalit(r, a)]; sh = uz = Polygon()
        for r in parts(sh.difference(fs) if not fs.is_empty else sh): st += zalit(r, ang if k >= 3 else (45, -45, 45)[k], fn=fn)
        for r in parts(fs.intersection(sh)): st += zalit(r, a1, 1., fn)                                       # первый слой стельки — редкие нити-мостики, на них ложатся сплошные
        if not uz.is_empty:
            for a, s in SEKT: st += [t for r in parts(uz.intersection(s)) for t in zalit(r, a, fn=fb)]
            st += [t for r in parts(uz.difference(unary_union([s for _, s in SEKT]))) for t in zalit(r, ang, fn=fb)]
            if st:                                          # клинья между участками с разным углом — отдельными нитями, чтобы сверху не было ямок
                for r in parts(opn(pol(uz.difference(unary_union([LineString(P).buffer(w / 2 + .03) for P, w in st if len(P) > 1]))), .15)):
                    if r.area > .3: M = [P for P in thin(r, W) if length(P) > .8]; st += [(P, w) for w in [matched(r, M, W, .5)] for P in M]
        it += [('line', P, w, v2) for P, w in st]
        for r in parts(q['tonk']):
            if r.area > .25: it += [('line', P, w, v1) for P, w in core(r, ang) if length(P) > .7]
        za = unary_union([LineString(P).buffer(W / 2 + .12) for P, _ in st if len(P) > 1]) if st else Polygon(); wl = [('wave', P, w, v2) for P, w in yach(k, pol(q['wd'].difference(za)))] + [('wave', P, .45, v2) for P in rebra(q['bort'].difference(za))]; ch.append((p, g + it + wl))
    return ch, kr
# ---------- верх ----------
def zony(k):
    """Верх в слое k: [(контур, первое кольцо внутрь, толстое место, его середина, сплошное, сплошное вдоль, толща)]"""
    nx, md = cover(k); res = []; md = opn(md, 2.5) if not md.is_empty else md
    for p in parts(L[k]['R']):
        if p.area < .4: continue
        i1 = p.buffer(-W); th = opn(i1, .8); th = unary_union([a for a in parts(th) if a.area > 6]); inn = th.buffer(-W) if not th.is_empty else Polygon(); sol = opn(inn.difference(nx.buffer(-.7)), .25).buffer(.45).intersection(inn); sp = opn(inn.difference(sol), .4); sol = inn.difference(sp); ml = md.intersection(sol); ml = unary_union([r for r in parts(ml) if r.area > 60]); res.append((p, i1, th, inn, sol, ml, sp))
    return res
def verh(k):
    v0, v1, v2, vh = vel(k); res = []; z = Z[k] / K + f.DZ; ang = 45 if k % 2 else -45
    for p, i1, th, inn, sol, ml, tl in zony(k):
        g = [q for q in ring_(th, k, v1)] if not th.is_empty else []; g += ring_(p, k, v0, vh if 38 < z else None); it = []
        for r in parts(ml): M = infill(r, W, 90); w = matched(r, M, W, .8, 1.25); it += [('line', P, w, v2) for P in M]
        for q in parts(sol.difference(ml) if not ml.is_empty else sol): it += [('line', P, w, v2) for P, w in zalit(q, ang)]
        for r in parts(tl): it += [('line', P, w, v2) for P, w in core(r, ang, W, PIT) if length(P) > 1.2]
        rest = i1.difference(th.buffer(.02)) if not th.is_empty else i1                  # тонкая стенка: середина между двумя кольцами
        for r in parts(rest):
            if r.area > .25 and not r.buffer(-.09).is_empty: it += [('line', P, w, v1) for P, w in core(r, ang) if length(P) > .7]
        res.append((p, g + it if z < 47 else it + g))
    return res
def cvetnoe(q, k):
    v0, v1, v2, vh = vel(k); res = []; ang = 45 if k % 2 else -45
    for p in parts(q):
        if p.area < .6: continue
        g = ring_(p, k, v0); i1 = p.buffer(-W); it = []
        if g: it = [('line', P, w, v1) for r in parts(i1) if r.area > .25 for P, w in core(r, ang) if length(P) > .7]
        lines = unary_union([LineString(np.vstack([r[1], r[1][:1]])).buffer(W / 2 + .01) for r in g]) if g else Polygon()
        for r in parts(p.difference(lines).difference(i1.buffer(.05))):
            if r.area > .7 and not r.buffer(-.09).is_empty: M = thin(r, W); w = matched(r, M, W, .5); it += [('line', P, w, v1) for P in M]
        if it or g: res.append((p, it + g))
    return res
# ---------- опора из PLA в носке ----------
GAP, SHAG = .35, 4.5; OP, SVOD = {}, {}
def dyra(k): return unary_union([Polygon(r) for a in parts(L[k]['A']) for r in a.interiors if Polygon(r).area > 200]) if k >= 9 and not L[k]['A'].is_empty else Polygon()
def oporaPLA():
    """Под сводом, который положе 45°: стенки решёткой, край в GAP от свода. Две половинки — вынуть по одной. OP[слой] = (область, высота слоя PLA)"""
    P = [dyra(k) for k in range(len(L))]; top = max(k for k in range(len(L)) if not P[k].is_empty) + 1
    while top < len(L) - 1:                                 # выше выреза свод — открытая подкова: место под ним внутри её выпуклой оболочки
        a = pol(L[top]['A'].intersection(box(-90, -25, 90, 200))); q = pol(a.convex_hull.difference(a)) if not a.is_empty else a; q = unary_union([r for r in parts(q) if r.area > 60 and r.centroid.y < a.centroid.y + 6]) if not q.is_empty else q
        if q.is_empty: break
        P[top] = q; top += 1
    U = Polygon(); R = {}
    for k in range(top - 2, 8, -1):
        n = P[k].difference(P[k + 1]); w = H[k + 1] * .5; n = pol(n.buffer(-w).buffer(w + .02)) if not n.is_empty else n
        n = unary_union([q for q in parts(n) if q.area > 1.5 and q.centroid.y > 0]) if not n.is_empty else n
        if not U.is_empty: U = pol(U.buffer(-.62 * H[k]))          # вниз опора сужается под 32°: легче, а PLA такой наклон держит
        if not n.is_empty: U = pol(U.union(n.buffer(.6)).buffer(1.5).buffer(-1.5)).simplify(.02)
        r = pol(opn(pol(U.intersection(P[k].buffer(-GAP))), .8)) if not U.is_empty else U
        if not r.is_empty: R[k] = r
    h = 0.; lo = min(R) if R else 0
    for k in sorted(R):
        SVOD[k] = P[k].difference(P[k].buffer(-GAP - 1.5)); h += H[k]
        if h + (H[k + 1] if k + 1 in R else 9.) > .32: OP[k] = (R[k] if Z[k] - Z[lo] < 1.2 or len(OP) % 28 == 0 else pol(R[k].difference(box(-.5, -200, .5, 200))), h); h = 0.
def reshetka(k):
    """Стенки в одну сторону, каждый шестой слой поперёк — связывает их; в одном слое нити не пересекаются. Под сводом край каждый слой отходит на 0,6–0,7 мм, поэтому там второе кольцо: следующий слой ложится на него."""
    r = []; n = sorted(OP).index(k)
    for p in parts(OP[k][0]):
        if p.area < 3: continue
        g = [('ring', P, .45, 40., np.ones(len(P), bool)) for P, _ in rings(p, .23)]; kv = SVOD[k]; r2 = [a for P, _ in rings(p, .68) for a in linii(LineString(np.vstack([P, P[:1]])).intersection(kv), 1.5)]; g += [('line', a, .45, 40.) for a in r2]
        i = pol(p.buffer(-.42).difference(unary_union([LineString(a).buffer(.2) for a in r2]))) if r2 else p.buffer(-.42)
        g += [('line', P, .45, 50.) for q in parts(i) for P in infill(q, SHAG, 45 if n % 6 or n == 0 else -45, 1., .5) if length(P) > 1.5]; r.append((p, g))
    return r
def plan(k):
    ch, kr = podoshva(k); o = {TOOL['S']: ch, TOOL['R']: kr + verh(k), TOOL['C']: cvetnoe(L[k]['C'], k) if not L[k]['C'].is_empty else [], 1: reshetka(k) if k in OP else []}; _g.pop(k - 2, None)
    return {t: [(shapely.transform(p, bed).buffer(.05), [(a[0], bed(a[1])) + tuple(a[2:]) for a in g]) for p, g in v if g] for t, v in o.items() if any(g for _, g in v)}
PRI = ((90., 46.), (206., 128.))                             # ближний к башне бок: сюда по очереди прилетает сопло с башни
def emit(o, G, cel=None):
    """Участки одного цвета: ближайший следующий; внутри участка порядок сохранён, незамкнутые — с любого конца."""
    G = list(G)
    while G:
        T_ = cel if cel is not None else (o.x, o.y); cel = None; i = min(range(len(G)), key=lambda j: min(((q[1] - T_) ** 2).sum(1).min() for q in G[j][1][:1])); o.ins, g = G.pop(i); shapely.prepare(o.ins); ref = [T_]; A = [q for q in g if q[0] != 'ring']; first_rings = g[0][0] == 'ring'
        def lines(Q):
            Q = list(Q)
            while Q:
                e = np.array([[q[1][0], q[1][-1]] for q in Q]); tx, ty = ref.pop() if ref else (o.x, o.y); d = np.hypot(e[..., 0] - tx, e[..., 1] - ty).min(1); q = Q.pop(int(d.argmin())); P = q[1]
                if math.hypot(P[-1][0] - o.x, P[-1][1] - o.y) < math.hypot(P[0][0] - o.x, P[0][1] - o.y): P = P[::-1]
                o.ext(P, q[2], q[3], wipe=3. if length(P) > 4 else 0)
        def ring(q):
            P, ok = q[1], q[4]; tx, ty = ref.pop() if ref else (o.x, o.y); d = (P[:, 0] - tx) ** 2 + (P[:, 1] - ty) ** 2; d = np.where(ok, d, d + 1e6); i = int(d.argmin()); Q = np.vstack([roll(P, i), P[i:i + 1]]); e = np.hypot(*(Q[-1] - Q[-2]))
            if e > .3: Q[-1] += (Q[-2] - Q[-1]) * .22 / e
            o.ext(Q, q[2], q[3], wipe=5.)
        R = [q for q in g if q[0] == 'ring']
        if first_rings: [ring(q) for q in R]; lines([q for q in A if q[0] == 'line']); lines([q for q in A if q[0] == 'wave'])
        else: lines(A); [ring(q) for q in R]
    o.ins = None
def seq(cur, need, nxt):
    r = [cur] if cur in need else []; rest = [t for t in (0, 2, 3) if t in need and t not in r]; last = [t for t in rest if t in nxt][-1:]; return r + [t for t in rest if t not in last] + last
TWR = (212., 34.); LIN = (190., 10.8)                        # башня и линии прочистки — в свободном углу
def obduv(k, z):
    """Обдув TPU: сильный только там, где нити идут по воздуху (ячейки подошвы), стенки верха — около 30 %.
    Было 180 и 230 из 255: с таким обдувом сумочка порвалась в руках по слоям (24.12.2026)."""
    return 0 if k == 0 else 120 if z < 16 else 75 if z < 88 else 100
def main(fn):
    global L, PLAN
    import pickle
    if os.environ.get('IZ'): _, _, L = pickle.load(open(os.environ['IZ'], 'rb'))                              # готовые слои — чтобы не считать форму заново
    else: L, cut = sloi.gotovo()
    lo, hi = center()
    if os.environ.get('SLOI'): pickle.dump((Z[:len(L)], H[:len(L)], L), open(os.environ['SLOI'], 'wb')); print('на столе X %.1f…%.1f Y %.1f…%.1f, слоёв %d, верх %.2f' % (lo[0], hi[0], lo[1], hi[1], len(L), Z[len(L) - 1]))
    tb = box(TWR[0] - 9.5, TWR[1] - 9.5, TWR[0] + 25.5, TWR[1] + 26.5); lb = box(LIN[0] - 1, LIN[1] - 1, LIN[0] + 46, LIN[1] + 14.4); fp = unary_union([shapely.transform(p, bed) for l in L[::5] for p in parts(l['A'])]); print('до башни %.1f мм, до линий прочистки %.1f мм' % (fp.distance(tb), fp.distance(lb)))
    with get_context('fork').Pool(4) as p: navershiya(p)
    oporaPLA(); print('опора PLA: слоёв %d, z %.1f…%.1f' % (len(OP), Z[min(OP)], Z[max(OP)]))
    with get_context('fork').Pool(4) as p: PL = p.map(plan, range(len(L)), chunksize=3)
    PLAN = PL; o = Out(0); tw = Tower(*TWR); need = [set(q) - {1} for q in PL]; lastch = max(k for k in range(1, len(PL)) if len(need[k]) > 1 or need[k] != need[k - 1])
    o.layer(.3, .3); o.blow(0); first_lines(o, [1, 3, 2, 0], *LIN); tw.shire(0.); tw.pad(o)
    for k in range(len(PL)):
        if k: o.layer(Z[k], H[k])
        z = Z[k] / K; o.blow(obduv(k, z)); order = seq(o.T, need[k], need[k + 1] if k + 1 < len(PL) else set()); n = sum(1 for a, b in zip([o.T] + order, order) if a != b); hp = OP[k][1] if 1 in PL[k] else 0
        T = sum(length(q[1]) / min(q[3], puti.QMAX / q[2] / H[k]) for t in order for _, g in PL[k][t] for q in g) + n * 10; o.slow = 1. if T > 16 else max(.3, T / 16); i = 0
        if k == 0: o.slow = .72
        if n == 0 and 0 < k <= lastch: tw.part(o, 0, 1)
        for t in order:
            cel = None
            if t != o.T: change(o, tw, t, i, n); i += 1; u = (len(o.chg) * .618034) % 1; cel = tuple(PRI[0][q] + (PRI[1][q] - PRI[0][q]) * u for q in (0, 1))
            emit(o, PL[k][t], cel)
        if hp: change(o, tw, 1, 0, 0); o.h = hp; o.w(';H%.3f' % hp); emit(o, PL[k][1]); o.h = H[k]
    o.retract(); return o, finish(o, fn, SLOT, int(o.t))
if __name__ == '__main__':
    fn = sys.argv[1] if len(sys.argv) > 1 else 'Slipon3_%s_%s_1ch_2PLA_3kr_4sin.gcode' % ('levyi' if LEV else 'pravyi', ('%g' % (f.STOPA / 10)).replace('.', '_'))
    o, g = main(fn); import vremya; T, tc = vremya.est(fn); s = sum(T.values()) + 9. * tc + 60; o.t = s; finish(o, fn, SLOT, int(s))         # в шапке — честное время с разгонами
    v = lambda n, t: sum(length(q[1]) * q[2] * H[k] for k, q in t if q[0] == n) / 1000
    for t, nm in ((0, 'чёрный'), (2, 'красный'), (3, 'синий'), (1, 'опора PLA')): q = [(k, a) for k, l in enumerate(PLAN) for _, g_ in l.get(t, ()) for a in g_]; print(nm, 'см³: кольца %.1f, строчки %.1f, ячейки %.1f' % (v('ring', q), v('line', q), v('wave', q)))
    print('смен', len(o.chg), 'время %.1f ч' % (s / 3600), {a: round(b / 60) for a, b in T.items()}, 'граммы ч/к/с/PLA', [round(g[i], 1) for i in (0, 2, 3, 1)], 'всего %.0f' % sum(g), 'МБ %.1f' % (os.path.getsize(fn) / 1e6))
