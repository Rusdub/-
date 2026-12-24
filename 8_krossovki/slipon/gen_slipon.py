"""Слипон из TPU одной деталью, без опор: python3 gen_slipon.py [выход.gcode]; LEV=1 — левый, STOPA=200 — другой размер.
Слоты: 1 чёрный (подошва и верх), 3 белый (косы, шнур), 4 синий (молнии, бусина, звезда). Слот 2 свободен."""
import sys, math, os, numpy as np, shapely
from multiprocessing import get_context
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
import uzor as f, sloi, puti
from sloi import parts, opn, Z, H, K
from puti import W, ring_pts, roll, rings, infill, core, thin, matched, waves, length, Out, Tower, change, first_lines, finish
LEV = os.environ.get('LEV') == '1'; TOOL = {'G': 0, 'W': 2, 'B': 3}; NAME = {0: 'black TPU', 2: 'white TPU', 3: 'blue TPU'}
SLOT = 'slot1 black TPU, slot3 white TPU, slot4 blue TPU (slot2 not used)'
UG = math.radians(-45); CA, SA = math.cos(UG), math.sin(UG); CX = CY = 0.
S_WAVE = 4.7; PIT = .95                                     # шаг волн в подошве; змейка в толще
L = []
def bed(P): P = np.asarray(P, float); x = -P[:, 0] if LEV else P[:, 0]; return np.c_[x * CA - P[:, 1] * SA + CX, x * SA + P[:, 1] * CA + CY]
def center():
    global CX, CY
    CX = CY = 0.; B = np.vstack([bed(np.array(p.exterior.coords)) for l in L[::5] for p in parts(l['A'])]); CX, CY = 128. - (B.min(0) + B.max(0)) / 2; return B.min(0) + (CX, CY), B.max(0) + (CX, CY)
def vel(k): return (24., 27., 27., 22.) if H[k] > .25 else (28., 36., 36., 24.) if H[k] > .19 else (34., 46., 46., 24.)     # наружная, внутренние, заливка, край свода
def cut_ok(P, ext, k):
    """Вершины, где можно спрятать начало нити: внутри обуви или в глубине рисунка."""
    x, y, z = P[:, 0] / K, P[:, 1] / K, (Z[k] - H[k] / 2) / K
    if z < 47: 
        if not ext: return np.ones(len(P), bool)
        d = -f.SDC(x, y)[0]
    else: d = f.inner(x, y, np.full(len(P), z))
    return d < max(np.percentile(d, 12) + .1, d.min() + .15)
def ring_(p, k, v, vh=None):
    r = []
    for P, ext in rings(p, W / 2): r.append(('ring', P, W, vh if (vh and not ext) else v, cut_ok(P, ext, k)))
    return r
def cover(k):
    """Что закрыто сверху ближайшими слоями и что лежит на сплошном снизу."""
    n = 3 if H[k] > .25 else 4 if H[k] > .19 else 5; nx = L[k + 1]['A'] if k + 1 < len(L) else Polygon(); n1 = nx; q = 'A' if L[k]['S'].is_empty else 'G'      # над волнами белое ложится на чёрную корку, а не на просветы
    if k + 1 < len(L): nx = L[k + 1][q]
    for j in range(2, n + 1): nx = nx.intersection(L[k + j][q]) if k + j < len(L) else Polygon()
    n2 = n1.intersection(L[k + 2]['A']) if k + 2 < len(L) else Polygon(); return nx, n1.difference(n2) if k >= 3 else Polygon()
def dotyanut(M, inn, sol, prev, top=1.7):
    """Концы строчек стельки, которые заканчиваются дальше top мм от опоры, — до следующей волны или борта: разворот нити не висит."""
    U = prev.buffer(.12); shapely.prepare(U); shapely.prepare(inn); shapely.prepare(sol); out = []; st = np.arange(0, top + .01, .17); far = np.arange(.3, S_WAVE + .8, .1); wave = lambda x, y: (x - puti.volna(y)) / S_WAVE - .5
    for P in M:
        P = np.array(P); i = np.arange(len(P)); q = P[i ^ 1]; d = np.sign(P[:, 0] - q[:, 0]); ln = np.abs(P[:, 0] - q[:, 0]); X = P[:, :1] - d[:, None] * np.minimum(st, ln[:, None]); Y = np.repeat(P[:, 1:], len(st), 1); w = wave(X, Y); held = shapely.contains_xy(U, X, Y) | (np.abs(w - np.round(w)) * S_WAVE < .3); E = P.copy(); cut = [0]
        for j in np.where(~held.any(1))[0]:
            x, y = P[j]; xs = x + d[j] * far; w = wave(xs, y); on = np.abs(w - np.round(w)) * S_WAVE < .36; stop = on | ~shapely.contains_xy(inn, xs, np.full(len(xs), y)) | shapely.contains_xy(sol, xs, np.full(len(xs), y))
            if stop.any(): E[j, 0] = xs[max(0, int(stop.argmax()) - (0 if on[stop.argmax()] else 2))]
        for j in range(2, len(E), 2):
            if abs(E[j, 0] - E[j - 1, 0]) > 1.7: cut.append(j)
        out += [E[a:b] for a, b in zip(cut, cut[1:] + [len(E)])]
    return out
