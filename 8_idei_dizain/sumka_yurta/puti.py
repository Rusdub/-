"""Пути сопла и вывод G-code для TPU (из 8_krossovki/slipon/puti.py, те же настройки)."""
import math, numpy as np
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
def parts(q): return [] if q is None or q.is_empty else [p for p in getattr(q, 'geoms', [q]) if p.geom_type == 'Polygon' and p.area > 1e-3]
W = .5
FLOW, TEMP, IDLE, BED, PA = 1.02, 230, 195, 55, .0225        # заводские для TPU 95A на Creator 5 Pro: 230°, поток 1,02, PA 0,0225
QMAX = 3.5                                                   # мм³/с: завод 3,2–3,6; рамки чехла, которые вышли, шли на 3,0–3,5
def ring_pts(ring, tol=.02):
    P = np.array(ring.simplify(tol).coords); return P[:-1] if np.allclose(P[0], P[-1]) else P
def roll(P, i): return np.roll(P, -i, axis=0)
def length(P): return float(np.hypot(*np.diff(P, axis=0).T).sum())
def thin(poly, w):
    """Узкая полоска: одна нить посередине."""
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
def rings(p, g):
    """Кольца на глубине g от края: [(точки без повтора, наружное ли)]"""
    r = []
    for a in parts(p.buffer(-g)):
        for j, q in enumerate([a.exterior] + list(a.interiors)):
            P = ring_pts(q)
            if len(P) >= 3 and q.length > 1.2: r.append((P, j == 0))
    return r
