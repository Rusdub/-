"""
Каталог: собственные модели (все права ваши — можно печатать на продажу).
Каждая функция возвращает Manifold, стоящий на z=0. Единицы — мм.

  python3 catalog/models.py            # все модели → catalog/out/stl/*.stl
  python3 catalog/models.py vase_twist # одна
"""
import math
import os
import sys

import numpy as np
import trimesh
from manifold3d import CrossSection, JoinType, Manifold

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "stl")
RJ = JoinType.Round


# ---------------------------------------------------------------- помощники
def P(pts):
    """Многоугольник с правильным (против часовой) обходом — иначе CrossSection молча даёт пустоту."""
    a = sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts)))
    return CrossSection([pts if a > 0 else pts[::-1]])


def hollow_extrude(shape, h, wall, floor, twist=0.0, scale_top=1.0, n=120):
    """Полый сосуд из 2D-формы: снаружи форма, внутри она же со смещением −wall, дно floor."""
    outer = shape.extrude(h, n_divisions=n, twist_degrees=twist, scale_top=(scale_top, scale_top))
    k_floor = 1 + (scale_top - 1) * floor / h                            # масштаб формы на высоте дна
    inner2d = shape.offset(-wall, RJ, circular_segments=64).scale((k_floor, k_floor)).rotate(-twist * floor / h)
    k_top = scale_top / k_floor
    inner = inner2d.extrude(h, n_divisions=n, twist_degrees=twist * (h - floor) / h * (h / (h - floor)),
                            scale_top=(k_top, k_top))
    # внутренняя часть закручивается и сужается с той же скоростью, что и внешняя
    inner = inner2d.extrude(h - floor, n_divisions=n, twist_degrees=twist * (h - floor) / h, scale_top=(k_top, k_top)).translate((0, 0, floor))
    return outer - inner.translate((0, 0, 0.0)) - inner2d.extrude(5).scale((1, 1, 1)).translate((0, 0, h - 0.01)).scale((k_top, k_top, 1)) \
        if False else outer - inner_plus_top(inner2d, h, floor, twist, k_top, n)


def inner_plus_top(inner2d, h, floor, twist, k_top, n):
    """Внутренняя полость с запасом над верхом (чтобы срез был открытым)."""
    hh = h - floor + 1.0
    k = 1 + (k_top - 1) * hh / (h - floor)
    return inner2d.extrude(hh, n_divisions=n, twist_degrees=twist * hh / h, scale_top=(k, k)).translate((0, 0, floor))


def polar_shape(rfun, n=360):
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return CrossSection([[(rfun(t) * math.cos(t), rfun(t) * math.sin(t)) for t in th]])


def revolve_profile(pts, segments=180):
    """pts — замкнутый контур в (r, z), r ≥ 0."""
    return Manifold.revolve(CrossSection([pts]), circular_segments=segments)


def vessel(profile, wall, floor, segments=240, parts=False):
    """Сосуд вращения: profile — [(z, r)] внешняя образующая снизу вверх (сглаживается сплайном, шаг 1 мм)."""
    from scipy.interpolate import PchipInterpolator
    zs = np.array([p[0] for p in profile], float)
    f = PchipInterpolator(zs, [p[1] for p in profile])
    z = np.linspace(0, zs[-1], int(zs[-1]) + 1)
    r = f(z)
    outer = [(0.0, 0.0)] + [(float(ri), float(zi)) for zi, ri in zip(z, r)] + [(0.0, float(zs[-1]))]
    zi = z[z >= floor]
    inner = [(0.0, floor)] + [(float(max(f(q) - wall, 1.0)), float(q)) for q in zi] + [(float(max(r[-1] - wall, 1.0)), zs[-1] + 2), (0.0, zs[-1] + 2)]
    if parts:
        return revolve_profile(outer, segments), revolve_profile(inner, segments)
    return revolve_profile(outer, segments) - revolve_profile(inner, segments)


def warp_radial(m, f):
    """Сдвиг точек по радиусу: r → r·f(θ, z)."""
    def w(v):
        v = np.asarray(v, float)
        th = np.arctan2(v[:, 1], v[:, 0])
        k = f(th, v[:, 2])
        return np.stack([v[:, 0] * k, v[:, 1] * k, v[:, 2]], 1)
    return m.refine_to_length(2.0).warp_batch(w)


def rounded_rect(w, d, r):
    return CrossSection.square((w - 2 * r, d - 2 * r), center=True).offset(r, RJ, circular_segments=48)


def drain(m, d=8.0, floor=3.0):
    return m - Manifold.cylinder(floor * 3, d / 2, d / 2, 48).translate((0, 0, -floor))


