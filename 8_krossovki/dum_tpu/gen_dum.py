"""Шлёпанец «Доктор Дум», 4 цвета TPU, одной деталью, без опор: python3 gen_dum.py [выход.gcode]; детский 20 см — STOPA=200 впереди.
Слоты: 1 красный, 2 чёрный, 3 зелёный, 4 белый — все TPU (как было заправлено 22.12)."""
import sys, math, os, numpy as np, shapely
from multiprocessing import get_context
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
import forma as f, sloi, puti
from sloi import parts, opn, Z, H, K
from puti import W, ring_pts, roll, rings, infill, core, thin, matched, waves, length, Out, Tower, change, first_lines, finish
RED, BLK, GRN, WHT = 0, 1, 2, 3; TOOL = {'S': BLK, 'K': BLK, 'G': GRN, 'W': WHT, 'R': RED}
UG = math.radians(-45); CA, SA = math.cos(UG), math.sin(UG)                         # носок смотрит в правый дальний угол
VO, VI, VF = 24., 27., 27.                                                         # наружная нить, внутренние, заливка (мм/с), сверху ещё предел подачи
PIT = .95                                                                           # змейка внутри стенок верха: через нить
S_WAVE = 4.7                                                                       # шаг волн внутри подошвы
L = []
def bed(P): P = np.asarray(P, float); return np.c_[P[:, 0] * CA - P[:, 1] * SA + CX, P[:, 0] * SA + P[:, 1] * CA + CY]
def center():
    global CX, CY
    CX = CY = 0.; B = np.vstack([bed(np.array(p.exterior.coords)) for l in L[::6] if 'S' in l for p in parts(l['S'])]); CX, CY = 128. - (B.min(0) + B.max(0)) / 2; return B.min(0) + (CX, CY), B.max(0) + (CX, CY)
def loops(p, n, k, up):
    """n колец от края: внутренние раньше наружного; у каждого — вершины, где можно спрятать начало нити."""
    out = []
    for i in range(n - 1, -1, -1):
        for P, ext in rings(p, (i + .5) * W):
            z = (Z[k] - H[k] / 2) / K
            if up: d = f.depth(P[:, 0] / K, P[:, 1] / K, np.full(len(P), z)); ok = d < max(.9 * (i + 1) / K, d.min() + .15)        # верх обуви: начало изнутри
            elif ext: d = -f.SDC(P[:, 0] / K, P[:, 1] / K)[0]; ok = d < np.percentile(d, 12) + .1                                   # низ: начало в глубине между пластинами
            else: ok = np.ones(len(P), bool)
            out.append(('ring', P, W, VO if i == 0 else VI, ok))
    return out
def area_small(p): return p.buffer(-(1.5 * W + .12)).is_empty
def near(k):
    """Что закрыто и сверху, и снизу соседними слоями."""
    a = lambda j: unary_union([L[j][c] for c in 'SU' if c in L[j]]) if 0 <= j < len(L) else Polygon()
    return a(k + 1).intersection(a(k - 1))
def region(q, k, n, ang, up=True):
    """Участок верха: серединка змейкой, потом кольца изнутри наружу. -> [[пути участка]]"""
    res = []
    for p in parts(q):
        if p.area < .5: continue
        m = n
        while m > 1 and p.buffer(-(m - .1) * W).is_empty: m -= 1
        ob = opn(p, W * .52); g = loops(p, m, k, up); lines = unary_union([LineString(np.vstack([r[1], r[1][:1]])).buffer(W / 2 + .01) for r in g]) if g else Polygon(); inn = p.buffer(-m * W); it = []
        if up is True and not inn.is_empty:                                           # где видно сверху или висит снизу — сплошь, в толще (нос, брови) — реже
            op = opn(inn.difference(near(k)), .22).buffer(.6).intersection(inn); op = unary_union([q for q in parts(op) if q.area > 1.]); rest = inn.difference(op) if not op.is_empty else inn; deep = opn(rest.buffer(-1.6), 1.); rest = rest.difference(deep) if deep.area > 6 else rest
            it = [('line', P, w, VF) for q, pt in ((op, W), (rest, PIT), (deep if deep.area > 6 else Polygon(), 2 * PIT)) if not q.is_empty for P, w in core(q, ang, W, pt) if length(P) > 1.5]
        elif not inn.is_empty: it = [('line', P, w, VF) for P, w in core(inn, ang)]
        for r in parts(p.difference(lines).difference(inn.buffer(.05))):              # узкие места, куда кольцо не вошло
            if r.area > .9 and not r.buffer(-.09).is_empty: M = thin(r, W); w = matched(r, M, W, .5); it += [('line', P, w, VI) for P in M]
        if it or g: res.append((p, it + g))
    return res
