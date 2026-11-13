"""
Ваза «Лилия» для Flashforge Creator 5 Pro — три детали, каждая печатается одним пластиком.

  * corpus  — синий PETG: амфора с тюльпанной горловиной (4 лепестка), спиральные ленты
              рельефом, ажурные окна-«линзы» (заострены сверху и снизу — печать без поддержек).
  * liner   — зелёный PLA: вставка-сосуд для воды и цветов. Проходит через горловину,
              висит на краю корпуса, сверху выходит зелёной каймой по лепесткам;
              видна сквозь ажурные окна.
  * pendant — зелёный PLA: медальон с кистью, плоская деталь, вешается на крючок.

PLA и PETG между собой почти не склеиваются, поэтому цвета не печатаются вместе:
детали соединяются механически. Ноль смен головки, ноль черновой башни.

Единицы — мм. Z вверх, фронт смотрит в −Y.
Запуск: python3 lily_vase/generate.py
"""
import json
import math
import os

import numpy as np
from manifold3d import CrossSection, Manifold, Mesh, OpType
from scipy.interpolate import PchipInterpolator

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)
SEG = 180                      # сегментов по окружности

# ---------------------------------------------------------------- профиль корпуса
# (z, наружный радиус) — силуэт амфоры с референса; наклон стенки везде ≤ 45°
PROFILE = [(0, 44.0), (6, 44.0), (7.5, 38.5), (14, 38.0), (40, 48.5), (85, 60.0),
           (118, 55.5), (150, 37.5), (170, 41.0), (186, 50.0), (200, 57.5), (214, 64.5)]
WALL = 2.0                     # стенка корпуса (5 линий по 0,4)
FLOOR = 2.4                    # дно корпуса
RIM_BASE, LOBE_H = 186.0, 22.0 # край горловины: впадины на 186, лепестки до 208
R_OUT = PchipInterpolator([p[0] for p in PROFILE], [p[1] for p in PROFILE])

# ленты: две спирали по 3 пряди
RIBBON_Z = (10.0, 182.0)
RIBBON_TURN = math.radians(200)
RIBBON_W, RIBBON_H, RIBBON_GAP = 8.0, 3.2, 10.5

# ажур: окна-линзы в поясе тулова
LATTICE_Z = (42.0, 128.0)
LENS_W, LENS_H = 8.5, 17.0
CELL_W, CELL_H = 16.0, 15.0    # шаг по дуге и по высоте (ряды со сдвигом); перемычки ≥ 4 мм

# вставка
CLEAR = 1.0                    # радиальный зазор вставка/корпус
LINER_WALL = 1.6               # 4 линии — держит воду
LINER_BOTTOM_Z = 6.0
CROWN_T = 2.4                  # толщина зелёной каймы поверх края
CROWN_OVER = 1.6               # насколько кайма выходит за наружный край корпуса

# крючок и подвеска
HOOK_Z = 176.0
PENDANT_T = 3.0


def r_in(z):
    return R_OUT(z) - WALL


def lobe_top(theta):
    """Высота края: 4 лепестка на ±45°/±135°, впадины спереди, сзади и по бокам."""
    return RIM_BASE + LOBE_H * np.abs(np.sin(2 * theta)) ** 1.6


def union(parts):
    parts = [p for p in parts if not p.is_empty()]
    return Manifold.batch_boolean(parts, OpType.Add) if parts else Manifold()


def revolve_profile(pts):
    return Manifold.revolve(CrossSection([pts]), SEG)


def mesh_arrays(m):
    mesh = m.to_mesh()
    return np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)


