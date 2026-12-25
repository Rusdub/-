"""Посадка карабинов по нитям из файлов: python3 posadka.py ремешки.gcode сумка.gcode — паз, вход, головка, шейка, рамка и кольцо сумки (мм, по краям нитей)."""
import sys, re, math, numpy as np
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union
def niti(fn, X0, X1, Y0, Y1):
    """{слой: пластик головки T1} в окне"""
    r = {}; z = 0; x = y = 0; t = None; w = .46; h = .3
    for l in open(fn):
        if l[0] == 'T' and l[1:2].isdigit(): t = int(l[1])
        m = re.match(r'G[01] ', l)
        if not m: continue
        a = dict(re.findall(r'([XYZE])(-?[\d.]+)', l)); nx, ny = float(a.get('X', x)), float(a.get('Y', y)); z = float(a.get('Z', z)); e = float(a.get('E', 0))
        if e > 0 and ('X' in a or 'Y' in a) and X0 < nx < X1 and Y0 < ny < Y1:
            d = math.hypot(nx - x, ny - y)
            if d > .02: w = min(1.2, e * 2.405 / (d * h)); r.setdefault(round(z / .3), []).append((t, LineString([(x, y), (nx, ny)]).buffer(w / 2, cap_style=2 if d > .3 else 1)))
        x, y = nx, ny
    return r
if __name__ == '__main__':
    fn = sys.argv[1]; sys.path.insert(0, '.'); import remni_zemlya as rz
    for i, (P, N, v, he, bk, sh) in enumerate(rz.remni()):
        for j, e in enumerate((0, -1)):
            d = (P[0] - P[4]) if j == 0 else (P[-1] - P[-5]); d = d / np.hypot(*d); b = np.array([-d[1], d[0]]); b = b if (b * bk[j]).sum() > 0 else -b; c = P[e]; q = niti(fn, c[0] - 60, c[0] + 60, c[1] - 60, c[1] + 60); G = lambda u, w_: c + u * d + w_ * b; res = {}
            for k in range(2, 26, 4):
                A = unary_union([g for t, g in q.get(k, []) if t in (1, 3)]); V = rz.VP
                def pusto(L, p):                                 # длина пустого отрезка линии L у точки p
                    D = L.difference(A.buffer(-.02)); s = [g for g in getattr(D, 'geoms', [D]) if g.distance(p) < .3]; return max((g.length for g in s), default=0.)
                res.setdefault('паз', []).append(pusto(LineString([G(rz.UP + 4.4, -1.), G(rz.UP + 4.4, 12.)]), Point(G(rz.UP + 4.4, V)))); res.setdefault('вход', []).append(pusto(LineString([G(rz.UP + 6.6, -1.), G(rz.UP + 6.6, 12.)]), Point(G(rz.UP + 6.6, V)))); res.setdefault('паз в длину до щеки', []).append(pusto(LineString([G(rz.UP, V + 2.1), G(rz.UP + 12, V + 2.1)]), Point(G(rz.UP + 4.4, V + 2.1))))
                te = math.pi - rz.OT; ar = np.array([rz.UR + rz.RC * math.sin(te), -rz.RC * math.cos(te)]); dd = np.array([math.cos(te), math.sin(te)]); Ls = rz.UR - rz.PZ + rz.OT * rz.RC; pp = np.array([-dd[1], dd[0]])
                def tolsh(q_, w=4.):                             # толщина свободного края рамки на расстоянии q_ от конца
                    o = ar + dd * (Ls - q_); return LineString([G(*(o - pp * w)), G(*(o + pp * w))]).intersection(A).length
                res.setdefault('головка', []).append(tolsh(2.3)); res.setdefault('шейка', []).append(tolsh(4.6)); res.setdefault('рамка: свободный край', []).append(tolsh(10.)); u = (rz.UB + rz.UR) / 2; res.setdefault('рамка: другой край', []).append(LineString([G(u, -rz.RC - 4), G(u, -rz.RC + 3)]).intersection(A).length)
            print('ремешок', i, 'конец', j, {a: '%.2f…%.2f (сред %.2f)' % (min(v_), max(v_), sum(v_) / len(v_)) for a, v_ in res.items()})
    if len(sys.argv) > 2:                                      # кольцо сумки
        sys.path[:0] = ['../sumka_yurta']; import gen_zemlya as g, forma as f
        r = {}; x = y = 0.; h = .3; k = -1; t = 0; nado = {int(np.searchsorted(f.ZB, z)): z for z in (103., 106., 109., 111., 113.2, 115., 116.6, 120., 125., 130., 133., 135., 136.6)}
        for l in open(sys.argv[2]):
            if l.startswith(';LAYER:'): k += 1; continue
            if l.startswith(';H') and l[2:3].isdigit(): h = float(l[2:]); continue
            if l[:3] not in ('G0 ', 'G1 '): continue
            a = {q: float(v) for q, v in re.findall(r'([XYE])(-?[\d.]+)', l)}; nx, ny = a.get('X', x), a.get('Y', y); d = math.hypot(nx - x, ny - y)
            if k in nado and a.get('E', 0) > 0 and d > .02 and nx > 160 and abs(ny - g.BY) < 24: r.setdefault(k, []).append(LineString([(x - g.BX, y - g.BY), (nx - g.BX, ny - g.BY)]).buffer(a['E'] * 2.405 / d / h / 2, 4))
            x, y = nx, ny
        for k, z in nado.items():
            U = unary_union(r[k]); o = lambda L: [(round(L.project(Point(s.coords[0])) + L.coords[0][0 if L.coords[0][1] == L.coords[1][1] else 1], 1), round(L.project(Point(s.coords[-1])) + L.coords[0][0 if L.coords[0][1] == L.coords[1][1] else 1], 1)) for s in getattr(L.intersection(U), 'geoms', [L.intersection(U)]) if s.length > .2]; b = U.bounds; print('кольцо z %.1f: наружу по середине занято' % z, o(LineString([(70, 0), (100, 0)])), '| вдоль перекладины', o(LineString([(b[2] - 2.4, -14), (b[2] - 2.4, 14)])))
