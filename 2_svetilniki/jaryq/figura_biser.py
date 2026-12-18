"""Фигура Jaryq бисером: стенка 2 нити, по наружной поверхности бусины-капли (ряд каждые 1,6 мм, шаг 2,2 мм, ряды
со сдвигом на полшага), внутри редкая сетка 4 мм, верх/низ сплошные 0,8 мм. Один цвет — слот 2 (коричневый).
Без опор: под руками и подбородком уже заливка 45°. Штифты убраны — фигура ставится на коврик (капля клея)."""
import math, sys, pickle, numpy as np, trimesh
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
D = __file__.rsplit('/', 1)[0]
sys.path.insert(0, D + '/../../3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
W = 0.45; T = 1
def K(w, h): return w * h / (0.75 * 0.3)
P = pickle.load(open(sys.argv[1], 'rb'))
ms = [trimesh.Trimesh(v, f, process=True) for n, (v, f) in P.items() if 'pin' not in n]
Z0 = min(m.bounds[0][2] for m in ms); Z1 = max(m.bounds[1][2] for m in ms)
lo = np.min([m.bounds[0] for m in ms], 0); hi = np.max([m.bounds[1] for m in ms], 0)
DX, DY = 128 - (lo[0] + hi[0]) / 2, 128 - (lo[1] + hi[1]) / 2
def sec(z):
    ps = []
    for m in ms:
        if not (m.bounds[0][2] < z < m.bounds[1][2]): continue
        s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if s is None: continue
        for d in s.discrete:
            if len(d) >= 4 and np.allclose(d[0], d[-1], atol=0.05):
                p = Polygon(d[:, :2] + [DX, DY]).buffer(0)
                if p.area > 0.05: ps.append(p)
    # вложенные контуры одной детали = полости детали: объединяем XOR-ом не нужно — детали сплошные, берём объединение
    return unary_union(ps).buffer(0.05).buffer(-0.05) if ps else Polygon()
def geoms(g):
    if g.is_empty: return []
    return [x for x in (g.geoms if hasattr(g, 'geoms') else [g]) if not x.is_empty and x.geom_type == 'Polygon']
o = Out()
def path(c, z, f, k):
    c = list(c)
    if len(c) < 2: return
    if math.hypot(c[0][0] - o.x, c[0][1] - o.y) > 0.01: o.mv(c[0][0], c[0][1], z)
    for x, y in c[1:]: o.ex(x, y, z, f, k)
def lines(reg, z, ang, f, k, step):
    if reg.is_empty: return
    ca, sa = math.cos(ang), math.sin(ang); c = reg.centroid; Rr = 40; t = -Rr; n = 0
    while t <= Rr:
        a = (c.x - Rr * ca - t * sa, c.y - Rr * sa + t * ca); b = (c.x + Rr * ca - t * sa, c.y + Rr * sa + t * ca)
        it = reg.intersection(LineString([a, b]))
        fr = [list(g.coords) for g in ([it] if it.geom_type == 'LineString' else getattr(it, 'geoms', [])) if g.geom_type == 'LineString' and g.length >= 0.4]
        if fr:
            pj = lambda p: (p[0] - a[0]) * ca + (p[1] - a[1]) * sa
            fr = [q if pj(q[0]) <= pj(q[-1]) else q[::-1] for q in fr]; fr.sort(key=lambda q: pj(q[0]))
            if n % 2: fr = [q[::-1] for q in fr[::-1]]
            for p in fr: path(p, z, f, k)
            n += 1
        t += step
zs = [round(Z0 + 0.25, 3)]
while zs[-1] + 0.2 <= Z1 - 0.05: zs.append(round(zs[-1] + 0.2, 3))
A = [sec(z - 0.1) for z in zs]
NB = 4; beads = 0
for i, z in enumerate(zs):
    h = 0.25 if i == 0 else 0.2; k = K(W, h) * (1.1 if i == 0 else 1.0); f = 900 if i == 0 else 1500
    o.layer(z); t0 = o.t
    if i == 1: o.b.append("M106 S200")
    a = A[i]
    up = A[i]
    for j in range(i + 1, min(len(A), i + 1 + NB)): up = up.intersection(A[j])
    if i + NB >= len(A): up = Polygon()
    dn = A[i]
    for j in range(max(0, i - NB), i): dn = dn.intersection(A[j])
    if i < NB: dn = Polygon()
    bead_row = i >= 6 and i % 8 == 0
    for p in geoms(a):
        w1 = p.buffer(-W / 2, join_style=1)
        for q in geoms(w1):
            ext = list(q.exterior.coords)
            path(ext, z, f, k)
            if bead_row and q.exterior.length > 6:                      # бусины по наружной стенке
                L = q.exterior; n = int(L.length // 2.2); sh = 0.5 * ((i // 8) % 2)
                for m_ in range(n):
                    d = (m_ + sh) * L.length / n; pt = L.interpolate(d); pt2 = L.interpolate(min(L.length, d + 0.3))
                    tx, ty = pt2.x - pt.x, pt2.y - pt.y; nn = math.hypot(tx, ty) or 1
                    nx, ny = ty / nn, -tx / nn                          # наружу (контур против часовой)
                    if not q.exterior.is_ccw: nx, ny = -nx, -ny
                    bx, by = pt.x + nx * 0.35, pt.y + ny * 0.35
                    o.mv(bx, by, z, f=6000, lift=False); o.b.append("G1 E0.38 F240"); o.e += 0.38; o.t += 0.6
                    o.b.append("G0 Z%.3f F1200" % (z + 0.3)); o.b.append("G0 Z%.3f F1200" % z); beads += 1
            for hh in q.interiors: path(list(hh.coords), z, f, k)
        w2 = p.buffer(-W * 1.45, join_style=1)
        for q in geoms(w2):
            path(list(q.exterior.coords), z, f, k)
            for hh in q.interiors: path(list(hh.coords), z, f, k)
        R = p.buffer(-W * 1.9, join_style=1)
        if R.is_empty: continue
        solid = R.difference(up.buffer(-0.6)).union(R.difference(dn.buffer(-0.6))).intersection(R).buffer(0.3).intersection(R)
        sparse = R.difference(solid)
        if not solid.is_empty and solid.area > 0.2: lines(solid, z, math.pi / 4 * (1 if i % 2 else -1), 2400, k * 1.0, W)
        if not sparse.is_empty and sparse.area > 1: lines(sparse, z, (i % 2) * math.pi / 2, 3600, K(0.5, h), 4.0)
    if o.t - t0 < 10:                                                    # мелкий слой: дать остыть
        o.mv(o.x + 15, o.y, z + 2); o.b.append("G4 P%d" % int((10 - (o.t - t0)) * 1000)); o.t += 10 - (o.t - t0)
t = int(o.t + 120); g = o.e * math.pi * (FIL / 2) ** 2 / 1000 * 1.24
out = D + "/Jaryq_figura_biser.gcode"
with open(out, "w") as fh:
    fh.write(HEAD.replace("star weave (vaza kally)", "Jaryq figure: beads").format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="2", t=T))
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=T, g="0.00,%.2f,0.00,0.00" % g, gt=g))
print("%s: %d ч %d мин, %.1f г, слоёв %d, бусин %d, высота %.1f" % (out, t // 3600, t % 3600 // 60, g, o.L, beads, Z1 - Z0))
