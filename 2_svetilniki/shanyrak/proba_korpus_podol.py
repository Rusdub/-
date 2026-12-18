"""Шаңырақ — корпус (драпировка), вариант 3: подол бусинами + пояс серого жемчуга, выше звёздное плетение.
Печать вверх дном (как в модели): верх корпуса на столе, подол растёт последним.
Прозрачный — слот 4 (T3), жемчуг — серый слот 3 (T2).
Посадка на опору: внутрь корпус уменьшен на 0,3 мм (вместе с опорой зазор ~0,6 мм);
бусины и жемчуг подола выходят только НАРУЖУ — внутрь к опоре не лезут."""
import sys, math, pickle, numpy as np, trimesh, shapely
sys.path.insert(0, '/home/user/-/6_figurki_dekor/dala')
from common import *
from shapely.geometry import Polygon, Point, LineString
from shapely import affinity

D = __file__.rsplit('/', 1)[0]
d = pickle.load(open(D + '/ostalnoe.pkl', 'rb'))
m = trimesh.Trimesh(*d['Стол 2 · Корпус вверх дном'])
c = (m.bounds[0][:2] + m.bounds[1][:2]) / 2; m.apply_translation([-c[0], -c[1], -m.bounds[0][2]])
ZOFF = float(m.bounds[1][2]) - 21.0          # проба: последние 21 мм (подол)
m.apply_translation([0, 0, -ZOFF]); ZT = float(m.bounds[1][2])
AX = np.array([0.0, 8.0])              # ось опоры в координатах печати (корпус перевёрнут, сдвиг 8 мм)
WALL, PEARL = 3, 2
HOT = {3: (240, 200), 2: (240, 200)}
H = 0.3; H0 = 0.2; PITCH = 2.5; GAP = 0.3
FA = 1 / (math.pi * 0.875 ** 2); BEAD_E = math.pi / 4 * 9 * H * FA
ZHEM = ZT - 30.0                       # последние 30 мм печати — подол (бусины)
PD = 5.0; ZPEARL = ZT - 14.0           # пояс жемчуга на подоле
op = trimesh.Trimesh(*d['Стол 2 · Опора']); _c = (op.bounds[0][:2] + op.bounds[1][:2]) / 2
op.apply_translation([-_c[0], -_c[1], -op.bounds[0][2]])
ROP = {}  # noqa                                   # наружный радиус опоры по высоте (в положении сборки)
for _z in range(0, 192):
    _s = op.section(plane_origin=[0, 0, _z + 0.5], plane_normal=[0, 0, 1])
    ROP[_z] = max(np.hypot(*q[:, :2].T).max() for q in _s.discrete) if _s is not None else 0
TOPZ = 168.5                               # верх корпуса в сборке
def keep_off(p, rb, z):
    """не пускать бусину (радиус rb) ближе 0,3 мм к опоре: отодвинуть от оси"""
    uz = TOPZ - z - ZOFF; rr = max(ROP.get(int(uz) + dz, 0) for dz in (-2, -1, 0, 1, 2))
    v = p - AX; r = np.linalg.norm(v)
    if r - rb < rr + 0.3: p = AX + v / (r + 1e-9) * (rr + 0.3 + rb)
    return p
o = newout(WALL); o.b.append("M104 S240 T3\nM104 S240 T2")
T = lambda g: affinity.translate(g, CX, CY)


def change(to, z):
    if to == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    tool_change(o, o.tool, to, z, CX, 10.0, HOT); o.tool = to; o.ch += 1       # сброс на стол у переднего края


