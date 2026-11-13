"""
Генератор кашпо «Козёл на скале» для 3D-печати (FDM, многоцветная печать / AMS).

Конструкция:
  * Корпус-скала — глухой (без дырок), работает как кашпо: вода не протекает на стол.
  * Внутри — колодец под съёмный горшок-вкладыш. Под вкладышем остаётся
    резервуар ~12 мм для лишней воды после полива.
  * Вкладыш: дренажные отверстия в дне, ножки, бортик-подвес и два ушка,
    чтобы вынуть его вместе с землёй и слить воду.
  * Корпус разбит на цветовые части (терракота, тёмно-красный, бежевая полоса,
    охристая линия) + козёл (бежевый) — каждая часть отдельным телом в 3MF.

Единицы — миллиметры. Ось Z вверх, фронт смотрит в -Y.
Запуск: python3 vase/generate.py   (нужны numpy, scikit-image, manifold3d)
"""
import json
import math
import os
import sys
import zipfile

import numpy as np
from manifold3d import Manifold, Mesh
from skimage.measure import marching_cubes

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- параметры
VOX = float(os.environ.get("VOX", 0.75))   # шаг воксельной сетки, мм
SEED = 7

# основной массив
RBX, RBY = 80.0, 66.0     # полуоси основания
RT = 50.5                 # радиус массива на уровне горловины
HT = 160.0                # высота «плеча» скалы
CX, CY = 8.0, -4.0        # центр горловины (ось колодца)

# пик (сзади-слева)
SP0 = np.array([-28.0, 24.0, 30.0])
SP1 = np.array([-38.0, 38.0, 226.0])

# колодец под вкладыш
CAV_BOT = 55.0            # дно колодца (над ним 55 мм сплошного основания)
CAV_R0, CAV_R1 = 36.0, 38.0   # радиус у дна и на высоте +100 мм (уклон для лёгкого извлечения)
RESERVOIR = 12.0          # высота резервуара под вкладышем (ножки)
CLEAR = 1.0               # радиальный зазор вкладыш/колодец
LINER_WALL = 2.0
LINER_BOTTOM = 2.4
CB_R = 41.0               # радиус выборки под бортик вкладыша
FLANGE_T = 2.4            # толщина бортика

# благовония обратного дыма (конус) на вершине пика
SEAT_Z = 224.0            # высота площадки под конус
WASHER_R = 12.4           # гнездо под стальную шайбу М8 DIN 9021 (Ø24 мм) — защищает пластик от жара
WASHER_T = 2.2
SMOKE_HOLE_R = 2.6        # отверстие под конусом
SMOKE_TUBE_R = 4.0        # внутренний канал Ø8
GROOVE_R = 5.5            # открытое русло для дыма


def cav_r(z):
    return CAV_R0 + (z - CAV_BOT) * (CAV_R1 - CAV_R0) / 100.0


# ---------------------------------------------------------------- шум Перлина
rng = np.random.default_rng(SEED)
PERM = np.tile(rng.permutation(256), 2).astype(np.int32)
GRAD = np.array([[1, 1, 0], [-1, 1, 0], [1, -1, 0], [-1, -1, 0],
                 [1, 0, 1], [-1, 0, 1], [1, 0, -1], [-1, 0, -1],
                 [0, 1, 1], [0, -1, 1], [0, 1, -1], [0, -1, -1]], np.float32)


def perlin(x, y, z):
    xi, yi, zi = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32), np.floor(z).astype(np.int32)
    xf, yf, zf = x - xi, y - yi, z - zi
    xi &= 255; yi &= 255; zi &= 255
    fade = lambda t: t * t * t * (t * (t * 6 - 15) + 10)
    u, v, w = fade(xf), fade(yf), fade(zf)

    def g(ix, iy, iz, dx, dy, dz):
        h = PERM[PERM[PERM[ix] + iy] + iz] % 12
        gr = GRAD[h]
        return gr[..., 0] * dx + gr[..., 1] * dy + gr[..., 2] * dz

    lerp = lambda a, b, t: a + t * (b - a)
    x1, y1, z1 = (xi + 1) & 255, (yi + 1) & 255, (zi + 1) & 255
    n000 = g(xi, yi, zi, xf, yf, zf);       n100 = g(x1, yi, zi, xf - 1, yf, zf)
    n010 = g(xi, y1, zi, xf, yf - 1, zf);   n110 = g(x1, y1, zi, xf - 1, yf - 1, zf)
    n001 = g(xi, yi, z1, xf, yf, zf - 1);   n101 = g(x1, yi, z1, xf - 1, yf, zf - 1)
    n011 = g(xi, y1, z1, xf, yf - 1, zf - 1); n111 = g(x1, y1, z1, xf - 1, yf - 1, zf - 1)
    return lerp(lerp(lerp(n000, n100, u), lerp(n010, n110, u), v),
                lerp(lerp(n001, n101, u), lerp(n011, n111, u), v), w)


