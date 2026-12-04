"""Оригинальная модель без переделки формы и цвета: масштаб 25 мм с пробкой, низ закрыт, пробка №9 под основанием.
python3 faithful.py K"""
import sys, os, json
import numpy as np
import trimesh
from PIL import Image

K = int(sys.argv[1]); HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = ['козёл', 'кот', 'пингвин', 'снеговик', 'дед_мороз']
TOTAL, PH, PW, PL, PEN = 25.0, 2.2, 8.55, 12.8, 0.5        # высота, пробка №9, заход пробки в основание
d = np.load(os.path.join(HERE, 'mesh.npz')); fig = np.load(os.path.join(HERE, 'fig.npy'))
f = d['f'][fig == K]; used = np.unique(f); remap = -np.ones(len(d['v']), int); remap[used] = np.arange(len(used))
V = d['v'][used].astype(np.float64); UV = d['uv'][used].astype(np.float64); F = remap[f]
P = np.c_[V[:, 2], -V[:, 0], V[:, 1]]
s = (TOTAL - PH) / np.ptp(P[:, 2]); P = (P - [0, 0, P[:, 2].min()]) * s; P[:, 2] += PH

# --- текстура: вырезать из общего атласа только свой кусок
tex = Image.open(os.path.join(HERE, 'color.png')).convert('RGB'); tw, th = tex.size
u0, v0 = UV.min(0); u1, v1 = UV.max(0)                    # trimesh: v снизу вверх
x0, x1 = int(np.floor(u0 * tw)) - 4, int(np.ceil(u1 * tw)) + 4
y0, y1 = int(np.floor((1 - v1) * th)) - 4, int(np.ceil((1 - v0) * th)) + 4
x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, tw), min(y1, th)
crop = tex.crop((x0, y0, x1, y1)); cw, ch = crop.size
UVc = np.c_[(UV[:, 0] * tw - x0) / cw, 1 - ((1 - UV[:, 1]) * th - y0) / ch]
texa = np.asarray(crop)
# --- текстура → ровно 4 катушки (красный, зелёный, белый, чёрный); освещение из текстуры убрать
PAL4 = np.array([[200, 32, 40], [38, 150, 75], [242, 240, 234], [28, 28, 32]], np.uint8)
from scipy import ndimage as nd
a = texa.astype(np.int32); r, g, b = a[..., 0], a[..., 1], a[..., 2]
mx = a.max(-1); chroma = mx - a.min(-1)
lab4 = np.where(mx > 75, 2, 3)                                       # серое: белый / чёрный
lab4 = np.where((r > g * 1.6) & (r > b * 1.4) & (chroma > 40), 0, lab4)   # красный
lab4 = np.where((g > r * 1.3) & (g > b * 1.1) & (chroma > 18), 1, lab4)   # зелёный
oh = np.stack([nd.uniform_filter((lab4 == i).astype(np.float32), 7) for i in range(4)], -1)
lab4 = oh.argmax(-1)                                                 # без крапинок
texa = PAL4[lab4]; crop = Image.fromarray(texa)

# --- закрыть открытые края (низ основания): веер от центра петли
m = trimesh.Trimesh(P, F, process=False)
mm = trimesh.Trimesh(P, F, process=True)                    # склейка по позиции для поиска краёв
from trimesh.grouping import group_rows
e = mm.edges_sorted; b = e[group_rows(e, require_count=1)]
# петли по склеенным вершинам → новые треугольники в индексах склеенной сетки
newP, newF, newUV = [P], [F], [UVc]
if len(b):
    import networkx as nx
    G = nx.Graph(); G.add_edges_from(b)
    off = len(P); extra_p, extra_uv, extra_f = [], [], []
    # исходный индекс для каждой склеенной вершины
    tree = trimesh.proximity.cKDTree(P);
    for comp in nx.connected_components(G):
        sub = G.subgraph(comp)
        try: cyc = [u for u, _ in nx.find_cycle(sub)]
        except Exception: continue
        if len(cyc) < 3: continue
        if mm.vertices[cyc][:, 2].min() > PH + 0.5: continue          # закрываем только низ
        pts = mm.vertices[cyc]; _, oi = tree.query(pts)
        print('  петля', len(cyc), 'рёбер, высота', pts[:, 2].min().round(2), '…', pts[:, 2].max().round(2))
        c = pts.mean(0); ci = off + len(extra_p); extra_p.append(c); extra_uv.append(UVc[oi].mean(0))
        # ориентация: нормаль вниз, если петля внизу
        for a, bb in zip(oi, np.roll(oi, -1)):
            extra_f.append([ci, a, bb])
    if extra_p:
        ef = np.array(extra_f); ep = np.array(extra_p)
        allP = np.vstack([P, ep])
        n = np.cross(allP[ef[:, 1]] - allP[ef[:, 0]], allP[ef[:, 2]] - allP[ef[:, 0]])
        # крышки снизу смотрят вниз
        if (n[:, 2].sum() > 0) == (ep[:, 2].mean() < P[:, 2].min() + 1.0): ef = ef[:, [0, 2, 1]]
        newP.append(ep); newF.append(ef); newUV.append(np.array(extra_uv))
