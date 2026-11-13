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
from manifold3d import CrossSection, Manifold, Mesh, OpType
from scipy.interpolate import CubicSpline, PchipInterpolator

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)
SEG = 256

# ---------------------------------------------------------------- внешняя ваза
# силуэт с фото: груша — широкое пузо низко (~¼ высоты), узкое горлышко ~55 % ширины пуза
PROFILE = [(0, 31.0), (5, 32.5), (27, 41.5), (58, 46.0), (84, 45.5), (116, 41.0), (158, 33.5),
           (200, 28.5), (234, 27.0), (248, 27.0)]   # 248 мм — максимум под стол 256 мм
R = PchipInterpolator([p[0] for p in PROFILE], [p[1] for p in PROFILE])
H = PROFILE[-1][0]
WALL, FLOOR = 1.6, 2.4
GOLD_W, GOLD_UP = 1.8, 0.8           # кант: ширина и насколько выступает над стенкой
TENDRIL_W = 11.0                     # S-лента (бордовая) и её золотой кант
TENDRIL_EDGE = 1.4

# ---------------------------------------------------------------- внутренний сосуд
IN_PROFILE = [(0, 15.5), (3, 17.5), (20, 21.5), (45, 22.5), (70, 20.0), (100, 14.0), (130, 9.5),
              (155, 8.0), (170, 8.2), (176, 9.2)]
RI = PchipInterpolator([p[0] for p in IN_PROFILE], [p[1] for p in IN_PROFILE])
IN_WALL, IN_FLOOR = 1.0, 1.6
IN_X, IN_Y = 10.0, -6.0              # сосуд правее центра и ближе к вырезу — как на фото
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
def design():
    # большая «капля» на всё пузо, вершина заострена (печать без поддержек)
    blob = smooth_closed([(6, 44), (28, 50), (40, 68), (42, 94), (36, 122), (25, 147), (12, 167), (-2, 180),
                          (-8, 185), (-14, 179), (-24, 160), (-32, 134), (-38, 106), (-38, 78), (-30, 57), (-14, 46)], n=420)
    W = CrossSection([blob])
    # S-образная бордовая лента: снизу слева через весь вырез вверх и в спираль (как на фото)
    # S-лента как на фото: внизу слева широкая (заполняет низ выреза, справа остаётся проём-«бутылка»
    # вокруг сосуда), кверху сужается и уходит в крюк; между крюком и краем выреза — узкий просвет
    key = [(-24.0, 38, 40.0), (-21.0, 62, 34.0), (-16.5, 86, 22.0), (-16.5, 106, 14.0), (-21.5, 122, 10.5),
           (-26.0, 134, 9.0)]
    curl = spiral((-15.0, 143.0), 12.5, 5.5, math.radians(212), 0.80, True)
    pts = [(x, z) for x, z, _ in key] + curl[1:]
    wk = [w for _, _, w in key] + list(np.linspace(8.5, 6.0, len(curl) - 1))
    # гладкая средняя линия и плавная ширина
    P = np.array(pts, float)
    t = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    tt = np.linspace(0, t[-1], 300)
    path = [tuple(p) for p in CubicSpline(t, P)(tt)]
    widths = list(np.interp(tt, t, wk))
    T = stroke_var(path, widths)
    tail = smooth_open([(-38.5, 50), (-40.0, 34), (-36.0, 20), (-27.0, 12)], 90)  # кант уходит вниз и загибается к центру
    Gtail = stroke(tail, GOLD_W, taper_end=True)
    holes = W - T.offset(TENDRIL_EDGE)
    holes = union2d([p for p in holes.decompose() if p.area() > 4.0])
    # кант одной формулой: расширенный вырез минус окна минус завиток (+ «хвостик» снаружи)
    gold = ((W.offset(GOLD_W) - holes) - T) + (Gtail - T)
    gold = union2d([p for p in gold.decompose() if p.area() > 1.0])
    keep = [holes]
    return union2d(keep), gold, W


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
    inner_placed = inner.translate((IN_X, IN_Y, FLOOR))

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