def zony(k):
    """Подошва в слое k: [(контур, внутри колец, сплошное, вторая сверху стелька, волны)]"""
    S = L[k]['S']; n = 3 if H[k] > .28 else 4; res = []; nx = S; mid = Polygon()
    for j in range(1, n + 1):
        n0 = nx; nx = nx.intersection(L[k + j]['S']) if k + j < len(L) and 'S' in L[k + j] else Polygon()
        if j == 2 and k >= 3: mid = opn(n0.difference(nx), 2.5)                              # второй сверху слой стельки — вдоль стопы, крест-накрест с соседними
    px = S
    if 3 <= k < 3 + sloi.NT:
        for j in range(1, 4): px = px.intersection(L[k - j]['S'])                      # над канавками протектора — тоже 3 сплошных слоя
    for p in parts(S):
        if p.area < 2: continue
        inn = p.buffer(-2 * W); sol = inn if k < 3 else opn(inn.difference(nx.buffer(-.7)).union(inn.difference(px.buffer(-.7))), .25).buffer(.45).intersection(inn); sp = opn(inn.difference(sol), .4); sol = inn.difference(sp)
        ml = mid.intersection(sol); ml = unary_union([r for r in parts(ml) if r.area > 60]); res.append((p, inn, sol, ml, sp))
    return res
def dotyanut(M, inn, sol, prev, top=1.7):
    """Концы строчек стельки, которые заканчиваются дальше top мм от опоры, — до следующей волны или борта: разворот нити не висит."""
    U = unary_union([p.difference(i).union(s) for p, i, s, _, _ in prev]).buffer(.12); shapely.prepare(U); shapely.prepare(inn); shapely.prepare(sol); out = []; st = np.arange(0, top + .01, .17); far = np.arange(.3, S_WAVE + .8, .1)
    wave = lambda x, y: (x - puti.volna(y)) / S_WAVE - .5                                  # целое — точно на волне
    for P in M:
        P = np.array(P); i = np.arange(len(P)); q = P[i ^ 1]; d = np.sign(P[:, 0] - q[:, 0]); ln = np.abs(P[:, 0] - q[:, 0]); X = P[:, :1] - d[:, None] * np.minimum(st, ln[:, None]); Y = np.repeat(P[:, 1:], len(st), 1)
        w = wave(X, Y); held = shapely.contains_xy(U, X, Y) | (np.abs(w - np.round(w)) * S_WAVE < .3); E = P.copy(); cut = [0]
        for j in np.where(~held.any(1))[0]:
            x, y = P[j]; xs = x + d[j] * far; w = wave(xs, y); on = np.abs(w - np.round(w)) * S_WAVE < .36; stop = on | ~shapely.contains_xy(inn, xs, np.full(len(xs), y)) | shapely.contains_xy(sol, xs, np.full(len(xs), y))
            if stop.any(): E[j, 0] = xs[max(0, int(stop.argmax()) - (0 if on[stop.argmax()] else 2))]
        for j in range(2, len(E), 2):
            if abs(E[j, 0] - E[j - 1, 0]) > 1.7: cut.append(j)                              # соседние концы разошлись — перемычку по воздуху не тянуть
        out += [E[a:b] for a, b in zip(cut, cut[1:] + [len(E)])]
    return out
def sole(k):
    res = []; prev = zony(k - 1) if k >= 3 else []
    for p, inn, sol, ml, sp in zony(k):
        g = loops(p, 2, k, False); inn_ = max(parts(inn), key=lambda a: a.area) if parts(inn) else p; it = []
        for r in parts(ml): M = infill(r, W, 90); w = matched(r, M, W, .8, 1.25); it += [('line', P, w, VF) for P in M]
        for q in parts(sol.difference(ml) if not ml.is_empty else sol):
            wide = opn(q, .4)
            for r in parts(wide):                                                       # строчки поперёк волн; узкая полоса у пятки и носка — поперёк борта
                x0, y0, x1, y1 = r.bounds; a = (45, -45, 45)[k] if k < 3 else 90 if x1 - x0 > 2 * (y1 - y0) and r.buffer(-2.2).is_empty else 0
                M = infill(r, W, a); w = matched(r, M, W, .8, 1.25); it += [('line', P, w, VF) for P in (dotyanut(M, inn, sol, prev) if k >= 3 and a == 0 else M)]
            for r in parts(q.difference(wide.buffer(.02))):
                if r.area > .4: M = thin(r, W); w = matched(r, M, W, .5); it += [('line', P, w, VI) for P in M]
        res.append((p, g + it + [('wave', P, .45, VF) for P in waves(sp, S_WAVE, inn_)]))
    return res
def plan(k):
    l = L[k]; o = {}; ang = 45 if k % 2 else -45
    if 'S' in l: o.setdefault(BLK, []).extend(sole(k))
    for n, m in (('G', 1), ('W', 2), ('K', 1), ('R', 1)):
        if n in l: o.setdefault(TOOL[n], []).extend(region(l[n], k, m, ang, True if n in 'GW' else 1))
    return {t: [(shapely.transform(p, bed).buffer(.05), [(a[0], bed(a[1])) + tuple(a[2:]) for a in g]) for p, g in v if g] for t, v in o.items() if v}
