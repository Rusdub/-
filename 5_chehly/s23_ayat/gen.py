"""Чехол Galaxy S23 Ultra: спинка вниз на столе.
Борта, губки и кромка спинки — белый TPU (слот 2), гнутся. Спинка — прозрачный PETG (слот 3).
В спинке заподлицо светящийся PETG (слот 1): Аят аль-Курси по кругу с каймой-фестонами и «Аллах» справа от камеры.
Светятся только буквы и Аллах — на всю толщину спинки, 250°, 17 мм/с, поток 105 %, обдув 27 %."""
import math, pickle, sys, os, numpy as np, trimesh
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
from shapely import affinity
D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D + '/../../3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
import skimage.measure as skm
import art
GLOW, TPU, CLEAR = 0, 1, 2                      # слот 1 — светящийся PETG, 2 — белый TPU, 3 — прозрачный PETG
TEMP = {GLOW: 250, TPU: 225, CLEAR: 245}
W = 0.45
def K(w, h): return w * h / (0.75 * 0.3)
SRC = D + '/../chehol_pautinka'
objs = pickle.load(open(SRC + '/objs.pkl', 'rb'))
M = np.array([[1, 0, 0, 128], [0, 1, 0, 128], [0, 0, 1, 0], [0, 0, 0, 1]], float)
def mesh(V, T):
    m = trimesh.Trimesh(V, T, process=True); m.apply_transform(M); return m
shell = [mesh(*objs['case_shell'][:2]), mesh(*pickle.load(open(SRC + '/fill.pkl', 'rb'))[:2])]
ZT = 11.9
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

# рисунок -> многоугольники в координатах стола (вид снаружи зеркалится: стол x = 128 - X)
am = art.build(); np.save(D + '/art.npy', am)
G = Polygon()
for c in skm.find_contours(np.pad(am, 1).astype(float), 0.5):
    if len(c) < 4: continue
    pts = [(128 - (art.X0 + (x - 1 + 0.5) / art.PX), 128 + (art.Y1 - (y - 1 + 0.5) / art.PX)) for y, x in c]
    G = G.symmetric_difference(Polygon(pts).buffer(0))
G = G.buffer(0).simplify(0.03)
print('рисунок %.0f мм², частей %d' % (G.area, len(geoms(G))))

