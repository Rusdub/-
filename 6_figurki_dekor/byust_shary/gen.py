"""Бюст-кашпо с шарами (byust.glb), максимум: шары 250 мм. 3 детали, по одному цвету, без опор:
корона из шаров (розовый) — кверху ногами, ободом на стол; голова (белый) — кверху ногами, срезом под короной на стол (нос не свисает);
туловище (белый) — стоя, внутри пусто, дно 3 слоя. Всё — звёздное плетение по форме модели (лицо гладкое), контур за слой сдвигается не больше 0,25 мм.
Замки: буртик 6 мм на короне (в голову) и на туловище (в шею), зазор 0,2 мм на сторону. Серьги не печатаются.
Запуск: python3 gen.py kor|gol|tul"""
import math, sys, numpy as np, trimesh
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
import gen_stl as G
from gen3 import Out, HEAD, TAIL, FIL, BX, BY
G.SYM = False
H, W = G.H, G.W
PART = sys.argv[1]
SMOOTH = len(sys.argv) > 2 and sys.argv[2] == 'glad'   # гладкая стенка в 2 нити вместо звезды
K = 250.0 / 1.76
GAP, SPL, SUP = 0.2, 6.0, 4.0            # зазор замка, длина буртика, опорный пояс под буртиком
RIN = 1.45 * W if SMOOTH else 2.55                               # внутреннее кольцо от поверхности (на кончиках зубцов)
PLINTH = 5.0 if PART == 'tul' else 0.6          # у туловища низ скруглён — первые 5 мм ровный цоколь

m = trimesh.load('/home/user/-/6_figurki_dekor/byust_shary/byust.glb', force='mesh')
A = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]])    # (x, y↑, z к лицу) → (X, Y = −z, Z = y): лицо к −Y
m.apply_transform(A); m.apply_scale(K)
N1 = np.array([0, 0.347, 1.0]); D1 = -0.028 * K       # срез корона/голова: спереди над носом, сзади под шарами
ZN = -0.47 * K                                         # срез шеи
ZR = 0.87 * K                                          # обод короны (плоско на стол)
def keep(P):                                           # точки модели → своя деталь?
    s = P @ N1
    if PART == 'kor': return (s > D1) & (P[:, 2] < ZR)
    if PART == 'gol': return (s < D1) & (P[:, 2] > ZN)
    return P[:, 2] < ZN

def T_of(part):
    if part == 'kor':
        T = np.diag([1.0, -1, -1, 1]); T[2, 3] = ZR
    elif part == 'gol':
        n = N1 / np.linalg.norm(N1); th = math.atan2(n[1], n[2])     # поворот вокруг X: нормаль среза → −Z
        R = trimesh.transformations.rotation_matrix(math.pi - th, [1, 0, 0]) if False else None
        c, s_ = math.cos(math.pi + th), math.sin(math.pi + th)
        R = np.array([[1, 0, 0, 0], [0, c, -s_, 0], [0, s_, c, 0], [0, 0, 0, 1.0]])
        v = R[:3, :3] @ n; assert abs(v[2] + 1) < 1e-6, v
        T = R.copy(); T[2, 3] = -(R[:3, :3] @ (n * D1 / np.linalg.norm(N1)))[2] * 1.0
    else:
        T = np.eye(4); T[2, 3] = -m.bounds[0][2]
    return T
TS = {p: T_of(p) for p in ('kor', 'gol', 'tul')}
# по XY — в центр стола по своей детали
for p in TS:
    V = (TS[p][:3, :3] @ m.vertices.T).T + TS[p][:3, 3]
    PART_ = PART; PART = p; kp = keep(m.vertices); PART = PART_
    c = (V[kp, :2].min(0) + V[kp, :2].max(0)) / 2; TS[p][0, 3] -= c[0]; TS[p][1, 3] -= c[1]
T = TS[PART]; Ti = np.linalg.inv(T)
mf = m.copy(); mf.apply_transform(T)
Vk = mf.vertices[keep(m.vertices)]
ZTOP = Vk[:, 2].max()
print('деталь', PART, 'высота %.1f, габарит X %.1f..%.1f Y %.1f..%.1f' % (ZTOP, Vk[:, 0].min(), Vk[:, 0].max(), Vk[:, 1].min(), Vk[:, 1].max()))

