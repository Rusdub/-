"""Ваза с лицом (vaza_lico.glb) высотой 240 мм — звёздное плетение по форме модели, лицо гладкое.
Снаружи: кончики зубцов на поверхности модели (шаг 4, глубина 2,2, шахматка через 4 мм).
Зона лица (сектор ±50° вокруг −Y, высота 70–230 мм) — без зубцов, плавный переход.
Изнутри: гладкое кольцо в 2,9 мм от поверхности (стенка модели 7 мм — внутри просто чуть больше места, снаружи вид тот же).
Дно 1,5 мм сплошное. Один цвет, слот 1. Запуск: python3 gen.py"""
import math, sys, numpy as np, trimesh
from shapely.geometry import Polygon
sys.path.insert(0, __file__.rsplit('/', 1)[0] + '/../vaza_kally')
import gen_stl as G
from gen3 import Out, HEAD, TAIL, FIL, BX, BY
G.SYM = False
H, W = G.H, G.W
FLOOR = 1.6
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
    o = Out(); o.b.append("M104 S236 T0"); o.ch = 0
    top = m.bounds[1][2]; z = H; L = 0
    while z <= top - 0.05:
        o.layer(z); band = int(z // G.BAND)
        f = 900 if L < 2 else 1500; k = 1.12 if L == 0 else 1.0
        for poly, _ in G.polys(m, z - H / 2):
            for p in (poly.geoms if hasattr(poly, 'geoms') else [poly]):
                if p.area < 1: continue
                if z <= FLOOR or p.buffer(-3.4).is_empty:          # дно и тонкие пряди — сплошные кольца
                    d = W / 2
                    while True:
                        ls = G.offset_loops(p, d)
                        if not ls: break
                        for l in ls: G.draw(o, l, z, f, k)
                        d += W * 0.92
                    continue
                ext = Polygon(p.exterior)
                G.draw(o, star(ext.exterior, z, band), z, f, k)   # звезда снаружи (лицо — гладко)
                inn = ext.buffer(-2.9, join_style=1)                  # гладкое кольцо изнутри
                for g in (inn.geoms if hasattr(inn, 'geoms') else [inn]):
                    if g.area > 2: G.draw(o, np.array(g.exterior.coords), z, f, k)
        if L == 1: o.b.append("M106 S170")
        z = round(z + H, 3); L += 1
    t = int(o.t + 180); g = o.e * math.pi * (FIL / 2) ** 2 / 1000 * 1.27
    out = __file__.rsplit('/', 1)[0] + "/vaza_lico_240_zvezda.gcode"
    with open(out, "w") as fh:
        fh.write(HEAD.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="1", t=0))
        fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=0, g="%.2f" % g, gt=g))
    import pickle; pickle.dump(o.pts, open("/tmp/claude-0/s/129253375569/scratchpad/face/pts.pkl", "wb"))
    print("%s: %d ч %d мин, %.1f г, слоёв %d" % (out, t // 3600, t % 3600 // 60, g, o.L))

main()
