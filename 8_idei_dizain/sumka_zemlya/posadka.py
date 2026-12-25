"""Посадка карабинов по нитям из файлов: python3 posadka.py ремешки.gcode — паз, вход, головка, шейка, просвет кольца (мм, по краям нитей)."""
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
            d = (P[0] - P[4]) if j == 0 else (P[-1] - P[-5]); d = d / np.hypot(*d); b = np.array([-d[1], d[0]]); b = b if (b * bk[j]).sum() > 0 else -b; c = P[e]; q = niti(fn, c[0] - 34, c[0] + 34, c[1] - 34, c[1] + 34); G = lambda u, w_: c + u * d + w_ * b; res = {}
            for k in range(1, 50, 6):
                A = unary_union([g for t, g in q.get(k + 0, []) if t in (1, 3)])
                def prosvet(u):                                  # свободное место поперёк паза на глубине u
                    L = LineString([G(u, -1.), G(u, 11.)]).difference(A.buffer(-.02)); s = [(g.length, g) for g in getattr(L, 'geoms', [L]) if g.distance(Point(G(u, 4.4))) < .3]; return max(s)[0] if s else 0.
                res.setdefault('паз', []).append(prosvet(4.2)); res.setdefault('вход', []).append(prosvet(7.0)); L = LineString([G(0, 4.4), G(12, 4.4)]).difference(A.buffer(-.02)); s = [g for g in getattr(L, 'geoms', [L]) if g.distance(Point(G(4.4, 4.4))) < .3]; res.setdefault('дно паза, u', []).append(LineString([G(0, 4.4), s[0].coords[0]]).length if s else 0)
                te = math.pi - rz.OT; ar = np.array([rz.UR + rz.RC * math.sin(te), -rz.RC * math.cos(te)]); dd = np.array([math.cos(te), math.sin(te)]); Ls = rz.UR - rz.PZ + rz.OT * rz.RC; pp = np.array([-dd[1], dd[0]])
                def tolsh(q_):                                   # толщина язычка на расстоянии q_ от конца
                    o = ar + dd * (Ls - q_); I = LineString([G(*(o - pp * 4)), G(*(o + pp * 4))]).intersection(A); return I.length
                if k < 43: res.setdefault('головка', []).append(tolsh(2.3)); res.setdefault('шейка', []).append(tolsh(4.6)); res.setdefault('ножка', []).append(tolsh(9.))
                L = LineString([G(14, -1.5 - 6), G(14, 14)]).intersection(A)
            print('ремешок', i, 'конец', j, {a: '%.2f…%.2f (сред %.2f)' % (min(v_), max(v_), sum(v_) / len(v_)) for a, v_ in res.items()})
