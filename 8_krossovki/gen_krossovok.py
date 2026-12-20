"""Кроссовок из TPU без поддержек. Белый TPU, слот 2 (T1), 225°, стол 50.
Подошва — плиссе кольцами (зигзаг-кольца через 4 мм), низ и стелька — сплошные круговые слои.
Верх — звезда-плиссе одной стенкой: внутренние вершины складок по полости ноги, наружные — на D наружу.
Складки идут поперёк контура, поэтому на крыше носка (скат ~22°) каждый слой скользит вдоль граней складок и
ложится на предыдущий. Сверху — кромка (гладкие кольца). Логотипы модели не переносятся (складки их сглаживают).
Запуск: python3 gen_krossovok.py [масштаб=1.0]"""
import math, sys, pickle
import numpy as np, trimesh
from shapely.geometry import Polygon, LineString, Point, LinearRing
from shapely.ops import unary_union
from shapely import affinity
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally'); import gen3
import importlib.util as _iu
_sp = _iu.spec_from_file_location('lampa_gen', '/home/user/-/2_svetilniki/lampa_plisse/gen.py'); G = _iu.module_from_spec(_sp); _sp.loader.exec_module(G)
G.T = 1; CX = CY = 128.0
K = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
H, H0, W = 0.25, 0.3, 0.5
PITCH, D = 5.0, 5.0                     # шаг складок и глубина наружу (физика печати — одинаковые при любом масштабе)
import os
ZS = float(os.environ.get('ZS', 16.0 * K))   # верх подошвы (стелька)
ZMAX = float(os.environ.get('ZMAX', 1e9))     # короткий пробник: верх только до этой высоты
sc = trimesh.load('/home/user/-/8_krossovki/Krossovok_EU40.glb')
def conv(g):
    m = g.copy(); V = m.vertices * 1000; m.vertices = np.c_[V[:, 0], -V[:, 2], V[:, 1]]; return m
names = list(sc.geometry); up = conv(sc.geometry[[n for n in names if 'Верх' in n][0]]); so = conv(sc.geometry[[n for n in names if 'подош' in n][0]])
lo = np.minimum(up.bounds[0], so.bounds[0]); hi = np.maximum(up.bounds[1], so.bounds[1]); c0 = (lo + hi) / 2
Tm = np.eye(4); Tm[:3, 3] = [-c0[0], -c0[1], -lo[2]]
R = trimesh.transformations.rotation_matrix(math.radians(45), [0, 0, 1]); S_ = np.diag([K, K, K, 1.0])
Mx = trimesh.transformations.translation_matrix([CX, CY, 0]) @ R @ S_ @ Tm
up.apply_transform(Mx); so.apply_transform(Mx)

def section(m, z):
    s = m.section([0, 0, 1], [0, 0, z])
    if s is None: return []
    out = []
    for e in s.discrete:
        if len(e) > 3: out.append(e[:, :2])
    return out
def polys(m, z):
    rings = [Polygon(e).buffer(0) for e in section(m, z)]
    rings = [r for r in rings if not r.is_empty]
    if not rings: return None
    # even-odd: собрать сечение
    g = Polygon()
    for r in sorted(rings, key=lambda q: -q.area): g = g.symmetric_difference(r)
    return g
def cavity(z):
    """Полость ноги на высоте z: самая большая дыра в сечении верха (None — дыры нет)."""
    g = polys(up, z)
    if g is None: return None
    best = None
    for p in getattr(g, 'geoms', [g]):
        for h in p.interiors:
            q = Polygon(h)
            if best is None or q.area > best.area: best = q
    if best is None or best.area < 400 * K * K: return None
    return best.buffer(1.5, join_style=1).buffer(-1.5, join_style=1).simplify(0.08)

o = G.O()
def ring_path(P, start_xy=None):
    pts = list(P.exterior.coords) if hasattr(P, 'exterior') else list(P.coords)
    if start_xy is not None:
        i = min(range(len(pts) - 1), key=lambda j: (pts[j][0] - start_xy[0]) ** 2 + (pts[j][1] - start_xy[1]) ** 2)
        pts = pts[i:-1] + pts[:i + 1]
    return pts
def concentric(P, z, h, v, step=0.5, zig=0.0, gap=None, keep_outer=0):
    """Кольца внутрь контура. zig>0 — внутренние кольца зигзагом (плиссе-кольца) через gap."""
    k = 0; off = W / 2
    while True:
        Q = P.buffer(-off, join_style=1)
        if Q.is_empty: break
        for q in getattr(Q, 'geoms', [Q]):
            if q.area < 1.0: continue
            ring = LinearRing(q.exterior.coords)
            if zig > 0 and k >= keep_outer:
                L = ring.length; n = max(8, int(L / 4.0) * 2)
                pts = []
                for j in range(n * 4 + 1):
                    s = L * j / (n * 4); p = ring.interpolate(s); p2 = ring.interpolate((s + 0.3) % L)
                    tx, ty = p2.x - p.x, p2.y - p.y; tl = math.hypot(tx, ty) or 1
                    a = zig * math.sin(2 * math.pi * j / 4.0 * 0.5)      # период 8 точек = 4 мм
                    pts.append((p.x - ty / tl * a, p.y + tx / tl * a))
                o.run(pts, W, h, v)
            else:
                o.run(list(ring.coords), W, h, v)
        k += 1
        if zig > 0 and k >= keep_outer: off += gap
        else: off += step
    return