def polar_surface_below(fn, rmax=80.0, step=0.8, zb=-5.0):
    """Тело «всё, что ниже поверхности z = fn(x, y)» в квадрате ±rmax."""
    xs = np.arange(-rmax, rmax + 1e-9, step)
    nx = len(xs)
    GX, GY = np.meshgrid(xs, xs, indexing="ij")
    top = fn(GX, GY)
    vt = np.stack([GX.ravel(), GY.ravel(), top.ravel()], 1)
    vb = np.stack([GX.ravel(), GY.ravel(), np.full(nx * nx, zb)], 1)
    verts = np.vstack([vt, vb])
    off = nx * nx
    idx = lambda i, j: i * nx + j
    I, J = np.meshgrid(np.arange(nx - 1), np.arange(nx - 1), indexing="ij")
    a, b, c, d = idx(I, J).ravel(), idx(I + 1, J).ravel(), idx(I + 1, J + 1).ravel(), idx(I, J + 1).ravel()
    faces = [np.stack([a, b, c], 1), np.stack([a, c, d], 1),
             np.stack([a + off, c + off, b + off], 1), np.stack([a + off, d + off, c + off], 1)]
    ring = [idx(i, 0) for i in range(nx)] + [idx(nx - 1, j) for j in range(1, nx)] + \
           [idx(i, nx - 1) for i in range(nx - 2, -1, -1)] + [idx(0, j) for j in range(nx - 2, 0, -1)]
    side = []
    for k in range(len(ring)):
        p, q = ring[k], ring[(k + 1) % len(ring)]
        side += [(p, p + off, q + off), (p, q + off, q)]
    faces.append(np.array(side))
    m = Manifold(Mesh(vert_properties=verts.astype(np.float32), tri_verts=np.vstack(faces).astype(np.uint32)))
    assert m.status().name == "NoError" and m.volume() > 0
    return m


# ---------------------------------------------------------------- корпус
def rim_inner_radius(theta):
    return r_in(lobe_top(theta))


def body_cut_surface(x, y):
    """Верх корпуса: край по лепесткам, наружу скошен под 45° (на скос ложится кайма вставки)."""
    th = np.arctan2(y, x)
    r = np.hypot(x, y)
    return lobe_top(th) - np.maximum(0.0, r - rim_inner_radius(th))


def build_shell():
    zs = np.linspace(0, PROFILE[-1][0], 240)
    outer = [(0.0, 0.0)] + [(float(R_OUT(z)), float(z)) for z in zs] + [(0.0, float(zs[-1]))]
    solid = revolve_profile(outer)
    zi = np.linspace(FLOOR, PROFILE[-1][0] + 5, 240)
    inner = revolve_profile([(0.0, FLOOR)] + [(float(r_in(min(z, PROFILE[-1][0]))), float(z)) for z in zi] + [(0.0, float(zi[-1]))])
    return solid, inner


def surface_frame(theta, z):
    """Точка на наружной поверхности, нормаль и касательная вдоль образующей."""
    r = float(R_OUT(z))
    drdz = float(R_OUT.derivative()(z))
    radial = np.array([math.cos(theta), math.sin(theta), 0.0])
    p = radial * r + np.array([0, 0, z])
    meridian = radial * drdz + np.array([0, 0, 1.0])
    meridian /= np.linalg.norm(meridian)
    n = radial - meridian * np.dot(radial, meridian)
    return p, n / np.linalg.norm(n)