P2 = np.vstack(newP); F2 = np.vstack(newF); UV2 = np.vstack(newUV)
print(NAMES[K], 'открытых рёбер было', len(b), 'петель закрыто', len(newP) - 1 and len(newP[1]))

# --- пробка №9: под центром тяжести, но внутри подошвы
body = trimesh.Trimesh(P2, F2, process=False)
foot = P2[P2[:, 2] < PH + 1.2][:, :2]
cm = body.center_mass[:2] if body.is_volume else P2[:, :2].mean(0)
from scipy.spatial import ConvexHull, Delaunay
hull = Delaunay(foot[ConvexHull(foot).vertices])
th_ = np.linspace(0, 2 * np.pi, 96, endpoint=False)
def oval_ok(c): return (hull.find_simplex(c + np.c_[PL / 2 * np.cos(th_), PW / 2 * np.sin(th_)]) >= 0).all()
c = cm.copy()
if not oval_ok(c):
    fc = foot.mean(0)
    for t in np.linspace(0, 1, 41):
        c = cm + (fc - cm) * t
        if oval_ok(c): break
print('пробка: центр тяжести', cm.round(2), 'пробка', c.round(2), 'внутри подошвы', oval_ok(c), 'подошва', np.ptp(foot, 0).round(1))
def ring(z, dw):
    return np.c_[c[0] + (PL - dw) / 2 * np.cos(th_), c[1] + (PW - dw) / 2 * np.sin(th_), np.full(len(th_), z)]
levels = [(0.0, 0.8), (0.4, 0.0), (PH + PEN, 0.0)]           # фаска 0,4 у стола
rp = np.vstack([ring(z, dw) for z, dw in levels]); n = len(th_)
pf = []
for L in range(len(levels) - 1):
    for i in range(n):
        a, b2 = L * n + i, L * n + (i + 1) % n
        pf += [[a, b2, b2 + n], [a, b2 + n, a + n]]
rp = np.vstack([rp, [[c[0], c[1], 0.0], [c[0], c[1], PH + PEN]]]); cb, ct = len(rp) - 2, len(rp) - 1
for i in range(n):
    pf.append([cb, (i + 1) % n, i]); top = (len(levels) - 1) * n
    pf.append([ct, top + i, top + (i + 1) % n])
plug = trimesh.Trimesh(rp, np.array(pf), process=False); trimesh.repair.fix_normals(plug)
# цвет пробки — цвет подошвы
fu = UV2[P2[:, 2] < PH + 0.5]
pix = texa[np.clip(((1 - fu[:, 1]) * ch).astype(int), 0, ch - 1), np.clip((fu[:, 0] * cw).astype(int), 0, cw - 1)]
pc = PAL4[np.bincount(np.argmin(((pix[:, None, :].astype(int) - PAL4[None].astype(int)) ** 2).sum(-1), 1), minlength=4).argmax()]
print('цвет пробки', pc)

# --- нависания исходной формы (для честного отчёта): площадь граней круче 45° вниз, не у стола
fn = body.face_normals; area = body.area_faces; zc = body.triangles_center[:, 2]
over = (fn[:, 2] < -np.cos(np.radians(45))) & (zc > PH + 0.3)
info = dict(name=NAMES[K], size=np.ptp(np.vstack([P2, rp]), 0).round(1).tolist(), overhang_mm2=round(float(area[over].sum()), 1),
            overhang_pct=round(float(area[over].sum() / area.sum() * 100), 1), watertight=bool(trimesh.Trimesh(P2, F2).is_watertight))
print(info)

# --- экспорт glTF (Y вверх)
yup = lambda X: np.c_[X[:, 0], X[:, 2], -X[:, 1]]
small = crop.resize((max(cw // 2, 1), max(ch // 2, 1)), Image.NEAREST)
mat = trimesh.visual.material.PBRMaterial(baseColorTexture=small, metallicFactor=0.0, roughnessFactor=0.8)
fig_m = trimesh.Trimesh(yup(P2), F2, visual=trimesh.visual.TextureVisuals(uv=UV2, material=mat), process=False)
pm = trimesh.visual.material.PBRMaterial(baseColorFactor=np.r_[pc, 255], metallicFactor=0.0, roughnessFactor=0.8)
plug_m = trimesh.Trimesh(yup(plug.vertices), plug.faces, visual=trimesh.visual.TextureVisuals(uv=np.zeros((len(plug.vertices), 2)), material=pm), process=False)
sc = trimesh.Scene(); sc.add_geometry(fig_m, 'фигурка'); sc.add_geometry(plug_m, 'пробка_9')
os.makedirs(os.path.join(HERE, 'orig'), exist_ok=True)
out = os.path.join(HERE, 'orig', f'{K + 1:02d}_{NAMES[K]}.glb'); sc.export(out)
json.dump(info, open(os.path.join(HERE, f'orig{K}.json'), 'w'), ensure_ascii=False)
print('→', out, os.path.getsize(out) // 1024, 'КБ')
