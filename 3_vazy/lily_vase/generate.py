"""
Ваза «Лилия» для Flashforge Creator 5 Pro — по референсу (амфора, тюльпанный край,
широкие золотые ленты, ажурная вязь на золотом фоне, медальон с кистью).

Синий PETG — корпус, зелёный PLA — «золото». Ваза сама — горшок для живых растений.

Экономичная версия для продажи — всё на одном столе:
  * vase_blue_PETG.stl + vase_green_PLA.stl — ОДНА ваза из двух частей, печать за один заход
    на Creator 5 Pro. Синяя стенка сплошная (2,6 мм) — держит землю и воду, вкладыш не нужен.
    Зелёный только там, где его видно: ленты, валик по краю лепестков и тонкое дно ниш ажура
    (ажур — неглубокие ниши, не насквозь).
  * amulet.stl — медальон с кистью, на том же столе.
Дренаж — слой керамзита 2–3 см на дне, как в любом кашпо без отверстий.

Единицы — мм. Z вверх, фронт смотрит в −Y.
"""
import json
import math
import os

import numpy as np
from manifold3d import CrossSection, Manifold, Mesh, OpType
from scipy.interpolate import PchipInterpolator

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)
SEG = 256

# ---------------------------------------------------------------- силуэт (z, наружный радиус)
PROFILE = [(0, 47.0), (4.5, 47.0), (5.5, 45.5), (6.5, 40.5), (15, 42.0), (45, 56.0), (75, 61.0),
           (105, 57.0), (135, 47.5), (160, 39.0), (175, 40.0), (190, 45.5), (203, 52.0), (214, 58.5), (224, 63.0)]
# горловина внутри ≈ Ø74 мм — проходит ком земли с корнями
R = PchipInterpolator([p[0] for p in PROFILE], [p[1] for p in PROFILE])
dR = R.derivative()
WALL = 2.0                             # сплошная синяя стенка — ваза сама держит землю и воду
WALL_POCKET = 2.6                      # в поясе ниш стенка толще, чтобы за нишей осталось 1,2 мм
POCKET_Z = (26.0, 124.0)
FLOOR = 2.0
NOTCH_Z, LOBE_H = 186.0, 25.0          # вырезы между лепестками и высота лепестков
BEAD_R = 2.3                           # валик по краю
POCKET = 1.4                           # ажур — ниши глубиной 1,4 мм (не насквозь)
GREEN_FLOOR = 0.8                      # зелёное дно ниш: зелёный только там, где его видно
LOCK = 0.6                             # дно ниши шире входа на 0,6 мм — «ласточкин хвост», не выпадет

# ленты: (ширина, высота над стенкой, сдвиг поперёк ленты) — три ступенчатых слоя
STRANDS = [(17.0, 2.4, 0.0, 0.90), (13.0, 1.8, 13.5, 0.70), (9.5, 1.2, 23.5, 0.50)]   # + глубина корня (разная — без «слипания»)
RIB_ROOT = 1.1                         # «корень» ленты в стенке
RIB_TH0, RIB_TH1 = math.radians(-8), math.radians(-133)   # от правого бока через фронт в левый передний лепесток

# ажур
FRAME_W, FRAME_H = 40.0, 84.0          # стрельчатая рамка (по дуге и по высоте)
FRAME_ZC = 75.0
STROKE = 2.7                           # ширина перемычек вязи

# стакан для воды
# горшок-вкладыш
INS_CLEAR, INS_WALL, INS_BOTTOM = 1.0, 1.3, 1.6
INS_Z0 = FLOOR + 2.0                   # вкладыш висит на раструбе горловины, дно над полом вазы
FUN_APEX, FUN_T = 40.0, 2.6            # вершина дна-«горки» над дном вкладыша, толщина по вертикали
TUBE_R, TUBE_WALL = 3.7, 1.2           # трубка уровня воды: внутри Ø5 — под шпажку


