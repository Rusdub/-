"""
Ваза-кашпо «Козёл на скале» с курильницей обратного дыма — генератор модели для 3D-печати.
Версия в 1 цвет: ваза печатается одним пластиком, выразительный скальный рельеф спереди
(пласт-полоса — врезанный рельефом, с тонкими слоями), бока и спина — гладкий конус.
Козёл — отдельная деталь любого цвета: ставится на уступы на шпильки из филамента 1,75 мм.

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
VOX = float(os.environ.get("VOX", 0.6))    # шаг воксельной сетки, мм
# Масштаб формы. Все размеры формы ниже заданы для K = 1 и умножаются на K;
# функциональные детали (шайба, канал дыма, стенки, шпильки…) заданы в мм и не масштабируются.
K = float(os.environ.get("SCALE", 0.7))
SEED = 11

# Силуэт снят с референса (вид спереди, H = 232 мм):
#   левый край — прямая от основания к вершине пика, правый — от основания к горловине.
H_TOP = 238.0              # вершина пика (площадка курильницы)
RIM_Z = 206.0              # край горловины
BASE_X = (-70.5, 70.0)     # основание по X
BASE_Y = (-60.0, 60.0)     # основание по Y
RIM_EDGE_X = 44.0          # правый край на уровне горловины
NECK = (12.0, -6.0)        # ось горловины
NECK_IN = 25.0             # внутренний радиус горловины (×K: Ø35 мм)
NECK_R = 32.0              # наружный радиус губы горловины
# пик (сзади-слева): центр сечения и вершина
PK_Z0 = 60.0
PK_C0 = (-25.0, 15.0)
PK_C1 = (-13.0, 31.0)
PK_TOP_R = 15.0
CROWN_H = 7.0              # каменные зубцы вокруг гнезда курильницы
SHIELD_H = 13.0            # щиток со стороны горловины: прикрывает цветы от тлеющего конуса

# каскад дыма: полочки-ванночки вдоль русла (высоты) и «озеро» у основания
CASCADE_Z = (178.0, 128.0, 80.0)
SHELF_OUT = 5.5            # мм: вынос полочки из стены
POOL_DEPTH = 3.0           # глубина ванночки (дым копится и переливается через кромку)
LAKE_OUT, LAKE_H = 14.0, 11.0   # мм

# внутренняя полость (горшок)
WALL = 16.5                # стенка спереди под рельефом (×K)
WALL_BACK = 5.6 / K        # стенка сзади и по бокам ≈ 5 мм после сглаживания (рельефа нет)
# рельеф только спереди: полный до FRONT_ANG[0] от фронта, к FRONT_ANG[1] плавно сходит на нет
FRONT_ANG = (62.0, 112.0)
STRIPE_ANG = 78.0          # полоса заканчивается на боках
FLOOR = 6.0                # толщина дна
FUNNEL_APEX = 14.0         # вершина воронки-дна (низ резервуара — FLOOR)
FUNNEL_T = 2.8             # толщина воронки по вертикали, мм (2 мм по нормали)
PIPE_R, PIPE_WALL = 4.2, 1.5   # мм: внутри Ø5,4 — под шпажку
PIPE_XY = (12.0, 11.0)     # трубка уровня воды — у задней стенки горловины

# курильница
WASHER_R = 7.8             # мм: гнездо под шайбу М5 DIN 9021 (Ø15 × 1,2 мм)
WASHER_T = 1.4
SMOKE_HOLE_R = 2.2
SMOKE_TUBE_R = 3.0         # скрытый канал Ø6
GROOVE_R = 4.5             # открытое русло ~9 мм

# козёл и уступы под ним
GOAT_X, GOAT_Z, GOAT_STEP = 4.0, 132.0, 9.0

# цветовые пласты: граница поднимается вправо (как на фото, наклон ≈ 2:1)
def S1(x, y):
    return 98.0 + 1.97 * x + 5.0 * np.sin(x / 17.0 + 0.4) + 0.5 * y + 3.0 * np.sin(y / 15.0)
BAND = 26.0                # пласт-полоса (толщина по вертикали)
BAND_INSET = 3.0           # полоса врезана в скалу на 3 мм
STRATA_STEP = 3.2          # тонкие слои внутри пласта

# козёл — отдельная деталь
LEDGE_OUT = 18.0           # насколько уступы выступают из скалы
GOAT_CLEAR = 0.8           # зазор между козлом и скалой (кроме копыт)
DOWEL_R = 0.65             # мм: отверстия Ø1,3 под шпильку из скрепки Ø1 мм
DOWEL_GOAT = 3.5           # глубина в копыте
DOWEL_LEDGE = 5.0          # глубина в уступе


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
    return (1.0 - np.abs(n) * 1.8).clip(0, 1) ** 1.0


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
    d = 9.5 * ridged(pu, pw, pr, 130.0, 34.0, 0.0)
    d += 4.6 * ridged(pu, pw, pr, 60.0, 15.0, 23.1)
    d += 1.2 * ridged(pu, pw, pr, 28.0, 7.0, 47.3)
    return d


def displacement(X, Y, Z):
    # угол вокруг оси вазы со «швом» сзади; шов сглаживаем смешиванием двух развёрток
    th = np.arctan2(-X, -Y)                     # 0 = фронт, ±π = зад
    th2 = np.where(th < 0, th + 2 * np.pi, th)
    w = smoothstep(np.pi * 0.35, np.pi * 0.65, np.abs(th))
    d = surface_detail(X, Y, Z, th) * (1 - w) + surface_detail(X, Y, Z, th2) * w
    d += 2.5 * perlin(X / 70 + 3.3, Y / 70 + 1.1, Z / 70)   # мягкая неровность силуэта
    return d - 6.5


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
        yf = front_y((x0 + x1) / 2, zt) - LEDGE_OUT
        yfw = yf + 2.5 * np.sin(X / 4.0 + zt)          # неровный передний край
        # низ: толщина 6 мм у края и растёт к стене под 45° — печатается без поддержек
        fs = np.maximum.reduce([x0 - X, X - x1, Z - zt, yfw - Y, (zt - 6.0 - (Y - yf)) - Z,
                                Y - (yf + LEDGE_OUT + 6.0)])          # уходит в стену лишь на 6 мм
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
    # со стороны горловины зубцы сливаются в щиток — прикрывают цветы от конуса
    a_neck = math.atan2(NECK[1] - PK_C1[1], NECK[0] - PK_C1[0])
    da = np.degrees(np.abs((ang - a_neck + np.pi) % (2 * np.pi) - np.pi))
    teeth = np.maximum(teeth, SHIELD_H * (1 - smoothstep(45, 75, da)))
    wr = WASHER_R / K
    top_local = H_TOP + teeth * smoothstep(wr + 1.2, wr + 3.0, dp)
    f_pk = np.maximum(peak(X, Y, Z, L), Z - top_local)
    f_rock = smin(f_fr, f_pk, 12.0)
    f_led = ledges_field(X, Y, Z)
    f_rock = smin(f_rock, f_led, 7.0)
    dn = np.hypot(X - nx, Y - ny)
    calm_rim = smoothstep(RIM_Z - 16, RIM_Z - 4, Z) * (1 - smoothstep(NECK_R - 1, NECK_R + 5, dn))
    calm_top = smoothstep(H_TOP - 6, H_TOP - 1, Z) * (1 - smoothstep(wr + 1, wr + 3, dp))
    # верх уступов строго плоский (на нём стоят копыта), бока уступов — с рельефом
    calm_led = (1 - smoothstep(0.0, 4.0, f_led)) * smoothstep(-4.0, -0.5, Z - np.where(X < GOAT_X - 4, GOAT_Z + GOAT_STEP, GOAT_Z))
    wf = front_weight(X, Y, Z)
    disp = displacement(X, Y, Z) * wf * (1 - 0.92 * np.maximum(calm_rim, calm_top)) * (1 - calm_led)
    # ниша за козлом: рельеф мягче и на 2,5 мм глубже — козёл стоит близко к скале и читается на фоне
    wg = (1 - smoothstep(26, 36, np.abs(X - GOAT_X))) * smoothstep(GOAT_Z - 10, GOAT_Z - 2, Z) \
        * (1 - smoothstep(GOAT_Z + 50, GOAT_Z + 62, Z)) * (1 - smoothstep(30, 55, np.degrees(np.abs(np.arctan2(X, -Y)))))
    wg = wg * smoothstep(1.0, 6.0, f_led)          # уступы нишей не трогаем
    disp = disp * (1 - 0.85 * wg) - 2.5 * wg
    # пласт-полоса: врезан в скалу, внутри — тонкие слои; верхний край скошен (без нависания)
    bt = Z - S1(X, Y)
    band = smoothstep(-1.0, 1.0, bt) * (1 - smoothstep(BAND - 3.5, BAND + 0.5, bt))
    a_s = np.degrees(np.abs(np.arctan2(X, -Y)))
    ws = 1 - smoothstep(STRIPE_ANG - 15, STRIPE_ANG, a_s)
    strata = 0.8 * np.abs(np.sin(np.pi * bt / STRATA_STEP))
    disp = disp - (BAND_INSET - strata) * band * ws * (1 - calm_led)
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


def field_mm(X, Y, Z):
    return field(X / K, Y / K, Z / K) * K


def interior_mm(X, Y, Z):
    return interior_field(X / K, Y / K, Z / K) * K


def build_body():
    xs = np.arange(-84.137 * K, 84 * K + 1e-9, VOX)
    ys = np.arange(-74.071 * K, 74 * K + 1e-9, VOX)
    zs = np.arange(-2.213, (H_TOP + max(CROWN_H, SHIELD_H)) * K + 4 + 1e-9, VOX)
    X2, Y2 = np.meshgrid(xs, ys, indexing="ij")
    X2 = X2.astype(np.float32); Y2 = Y2.astype(np.float32)
    vol = np.empty((len(xs), len(ys), len(zs)), np.float32)
    ivol = np.empty_like(vol)
    for k, z in enumerate(zs):
        Zk = np.full_like(X2, z)
        vol[:, :, k] = field_mm(X2, Y2, Zk)
        ivol[:, :, k] = interior_mm(X2, Y2, Zk)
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
    sx, sy, top = PK_C1[0] * K, PK_C1[1] * K, H_TOP * K
    # (z, угол от оси, ось: 'pk' — пик, 'fr' — тело). Угол −150° = слева-спереди.
    plan = [(204, -150, "pk"), (190, -152, "pk"), (168, -152, "fr"), (140, -150, "fr"),
            (110, -146, "fr"), (80, -140, "fr"), (52, -132, "fr"), (28, -124, "fr"), (12, -118, "fr")]
    zs_p = np.array([p[0] for p in plan], float)
    th_p = np.radians([p[1] for p in plan])
    pts = []
    for zd in np.arange(plan[0][0], plan[-1][0] - 1e-6, -1.5 / K):   # zd — высота в единицах формы
        z = zd * K
        th = float(np.interp(-zd, -zs_p, th_p))
        t = np.clip((zd - PK_Z0) / (H_TOP - PK_Z0), 0, 1)
        pkx, pky = PK_C0[0] + (PK_C1[0] - PK_C0[0]) * t, PK_C0[1] + (PK_C1[1] - PK_C0[1]) * t
        _, L = frustum(np.float32(0), np.float32(0), np.float32(zd))
        R = BASE_X[1] + (RIM_EDGE_X - BASE_X[1]) * zd / RIM_Z
        F = BASE_Y[0] + (NECK[1] - NECK_R - BASE_Y[0]) * zd / RIM_Z
        Bk = BASE_Y[1] + (PK_C1[1] + PK_TOP_R * 1.1 - BASE_Y[1]) * zd / H_TOP
        frx, fry = (L + R) / 2, (F + Bk) / 2
        w = float(smoothstep(168, 192, zd))
        cx, cy = ((1 - w) * frx + w * pkx) * K, ((1 - w) * fry + w * pky) * K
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
    mid = np.array([sx, sy, top - WASHER_T - 9.0])
    tube = [mid + np.array([0, 0, 6.0]), mid] + [mid + (entry - mid) * i / 10 for i in range(1, 11)]
    cuts.append(capsule_chain([tuple(p) for p in tube], [SMOKE_TUBE_R] * len(tube), 20))
    gp = [tuple(entry)] + [tuple(p) for p in groove[::2]]
    cuts.append(capsule_chain(gp, [GROOVE_R] * len(gp), 20))
    adds, pools = [], []

    def frame(z):
        i = int(np.argmin(np.abs(pts[:, 2] - z)))
        cx, cy, zz, th, r = pts[i]
        n = np.array([math.cos(th), math.sin(th), 0.0])
        t = np.array([-math.sin(th), math.cos(th), 0.0])
        return np.array([cx + r * n[0], cy + r * n[1], zz]), n, t, th

    # каскад: полочка с острой кромкой и ванночкой. Дым копится и переливается «водопадом».
    # Низ полочки уходит в стену под 45° — печатается без поддержек.
    jr = np.random.default_rng(21)
    for k, zc in enumerate(CASCADE_Z):
        zc = zc * K
        S, n, t, th = frame(zc)
        P = lambda a, b, dz: tuple(S + n * a + t * b + np.array([0, 0, dz]))
        w = (10.0 + 2.0 * k) * K                 # ниже — шире
        j = lambda v: v + jr.uniform(-1.6, 1.6)
        # «каменная» плита: неровная кромка (верх плоский — там ванночка)
        top = [P(-4, -w - 1, 0), P(-4, w + 1, 0)] + \
              [P(j(SHELF_OUT) * (0.75 + 0.25 * math.cos(u)), w * math.sin(u), 0) for u in np.linspace(-1.35, 1.35, 7)]
        low = [P(SHELF_OUT * 0.9 * (0.75 + 0.25 * math.cos(u)), (w - 1) * math.sin(u), -j(3.0)) for u in np.linspace(-1.2, 1.2, 5)]
        root = [P(-3, -w + 1, -3 - SHELF_OUT - 3), P(-3, w - 1, -3 - SHELF_OUT - 3)]
        adds.append(Manifold.hull_points(top + low + root))
        pools.append(Manifold.sphere(1.0, 40).scale((SHELF_OUT * 0.72, w * 0.8, POOL_DEPTH)).rotate((0, 0, math.degrees(th)))
                     .translate(tuple(S + n * 0.5)))
    # «озеро» у основания: широкая чаша с бортиком, стоит на столе
    S, n, t, th = frame(groove[-1][2])
    S[2] = 0.0
    # неровный каменный бортик, стенка чуть наклонена внутрь
    base, topr = [], []
    for k in range(19):
        a = -math.pi / 2 + math.pi * k / 18
        rr = 1.0 + 0.08 * math.sin(3 * a + 1.3) + 0.05 * math.sin(7 * a)
        base.append(S + n * (LAKE_OUT * rr * math.cos(a) + 1.0) + t * (LAKE_OUT * 0.95 * rr * math.sin(a)))
        topr.append(S + n * (LAKE_OUT * rr * math.cos(a) - 0.8) + t * (LAKE_OUT * 0.85 * rr * math.sin(a)) + np.array([0, 0, LAKE_H]))
    lw0, lw1 = LAKE_OUT * 0.95, LAKE_OUT * 0.85
    base += [S - n * 5 + t * lw0, S - n * 5 - t * lw0]
    topr += [S - n * 5 + t * lw1 + np.array([0, 0, LAKE_H]), S - n * 5 - t * lw1 + np.array([0, 0, LAKE_H])]
    adds.append(Manifold.hull_points([tuple(p) for p in base + topr]))
    lake_c = S + n * (LAKE_OUT * 0.22)
    pools.append(Manifold.sphere(1.0, 56).scale((LAKE_OUT * 0.66, LAKE_OUT * 0.75, LAKE_H * 0.45)).rotate((0, 0, math.degrees(th)))
                 .translate((lake_c[0], lake_c[1], LAKE_H)))
    cuts += pools
    lining = capsule_chain(gp, [GROOVE_R + 0.5] * len(gp), 20)
    # «запретная зона» для полости: русло, канал, ванночки и озеро + 5 мм стенки
    keepout = union([capsule_chain(gp, [GROOVE_R + 1.6 + 5.0] * len(gp), 16),
                     capsule_chain([tuple(p) for p in tube], [SMOKE_TUBE_R + 5.0] * len(tube), 16)] +
                    [Manifold.sphere(1.0, 32).scale((SHELF_OUT * 0.72 + 5, 13.0 * K + 5, POOL_DEPTH + 5)).rotate((0, 0, math.degrees(frame(z * K)[3])))
                     .translate(tuple(frame(z * K)[0] + frame(z * K)[1] * 0.5)) for z in CASCADE_Z] +
                    [Manifold.sphere(1.0, 40).scale((LAKE_OUT * 0.66 + 5, LAKE_OUT * 0.75 + 5, LAKE_H * 0.45 + 5)).rotate((0, 0, math.degrees(th)))
                     .translate((lake_c[0], lake_c[1], LAKE_H))])
    return union(cuts), union(adds), groove, keepout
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
            rs.append(2.4 - 0.75 * t)          # рога не тоньше Ø2,3 мм в масштабе 0,7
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
    apex = FUNNEL_APEX * K
    cone = lambda z0: Manifold.cylinder(160, 0.0, 160.0, 96).translate((0, 0, z0))
    shell = cone(apex) - cone(apex + FUNNEL_T)
    holes = []
    for rr, n in ((0, 1), (7, 6), (14, 10), (21, 13), (27, 16)):
        for i in range(n):
            a = 2 * math.pi * i / n + rr * 0.1
            z = apex + rr
            holes.append(Manifold.cylinder(12, 2.0, 2.0, 20).translate((rr * math.cos(a), rr * math.sin(a), z - 4)))
    return shell - union(holes)


def build_pipe():
    px, py = PIPE_XY[0] * K, PIPE_XY[1] * K
    fl = FLOOR * K
    h = RIM_Z * K - 4 - fl
    wall = Manifold.cylinder(h, PIPE_R, PIPE_R, 40).translate((px, py, fl))
    bore = Manifold.cylinder(h + 2, PIPE_R - PIPE_WALL, PIPE_R - PIPE_WALL, 32).translate((px, py, fl))
    # прорези внизу — вода из резервуара входит в трубку
    notch = union([Manifold.cube((12, 2.8, 6)).translate((-6, -1.4, 0)).rotate((0, 0, a)).translate((px, py, fl))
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
        if z < FLOOR * K + 3 or z > RIM_Z * K - 8:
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


# ---------------------------------------------------------------- козёл отдельно
HOOVES_LOCAL = [(-11.0, -4.0, 0.0), (-11.0, 4.0, 0.0), (14.0, -4.0, 9.0), (17.5, 4.0, 9.0)]


def place_goat(rock, grid):
    """Ставит козла на уступы (морда влево, к курильнице) так, чтобы он нигде,
    кроме копыт, не касался скалы. Возвращает (козёл с отверстиями, копыта в мире)."""
    goat, _ = build_goat()
    goat = goat.rotate((0, 0, 180)).scale((K, K, K))
    hooves = [(-x * K, -y * K, z * K) for x, y, z in HOOVES_LOCAL]
    gx, gz0 = GOAT_X * K, GOAT_Z * K
    # для проверки зазора убираем копыта (они стоят на уступе)
    hoof_zone = union([Manifold.cylinder(3.0, 3.2, 3.2, 24).translate((x, y, z - 0.5)) for x, y, z in hooves])
    body_only = goat - hoof_zone
    gz = gz0 - 0.3                       # верх уступа после сглаживания сетки чуть ниже расчётного
    gy = column_front_y(grid, gx, gz0 + 22 * K) + 1.0
    for _ in range(120):
        if rock.min_gap(body_only.translate((gx, gy, gz)), 5.0) >= GOAT_CLEAR:
            break
        gy -= 0.3
    world = [(x + gx, y + gy, z + gz) for x, y, z in hooves]
    # каждое копыто должно стоять на уступе
    for (x, y, z) in world:
        probe = Manifold.cube((1.6, 1.6, 1)).translate((x - 0.8, y - 0.8, z - 2.0))
        if (rock ^ probe).volume() < 2.3:
            raise RuntimeError(f"копыто {x:.1f},{y:.1f},{z:.1f} не на уступе — увеличьте LEDGE_OUT")
    holes = union([Manifold.cylinder(DOWEL_GOAT, DOWEL_R, DOWEL_R, 20).translate((x, y, z - 0.01)) for x, y, z in hooves])
    goat = goat - holes
    return goat.translate((gx, gy, gz)), world, gy


def write_3mf_objects(path, objects, title):
    """Несколько отдельных объектов на одном столе: [(имя, Manifold, филамент, (x, y))]."""
    objs, items, cfg = [], [], []
    for i, (name, m, ext, (tx, ty)) in enumerate(objects, start=1):
        v, f = mesh_arrays(m)
        vs = "".join(f'<vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a, b, c in v)
        ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in f)
        objs.append(f'<object id="{i}" name="{name}" type="model"><mesh><vertices>{vs}</vertices>'
                    f'<triangles>{ts}</triangles></mesh></object>')
        items.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {tx:.3f} {ty:.3f} 0"/>')
        cfg.append(f'  <object id="{i}">\n    <metadata key="name" value="{name}"/>\n'
                   f'    <metadata key="extruder" value="{ext}"/>\n  </object>')
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n'
             '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
             f'<metadata name="Title">{title}</metadata>\n<resources>\n' + "\n".join(objs) +
             '\n</resources>\n<build>' + "".join(items) + '</build>\n</model>\n')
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
        z.writestr("Metadata/model_settings.config",
                   '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + "\n".join(cfg) + '\n</config>\n')


# ---------------------------------------------------------------- сборка
def main():
    print("1/4 ваза-скала и полость", flush=True)
    rock, inner, grid = build_body()
    wmin, wpos = wall_report(grid, interior_mm)
    print(f"  мин. стенка вазы: {wmin:.1f} мм в точке {wpos}")

    print("2/4 козёл (отдельная деталь)", flush=True)
    goat, hooves, gy = place_goat(rock, grid)
    print(f"  козёл стоит на уступах, зазор до скалы ≥ {GOAT_CLEAR} мм")

    print("3/4 горшок, курильница, русло дыма", flush=True)
    smoke_cut, cascade, groove, keepout = build_smoke(grid)
    inner = inner - keepout
    g_sm = inner.min_gap(smoke_cut, 30.0)
    print(f"  стенка полость↔дымовой тракт: {g_sm:.1f} мм")
    funnel = build_funnel() ^ rock
    pipe_wall, pipe_cut = build_pipe()
    dowels = union([Manifold.cylinder(DOWEL_LEDGE + 0.01, DOWEL_R, DOWEL_R, 20).translate((x, y, z - DOWEL_LEDGE)) for x, y, z in hooves])
    g_cas = goat.min_gap(cascade, 10.0)
    print(f"  зазор козёл↔каскад: {g_cas:.1f} мм")
    body = rock + cascade - inner - smoke_cut - dowels
    body = body + funnel + pipe_wall - pipe_cut
    keep = lambda m: union([p for p in m.decompose() if p.volume() > 5.0])
    vase = keep(body)
    g_dw = inner.min_gap(dowels, 20.0)
    print(f"  стенка под отверстиями шпилек: {g_dw:.1f} мм")

    print("4/4 экспорт", flush=True)
    goat_print = goat.translate((0, 0, -goat.bounding_box()[2]))
    gb = goat_print.bounding_box()
    goat_print = goat_print.translate((-(gb[0] + gb[3]) / 2, -(gb[1] + gb[4]) / 2, 0))
    report = {}
    bb = vase.bounding_box()
    report["Ваза"] = dict(tris=vase.num_tri(), volume_cm3=round(vase.volume() / 1000), shells=len(vase.decompose()),
                          stl_pinch_edges=pinch_edges(vase))
    report["Козёл"] = dict(tris=goat_print.num_tri(), volume_cm3=round(goat_print.volume() / 1000, 1),
                           shells=len(goat_print.decompose()), stl_pinch_edges=pinch_edges(goat_print),
                           size_mm=[round(gb[3] - gb[0], 1), round(gb[4] - gb[1], 1), round(gb[5] - gb[2], 1)])
    report["Габариты вазы, мм"] = [round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1), round(bb[5] - bb[2], 1)]
    above = Manifold.cylinder(300, 0.0, 300.0, 96).translate((0, 0, FUNNEL_APEX * K + FUNNEL_T))
    cavity_free = inner - funnel - pipe_wall
    soil = (cavity_free ^ above) ^ Manifold.cube((400, 400, RIM_Z * K - 8)).translate((-200, -200, 0))
    reservoir = cavity_free - above - Manifold.cylinder(300, 0.0, 300.0, 96).translate((0, 0, FUNNEL_APEX * K))
    report["Объём земли, мл (до 1 см под краем)"] = round(soil.volume() / 1000)
    report["Резервуар под воронкой, мл"] = round(reservoir.volume() / 1000)
    report["Мин. стенка вазы, мм"] = round(wmin, 1)
    report["Стенка полость↔дымовой тракт, мм"] = round(g_sm, 1)
    report["Горловина, внутр. Ø мм"] = round(NECK_IN * 2 * K, 1)
    seat_to_opening = (math.hypot(PK_C1[0] - NECK[0], PK_C1[1] - NECK[1]) - NECK_IN) * K
    report["От центра гнезда до края горловины, мм"] = round(seat_to_opening, 1)
    report["Гнездо выше края горловины, мм"] = round((H_TOP - RIM_Z) * K, 1)
    report["Высота щитка над гнездом, мм"] = round(SHIELD_H * K, 1)
    report["Масштаб формы"] = K
    report["smoke_path"] = [[PK_C1[0] * K, PK_C1[1] * K, H_TOP * K + 5], [PK_C1[0] * K, PK_C1[1] * K, H_TOP * K - WASHER_T - 9]] + groove[::5].round(1).tolist()
    print(json.dumps({k: v for k, v in report.items() if k != "smoke_path"}, ensure_ascii=False, indent=1))
    with open(os.path.join(OUT, "report.json"), "w") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)

    for f in ("goat_planter_liner.3mf", "liner.stl", "_preview_liner_in_place.stl",
              "goat_planter_multicolor.3mf", "body_single_color.stl", "goat_vase_multicolor.3mf",
              "body_red.stl", "line_ochre.stl", "goat_vase_2color.3mf", "goat_vase_single_color.stl",
              "body_terracotta.stl", "stripe_beige.stl", "smoke_channel_beige.stl", "goat_beige.stl"):
        if os.path.exists(os.path.join(OUT, f)):
            os.remove(os.path.join(OUT, f))
    # раскладка помещается и на стол 180×180 (A1 mini): ваза слева, козёл справа
    write_3mf_objects(os.path.join(OUT, "goat_vase_plate.3mf"),
                      [("Ваза", vase, 1, (64.0, 90.0)), ("Козёл", goat_print, 2, (150.0, 90.0))],
                      "Ваза Козёл на скале")
    write_stl(os.path.join(OUT, "vase.stl"), vase)
    write_stl(os.path.join(OUT, "goat.stl"), goat_print)
    write_stl(os.path.join(OUT, "_preview_goat_in_place.stl"), goat)
    print("готово:", OUT)


if __name__ == "__main__":
    main()