# направление «пластов»: поднимается вправо, как полосы на референсе
_a = math.radians(38)
U = np.array([math.cos(_a), 0.0, math.sin(_a)])
V = np.array([0.0, 1.0, 0.0])
W = np.cross(U, V)


def displacement(X, Y, Z):
    pu = X * U[0] + Z * U[2]
    pv = Y
    pw = X * W[0] + Z * W[2]
    d = np.zeros_like(X)
    # вытянутые вдоль пластов гребни (ridged noise) — «рубленые» скальные грани
    for amp, su, sv, off in ((9.0, 85.0, 21.0, 0.0), (4.0, 42.0, 10.0, 17.3), (0.6, 18.0, 6.0, 41.7)):
        n = perlin(pu / su + off, pv / sv + off, pw / sv + off)
        d += amp * (1.0 - np.abs(n) * 1.6).clip(0, 1) ** 2
    d += 3.0 * perlin(X / 45 + 9.1, Y / 45, Z / 45)
    return d - 5.5


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def field(X, Y, Z):
    s = np.clip(Z / HT, 0, 1)
    sp = s ** 1.15
    rx = RBX - (RBX - RT) * sp
    ry = RBY - (RBY - RT) * sp
    e = np.sqrt(((X - CX * s) / rx) ** 2 + ((Y - CY * s) / ry) ** 2)
    f_main = (e - 1) * np.minimum(rx, ry)
    ztop = 150.0 - 0.25 * X + 0.15 * Y
    f_main = np.maximum(f_main, Z - ztop)

    t = np.clip((Z - SP0[2]) / (SP1[2] - SP0[2]), 0, 1)
    sx = SP0[0] + (SP1[0] - SP0[0]) * t
    sy = SP0[1] + (SP1[1] - SP0[1]) * t
    rs = 52.0 * (1 - t) ** 1.5 + 12.5
    f_sp = np.maximum(np.hypot((X - sx) * 0.9, (Y - sy) * 1.15) - rs, Z - SP1[2])

    f = smin(f_main, f_sp, 12.0)
    f = f - displacement(X, Y, Z)
    return np.maximum(f, -Z)  # плоское дно z=0


# ---------------------------------------------------------------- утилиты
def to_manifold(verts, faces):
    m = Manifold(Mesh(vert_properties=np.ascontiguousarray(verts, np.float32),
                      tri_verts=np.ascontiguousarray(faces, np.uint32)))
    if m.status().name != "NoError":
        raise RuntimeError(f"manifold error: {m.status()}")
    return m


def mesh_arrays(m):
    mesh = m.to_mesh()
    return np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)


def pinch_edges(m):
    """Сколько рёбер станут неманифолдными после склейки вершин по координатам (как в STL)."""
    v, f = mesh_arrays(m)
    _, inv = np.unique(np.round(v, 5), axis=0, return_inverse=True)
    f = inv.ravel()[f]
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
    _, c = np.unique(e, axis=0, return_counts=True)
    return int((c != 2).sum())


def sphere(c, r, n=24):
    return Manifold.sphere(r, n).translate(tuple(c))


def ellipsoid(c, r, n=32):
    return Manifold.sphere(1.0, n).scale(tuple(r)).translate(tuple(c))


def capsule_chain(pts, rs, n=18):
    """Гладкая «трубка» из выпуклых оболочек соседних сфер."""
    parts = [Manifold.hull(Manifold.compose([sphere(pts[i], rs[i], n), sphere(pts[i + 1], rs[i + 1], n)]))
             for i in range(len(pts) - 1)]
    return Manifold.batch_boolean(parts, manifold3d_add)