def smoothstep(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def wall_at(z):
    """Толщина стенки: в поясе ниш 2,6 мм, выше и ниже — 2 мм (плавный переход под 45°)."""
    a, b = POCKET_Z
    k = min(smoothstep(a - 3, a + 3, z), 1 - smoothstep(b - 3, b + 3, z))
    return WALL + (WALL_POCKET - WALL) * k


def lobe_top(th):
    """4 лепестка на ±45°/±135°: верх округлый, вырезы острые (как на фото)."""
    return NOTCH_Z + LOBE_H * np.abs(np.sin(2 * th)) ** 0.55


def union(parts):
    parts = [p for p in parts if not p.is_empty()]
    return Manifold.batch_boolean(parts, OpType.Add) if parts else Manifold()


def union2d(parts):
    return CrossSection.batch_boolean(parts, OpType.Add)


def check(m, name):
    st = m.status().name
    if st != "NoError":
        raise RuntimeError(f"{name}: {st}")
    return m


def mesh_from(V, F, name):
    V = np.asarray(V, np.float32)
    F = np.asarray(F, np.uint32)
    m = check(Manifold(Mesh(vert_properties=V, tri_verts=F)), name)
    if m.volume() < 0:
        m = check(Manifold(Mesh(vert_properties=V, tri_verts=F[:, ::-1].copy())), name)
    return m


def revolve(pts):
    return Manifold.revolve(CrossSection([pts]), SEG)


def polar_below(fn, rmax=82.0, step=0.5, zb=-5.0, shift=0.0):
    xs = np.arange(-rmax + shift, rmax + 1e-9, step)
    nx = len(xs)
    GX, GY = np.meshgrid(xs, xs, indexing="ij")
    top = fn(GX, GY)
    vt = np.stack([GX.ravel(), GY.ravel(), top.ravel()], 1)
    vb = np.stack([GX.ravel(), GY.ravel(), np.full(nx * nx, zb)], 1)
    off = nx * nx
    idx = lambda i, j: i * nx + j
    I, J = np.meshgrid(np.arange(nx - 1), np.arange(nx - 1), indexing="ij")
    a, b, c, d = idx(I, J).ravel(), idx(I + 1, J).ravel(), idx(I + 1, J + 1).ravel(), idx(I, J + 1).ravel()
    F = [np.stack([a, b, c], 1), np.stack([a, c, d], 1), np.stack([a + off, c + off, b + off], 1), np.stack([a + off, d + off, c + off], 1)]
    ring = [idx(i, 0) for i in range(nx)] + [idx(nx - 1, j) for j in range(1, nx)] + \
           [idx(i, nx - 1) for i in range(nx - 2, -1, -1)] + [idx(0, j) for j in range(nx - 2, 0, -1)]
    side = []
    for k in range(len(ring)):
        p, q = ring[k], ring[(k + 1) % len(ring)]
        side += [(p, p + off, q + off), (p, q + off, q)]
    F.append(np.array(side))
    return mesh_from(np.vstack([vt, vb]), np.vstack(F), "heightfield")


# ---------------------------------------------------------------- геометрия поверхности
def surf(th, z, off=0.0):
    """Точка на наружной поверхности (+ смещение по нормали), нормаль."""
    r = float(R(z))
    radial = np.array([math.cos(th), math.sin(th), 0.0])
    mer = radial * float(dR(z)) + np.array([0, 0, 1.0])
    mer /= np.linalg.norm(mer)
    n = radial - mer * np.dot(radial, mer)
    n /= np.linalg.norm(n)
    return radial * r + np.array([0, 0, z]) + n * off, n


def sweep(path, section, n=320, closed=False, name="sweep", conform=False):
    """path(t) -> (центр, нормаль, касательная); section(t) -> [(b, n)] контур сечения."""
    rings = []
    for k in range(n):
        t = k / (n if closed else n - 1)
        c, nrm, tan = path(t)
        bi = np.cross(nrm, tan)
        bi /= np.linalg.norm(bi)
        if conform:
            # сечение ложится по кривизне вазы: каждую точку проецируем на поверхность и отступаем по её нормали
            ring = []
            for u, v in section(t):
                q = c + bi * u
                sp, sn = surf(math.atan2(q[1], q[0]), float(np.clip(q[2], 0.5, 230.0)))
                ring.append(sp + sn * v)
            rings.append(ring)
        else:
            rings.append([c + bi * u + nrm * v for u, v in section(t)])
    m = len(rings[0])
    V = [v for r_ in rings for v in r_]
    F = []
    for k in range(n if closed else n - 1):
        k2 = (k + 1) % n
        for j in range(m):
            a, b = k * m + j, k * m + (j + 1) % m
            c, d = k2 * m + j, k2 * m + (j + 1) % m
            F += [(a, c, b), (b, c, d)]
    if not closed:
        c0, c1 = len(V), len(V) + 1
        V += [np.mean(rings[0], 0), np.mean(rings[-1], 0)]
        for j in range(m):
            F.append((c0, j, (j + 1) % m))
            F.append((c1, (n - 1) * m + (j + 1) % m, (n - 1) * m + j))
    return mesh_from(np.array(V), np.array(F), name)


def band_section(w, h, root, ss=4.0, m=36):
    """Плоская лента: суперэллипс (широкая, с мягкими краями), низ уходит в стенку на root."""
    pts = []
    for j in range(m):
        a = 2 * math.pi * j / m
        ca, sa = math.cos(a), math.sin(a)
        u = w / 2 * math.copysign(abs(ca) ** (2 / ss), ca)
        v = (h if sa > 0 else root) * math.copysign(abs(sa) ** (2 / ss), sa)
        pts.append((u, v - 0.12))          # края чуть утоплены в стенку — без касания «точка в точку»
    return pts


# ---------------------------------------------------------------- ленты
def ribbon_center(t, phase):
    """Средняя линия связки: снизу справа через пузо вверх в лепесток (как на фото)."""
    z0, z1 = 9.0, float(lobe_top(RIB_TH1 + phase)) - 5.0
    z = z0 + (z1 - z0) * t
    s = t * t * (3 - 2 * t)
    th = phase + RIB_TH0 + (RIB_TH1 - RIB_TH0) * (0.25 * t + 0.75 * s)
    return th, z


def strand_path(phase, offset, gather=True):
    """Прядь, сдвинутая поперёк ленты на offset мм (по поверхности).
    gather: к концам пряди сходятся в пучок — лента «втекает» в лепесток и в ножку."""
    def path(t):
        off_t = offset * (1 - 0.55 * smoothstep(0.78, 1.0, t) - 0.35 * (1 - smoothstep(0.0, 0.12, t))) if gather else offset
        e = 1e-3
        th, z = ribbon_center(t, phase)
        tha, za = ribbon_center(max(0, t - e), phase)
        thb, zb = ribbon_center(min(1, t + e), phase)
        pa, _ = surf(tha, za)
        pb, _ = surf(thb, zb)
        tan = (pb - pa) / np.linalg.norm(pb - pa)
        p, nrm = surf(th, z)
        side = np.cross(nrm, tan)
        side /= np.linalg.norm(side)
        q = p + side * off_t                  # шаг вбок по касательной плоскости
        th2 = math.atan2(q[1], q[0])
        z2 = float(np.clip(q[2], 1.0, 230.0))
        c, nrm2 = surf(th2, z2)
        return c, nrm2, tan
    return path


def build_ribbons(extra=0.0, root_mask=None):
    parts = []
    for phase in (0.0, math.pi):
        for w, h, off, root in STRANDS:
            def sec(t, w=w, h=h, root=root):
                # концы плавно сужаются и «утопают» в стенке — без обрубков
                tw = smoothstep(0.0, 0.14, t) * (1 - smoothstep(0.86, 1.0, t))
                return band_section((w + extra) * (0.45 + 0.55 * tw), max(0.3, h * tw) + extra, root_mask or root)
            parts.append(sweep(strand_path(phase, off), sec, n=340, name="ribbon", conform=True))
    return union(parts)


DRAPE = dict(offset=-36.0, w=38.0, h=1.0, root=0.5)


def build_drape(extra=0.0, root_mask=None):
    """Синяя складка-«лепесток» над лентой: плоский широкий слой с мягкими краями."""
    parts = []
    for phase in (0.0, math.pi):
        def sec(t):
            tw = smoothstep(0.05, 0.25, t) * (1 - smoothstep(0.58, 0.74, t))      # кончается на шее, до раструба
            return band_section((DRAPE["w"] + extra) * (0.35 + 0.65 * tw), max(0.3, DRAPE["h"] * tw) + extra,
                                root_mask or DRAPE["root"], ss=7.0, m=44)
        full = strand_path(phase, DRAPE["offset"], gather=False)
        parts.append(sweep(lambda t, full=full: full(t * 0.76), lambda t: sec(t * 0.76), n=240, name="drape", conform=True))
    return union(parts)


# ---------------------------------------------------------------- край
def build_bead():
    def path(t):
        th = 2 * math.pi * t
        zt = float(lobe_top(th)) - BEAD_R * 0.55
        r = float(R(zt)) - WALL / 2
        c = np.array([r * math.cos(th), r * math.sin(th), zt])
        th2 = th + 1e-3
        zt2 = float(lobe_top(th2)) - BEAD_R * 0.55
        r2 = float(R(zt2)) - WALL / 2
        c2 = np.array([r2 * math.cos(th2), r2 * math.sin(th2), zt2])
        tan = (c2 - c) / np.linalg.norm(c2 - c)
        radial = np.array([math.cos(th), math.sin(th), 0.0])
        nrm = radial - tan * np.dot(radial, tan)
        nrm /= np.linalg.norm(nrm)
        return c, nrm, tan
    circ = [(BEAD_R * math.sin(2 * math.pi * j / 28), BEAD_R * math.cos(2 * math.pi * j / 28)) for j in range(28)]
    return sweep(path, lambda t: circ, n=1440, closed=True, name="bead")


# ---------------------------------------------------------------- вязь
def stroke(pts, w):
    segs = [CrossSection.batch_hull([CrossSection.circle(w / 2, 20).translate(tuple(pts[i])),
                                     CrossSection.circle(w / 2, 20).translate(tuple(pts[i + 1]))])
            for i in range(len(pts) - 1)]
    return union2d(segs)


def spiral(center, r0, r1, a0, turns, cw, n=70):
    pts = []
    for k in range(n):
        s = k / (n - 1)
        a = a0 + (-1 if cw else 1) * 2 * math.pi * turns * s
        r = r0 + (r1 - r0) * s
        pts.append((center[0] + r * math.cos(a), center[1] + r * math.sin(a)))
    return pts


def frame_outline(w, h, n=120):
    """Стрельчатая «капля»: острые верх и низ (печать без поддержек), пузо чуть ниже середины."""
    pts = []
    for k in range(n):
        t = 2 * math.pi * k / n
        y = h / 2 * math.cos(t)
        bulge = 1 - 0.18 * math.cos(t)
        x = w / 2 * math.sin(t) * bulge
        pts.append((x, y))
    return pts[::-1]


def star(r_out, r_in, c=(0, 0), n=4, rot=math.pi / 2):
    pts = []
    for k in range(2 * n):
        r = r_out if k % 2 == 0 else r_in
        a = rot + math.pi * k / n
        pts.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a)))
    return pts