def zony(k):
    """Основа слоя: [(контур, первое кольцо внутрь, толстое место, его середина, сплошное, сплошное вдоль, волны, толща верха)]"""
    q = L[k]['G']; S = L[k]['S']; nx, md = cover(k); px = q; res = []
    if 3 <= k < 9:
        for j in range(1, 4): px = px.intersection(L[k - j]['A'])        # над канавками протектора — сплошь
    md = opn(md, 2.5) if not md.is_empty else md
    for p in parts(q):
        if p.area < .4: continue
        i1 = p.buffer(-W); th = opn(i1, .8); th = unary_union([a for a in parts(th) if a.area > 6]); inn = th.buffer(-W) if not th.is_empty else Polygon()
        sol = inn if k < 3 else opn(inn.difference(nx.buffer(-.7)).union(inn.difference(px.buffer(-.7))), .25).buffer(.45).intersection(inn); sp = opn(inn.difference(sol), .4); wv = opn(sp.intersection(S), .5) if not S.is_empty else Polygon(); wv = unary_union([a for a in parts(wv) if a.area > 12]); sol = inn.difference(sp) if k < 3 else inn.difference(sp)
        ml = md.intersection(sol); ml = unary_union([r for r in parts(ml) if r.area > 60]); res.append((p, i1, th, inn, sol, ml, wv, sp.difference(wv.buffer(.02)) if not wv.is_empty else sp))
    return res
def osnova(k):
    v0, v1, v2, vh = vel(k); res = []; z = Z[k] / K; prev = unary_union([a.difference(b).union(c).union(d) for a, _, _, b, c, _, _, d in zony(k - 1)]) if 3 <= k and z < 47 else Polygon(); ang = 45 if k % 2 else -45
    for p, i1, th, inn, sol, ml, wv, tl in zony(k):
        g = [q for q in ring_(th, k, v1)] if not th.is_empty else []; g += ring_(p, k, v0, vh if 38 < z else None); it = []; big_ = max(parts(inn), key=lambda a: a.area) if parts(inn) else p
        for r in parts(ml): M = infill(r, W, 90); w = matched(r, M, W, .8, 1.25); it += [('line', P, w, v2) for P in M]
        for q in parts(sol.difference(ml) if not ml.is_empty else sol):
            wide = opn(q, .4)
            for r in parts(wide):
                x0, y0, x1, y1 = r.bounds; a = (45, -45, 45)[k] if k < 3 else ang if z > 47 else 90 if x1 - x0 > 2 * (y1 - y0) and r.buffer(-2.2).is_empty else 0; M = infill(r, W, a); w = matched(r, M, W, .8, 1.25); it += [('line', P, w, v2) for P in (dotyanut(M, inn, sol, prev) if k >= 3 and a == 0 else M)]
            for r in parts(q.difference(wide.buffer(.02))):
                if r.area > .4: M = thin(r, W); w = matched(r, M, W, .5); it += [('line', P, w, v1) for P in M]
        for r in parts(tl): it += [('line', P, w, v2) for P, w in core(r, ang, W, PIT) if length(P) > 1.2]
        rest = i1.difference(th.buffer(.02)) if not th.is_empty else i1                  # тонкая стенка: середина между двумя кольцами
        for r in parts(rest):
            if r.area > .25: it += [('line', P, w, v1) for P, w in core(r, ang) if length(P) > .7]
        wl = [('wave', P, .45, v2) for P in waves(wv, S_WAVE, big_)] if not wv.is_empty else []
        res.append((p, g + it + wl if z < 47 else it + g))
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
def plan(k):
    o = {TOOL['G']: osnova(k)}
    for n in 'WB':
        if not L[k][n].is_empty: o.setdefault(TOOL[n], []).extend(cvetnoe(L[k][n], k))
    return {t: [(shapely.transform(p, bed).buffer(.05), [(a[0], bed(a[1])) + tuple(a[2:]) for a in g]) for p, g in v if g] for t, v in o.items() if any(g for _, g in v)}