UX, UY = math.cos(math.radians(45)), math.sin(math.radians(45))       # ось стопы на столе
def lines(Pin, z, h, across):
    """across=False: волнистые полоски вдоль стопы через 4 мм (плиссе подошвы); True: сплошной слой поперёк них."""
    ax, ay = (-UY, UX) if across else (UX, UY); nx, ny = -ay, ax
    step = 0.5 if across else 4.0; t = -150.0; j = 0
    while t <= 150:
        a = (CX + nx * t - ax * 200, CY + ny * t - ay * 200); b = (CX + nx * t + ax * 200, CY + ny * t + ay * 200)
        gq = LineString([a, b]).intersection(Pin)
        for q in sorted([q for q in getattr(gq, 'geoms', [gq]) if q.geom_type == 'LineString' and q.length > 1.0], key=lambda q: q.coords[0][0] * ax + q.coords[0][1] * ay, reverse=bool(j % 2)):
            c = list(q.coords)
            if j % 2: c = c[::-1]
            if across: o.run(c, W, h, 25)
            else:
                (x0, y0), (x1, y1) = c[0], c[-1]; Ls = math.hypot(x1 - x0, y1 - y0); n = max(2, int(Ls / 0.5))
                pts = []
                for k_ in range(n + 1):
                    f = k_ / n; sd = 1.2 * math.sin(2 * math.pi * (f * Ls) / 4.0)
                    pts.append((x0 + (x1 - x0) * f + nx * sd, y0 + (y1 - y0) * f + ny * sd))
                o.run(pts, W, h, 30)
        t += step; j += 1

# ---------------- ПОДОШВА ----------------
ZC0 = 18.0 * K if ZS < 15.0 * K else 0.0      # тонкая подошва пробника: ниже — полость как на 18 мм модели (стенка вертикальная)
cav0 = cavity(max(ZS + 2.0, ZC0))
z = H0; i = 0
while z <= ZS + 1e-6:
    o.layer(z); h = H0 if i == 0 else H
    if i == 1: o.b.append("M106 S70")
    g = polys(so, min(z, ZS - 0.5))
    base = max(getattr(g, 'geoms', [g]), key=lambda q: q.area) if g is not None else cav0
    P = Polygon(base.exterior).union(cav0.buffer(D + 1.0, join_style=1)).buffer(0)
    P = P.buffer(0.8, join_style=1).buffer(-0.8, join_style=1)
    top0 = ZS - 0.76 < z <= ZS - 0.76 + H                              # первый слой стельки — поперёк волн (мост 4 мм)
    if z <= 0.8 or (z > ZS - 0.76 and not top0):                       # низ и стелька — сплошные
        concentric(P, z, h, 15 if i == 0 else 30)
    else:                                                               # 2 сплошных кольца снаружи + внутри полоски
        for k_ in range(2):
            Q = P.buffer(-(W / 2 + k_ * 0.5), join_style=1)
            for q in getattr(Q, 'geoms', [Q]): o.run(list(q.exterior.coords), W, h, 30)
        inner = P.buffer(-1.0 + 0.05 - W / 2, join_style=1)
        if top0: lines(inner, z, h, across=True)
        else: lines(inner, z, h, across=False)
    z = round(z + H, 4); i += 1
zsole = o.z

# ---------------- ВЕРХ ----------------
o.b.append("M106 S110")
pleats = None; ztop = None; nl = 0; Clast = None; Dk = D
z = round(zsole + H, 4)
def resample(C, step=0.4):
    r = LinearRing(C.exterior.coords); L = r.length; n = max(30, int(L / step))
    return r, L