def sweep_ribbon(path_fn, n=260, w=RIBBON_W, h=RIBBON_H, ring=20):
    """Лента: полуэллипс вдоль кривой на поверхности. path_fn(t) -> (theta, z)."""
    rings = []
    for k in range(n):
        t = k / (n - 1)
        th, z = path_fn(t)
        p, nrm = surface_frame(th, z)
        th2, z2 = path_fn(min(1, t + 1e-3)) if t < 1 else path_fn(t)
        th1, z1 = path_fn(max(0, t - 1e-3))
        tang = surface_frame(th2, z2)[0] - surface_frame(th1, z1)[0]
        tang /= np.linalg.norm(tang)
        bi = np.cross(nrm, tang)
        bi /= np.linalg.norm(bi)
        taper = min(1.0, t / 0.06, (1 - t) / 0.06) ** 0.5    # концы лент сужаются
        ww, hh = w * (0.35 + 0.65 * taper), h * (0.3 + 0.7 * taper)
        pts = []
        for j in range(ring):
            a = 2 * math.pi * j / ring
            # верх — полуэллипс наружу, низ уходит в стену на 1,5 мм
            out = hh * math.sin(a) if math.sin(a) > 0 else 1.5 * math.sin(a)
            pts.append(p + bi * (ww / 2) * math.cos(a) + nrm * out)
        rings.append(pts)
    V = np.array([v for r_ in rings for v in r_])
    F = []
    for k in range(n - 1):
        for j in range(ring):
            a, b = k * ring + j, k * ring + (j + 1) % ring
            c, d = a + ring, b + ring
            F += [(a, c, b), (b, c, d)]
    c0, c1 = len(V), len(V) + 1
    V = np.vstack([V, np.mean(rings[0], 0), np.mean(rings[-1], 0)])
    for j in range(ring):
        F.append((c0, j, (j + 1) % ring))
        base = (n - 1) * ring
        F.append((c1, base + (j + 1) % ring, base + j))
    m = Manifold(Mesh(vert_properties=V.astype(np.float32), tri_verts=np.array(F, np.uint32)))
    if m.status().name != "NoError":
        raise RuntimeError(m.status())
    if m.volume() < 0:
        m = Manifold(Mesh(vert_properties=V.astype(np.float32), tri_verts=np.array(F, np.uint32)[:, ::-1]))
    return m


def ribbon_paths():
    """Две связки по 3 пряди, закручены на 200° снизу вверх (как на фото)."""
    paths = []
    for base in (math.radians(-25), math.radians(155)):
        for s in range(3):
            def fn(t, base=base, s=s):
                z = RIBBON_Z[0] + (RIBBON_Z[1] - RIBBON_Z[0]) * t
                r = float(R_OUT(z))
                return base + RIBBON_TURN * (t ** 1.15) + (s - 1) * RIBBON_GAP / r, z
            paths.append(fn)
    return paths


def lens_polygon(w, h, n=28):
    pts = []
    for k in range(n):
        t = 2 * math.pi * k / n
        # «линза» с острыми концами сверху и снизу: угол у вершин ~50° — печать без поддержек
        y = h / 2 * math.cos(t)
        x = w / 2 * math.sin(t) * (1 - 0.15 * math.cos(2 * t))
        pts.append((x, y))
    return pts[::-1]          # против часовой стрелки — иначе контур считается «дыркой»


def diamond_polygon(w, h):
    return [(0, h / 2), (-w / 2, 0), (0, -h / 2), (w / 2, 0)]


def radial_hole(poly, theta_c, z_c):
    """Сквозное окно: 2D-контур в координатах (дуга, высота), выдавленный по радиусу сквозь стенку."""
    cs = CrossSection([poly])
    pr = cs.extrude(16.0).translate((0, 0, -8.0))
    rref = float(R_OUT(z_c))

    def warp(v):
        v = np.asarray(v)
        u, zz, w = v[:, 0], v[:, 1], v[:, 2]
        th = theta_c + u / rref
        z = z_c + zz
        r = R_OUT(z) - WALL / 2 + w
        return np.stack([r * np.cos(th), r * np.sin(th), z], 1)
    return pr.warp_batch(warp)