def motif():
    """Ажурная рамка с вязью: возвращает 2D-области ОКОН (сквозь синюю стенку)."""
    W, H = FRAME_W, FRAME_H
    outer = CrossSection([frame_outline(W, H)])
    inside = outer.offset(-STROKE)
    strokes = []
    for s in (-1, 1):
        # большие завитки: от нижнего острия вверх и внутрь
        strokes.append(stroke([(0, -H / 2 + 6)] + spiral((s * 8.0, -11.0), 13.0, 3.2, math.radians(-90 + s * 60), 1.15, s > 0), STROKE))
        # средние завитки к центру
        strokes.append(stroke(spiral((s * 7.5, 12.0), 9.0, 2.6, math.radians(90 - s * 70), 1.0, s < 0), STROKE))
        # верхние усики от острия
        strokes.append(stroke([(0, H / 2 - 7)] + spiral((s * 4.5, 26.0), 6.5, 2.2, math.radians(90 + s * 20), 0.85, s > 0), STROKE * 0.9))
    strokes.append(CrossSection.circle(3.4, 40).translate((0, -H / 2 + 13)) +
                   CrossSection([[(0, -H / 2 + 4), (-2.6, -H / 2 + 12), (2.6, -H / 2 + 12)]]) +
                   stroke([(0, -H / 2 + 0.5), (0, -H / 2 + 9)], STROKE))          # капля у нижнего острия, связана с рамкой
    strokes.append(CrossSection([star(7.0, 2.3, (0, 1.5))]))
    windows = inside - union2d(strokes)
    keep_ = [p for p in windows.decompose() if p.area() > 6.0]
    return union2d(keep_), outer


