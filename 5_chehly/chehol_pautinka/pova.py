"""Чехол Tecno Pova 6 нашим способом (без опор): губка к экрану на столе, спинка сверху.
Борта — гибрид: снаружи и изнутри TPU (слот 2, чёрный), внутри ядро PETG (слот 1).
Спинка: где под ней пусто — паутинка (кольца от опоры внутрь, каждое на половине предыдущего), 2 слоя креста, дальше PETG.
Сверху (0,6 мм) — рисунок «Золотая Орда»: фон — красный (слот 4), золото и белое — жёлтый (слот 1), бирюза — зелёный (слот 3); спинка ровная.
Надпись на боку (выпуклая) — TPU вместе с бортом.
Мусор при смене — на стол слева спереди. Запуск: python3 s23.py (нужны objs.pkl и fill.pkl рядом)."""
import math, pickle, sys, numpy as np, trimesh
from shapely.geometry import Polygon, LineString, MultiLineString, Point
from shapely.ops import unary_union
D = __file__.rsplit('/', 1)[0]
sys.path.insert(0, D + '/../../3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
PETG, TPU, GREEN, RED, YEL = 0, 1, 2, 3, 0
TEMP = {0: 240, 1: 230, 2: 240, 3: 240}
DRAW = {'print_color_2': YEL, 'print_color_3': GREEN, 'print_color_4': YEL}
W = 0.45
def K(w, h): return w * h / (0.75 * 0.3)

objs = pickle.load(open(D + '/pova_objs.pkl', 'rb'))
TOPZ = 10.9
M = np.array([[-1, 0, 0, 128.0], [0, 1, 0, 128], [0, 0, -1, TOPZ], [0, 0, 0, 1]], float)
def mesh(V, T):
    m = trimesh.Trimesh(V, T, process=True); m.apply_transform(M); return m
shell = [mesh(*objs['case_shell']), mesh(*pickle.load(open(D + '/pova_fill.pkl', 'rb'))), mesh(*objs['side_engraving'])]
engr = mesh(*objs['side_engraving'])
cols = {k: mesh(*objs[k]) for k in DRAW}

def sec(m, z):
    s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if s is None: return Polygon()
    g = Polygon()
    for d in s.discrete:
        if len(d) > 3: g = g.symmetric_difference(Polygon(d[:, :2]).buffer(0))
    return g.buffer(0)
def geoms(g):
    if g.is_empty: return []
    return [x for x in (g.geoms if hasattr(g, 'geoms') else [g]) if not x.is_empty]

o = Out(); o.tool = PETG; o.ch = 0; o.et = [0.0] * 4; o.e0 = 0.0
def tool(t, z):
    if t == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    n = o.ch; px = 8 + (n % 9) * 5.5; py = 8 + (n // 9 % 6) * 5.5
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM109 S%d T%d' % (z + 3, 180 if o.tool == TPU else 190, o.tool, t, TEMP[t], t))
    o.b.append('G0 X%.3f Y%.3f F9000\nG1 E3.5 F%d\nG1 E2.5 F300\nG4 P500\nG1 E-1.2 F2400\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000' %
               (px, py, 400 if t == TPU else 1200, px + 4, py, px - 2, py))
    o.b.append('G1 E1.1 F1800'); o.t += 40; o.x, o.y, o.z = px - 2, py, z + 3; o.tool = t; o.ch += 1

def path(coords, z, f, k):
    c = list(coords)
    if len(c) < 2: return
    d = math.hypot(c[0][0] - o.x, c[0][1] - o.y)
    if d > 15: o.mv(c[0][0], c[0][1], z)
    else:                                                    # короткий переезд по слою — без подъёма
        o.b.append("G0 X%.3f Y%.3f F12000" % (c[0][0], c[0][1])); o.t += d / 200 + 0.05; o.x, o.y = c[0][0], c[0][1]
    for x, y in c[1:]: o.ex(x, y, z, f, k)
def rings(g, z, f, k):
    for p in geoms(g):
        if p.geom_type != 'Polygon': continue
        path(p.exterior.coords, z, f, k)
        for h in p.interiors: path(h.coords, z, f, k)
def concentric(reg, z, f, k):
    d = W / 2
    while True:
        g = reg.buffer(-d, join_style=1)
        if g.is_empty or g.area < 0.3: break
        rings(g, z, f, k); d += W * 0.95
def lines(reg, z, ang, f, k, colour=None, step=W):
    """нити под углом ang; colour(x,y) -> bool режет нить на куски своего цвета"""
    if reg.is_empty: return
    ca, sa = math.cos(ang), math.sin(ang); c = reg.centroid; R = 110; t = -R; n = 0
    while t <= R:
        a = (c.x - R * ca - t * sa, c.y - R * sa + t * ca); b = (c.x + R * ca - t * sa, c.y + R * sa + t * ca)
        fr = [list(g.coords) for g in geoms(reg.intersection(LineString([a, b]))) if g.geom_type == 'LineString' and g.length >= 0.5]
        if fr:
            proj = lambda p: (p[0] - a[0]) * ca + (p[1] - a[1]) * sa
            fr = [f if proj(f[0]) <= proj(f[-1]) else f[::-1] for f in fr]; fr.sort(key=lambda f: proj(f[0]))
            if n % 2: fr = [f[::-1] for f in fr[::-1]]         # змейкой: соседние нити без длинных переездов
            for p in fr:
                if colour is None: path(p, z, f, k); continue
                (x0, y0), (x1, y1) = p[0], p[-1]; Lg = math.hypot(x1 - x0, y1 - y0); m = max(2, int(Lg / 0.25)); run = []
                for i in range(m + 1):
                    x = x0 + (x1 - x0) * i / m; y = y0 + (y1 - y0) * i / m
                    if colour(x, y): run.append((x, y))
                    else:
                        if len(run) > 1: path(run, z, f, k)
                        run = []
                if len(run) > 1: path(run, z, f, k)
            n += 1
        t += step
def web(N, P, z, k):
    """паутинка: фронт от опоры P внутрь области N, шаг 0,4 — каждая нить наполовину на предыдущей"""
    d = 0.25
    while d < 60:
        G = P.buffer(d, join_style=1)
        if N.difference(G.buffer(0.2)).area < 0.3: break
        f = 360 if d < 4 else (480 if d < 10 else 720)
        cut = G.boundary.intersection(N)
        for g in geoms(cut):
            for q in (g.geoms if hasattr(g, 'geoms') else [g]):
                if q.geom_type == 'LineString' and q.length > 0.4: path(q.coords, z, f, k)
        d += 0.4

def twill(x, y):                                   # карбон-саржа 2×2, клетка 2 мм под 45°
    u = (x + y) / 1.4142; v = (x - y) / 1.4142
    return (math.floor(u / 3.0) + math.floor(v / 6.0)) % 2 == 0

PI = max(geoms(sec(shell[0], TOPZ - 5.0)), key=lambda p: p.area)
PI = Polygon(PI.interiors[0]) if PI.interiors else PI      # полость под телефон (вид сверху)
PIc = PI.buffer(-1.0)
zs = [0.25]
while zs[-1] + 0.2 <= TOPZ + 0.06: zs.append(round(zs[-1] + 0.2, 3))
prev = Polygon(); webreg = Polygon(); cross = 0; L = 0
for i, z in enumerate(zs):
    h = 0.25 if i == 0 else 0.2; zo = TOPZ - (z - h / 2)        # высота в координатах модели (0 — наружная сторона спинки)
    o.layer(z); k = K(W, h) * (1.1 if i == 0 else 1.0)
    fT = 900 if i == 0 else 1200; fP = 900 if i == 0 else 1800
    if i == 1: o.b.append("M106 S110")
    S = unary_union([sec(m, z - h / 2) for m in shell]).buffer(0) if zo > 0 else Polygon()
    zc = TOPZ - min(zo, 0.3) if zo > 0 else z - h / 2          # рисунок вдавлен на 0,6 мм: ниже 0,4 — тот же контур
    DR = {k_: sec(m, zc) for k_, m in cols.items()}
    if zo <= 0:                                             # рельеф рисунка
        for t in sorted(set(DRAW.values()), key=lambda t: t != o.tool):
            reg = unary_union([DR[k_] for k_ in DRAW if DRAW[k_] == t])
            if reg.area < 0.3: continue
            tool(t, z); rings(reg.buffer(-W / 2), z, 1200, k); lines(reg.buffer(-W), z, math.pi / 4 * (1 if L % 2 else -1), 1500, k)
        L += 1; continue
    N = S.difference(prev.buffer(0.35)).buffer(-0.3).buffer(0.3) if not prev.is_empty else Polygon()
    if N.area < 1: N = Polygon()
    if N.area > 500: webreg = N; cross = 2
    tpu_rings = [g for g in geoms(S.buffer(-0.25, join_style=1).boundary) if not PIc.contains(g.representative_point())] if hasattr(S.buffer(-0.25), 'boundary') else []
    if zo < 0.6:                                            # верхняя кожа: чёрный край, карбон и рисунок
        C = S.buffer(-0.75, join_style=1)
        Dk = {t: unary_union([DR[k_] for k_ in DRAW if DRAW[k_] == t]).intersection(C) for t in set(DRAW.values())}
        allD = unary_union(list(Dk.values())); carb = C.difference(allD)
        order = [o.tool] + [t for t in (TPU, GREEN, RED, YEL) if t != o.tool]
        for t in order:
            if t == TPU and tpu_rings:
                tool(TPU, z)
                for g in tpu_rings: path(g.coords, z, fT, K(0.5, h))
            if t == RED and carb.area > 1:                       # фон без рисунка — красный
                tool(RED, z); lines(carb, z, math.pi / 4 * (1 if L % 2 else -1), 2400, K(0.55, h), step=0.55)
            if False:
                if zo >= 0.2:                                    # под верхним слоем — сплошной красный, быстро
                    if t == RED: tool(RED, z); lines(carb, z, math.pi / 4 * (1 if L % 2 else -1), 2400, K(0.55, h), step=0.55)
                else:                                            # верхний слой — саржа: нити вдоль клеток (по 6 мм)
                    tool(t, z); lines(carb, z, -math.pi / 4, 1800, k, colour=(lambda x, y: twill(x, y)) if t == RED else (lambda x, y: not twill(x, y)))
            if t in Dk and Dk[t].area > 0.3:
                tool(t, z); lines(Dk[t], z, -math.pi / 4, 1500, k)
        prev = S; L += 1; continue
    core = S.buffer(-0.5, join_style=1).union(S.buffer(-0.2).intersection(PIc)).difference(N)
    first = [TPU, PETG] if L % 2 == 0 else [PETG, TPU]
    if o.tool in first: first = [o.tool] + [t for t in first if t != o.tool]
    for t in first:
        if t == TPU and tpu_rings:
            tool(TPU, z)
            for g in tpu_rings: path(g.coords, z, fT, K(0.5, h))
        if t == PETG:
            tool(PETG, z)
            if cross > 0 and N.is_empty:
                inner = core.intersection(webreg); rest = core.difference(webreg)
                concentric(rest, z, fP, k); lines(inner, z, 0 if cross == 2 else math.pi / 2, 2400, K(0.55, h), step=0.55)
            elif not webreg.is_empty:                        # сплошная спинка: внутри — быстрыми широкими нитями
                inner = core.intersection(webreg.buffer(-1)); rest = core.difference(webreg.buffer(-1))
                concentric(rest, z, fP, k); lines(inner, z, math.pi / 4 * (1 if L % 2 else -1), 3000, K(0.55, h), step=0.55)
            else: concentric(core, z, fP, k)
            if not N.is_empty:
                o.b.append("M106 S255"); web(N, prev, z, k); o.b.append("M106 S110")
    if N.is_empty and cross > 0: cross -= 1
    prev = S; L += 1
o.et[o.tool] += o.e - o.e0
t = int(o.t + 240); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.24; g = (o.e + 6 * o.ch) * kk
gs = ",".join("%.2f" % (e * kk) for e in o.et)
head = HEAD.replace("M140 S85", "M140 S70").replace("M190 S85", "M190 S70").replace("star weave (vaza kally)", "Pova 6 case: web lid + hybrid sides")
out = D + "/Pova6_pautinka_gibrid.gcode"
with open(out, "w") as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="1,2,3,4", t=PETG))
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g=gs, gt=g).replace("PETG;PETG;PETG;PETG", "PETG;TPU;PETG;PETG"))
pickle.dump(o.pts, open("/tmp/claude-0/s/129253375569/scratchpad/pova/pts.pkl", "wb"))
print("%s: %d ч %d мин, %.1f г (%s), слоёв %d, смен %d" % (out, t // 3600, t % 3600 // 60, g, gs, o.L, o.ch))