def infill(poly, w, ang, minl=.6, phase=None, wall=None):
    """Змейка строчками под углом ang (град), соседние соединены по краю; phase — строчки на одном месте во всех слоях;
    wall — соединять только вплотную к этой стенке, чтобы перемычка не висела."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang)); res = []; rot = lambda P: np.c_[P[:, 0] * ca + P[:, 1] * sa, -P[:, 0] * sa + P[:, 1] * ca]
    for p in parts(poly):
        q = Polygon(rot(np.array(p.exterior.coords)), [rot(np.array(r.coords)) for r in p.interiors]).buffer(0)
        if q.is_empty: continue
        x0, y0, x1, y1 = q.bounds; near = q.buffer(.12) if wall is None else q.buffer(.12).intersection(Polygon(rot(np.array(wall.exterior.coords)), [rot(np.array(r.coords)) for r in wall.interiors]).buffer(0).boundary.buffer(.45)); act = []; done = []
        if phase is None: n = max(1, int(round((y1 - y0) / w))); st = (y1 - y0) / n; Y = [y0 + (i + .5) * st for i in range(n)]
        else: Y = [(j + phase) * w for j in range(math.ceil(y0 / w - phase), math.floor(y1 / w - phase) + 1)]
        for y in Y:
            g = LineString([(x0 - 1, y), (x1 + 1, y)]).intersection(q); S = [sorted((s.coords[0][0], s.coords[-1][0])) for s in getattr(g, 'geoms', [g]) if s.geom_type == 'LineString' and s.length > minl]; used = set(); na = []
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
        for ch in done + act: P = np.array(ch); res.append(np.c_[P[:, 0] * ca - P[:, 1] * sa, P[:, 0] * sa + P[:, 1] * ca])
    return res
def matched(poly, L, w=W, lo=.7, hi=1.3):
    """Ширина нити по площади: залить ровно столько, сколько места."""
    t = sum(map(length, L)); return min(hi * w, max(lo * w, sum(p.area for p in parts(poly)) / t)) if t > .3 else w
def core(poly, ang, w=W, pitch=W):
    """Змейка с шагом pitch (0,5 — сплошная), узкие места одной нитью. -> [(точки, ширина)]"""
    out = []; wide = poly.buffer(-.34).buffer(.35).intersection(poly)
    for p in parts(wide): L = infill(p, pitch, ang); we = matched(p, L, w) if pitch < 1.05 * w else w; out += [(P, we) for P in L]
    for q in parts(poly.difference(wide.buffer(.02))):
        if q.area > .4: M = thin(q, w); we = matched(q, M, w, .5); out += [(P, we) for P in M]
    return out
def volna(y, A=1.5, lm=14.): return A * np.sin(y * 2 * math.pi / lm)
def waves(poly, s, wall):
    """Редкая заливка волнами вдоль стопы, строчки друг над другом во всех слоях; перемычки — только вдоль борта wall."""
    from shapely import transform, segmentize
    sh = lambda P, k: np.c_[P[:, 0] + k * volna(P[:, 1]), P[:, 1]]; out = []; wl = transform(segmentize(wall, 1.), lambda P: sh(P, -1)).buffer(0); wl = max(parts(wl), key=lambda a: a.area)
    for p in parts(poly):
        q = transform(segmentize(p, 1.), lambda P: sh(P, -1)).buffer(0)
        for P in infill(q, s, 90, 1.1, .5, wl): L = LineString(P); out.append(np.array(LineString(sh(np.array(L.segmentize(1.1).coords), 1)).simplify(.03).coords))
    return out
QT = {}                                                      # свой предел подачи у головки, мм³/с
class Out:
    RET = 1.2
    def __init__(s, tool): s.ev = []; s.T = tool; s.x, s.y, s.z = 216., 0., .2; s.zl = .3; s.f = 0; s.ret = 0.; s.top = 0.; s.vol = [0.] * 4; s.kept = {}; s.off = {}; s.chg = []; s.used = {tool}; s.pend = None; s.ins = None; s.nl = -1; s.t = 0.; s.slow = 1.; s.fan = -1
    def w(s, txt, dt=0.): s.ev.append((txt, dt)); s.t += dt
    def _f(s, v):
        f = int(round(v * 60))
        if f == s.f: return ''
        s.f = f; return ' F%d' % f
    def zto(s, z):
        d = abs(z - s.z)
        if d < 1e-4: return
        s.w('G0 Z%.2f%s' % (z, s._f(20)), 2 * math.sqrt(d / 300) if d < 1.33 else d / 20 + .067); s.z = z
    def retract(s, e=None):
        s.sled(); e = s.RET if e is None else e
        if s.ret < e - 1e-6: s.w('G1 E%.2f%s' % (s.ret - e, s._f(35)), .045); s.ret = e
    def prime(s):
        if s.ret > 1e-6: s.w('G1 E%.2f%s' % (s.ret, s._f(30)), .05); s.ret = 0.
    def go(s, x, y, hop=None):
        """Переезд: внутри своей стенки или подошвы — без отвода; иначе дальше 1,2 мм — отвод нити, дальше 2,5 мм — ещё и подъём 0,4."""
        d = math.hypot(x - s.x, y - s.y)
        if d < .02 and abs(s.z - s.zl) < 1e-4: s.pend = None; return
        if 1.2 < d < 30 and hop is None and s.ret < 1e-6 and s.ins is not None and s.ins.covers(LineString([(s.x, s.y), (x, y)])): s.pend = None; hop = False
        elif d > 1.2:
            if d > 15 and s.pend: s.pend = (s.pend[0], max(s.pend[1], 9.))       # далёкий переезд: протереть сопло дольше и отвести больше — меньше волосков
            s.retract(max(s.RET, 1.6) if d > 15 else None); d = math.hypot(x - s.x, y - s.y)
        else: s.pend = None
        if d > 2.5 if hop is None else hop: s.zto(max(s.top, s.zl) + .4)
        elif s.zl > s.z: s.zto(s.zl)
        s.w('G0 X%.2f Y%.2f%s' % (x, y, s._f(220)), d / 220 + .025); s.x, s.y = x, y; s.zto(s.zl)
    def ext(s, P, wd, v, wipe=0., hop=None):
        """Нить по точкам P шириной wd; скорость не выше предела подачи TPU; wipe — протереть по следу без нити."""
        P = np.asarray(P, float); n = len(P) - 1
        if n < 1: return
        s.go(P[0][0], P[0][1], hop); s.prime(); a = wd * s.h; v = max(6., min(v, QT.get(s.T, QMAX) / a / FLOW) * s.slow); D = np.hypot(*np.diff(P, axis=0).T); e = D * a * FLOW / 2.40528; ev = s.ev
        for i in range(n):
            if D[i] < 5e-3: continue
            ev.append(('G1 X%.2f Y%.2f E%.4f%s' % (P[i + 1][0], P[i + 1][1], e[i], s._f(v)), D[i] / v)); s.t += D[i] / v
        s.vol[s.T] += float(D.sum()) * a * FLOW; s.x, s.y = float(P[-1][0]), float(P[-1][1]); s.top = max(s.top, s.zl)
        s.pend = (P, wipe) if wipe else None
    def sled(s):
        """Перед отводом — протереть сопло по следу последней нити."""
        if s.pend:
            P, wipe = s.pend; s.pend = None; s.retract(); q = P[:] if math.hypot(P[0][0] - s.x, P[0][1] - s.y) < .9 else P[::-1]; L = 0.; px, py = s.x, s.y
            for x, y in q[1:]:
                d = math.hypot(x - px, y - py)
                if d < .05: continue
                k = min(1., (wipe - L) / d); px, py = px + (x - px) * k, py + (y - py) * k; L += d * k; s.w('G0 X%.2f Y%.2f%s' % (px, py, s._f(100)), d * k / 100)
                if L >= wipe - 1e-6: break
            s.x, s.y = px, py
    def layer(s, z, h):
        s.zl = z; s.h = h; s.nl += 1; s.w(';LAYER:%d\n;TIME_ELAPSED:%d\n;H%.3f' % (s.nl, s.t, h))
    def blow(s, f, again=False):
        if f != s.fan or again: s.w('M106 S%d' % f); s.fan = f
class Tower:
    """Башня чистки: двойное кольцо, растёт вместе с деталью; каждая смена головки печатает свою долю."""
    def __init__(s, x, y, a=16., b=17.): s.x, s.y, s.a, s.b = x, y, a, b
    def ring(s, g): return [(s.x + g, s.y + g), (s.x + s.a - g, s.y + g), (s.x + s.a - g, s.y + s.b - g), (s.x + g, s.y + s.b - g), (s.x + g, s.y + g)]
    def pad(s, o):
        for i in range(12): X = Tower(s.x - 4, s.y - 4, s.a + 8, s.b + 8).ring(.25 + i * .5); X[-1] = (X[-1][0], X[-1][1] + .4); o.ext(X, .5, 20)
    def shire(s, z):
        """Внизу башня шире: мягкая TPU-башня в 10 см высотой не должна качаться."""
        if not hasattr(s, 'b0'): s.b0 = (s.x, s.y, s.a, s.b)
        e = 5. * max(0., 1 - z / 70.); x, y, a, b = s.b0; s.x, s.y, s.a, s.b = x - e, y - e, a + 2 * e, b + 2 * e
    def part(s, o, i, n):
        s.shire(o.zl); P = np.array(s.ring(.3)[:-1] + [(s.x + .3, s.y + .55)] + s.ring(.8)); L = LineString(P); a, b = L.length * i / n, L.length * (i + 1) / n; t = [a] + [q for q in np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))] if a + .05 < q < b - .05] + [b]
        o.ext([L.interpolate(q).coords[0] for q in t], .5, 40, wipe=16, hop=True)
def change(o, tw, t, i, n, extra=0.):
    if t == o.T: return
    if o.pend: o.pend = (o.pend[0], max(o.pend[1], 9.))
    o.retract(1.8); o.kept[o.T] = o.ret; o.off[o.T] = o.t; extra += 2.2 if o.t - o.off.get(t, 0.) > 900 else 0.; o.zto(max(o.top, o.z) + 2.)          # головка долго стояла холодной — выдавить больше
    o.w('M104 S%d T%d' % (IDLE, o.T)); i0 = len(o.ev) - 1; o.w('T%d' % t, 6.); o.w('M109 S%d T%d' % (TEMP, t), 1.); o.chg.append((i0, len(o.ev) - 2, o.T, t)); o.T = t; o.f = 0; o.ret = o.kept.get(t, 0.); o.blow(o.fan, True)
    if extra: o.ret += extra
    tw.part(o, i, n)
def first_lines(o, tools, x, y):
    """Все остальные головки один раз прочищаются линией на столе в самом начале и остывают до своей очереди."""
    for j, t in enumerate(tools):
        o.retract(1.2); o.kept[o.T] = o.ret; o.zto(3.); o.w('M104 S0 T%d' % o.T); i0 = len(o.ev) - 1; o.w('T%d' % t, 6.); o.w('M109 S%d T%d' % (TEMP, t), 4.); o.chg.append((i0, len(o.ev) - 2, o.T, t)); o.T = t; o.f = 0; o.ret = 0.; o.used.add(t)
        o.w('SET_PRESSURE_ADVANCE ADVANCE=%.4f' % PA); yy = y + 4.4 * j; o.go(x + 44, yy, True); o.w('G1 E7 F200', 2.1); o.vol[t] += 17; o.f = 0; o.ext([(x + 44, yy), (x, yy), (x, yy + .55), (x + 40, yy + .55)], .6, 14, wipe=8)
def finish(o, fn, slot, sec, lead=25., cold=900.):
    """Прогрев головок заранее; если до следующей работы больше cold секунд — головка гаснет, TPU в ней не портится."""
    from golova import HEAD, TAIL
    cum = np.cumsum([0.] + [d for _, d in o.ev]); ins = {}; rep = {}
    def at(t, lo, hi): return max(lo, min(int(np.searchsorted(cum, t)), hi))
    for q, (off, on, a, b) in enumerate(o.chg):
        nxt = next((c for c in o.chg[q + 1:] if c[3] == a), None)
        if nxt is None: rep[off] = 'M104 S0 T%d' % a; continue
        gap = cum[nxt[1]] - cum[off]
        if gap < lead + 14: rep[off] = 'M104 S%d T%d' % (TEMP - 12, a); ti = cum[nxt[1]] - 6
        elif gap > cold: rep[off] = 'M104 S0 T%d' % a; ti = cum[nxt[1]] - 110
        else: rep[off] = 'M104 S%d T%d' % (IDLE, a); ti = cum[nxt[1]] - lead
        ins.setdefault(at(ti, off + 1, nxt[1]), []).append('M104 S%d T%d' % (TEMP, a))
    seen = {o.chg[0][2]} if o.chg else {o.T}; pre = []
    for off, on, a, b in o.chg:
        if b not in seen: seen.add(b); (pre.append('M104 S%d T%d' % (TEMP, b)) if cum[on] < 90 else ins.setdefault(at(cum[on] - 110, 0, on), []).append('M104 S%d T%d' % (TEMP, b)))
    hms = '%dh %dm %ds' % (sec // 3600, sec % 3600 // 60, sec % 60); g = [v / 1000 * 1.22 for v in o.vol]
    with open(fn, 'w') as f:
        f.write(HEAD.format(hms=hms, slot=slot, t=o.chg[0][2] if o.chg else o.T, temp=TEMP, bed=BED, pa=PA)); f.write(''.join(q + '\n' for q in pre))
        for i, (txt, _) in enumerate(o.ev):
            for q in ins.get(i, ()): f.write(q + '\n')
            f.write(rep.get(i, txt) + '\n')
        f.write('M104 S0 T0\nM104 S0 T1\nM104 S0 T2\nM104 S0 T3\n' + TAIL.format(t=o.T, g=','.join('%.2f' % x for x in g), gt=sum(g)))
    return g
