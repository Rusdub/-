"""Ваза по вашей STL (форма не меняется): режем модель плоскими слоями 0,3 мм и каждый слой печатаем
«звездой»: наружная поверхность модели — кончики зубцов (шаг 4 мм, глубина 2,2 мм внутрь стенки, полосы через 4 мм
со сдвигом на пол-зуба), внутренняя поверхность — гладкая сплошная нить. Дно и места без полости — сплошные кольца.
Запуск: python3 gen_stl.py модель.stl [слот]"""
import math, sys
import numpy as np, trimesh
from shapely.geometry import Polygon, LinearRing
from shapely.ops import unary_union
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from gen3 import Out, HEAD, TAIL, EMM, FIL, BX, BY

H, W = 0.3, 0.75
PITCH, DEPTH, BAND = 4.0, 2.2, 4.0
FLOOR = 1.2                                   # сплошное дно, мм
SYM = True                                    # горла одинаковые (в STL одно горло ниже другого)
ROUND = 6.0                                   # радиус скругления стыка рукавов, мм

def polys(mesh, z):
    s = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if s is None: return []
    loops = [Polygon(d[:, :2]).buffer(0) for d in s.discrete if len(d) > 3]
    loops = [l for l in loops if l.area > 2]
    loops.sort(key=lambda p: -p.area)
    out = []                                  # чётность вложенности: внешний контур — тело, внутри — полость
    for l in loops:
        depth = sum(1 for o in loops if o is not l and o.area > l.area and o.contains(l.representative_point()))
        if depth % 2 == 0: out.append([l, []])
        else:
            for o in out:
                if o[0].contains(l.representative_point()): o[1].append(l); break
    res = []
    for ext, holes in out:
        p = ext
        for h in holes: p = p.difference(h)
        res.append((p.buffer(0), len(holes) > 0))
    if SYM and res:                               # оба рукава одинаковые: слой + он же, повёрнутый на 180° вокруг оси ножки
        from shapely import affinity
        U = unary_union([p for p, _ in res]); U = unary_union([U, affinity.rotate(U, 180, origin=(0, 0))]).buffer(0)
        gs = list(U.geoms) if hasattr(U, 'geoms') else [U]
        res = [(g, len(g.interiors) > 0) for g in gs if g.area > 1]
    return res

def ring_pts(ring, step=0.3):
    ring = LinearRing(ring.coords)
    if not ring.is_ccw: ring = LinearRing(list(ring.coords)[::-1])
    L = ring.length; n = max(12, int(L / step))
    pts = np.array([ring.interpolate(L * i / n).coords[0] for i in range(n)])
    return pts, L

def star_loop(ring, z, band, outer=None):
    """кончики зубцов на поверхности модели, впадины внутрь на DEPTH; начало отсчёта — самая правая точка (стабильно по слоям)"""
    pts, L = ring_pts(ring)
    i0 = int(np.argmax(pts[:, 0])); pts = np.roll(pts, -i0, axis=0)
    n = len(pts); N = max(8, round(L / PITCH)); ph = 0.5 * (band % 2)
    nxt = np.roll(pts, -1, 0); prv = np.roll(pts, 1, 0); tg = nxt - prv
    tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-9
    nin = np.stack([-tg[:, 1], tg[:, 0]], 1)          # для CCW внутрь — влево
    u = np.arange(n) / n * N + ph; q = u - np.floor(u)
    d = DEPTH * (1 - np.abs(2 * q - 1))
    if outer is not None:                              # срезанный край горла: зубцы только снаружи, изнутри — гладко
        hull = outer.convex_hull.exterior
        from shapely.geometry import Point
        on = np.array([hull.distance(Point(x, y)) < 0.5 for x, y in pts], float)
        on = np.convolve(np.r_[on[-6:], on, on[:6]], np.ones(13) / 13, 'same')[6:-6]   # плавный переход у концов
        d = d * on
    d = d + W / 2
    out = pts + nin * d[:, None]
    return np.vstack([out, out[:1]])

def offset_loops(poly, d):
    g = poly.buffer(-d, join_style=1)
    if g.is_empty: return []
    gs = list(g.geoms) if hasattr(g, 'geoms') else [g]
    return [np.array(x.exterior.coords) for x in gs if x.area > 0.5] + [np.array(i.coords) for x in gs for i in x.interiors]

def draw(o, pts, z, f, k=1.0):
    o.mv(BX + pts[0][0], BY + pts[0][1], z)
    for x, y in pts[1:]: o.ex(BX + x, BY + y, z, f, k)

COLS = [0, 1, 2, 3]          # слоты: жёлтый, фиолетовый, зелёный, красный
CBLOCK = 8.0                  # цвет меняется каждые 8 мм (2 полосы звезды)