import manifold3d as _m3d
manifold3d_add = _m3d.OpType.Add


def union(parts):
    return Manifold.batch_boolean(list(parts), manifold3d_add)


def heightfield_below(fn, x0=-130, x1=130, y0=-120, y1=120, step=2.0, zb=-30.0):
    """Замкнутое тело: всё ниже поверхности z = fn(x, y)."""
    xs = np.arange(x0, x1 + 1e-9, step)
    ys = np.arange(y0, y1 + 1e-9, step)
    GX, GY = np.meshgrid(xs, ys, indexing="ij")
    top = fn(GX, GY)
    nx, ny = len(xs), len(ys)
    vt = np.stack([GX.ravel(), GY.ravel(), top.ravel()], 1)
    vb = np.stack([GX.ravel(), GY.ravel(), np.full(nx * ny, zb)], 1)
    verts = np.vstack([vt, vb])
    idx = lambda i, j: i * ny + j
    faces = []
    off = nx * ny
    for i in range(nx - 1):
        for j in range(ny - 1):
            a, b, c, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
            faces += [(a, b, c), (a, c, d)]                       # верх (нормаль +z)
            faces += [(a + off, c + off, b + off), (a + off, d + off, c + off)]  # низ
    # боковины
    ring = [idx(i, 0) for i in range(nx)] + [idx(nx - 1, j) for j in range(1, ny)] + \
           [idx(i, ny - 1) for i in range(nx - 2, -1, -1)] + [idx(0, j) for j in range(ny - 2, 0, -1)]
    for k in range(len(ring)):
        p, q = ring[k], ring[(k + 1) % len(ring)]
        faces += [(p, p + off, q + off), (p, q + off, q)]
    m = to_manifold(verts, np.array(faces))
    if m.volume() < 0:
        raise RuntimeError("heightfield inverted")
    return m


# ---------------------------------------------------------------- скала
def build_rock():
    xs = np.arange(-102.137, 102 + 1e-9, VOX)
    ys = np.arange(-92.071, 92 + 1e-9, VOX)
    zs = np.arange(-2.213, 242 + 1e-9, VOX)
    X2, Y2 = np.meshgrid(xs, ys, indexing="ij")
    X2 = X2.astype(np.float32); Y2 = Y2.astype(np.float32)
    vol = np.empty((len(xs), len(ys), len(zs)), np.float32)
    for k, z in enumerate(zs):
        vol[:, :, k] = field(X2, Y2, np.full_like(X2, z))
        if k % 50 == 0:
            print(f"  sdf {k}/{len(zs)}", flush=True)
    # лёгкое сглаживание убирает волосяные трещины, из-за которых сетка «слипается»
    from scipy.ndimage import gaussian_filter
    vol = gaussian_filter(vol, 0.9 * 0.75 / VOX)
    # граница объёма должна быть «снаружи»
    vol[0], vol[-1], vol[:, 0], vol[:, -1], vol[:, :, 0], vol[:, :, -1] = 1, 1, 1, 1, 1, 1
    verts, faces, _, _ = marching_cubes(vol, 0.0, spacing=(VOX, VOX, VOX))
    verts += np.array([xs[0], ys[0], zs[0]])
    try:
        m = to_manifold(verts, faces)
    except RuntimeError:
        m = to_manifold(verts, faces[:, ::-1])
    if m.volume() < 0:
        m = to_manifold(verts, faces[:, ::-1])
    m = m.trim_by_plane((0, 0, 1), 0.4).translate((0, 0, -0.4))   # идеально плоское дно на z=0
    print(f"  rock raw tris: {m.num_tri()}")
    m = m.simplify(0.3)   # лёгкая «рубленность» граней
    print(f"  rock simplified tris: {m.num_tri()}")
    return m, (xs, ys, zs, vol)


def surface_y_front(x, z, grid):
    """Где фронтальная поверхность скалы (минимальный y) на (x, z)."""
    xs, ys, zs, vol = grid
    i = int(round((x - xs[0]) / VOX)); k = int(round((z - zs[0]) / VOX))
    col = vol[i, :, k]
    j = np.argmax(col < 0)
    return ys[j]