def build_lattice_holes(paths):
    holes = []
    rows = int((LATTICE_Z[1] - LATTICE_Z[0]) / CELL_H) + 1
    for i in range(rows):
        z = LATTICE_Z[0] + i * CELL_H
        r = float(R_OUT(z))
        ncol = int(2 * math.pi * r / CELL_W)
        for j in range(ncol):
            th = 2 * math.pi * (j + 0.5 * (i % 2)) / ncol
            # не трогаем ленты: расстояние по дуге до ближайшей пряди
            near = False
            for fn in paths:
                tt = (z - RIBBON_Z[0]) / (RIBBON_Z[1] - RIBBON_Z[0])
                if 0 <= tt <= 1:
                    ths, _ = fn(tt)
                    d = abs((th - ths + math.pi) % (2 * math.pi) - math.pi) * r
                    if d < RIBBON_W / 2 + LENS_W / 2 + 3.0:
                        near = True
                        break
            if near:
                continue
            # край пояса — окна поменьше, чтобы узор «затухал»
            edge = min(z - LATTICE_Z[0], LATTICE_Z[1] - z)
            k = 0.65 if edge < CELL_H * 0.6 else 1.0
            holes.append(radial_hole(lens_polygon(LENS_W * k, LENS_H * k), th, z))
            # ромбики между рядами
            if i < rows - 1 and k == 1.0:
                holes.append(radial_hole(diamond_polygon(3.6, 6.0), th + (CELL_W / 2) / r, z + CELL_H / 2))
    return union(holes)


def build_hook():
    """Крючок для подвески: клин с подъёмом на конце, низ под 45°."""
    th = -math.pi / 2
    p, n = surface_frame(th, HOOK_Z)
    t = np.array([math.cos(th + math.pi / 2), math.sin(th + math.pi / 2), 0.0])
    up = np.array([0, 0, 1.0])
    P = lambda a, b, c: tuple(p + n * a + t * b + up * c)
    return Manifold.hull_points([P(-1.5, -2.2, -5.5), P(-1.5, 2.2, -5.5), P(-1.5, -2.2, 2.2), P(-1.5, 2.2, 2.2),
                                 P(4.0, -2.2, -0.5), P(4.0, 2.2, -0.5), P(4.0, -2.2, 2.2), P(4.0, 2.2, 2.2),
                                 P(5.2, -2.2, 3.8), P(5.2, 2.2, 3.8)])


# ---------------------------------------------------------------- вставка
def build_liner():
    z_waist = 150.0
    r_tube = float(r_in(z_waist)) - CLEAR
    zs = np.linspace(z_waist, RIM_BASE + LOBE_H + 8, 120)
    z_top = RIM_BASE + LOBE_H + 8
    # сплошная «пробка» по наружной форме вставки и полость внутри
    plug = revolve_profile([(0.0, LINER_BOTTOM_Z), (r_tube, LINER_BOTTOM_Z)] +
                           [(float(r_in(z)) - CLEAR, float(z)) for z in zs] + [(0.0, z_top)])
    cavity = revolve_profile([(0.0, LINER_BOTTOM_Z + 2.4), (r_tube - LINER_WALL, LINER_BOTTOM_Z + 2.4)] +
                             [(float(r_in(z)) - CLEAR - LINER_WALL, float(z)) for z in zs] + [(0.0, z_top + 5)])
    lift = 0.5                                   # зазор над скосом края корпуса
    below_top = polar_surface_below(lambda x, y: body_cut_surface(x, y) + lift + CROWN_T)
    below_rim = polar_surface_below(lambda x, y: body_cut_surface(x, y) + lift)
    zs2 = np.linspace(RIM_BASE - 6, z_top, 60)
    ring_out = revolve_profile([(0.0, zs2[0])] + [(float(R_OUT(z)) + CROWN_OVER, float(z)) for z in zs2] + [(0.0, float(zs2[-1]))])
    crown = (ring_out ^ below_top) - below_rim
    return ((plug ^ below_top) + crown) - cavity