def change(o, fr, to, z, hx, hy, n):
    """смена цвета, мусор внутрь трубы (над пустотой рукава)"""
    a = 1.3 * n; px = hx + 2 * math.cos(a); py = hy + 2 * math.sin(a)
    o.b.append('G1 E-3 F1800\nG1 Z%.3f F1500\nM104 S191 T%d\nT%d\nM109 S236 T%d' % (z + 3, fr, to, to))
    o.b.append('G0 X%.3f Y%.3f F9000\nG1 E3.5 F1200\nG1 E3.0 F300\nG4 P600\nG1 E-1.5 F2700\nG4 P300\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000' % (px, py, px + 3, py, px - 3, py))
    o.b.append('G1 E1.4 F1800')
    o.t += 40; o.x, o.y, o.z = px, py, z + 3

def build(mesh, slot):
    o = Out(); o.b.append("M104 S236 T%d" % COLS[0]); o.tool = COLS[0]; o.ch = 0; o.et = [0.0] * 4
    top = mesh.bounds[1][2]; z = H; L = 0
    while z <= top - 0.05:
        o.layer(z); band = int(z // BAND)
        f = 900 if L < 2 else 1500; k = 1.12 if L == 0 else 1.0
        PL = polys(mesh, z - H / 2)
        want = COLS[int(max(0.0, z - FLOOR) // CBLOCK) % len(COLS)] if z > FLOOR else COLS[0]
        if want != o.tool:
            hs = [Polygon(h) for p, _ in PL for q in (p.geoms if hasattr(p, 'geoms') else [p]) for h in q.interiors]
            if hs:
                c = max(hs, key=lambda g: g.area).centroid
                o.et[o.tool] += o.e - o.e0 if hasattr(o, 'e0') else o.e
                o.e0 = o.e
                change(o, o.tool, want, z, c.x + BX, c.y + BY, o.ch); o.tool = want; o.ch += 1
        for poly, hollow in PL:
            parts = list(poly.geoms) if hasattr(poly, 'geoms') else [poly]
            for p in parts:
                if p.area < 1: continue
                if z > FLOOR and not p.interiors and p.area / max(1e-3, p.length) < 2.2:   # срезанный край горла — тоже звездой
                    draw(o, star_loop(p.exterior, z, band, outer=p), z, f, k)
                    continue
                if z <= FLOOR or not p.interiors and not hollow:     # дно и сплошные места — кольцами внутрь
                    d = W / 2
                    while True:
                        ls = offset_loops(p, d)
                        if not ls: break
                        for l in ls: draw(o, l, z, f, k)
                        d += W * 0.92
                    continue
                inner = len(p.interiors) >= 2 or z > 0.75 * top   # гладко внутри: низ, середина (рукава слиты), горловины
                for h in (p.interiors if inner else []):       # гладкая внутренняя стенка
                    hl = Polygon(h).buffer(W / 2, join_style=1)
                    draw(o, np.array(hl.exterior.coords), z, f, k)
                ext = Polygon(p.exterior).buffer(ROUND, join_style=1).buffer(-ROUND, join_style=1)   # стыки рукавов — скруглены, без острых углов
                if hasattr(ext, 'geoms'): ext = max(ext.geoms, key=lambda g: g.area)
                draw(o, star_loop(ext.exterior, z, band), z, f, k)   # звезда снаружи
        if L == 1: o.b.append("M106 S170")
        z = round(z + H, 3); L += 1
    return o

if __name__ == "__main__":
    src = sys.argv[1]; S = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    mesh = trimesh.load(src)
    mesh.apply_translation([0, 0, -mesh.bounds[0][2]])
    f0 = unary_union([p for p, _ in polys(mesh, 1.0)]).centroid          # ось — центр ножки (вокруг неё рукава симметричны)
    mesh.apply_translation([-f0.x, -f0.y, 0])
    o = build(mesh, S)
    o.et[o.tool] += o.e - getattr(o, 'e0', 0.0)
    t = int(o.t + 180); k = math.pi * (FIL / 2) ** 2 / 1000 * 1.27
    g = (o.e + 6.5 * o.ch) * k
    gs = ["%.2f" % (e * k) for e in o.et]
    out = "vaza_iz_stl_zvezda.gcode"
    with open(out, "w") as fh:
        fh.write(HEAD.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="1,2,3,4", t=COLS[0]))
        fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g=",".join(gs), gt=g))
    import pickle; pickle.dump(o.pts, open("/tmp/claude-0/-home-user--/ad066143-3e20-5ec4-8667-cc54b6dff996/scratchpad/stl_pts.pkl", "wb"))
    print("%s: %d ч %d мин, %.1f г, слоёв %d, смен %d" % (out, t // 3600, t % 3600 // 60, g, o.L, o.ch))