def radial_prism(cs, thc, zc, d0=-POCKET, d1=6.0):
    """2D-контур (дуга, высота), выдавленный по радиусу от R+d0 до R+d1."""
    pr = cs.extrude(1.0)

    def warp(v):
        v = np.asarray(v, float)
        u, y, w = v[:, 0], v[:, 1], v[:, 2]
        z = zc + y
        r = R(z)
        th = thc + u / r
        rr = r + d0 + w * (d1 - d0)
        return np.stack([rr * np.cos(th), rr * np.sin(th), z], 1)
    return pr.refine_to_length(2.5).warp_batch(warp)                # мелкая сетка — стенки окна идут по кривизне вазы


def build_windows(mask, d0=-POCKET, d1=6.0, grow=0.0):
    win2d, _ = motif()
    if grow:
        win2d = win2d.offset(grow)
    holes = []
    n = int(round(2 * math.pi * float(R(FRAME_ZC)) / (FRAME_W + 6.0)))
    for k in range(n):
        thc = -math.pi / 2 + 2 * math.pi * (k + 0.5) / n
        holes.append(radial_prism(win2d, thc, FRAME_ZC, d0, d1))
        # звёздочки между рамками сверху и снизу
        for dz in (-FRAME_H / 2 + 6, FRAME_H / 2 - 8):
            st = CrossSection([star(4.2, 1.4)])
            holes.append(radial_prism(st.offset(grow) if grow else st, thc + math.pi / n, FRAME_ZC + dz, d0, d1))
    return union(holes) - mask