def rim_min_z(grid, r):
    """Минимальная высота верха скалы по окружности радиуса r вокруг оси колодца."""
    xs, ys, zs, vol = grid
    zmin = 1e9
    for a in np.linspace(0, 2 * math.pi, 180, endpoint=False):
        x, y = CX + r * math.cos(a), CY + r * math.sin(a)
        i = int(round((x - xs[0]) / VOX)); j = int(round((y - ys[0]) / VOX))
        col = vol[i, j, :]
        inside = np.where(col < 0)[0]
        zmin = min(zmin, zs[inside.max()])
    return zmin


# ---------------------------------------------------------------- дымовой тракт
def outer_point(grid, cx, cy, z, theta, rmax=130.0):
    """Самая дальняя точка тела по лучу из (cx, cy) под углом theta на высоте z."""
    xs, ys, zs, vol = grid
    k = int(round((z - zs[0]) / VOX))
    best = None
    for r in np.arange(0, rmax, VOX * 0.5):
        x, y = cx + r * math.cos(theta), cy + r * math.sin(theta)
        i = int(round((x - xs[0]) / VOX)); j = int(round((y - ys[0]) / VOX))
        if 0 <= i < len(xs) and 0 <= j < len(ys) and vol[i, j, k] < 0:
            best = r
    return best


def build_smoke_path(grid, seat_xy):
    """Возвращает (тело для вычитания, точки русла, точка у основания).
    Путь дыма: отверстие под конусом → скрытый канал вниз и наружу →
    открытое русло по левому склону скалы → чаша у основания."""
    sx, sy = seat_xy
    exit_z = SEAT_Z - 36.0
    # направление выхода: влево и чуть назад, дальше русло заворачивает к фронту-слева
    th_top, th_bot = math.radians(170), math.radians(222)
    zs_path = np.arange(exit_z, 9.0, -1.5)
    pts = []
    for z in zs_path:
        t = (exit_z - z) / (exit_z - 9.0)
        th = th_top + (th_bot - th_top) * (t ** 0.8)
        # ось, от которой ищем поверхность: вверху — ось пика, ниже — основного массива
        tt = np.clip((z - SP0[2]) / (SP1[2] - SP0[2]), 0, 1)
        spx, spy = SP0[0] + (SP1[0] - SP0[0]) * tt, SP0[1] + (SP1[1] - SP0[1]) * tt
        s = min(z / HT, 1.0)
        w = np.clip((z - 80.0) / 35.0, 0, 1)
        cx, cy = (1 - w) * CX * s + w * spx, (1 - w) * CY * s + w * spy
        r = outer_point(grid, cx, cy, z, th)
        if r is None:
            continue
        pts.append([cx, cy, z, th, r])
    pts = np.array(pts)
    # сглаживаем радиус, чтобы русло было плавным, а не повторяло каждую выемку
    r = pts[:, 4]
    k = 7
    r_s = np.convolve(np.pad(r, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), mode="same")[k:-k]
    r_s = np.minimum(r_s, r)              # не выходить за поверхность
    depth_in = 2.2                         # центр русла чуть внутри поверхности
    groove = np.stack([pts[:, 0] + (r_s - depth_in) * np.cos(pts[:, 3]),
                       pts[:, 1] + (r_s - depth_in) * np.sin(pts[:, 3]),
                       pts[:, 2]], 1)
    cuts = []
    # гнездо под шайбу и отверстие
    cuts.append(Manifold.cylinder(40, WASHER_R, WASHER_R, 96).translate((sx, sy, SEAT_Z - WASHER_T)))
    cuts.append(Manifold.cylinder(WASHER_T + 6, SMOKE_HOLE_R + 0.6, SMOKE_HOLE_R, 48).translate((sx, sy, SEAT_Z - WASHER_T - 6)))
    # скрытый канал: вниз, затем по диагонали (~45°, печатается без поддержек) к выходу
    entry = groove[0] - np.array([math.cos(pts[0, 3]), math.sin(pts[0, 3]), 0]) * 6.0
    mid = np.array([sx, sy, SEAT_Z - WASHER_T - 10.0])
    tube = [mid + np.array([0, 0, 5.0]), mid]
    n = 10
    for i in range(1, n + 1):
        tube.append(mid + (entry - mid) * i / n)
    cuts.append(capsule_chain([tuple(p) for p in tube], [SMOKE_TUBE_R] * len(tube), 20))
    # открытое русло
    gp = [tuple(entry)] + [tuple(p) for p in groove[::2]]
    cuts.append(capsule_chain(gp, [GROOVE_R] * len(gp), 20))
    # чаша у основания, куда «стекает» дым
    end = groove[-1]
    th = pts[-1, 3]
    bowl_c = (end[0] + 6 * math.cos(th), end[1] + 6 * math.sin(th), 12.0)
    cuts.append(Manifold.sphere(1.0, 48).scale((17, 17, 9)).translate(bowl_c))
    return union(cuts), groove