def tray(d_out, h=12.0, wall=2.0, floor=2.0, segments=7, twist=0.0):
    s = CrossSection.circle(d_out / 2, segments)
    return hollow_extrude(s, h, wall, floor, twist=twist, scale_top=1.04, n=4)


def side_by_side(*ms, gap=8.0):
    """Детали в ряд по X, по центру."""
    out, x = [], 0.0
    boxes = [m.bounding_box() for m in ms]
    total = sum(b[3] - b[0] for b in boxes) + gap * (len(ms) - 1)
    x = -total / 2
    for m, b in zip(ms, boxes):
        out.append(m.translate((x - b[0], -(b[1] + b[4]) / 2, -b[2])))
        x += b[3] - b[0] + gap
    return Manifold.batch_boolean(out, __import__("manifold3d").OpType.Add)


def grid(m, nx, ny, gap=8.0):
    b = m.bounding_box()
    w, d = b[3] - b[0], b[4] - b[1]
    parts = [m.translate(((i - (nx - 1) / 2) * (w + gap) - (b[0] + b[3]) / 2, (j - (ny - 1) / 2) * (d + gap) - (b[1] + b[4]) / 2, -b[2]))
             for i in range(nx) for j in range(ny)]
    return Manifold.batch_boolean(parts, __import__("manifold3d").OpType.Add)


# ---------------------------------------------------------------- вазы
def vase_twist():
    """«Вихрь»: шестилучевая витая ваза, сужается кверху."""
    s = polar_shape(lambda t: 38 + 6 * math.cos(6 * t), 360)
    return hollow_extrude(s, 170, 1.8, 2.4, twist=110, scale_top=0.78, n=170)


def vase_wave():
    """«Волна»: бутылка, по которой бегут косые волны."""
    v = vessel([(0, 30), (6, 34), (40, 46), (80, 47), (120, 37), (150, 27), (172, 24), (180, 25)], 1.8, 2.4)
    return warp_radial(v, lambda th, z: 1 + 0.055 * np.sin(8 * th + z / 11.0) * np.clip(z / 12.0, 0, 1) * np.clip((178 - z) / 10.0, 0, 1))


def vase_ribbed():
    """«Рёбра»: амфора с мягкими вертикальными рёбрами. Рёбра только снаружи — внутри гладко,
    поэтому стенка печатается двумя сплошными линиями без лишних переездов."""
    outer, inner = vessel([(0, 26), (5, 30), (30, 42), (70, 48), (110, 42), (140, 30), (160, 22), (175, 21), (185, 26)], 1.8, 2.4, parts=True)
    ribs = warp_radial(outer, lambda th, z: 1 + 0.05 * (0.5 + 0.5 * np.cos(18 * th)) * np.clip(z / 8.0, 0, 1) * np.clip((183 - z) / 8.0, 0, 1))
    return ribs - inner


def vase_bud_small():
    """«Бутон»: маленькая ваза для одного цветка."""
    v = vessel([(0, 22), (4, 25), (25, 33), (50, 31), (80, 17), (100, 11), (115, 10), (120, 12)], 1.6, 2.4, 180)
    return warp_radial(v, lambda th, z: 1 + 0.06 * np.cos(5 * th) * np.clip(z / 8.0, 0, 1) * np.clip((118 - z) / 30.0, 0, 1))


# ---------------------------------------------------------------- кашпо и сад
def planter_facet():
    """«Грань»: гранёное кашпо (7 граней с поворотом), дренаж + поддон."""
    s = CrossSection.circle(46, 7)
    pot = drain(hollow_extrude(s, 95, 2.2, 3.0, twist=26, scale_top=1.25, n=6), 10, 3)
    feet = Manifold.batch_boolean([Manifold.cylinder(2.2, 5, 5, 24).translate((30 * math.cos(a), 30 * math.sin(a), 0))
                                   for a in np.linspace(0, 2 * math.pi, 3, endpoint=False)], __import__("manifold3d").OpType.Add)
    pot = pot.translate((0, 0, 2.2)) + feet                                 # ножки — вода уходит из-под дна
    return side_by_side(pot, tray(108, 12, 2.0, 2.0, 7, 26 * 12 / 95))


def planter_hex():
    """«Соты»: шестигранный горшок для суккулентов, дренаж + поддон."""
    s = CrossSection.circle(36, 6).offset(3, RJ, circular_segments=24)
    pot = drain(hollow_extrude(s, 66, 2.0, 2.6, scale_top=1.12, n=1), 7, 2.6)
    return side_by_side(pot, hollow_extrude(CrossSection.circle(44, 6).offset(3, RJ, circular_segments=24), 10, 1.8, 1.8, n=1))


