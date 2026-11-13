"""
Ваза-кашпо «Козёл на скале» с курильницей обратного дыма — генератор модели для 3D-печати.
Версия в 2 цвета: терракота (корпус) и бежевый (полоса, русло дыма, козёл).
Скальный рельеф — только спереди; бока и спина — гладкая круглая ваза с плавным переходом.

Форма повторяет референс: вытянутая конусная ваза-скала, круглая горловина с ровным
краем справа сверху, за ней острый пик. Крупные гладкие грани «стекают» по диагонали,
по корпусу идёт широкая светлая полоса с охристой кромкой, ниже — тёмно-красный пласт.

Функции декора:
  * Внутри — горшок, повторяющий форму вазы (стенка ≥ 7 мм). Дно — перфорированная
    воронка 45° (печатается без поддержек), под ней резервуар для лишней воды.
    Трубка у задней стенки горловины — щуп уровня воды и полив снизу.
    Корпус глухой: вода не течёт на стол.
  * Вершина пика — гнездо под конус обратного дыма (на стальной шайбе).
    Дым уходит в скрытый канал и стекает по светлой «жиле» на левом склоне — это
    открытое русло — в чашу у основания.
  * Козёл стоит на уступе и идёт вверх, к вершине с благовонием.

Единицы — мм. Z вверх, фронт смотрит в -Y.
Запуск: python3 vase/generate.py  (numpy, scipy, scikit-image, manifold3d)
"""
import json
import math
import os
import zipfile

import numpy as np
from manifold3d import Manifold, Mesh
from skimage.measure import marching_cubes

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- параметры
VOX = float(os.environ.get("VOX", 0.75))   # шаг воксельной сетки
SEED = 11

# Силуэт снят с референса (вид спереди, H = 232 мм):
#   левый край — прямая от основания к вершине пика, правый — от основания к горловине.
H_TOP = 244.0              # вершина пика (площадка курильницы)
RIM_Z = 206.0              # край горловины
BASE_X = (-70.5, 70.0)     # основание по X
BASE_Y = (-60.0, 60.0)     # основание по Y
RIM_EDGE_X = 41.0          # правый край на уровне горловины
NECK = (12.0, -6.0)        # ось горловины
NECK_IN = 22.0             # внутренний радиус горловины (Ø44)
NECK_R = 29.0              # наружный радиус губы горловины
# пик (сзади-слева): центр сечения и вершина
PK_Z0 = 60.0
PK_C0 = (-25.0, 15.0)
PK_C1 = (-13.0, 31.0)
PK_TOP_R = 15.0
CROWN_H = 7.0              # каменные зубцы вокруг гнезда курильницы

# внутренняя полость (горшок)
WALL = 14.0                # стенка спереди, где рельеф (рельеф ±6 → стенка ≥ 7 мм)
WALL_BACK = 6.5            # стенка сзади и по бокам: поверхность гладкая, рельефа нет
# рельеф только спереди: полный до FRONT_ANG[0] от фронта, к FRONT_ANG[1] плавно сходит на нет
FRONT_ANG = (62.0, 112.0)
STRIPE_ANG = 78.0          # полоса заканчивается на боках
FLOOR = 6.0                # толщина дна
FUNNEL_APEX = 14.0         # вершина воронки-дна (низ резервуара — FLOOR)
FUNNEL_T = 3.4             # толщина воронки по вертикали (2,4 мм по нормали)
PIPE_R, PIPE_WALL = 5.0, 1.6
PIPE_XY = (12.0, 11.0)     # трубка уровня воды — у задней стенки горловины

# курильница
WASHER_R = 9.3             # гнездо под шайбу М6 DIN 9021 (Ø18 × 1,6 мм)
WASHER_T = 1.8
SMOKE_HOLE_R = 2.5
SMOKE_TUBE_R = 3.6         # скрытый канал Ø7,2
GROOVE_R = 5.5             # открытое русло ~11 мм

# козёл и уступы под ним
GOAT_X, GOAT_Z, GOAT_STEP = 4.0, 132.0, 9.0

# цветовые пласты: граница поднимается вправо (как на фото, наклон ≈ 2:1)
def S1(x, y):
    return 98.0 + 1.97 * x + 5.0 * np.sin(x / 17.0 + 0.4) + 0.5 * y + 3.0 * np.sin(y / 15.0)
