"""Сумочка «Щелкунчик»: общее для обеих печатей — решётка бусин, контур, пути, вывод G-code со сменой головок и башней.
Размер: без ничего — 19 см; SUMKA=255 перед командой — 25,5 см под телефон Pova 6 в чехле (файлы в razmer_255/)."""
import json, math, os, numpy as np
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union, polygonize
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__))
BIG = os.environ.get('SUMKA') == '255' # SUMKA=255 — большая, 25,5 см, под телефон; иначе 19 см
U, R = (5.055, 3.575) if BIG else (3.75, 2.65)          # шаг решётки и радиус бусины: соседи касаются
QL = 3.75 / U                          # замки и ушки у обоих размеров одинаковы в миллиметрах
W, T = 0.5, 1.0                        # нить стенки, толщина стенки в две нити
FLOW, TEMP, IDLE, BED = 1.03, 240, 200, 80
X0, YT = (84.0 if BIG else 128.0), 128 + 24.5 * U         # середина и ряд −10
NR = 108 if BIG else 104               # слоёв борта по 0,3 мм
DC = .35 if BIG else .65               # середина бусин над полотном
K_, R_, W_, G_ = 0, 1, 2, 3            # слоты 1–4: чёрный, красный, белый, золотой
CMAP = {'R': R_, 'W': W_, 'K': K_, 'G': G_, 'S': G_, 'B': G_, 'P': G_}
UZ = json.load(open(HERE + '/uzor_video.json'))
def XY(c, r, x0=X0, yt=YT): return (x0 + c * U, yt - (r + 10) * U)
def pattern(side): return {(c - 14, i - 10): CMAP[ch] for i, l in enumerate(UZ[side]) for c, ch in enumerate(l) if ch != '.'}
RC = [(14, 1), (14, 9), (10, 13), (11, 14), (13, 14), (14, 15), (14, 29), (13, 30), (12, 29), (10, 29), (7, 32), (8, 33), (8, 39), (2, 39), (2, 33), (1, 32)]
STEP = [8, 6, -1, 2, 2, 14, 2, 2, 2, 4, -1, 6, 6, 6, -1]            # бусин на отрезок; −1 — граница цветов, без средней бусины
RING = RC + [(-c, r) for c, r in RC[::-1]]
A0 = Polygon([XY(*p) for p in RING] + [XY(-3, -10), XY(3, -10)])     # середины крайних бусин
def parts(g):
    if g.is_empty: return []
    return [p for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon' and p.area > 1e-3]
def lines_of(g):
    if g.is_empty: return []
    return [p for p in getattr(g, 'geoms', [g]) if p.geom_type in ('LineString', 'LinearRing') and p.length > 1e-3]
# ---------- замки и посадки изнутри борта ----------
def strip(a, b, p0, p1):
    """Накладка на внутренней стороне прямого отрезка контура a→b (клетки), от p0 до p1 мм внутрь от середин бусин."""
    a, b = np.array(XY(*a)), np.array(XY(*b)); t = (b - a) / np.hypot(*(b - a)); n = np.array([-t[1], t[0]])
    if not A0.contains(Point(*((a + b) / 2 + n * .5))): n = -n
    return Polygon([a + n * p0, b + n * p0, b + n * p1, a + n * p1])
def mir(L): return [x for (c, r), (e, q) in L for x in (((c, r), (e, q)), ((-c, r), (-e, q)))]
SNAP = mir([((14, 3.4), (14, 6.4)), ((14, 17.4), (14, 20.4)), ((14, 23.6), (14, 26.6))])          # защёлки спинки
LIP = mir([((3.4, 39), (6.6, 39))])                                                              # губки в сапогах: низ спинки заводится под них
LEDGE = mir([((14, 7.5), (14, 8.7)), ((12.9, 10.1), (11.2, 11.8)), ((14, 15.6), (14, 16.8)), ((14, 21.2), (14, 22.8)), ((14, 27.2), (14, 28.4)), ((8, 34.6), (8, 37.4)), ((3.2, 39), (6.8, 39)), ((2, 34.6), (2, 37.4))]) + [((-.8, 32), (.8, 32))]
RL = 1.52 + 4.33 * QL                                                                           # ряд, где зацеп крышки: 16,2 мм от края борта
RIB = [Polygon([XY(s * (14 - T / U + .01), RL - .85 * QL), XY(s * (14 - (T + 1) / U), RL - .2 * QL), XY(s * (14 - (T + 1) / U), RL), XY(s * (14 - T / U + .01), RL + .27 * QL)]) for s in (1, -1)]
# ---------- слои бусин над полотном: (верх от середины бусины, толщина); группа печатается одной головкой подряд ----------
if BIG: GR = [[(-DC + .3 * (i + 1), .3)] for i in range(6)] + [[(1.75, .3), (2.05, .3), (2.3, .25), (2.5, .2), (2.7, .2), (2.9, .2)] + [(2.9 + .135 * (i + 1), .135) for i in range(5)]]
else: GR = [[(-DC + .3 * (i + 1), .3)] for i in range(6)] + [[(1.4, .25), (1.6, .2), (1.8, .2)], [(2., .2)] + [(2. + .13 * (i + 1), .13) for i in range(5)]]
SPARSE = 1.8 if BIG else .9                             # ниже этого бусина внутри через кольцо
HOP1, HOPG = (12., 7.6) if BIG else (9., 5.6)           # дальше этого переезд с подъёмом: обычный слой, группа слоёв
VI, VO = ((65., 60.), (50., 42.)) if BIG else ((60., 55.), (45., 38.))          # середина бусины и наружный круг: слой 0,3, тонкий слой
# ---------- вторая печать: где деталь стоит на столе и как она ложится в сумку ----------
PX = (76. if BIG else 75.5) - X0                        # спинка: сдвиг по X (вид сзади, бусины вверх)
KX, KY = 176.5, 180.                                    # большая крышка повёрнута на 90°: верхом шапки вправо
def KRY(P): return np.c_[KX + P[:, 1] - XY(0, 1.46)[1], KY - P[:, 0] + X0] if BIG else P + (140. + 2.65 - (128 - 14 * U), 0)
BX, BY_ = (192., 50.) if BIG else (176., 104.)          # середина банта
TW, TWL = ((228., 58.), (165., 195.)) if BIG else ((226., 58.), None)
ZIN, ZKR, ZBA = 2.8, 3.2, NR * .3 + 1.2 + DC + R        # спинка: z сумки = ZIN − z; крышка: z + ZKR; бант: z + ZBA
def V_SUMKU(d, x, y):
    """Точка детали со стола → место в сумке: d — 'с' спинка, 'к' крышка, 'б' бант."""
    if d == 'с': return 2 * X0 + PX - x, y
    if d == 'к': return (X0 + KY - y, x - KX + XY(0, 1.46)[1]) if BIG else (x - (140. + 2.65 - (128 - 14 * U)), y)
    return x - BX + XY(-5.5, 0)[0], y - BY_ + XY(0, -5.5)[1]
# ---------- вывод ----------
F_G0, F_G1 = ('G0 X%.2f Y%.2f%s', 'G1 X%.2f Y%.2f E%.4f%s') if BIG else ('G0 X%.3f Y%.3f%s', 'G1 X%.3f Y%.3f E%.5f%s')          # большой файл — короче: сотых долей мм хватает
class Out:
    RET = 0.8
    def __init__(s, tool):
        s.ev = []; s.T = tool; s.x, s.y, s.z = 216., 0., .2; s.zl = .25; s.f = 0; s.ret = 0.; s.top = 0.; s.vol = [0.] * 4; s.kept = {}; s.chg = []; s.used = {tool}; s.nl = -1; s.t = 0.; s.high = None; s.hopd = 9.
    def w(s, txt, dt=0.): s.ev.append((txt, dt)); s.t += dt
    def _f(s, v):
        f = int(round(v * 60))
        if f == s.f: return ''
        s.f = f; return ' F%d' % f
    def zto(s, z):
        d = abs(z - s.z)
        if d < 1e-4: return
        s.w('G0 Z%.3f%s' % (z, s._f(20)), 2 * math.sqrt(d / 300) if d < 1.33 else d / 20 + .067); s.z = z
    def retract(s, e=None):
        e = s.RET if e is None else e
        if s.ret < e - 1e-6: s.w('G1 E%.3f%s' % (s.ret - e, s._f(45)), .035); s.ret = e
    def prime(s):
        if s.ret > 1e-6: s.w('G1 E%.3f%s' % (s.ret, s._f(45)), .035); s.ret = 0.
    def go(s, x, y, hop=None):
        """Переезд: дальше 1,2 мм — отвод нити, дальше 9 мм — подъём выше всего напечатанного."""
        d = math.hypot(x - s.x, y - s.y)
        if d < .02 and abs(s.z - s.zl) < 1e-4: return
        if d > 1.2: s.retract()
        if hop is None: hop = d > s.hopd or (s.high is not None and d > .3 and s.high.intersects(LineString([(s.x, s.y), (x, y)])))
        if hop: s.zto(max(s.top, s.zl) + .35)
        elif s.zl > s.z: s.zto(s.zl)                    # на новый слой — сначала вверх, потом вбок
        s.w(F_G0 % (x, y, s._f(250)), d / 250 + .025); s.x, s.y = x, y
        s.zto(s.zl)
    def ext(s, P, A, v, wipe=0., hop=None):
        """Нить по точкам P сечением A мм² (число или по отрезкам), скорость v (число или по отрезкам); wipe — протянуть по следу без нити."""
        P = np.asarray(P, float); n = len(P) - 1
        if n < 1: return
        s.go(P[0][0], P[0][1], hop); s.prime()
        D = np.hypot(*np.diff(P, axis=0).T); A = np.broadcast_to(np.asarray(A, float), (n,)); v = np.broadcast_to(np.asarray(v, float), (n,)); e = D * A * FLOW / 2.40528; ev = s.ev
        for i in range(n):
            if D[i] < 1e-3: continue
            ev.append((F_G1 % (P[i + 1][0], P[i + 1][1], e[i], s._f(v[i])), D[i] / v[i])); s.t += D[i] / v[i]
        s.vol[s.T] += float((D * A).sum()) * FLOW; s.x, s.y = float(P[-1][0]), float(P[-1][1]); s.top = max(s.top, s.zl); s.t += .015
        if wipe:
            s.retract()
            if math.hypot(P[0][0] - s.x, P[0][1] - s.y) < .9: q = P[:]                       # замкнутая: дальше по её началу
            else: q = P[::-1]
            L = 0.; px, py = s.x, s.y
            for a, b in q[1:]:
                d = math.hypot(a - px, b - py)
                if d < .05: continue
                k = min(1., (wipe - L) / d); px, py = px + (a - px) * k, py + (b - py) * k; L += d * k; s.w(F_G0 % (px, py, s._f(120)), d * k / 120)
                if L >= wipe - 1e-6: break
            s.x, s.y = px, py
    def layer(s, z, h):
        s.zl = z
        if h != getattr(s, 'h', None): s.h = h; s.w(';H%.3f' % h)
    def mark(s, z):
        s.nl += 1; s.w(';LAYER:%d\n;TIME_ELAPSED:%d' % (s.nl, s.t))
# ---------- башня очистки: два кольца рядом, растут вместе с деталью ----------
class Tower:
    def __init__(s, x=213., y=90., a=14., b=12., line=None): s.x, s.y, s.a, s.b = x, y, a, b; s.H = [0., 0.]; s.todo = 0.; s.line = line or (196., y - 10)          # line — где первые прочистки головок
    def ring(s, j, g):
        y = s.y + j * (s.b - .15); return [(s.x + g, y + g), (s.x + s.a - g, y + g), (s.x + s.a - g, y + s.b - g), (s.x + g, y + s.b - g), (s.x + g, y + g)]
    def pad(s, o):
        """Первый слой: сплошная подошва под оба кольца."""
        o.layer(.3, .3); X, Y, A, B = s.x - 3, s.y - 3, s.a + 6, 2 * s.b + 6
        for i in range(int(min(A, B) / 2 / .5)):
            g = .25 + i * .5; o.ext([(X + g, Y + g), (X + A - g, Y + g), (X + A - g, Y + B - g), (X + g, Y + B - g), (X + g, Y + g + .4)], .5 * .3, 25)
        s.H = [.3, .3]
    def unit(s, o, Ht, left):
        """Порция на смену: чтобы к концу слоя (Ht) оба кольца догнали деталь; left — сколько смен ещё в этом слое."""
        need = max(.14, ((Ht - s.H[0]) + (Ht - s.H[1])) / max(1, left)); n = max(1, math.ceil(need / .33 - .02)); h = max(.14, min(.33, need / n)); P = []
        for q in range(n):
            j = 0 if s.H[0] <= s.H[1] + 1e-6 else 1; s.H[j] += h; o.layer(s.H[j], h); o.ext(s.ring(j, .3) + s.ring(j, .8)[1:], .5 * h, 55, wipe=8 if q == n - 1 else 0, hop=True if q == 0 else False)
def change(o, tw, t, Ht, left, first_y=None):
    """Смена головки. Первый раз каждая головка прочищается длинной линией на столе."""
    if t == o.T: return
    o.retract(1.6); o.kept[o.T] = o.ret; o.zto(max(o.top, o.z) + 2.)
    o.w('M104 S%d T%d' % (IDLE, o.T)); i0 = len(o.ev) - 1; o.w('T%d' % t, 6.); o.w('M109 S%d T%d' % (TEMP, t), 1.); o.chg.append((i0, len(o.ev) - 2, o.T, t)); o.T = t; o.f = 0
    new = t not in o.used; o.ret = o.kept.get(t, 0.)
    if new:
        o.used.add(t); o.w('SET_PRESSURE_ADVANCE ADVANCE=0.0325'); o.layer(.28, .28); a = tw.line[0]; y = tw.line[1] - 5 * len(o.used); o.x, o.y = a + 54., y; o.go(a + 40, y, True)
        o.w('G1 E6 F250', 1.5); o.vol[t] += 14; o.ext([(a + 40, y), (a, y), (a, y + 1.2), (a + 36, y + 1.2)], .5 * .5, 18, wipe=8)
    tw.unit(o, Ht, left)
def finish(o, fn, slot_txt, sec, lead=22.):
    """Дописать подогрев головок заранее, шапку и хвост."""
    n = len(o.ev); cum = np.cumsum([0.] + [d for _, d in o.ev]); ins = {}; rep = {}
    for q, (ioff, ion, a, b) in enumerate(o.chg):
        nxt = next((c for c in o.chg[q + 1:] if c[3] == a), None)
        if nxt is None: rep[ioff] = 'M104 S0 T%d' % a if a not in [c[3] for c in o.chg[q:]] else o.ev[ioff][0]; continue
        gap = cum[nxt[1]] - cum[ioff]
        if gap < lead + 14: rep[ioff] = 'M104 S%d T%d' % (TEMP - 12, a); ti = cum[nxt[1]] - 6
        else: ti = cum[nxt[1]] - lead
        i = int(np.searchsorted(cum, ti)); i = max(ioff + 1, min(i, nxt[1])); ins.setdefault(i, []).append('M104 S%d T%d' % (TEMP, a))
    first = {}                                                                        # первый прогрев ещё не работавших головок
    for ioff, ion, a, b in o.chg:
        if b not in first: first[b] = ion
    t0 = o.chg[0][2] if o.chg else o.T; first.pop(t0, None)
    for b, ion in first.items(): i = max(0, int(np.searchsorted(cum, cum[ion] - 75))); ins.setdefault(i, []).append('M104 S%d T%d' % (TEMP, b))
    from golova import HEAD, TAIL
    hms = '%dh %dm %ds' % (sec // 3600, sec % 3600 // 60, sec % 60); g = [v / 1000 * 1.27 for v in o.vol]
    with open(fn, 'w') as f:
        f.write(HEAD.format(hms=hms, slot=slot_txt, t=t0, temp=TEMP, bed=BED))
        for i, (txt, d) in enumerate(o.ev):
            for q in ins.get(i, ()): f.write(q + '\n')
            f.write(rep.get(i, txt) + '\n')
        f.write('M104 S0 T0\nM104 S0 T1\nM104 S0 T2\nM104 S0 T3\n' + TAIL.format(t=o.T, g=','.join('%.2f' % x for x in g), gt=sum(g)))
    return g
# ---------- пути ----------
def ring_pts(ring, tol=.018):
    P = np.array(ring.simplify(tol).coords); return P[:-1] if np.allclose(P[0], P[-1]) else P
def dens(P, m=1.5):
    """Длинные отрезки не дробим; только замыкаем."""
    return np.vstack([P, P[:1]])
def roll(P, i): return np.roll(P, -i, axis=0)
def loop_from(P, start, gap=.25):
    """Замкнутая нить с началом в вершине ближе всего к start; конец не доводим на gap — без наплыва."""
    i = int(((P - np.asarray(start)) ** 2).sum(1).argmin()); Q = np.vstack([roll(P, i), P[i:i + 1]]); d = np.hypot(*(Q[-1] - Q[-2]))
    if d > gap + .05: Q[-1] = Q[-1] + (Q[-2] - Q[-1]) * gap / d
    return Q
def svod(HOL, h=.3):
    """Пустоты внутри бусин: свод сходится под 45°, чтобы ни одно кольцо не висело. Идём сверху вниз: пустота слоя не дальше 0,32 мм от пустоты слоя над ним;
    новая пустота начинается под сплошным слоем полоской не шире 0,6 мм."""
    up = Polygon()
    for k in range(len(HOL) - 1, -1, -1):
        g = HOL[k]
        if g.is_empty: up = g; continue
        seed = []                                       # места, над которыми пустоты уже нет: оставить только середину
        for p in parts(g):
            if p.intersection(up).area < .02:
                r = 0.
                while not p.buffer(-r - .05).is_empty: r += .05
                if r > .3: seed.append(p.buffer(-max(0., r - .3)))
        up = HOL[k] = unary_union([g.intersection(up.buffer(.32))] + seed)
    return HOL
def thin(poly, w):
    """Узкая полоска: одна нить посередине. Возвращает точки и среднюю ширину."""
    for e in (w / 2 - .04, w / 4, w / 8, .03):
        q = parts(poly.buffer(-e))
        if q: break
    else: return []
    r = []
    for p in q:
        P = ring_pts(p.exterior, .02)
        if len(P) < 3: continue
        c = P.mean(0); i = int(((P - c) ** 2).sum(1).argmax()); P = np.vstack([roll(P, i), P[i:i + 1]]); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; h = L[-1] / 2; k = int(np.searchsorted(L, h)); a = (h - L[k - 1]) / max(1e-9, L[k] - L[k - 1]); Q = np.vstack([P[:k], P[k - 1] + (P[k] - P[k - 1]) * a])
        if h > .5: r.append(Q)
    return r
def fill_conc(reg, w=W):
    """Заполнить область кольцами внутрь, узкие остатки — одной нитью; сечение подгоняется под площадь. → [(точки, ширина нити)]"""
    out = []
    for p in parts(reg):
        if p.area < .12: continue
        L = []; g = w / 2; tk = p.buffer(-.66 * w).buffer(.66 * w + .01).intersection(p)          # полоски уже 1,3 нити — не кольцом, а одной нитью
        while True:
            q = parts(tk.buffer(-g))
            if not q: break
            for a in q:
                for r in [a.exterior] + list(a.interiors):
                    P = ring_pts(r, .035 if BIG else .015)
                    if len(P) >= 3 and r.length > .8: L.append(np.vstack([P, P[:1]]))
            g += w
        rest = p
        if L:
            rest = p.difference(unary_union([LineString(P).buffer(w / 2 + .02) for P in L])).buffer(-.1).buffer(.1); tot = sum(float(np.hypot(*np.diff(P, axis=0).T).sum()) for P in L); we = min(w * 1.3, max(w * .6, (p.area - rest.area) / tot)); out += [(P, we) for P in L]
        for q in parts(rest):
            if q.area < .15: continue
            M = thin(q, w); tot = sum(float(np.hypot(*np.diff(P, axis=0).T).sum()) for P in M)
            if tot > .6: we = q.area / tot; out += [(P, min(w * 1.3, max(w * .5, we))) for P in M]
    return out
def infill(poly, w, ang, minl=.6):
    """Сплошная заливка строчками под углом ang (град), строчки соединены по краю. → список путей"""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang)); res = []
    for p in parts(poly):
        rot = lambda P: np.c_[P[:, 0] * ca + P[:, 1] * sa, -P[:, 0] * sa + P[:, 1] * ca]
        q = Polygon(rot(np.array(p.exterior.coords)), [rot(np.array(r.coords)) for r in p.interiors]).buffer(0)
        if q.is_empty: continue
        x0, y0, x1, y1 = q.bounds; n = max(1, int(round((y1 - y0) / w))); st = (y1 - y0) / n; act = []; done = []; near = q.buffer(.12)
        for i in range(n):
            y = y0 + (i + .5) * st; S = [sorted((s.coords[0][0], s.coords[-1][0])) for s in lines_of(LineString([(x0 - 1, y), (x1 + 1, y)]).intersection(q))]; S = [s for s in S if s[1] - s[0] > minl]; used = set(); na = []
            for ch in act:
                ex, ey = ch[-1]; best = None
                for j, s in enumerate(S):
                    if j in used: continue
                    for a, b in ((0, 1), (1, 0)):
                        if abs(s[a] - ex) < 3.2 * w and (best is None or abs(s[a] - ex) < best[0]) and near.contains(LineString([(ex, ey), (s[a], y)])): best = (abs(s[a] - ex), j, a, b)
                if best: _, j, a, b = best; used.add(j); ch += [(S[j][a], y), (S[j][b], y)]; na.append(ch)
                else: done.append(ch)
            for j, s in enumerate(S):
                if j not in used: na.append([(s[0], y), (s[1], y)])
            act = na
        for ch in done + act:
            P = np.array(ch); res.append(np.c_[P[:, 0] * ca - P[:, 1] * sa, P[:, 0] * sa + P[:, 1] * ca])
    return res