while True:
    C = cavity(max(z, ZC0)) if z <= ZMAX else None
    if C is None: C = Clast; break
    if Clast is not None:                                               # крыша носка: полость сужается не быстрее 0,4 мм за слой
        C = C.union(Clast.buffer(-0.35, join_style=1)).buffer(0.3, join_style=1).buffer(-0.3, join_style=1)
        C = max(getattr(C, 'geoms', [C]), key=lambda q: q.area); C = Polygon(C.exterior).simplify(0.08)
    if not C.exterior.is_ccw: C = Polygon(list(C.exterior.coords)[::-1])
    r, L = resample(C)
    if pleats is None:
        n = max(12, int(round(L / PITCH))); pleats = [[r.interpolate(L * k / n), D, False] for k in range(n)]
    pl = sorted([[r.project(p[0]), p[1], p[2]] for p in pleats], key=lambda q: q[0])
    for j in range(len(pl)):                                            # слишком близко — складка плавно мельчает и уходит
        nb = pl[(j + 1) % len(pl)]; g = (nb[0] - pl[j][0]) % L
        if g < 3.0 and not pl[j][2] and not nb[2]: nb[2] = True
    new = []
    for j, q in enumerate(pl):                                          # слишком широко — новая складка с нулевой глубины
        new.append(q); nb = pl[(j + 1) % len(pl)]; g = (nb[0] - q[0]) % L
        if g > 8.0: new.append([(q[0] + g / 2) % L, -0.5, False])
    pl = []
    for q in new:
        q[1] = q[1] - 0.5 if q[2] else min(D, q[1] + 0.5)
        if q[2] and q[1] <= 0: continue
        pl.append(q)
    pl.sort(key=lambda q: q[0])
    def nrm(sv):
        p1 = r.interpolate((sv - 0.5) % L); p2 = r.interpolate((sv + 0.5) % L); tx, ty = p2.x - p1.x, p2.y - p1.y; tl = math.hypot(tx, ty) or 1
        return ty / tl, -tx / tl                                        # CCW: наружу — вправо от хода
    out = []; pleats = []
    for j, q in enumerate(pl):
        p = r.interpolate(q[0]); nx_, ny_ = nrm(q[0]); e = D - max(0.0, q[1])
        out.append((p.x + nx_ * e, p.y + ny_ * e)); pleats.append([p, q[1], q[2]])
        g = (pl[(j + 1) % len(pl)][0] - q[0]) % L; m = (q[0] + g / 2) % L
        pm = r.interpolate(m); nx_, ny_ = nrm(m); out.append((pm.x + nx_ * Dk, pm.y + ny_ * Dk))
    out.append(out[0])
    o.layer(z); o.run(out, W, H, 20); nl += 1
    ztop = z; Clast = C; z = round(z + H, 4)
# кромка: складки сходят на нет за 10 слоёв (наружные вершины идут внутрь 0,5 мм/слой — на складки), сверху 2 гладких кольца
r, L = resample(C)
for j in range(12):
    o.layer(z); Dk = max(0.0, D * (1 - (j + 1) / 10.0))
    if Dk > 0.3:
        out = []
        for q in pleats:
            sv = r.project(q[0]); p1 = r.interpolate((sv - 0.5) % L); p2 = r.interpolate((sv + 0.5) % L)
            out.append((q[0].x, q[0].y))
        pts = []
        sq = sorted((r.project(q[0]), q[1]) for q in pleats); sl = [t_[0] for t_ in sq]
        for k_, (sv, dd) in enumerate(sq):
            p = r.interpolate(sv); p1 = r.interpolate((sv - 0.5) % L); p2 = r.interpolate((sv + 0.5) % L)
            tx, ty = p2.x - p1.x, p2.y - p1.y; tl = math.hypot(tx, ty) or 1; e = min(Dk, D - max(0.0, dd))
            pts.append((p.x + ty / tl * e, p.y - tx / tl * e))
            g = (sl[(k_ + 1) % len(sl)] - sv) % L; m = (sv + g / 2) % L
            pm = r.interpolate(m); p1 = r.interpolate((m - 0.5) % L); p2 = r.interpolate((m + 0.5) % L)
            tx, ty = p2.x - p1.x, p2.y - p1.y; tl = math.hypot(tx, ty) or 1
            pts.append((pm.x + ty / tl * Dk, pm.y - tx / tl * Dk))
        pts.append(pts[0]); o.run(pts, W, H, 15)
    else:
        o.run(list(C.exterior.coords), W, H, 15)
    z = round(z + H, 4)
o.b.append("G1 E-0.8 F2400"); o.b.append("G0 Z%.3f F1200" % (o.z + 10))
name = "Krossovok_EU40_TPU%s.gcode" % ("" if K == 1 else "_proba%d" % round(K * 100) + ("_nosok" if ZMAX < 1e8 else ""))
tt = int(o.t + 240); g_ = o.e * G.AF / 1000 * 1.21
head = gen3.HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S225").replace("M140 S85", "M140 S50").replace("M190 S85", "M190 S50").replace("star weave (vaza kally)", "Krossovok TPU")
with open(name, "w") as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (tt // 3600, tt % 3600 // 60, tt % 60), slot=2, t=1))
    fh.write("\n".join(o.b) + "\n"); fh.write(gen3.TAIL.format(t=1, g="0.00,%.2f,0.00,0.00" % g_, gt=g_).replace("PETG", "TPU"))
print("%s: %d ч %d мин, %.1f г, подошва до %.2f, верх %d слоёв до %.2f, слоёв %d" % (name, tt // 3600, tt % 3600 // 60, g_, zsole, nl, ztop or 0, o.L))