def plant_labels():
    """Таблички для растений, 8 шт: площадка для надписи маркером + острый колышек."""
    prof = P([(-14, 0), (14, 0), (14, 28), (-14, 28)]).offset(3, RJ, circular_segments=24) + \
        P([(-4, 2), (4, 2), (0, -80)])
    one = prof.extrude(2.0)
    return grid(one, 4, 2, 6)


def watering_hook():
    """Держатель шланга / крючок для садового инвентаря (2 шт)."""
    prof = P([(0, 0), (60, 0), (60, 4), (4, 4), (4, 50), (0, 50)])
    hook = CrossSection.circle(18, 64) - CrossSection.circle(14, 64)
    hook = hook - CrossSection.square((40, 20)).translate((-20, 0))
    hook = hook.translate((60 - 14 - 4, -14))  # дуга снизу у края полки
    p = (prof + hook.translate((0, 4))).offset(0.8, RJ).offset(-0.8, RJ)
    m = p.extrude(18)
    holes = [Manifold.cylinder(10, 2.2, 2.2, 24).rotate((0, 90, 0)).translate((-1, 9, z)) for z in (0,)]
    m = m - Manifold.cylinder(10, 2.2, 2.2, 24).rotate((0, 90, 0)).translate((-2, 38, 9))
    m = m - Manifold.cylinder(10, 2.2, 2.2, 24).rotate((0, 90, 0)).translate((-2, 18, 9))
    return grid(m.rotate((-90, 0, 0)).rotate((0, 0, 0)), 2, 1, 10) if False else grid(m, 2, 1, 10)


# ---------------------------------------------------------------- для дома
def pen_holder_hex():
    """Стакан для ручек «Соты»: сквозной шестигранный узор по стенке."""
    cup = vessel([(0, 38), (100, 38), (100.01, 38)], 2.4, 3.0, 6 * 12)
    cup = revolve_profile([(0, 0), (38, 0), (38, 100), (0, 100)], 96) - revolve_profile([(0, 3), (35.6, 3), (35.6, 104), (0, 104)], 96)
    holes = []
    rows, per = 6, 14
    for r in range(rows):
        z = 16 + r * 13.0
        for k in range(per):
            a = 2 * math.pi * (k + 0.5 * (r % 2)) / per
            h = Manifold.cylinder(12, 5.2, 5.2, 6).rotate((0, 90, 0)).rotate((0, 0, math.degrees(a))).translate((30 * math.cos(a), 30 * math.sin(a), z))
            holes.append(h)
    return cup - Manifold.batch_boolean(holes, __import__("manifold3d").OpType.Add)


def phone_stand():
    """Подставка для телефона: наклон 65°, бортик, вырез под кабель. Печатается на боку — без поддержек."""
    d = np.array([math.cos(math.radians(65)), math.sin(math.radians(65))])
    n = np.array([d[1], -d[0]])                       # нормаль назад-вниз
    A = np.array([18.0, 5.0])

    def quad(p0, p1, t):
        return P([tuple(p0), tuple(p1), tuple(p1 + n * t), tuple(p0 + n * t)])
    base = P([(0, 0), (88, 0), (88, 4), (0, 4)])
    lip = P([(0, 0), (5, 0), (5, 17), (0, 17)])
    back = quad(A, A + d * 100, 4)
    strut = P([(80, 2), (86, 2), tuple(A + d * 66 + n * 3), tuple(A + d * 58 + n * 3)])
    prof = (base + lip + back + strut).offset(1.2, RJ, circular_segments=24).offset(-2.4, RJ, circular_segments=24).offset(1.2, RJ, circular_segments=24)
    m = prof.extrude(64)
    return m - Manifold.cube((9, 20, 16)).translate((-1.5, 6.5, 24))        # вырез под кабель в бортике (над основанием)


def box_with_lid():
    """Шкатулка 90×90×55 с крышкой на посадке (крышка печатается верхом вниз)."""
    outer = rounded_rect(90, 90, 10)
    box = outer.extrude(55) - outer.offset(-2.2, RJ, circular_segments=48).extrude(60).translate((0, 0, 2.4))
    lid = outer.extrude(3.0) + outer.offset(-2.2 - 0.3, RJ, circular_segments=48).offset(0, RJ).extrude(9) .translate((0, 0, 0)) - \
        outer.offset(-2.2 - 0.3 - 1.8, RJ, circular_segments=48).extrude(10).translate((0, 0, 3.0))
    return side_by_side(box, lid)