def contour(mesh, z):
    PL = G.polys(mesh, z)
    if not PL: return None
    big = max((q for p, _ in PL for q in (p.geoms if hasattr(p, 'geoms') else [p])), key=lambda g: g.area)
    return Polygon(big.exterior).buffer(2.0, join_style=1).buffer(-2.0, join_style=1)

def layers(mesh, ztop, z0=None):
    """контуры по слоям с ограничением сдвига 0,25 мм/слой"""
    out = []; prev = None; z = H
    while z <= ztop - 0.05:
        E = contour(mesh, max(z - H / 2, PLINTH))
        if E is None and prev is not None: E = prev
        if E is None: z = round(z + H, 3); continue
        if prev is not None:
            E = (E if PART == 'tul' else E.union(prev.buffer(-0.25, join_style=1))).intersection(prev.buffer(0.25, join_style=1)).buffer(0)
            E = E.buffer(2.0, join_style=1).buffer(-2.0, join_style=1)
            gs = [g for g in (E.geoms if hasattr(E, 'geoms') else [E]) if g.geom_type == 'Polygon']
            E = Polygon(max(gs, key=lambda g: g.area).exterior)
        out.append((z, E)); prev = E; z = round(z + H, 3)
    return out

def tube_pts(curve, M, z, s0, s1):
    """кривая curve (Nx2) в системе A, ось — z системы A, s∈[s0,s1]; M: A→деталь. Точки на слое z детали"""
    q = np.c_[curve, np.zeros(len(curve)), np.ones(len(curve))]
    a = M[2] @ q.T; b = M[2, 2]
    s = (z - a) / b
    P = (M @ np.c_[curve, s, np.ones(len(curve))].T).T
    ok = (s >= s0) & (s <= s1)
    return P[:, :2], ok, s

def runs(P, ok, closed=True):
    """куски подряд идущих «ok» точек"""
    if ok.all(): return [np.vstack([P, P[:1]])] if closed else [P]
    if not ok.any(): return []
    i0 = int(np.argmin(ok)); P = np.roll(P, -i0, 0); ok = np.roll(ok, -i0)
    res = []; cur = []
    for p, k in zip(P, ok):
        if k: cur.append(p)
        elif cur: res.append(np.array(cur)); cur = []
    if cur: res.append(np.array(cur))
    return [r for r in res if len(r) > 1 and np.linalg.norm(np.diff(r, axis=0), axis=1).sum() > 2.0]

def ring_curve(poly):
    if hasattr(poly, 'geoms'): poly = max(poly.geoms, key=lambda g: g.area)
    pts, _ = G.ring_pts(poly.exterior, 0.3); return pts

# --- замки: опорные контуры
def head_layers():
    mh = m.copy(); mh.apply_transform(TS['gol']); return layers(mh, 12.0)
def min_band(Ls, lo, hi):
    U = None
    for z, E in Ls:
        if lo <= z <= hi: U = E if U is None else U.intersection(E)
    return U
J = {}
if PART in ('kor', 'gol'):                              # буртик короны входит в голову; опорный контур — голова у среза
    Ch = min_band(head_layers(), 0, SPL + 0.6)
    J['kg'] = Ch
if PART in ('gol', 'tul'):                              # буртик туловища входит в шею; опорный контур — сечения модели над срезом шеи
    U = None
    for zz in np.arange(ZN + 0.3, ZN + SPL + 0.6, 0.3):
        mt = m.copy(); E = contour(mt, zz); U = E if U is None else U.intersection(E)
    J['tg'] = U
FACE = lambda P: np.clip((np.abs((np.degrees(np.arctan2(P[:, 1], P[:, 0])) + 90 + 180) % 360 - 180) - 55) / 12.0, 0, 1)   # лицо (−Y, ±55°) гладкое

