"""Загрузка Dala.glb в мм (Z вверх) и сечения открытых поверхностей -> залитые контуры."""
import numpy as np, trimesh
from shapely.geometry import Polygon, MultiLineString, LinearRing
from shapely.ops import unary_union
D = __file__.rsplit('/', 1)[0]
HEADN = ('Лицо', 'Шея')
HATN = ('Колпак · гладкая',)
INS = ('Колпак · утопленный', 'Золотой узор', 'Пряжка · узор', 'Подвеска')
def load():
    s = trimesh.load(D + '/Dala.glb'); P = {}
    for n in s.graph.nodes_geometry:
        T, gn = s.graph[n]; m = s.geometry[gn].copy(); m.apply_transform(T)
        v = m.vertices * 1000; m.vertices = np.c_[v[:, 0], -v[:, 2], v[:, 1]]
        P[n] = m
    return P
def groups(P):
    head = [m for n, m in P.items() if n.startswith(HEADN)]
    hat = [m for n, m in P.items() if n.startswith(HATN)]
    ins = {n: m for n, m in P.items() if n.startswith(INS)}
    body = [m for n, m in P.items() if not n.startswith(HEADN + HATN + INS)]
    return body, hat, head, ins
def geoms(g):
    if g is None or g.is_empty: return []
    return [x for x in (g.geoms if hasattr(g, 'geoms') else [g]) if x.geom_type == 'Polygon']
def sect(ms, z, close=1.5):
    L = []
    for m in ms:
        if m.bounds[0][2] > z or m.bounds[1][2] < z: continue
        seg = trimesh.intersections.mesh_plane(m, [0, 0, 1], [0, 0, z])
        L += [s[:, :2] for s in seg]
    if not L: return Polygon()
    U = MultiLineString(L).buffer(0.5, 4)
    U = U.buffer(close, join_style=1).buffer(-close, join_style=1)
    return unary_union([Polygon(g.exterior) for g in geoms(U)]).buffer(-0.5, join_style=1)