def emit(o, G):
    """Участки одного цвета: ближайший следующий; внутри участка порядок сохранён, незамкнутые — с любого конца."""
    G = list(G)
    while G:
        i = min(range(len(G)), key=lambda j: min(((q[1] - (o.x, o.y)) ** 2).sum(1).min() for q in G[j][1][:1])); o.ins, g = G.pop(i); shapely.prepare(o.ins); A = [q for q in g if q[0] != 'ring']; first_rings = g[0][0] == 'ring'
        def lines(Q):
            Q = list(Q)
            while Q:
                e = np.array([[q[1][0], q[1][-1]] for q in Q]); d = np.hypot(e[..., 0] - o.x, e[..., 1] - o.y).min(1); q = Q.pop(int(d.argmin())); P = q[1]
                if math.hypot(P[-1][0] - o.x, P[-1][1] - o.y) < math.hypot(P[0][0] - o.x, P[0][1] - o.y): P = P[::-1]
                o.ext(P, q[2], q[3], wipe=3. if length(P) > 4 else 0)
        def ring(q):
            P, ok = q[1], q[4]; d = (P[:, 0] - o.x) ** 2 + (P[:, 1] - o.y) ** 2; d = np.where(ok, d, d + 1e6); i = int(d.argmin()); Q = np.vstack([roll(P, i), P[i:i + 1]]); e = np.hypot(*(Q[-1] - Q[-2]))
            if e > .3: Q[-1] += (Q[-2] - Q[-1]) * .22 / e
            o.ext(Q, q[2], q[3], wipe=5.)
        R = [q for q in g if q[0] == 'ring']
        if first_rings: [ring(q) for q in R]; lines([q for q in A if q[0] == 'line']); lines([q for q in A if q[0] == 'wave'])
        else: lines(A); [ring(q) for q in R]
    o.ins = None
def seq(cur, need, nxt):
    r = [cur] if cur in need else []; rest = [t for t in (0, 2, 3) if t in need and t not in r]; last = [t for t in rest if t in nxt][-1:]; return r + [t for t in rest if t not in last] + last
TWR = (212., 34.); LIN = (190., 15.2)                        # башня и линии прочистки — в свободном углу
def main(fn):
    global L, PLAN
    L, cut = sloi.gotovo(); lo, hi = center()
    if os.environ.get('SLOI'): import pickle; pickle.dump((Z[:len(L)], H[:len(L)], L), open(os.environ['SLOI'], 'wb')); print('на столе X %.1f…%.1f Y %.1f…%.1f, слоёв %d, верх %.2f' % (lo[0], hi[0], lo[1], hi[1], len(L), Z[len(L) - 1]))
    tb = box(TWR[0] - 9.5, TWR[1] - 9.5, TWR[0] + 25.5, TWR[1] + 26.5); lb = box(LIN[0] - 1, LIN[1] - 1, LIN[0] + 46, LIN[1] + 11); fp = unary_union([shapely.transform(p, bed) for l in L[::5] for p in parts(l['A'])]); print('до башни %.1f мм, до линий прочистки %.1f мм' % (fp.distance(tb), fp.distance(lb)))
    with get_context('fork').Pool(4) as p: PL = p.map(plan, range(len(L)), chunksize=3)
    PLAN = PL; o = Out(0); tw = Tower(*TWR); need = [set(q) for q in PL]; lastch = max(k for k in range(1, len(PL)) if len(need[k]) > 1 or need[k] != need[k - 1])
    o.layer(.3, .3); o.blow(0); first_lines(o, [3, 2, 0], *LIN); tw.shire(0.); tw.pad(o)
    for k in range(len(PL)):
        if k: o.layer(Z[k], H[k])
        z = Z[k] / K; o.blow(0 if k == 0 else 120 if z < 6 else 180 if z < 36 else 230); order = seq(o.T, need[k], need[k + 1] if k + 1 < len(PL) else set()); n = sum(1 for a, b in zip([o.T] + order, order) if a != b)
        T = sum(length(q[1]) / min(q[3], puti.QMAX / q[2] / H[k]) for t in order for _, g in PL[k][t] for q in g) + n * 10; o.slow = 1. if T > 16 else max(.3, T / 16); i = 0
        if k == 0: o.slow = .72
        if n == 0 and 0 < k <= lastch: tw.part(o, 0, 1)
        for t in order:
            if t != o.T: change(o, tw, t, i, n); i += 1
            emit(o, PL[k][t])
    o.retract(); return o, finish(o, fn, SLOT, int(o.t))
if __name__ == '__main__':
    fn = sys.argv[1] if len(sys.argv) > 1 else 'Slipon_%s_%s_1ch_3bel_4sin_TPU.gcode' % ('levyi' if LEV else 'pravyi', ('%g' % (f.STOPA / 10)).replace('.', '_'))
    o, g = main(fn); import vremya; T, tc = vremya.est(fn); s = sum(T.values()) + 9. * tc + 60; o.t = s; finish(o, fn, SLOT, int(s))         # в шапке — честное время с разгонами
    v = lambda n, t: sum(length(q[1]) * q[2] * H[k] for k, q in t if q[0] == n) / 1000
    for t, nm in ((0, 'чёрный'), (2, 'белый'), (3, 'синий')): q = [(k, a) for k, l in enumerate(PLAN) for _, g_ in l.get(t, ()) for a in g_]; print(nm, 'см³: кольца %.1f, строчки %.1f, волны %.1f' % (v('ring', q), v('line', q), v('wave', q)))
    print('смен', len(o.chg), 'время %.1f ч' % (s / 3600), {a: round(b / 60) for a, b in T.items()}, 'граммы ч/б/с', [round(g[i], 1) for i in (0, 2, 3)], 'всего %.0f' % sum(g), 'МБ %.1f' % (os.path.getsize(fn) / 1e6))
