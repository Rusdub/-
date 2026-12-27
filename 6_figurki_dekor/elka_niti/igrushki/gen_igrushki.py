"""Стол игрушек «гладь»: python3 gen_igrushki.py выход.gcode [слот фона=1] [слот узора=3]
8 больших + 8 малых (0,75) + крючки. PETG 240/80, лицом вверх. Слои: 1–2 подложка цвета узора крест-накрест, 3–4 гладь, выше шнур; бусины каплей в самом конце.
В одном слое нити не ложатся друг на друга: верхний кусок рисунка вырезает место в нижнем."""
import sys, os, math, numpy as np
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../../../8_idei_dizain/sumka_shelkunchik']
import risunki2 as r
from golova import HEAD, TAIL
from shapely.geometry import LineString, Polygon, Point, box
from shapely.ops import unary_union
from shapely.strtree import STRtree
from shapely import affinity as af
FIL = 2.40528; H = .2; W = r.W; NB = r.NB; TEMP, IDLE = 240, 200; MAL = .75; RB = 2.5                 # RB — радиус бусины
def lin(g): return [np.array(q.coords) for q in getattr(g, 'geoms', [g]) if q.geom_type == 'LineString' and q.length > .35]
def srez(P, occ):
    """Линия без тех мест, где в этом слое уже лежит нить."""
    q = LineString(P); return [np.asarray(P)] if occ is None or not q.intersects(occ) else lin(q.difference(occ))
def sloi(i):
    """Слои игрушки: [(цвет, [линии])] для каждого слоя."""
    D = r.VSE[i][1](); foot = unary_union([LineString(l).buffer(W / 2) for q in D if q[0] != 'kap' for l in q[3]]).buffer(.7, join_style=2).buffer(-.72, join_style=2); foot = unary_union(r.chasti(foot))
    kap = [q for q in D if q[0] == 'kap']; D = [q for q in D if q[0] != 'kap']; o = []
    for l in range(max(q[2] for q in D)):
        if l < 2: o.append([('zoloto', [p for g in r.chasti(foot) for p in kont(g, 1)] + [p for g in r.chasti(foot) for p in r.glad(g.buffer(-W + .05), 45 + 90 * l)])]); continue
        X = [(c, L) for c, a, b, L in D if a <= l < b]
        if l < NB:                                                      # под шнуром, который выходит за гладь, — его же нити вниз
            X = [(c, L) for c, a, b, L in D if a == NB and b > NB + 1] + X
        occ = None; R = []
        for c, L in X[::-1]:
            T = []; my = None
            for P in L:
                for s in srez(P, occ):
                    T += srez(s, my)
                if len(L) < 12 and l >= NB: b = unary_union([LineString(q).buffer(W * .5, cap_style=2) for q in T]) if T else None; my = b
            if T: g = unary_union([LineString(t).buffer(W * .93, cap_style=2) for t in T]); occ = g if occ is None else occ.union(g); R.append((c, T))
        o.append(R[::-1])
    return o, kap
def kont(g, n):
    R = []
    for i in range(n):
        for p in r.chasti(g.buffer(-W * (i + .5))): R += [np.array(p.exterior.coords)] + [np.array(t.coords) for t in p.interiors]
    return R
def kryuchok():
    """S-крючок: верхняя скоба на ребро ёлки (высота ребра 3 мм, толщина 0,42), нижняя петля — в колечко."""
    a = lambda c, q, s, e, n=14: [(c[0] + q * math.cos(math.radians(t)), c[1] + q * math.sin(math.radians(t))) for t in np.linspace(s, e, n)]
    return LineString([(-1.15, -3.9)] + a((0, 0), 1.15, 180, 0) + [(1.15, -5.)] + a((3.05, -5.5), 1.9, 180, 385, 20))