# ---------- печать ----------
import math, sys
sys.path.insert(0, D + '/../../3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
import gen_stl as GS
from shapely.geometry import LineString, Point
W = 0.45; CX = CY = 128.0
def K(w, h): return w * h / (0.75 * 0.3)
class P_:
    o = None
def path(c, z, f, k, o=None):
    o = o or P_.o; c = list(c)
    if len(c) < 2: return
    d = math.hypot(c[0][0] - o.x, c[0][1] - o.y)
    if d > 15: o.mv(c[0][0], c[0][1], z)
    else: o.b.append("G0 X%.3f Y%.3f F12000" % tuple(c[0][:2])); o.t += d / 200 + 0.05; o.x, o.y = c[0][:2]
    for p in c[1:]: o.ex(p[0], p[1], z, f, k)
def rings(g, z, f, k):
    for p in geoms(g):
        path(p.exterior.coords, z, f, k)
        for h in p.interiors: path(h.coords, z, f, k)
def concentric(reg, z, f, k, n=99):
    d = W / 2; i = 0; rr = []
    while i < n:
        g = reg.buffer(-d, join_style=1)
        if g.is_empty or g.area < 0.3: break
        rr.append(g); d += W * 0.95; i += 1
    for g in rr[::-1]: rings(g, z, f, k)
def lines(reg, z, ang, f, k, step=W):
    if reg.is_empty: return
    ca, sa = math.cos(ang), math.sin(ang); c = reg.centroid; Rr = 160; t = -Rr; n = 0
    while t <= Rr:
        a = (c.x - Rr * ca - t * sa, c.y - Rr * sa + t * ca); b = (c.x + Rr * ca - t * sa, c.y + Rr * sa + t * ca)
        fr = [list(g.coords) for g in (reg.intersection(LineString([a, b])).geoms if hasattr(reg.intersection(LineString([a, b])), 'geoms') else [reg.intersection(LineString([a, b]))]) if g.geom_type == 'LineString' and g.length >= 0.5]
        if fr:
            pj = lambda p: (p[0] - a[0]) * ca + (p[1] - a[1]) * sa
            fr = [q if pj(q[0]) <= pj(q[-1]) else q[::-1] for q in fr]; fr.sort(key=lambda q: pj(q[0]))
            if n % 2: fr = [q[::-1] for q in fr[::-1]]
            for p in fr: path(p, z, f, k)
            n += 1
        t += step
def web(N, Psup, z, k):
    """паутинка: кольца на расстоянии d от опоры, только внутри N; каждое ложится на предыдущее"""
    d = 0.1
    while d < 90:
        Gp = Psup.buffer(d, join_style=1)
        if N.difference(Gp.buffer(0.2)).area < 0.3: break
        f = 300 if d < 2 else 360 if d < 4 else (480 if d < 10 else 720)
        bd = Gp.boundary.intersection(N)
        for g in (bd.geoms if hasattr(bd, 'geoms') else [bd]):
            for q in (g.geoms if hasattr(g, 'geoms') else [g]):
                if q.geom_type == 'LineString' and q.length > 0.2: path(q.coords, z, f, k)
        d += 0.4
def star_pts(ring, band, depth=None):
    """звезда: кончики на контуре, впадины внутрь на 2,2; возвращает (N,2) замкнутый"""
    pts, L = GS.ring_pts(ring)
    i0 = int(np.argmax(pts[:, 0])); pts = np.roll(pts, -i0, axis=0)
    n = len(pts); N = max(8, round(L / GS.PITCH)); ph = 0.5 * (band % 2)
    tg = np.roll(pts, -1, 0) - np.roll(pts, 1, 0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-9
    nin = np.stack([-tg[:, 1], tg[:, 0]], 1)
    u = np.arange(n) / n * N + ph; q = u - np.floor(u)
    dd = GS.DEPTH * (1 - np.abs(2 * q - 1)) * (1 if depth is None else depth(pts)) + W / 2
    out = pts + nin * dd[:, None]
    return np.vstack([out, out[:1]])
def draw_mask(pts, ok, z, f, k):
    """рисует ломаную, пропуская точки с ok=False (отверстия, щели)"""
    seg = []
    for p, g in zip(pts, ok):
        if g: seg.append(p)
        else:
            if len(seg) > 1: path(seg, z, f, k)
            seg = []
    if len(seg) > 1: path(seg, z, f, k)
def tool_change(o, fr, to, z, px, py, hot):
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM109 S%d T%d' % (z + 3, hot[fr][1], fr, to, hot[to][0], to))
    o.b.append('G0 X%.3f Y%.3f F9000\nG1 E3.5 F1200\nG1 E2.5 F300\nG4 P500\nG1 E-1.2 F2400\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000' % (px, py, px + 3, py, px - 3, py))
    o.b.append('G1 E1.1 F1800'); o.t += 40; o.x, o.y, o.z = px - 3, py, z + 3
def write(o, fn, slots, tools_used):
    o.et[o.tool] += o.e - o.e0
    t = int(o.t + 180); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.27; g = (o.e + 6.5 * o.ch) * kk
    gs = ",".join("%.2f" % (o.et[i] * kk) for i in range(4))          # граммы по слотам 1..4 (приложение читает по номеру слота)
    with open(fn, "w") as fh:
        fh.write(HEAD.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot=slots, t=tools_used[0]))
        fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g=gs, gt=g))
    return "%s: %d ч %d мин, %.1f г (%s), слоёв %d, смен %d" % (fn.rsplit('/', 1)[-1], t // 3600, t % 3600 // 60, g, gs, o.L, o.ch)
def newout(t0):
    o = Out(); o.tool = t0; o.ch = 0; o.et = [0.0] * 4; o.e0 = 0.0; P_.o = o; return o

# ---------- вставки (узоры) и заклёпки ----------
def evenodd(m, z):
    se = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    acc = Polygon()
    if se is None: return acc
    for d in se.discrete:
        if len(d) >= 4:
            p = Polygon(d[:, :2]).buffer(0)
            if p.area > 0.03: acc = acc.symmetric_difference(p)
    return acc.buffer(0)
def insert_frame(m, axis=(0.0, 0.0), zcut=None):
    """узор кладётся спинкой на стол: нормаль -> +Z. Возвращает (mesh в рамке печати, T, заклёпки [(p3d, n, t, uv)])"""
    if zcut is not None: m = m.slice_plane([0, 0, zcut], [0, 0, -1], cap=False)
    V = m.vertices; c = V.mean(0)
    _, _, vt = np.linalg.svd(V - c); n = vt[2]
    if np.dot(n[:2], c[:2] - np.array(axis)) < 0: n = -n
    R = trimesh.geometry.align_vectors(n, [0, 0, 1])
    mr = m.copy(); mr.apply_transform(R); mr.apply_translation([0, 0, -mr.bounds[0][2]])
    T = trimesh.transformations.translation_matrix([0, 0, -m.copy().apply_transform(R).bounds[0][2]]) @ R
    zs = np.arange(0.1, mr.bounds[1][2], 0.2)
    F = unary_union([evenodd(mr, z) for z in zs])
    C = F.buffer(-1.8)
    if C.is_empty: C = F.buffer(-1.4)
    riv = []
    if not C.is_empty:
        b = C.bounds; g = [(x, y) for x in np.arange(b[0], b[2], 0.4) for y in np.arange(b[1], b[3], 0.4) if C.contains(Point(x, y))]
        g = np.array(g)
        if len(g):
            _, _, v2 = np.linalg.svd(g - g.mean(0)); pr = (g - g.mean(0)) @ v2[0]
            span = pr.max() - pr.min()
            picks = [g[np.argmin(abs(pr - np.percentile(pr, q)))] for q in ((12, 88) if span > 12 else (50,))]
            Ti = np.linalg.inv(T)
            for u, v in picks:
                hit, _, _ = mr.ray.intersects_location([[u, v, -5]], [[0, 0, 1]])
                if len(hit) < 2: continue
                z0, z1 = hit[:, 2].min(), hit[:, 2].max()
                p = (Ti @ [u, v, z0, 1])[:3]
                riv.append((p, n, z1 - z0, (u, v)))
    return mr, T, riv, F
def axis_skip(holes, x, y, z, r=1.15):
    """True для точек (x,y) слоя z, которые лежат на оси заклёпки (отверстие в стенке)"""
    ok = np.ones(len(x), bool)
    for p, n, _, _ in holes:
        Pp = np.stack([x - p[0], y - p[1], np.full(len(x), z - p[2])], 1)
        s = np.clip(Pp @ n, -7, 2); d = np.linalg.norm(Pp - s[:, None] * n[None], axis=1)
        ok &= d > r
    return ok

# ---------- точная форма: крыши паутинкой, опоры PLA ----------
def wall_band(E): return E.difference(E.buffer(-2.7, join_style=1))
def roof(E, prevE, prevS):
    """где контур ушёл внутрь или наружу быстрее 0,25 мм/слой — полоса паутинкой от прошлой стенки (форма модели не меняется).
    Возвращает (N — паутинка основным пластиком, Cor — мостики PLA к выступам, начинающимся в воздухе)"""
    if prevE is None: return Polygon(), Polygon()
    N = prevE.difference(E).union(wall_band(E)).difference(prevS)
    N = unary_union([g for g in geoms(N.buffer(-0.12).buffer(0.12)) if g.area > 0.3])
    cor = []
    for g in geoms(N):
        d = g.distance(prevS)
        if d > 0.3:
            from shapely.ops import nearest_points
            p, q = nearest_points(g, prevS)
            cor.append(LineString([p, q]).buffer(1.6).union(g.intersection(p.buffer(2.5))).difference(prevS.buffer(-0.3)))
    return N, unary_union(cor) if cor else Polygon()
def supports(Es, thr=0.35, gap=0.35):
    """опоры под выступами наружу: колонна (основным пластиком, с зазором) + 2 слоя PLA сверху (не слипается)"""
    n = len(Es); O = [Polygon()] * n
    for j in range(1, n):
        o_ = Es[j][1].difference(Es[j - 1][1].buffer(thr, join_style=1))
        O[j] = unary_union([g.buffer(1.2, join_style=1) for g in geoms(o_) if g.area > 0.3]).difference(Es[j - 1][1].buffer(gap))
    res = {}; acc = Polygon()
    for k in range(n - 1, -1, -1):
        S = acc.difference(Es[k][1].buffer(gap, join_style=1))
        if k > 0: S = S.difference(Es[k - 1][1].buffer(-2.7, join_style=1))   # над пустотой слоя ниже колонна не начинается
        S = unary_union([g for g in geoms(S) if g.area > 0.05])
        if not S.is_empty:
            I = S.intersection(unary_union([O[j] for j in (k + 1, k + 2) if j < n]))
            res[k] = (S.difference(I.buffer(0.01)), unary_union([g for g in geoms(I) if g.area > 0.3]))
        acc = unary_union([acc, O[k]]) if not O[k].is_empty else acc
    # колонна может начаться только на столе, на колонне ниже или на стенке модели ниже
    prevS = None
    for k in range(n):
        if k not in res: prevS = None; continue
        Sc, Si = res[k]; S = Sc.union(Si)
        if k > 0:
            base = wall_band(Es[k - 1][1]).buffer(0.45)
            if k > 1: base = base.union(Es[k - 2][1].difference(Es[k - 1][1]).buffer(-0.2))   # на крыше-паутинке слоя ниже
            if prevS is not None: base = base.union(prevS.buffer(0.3))
            S2 = unary_union([g for g in geoms(S.intersection(base)) if g.area > 0.05])
            Sc, Si = Sc.intersection(S2), Si.intersection(S2); S = S2
            # колонна стоит на модели: низ 2 слоя тоже PLA (не прирастает к фигуре)
            on = S2 if prevS is None else Polygon()
            if prevS is not None and len(res[k - 1]) > 2: on = S2.intersection(res[k - 1][2].buffer(0.3))
            on = unary_union([g.buffer(0.6) for g in geoms(on) if g.area > 0.1]).intersection(S2)
            on = on.union(S2.intersection(Es[k - 1][1].buffer(0.3)))      # где колонна лежит на стенке фигуры — PLA
            Si = Si.union(on); Sc = Sc.difference(on)
        res[k] = (Sc, Si, (on if prevS is None else Polygon()) if k > 0 else Polygon()); prevS = S if not S.is_empty else None
    return {k: v[:2] for k, v in res.items() if not (v[0].is_empty and v[1].is_empty)}
def print_support(S, z, f, k, dense):
    from shapely import affinity
    S = affinity.translate(S, CX, CY)
    if dense:
        for g in geoms(S): path(list(g.exterior.coords), z, 1200, k)
        lines(S.buffer(-0.3), z, math.pi / 4 if int(z / 0.3) % 2 else -math.pi / 4, 1200, k, 0.55)
    else:
        for g in geoms(S):
            path(list(g.exterior.coords), z, f, k)
        lines(S.buffer(-0.5), z, 0 if int(z / 0.3) % 2 else math.pi / 2, f, K(0.45, 0.3), 1.6)
