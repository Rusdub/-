"""
Ваза «Капля» для Flashforge Creator 5 Pro — по референсу: бордовая ваза-бутылка с вырезом-«каплей»,
золотая окантовка выреза и завитка, внутри виден сосуд цвета шампань.

Экономно, без потери дизайна:
  * outer_burgundy.stl + outer_gold.stl — внешняя ваза, ОДНА деталь из двух цветов (PETG + PETG,
    свариваются). Стенка 1,6 мм — это декоративная оболочка, воду она не держит. Золото — только
    кант выреза, завитка и «хвостик» снаружи, поэтому головка меняется лишь в слоях выреза.
  * inner_champagne.stl — внутренний сосуд для воды и цветов, отдельная простая печать одним цветом.
    Уже горловины внешней вазы — вставляется сверху и встаёт в гнездо на дне.

Единицы — мм. Z вверх, фронт смотрит в −Y.
"""
import json
import math
import os

import numpy as np
from manifold3d import CrossSection, JoinType, Manifold, Mesh, OpType
from scipy.interpolate import CubicSpline, PchipInterpolator

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)
SEG = 256

# ---------------------------------------------------------------- внешняя ваза
# силуэт с фото: груша — широкое пузо низко (~¼ высоты), узкое горлышко ~55 % ширины пуза
PROFILE = [(0, 27.0), (5, 29.5), (27, 37.5), (46, 43.2), (66, 46.0), (85, 45.5), (105, 42.5), (125, 38.7),
           (144, 35.0), (164, 31.8), (183, 29.2), (203, 26.8), (222, 25.2), (248, 24.5)]   # силуэт снят с фото   # 248 мм — максимум под стол 256 мм
P = json.loads(os.environ.get("STUDIO_PARAMS") or "{}")          # параметры из studio/loop.py (по умолчанию — как утверждено)
WIDTH = float(P.get("width", 1.06))                                  # ширина корпуса: +6 % — ближе к фото (утверждено, студия, попытка 6)
R = PchipInterpolator([p[0] for p in PROFILE], [p[1] * WIDTH for p in PROFILE])
H = PROFILE[-1][0]
WALL, FLOOR = 1.6, 2.4
GOLD_W, GOLD_UP = 1.8, 0.8           # кант: ширина и насколько выступает над стенкой
TENDRIL_W = 11.0                     # S-лента (бордовая) и её золотой кант
TENDRIL_EDGE = 1.4
GOLD_RIB = 1.2                       # золото по краям ленты

# ---------------------------------------------------------------- внутренний сосуд
IN_PROFILE = [(0, 13.0), (3, 15.0), (20, 19.5), (50, 21.0), (80, 19.8), (105, 15.5), (130, 10.5),
              (150, 9.0), (175, 9.0), (192, 10.5), (200, 12.0)]   # как на фото: верх почти у верха выреза
RI = PchipInterpolator([p[0] for p in IN_PROFILE], [p[1] for p in IN_PROFILE])
IN_WALL, IN_FLOOR = 1.0, 1.6
IN_X, IN_Y = 6.5, -4.0               # сосуд правее центра и ближе к вырезу — как на фото
SOCKET_H, SOCKET_T, SOCKET_CLEAR = 3.0, 1.4, 0.6


def union(parts):
    parts = [p for p in parts if not p.is_empty()]
    return Manifold.batch_boolean(parts, OpType.Add) if parts else Manifold()


def union2d(parts):
    return CrossSection.batch_boolean(parts, OpType.Add)


def revolve(pts):
    return Manifold.revolve(CrossSection([pts]), SEG)


def smooth_closed(pts, n=300):
    """Гладкий замкнутый контур через опорные точки (периодический сплайн)."""
    P = np.array(pts + [pts[0]], float)
    t = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    cs = CubicSpline(t, P, bc_type="periodic")
    tt = np.linspace(0, t[-1], n, endpoint=False)
    out = cs(tt)
    # против часовой стрелки
    area = 0.5 * np.sum(out[:, 0] * np.roll(out[:, 1], -1) - np.roll(out[:, 0], -1) * out[:, 1])
    return [tuple(p) for p in (out if area > 0 else out[::-1])]


def smooth_open(pts, n=200):
    P = np.array(pts, float)
    t = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    cs = CubicSpline(t, P)
    return [tuple(p) for p in cs(np.linspace(0, t[-1], n))]