def star_pts(E, z, band, smooth):
    pts, L = G.ring_pts(E.exterior)
    i0 = int(np.argmax(pts[:, 0])); pts = np.roll(pts, -i0, axis=0)
    n = len(pts); N_ = max(8, round(L / G.PITCH)); ph = 0.5 * (band % 2)
    tg = np.roll(pts, -1, 0) - np.roll(pts, 1, 0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-9
    nin = np.stack([-tg[:, 1], tg[:, 0]], 1)
    u = np.arange(n) / n * N_ + ph; q = u - np.floor(u)
    d = G.DEPTH * (1 - np.abs(2 * q - 1)) * smooth(pts, z) + W / 2
    return pts + nin * d[:, None]

def to_model(P2, z): return (Ti @ np.c_[P2, np.full(len(P2), z), np.ones(len(P2))].T).T[:, :3]

def fill_between(o, outer, inner_pts, z, f):
    """залить кольцо между внутренним кольцом стенки и опорной кривой"""
    try: Pin = Polygon(inner_pts).buffer(0)
    except Exception: return
    A_ = outer.buffer(W / 2, join_style=1).difference(Pin.buffer(-W / 2, join_style=1))
    d = W / 2
    for _ in range(6):
        ls = G.offset_loops(A_, d)
        if not ls: break
        for l in ls: G.draw(o, l, z, f)
        d += W * 0.9

def web(o, N, P, z, f):
    """паутинка: кольца от опоры P внутрь области N, каждое ложится на соседнее"""
    d = 0.05
    while d < 8:
        Gp = P.buffer(d, join_style=1)
        if N.difference(Gp.buffer(0.2)).area < 0.3: break
        for g in (Gp.boundary.intersection(N).geoms if hasattr(Gp.boundary.intersection(N), 'geoms') else [Gp.boundary.intersection(N)]):
            for q in (g.geoms if hasattr(g, 'geoms') else [g]):
                if q.geom_type == 'LineString' and q.length > 0.6: G.draw(o, np.array(q.coords), z, 600 if d < 2 else 900)
        d += 0.5
RSTEP = 6.0
o = Out(); o.ch = 0; o.tool = 0; o.et = [0.0] * 4; o.e0 = 0.0
Ls = layers(mf, ZTOP)
nL = len(Ls)
if PART == 'tul':
    F0 = Ls[3][1]; ztn = ZN - m.bounds[0][2]
    NK = min_band(Ls, ztn - 1.0, ztn).buffer(-1.0)                 # проекция шеи: тут колец нет
    RINGS = []
    for kq in range(1, 40):
        g = F0.buffer(-RSTEP * kq, join_style=1)
        if g.is_empty: break
        RINGS += [Polygon(x.exterior) for x in (g.geoms if hasattr(g, 'geoms') else [g])]
    INN = [E.buffer(-RIN, join_style=1) for z, E in Ls]
for i, (z, E) in enumerate(Ls):
    o.layer(z); band = int(z // G.BAND); f = 900 if i < 2 else 1500; k = 1.12 if i == 0 else 1.0
    if i == 1: o.b.append("M106 S170")
    smooth = (lambda P, zz: FACE(to_model(P, zz))) if PART == 'gol' else (lambda P, zz: np.ones(len(P)))
    if PART == 'tul' and z <= 3 * H + 0.01:                      # дно 3 слоя
        d = W / 2
        while True:
            ls = G.offset_loops(E, d)
            if not ls: break
            for l in ls: G.draw(o, l, z, f, k)
            d += W * 0.92
        continue
    if PART == 'tul' and i > 3:                                  # кольца под плечами + крыша плеч паутинкой
        IN = INN[i].buffer(-0.3)
        RB = []
        for rg in RINGS:
            cut = rg.exterior.intersection(IN).difference(NK)
            for q in (cut.geoms if hasattr(cut, 'geoms') else [cut]):
                if q.geom_type == 'LineString' and q.length > 3: G.draw(o, np.array(q.coords), z, f); RB.append(q.buffer(W / 2))
        cap = INN[max(0, i - 3)].difference(INN[i].buffer(-0.2)).difference(NK)   # крыша: 3 слоя толщиной
        if cap.area > 1:
            prevIN = INN[i - 1]
            sup = unary_union(RB + [unary_union([q for q in [Polygon(E.exterior).buffer(5)]]).difference(prevIN)] + ([INN[max(0, i - 4)].difference(prevIN)] if i > 4 else []))
            web(o, cap, sup, z, f)
    S = ring_curve(E.buffer(-W / 2, join_style=1)) if SMOOTH else star_pts(E, z, band, smooth)
    for r in runs(S, keep(to_model(S, z))): G.draw(o, r, z, f, k)
    # внутреннее кольцо: у концов детали (8 мм)
    I = E.buffer(-RIN, join_style=1)
    if I.is_empty: continue
    I = max(I.geoms, key=lambda g: g.area) if hasattr(I, 'geoms') else I
    Ipts = ring_curve(I)
    near_end = True
    if PART == 'kor': near_end = z < 8 or (to_model(Ipts, z) @ N1 - D1).min() < 10 * np.linalg.norm(N1)
    if PART == 'gol': near_end = z < 10 or (to_model(Ipts, z)[:, 2] - ZN).min() < 10
    if PART == 'tul': near_end = z < 8 or z > (ZN - m.bounds[0][2]) - 10
    if SMOOTH: near_end = True                                   # гладкая стенка — всегда 2 нити
    special = False
    if PART == 'gol' and z < SPL + 0.6:                          # гнездо под буртик короны (голова на столе этим срезом)
        B = J['kg'].buffer(-RIN, join_style=1); bp = ring_curve(B)
        fill_between(o, I, bp, z, f); G.draw(o, np.vstack([bp, bp[:1]]), z, f); special = True
    if PART == 'gol':                                            # гнездо под буртик туловища (у шеи)
        Mt = T @ np.linalg.inv(TS['tul'])
        zt0 = ZN - m.bounds[0][2]
        bc = ring_curve(J['tg'].buffer(-RIN, join_style=1))
        P2, ok, s = tube_pts(bc, Mt, z, zt0, zt0 + SPL + 0.6)
        if ok.any():
            for r in runs(P2, ok): G.draw(o, r, z, f)
            if ok.all(): fill_between(o, I, P2, z, f)
            special = True
    if PART == 'kor':                                            # буртик в голову + опорный пояс
        Mh = T @ np.linalg.inv(TS['gol'])
        Cs = J['kg'].buffer(-(RIN + W / 2 + GAP + W / 2), join_style=1)
        for j, (s0, s1) in enumerate(((0.0, SPL - 1.0), (SPL - 1.0, SPL))):
            for jj in range(2):
                c = ring_curve(Cs.buffer(-(jj * W + (0.4 if j == 1 else 0)), join_style=1))
                P2, ok, s = tube_pts(c, Mh, z, -SUP, s1) if j == 0 else tube_pts(c, Mh, z, s0, s1)
                if j == 0: ok = ok & (s <= s0 + SPL - 1.0)
                for r in runs(P2, ok): G.draw(o, r, z, f)
        cs_in = ring_curve(Cs.buffer(-W, join_style=1))
        P2, ok, s = tube_pts(cs_in, Mh, z, -SUP, 0.0)
        if ok.all(): fill_between(o, I, P2, z, f); special = True
    if PART == 'tul':                                            # буртик в шею + опорный пояс
        zt0 = ZN - m.bounds[0][2]
        Cs = J['tg'].buffer(-(RIN + W / 2 + GAP + W / 2), join_style=1)
        if zt0 - SUP <= z <= zt0 + SPL:
            for jj in range(2):
                sh = 0.4 if z > zt0 + SPL - 1.0 else 0.0
                c = ring_curve(Cs.buffer(-(jj * W + sh), join_style=1)); G.draw(o, np.vstack([c, c[:1]]), z, f)
            if z <= zt0: fill_between(o, I, ring_curve(Cs.buffer(-W, join_style=1)), z, f); special = True
    if near_end and not special:
        for r in runs(Ipts, keep(to_model(Ipts, z))): G.draw(o, r, z, f, k)
t = int(o.t + 120); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.27; g = o.e * kk
name = {'kor': 'Byust_korona_shary', 'gol': 'Byust_golova', 'tul': 'Byust_tulovishe'}[PART] + ('_gladko' if SMOOTH else '')
out = '/home/user/-/6_figurki_dekor/byust_shary/%s.gcode' % name
with open(out, 'w') as fh:
    fh.write(HEAD.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="1", t=0))
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=0, g="%.2f,0.00,0.00,0.00" % g, gt=g))
print("%s: %d ч %d мин, %.1f г, слоёв %d" % (out, t // 3600, t % 3600 // 60, g, o.L))
