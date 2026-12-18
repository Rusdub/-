"""Ваза с лицом (vaza_lico.glb) высотой 240 мм — звёздное плетение по форме модели, лицо гладкое.
Снаружи: кончики зубцов на поверхности модели (шаг 4, глубина 2,2, шахматка через 4 мм).
Зона лица (сектор ±50° вокруг −Y, высота 70–230 мм) — без зубцов, плавный переход.
Изнутри: гладкое кольцо в 2,9 мм от поверхности, только внизу (до 30 мм) и у края (выше 215 мм) (стенка модели 7 мм — внутри просто чуть больше места, снаружи вид тот же).
Дно 1,5 мм сплошное. 3 цвета (слоты 1-3) полосами по 24 мм, мусор при смене — внутрь вазы. Запуск: python3 gen.py"""
import math, sys, numpy as np, trimesh
from shapely.geometry import Polygon
sys.path.insert(0, __file__.rsplit('/', 1)[0] + '/../../3_vazy/vaza_kally')
import gen_stl as G
from gen3 import Out, HEAD, TAIL, FIL, BX, BY
G.SYM = False
H, W = G.H, G.W
FLOOR = 1.6
COLS = [0, 1]             # слоты 1, 2
CBLOCK = 24.0             # цвет меняется каждые 24 мм
IN_LO, IN_HI = 30.0, 215.0   # гладкое кольцо изнутри только внизу (до 30) и у края (выше 215)
FACE_A, FACE_W, FZ0, FZ1 = -90.0, 50.0, 70.0, 230.0

def face_mask(pts, z):
    a = np.degrees(np.arctan2(pts[:, 1], pts[:, 0]))
    da = np.abs((a - FACE_A + 180) % 360 - 180)
    ka = np.clip((da - FACE_W) / 12.0, 0, 1)                    # 0 = лицо (гладко), 1 = звезда
    kz = max(np.clip((FZ0 - z) / 8.0, 0, 1), np.clip((z - FZ1) / 8.0, 0, 1))
    return np.maximum(ka, kz)

def star(ring, z, band):
    pts, L = G.ring_pts(ring)
    i0 = int(np.argmax(pts[:, 0])); pts = np.roll(pts, -i0, axis=0)
    n = len(pts); N = max(8, round(L / G.PITCH)); ph = 0.5 * (band % 2)
    tg = np.roll(pts, -1, 0) - np.roll(pts, 1, 0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-9
    nin = np.stack([-tg[:, 1], tg[:, 0]], 1)
    u = np.arange(n) / n * N + ph; q = u - np.floor(u)
    d = G.DEPTH * (1 - np.abs(2 * q - 1)) * face_mask(pts, z) + W / 2
    out = pts + nin * d[:, None]
    return np.vstack([out, out[:1]])

def main():
    m = trimesh.load(__file__.rsplit('/', 1)[0] + '/vaza_lico.glb', force='mesh')
    m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
    m.apply_translation(-m.bounds[0]); m.apply_scale(240 / m.extents[2])
    c = m.bounds.mean(0); m.apply_translation([-c[0], -c[1], 0])
    o = Out(); o.b.append("M104 S236 T0\nM104 S191 T1"); o.ch = 0; o.tool = 0; o.et = [0.0] * 4; o.e0 = 0.0
    top = min(m.bounds[1][2], 229.9); z = H; L = 0; prev = None   # выше 230 модель рассыпается на отдельные кончики прядей — их без опор не напечатать
    from shapely.ops import unary_union
    while z <= top - 0.05:
        o.layer(z); band = int(z // G.BAND)
        f = 900 if L < 2 else 1500; k = 1.12 if L == 0 else 1.0
        PL = G.polys(m, max(z - H / 2, 2.6))                   # низ модели скруглён: первые 2,6 мм — ровный цоколь, иначе первый слой почти пустой
        E = unary_union([Polygon(q.exterior) for p, _ in PL for q in (p.geoms if hasattr(p, 'geoms') else [p]) if q.area >= 1])
        E = E.buffer(2.0, join_style=1).buffer(-2.0, join_style=1)            # узкие карманы между прядями закрыты
        if prev is not None:                                                   # за слой контур сдвигается не больше 0,25 мм — наружу и внутрь
            E = E.union(prev.buffer(-0.25, join_style=1)).intersection(prev.buffer(0.25, join_style=1)).buffer(0)
        E = E.buffer(2.0, join_style=1).buffer(-2.0, join_style=1)
        E = unary_union([Polygon(g.exterior) for g in (E.geoms if hasattr(E, 'geoms') else [E]) if g.geom_type == 'Polygon'])   # пустоты внутри стенки не печатаем
        prev = E
        want = COLS[int(max(0.0, z - FLOOR) // CBLOCK) % len(COLS)]
        if want != o.tool:
            hs = [Polygon(h) for p, _ in PL for q in (p.geoms if hasattr(p, 'geoms') else [p]) for h in q.interiors]
            if hs:
                c = max(hs, key=lambda g: g.area).centroid
                o.et[o.tool] += o.e - o.e0; o.e0 = o.e
                G.change(o, o.tool, want, z, c.x + BX, c.y + BY, o.ch); o.tool = want; o.ch += 1
        for ext in (E.geoms if hasattr(E, 'geoms') else [E]):
            if ext.geom_type != 'Polygon' or ext.area < 1: continue
            if z <= FLOOR or ext.buffer(-3.4).is_empty:                        # дно и тонкие пряди — сплошные кольца
                d = W / 2
                while True:
                    ls = G.offset_loops(ext, d)
                    if not ls: break
                    for l in ls: G.draw(o, l, z, f, k)
                    d += W * 0.92
                continue
            G.draw(o, star(ext.exterior, z, band), z, f, k)                    # звезда снаружи (лицо — гладко)
            if IN_LO < z < IN_HI: continue
            inn = ext.buffer(-(2.55 if z <= IN_LO else min(2.55, 0.35 + 0.25 * (z - IN_HI) / H)), join_style=1)   # у края кольцо отходит от стенки постепенно
            for g in (inn.geoms if hasattr(inn, 'geoms') else [inn]):
                if g.area > 2: G.draw(o, np.array(g.exterior.coords), z, f, k)
        if L == 1: o.b.append("M106 S170")
        z = round(z + H, 3); L += 1
    o.et[o.tool] += o.e - o.e0
    t = int(o.t + 180); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.27; g = (o.e + 6.5 * o.ch) * kk
    gs = ",".join("%.2f" % (e * kk) for e in o.et[:2])
    out = __file__.rsplit('/', 1)[0] + "/vaza_lico_240_zvezda.gcode"
    with open(out, "w") as fh:
        fh.write(HEAD.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="1,2", t=0))
        fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g=gs, gt=g))
    import pickle; pickle.dump(o.pts, open("/tmp/claude-0/s/129253375569/scratchpad/face/pts.pkl", "wb"))
    print("%s: %d ч %d мин, %.1f г (%s), слоёв %d, смен %d" % (out, t // 3600, t % 3600 // 60, g, gs, o.L, o.ch))

main()