# ---------------------------------------------------------------- подвеска
def build_pendant():
    C = CrossSection.circle
    # медальон: четырёхлистник + стрельчатая верхушка
    med = C(7.2, 64).translate((0, 6.5)) + C(7.2, 64).translate((0, -6.5)) + \
        C(7.2, 64).translate((6.5, 0)) + C(7.2, 64).translate((-6.5, 0)) + CrossSection([[(0, 21), (-6, 11), (6, 11)]])
    cut = C(3.4, 48).translate((0, 6.5)) + C(3.4, 48).translate((0, -6.5)) + C(3.4, 48).translate((6.5, 0)) + \
        C(3.4, 48).translate((-6.5, 0))
    star = CrossSection([diamond_polygon(5.0, 8.0)])
    med = med - cut - star
    loop = C(4.2, 48).translate((0, 24.5)) - C(2.9, 48).translate((0, 24.5))   # Ø5,8 — на крючок 4,4 мм
    stem = CrossSection.square((2.6, 7.0)).translate((-1.3, -19.5))
    cap = C(5.0, 48).translate((0, -24.0))
    tassel = CrossSection([[(-4.0, -26.0), (4.0, -26.0), (6.8, -50.0), (-6.8, -50.0)]])
    shape = med + loop + stem + cap + tassel
    body = shape.extrude(PENDANT_T)
    # рельеф: бортик медальона и бороздки кисти (глубина 0,8 мм)
    grooves = union([CrossSection.square((0.9, 21.0)).translate((-0.45 + x, -49.0)).extrude(1.0).translate((0, 0, PENDANT_T - 0.8))
                     for x in (-4.5, -2.25, 0, 2.25, 4.5)])
    ring_cut = (C(3.4, 48).translate((0, -24.0)) - C(2.6, 48).translate((0, -24.0))).extrude(1.0).translate((0, 0, PENDANT_T - 0.6))
    return body - grooves - ring_cut


# ---------------------------------------------------------------- проверки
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


def main():
    print("корпус…", flush=True)
    solid, inner = build_shell()
    paths = ribbon_paths()
    ribbons = union([sweep_ribbon(fn) for fn in paths])
    top_cut = polar_surface_below(body_cut_surface)
    corpus = (solid + ribbons + build_hook()) ^ top_cut
    corpus = corpus - inner
    print("ажур…", flush=True)
    corpus = corpus - build_lattice_holes(paths)
    corpus = union([p for p in corpus.decompose() if p.volume() > 5])
    print("вставка и подвеска…", flush=True)
    liner = build_liner()
    pendant = build_pendant()

    rep = {}
    for name, m in (("corpus", corpus), ("liner", liner), ("pendant", pendant)):
        bb = m.bounding_box()
        rep[name] = dict(volume_cm3=round(m.volume() / 1000, 1), area_cm2=round(m.surface_area() / 100),
                         size_mm=[round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1), round(bb[5] - bb[2], 1)],
                         shells=len(m.decompose()), pinch_edges=pinch_edges(m), tris=m.num_tri())
    rep["зазор вставка↔корпус, мм"] = round(liner.min_gap(corpus, 5.0), 2)
    water_top = RIM_BASE - 10
    r_t = float(r_in(150.0)) - CLEAR - LINER_WALL
    rep["вода во вставке до 150 мм, мл"] = round(math.pi * r_t ** 2 * (150 - LINER_BOTTOM_Z - 2.4) / 1000)
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    json.dump(rep, open(os.path.join(OUT, "report.json"), "w"), ensure_ascii=False, indent=1)

    write_stl(os.path.join(OUT, "corpus_blue_PETG.stl"), corpus)
    write_stl(os.path.join(OUT, "liner_green_PLA.stl"), liner)
    write_stl(os.path.join(OUT, "pendant_green_PLA.stl"), pendant)
    # для превью: подвеска на крючке
    th = -math.pi / 2
    p, n = surface_frame(th, HOOK_Z)
    pb = pendant.bounding_box()
    hang = pendant.translate((0, 0, -PENDANT_T / 2)).rotate((90, 0, 0)) \
        .translate((p[0], p[1] - 7.5, HOOK_Z - 24.5 - 1.0))
    write_stl(os.path.join(OUT, "_preview_pendant.stl"), hang)
    print("готово:", OUT)


if __name__ == "__main__":
    main()