# ---------------------------------------------------------------- козёл
def build_goat():
    """Стилизованный горный козёл (строится мордой в +X, потом разворачивается), копыта задних ног на z=0,
    передние стоят на уступе выше (z=STEP)."""
    STEP = 9.0
    parts = []
    # туловище, слегка задрано вперёд (карабкается)
    torso = Manifold.sphere(1.0, 40).scale((15.5, 7.6, 8.6)).rotate((0, -14, 0)).translate((0, 0, 23))
    parts.append(torso)
    parts.append(ellipsoid((-10, 0, 22), (7.5, 7.2, 8.0)))          # круп
    parts.append(ellipsoid((9, 0, 26), (7.5, 7.0, 8.4)))            # грудь
    # шея и голова
    parts.append(capsule_chain([(10, 0, 28), (15, 0, 35), (18, 0, 39)], [6.2, 4.8, 4.4]))
    parts.append(Manifold.hull(Manifold.compose([sphere((19.5, 0, 41), 5.0, 28), sphere((26.5, 0, 37.2), 3.3, 24)])))
    # борода
    parts.append(capsule_chain([(25, 0, 34.5), (24.2, 0, 31.5), (23.6, 0, 29.6)], [2.0, 1.6, 1.3]))
    # рога: дуга назад и вниз
    for s in (-1, 1):
        arc = []
        rs = []
        for i in range(9):
            t = i / 8
            ang = math.radians(-20 + 200 * t)
            arc.append((15.5 - 9.5 * math.sin(ang * 0.75) - 2 * t, s * (2.6 + 2.2 * t), 44.5 + 8.5 * math.sin(math.radians(170 * t)) - 3 * t))
            rs.append(2.3 - 1.0 * t)
        parts.append(capsule_chain(arc, rs, 16))
        # уши
        parts.append(Manifold.sphere(1.0, 20).scale((3.4, 1.4, 1.5)).rotate((0, 0, s * 65)).rotate((s * 25, 0, 0))
                     .translate((16.0, s * 5.6, 41.5)))
        # глаза-ямки не делаем (слишком мелко для FDM)
    # хвостик
    parts.append(capsule_chain([(-16, 0, 27), (-19.5, 0, 31.5)], [2.4, 1.6]))
    # ноги: задние на z=0, передние на уступе
    for s in (-1, 1):
        parts.append(capsule_chain([(-11, s * 4.2, 20), (-14.5, s * 4.0, 10), (-11.5, s * 4.0, 2.4)], [4.2, 2.7, 2.4]))
        parts.append(Manifold.hull(Manifold.compose([sphere((-11.5, s * 4.0, 2.4), 2.4, 16),
                                                     Manifold.cylinder(1.0, 2.8, 2.6, 20).translate((-11.0, s * 4.0, 0))])))
        fx = 13.5 if s < 0 else 17.0   # одна передняя нога чуть выше и впереди — шаг
        fz = STEP + (0.0 if s < 0 else 4.0)
        parts.append(capsule_chain([(10.5, s * 4.0, 21), (fx - 1.5, s * 4.0, fz + 7.5), (fx, s * 4.0, fz + 2.4)], [4.0, 2.7, 2.4]))
        parts.append(Manifold.hull(Manifold.compose([sphere((fx, s * 4.0, fz + 2.4), 2.4, 16),
                                                     Manifold.cylinder(1.0, 2.8, 2.6, 20).translate((fx + 0.5, s * 4.0, fz))])))
    return union(parts), STEP