# ---------------------------------------------------------------- стакан и амулет
def neck_inner():
    return min(float(R(z)) - WALL for z in np.linspace(140, 182, 90))


def build_planter():
    """Горшок-вкладыш: глухой стакан + перфорированное дно-«горка» (конус остриём вверх, 45° —
    печать без поддержек) + трубка уровня воды. Под горкой — кольцевой резервуар для лишней воды."""
    rn = neck_inner() - INS_CLEAR
    z_top = NOTCH_Z - 4.0
    z_w = 172.0
    zs = np.linspace(INS_Z0, z_top, 80)
    outer = [(rn if z < z_w else min(float(R(z)) - WALL - INS_CLEAR, rn + (z - z_w) * 0.95), float(z)) for z in zs]
    plug = revolve([(0.0, INS_Z0)] + outer + [(0.0, z_top)])
    inner = revolve([(0.0, INS_Z0 + INS_BOTTOM)] + [(r - INS_WALL, max(z, INS_Z0 + INS_BOTTOM)) for r, z in outer] + [(0.0, z_top + 5)])   # дно сплошное до стенки
    cup = plug - inner
    # дно-«горка» с отверстиями: вода стекает к краям в кольцевой резервуар
    apex = INS_Z0 + INS_BOTTOM + FUN_APEX
    hill = lambda z0: Manifold.cylinder(120, 120.0, 0.0, 96).translate((0, 0, z0 - 120))   # конус остриём вверх
    funnel = (hill(apex + FUN_T) - hill(apex)) ^ plug
    holes = []
    for rr, n in ((6, 5), (13, 9), (20, 13), (27, 16), (32.5, 20)):        # без отверстия в самом острие
        for k in range(n):
            a = 2 * math.pi * k / n + rr * 0.1
            holes.append(Manifold.cylinder(14, 1.8, 1.8, 20).translate((rr * math.cos(a), rr * math.sin(a), apex - rr - 7)))
    funnel = funnel - union(holes)
    # трубка уровня воды у задней стенки
    tx, ty = 0.0, rn - INS_WALL - TUBE_R - 0.2
    h = z_top - (INS_Z0 + INS_BOTTOM)
    tube = Manifold.cylinder(h, TUBE_R, TUBE_R, 40).translate((tx, ty, INS_Z0 + INS_BOTTOM))
    bore = Manifold.cylinder(h + 4, TUBE_R - TUBE_WALL, TUBE_R - TUBE_WALL, 32).translate((tx, ty, INS_Z0 + INS_BOTTOM))
    # прорези внизу трубки — только вбок, вдоль стенки (стенку вкладыша не задевают)
    notch = Manifold.cube((9.0, 2.6, 5.5)).translate((-4.5, -1.3, -0.5)).translate((tx, ty, INS_Z0 + INS_BOTTOM))
    planter = (cup + funnel + tube) - bore - notch
    # объёмы
    free = inner - funnel - tube
    below_hill = hill(apex)
    soil = (free - hill(apex + FUN_T)) ^ Manifold.cube((300, 300, z_top - 6 - INS_Z0)).translate((-150, -150, INS_Z0))
    res = free ^ below_hill
    return planter, round(soil.volume() / 1000), round(res.volume() / 1000)