def order(paths, x, y, closed=None):
    """Ближайший следующий; незамкнутые можно с любого конца. paths — [(P, ...)]"""
    left = list(paths); out = []
    while left:
        b = min(range(len(left)), key=lambda i: min(math.hypot(left[i][0][0][0] - x, left[i][0][0][1] - y), math.hypot(left[i][0][-1][0] - x, left[i][0][-1][1] - y) if left[i][-1] != 'fix' else 1e9))
        p = left.pop(b); P = p[0]
        if p[-1] != 'fix' and math.hypot(P[-1][0] - x, P[-1][1] - y) < math.hypot(P[0][0] - x, P[0][1] - y) - 1e-6: P = P[::-1]
        out.append((P,) + tuple(p[1:])); x, y = P[-1][0], P[-1][1]
    return out
def bead_path(rho, h, a0, w=.45, last=False, sparse=False):
    """Круглый слой бусины: начало внутри, наружный круг, затем кольца к середине. → точки (от центра), сечения, скорость-метка (0 — наружный круг, 1 — середина)"""
    P = []; A = []; V = []; rc = rho - w / 2
    if rho < .78:
        rc = max(.2, rho - .22); n = max(8, int(2 * math.pi * rc / .3)); th = a0 + np.linspace(0, 2 * math.pi * (.86 if last else .97), n + 1); L = 2 * math.pi * rc * (.86 if last else .97); ar = math.pi * rho * rho * h / L
        return np.c_[rc * np.cos(th), rc * np.sin(th)], np.full(n, min(ar, 1.3 * w * h)), np.zeros(n)
    n = max(14, int(round(2 * math.pi * rc / (.68 if BIG else .52)))); th = a0 + np.linspace(0, 2 * math.pi, n + 1); C = np.c_[rc * np.cos(th), rc * np.sin(th)]; st = np.array([[(rc - .42) * math.cos(a0 - .35 / rc), (rc - .42) * math.sin(a0 - .35 / rc)]])
    P = [st, C]; A = [np.array([.5 * w * h]), np.full(n, w * h)]; V = [np.zeros(1), np.zeros(n)]; ri = rho - w; m = max(1, int(round(ri / (.56 if h > .22 else .5)))); p = ri / m; a = a0
    cen = [ri - p * (j + .5) for j in range(m)]; Lc = sum(2 * math.pi * r for r in cen); ar = min(math.pi * ri * ri * h / Lc, 1.35 * p * h) if Lc else 0
    for jj, r in enumerate(cen):
        if sparse and jj % 2 != BIG: continue           # низ бусины внутри — через кольцо
        a += .5; k = max(6, int(round(2 * math.pi * r / (1. if BIG and r > 1.2 else .75)))); t = a + np.linspace(0, 2 * math.pi * (1 - min(.12, .1 / r)), k + 1); q = np.c_[r * np.cos(t), r * np.sin(t)]; P.append(q); A.append(np.full(k + 1, ar)); V.append(np.ones(k + 1)); a = t[-1]
    return np.vstack(P), np.concatenate(A), np.concatenate(V)