# ---------------------------------------------------------------- вкладыш
def build_liner(z_flange_seat):
    z0 = CAV_BOT + RESERVOIR                      # низ дна вкладыша
    z_top = z_flange_seat                         # верх стенки = низ бортика
    h = z_top - z0
    seg = 128
    r_out0, r_out1 = cav_r(z0) - CLEAR, cav_r(z_top) - CLEAR
    outer = Manifold.cylinder(h, r_out0, r_out1, seg)
    inner = Manifold.cylinder(h + 1, r_out0 - LINER_WALL, r_out1 - LINER_WALL + (LINER_WALL * 0), seg).translate((0, 0, LINER_BOTTOM))
    cup = outer - inner
    # бортик-подвес
    flange = Manifold.cylinder(FLANGE_T, CB_R - 0.8, CB_R - 0.8, seg) - Manifold.cylinder(FLANGE_T + 2, r_out1 - LINER_WALL, r_out1 - LINER_WALL, seg).translate((0, 0, -1))
    cup = cup + flange.translate((0, 0, h))
    # два ушка с отверстием под палец/крючок
    for s in (-1, 1):
        tab = Manifold.cube((14, 2.4, 13)).translate((-7, -1.2, 0))
        hole = Manifold.cylinder(4, 3.2, 3.2, 32).rotate((90, 0, 0)).translate((0, 2, 7.5))
        tab = (tab - hole).translate((0, s * (r_out1 - LINER_WALL + 1.2), h + FLANGE_T - 0.5))
        cup = cup + tab
    # дренаж: отверстия в дне
    holes = [Manifold.cylinder(10, 3.0, 3.0, 24).translate((0, 0, -2))]
    for k in range(6):
        a = k * math.pi / 3
        holes.append(Manifold.cylinder(10, 2.6, 2.6, 24).translate((17 * math.cos(a), 17 * math.sin(a), -2)))
    # и прорези у дна по бокам (если дно забьётся землёй)
    for k in range(4):
        a = 45 + k * 90
        holes.append(Manifold.cube((8, 3, 40)).translate((-4, -1.5, -20)).rotate((0, 90, 0))
                     .translate((0, 0, LINER_BOTTOM + 3)).rotate((0, 0, a)))
    cup = cup - union(holes)
    # ножки: создают резервуар под вкладышем
    feet = []
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        feet.append(Manifold.cylinder(RESERVOIR, 4.5, 5.5, 32).translate((26 * math.cos(a), 26 * math.sin(a), -RESERVOIR)))
    cup = cup + union(feet)
    return cup.translate((CX, CY, z0)), z0 - RESERVOIR


# ---------------------------------------------------------------- 3MF
def write_3mf(path, parts, name):
    """parts: [(имя, Manifold, номер филамента)] — одним объектом из нескольких частей
    (как в Bambu Studio / OrcaSlicer), плюс конфиг с номерами филаментов."""
    objs, comps, cfg_parts = [], [], []
    for i, (pname, m, ext) in enumerate(parts, start=1):
        v, f = mesh_arrays(m)
        vs = "".join(f'<vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a, b, c in v)
        ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in f)
        objs.append(f'<object id="{i}" name="{pname}" type="model"><mesh><vertices>{vs}</vertices>'
                    f'<triangles>{ts}</triangles></mesh></object>')
        comps.append(f'<component objectid="{i}"/>')
        cfg_parts.append(f'    <part id="{i}" subtype="normal_part">\n      <metadata key="name" value="{pname}"/>\n'
                         f'      <metadata key="extruder" value="{ext}"/>\n    </part>')
    aid = len(parts) + 1
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n'
             '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
             f'<metadata name="Title">{name}</metadata>\n<resources>\n' + "\n".join(objs) +
             f'\n<object id="{aid}" name="{name}" type="model"><components>{"".join(comps)}</components></object>\n'
             f'</resources>\n<build><item objectid="{aid}" transform="1 0 0 0 1 0 0 0 1 128 128 0"/></build>\n</model>\n')
    cfg = ('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n'
           f'  <object id="{aid}">\n    <metadata key="name" value="{name}"/>\n    <metadata key="extruder" value="1"/>\n'
           + "\n".join(cfg_parts) + '\n  </object>\n</config>\n')
    ctypes = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
              '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
              '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
              '<Default Extension="config" ContentType="text/xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
            '</Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ctypes)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)
        z.writestr("Metadata/model_settings.config", cfg)