def build_amulet():
    C = CrossSection.circle
    T, RELIEF = 2.6, 0.8
    # медальон: четырёхлистник со стрельчатыми верхом и низом
    lobes = union2d([C(8.0, 72).translate(p) for p in ((0, 7.5), (0, -7.5), (7.5, 0), (-7.5, 0))] +
                    [CrossSection([[(0, 22.5), (-5.5, 13), (5.5, 13)]]), CrossSection([[(0, -22.5), (5.5, -13), (-5.5, -13)]])])
    rim_in = lobes.offset(-2.2)
    # лилия (fleur-de-lis) внутри
    petal = CrossSection([[(0.0, 13.5), (-2.6, 5.5), (-1.6, 0.5), (0, -1.0), (1.6, 0.5), (2.6, 5.5)]])
    spine = CrossSection.square((1.6, 9.0)).translate((-0.8, 12.5))                 # стебель лепестка к верхнему острию
    curlL = stroke([(-1.5, 3.0)] + spiral((-6.0, 2.5), 4.5, 1.6, math.radians(10), 0.9, False), 1.8)
    curlR = curlL.mirror((1, 0))
    band = CrossSection.square((29.0, 2.6)).translate((-14.5, -3.0))                 # поперечина до ободка
    foot = CrossSection([[(-1.1, -21.0), (1.1, -21.0), (2.2, -2.5), (-2.2, -2.5)]])               # ножка до нижнего острия
    fleur = union2d([petal, spine, curlL, curlR, band, foot])
    med = (lobes - rim_in) + fleur
    loop = C(4.3, 48).translate((0, 25.5)) - C(2.6, 48).translate((0, 25.5))   # петля заходит на острие
    neck = CrossSection.square((2.4, 6.0)).translate((-1.2, -27.5))
    cap = C(5.0, 48).translate((0, -31.0)) + CrossSection.square((9.6, 4.0)).translate((-4.8, -35.0))
    fringe = CrossSection([[(-4.2, -35.0), (4.2, -35.0), (7.2, -62.0), (-7.2, -62.0)]])
    shape = union2d([med, loop, neck, cap, fringe])
    body = shape.extrude(T)
    # рельеф сверху: бороздки бахромы, поясок на шапочке, ободок медальона
    grooves = union([CrossSection.square((0.8, 24.0)).translate((x - 0.4, -61.0)).extrude(1.0).translate((0, 0, T - RELIEF))
                     for x in np.linspace(-5.4, 5.4, 7)])
    belt = CrossSection.square((10.0, 0.9)).translate((-5.0, -33.2)).extrude(1.0).translate((0, 0, T - RELIEF))
    rimline = (lobes.offset(-0.9) - lobes.offset(-1.4)).extrude(1.0).translate((0, 0, T - 0.5))
    return body - grooves - belt - rimline


# ---------------------------------------------------------------- проверки и экспорт
def mesh_arrays(m):
    mesh = m.to_mesh()
    return np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)


def pinch_edges(m):
    v, f = mesh_arrays(m)
    _, inv = np.unique(np.round(v, 5), axis=0, return_inverse=True)
    f = inv.ravel()[f]
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
    _, c = np.unique(e, axis=0, return_counts=True)
    return int((c != 2).sum())