BAND = 26.0                # бежевая полоса (толщина по вертикали)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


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



# ---------------------------------------------------------------- форма
def ridged(pu, pw, pr, su, sw, off):
    n = perlin(pu / su + off, pw / sw + off * 0.37, pr / 40.0 + off * 0.71)
    return (1.0 - np.abs(n) * 1.8).clip(0, 1) ** 1.15


def surface_detail(X, Y, Z, theta):
    """Крупные гладкие грани, вытянутые вдоль «потока»: вверху почти вертикально,
    внизу — по диагонали (как пласты на референсе)."""
    R0 = 62.0
    s = theta * R0
    a = np.radians(30.0 + 52.0 * smoothstep(30, 190, Z))
    ca, sa = np.cos(a), np.sin(a)
    pu = s * ca + Z * sa          # вдоль потока
    pw = -s * sa + Z * ca         # поперёк
    pr = np.hypot(X, Y)
    d = 7.0 * ridged(pu, pw, pr, 130.0, 34.0, 0.0)
    d += 3.4 * ridged(pu, pw, pr, 60.0, 15.0, 23.1)
    return d


def displacement(X, Y, Z):
    # угол вокруг оси вазы со «швом» сзади; шов сглаживаем смешиванием двух развёрток
    th = np.arctan2(-X, -Y)                     # 0 = фронт, ±π = зад
    th2 = np.where(th < 0, th + 2 * np.pi, th)
    w = smoothstep(np.pi * 0.35, np.pi * 0.65, np.abs(th))
    d = surface_detail(X, Y, Z, th) * (1 - w) + surface_detail(X, Y, Z, th2) * w
    d += 2.5 * perlin(X / 70 + 3.3, Y / 70 + 1.1, Z / 70)   # мягкая неровность силуэта
    return d - 5.0


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def frustum(X, Y, Z):
    """Основное тело (без пика): сечение-эллипс, края — прямые с референса. Без крышки."""
    L = BASE_X[0] + (PK_C1[0] - PK_TOP_R - BASE_X[0]) * Z / H_TOP
    R = BASE_X[1] + (RIM_EDGE_X - BASE_X[1]) * Z / RIM_Z
    F = BASE_Y[0] + (NECK[1] - NECK_R - BASE_Y[0]) * Z / RIM_Z
    Bk = BASE_Y[1] + (PK_C1[1] + PK_TOP_R * 1.1 - BASE_Y[1]) * Z / H_TOP
    cx, cy, rx, ry = (L + R) / 2, (F + Bk) / 2, (R - L) / 2, (Bk - F) / 2
    e = np.sqrt(((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2)
    return (e - 1) * np.minimum(rx, ry), L


def front_weight(X, Y, Z):
    """1 — фронт (рельеф), 0 — бока/спина (гладко). Угол считается от оси тела,
    а выше горловины — от оси пика, чтобы лицевая сторона пика тоже была скальной."""
    L = BASE_X[0] + (PK_C1[0] - PK_TOP_R - BASE_X[0]) * Z / H_TOP
    R_ = BASE_X[1] + (RIM_EDGE_X - BASE_X[1]) * Z / RIM_Z
    F = BASE_Y[0] + (NECK[1] - NECK_R - BASE_Y[0]) * Z / RIM_Z
    Bk = BASE_Y[1] + (PK_C1[1] + PK_TOP_R * 1.1 - BASE_Y[1]) * Z / H_TOP
    cx, cy = (L + R_) / 2, (F + Bk) / 2
    t = np.clip((Z - PK_Z0) / (H_TOP - PK_Z0), 0, 1)
    px = PK_C0[0] + (PK_C1[0] - PK_C0[0]) * t
    py = PK_C0[1] + (PK_C1[1] - PK_C0[1]) * t
    m = smoothstep(RIM_Z - 40, RIM_Z - 5, Z)
    ax, ay = cx * (1 - m) + px * m, cy * (1 - m) + py * m
    ang = np.degrees(np.abs(np.arctan2(X - ax, -(Y - ay))))     # 0° = фронт (−Y)
    return 1 - smoothstep(FRONT_ANG[0], FRONT_ANG[1], ang)


def peak(X, Y, Z, L):
    t = np.clip((Z - PK_Z0) / (H_TOP - PK_Z0), 0, 1)
    px = PK_C0[0] + (PK_C1[0] - PK_C0[0]) * t
    py = PK_C0[1] + (PK_C1[1] - PK_C0[1]) * t
    rx = np.maximum(px - L, PK_TOP_R)
    return np.hypot((X - px) / rx, (Y - py) / (rx * 1.1)) * rx - rx


def front_y(x, z):
    """Y передней поверхности гладкой формы (без рельефа) в точке (x, z)."""
    L = BASE_X[0] + (PK_C1[0] - PK_TOP_R - BASE_X[0]) * z / H_TOP
    R = BASE_X[1] + (RIM_EDGE_X - BASE_X[1]) * z / RIM_Z
    F = BASE_Y[0] + (NECK[1] - NECK_R - BASE_Y[0]) * z / RIM_Z
    Bk = BASE_Y[1] + (PK_C1[1] + PK_TOP_R * 1.1 - BASE_Y[1]) * z / H_TOP
    cx, cy, rx, ry = (L + R) / 2, (F + Bk) / 2, (R - L) / 2, (Bk - F) / 2
    return cy - ry * math.sqrt(max(0.0, 1 - ((x - cx) / rx) ** 2))


LEDGES = [(GOAT_X - 4, GOAT_X + 21, GOAT_Z), (GOAT_X - 27, GOAT_X - 4, GOAT_Z + GOAT_STEP)]


def ledges_field(X, Y, Z):
    """Каменные уступы под копытами: плоский верх, низ уходит в скалу под 45°."""
    f = np.full_like(X, 1e3)
    for x0, x1, zt in LEDGES:
        yf = front_y((x0 + x1) / 2, zt) - 11.0
        yfw = yf + 2.5 * np.sin(X / 4.0 + zt)          # неровный передний край
        fs = np.maximum.reduce([x0 - X, X - x1, Z - zt, yfw - Y, (zt - 12.0 + (Y - yf)) - Z])
        f = np.minimum(f, fs)
    return f


def field(X, Y, Z):
    nx, ny = NECK
    f_fr, L = frustum(X, Y, Z)
    cap = np.maximum(RIM_Z - 3 + 0.25 * (-(X - nx) + (Y - ny)), RIM_Z - 12)
    f_fr = np.maximum(f_fr, Z - cap)
    dp = np.hypot(X - PK_C1[0], Y - PK_C1[1])
    # «корона»: зубцы скалы вокруг гнезда, сама площадка под шайбу — на H_TOP
    ang = np.arctan2(Y - PK_C1[1], X - PK_C1[0])
    teeth = CROWN_H * np.clip(np.sin(5 * ang + 0.7) * 0.8 + 0.45 * np.sin(11 * ang + 2.0) + 0.25, 0, 1)
    top_local = H_TOP + teeth * smoothstep(WASHER_R + 1.2, WASHER_R + 3.0, dp)
    f_pk = np.maximum(peak(X, Y, Z, L), Z - top_local)
    f_rock = smin(f_fr, f_pk, 12.0)
    f_led = ledges_field(X, Y, Z)
    f_rock = smin(f_rock, f_led, 7.0)
    dn = np.hypot(X - nx, Y - ny)
    calm_rim = smoothstep(RIM_Z - 16, RIM_Z - 4, Z) * (1 - smoothstep(NECK_R - 1, NECK_R + 5, dn))
    calm_top = smoothstep(H_TOP - 6, H_TOP - 1, Z) * (1 - smoothstep(WASHER_R + 1, WASHER_R + 3, dp))
    calm_led = 0.75 * (1 - smoothstep(0.0, 4.0, f_led)) * smoothstep(-3.0, 0.0, Z - np.where(X < GOAT_X - 4, GOAT_Z + GOAT_STEP, GOAT_Z) + 2.0)
    wf = front_weight(X, Y, Z)
    disp = displacement(X, Y, Z) * wf * (1 - 0.92 * np.maximum(np.maximum(calm_rim, calm_top), calm_led))
    f_neck = np.maximum(dn - NECK_R, np.maximum(Z - RIM_Z, 150 - Z))
    f = smin(f_rock - disp, f_neck, 5.0)
    f = np.maximum(f, np.where((dn < NECK_R + 0.5) & (f_pk > 4), Z - RIM_Z, -1e3))
    f = np.maximum(f, Z - top_local)
    return np.maximum(f, -Z)


def interior_field(X, Y, Z):
    """Полость-горшок: повторяет форму вазы с отступом WALL, сверху сходится к горловине под 45°."""
    nx, ny = NECK
    f_fr, _ = frustum(X, Y, Z)
    dn = np.hypot(X - nx, Y - ny)
    rb = NECK_IN + np.maximum(0, RIM_Z - 18 - Z)
    extra = 7.0 * (1 - smoothstep(18, 40, Z))        # у дна стенка толще — там чаша для дыма
    wall = WALL_BACK + (WALL - WALL_BACK) * front_weight(X, Y, Z)
    bottle = np.maximum(np.maximum(f_fr + wall + extra * front_weight(X, Y, Z), dn - rb), FLOOR - Z)
    bore = np.maximum(dn - NECK_IN, np.maximum(Z - (RIM_Z + 10), (RIM_Z - 40) - Z))
    return np.minimum(bottle, bore)


def mc_manifold(vol, xs, ys, zs, sigma):
    from scipy.ndimage import gaussian_filter
    if sigma > 0:
        vol = gaussian_filter(vol, sigma)
    vol[0], vol[-1], vol[:, 0], vol[:, -1], vol[:, :, 0], vol[:, :, -1] = 1, 1, 1, 1, 1, 1
    verts, faces, _, _ = marching_cubes(vol, 0.0, spacing=(VOX, VOX, VOX))
    verts += np.array([xs[0], ys[0], zs[0]])
    m = to_manifold(verts, faces)
    if m.volume() < 0:
        m = to_manifold(verts, faces[:, ::-1])
    return m, vol


def build_body():
    xs = np.arange(-84.137, 84 + 1e-9, VOX)
    ys = np.arange(-74.071, 74 + 1e-9, VOX)
    zs = np.arange(-2.213, H_TOP + CROWN_H + 4 + 1e-9, VOX)
    X2, Y2 = np.meshgrid(xs, ys, indexing="ij")
    X2 = X2.astype(np.float32); Y2 = Y2.astype(np.float32)
    vol = np.empty((len(xs), len(ys), len(zs)), np.float32)
    ivol = np.empty_like(vol)
    for k, z in enumerate(zs):
        Zk = np.full_like(X2, z)
        vol[:, :, k] = field(X2, Y2, Zk)
        ivol[:, :, k] = interior_field(X2, Y2, Zk)
    m, vol = mc_manifold(vol, xs, ys, zs, 0.8 * 0.75 / VOX)
    m = m.trim_by_plane((0, 0, 1), 0.4).translate((0, 0, -0.4))
    m = m.simplify(0.2)
    inner, _ = mc_manifold(ivol, xs, ys, zs, 0.6 * 0.75 / VOX)
    inner = inner.simplify(0.1)
    print(f"  тело {m.num_tri()} тр., полость {inner.num_tri()} тр., объём полости {inner.volume() / 1000:.0f} мл", flush=True)
    return m, inner, (xs, ys, zs, vol)


def column_front_y(grid, x, z):
    xs, ys, zs, vol = grid
    i = int(round((x - xs[0]) / VOX)); k = int(round((z - zs[0]) / VOX))
    return ys[np.argmax(vol[i, :, k] < 0)]


def outer_point(grid, cx, cy, z, theta, rmax=130.0):
    xs, ys, zs, vol = grid
    k = int(round((z - zs[0]) / VOX))
    best = None
    for r in np.arange(0, rmax, VOX * 0.5):
        x, y = cx + r * math.cos(theta), cy + r * math.sin(theta)
        i = int(round((x - xs[0]) / VOX)); j = int(round((y - ys[0]) / VOX))
        if 0 <= i < len(xs) and 0 <= j < len(ys) and vol[i, j, k] < 0:
            best = r
    return best


# ---------------------------------------------------------------- дымовой тракт
def build_smoke(grid):
    """Гнездо под шайбу на вершине пика → скрытый канал → открытое русло по левому склону
    (светлая жила с фото) → чаша у основания. Возвращает (вырез, облицовка, путь)."""
    sx, sy, top = PK_C1[0], PK_C1[1], H_TOP
    # (z, угол от оси, ось: 'pk' — пик, 'fr' — тело). Угол −150° = слева-спереди.
    plan = [(204, -150, "pk"), (190, -152, "pk"), (168, -152, "fr"), (140, -150, "fr"),
            (110, -146, "fr"), (80, -140, "fr"), (52, -132, "fr"), (28, -124, "fr"), (12, -118, "fr")]
    zs_p = np.array([p[0] for p in plan], float)
    th_p = np.radians([p[1] for p in plan])
    pts = []
    for z in np.arange(plan[0][0], plan[-1][0] - 1e-6, -1.5):
        th = float(np.interp(-z, -zs_p, th_p))
        t = np.clip((z - PK_Z0) / (H_TOP - PK_Z0), 0, 1)
        pkx, pky = PK_C0[0] + (PK_C1[0] - PK_C0[0]) * t, PK_C0[1] + (PK_C1[1] - PK_C0[1]) * t
        _, L = frustum(np.float32(0), np.float32(0), np.float32(z))
        R = BASE_X[1] + (RIM_EDGE_X - BASE_X[1]) * z / RIM_Z
        F = BASE_Y[0] + (NECK[1] - NECK_R - BASE_Y[0]) * z / RIM_Z
        Bk = BASE_Y[1] + (PK_C1[1] + PK_TOP_R * 1.1 - BASE_Y[1]) * z / H_TOP
        frx, fry = (L + R) / 2, (F + Bk) / 2
        w = float(smoothstep(168, 192, z))
        cx, cy = (1 - w) * frx + w * pkx, (1 - w) * fry + w * pky
        r = outer_point(grid, cx, cy, z, th)
        if r is not None:
            pts.append([cx, cy, z, th, r])
    pts = np.array(pts)
    r = pts[:, 4]
    # русло идёт строго по реальной поверхности (лёгкое сглаживание), иначе на буграх
    # оно уходит в туннель
    k = 2
    r_s = np.convolve(np.pad(r, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), mode="same")[k:-k]
    r_s = np.minimum(r_s, r)
    depth_in = 1.0
    groove = np.stack([pts[:, 0] + (r_s - depth_in) * np.cos(pts[:, 3]),
                       pts[:, 1] + (r_s - depth_in) * np.sin(pts[:, 3]), pts[:, 2]], 1)
    for c in range(2):
        groove[:, c] = np.convolve(np.pad(groove[:, c], 4, mode="edge"), np.ones(9) / 9, mode="same")[4:-4]

    cuts = [Manifold.cylinder(30, WASHER_R, WASHER_R, 72).translate((sx, sy, top - WASHER_T)),
            Manifold.cylinder(10, SMOKE_HOLE_R, SMOKE_HOLE_R, 32).translate((sx, sy, top - WASHER_T - 8))]
    th0 = pts[0, 3]
    entry = groove[0] - np.array([math.cos(th0), math.sin(th0), 0]) * 4.0
    mid = np.array([sx, sy, top - WASHER_T - 11.0])
    tube = [mid + np.array([0, 0, 6.0]), mid] + [mid + (entry - mid) * i / 10 for i in range(1, 11)]
    cuts.append(capsule_chain([tuple(p) for p in tube], [SMOKE_TUBE_R] * len(tube), 20))
    gp = [tuple(entry)] + [tuple(p) for p in groove[::2]]
    cuts.append(capsule_chain(gp, [GROOVE_R] * len(gp), 20))
    end, th = groove[-1], pts[-1, 3]
    bc = (end[0] + 7 * math.cos(th), end[1] + 7 * math.sin(th), 10.5)
    cuts.append(Manifold.sphere(1.0, 48).scale((14, 14, 5.5)).translate(bc))
    # светлое только дно русла: облицовка смещена вглубь, края остаются «каменными»
    nrm = lambda p, th: (p[0] - 1.8 * math.cos(th), p[1] - 1.8 * math.sin(th), p[2])
    ths = list(np.interp(np.arange(len(groove))[::2], np.arange(len(pts)), pts[:, 3]))
    lp = [nrm(entry, th0)] + [nrm(p, t) for p, t in zip(groove[::2], ths)]
    lining = union([capsule_chain(lp, [GROOVE_R + 0.5] * len(lp), 20),
                    Manifold.sphere(1.0, 48).scale((14.9, 14.9, 6.4)).translate(bc)])
    # «запретная зона» для полости: русло, канал и чаша + 5 мм стенки
    keepout = union([capsule_chain(gp, [GROOVE_R + 1.6 + 5.0] * len(gp), 16),
                     capsule_chain([tuple(p) for p in tube], [SMOKE_TUBE_R + 5.0] * len(tube), 16),
                     Manifold.sphere(1.0, 40).scale((20.6, 20.6, 13.6)).translate(bc)])
    return union(cuts), lining, groove, keepout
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
        fz = STEP
        parts.append(capsule_chain([(10.5, s * 4.0, 21), (fx - 1.5, s * 4.0, fz + 7.5), (fx, s * 4.0, fz + 2.4)], [4.0, 2.7, 2.4]))
        parts.append(Manifold.hull(Manifold.compose([sphere((fx, s * 4.0, fz + 2.4), 2.4, 16),
                                                     Manifold.cylinder(1.0, 2.8, 2.6, 20).translate((fx + 0.5, s * 4.0, fz))])))
    return union(parts), STEP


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



# ---------------------------------------------------------------- дно-воронка и трубка
def build_funnel():
    """Перфорированная воронка 45° — фальш-дно: земля сверху, вода стекает в резервуар.
    Наклон 45° печатается без поддержек."""
    cone = lambda z0: Manifold.cylinder(160, 0.0, 160.0, 96).translate((0, 0, z0))
    shell = cone(FUNNEL_APEX) - cone(FUNNEL_APEX + FUNNEL_T)
    holes = []
    for rr, n in ((0, 1), (9, 6), (18, 10), (27, 14), (35, 18)):
        for i in range(n):
            a = 2 * math.pi * i / n + rr * 0.1
            z = FUNNEL_APEX + rr
            holes.append(Manifold.cylinder(14, 2.4, 2.4, 20).translate((rr * math.cos(a), rr * math.sin(a), z - 5)))
    return shell - union(holes)


def build_pipe():
    px, py = PIPE_XY
    h = RIM_Z - 5 - FLOOR
    wall = Manifold.cylinder(h, PIPE_R, PIPE_R, 40).translate((px, py, FLOOR))
    bore = Manifold.cylinder(h + 2, PIPE_R - PIPE_WALL, PIPE_R - PIPE_WALL, 32).translate((px, py, FLOOR))
    # прорези внизу — вода из резервуара входит в трубку
    notch = union([Manifold.cube((14, 3.2, 7)).translate((-7, -1.6, 0)).rotate((0, 0, a)).translate((px, py, FLOOR))
                   for a in (0, 90)])
    return wall, bore + notch


def wall_report(grid, inner_vol_fn):
    """Минимальная толщина стенки между полостью и наружной поверхностью (по вокселям)."""
    from scipy.ndimage import distance_transform_edt
    xs, ys, zs, vol = grid
    dist_out = distance_transform_edt(vol < 0) * VOX
    X2, Y2 = np.meshgrid(xs, ys, indexing="ij")
    best = (1e9, None)
    for k, z in enumerate(zs):
        if z < FLOOR + 3 or z > RIM_Z - 10:
            continue
        g = inner_vol_fn(X2, Y2, np.full_like(X2, z))
        band = np.abs(g) < VOX * 0.6
        if band.any():
            d = dist_out[:, :, k][band]
            i = np.argmin(d)
            if d[i] < best[0]:
                bi = np.argwhere(band)[i]
                best = (float(d[i]), (round(float(xs[bi[0]]), 1), round(float(ys[bi[1]]), 1), round(float(z), 1)))
    return best


# ---------------------------------------------------------------- сборка
def main():
    print("1/5 ваза-скала и полость", flush=True)
    rock, inner, grid = build_body()
    wmin, wpos = wall_report(grid, interior_field)
    print(f"  мин. стенка вазы: {wmin:.1f} мм в точке {wpos}")

    print("2/5 козёл и уступ", flush=True)
    goat, _ = build_goat()
    goat = goat.rotate((0, 0, 180))       # морда влево — идёт вверх к курильнице
    GX, GZ, step = GOAT_X, GOAT_Z, GOAT_STEP
    gy = column_front_y(grid, GX, GZ + 22) + 1.5
    goat = goat.translate((GX, gy, GZ - 0.6))   # копыта утоплены в уступ на 0,6 мм

    print("3/5 горшок, курильница, русло дыма", flush=True)
    smoke_cut, lining, groove, keepout = build_smoke(grid)
    inner = inner - keepout
    g_sm = inner.min_gap(smoke_cut, 30.0)
    g_goat = inner.min_gap(goat, 30.0)
    print(f"  стенка полость↔дымовой тракт: {g_sm:.1f} мм, полость↔козёл: {g_goat:.1f} мм")
    funnel = build_funnel() ^ rock
    pipe_wall, pipe_cut = build_pipe()
    body = rock - inner - smoke_cut
    body = body + funnel + pipe_wall - pipe_cut
    keep = lambda m: union([p for p in m.decompose() if p.volume() > 5.0])
    single = keep(body + goat)
    body = body - goat

    print("4/5 цветовые зоны", flush=True)
    # бежевая полоса — только на лицевой стороне (клин ±STRIPE_ANG от фронта)
    H2 = heightfield_below(S1)
    H3 = heightfield_below(lambda x, y: S1(x, y) + BAND)
    a = math.radians(STRIPE_ANG)
    wedge = Manifold.hull_points([(0, 0, -20), (0, 0, 300)] +
                                 [(300 * math.sin(s * a), -300 * math.cos(s * a), z) for s in (-1, 1) for z in (-20, 300)] +
                                 [(0, -300, -20), (0, -300, 300)])
    vein = keep(body ^ lining)                    # светлое дно русла дыма
    rest = body - lining
    band = (H3 - H2) ^ wedge
    stripe = keep(rest ^ band)
    terracotta = keep(rest - band)

    print("5/5 экспорт", flush=True)
    parts = [("Корпус — терракота", terracotta, 1), ("Полоса — бежевый", stripe, 2),
             ("Русло дыма — бежевый", vein, 2), ("Козёл — бежевый", goat, 2)]
    report = {}
    for pname, m, _ in parts:
        bb = m.bounding_box()
        report[pname] = dict(tris=m.num_tri(), volume_cm3=round(m.volume() / 1000, 1),
                             stl_pinch_edges=pinch_edges(m), bbox=[round(c, 1) for c in bb])
    bb = single.bounding_box()
    report["Одноцветный корпус"] = dict(shells=len(single.decompose()), stl_pinch_edges=pinch_edges(single),
                                        volume_cm3=round(single.volume() / 1000))
    report["Габариты, мм"] = [round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1), round(bb[5] - bb[2], 1)]
    # объёмы: всё, что в полости выше воронки, — земля; ниже — резервуар
    above = Manifold.cylinder(300, 0.0, 300.0, 96).translate((0, 0, FUNNEL_APEX + FUNNEL_T))
    cavity_free = inner - funnel - pipe_wall
    soil = (cavity_free ^ above) ^ Manifold.cube((400, 400, RIM_Z - 10)).translate((-200, -200, 0))
    reservoir = cavity_free - above - Manifold.cylinder(300, 0.0, 300.0, 96).translate((0, 0, FUNNEL_APEX))
    report["Объём земли, мл (до 1 см под краем)"] = round(soil.volume() / 1000)
    report["Резервуар под воронкой, мл"] = round(reservoir.volume() / 1000)
    report["Мин. стенка вазы, мм"] = round(wmin, 1)
    report["Стенка полость↔дымовой тракт, мм"] = round(g_sm, 1)
    report["Горловина, внутр. Ø мм"] = NECK_IN * 2
    report["smoke_path"] = [[PK_C1[0], PK_C1[1], H_TOP + 6], [PK_C1[0], PK_C1[1], H_TOP - WASHER_T - 11]] + groove[::5].round(1).tolist()
    print(json.dumps({k: v for k, v in report.items() if k != "smoke_path"}, ensure_ascii=False, indent=1))
    with open(os.path.join(OUT, "report.json"), "w") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)

    for f in ("goat_planter_liner.3mf", "liner.stl", "_preview_liner_in_place.stl",
              "goat_planter_multicolor.3mf", "body_single_color.stl",
              "goat_vase_multicolor.3mf", "body_red.stl", "line_ochre.stl"):   # файлы прошлых версий
        if os.path.exists(os.path.join(OUT, f)):
            os.remove(os.path.join(OUT, f))
    write_3mf(os.path.join(OUT, "goat_vase_2color.3mf"), parts, "Ваза Козёл на скале")
    for (pname, m, _), fn in zip(parts, ["body_terracotta", "stripe_beige", "smoke_channel_beige", "goat_beige"]):
        write_stl(os.path.join(OUT, f"{fn}.stl"), m)
    write_stl(os.path.join(OUT, "goat_vase_single_color.stl"), single)
    print("готово:", OUT)


if __name__ == "__main__":
    main()