def write_stl(path, m):
    v, f = mesh_arrays(m)
    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    data = np.zeros(len(f), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    data["n"], data["v"] = n, tri
    with open(path, "wb") as fh:
        fh.write(b"goat-rock planter".ljust(80, b" "))
        fh.write(np.uint32(len(f)).tobytes())
        fh.write(data.tobytes())


# ---------------------------------------------------------------- сборка
def dbg(name, m):
    if os.environ.get('DEBUG'):
        print(f'  [dbg] {name}: pinch={pinch_edges(m)}', flush=True)


def main():
    print("1/5 скала")
    rock, grid = build_rock()

    print("2/5 козёл и уступ")
    goat, step = build_goat()
    goat = goat.rotate((0, 0, 180))          # морда влево-вверх — идёт к вершине с благовонием
    GX, GZ = 4.0, 96.0                       # где стоит козёл (x, высота задних копыт)
    ys = surface_y_front(GX, GZ + 22, grid)  # поверхность на уровне туловища
    gy = ys + 1.5                            # козёл утоплен в скалу ~6 мм — прочное крепление
    goat = goat.translate((GX, gy, GZ))
    # уступ под копытами: клин с нижней гранью 45° (печатается без поддержек)
    ledge_front = gy - 9.0
    back = gy + 25.0
    jr = np.random.default_rng(3)
    def wedge(x0, x1, ztop, yfront):
        # «низкополигональный» каменный выступ: плоский верх под копыта,
        # скошенный перед и низ, уходящий в скалу под ~50° (печать без поддержек)
        j = lambda a: a + jr.uniform(-1.5, 1.5)
        depth = back - yfront
        pts = [(j(x0), yfront + 2, ztop), (j(x1), yfront + 1, ztop), ((x0 + x1) / 2, yfront - 1, ztop),
               (x0 - 2, back, ztop), (x1 + 2, back, ztop),
               (j(x0) + 2, yfront + 1, ztop - 6), (j(x1) - 2, yfront + 2, ztop - 7),
               ((x0 + x1) / 2, yfront + 3, ztop - 9),
               (x0 + 4, back, ztop - 8 - depth), (x1 - 4, back, ztop - 8 - depth)]
        return Manifold.hull_points(pts)
    # задние копыта справа (ниже), передние слева на ступеньке выше
    ledge = wedge(GX - 3, GX + 22, GZ, ledge_front) + wedge(GX - 26, GX - 3, GZ + step, ledge_front - 1)
    rock = rock + ledge
    dbg('ledge', rock)

    # площадка на вершине пика под конус благовоний
    seat_xy = (SP1[0], SP1[1])
    pedestal = Manifold.cylinder(SEAT_Z - 200, 15.0, 13.5, 64).translate((seat_xy[0], seat_xy[1], 200))
    rock = rock + pedestal
    # срезаем всё выше площадки (конусом — края площадки скошены, без «зубцов»)
    rock = rock - Manifold.cylinder(40, 16.0, 56.0, 96).translate((seat_xy[0], seat_xy[1], SEAT_Z))
    dbg('seat', rock)
    smoke, groove = build_smoke_path(grid, seat_xy)
    # контроль: русло не должно ослаблять стенку колодца
    d = np.hypot(groove[:, 0] - CX, groove[:, 1] - CY)
    wall = np.where(groove[:, 2] > CAV_BOT - 6, d - GROOVE_R - np.where(groove[:, 2] > 135, CB_R, CAV_R1), 99)
    print(f"  мин. стенка между руслом дыма и колодцем: {wall.min():.1f} мм")

    print("3/5 колодец под вкладыш")
    rim = rim_min_z(grid, CB_R + 2.0)
    seat = rim - 7.0                          # полка, на которой висит бортик вкладыша
    print(f"  мин. высота края: {rim:.1f} мм, полка бортика: {seat:.1f} мм")
    hcav = 300 - CAV_BOT
    cavity = Manifold.cylinder(hcav, CAV_R0, cav_r(300), 160).translate((CX, CY, CAV_BOT))
    counterbore = Manifold.cylinder(300 - seat, CB_R, CB_R, 160).translate((CX, CY, seat))
    body = rock - cavity - counterbore - smoke
    single = union([p for p in (body + goat).decompose() if p.volume() > 5.0])
    dbg('cavity+smoke', body)
    body = body - goat                       # чтобы части не пересекались

    print("4/5 цветовые зоны")
    S1 = lambda x, y: 34 + 0.95 * x + 7 * np.sin(x / 21.0 + 0.6) + 0.18 * y + 3 * np.sin(y / 17.0)
    LINE, BAND = 2.6, 8.0
    H1 = heightfield_below(S1)
    H2 = heightfield_below(lambda x, y: S1(x, y) + LINE)
    H3 = heightfield_below(lambda x, y: S1(x, y) + LINE + BAND)
    # вторая, тонкая светлая жила слева-выше (как на референсе)
    red = body ^ H1
    ochre = (body ^ H2) - H1
    beige = (body ^ H3) - H2
    orange = body - H3

    print("5/5 вкладыш и экспорт")
    liner, _ = build_liner(seat)

    # убираем пылинки-осколки (< 5 мм³), которые иногда остаются на границах зон
    def clean(m):
        return union([p for p in m.decompose() if p.volume() > 5.0])
    orange, red, beige, ochre = clean(orange), clean(red), clean(beige), clean(ochre)

    parts = [("Скала — терракота", orange, 1), ("Скала — тёмно-красный", red, 2),
             ("Полоса — бежевый", beige, 3), ("Линия — охра", ochre, 4), ("Козёл — бежевый", goat, 3)]
    report = {}
    for pname, m, ext in parts + [("Вкладыш", liner, 1)]:
        bb = m.bounding_box()
        report[pname] = dict(tris=m.num_tri(), stl_pinch_edges=pinch_edges(m), volume_cm3=round(m.volume() / 1000, 1), genus=m.genus(),
                             bbox=[round(c, 1) for c in bb])
    bb = single.bounding_box()
    report["Одноцветный корпус"] = dict(shells=len(single.decompose()), stl_pinch_edges=pinch_edges(single))
    report["Габариты корпуса, мм"] = [round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1), round(bb[5] - bb[2], 1)]
    inner_r = cav_r(seat) - CLEAR - LINER_WALL
    report["Объём земли во вкладыше, мл"] = round(math.pi * inner_r ** 2 * (seat - CAV_BOT - RESERVOIR - LINER_BOTTOM) / 1000)
    report["Резервуар под вкладышем, мл"] = round(math.pi * CAV_R0 ** 2 * RESERVOIR / 1000 * 0.9)
    report["Полка бортика, z мм"] = round(seat, 1)
    sp = [[seat_xy[0], seat_xy[1], SEAT_Z + 6], [seat_xy[0], seat_xy[1], SEAT_Z - WASHER_T - 10]]
    sp += groove[::5].round(1).tolist()
    report["smoke_path"] = sp
    print(json.dumps(report, ensure_ascii=False, indent=1))
    with open(os.path.join(OUT, "report.json"), "w") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)

    write_3mf(os.path.join(OUT, "goat_planter_multicolor.3mf"), parts, "Кашпо Козёл на скале")
    write_3mf(os.path.join(OUT, "goat_planter_liner.3mf"), [("Вкладыш", liner.translate((-CX, -CY, -liner.bounding_box()[2])), 1)], "Вкладыш")
    names = ["body_terracotta", "body_red", "stripe_beige", "line_ochre", "goat_beige"]
    for (pname, m, _), fn in zip(parts, names):
        write_stl(os.path.join(OUT, f"{fn}.stl"), m)
    write_stl(os.path.join(OUT, "body_single_color.stl"), single)
    write_stl(os.path.join(OUT, "liner.stl"), liner.translate((-CX, -CY, -liner.bounding_box()[2])))
    # для превью — вкладыш в рабочем положении
    write_stl(os.path.join(OUT, "_preview_liner_in_place.stl"), liner)
    print("готово:", OUT)


if __name__ == "__main__":
    main()