def write_stl(path, m):
    v, f = mesh_arrays(m)
    tri = v[f]
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    data = np.zeros(len(f), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    data["n"], data["v"] = nrm, tri
    with open(path, "wb") as fh:
        fh.write(b"lily vase".ljust(80, b" "))
        fh.write(np.uint32(len(f)).tobytes())
        fh.write(data.tobytes())


def keep(m, vmin=3.0):
    return union([p for p in m.decompose() if p.volume() > vmin])


def main():
    print("оболочка…", flush=True)
    zs = np.linspace(0, PROFILE[-1][0], 300)
    shell_out = revolve([(0.0, 0.0)] + [(float(R(z)), float(z)) for z in zs] + [(0.0, float(zs[-1]))])
    zi = np.linspace(FLOOR, PROFILE[-1][0] + 4, 300)
    cavity = revolve([(0.0, FLOOR)] + [(float(R(min(z, PROFILE[-1][0]))) - wall_at(z), float(z)) for z in zi] + [(0.0, float(zi[-1]))])
    top_cut = polar_below(lambda x, y: lobe_top(np.arctan2(y, x)))
    shell = (shell_out - cavity) ^ top_cut
    print("ленты и край…", flush=True)
    ribbons = build_ribbons() ^ top_cut
    drape = build_drape() ^ top_cut
    mask = build_ribbons(extra=7.0, root_mask=WALL + 3.0) + build_drape(extra=6.0, root_mask=WALL + 3.0)   # под лентами и складкой окон нет
    bead = build_bead()
    print("вязь…", flush=True)
    floors = build_windows(mask, -POCKET, -POCKET + GREEN_FLOOR, grow=LOCK)   # зелёное дно ниш, шире входа
    windows = build_windows(mask, -POCKET + 0.2) + floors                    # ниша + «замок» под бортиком (без совпадающих граней)

    # части собираются напрямую из деталей (а не вырезаются из целого) — так сетки чистые
    rim_band = Manifold.cylinder(300, 90, 90, 64).translate((0, 0, -10)) - polar_below(lambda x, y: lobe_top(np.arctan2(y, x)) - 2.6, shift=0.17)
    rim = shell ^ rim_band
    green = keep(union([ribbons, bead, rim, floors]), 0.5)
    blue = keep((shell + drape) - rim_band - ribbons - bead - windows)
    body = union([blue, green])
    print("амулет…", flush=True)
    amulet = build_amulet()
    soil = cavity ^ Manifold.cylinder(NOTCH_Z - 8, 100, 100, 64)

    rep = {}
    for name, m in (("vase_blue_PETG", blue), ("vase_green_PLA", green), ("amulet", amulet)):
        bb = m.bounding_box()
        rep[name] = dict(volume_cm3=round(m.volume() / 1000, 1), size_mm=[round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1), round(bb[5] - bb[2], 1)],
                         shells=len(m.decompose()), pinch_edges=pinch_edges(m), tris=m.num_tri())
    rep["горловина внутри, Ø мм"] = round(2 * neck_inner(), 1)
    rep["объём под землю (до 8 мм под вырезами), мл"] = round(soil.volume() / 1000)
    rep["синяя стенка за нишами, мм"] = round(WALL_POCKET - POCKET, 1)
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    json.dump(rep, open(os.path.join(OUT, "report.json"), "w"), ensure_ascii=False, indent=1)

    for old in ("planter.stl", "_preview_planter.stl", "liner.stl", "corpus_blue_PETG.stl", "liner_green_PLA.stl", "amulet_green_PLA.stl", "_preview_amulet.stl",
                "pendant_green_PLA.stl", "_preview_pendant.stl", "lily_vase_Creator5Pro_FlashStudio.3mf"):
        if os.path.exists(os.path.join(OUT, old)):
            os.remove(os.path.join(OUT, old))
    write_stl(os.path.join(OUT, "vase_blue_PETG.stl"), blue)
    write_stl(os.path.join(OUT, "vase_green_PLA.stl"), green)
    write_stl(os.path.join(OUT, "amulet.stl"), amulet)
    write_stl(os.path.join(OUT, "_preview_amulet.stl"), amulet.rotate((0, 0, -20)).translate((88.0, -60.0, 0)))
    print("готово:", OUT)


if __name__ == "__main__":
    main()