class O:
    def __init__(s, t): s.b = []; s.t = 0.; s.x = 216.; s.y = 0.; s.z = .2; s.tool = t; s.et = [0.] * 4; s.nl = 0; s.fan = 0; s.ch = 0
    def raw(s, l, t=0.): s.b.append(l); s.t += t
    def layer(s, z): s.raw(';LAYER:%d\n;TIME_ELAPSED:%.1f' % (s.nl, s.t)); s.nl += 1; s.zl = z
    def blow(s, v):
        if v != s.fan: s.raw('M106 S%d' % v); s.fan = v
    def go(s, x, y):
        d = math.hypot(x - s.x, y - s.y); far = d > 2 or abs(s.z - s.zl) > .01
        if far: s.raw('G1 E-1.0 F2400\nG0 Z%.2f F1200\nG0 X%.3f Y%.3f F12000\nG0 Z%.2f F1200\nG1 E1.0 F2100' % (max(s.z, s.zl) + .4, x, y, s.zl), d / 200 + .25)
        elif d > .01: s.raw('G0 X%.3f Y%.3f F9000' % (x, y), d / 150)
        s.x, s.y, s.z = x, y, s.zl
    def ex(s, x, y, v, w=W, k=1.):
        d = math.hypot(x - s.x, y - s.y)
        if d < .004: return
        e = d * w * H * k / FIL; s.raw('G1 X%.3f Y%.3f E%.5f F%d' % (x, y, e, v * 60), d / v + .01); s.et[s.tool] += e; s.x, s.y = x, y
    def smena(s, t):
        s.raw('G1 E-1.0 F2400\nG0 Z%.2f F1200\nM104 S%d T%d\nT%d\nM109 S%d T%d\nSET_PRESSURE_ADVANCE ADVANCE=0.0325' % (s.zl + 1.2, IDLE, s.tool, t, TEMP, t), 32); s.z = s.zl + 1.2; s.tool = t; s.ch += 1
        s.f = True
def pechat(o, L, v, w=W, k=1.):
    """Линии по ближайшему концу; соседние строчки глади — одной змейкой без отрыва."""
    L = [np.asarray(l) for l in L]
    while L:
        E = np.array([(l[0], l[-1]) for l in L]); d = np.hypot(E[..., 0] - o.x, E[..., 1] - o.y); i, j = divmod(int(d.argmin()), 2); l = L.pop(i); l = l[::-1] if j else l; q = d.min()
        if .05 < q < w * 1.5 and abs(o.z - o.zl) < .01: o.ex(*l[0], v, w, k)
        else: o.go(*l[0])
        for p in l[1:]: o.ex(p[0], p[1], v, w, k)
BASH = {}                                                              # башня: по столбику на цвет
def bashnya(o, t):
    x, y = BASH[t]; zz = [(x - 6, y - 4)]; n = 17
    for i in range(n + 1): u = x - 6 + 12 * i / n; zz += [(u, y - 4), (u, y + 4)][::1 if i % 2 == 0 else -1]
    if o.nl % 2: zz = [(x - 6 + (b - y + 4) * 1.5, y - 4 + (a - x + 6) / 1.5) for a, b in zz]
    o.go(*zz[0]); o.raw('G1 E%.2f F300' % (.8 if o.nl > 1 else 4), 1)
    for p in zz[1:]: o.ex(*p, 30, .7 if not o.nl % 2 else .48)