def emit(o, G):
    """Участки одного цвета: ближайший следующий; внутри участка порядок сохранён, незамкнутые — с любого конца."""
    G = list(G)
    while G:
        i = min(range(len(G)), key=lambda j: min(((q[1] - (o.x, o.y)) ** 2).sum(1).min() for q in G[j][1][:1])); o.ins, g = G.pop(i); shapely.prepare(o.ins); A = [q for q in g if q[0] != 'ring']; first_rings = g[0][0] == 'ring'
        def lines(Q):
            Q = list(Q)
            while Q:
                j = min(range(len(Q)), key=lambda j: min(math.hypot(Q[j][1][0][0] - o.x, Q[j][1][0][1] - o.y), math.hypot(Q[j][1][-1][0] - o.x, Q[j][1][-1][1] - o.y))); q = Q.pop(j); P = q[1]
                if math.hypot(P[-1][0] - o.x, P[-1][1] - o.y) < math.hypot(P[0][0] - o.x, P[0][1] - o.y): P = P[::-1]
                o.ext(P, q[2], q[3], wipe=3. if length(P) > 4 else 0)
        def ring(q):
            P, ok = q[1], q[4]; d = (P[:, 0] - o.x) ** 2 + (P[:, 1] - o.y) ** 2; d[~ok] += 1e6; i = int(d.argmin()); Q = np.vstack([roll(P, i), P[i:i + 1]]); e = np.hypot(*(Q[-1] - Q[-2]))
            if e > .3: Q[-1] += (Q[-2] - Q[-1]) * .22 / e
            o.ext(Q, q[2], q[3], wipe=5.)
        R = [q for q in g if q[0] == 'ring']
        if first_rings: [ring(q) for q in R]; lines([q for q in A if q[0] == 'line']); lines([q for q in A if q[0] == 'wave'])
        else: lines(A); [ring(q) for q in R]
    o.ins = None
def seq(cur, need, nxt):
    """Порядок цветов слоя: начать с заправленного, закончить тем, что нужен дальше."""
    r = [cur] if cur in need else []; rest = [t for t in (BLK, WHT, GRN, RED) if t in need and t not in r]
    last = [t for t in rest if t in nxt]; last = last[-1:] if len(rest) > 0 else []
    return r + [t for t in rest if t not in last] + last
def main(fn):
    global L
    L = sloi.every(); lo, hi = center(); print('на столе X %.1f…%.1f Y %.1f…%.1f, слоёв %d, верх %.2f' % (lo[0], hi[0], lo[1], hi[1], len(L), Z[len(L) - 1]))
    with get_context('fork').Pool(4) as p: PL = p.map(plan, range(len(L)), chunksize=3)
    global PLAN; PLAN = PL
    o = Out(BLK); tw = Tower(*TWR); need = [set(q) for q in PL]; lastch = max(k for k in range(1, len(PL)) if len(need[k]) > 1 or need[k] != need[k - 1])
    o.layer(.3, .3); o.blow(0); first_lines(o, [RED, GRN, WHT, BLK], *LIN); tw.pad(o)
    for k in range(len(PL)):
        if k: o.layer(Z[k], H[k])
        z = Z[k]; o.blow(0 if k == 0 else 120 if z < 6 * K else 180)
        order = seq(o.T, need[k], need[k + 1] if k + 1 < len(PL) else set()); n = sum(1 for a, b in zip([o.T] + order, order) if a != b)
        T = sum(length(q[1]) / min(q[3], puti.QMAX / q[2] / H[k]) for t in order for _, g in PL[k][t] for q in g) + n * 10; o.slow = 1. if T > 14 else max(.3, T / 14)
        if k == 0: o.slow = .72
        i = 0
        if n == 0 and 0 < k <= lastch: tw.part(o, 0, 1)
        for t in order:
            if t != o.T: change(o, tw, t, i, n); i += 1
            emit(o, PL[k][t])
    o.retract(); puti_sec = int(o.t); g = finish(o, fn, 'slot1 red TPU, slot2 black TPU, slot3 green TPU, slot4 white TPU', puti_sec); return o, g
TWR = (214., 36.); LIN = (196., 15.)                                               # башня и линии первой прочистки — в свободном углу
if __name__ == '__main__':
    fn = sys.argv[1] if len(sys.argv) > 1 else 'Shlepanec_DUM_%s_1kr_2ch_3zel_4bel_TPU.gcode' % ('%g' % (f.STOPA / 10)).replace('.', '_')
    o, g = main(fn); import vremya; T, tc = vremya.est(fn); s = sum(T.values()) + 9. * tc + 60
    v = lambda n, t: sum(length(q[1]) * q[2] * H[k] for k, q in t if q[0] == n) / 1000
    for t, nm in ((BLK, 'чёрный'), (GRN, 'зелёный'), (WHT, 'белый')): q = [(k, a) for k, l in enumerate(PLAN) for _, g_ in l.get(t, ()) for a in g_]; print(nm, 'см³: кольца %.1f, змейка %.1f, волны %.1f' % (v('ring', q), v('line', q), v('wave', q)))
    print('смен', len(o.chg), 'оценка внутри %.1f ч' % (o.t / 3600), 'по модели движения %.1f ч' % (s / 3600), {a: round(b / 60) for a, b in T.items()}, 'граммы кр/чёрн/зел/бел', [round(x, 1) for x in g], 'всего %.0f' % sum(g), 'МБ %.1f' % (os.path.getsize(fn) / 1e6))