def smoothstep(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def stroke(pts, w, taper_end=False):
    segs = []
    n = len(pts)
    for i in range(n - 1):
        k = 1.0 - (0.75 * i / (n - 1) if taper_end else 0.0)
        segs.append(CrossSection.batch_hull([CrossSection.circle(w * k / 2, 20).translate(pts[i]),
                                             CrossSection.circle(w * k / 2, 20).translate(pts[i + 1])]))
    return union2d(segs)


def stroke_var(pts, widths):
    """Лента переменной ширины: widths — ширина в каждой точке."""
    segs = [CrossSection.batch_hull([CrossSection.circle(widths[i] / 2, 24).translate(pts[i]),
                                     CrossSection.circle(widths[i + 1] / 2, 24).translate(pts[i + 1])])
            for i in range(len(pts) - 1)]
    return union2d(segs)


def spiral(center, r0, r1, a0, turns, cw, n=90):
    pts = []
    for k in range(n):
        s = k / (n - 1)
        a = a0 + (-1 if cw else 1) * 2 * math.pi * turns * s
        r = r0 + (r1 - r0) * s
        pts.append((center[0] + r * math.cos(a), center[1] + r * math.sin(a)))
    return pts


# ---------------------------------------------------------------- рисунок выреза (дуга s, высота z)
# Контуры сняты с фото (кадр 864×1152): ваза от y=118 (верх) до y=1075 (низ) = 248 мм, ось x≈430.
# Точки взяты на увеличенном фрагменте (x 180–640, y 230–900, масштаб 1,5).
PX = 248.0 / (1075 - 118)


# полуширина силуэта вазы на фото по строкам (измерено по цвету), ось x=429, низ y=1090, верх y≈75
_HW_Y = [100, 180, 260, 340, 420, 500, 580, 660, 740, 820, 900, 980, 1060]
_HW = [103, 107, 115, 125.5, 137, 151, 167.5, 184.5, 197, 199, 187, 160.5, 124.5]


def p2m(xo, yo):
    """Пиксели фото → (дуга s, высота z) в мм: угол берётся по доле от силуэта на этой высоте."""
    z = (1090 - yo) * 248.0 / 1015
    u = (xo - 429) / float(np.interp(yo, _HW_Y, _HW))
    return (float(R(z)) * math.asin(max(-0.97, min(0.97, u))), z)


def poly_mm(q):
    a = sum(q[i][0] * q[i - 1][1] - q[i - 1][0] * q[i][1] for i in range(len(q)))
    return CrossSection([q if a < 0 else q[::-1]])


def poly(pts):
    """Многоугольник из точек фото; обход приводим к положительному (иначе получится пусто)."""
    q = [p2m(*p) for p in pts]
    a = sum(q[i][0] * q[i - 1][1] - q[i - 1][0] * q[i][1] for i in range(len(q)))
    return CrossSection([q if a < 0 else q[::-1]])


def design():
    """Рисунок по фото (точки сняты на увеличенных фрагментах с сеткой).

    Вырез — «капля»: стрельчатый верх, правый край спускается и обходит круглое дно справа.
    В вырезе — бордовая лента-«шея лебедя»: широкое основание внизу слева срастается со стенкой,
    лента сужается вверх, огибает бутылку слева и наверху загибается влево крючком-завитком.
    Оба края ленты и край выреза — золото; левый край ленты ниже выреза уходит по стенке «хвостиком».
    Слева от ленты — тёмная щель, её край на стенке без канта (как на фото).
    """
    RJ = JoinType.Round

    def tidy(cs, e=0.5):        # убрать узкие перешейки и щели (иначе касания по ребру в сетке)
        o = dict(circular_segments=48)
        return cs.offset(e, RJ, **o).offset(-2 * e, RJ, **o).offset(e, RJ, **o).simplify(0.02)

    W_px = [(345, 722), (318, 682), (302, 600), (301, 500), (306, 410), (318, 325), (350, 280), (400, 262),
            (460, 272), (508, 318), (532, 400), (533, 500), (536, 585), (556, 662), (594, 740), (607, 808),
            (592, 858), (550, 886), (500, 893), (455, 877), (420, 838), (395, 795), (370, 758)]
    W = poly_mm(smooth_closed([p2m(*p) for p in W_px], n=480))
    # края ленты — от основания (ниже выреза, в стенке) до кончика завитка
    L_px = [(352, 905), (338, 870), (322, 805), (324, 742), (345, 682), (380, 622), (408, 560), (424, 490),
            (428, 440), (418, 405), (393, 386), (367, 390), (352, 410), (349, 438), (354, 460)]
    R_px = [(452, 905), (420, 838), (405, 765), (407, 700), (420, 640), (440, 580), (452, 520), (454, 468),
            (447, 418), (430, 384), (400, 362), (368, 357), (343, 370), (329, 398), (327, 432), (336, 462)]
    L = smooth_open([p2m(*p) for p in L_px], 260)
    Rr = smooth_open([p2m(*p) for p in R_px], 260)
    tip = smooth_open([Rr[-1], p2m(339, 470), p2m(348, 471), L[-1]], 12)
    T = tidy(poly_mm(Rr + tip[1:-1] + L[::-1]), 0.3)
    holes = tidy(W - T)
    holes = union2d([p for p in holes.decompose() if p.area() > 4.0])
    # кант: край выреза (без левой стенки щели), оба края ленты, «хвостик» по стенке
    no_rim = poly([(250, 488), (372, 488), (372, 780), (250, 780)])
    rim = (W.offset(GOLD_W, RJ) - W) - no_rim
    rib = (T - T.offset(-GOLD_RIB, RJ)) ^ W.offset(GOLD_W, RJ)
    tail = smooth_open([p2m(*p) for p in [(335, 718), (323, 760), (322, 805), (338, 866), (378, 915)]], 90)
    gold = tidy(rim + rib + stroke(tail, GOLD_RIB * 1.2, taper_end=True)) - holes
    gold = union2d([p for p in gold.decompose() if p.area() > 1.0]).simplify(0.02)
    return holes, gold, W


def radial(cs, d0, d1):
    """2D (s, z) → призма по радиусу: r от R(z)+d0 до R(z)+d1, s — дуга от фронта."""
    pr = cs.extrude(1.0).refine_to_length(2.0)

    def warp(v):
        v = np.asarray(v, float)
        s, z, w = v[:, 0], v[:, 1], v[:, 2]
        r = R(z)
        th = -math.pi / 2 + s / r
        rr = r + d0 + w * (d1 - d0)
        return np.stack([rr * np.cos(th), rr * np.sin(th), z], 1)
    return pr.warp_batch(warp)


# ---------------------------------------------------------------- сборка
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
        fh.write(b"bud vase".ljust(80, b" "))
        fh.write(np.uint32(len(f)).tobytes())
        fh.write(data.tobytes())


def keep(m, vmin=1.0):
    return union([p for p in m.decompose() if p.volume() > vmin])


def main():
    zs = np.linspace(0, H, 260)
    outer_solid = revolve([(0.0, 0.0)] + [(float(R(z)), float(z)) for z in zs] + [(0.0, H)])
    cavity = revolve([(0.0, FLOOR)] + [(float(R(z)) - WALL, float(z)) for z in zs if z >= FLOOR] + [(float(R(H)) - WALL, H + 5), (0.0, H + 5)])
    shell = outer_solid - cavity
    # гнездо для внутреннего сосуда на дне
    rb = max(float(RI(z)) for z in np.linspace(0, SOCKET_H + 0.5, 30)) + SOCKET_CLEAR   # по самому широкому месту сосуда у дна
    socket = (Manifold.cylinder(SOCKET_H, rb + SOCKET_T, rb + SOCKET_T, 128) - Manifold.cylinder(SOCKET_H + 2, rb, rb, 128).translate((0, 0, -1))) \
        .translate((IN_X, IN_Y, FLOOR - 0.01))
    shell = shell + socket

    holes2d, gold2d, W = design()
    cut = radial(holes2d + gold2d, -WALL - 1.0, 3.0)          # окна и кант — одной призмой (без совпадающих граней)
    gold = radial(gold2d, -WALL - 0.3, GOLD_UP)                # кант на всю толщину стенки и +0,8 мм наружу
    burgundy = keep(shell - cut)
    gold = keep(gold)

    zi = np.linspace(0, IN_PROFILE[-1][0], 180)
    inner_out = revolve([(0.0, 0.0)] + [(float(RI(z)), float(z)) for z in zi] + [(0.0, float(zi[-1]))])
    inner_cav = revolve([(0.0, IN_FLOOR)] + [(float(RI(z)) - IN_WALL, float(z)) for z in zi if z >= IN_FLOOR] +
                        [(float(RI(zi[-1])) - IN_WALL, float(zi[-1]) + 5), (0.0, float(zi[-1]) + 5)])
    inner = (inner_out - inner_cav)
    inner_placed = inner.translate((IN_X, IN_Y, FLOOR + 0.4))   # дно вазы у стенки скруглено — сосуд встаёт чуть выше

    rep = {}
    for name, m in (("outer_burgundy", burgundy), ("outer_gold", gold), ("inner_champagne", inner)):
        bb = m.bounding_box()
        rep[name] = dict(volume_cm3=round(m.volume() / 1000, 1), size_mm=[round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1), round(bb[5] - bb[2], 1)],
                         shells=len(m.decompose()), pinch_edges=pinch_edges(m), tris=m.num_tri())
    rep["зазор сосуд↔ваза, мм"] = round(inner_placed.min_gap(burgundy + gold, 6.0), 2)
    rep["горловина внешней вазы внутри, Ø мм"] = round(2 * (float(R(H)) - WALL), 1)
    rep["вода во внутреннем сосуде, мл"] = round((revolve([(0.0, IN_FLOOR)] + [(float(RI(z)) - IN_WALL, float(z)) for z in zi if IN_FLOOR <= z <= 140] + [(0.0, 140.0)])).volume() / 1000)
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    json.dump(rep, open(os.path.join(OUT, "report.json"), "w"), ensure_ascii=False, indent=1)
    write_stl(os.path.join(OUT, "outer_burgundy.stl"), burgundy)
    write_stl(os.path.join(OUT, "outer_gold.stl"), gold)
    write_stl(os.path.join(OUT, "inner_champagne.stl"), inner)
    write_stl(os.path.join(OUT, "_preview_inner.stl"), inner_placed)
    print("готово:", OUT)


if __name__ == "__main__":
    main()