def main(fn, sk, sz):
    TK, TZ = sk - 1, sz - 1; BASH.update({TK: (243, 243), TZ: (243, 230)}); S = Pool(4).map(sloi, range(8)); M = []; KR = []
    def razmer(i, m): u = unary_union([LineString(l) for c, L in S[i][0][0] for l in L]).buffer(W / 2); return [q * m for q in u.bounds]
    y = 8.
    for row, m in (((0, 1, 2, 5), 1.), ((4, 7, 3, 6), 1.), ((0, 1, 4, 5), MAL), ((7, 2, 3, 6), MAL)):
        x = 6.; B = [razmer(i, m) for i in row]; h = max(b[3] - b[1] for b in B); sh = 6. if m == 1 else 4.
        for i, b in zip(row, B): M.append((i, m, x - b[0], y + (h - (b[3] - b[1])) / 2 - b[1])); x += b[2] - b[0] + sh
        print('ряд y %.0f…%.0f, x до %.0f' % (y, y + h, x - sh)); y += h + (5. if m == 1 else 4.)
    k = kryuchok(); hb = k.buffer(W); y0 = M[8][3]
    for a in range(6):
        for b in range(5): KR.append(af.translate(k, 178 + a * 9.6 - hb.bounds[0], y - 4 - 14 - b * 13.5 - hb.bounds[1] + 0))
    KR = [q for q in KR if not (q.bounds[2] > 232 and q.bounds[3] > 220)]; print('крючков', len(KR), 'y', min(q.bounds[1] for q in KR), max(q.bounds[3] for q in KR)); o = O(TZ); NL = max(len(s[0]) for s in S)
    for l in range(NL):
        z = (l + 1) * H; o.layer(z); C = {TK: [], TZ: []}
        for i, m, x, y in M:
            if l < len(S[i][0]):
                for c in ('krasn', 'zoloto'): P = [p * m + (x, y) for c2, L in S[i][0][l] if c2 == c for p in L]; C[TK if c == 'krasn' else TZ].append((P, m)) if P else None
        if l < 6: C[TZ] += [([np.array(g.exterior.coords) for g in (q.buffer(W / 2),)], 1.) for q in KR]
        order = [o.tool, TZ if o.tool == TK else TK]; o.blow(0 if l == 0 else 60 if l < 2 else 110)
        for t in (TK, TZ):                                              # столбик цвета, которого в слое нет, строит тот, что в сопле
            if not C[t]: bashnya(o, t)
        for t in order:
            if not C[t]: continue
            if t != o.tool: o.smena(t)
            bashnya(o, t); rest = C[t]
            while rest:                                                  # ближайшая игрушка
                i = min(range(len(rest)), key=lambda i: math.hypot(rest[i][0][0][0][0] - o.x, rest[i][0][0][0][1] - o.y)); P, m = rest.pop(i); pechat(o, P, 18. if l == 0 else 32., W * m, 1.05 if l == 0 else 1.)
    if o.tool != TK: o.smena(TK); o.layer(NL * H + H); bashnya(o, TK)
    zt = NL * H + 1.; n = 0; o.raw(';kapli'); o.blow(90)
    for i, m, x, y in sorted(M, key=lambda q: (q[1], q[0])):                # бусины: сопло внутри капли, капля растёт вокруг него
        for _, c, a, b, R, l in S[i][1]:
            R = RB * m; h = 1.8 * m; e = math.pi * h * (3 * R * R + h * h) / 6 / FIL; X, Y, z = a * m + x, b * m + y, l * H
            o.raw('G1 E-1.0 F2400\nG0 Z%.2f F1200\nG0 X%.3f Y%.3f F9000\nG0 Z%.2f F1200\nG1 E1.0 F2100' % (zt, X, Y, z + .3), 2); v = 3.; o.raw('G1 E%.4f F%d' % (e * .45, v / FIL * 60), e * .45 * FIL / v); o.raw('G1 Z%.3f E%.4f F%.1f' % (z + .55 * h, e * .55, (.55 * h - .3) / (e * .55 * FIL / v) * 60), e * .55 * FIL / v)
            o.raw('G4 P400\nG1 E-1.2 F2700\nG1 Z%.3f F180\nG0 Z%.2f F900\nG1 E0.2 F1200' % (z + h + .8, zt), 3); o.x, o.y, o.z = X, Y, zt; o.et[TK] += e; n += 1
    g = [e * FIL * 1.27e-3 for e in o.et]; T = int(o.t); hd = HEAD.replace('bead weave (sumka shelkunchik)', 'satin stitch tree toys').format(hms='%dh %dm %ds' % (T // 3600, T % 3600 // 60, T % 60), slot='%d,%d' % tuple(sorted((sk, sz))), bed=80, temp=TEMP, t=TZ).replace('G90\n', 'M104 S%d T%d\nG90\n' % (IDLE, TK), 1)
    tl = TAIL.format(t=o.tool, g=','.join('%.2f' % q for q in g), gt=sum(g)).replace('M140 S0', ''.join('M104 S0 T%d\n' % t for t in range(4)) + 'M140 S0'); open(fn, 'w').write(hd + '\n'.join(o.b) + '\n' + tl); print('%d ч %d мин, %.1f г (фон %.1f, узор %.1f), смен %d, слоёв %d, капель %d' % (T // 3600, T % 3600 // 60, sum(g), g[TK], g[TZ], o.ch, NL, n)); return M
if __name__ == '__main__': a = sys.argv; main(a[1], int(a[2]) if len(a) > 2 else 1, int(a[3]) if len(a) > 3 else 3)