o = Out(); o.tool = CLEAR; o.ch = 0; o.et = [0.0] * 4; o.e0 = 0.0
def tool(t, z):
    if t == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    n = o.ch; px = 8 + (n % 9) * 5.5; py = 8 + (n // 9 % 6) * 5.5          # сброс на стол спереди слева
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM109 S%d T%d' % (z + 3, 180 if o.tool == TPU else 190, o.tool, t, TEMP[t], t))
    o.b.append('G0 X%.3f Y%.3f F9000\nG1 E3.5 F%d\nG1 E2.5 F300\nG4 P500\nG1 E-1.2 F2400\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000' %
               (px, py, 400 if t == TPU else 1200, px + 4, py, px - 2, py))
    o.b.append('G1 E1.1 F1800'); o.t += 40; o.x, o.y, o.z = px - 2, py, z + 3; o.tool = t; o.ch += 1
def path(coords, z, f, k):
    c = list(coords)
    if len(c) < 2: return
    d = math.hypot(c[0][0] - o.x, c[0][1] - o.y)
    if o.tool == TPU and d > 1.0:                    # TPU течёт: на каждом переезде отвод 1 мм и подъём
        o.b.append("G1 E-1.0 F1800\nG0 Z%.3f F1500\nG0 X%.3f Y%.3f F9000\nG0 Z%.3f F1500\nG1 E1.0 F1200" % (z + 0.3, c[0][0], c[0][1], z))
        o.t += d / 150 + 0.6; o.x, o.y = c[0][0], c[0][1]
    elif d > 15: o.mv(c[0][0], c[0][1], z)
    else: o.b.append("G0 X%.3f Y%.3f F12000" % (c[0][0], c[0][1])); o.t += d / 200 + 0.05; o.x, o.y = c[0][0], c[0][1]
    for x, y in c[1:]: o.ex(x, y, z, f, k)
    if o.tool == TPU and len(c) > 2 and math.hypot(c[0][0] - c[-1][0], c[0][1] - c[-1][1]) < 0.05:   # замкнутое кольцо: протереть по шву 2 мм без подачи
        (x0, y0), (x1, y1) = c[0], c[1]; L = math.hypot(x1 - x0, y1 - y0) + 1e-9; t = min(1.0, 2.0 / L)
        o.b.append("G1 E-0.6 F1800\nG0 X%.3f Y%.3f F3000\nG1 E0.6 F1200" % (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
        o.x, o.y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
def rings(g, z, f, k):
    for p in geoms(g):
        if p.geom_type != 'Polygon': continue
        path(p.exterior.coords, z, f, k)
        for h in p.interiors: path(h.coords, z, f, k)
def concentric(reg, z, f, k, n=99):
    d = W / 2; i = 0
    while i < n:
        g = reg.buffer(-d, join_style=1)
        if g.is_empty or g.area < 0.2: break
        rings(g, z, f, k); d += W * 0.95; i += 1
    return reg.buffer(-d + W / 2, join_style=1)
def lines(reg, z, ang, f, k, step=W):
    if reg.is_empty: return
    ca, sa = math.cos(ang), math.sin(ang); c = reg.centroid; R = 100; t = -R; n = 0
    while t <= R:
        a = (c.x - R * ca - t * sa, c.y - R * sa + t * ca); b = (c.x + R * ca - t * sa, c.y + R * sa + t * ca)
        fr = [list(g.coords) for g in geoms(reg.intersection(LineString([a, b]))) if g.geom_type == 'LineString' and g.length >= 0.4]
        if fr:
            proj = lambda p: (p[0] - a[0]) * ca + (p[1] - a[1]) * sa
            fr = [q if proj(q[0]) <= proj(q[-1]) else q[::-1] for q in fr]; fr.sort(key=lambda q: proj(q[0]))
            if n % 2: fr = [q[::-1] for q in fr[::-1]]
            for p in fr: path(p, z, f, k)
            n += 1
        t += step
def fill(reg, z, f, k, ang):                     # 1 кольцо по краю + нити внутри
    rest = concentric(reg, z, f, k, n=1); lines(rest.buffer(-W * 0.45), z, ang, f, k)

def glow_fill(reg, z, slow, k, ang):            # светящийся PETG: медленно, плотнее (105 %), слабый обдув — без щелей, ярче
    o.b.append("M106 S70")
    rest = concentric(reg, z, 600 if slow else 1000, k * 1.05, n=2); lines(rest.buffer(-W * 0.4), z, ang, 600 if slow else 1000, k * 1.05, step=W * 0.92)
    o.b.append("M106 S120")
zs = [0.2]
while zs[-1] + 0.2 <= ZT + 0.05: zs.append(round(zs[-1] + 0.2, 3))
GLOW_TOP = 99.0                                  # буквы на всю толщину спинки (~1,8 мм) — ярче
L = 0; PREV = Polygon()
for i, z in enumerate(zs):
    h = 0.2; zc = z - h / 2
    S = unary_union([sec(m, zc) for m in shell]).buffer(0)
    if S.is_empty: continue
    o.layer(z); k = K(W, h) * (1.1 if i == 0 else 1.0); slow = i == 0
    if i == 1: o.b.append("M106 S120")
    ang = math.pi / 4 * (1 if L % 2 else -1)
    if S.area > 3000:                                                   # спинка
        rim = S.difference(S.buffer(-2.2, join_style=1))               # кромка TPU
        core = S.buffer(-2.2 + 0.3, join_style=1)                      # заходит на 0,3 под TPU
        gl = G.intersection(S.buffer(-2.6, join_style=1))
        cl = core.difference(gl.buffer(0.05)) if not gl.is_empty else core
        jobs = {TPU: lambda: concentric(rim, z, 900 if slow else 1200, k),
                CLEAR: lambda: fill(cl, z, 900 if slow else 3600, k, ang),
                GLOW: (lambda: glow_fill(gl, z, slow, k, ang)) if not gl.is_empty else None}
        order = [t for t in (TPU, CLEAR, GLOW) if jobs[t]]
        if o.tool in order: order.remove(o.tool); order.insert(0, o.tool)
        for t in order: tool(t, z); jobs[t]()
    else:                                                               # борта и губки — TPU целиком
        if 4.0 < zc < 10.2:                                             # вырезы под кнопки в правом борту — закрыть TPU (кнопки жмутся через TPU)
            from shapely.geometry import box
            for y0, y1, ya in ((9.0, 24.5, 6.5), (29.5, 54.5, 57.0)):
                ref = S.intersection(box(128 + 36, 128 + ya - 0.5, 128 + 42, 128 + ya + 0.5))
                if not ref.is_empty:
                    xa, _, xb, _ = ref.bounds; S = S.union(box(xa, 128 + y0, xb, 128 + y1)).buffer(0)
        if not PREV.is_empty: S = S.intersection(PREV.buffer(0.35, join_style=1)).buffer(0)   # губка растёт внутрь не больше 0,35 мм за слой — без провисания
        tool(TPU, z); concentric(S, z, 1500, k)
    PREV = S
    L += 1
o.et[o.tool] += o.e - o.e0
t = int(o.t + 240); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.24; g = (o.e + 6 * o.ch) * kk
gs = ",".join("%.2f" % (e * kk) for e in o.et)
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S245").replace("M140 S85", "M140 S70").replace("M190 S85", "M190 S70").replace("star weave (vaza kally)", "S23 Ultra case: glow Ayat al-Kursi")
out = D + "/S23_Ultra_ayat_svet.gcode"
with open(out, "w") as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="1,2,3", t=CLEAR))
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g=gs, gt=g).replace("PETG;PETG;PETG;PETG", "PETG;TPU;PETG;PETG").replace("M140 S0", "M104 S0 T0\nM104 S0 T1\nM104 S0 T2\nM140 S0"))
print("%s: %d ч %d мин, %.1f г (%s), слоёв %d, смен %d" % (out, t // 3600, t % 3600 // 60, g, gs, o.L, o.ch))