def coasters():
    """Подставки под кружки, 4 шт: Ø95, волнистые бороздки сверху."""
    base = Manifold.cylinder(4.0, 47.5, 47.5, 128)
    rings = []
    for r in np.arange(10, 44, 6.0):
        rings.append((CrossSection.circle(r + 1.2, 128) - CrossSection.circle(r - 1.2, 128)).extrude(1.2).translate((0, 0, 3.0)))
    top = Manifold.batch_boolean(rings, __import__("manifold3d").OpType.Add)
    c = base - warp_radial(top.translate((0, 0, 0)), lambda th, z: 1 + 0.03 * np.sin(9 * th))
    return grid(c, 2, 2, 8)


def wall_hooks():
    """Настенные крючки, 3 шт: под два самореза Ø4 с потайной головкой."""
    p = P([(0, 0), (8, 0), (8, 70), (0, 70)]) + \
        (CrossSection.circle(16, 64) - CrossSection.circle(10, 64) - CrossSection.square((40, 20)).translate((-20, 0))).translate((24, 10)) + \
        P([(0, 0), (24, 0), (24, 6), (0, 6)]).translate((0, -6))
    p = p.offset(1.5, RJ, circular_segments=24).offset(-1.5, RJ, circular_segments=24)
    m = p.extrude(16)
    for y in (22, 56):
        m = m - Manifold.cylinder(10, 2.2, 2.2, 32).rotate((0, 90, 0)).translate((-1, y, 8))
        m = m - Manifold.cylinder(4.2, 2.2, 4.4, 32).rotate((0, 90, 0)).translate((3.9, y, 8))    # потай
    return grid(m, 3, 1, 8)


def cable_clips():
    """Клипсы для проводов, 10 шт: на кабель Ø5–7, крепятся на двусторонний скотч."""
    ring = CrossSection.circle(6, 48) - CrossSection.circle(3.6, 48) - P([(-2.4, 2), (2.4, 2), (3.2, 8), (-3.2, 8)])
    p = ring + CrossSection.square((20, 2.4)).translate((-10, -6))
    p = p.offset(0.5, RJ).offset(-0.5, RJ)
    return grid(p.extrude(10), 5, 2, 5)


# ---------------------------------------------------------------- тест
def cube20():
    """Тестовый куб 20 мм: проверка размеров и первого слоя. Срез угла — метка оси X."""
    return Manifold.cube((20, 20, 20), center=True).translate((0, 0, 10)) - Manifold.cube((6, 6, 30), center=True).rotate((0, 0, 45)).translate((10, -10, 10))


MODELS = {
    "vase_twist": ("Ваза «Вихрь»", "Вазы", vase_twist, 1),
    "vase_wave": ("Ваза «Волна»", "Вазы", vase_wave, 1),
    "vase_ribbed": ("Ваза «Рёбра»", "Вазы", vase_ribbed, 1),
    "vase_bud_small": ("Ваза «Бутон» (для одного цветка)", "Вазы", vase_bud_small, 1),
    "planter_facet": ("Кашпо «Грань» с поддоном", "Кашпо и сад", planter_facet, 1),
    "planter_hex": ("Горшок «Соты» для суккулентов с поддоном", "Кашпо и сад", planter_hex, 1),
    "plant_labels": ("Таблички для растений, 8 шт", "Кашпо и сад", plant_labels, 1),
    "pen_holder_hex": ("Стакан для ручек «Соты»", "Для дома", pen_holder_hex, 1),
    "phone_stand": ("Подставка для телефона", "Для дома", phone_stand, 1),
    "box_with_lid": ("Шкатулка с крышкой 90×90", "Для дома", box_with_lid, 1),
    "coasters": ("Подставки под кружки, 4 шт", "Для дома", coasters, 1),
    "wall_hooks": ("Настенные крючки, 3 шт", "Мелочи и наборы", wall_hooks, 1),
    "cable_clips": ("Клипсы для проводов, 10 шт", "Мелочи и наборы", cable_clips, 1),
    "cube20": ("Тестовый куб 20 мм", "Тест и калибровка", cube20, 1),
}


def export(key):
    m = MODELS[key][2]()
    b = m.bounding_box()
    m = m.translate((-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]))
    mesh = m.to_mesh()
    t = trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts))
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, key + ".stl")
    t.export(path)
    return path, t


if __name__ == "__main__":
    for k in sys.argv[1:] or MODELS:
        p, t = export(k)
        ext = t.extents
        print("%-16s %5.0f×%-4.0f×%4.0f мм  %6.1f см³  замкнута=%s  тел=%d" % (k, ext[0], ext[1], ext[2], t.volume / 1000, t.is_watertight,
                                                                           len(t.split(only_watertight=False))))