def star_full(E, band):
    """звезда: кончики снаружи, впадины не глубже стенки"""
    out = []
    for e in geoms(E):
        if e.area < 0.5: continue
        def dep(p, e=e):
            n = len(p); tg = np.roll(p, -1, 0) - np.roll(p, 1, 0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-9
            nin = np.stack([-tg[:, 1], tg[:, 0]], 1)
            q = p + nin * 0.3
            if shapely.contains_xy(e, q[:, 0], q[:, 1]).mean() < 0.5: nin = -nin
            th = np.full(n, 9.0)
            for dd in np.arange(0.6, 9.0, 0.3)[::-1]:
                q = p + nin * dd; th[~shapely.contains_xy(e, q[:, 0], q[:, 1])] = dd
            return np.clip((th - W) / GS.DEPTH, 0.15, 1.0)
        out.append(star_pts(e.exterior, band, dep))
    return out


RB = [1.5]; Z = [0.0]
def hem_pts(E, L, off):
    """центры бусин подола: по наружной стороне стенки (дальше от оси), сдвиг так,
    чтобы бусина не выходила внутрь за внутреннюю сторону стенки"""
    pts = []
    for e in geoms(E):
        if e.area < 0.5: continue
        ring = e.exterior; n = max(2, int(ring.length / PITCH)); st = ring.length / n
        for i in range(n):
            s = (i + 0.5 * (L % 2)) * st
            p = np.array(ring.interpolate(s).coords[0]); q = np.array(ring.interpolate(s + 0.3).coords[0])
            tg = q - p; tg /= np.linalg.norm(tg) + 1e-9; nrm = np.array([tg[1], -tg[0]])
            if e.contains(Point(*(p + nrm * 0.2))): nrm = -nrm                 # наружу из стенки
            rad = p - AX; rad /= np.linalg.norm(rad) + 1e-9
            if nrm @ rad < 0.3: continue                                       # только наружная сторона
            th = 0.3
            while th < 6 and e.contains(Point(*(p - rad * (th + 0.1)))): th += 0.1
            pts.append(keep_off(p + rad * (off - th), RB[0], Z[0]))                                   # внутренний край бусины = внутренняя сторона стенки
    return np.array(pts)


def pearl_row(pts, z, d, vol=0.85):              # жемчуг как в лучших поясах пробы: сопло в капле, отрыв вбок
    e = math.pi / 6 * d ** 3 * vol * FA; up = z + d + 1.5; n = len(pts)
    o.b.append("M106 S170")
    for i, (x, y) in enumerate(pts):
        nx, ny = pts[(i + 1) % n]; tx, ty = nx - x, ny - y; l = math.hypot(tx, ty) + 1e-9; tx /= l; ty /= l
        x += CX; y += CY
        o.b.append("G0 Z%.3f F1500\nG0 X%.3f Y%.3f F6000\nG0 Z%.3f F1500" % (up, x, y, z + 0.3))
        o.b.append("G1 E1.2 F1800")
        o.b.append("G1 E%.4f F%.0f" % (e * 0.45, 7.0 / 2.405 * 60 * 0.8))
        o.b.append("G1 Z%.3f E%.4f F%.0f" % (z + 0.42 * d, e * 0.55, (0.42 * d - 0.3) / (e * 0.55 / (7.0 / 2.405)) * 60))
        o.b.append("G4 P250\nG1 E-1.2 F3000")
        o.b.append("G1 X%.3f Y%.3f Z%.3f F3000" % (x + tx * 1.2, y + ty * 1.2, z + 0.42 * d + 1.0))
        o.e += e; o.t += e / 2.405 / 7.0 * 1.2 + 1.4; o.x, o.y = x + tx * 1.2, y + ty * 1.2
    o.b.append("M106 S255")
PB = [(ZT - 18.0, 4.0, 2), (ZT - 9.0, 6.0, 1)]
z = H0; L = 0; PZ = 0.0; prevE = None; prevS = None; pearl_done = False
while z <= ZT - 0.05:
    zc = z - (H0 if L == 0 else H) / 2
    E0 = evenodd(m, zc)
    if E0.is_empty: z += H; L += 1; continue
    E = E0.buffer(-GAP / 2, join_style=1).buffer(0)                          # тоньше на 0,3 мм (зазор к опоре)
    if z + ZOFF < 14.0:                                                               # у посадки на кольцо опоры — внутренний край ещё на 0,6 мм дальше
        E = E.difference(Point(*AX).buffer(max(ROP.get(int(TOPZ - z) + q, 0) for q in (-2, -1, 0, 1, 2)) + 0.4, 256)).buffer(0)
    E = unary_union([g for g in geoms(E) if g.area > 0.3])
    if E.is_empty: E = E0
    o.layer(z); k = 1.12 if L == 0 else 1.0; f = 900 if L < 2 else 1500
    change(WALL, z)
    if L < 3:                                                                  # верх корпуса на столе — сплошной
        concentric(T(E), z, f, k); S = E; PZ = z
    else:
        N, _ = roof(E, prevE, prevS)
        if not N.is_empty: web(T(N), T(prevS), z, k)
        if z < ZHEM:
            for sp in star_full(E, int(z // 4.0)): draw_mask(sp + [CX, CY], np.ones(len(sp), bool), z, 1800, k)
            PZ = z
        else:
            RB[0] = 1.5; Z[0] = z; bp = hem_pts(E, L, 1.5 + GAP)
            be = BEAD_E * (z - PZ) / H
            for x, y in bp:
                o.mv(x + CX, y + CY, z, 3000, lift=math.hypot(x + CX - o.x, y + CY - o.y) > 6)
                o.b.append("G1 E%.4f F200" % be); o.e += be; o.t += be / (200 / 60)
            PZ = z
            if PB and z >= PB[0][0] and len(bp):
                _, PDm, rows = PB.pop(0)
                RB[0] = PDm / 2; pp = hem_pts(E, 0, PDm / 2 + GAP + 0.4)
                sel = [pp[0]]
                for p in pp[1:]:
                    if np.hypot(*(p - sel[-1])) >= PDm * 1.04 and np.hypot(*(p - sel[0])) >= PDm * 1.04: sel.append(p)
                change(PEARL, z); zz = z + H
                pearl_row(sel, zz, PDm)
                if rows == 2:
                    mid = [(sel[i] + sel[(i + 1) % len(sel)]) / 2 for i in range(len(sel))]
                    mid = [p + (p - AX) / (np.linalg.norm(p - AX) + 1e-9) * 0.4 for p in mid]   # в ямки, чуть наружу
                    zz += 0.55 * PDm; o.layer(zz); pearl_row(mid, zz, PDm)
                z = zz + 0.8 * PDm - H; PZ = z; prevE, prevS = E, wall_band(E)
                change(WALL, z); z = round(z + H, 3); L += 1; continue
        S = wall_band(E).union(N)
    prevE, prevS = E, S
    if L == 1: o.b.append("M106 S255")
    z = round(z + H, 3); L += 1
print(write(o, D + '/PROBA_korpus_podol_jemchug.gcode', "3,4", [3, 2]))
