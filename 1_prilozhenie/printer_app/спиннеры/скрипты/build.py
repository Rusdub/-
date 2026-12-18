"""Спиннер из вида спереди: рисунок и цвета как в модели, механика — как у рабочего спиннера 7.6 (печать в сборе, вверх ногами),
пробка №9. python3 build.py a K NAME"""
import sys, os, json, numpy as np
sys.path.insert(0, '/tmp/claude-0/-home-user--/ad066143-3e20-5ec4-8667-cc54b6dff996/scratchpad/tops')
sys.path.insert(0, '/tmp/claude-0/-home-user--/ad066143-3e20-5ec4-8667-cc54b6dff996/scratchpad/tops/c')
import manifold3d as mf
from scipy import ndimage as nd
from skimage import measure
import trimesh
X, K, NAME = sys.argv[1], int(sys.argv[2]), sys.argv[3]
D = float(os.environ.get('D', 28.0))        # размер спиннера, мм (как у рабочего 7.6)
SEG = 128
# --- механика рабочего спиннера 7.6
CL, T, RA, RR, Z1, R_BASE = 0.4, 3.4, 2.8, 3.6, 0.8, 7.4   # ось Ø5,6 (была 4,6 — ломалась шейка)
RHUB = 5.2
PW, PL, PH = 8.55, 12.8, 2.2                 # пробка №9
PAL = np.array([[200, 32, 40], [38, 150, 75], [242, 240, 234], [28, 28, 32]]); PN = ['красный', 'зелёный', 'белый', 'чёрный']

d = np.load(f'top_{X}_{K}.npz'); img = d['img'].astype(int); H = d['H']; N = img.shape[0]
mask = np.isfinite(H)
mask = nd.binary_closing(mask, iterations=2)
_h = nd.binary_fill_holes(mask) & ~mask; _l, _n = nd.label(_h); _s = nd.sum(_h, _l, range(1, _n + 1))
mask |= np.isin(_l, np.where(_s < 0.004 * N * N)[0] + 1)          # заливаем только мелкие дырки, сквозные окна остаются
lab_, n_ = nd.label(mask); sz = np.bincount(lab_.ravel()); sz[0] = 0; mask = lab_ == sz.argmax()
if X == 'b':                                     # куски соседних фигур, прилипшие тонким мостиком, — отрезать
    core = nd.binary_erosion(mask, iterations=8); lc, nc = nd.label(core)
    if nc > 1:
        sc_ = np.bincount(lc.ravel()); sc_[0] = 0; mask &= nd.binary_dilation(lc == sc_.argmax(), iterations=10)
        lab_, n_ = nd.label(mask); sz = np.bincount(lab_.ravel()); sz[0] = 0; mask = lab_ == sz.argmax()
ys, xs = np.nonzero(mask); ext = max(np.ptp(xs), np.ptp(ys)) + 1
mpp = D / ext                                   # мм на пиксель
cx, cy = N / 2, N / 2                            # центр вращения — центр кнопки (центр картинки = центр модели)
# центр кнопки точнее: центр масс самой высокой части около центра
Hc = np.where(mask, H, -np.inf); rr = np.hypot(*np.meshgrid(np.arange(N) - N / 2, np.arange(N) - N / 2, indexing='ij'))
near = (rr < 0.18 * ext) & mask
if near.any():
    top = near & (Hc > np.percentile(Hc[near], 70)); cy, cx = nd.center_of_mass(top)
# --- цвета: 4 катушки
r, g, b = img[..., 0], img[..., 1], img[..., 2]; mx = img.max(-1); ch = mx - img.min(-1)
L = np.where(mx > 110, 2, 3)
L = np.where((r > g * 1.6) & (r > b * 1.4) & (ch > 40), 0, L)
L = np.where((g > r * 1.3) & (g > b * 1.1) & (ch > 18), 1, L)
if X == 'b':                                    # цвета катушек по оттенку (свои у каждой фигуры, до 4)
    ALL = {'красный': (200, 32, 40), 'зелёный': (38, 150, 75), 'белый': (242, 240, 234), 'чёрный': (28, 28, 32),
           'фиолетовый': (110, 50, 160), 'жёлтый': (235, 185, 20), 'коричневый': (140, 80, 50), 'голубой': (90, 170, 225)}
    f = img.astype(float) / 255; mxv = f.max(-1); mnv = f.min(-1); sat = np.where(mxv > 0, (mxv - mnv) / np.maximum(mxv, 1e-6), 0)
    rr_, gg_, bb_ = f[..., 0], f[..., 1], f[..., 2]; dl = np.maximum(mxv - mnv, 1e-6)
    hue = np.where(mxv == rr_, ((gg_ - bb_) / dl) % 6, np.where(mxv == gg_, (bb_ - rr_) / dl + 2, (rr_ - gg_) / dl + 4)) * 60
    name = np.full(mask.shape, 'чёрный', dtype=object)
    name[(sat < 0.22) & (mxv > 0.5)] = 'белый'
    col_ = (sat >= 0.22) & (mxv > 0.12)
    name[col_ & ((hue < 14) | (hue >= 335))] = 'красный'
    name[col_ & (hue >= 14) & (hue < 38) & (mxv < 0.75)] = 'коричневый'
    name[col_ & (hue >= 14) & (hue < 38) & (mxv >= 0.75)] = 'жёлтый'
    name[col_ & (hue >= 38) & (hue < 75)] = 'жёлтый'
    name[col_ & (hue >= 75) & (hue < 170)] = 'зелёный'
    name[col_ & (hue >= 170) & (hue < 250)] = 'голубой'
    name[col_ & (hue >= 250) & (hue < 335)] = 'фиолетовый'
    cnt = {k: int((name[mask] == k).sum()) for k in ALL}
    use = [k for k in sorted(cnt, key=lambda k: -cnt[k]) if cnt[k] > 0.004 * mask.sum()][:4]
    PAL = np.array([ALL[k] for k in use] + [(0, 0, 0)] * (4 - len(use))); PN = use + ['-'] * (4 - len(use))
    L = np.zeros(mask.shape, int)
    for i, k in enumerate(use): L[name == k] = i
    oth = mask & ~np.isin(name, use)                 # редкие оттенки — к ближайшему по цвету из выбранных
    if oth.any(): L[oth] = ((img[oth].astype(float)[:, None] - PAL[None, :len(use)]) ** 2).sum(-1).argmin(1)
oh = np.stack([nd.uniform_filter((L == i).astype(np.float32), 5) for i in range(4)], -1); L = oh.argmax(-1)
# мелкие пятна (< 0,5 мм²) — в цвет соседей
amin = 0.5 / mpp ** 2
for _ in range(4):
    changed = False
    for c in range(4):
        lb, n = nd.label((L == c) & mask); s = nd.sum(np.ones_like(lb), lb, range(1, n + 1))
        for i in np.where(s < amin)[0] + 1:
            reg = lb == i; ring = nd.binary_dilation(reg, iterations=2) & ~reg & mask
            if ring.any(): L[reg] = np.bincount(L[ring], minlength=4).argmax(); changed = True
    if not changed: break
# полоски уже 0,6 мм (тени по краям) — в цвет ближайшего соседа
k6 = max(1, int(round(0.3 / mpp))); disk = np.hypot(*np.mgrid[-k6:k6 + 1, -k6:k6 + 1]) <= k6
keep = np.zeros_like(mask)
for c in range(4):
    Lc = (L == c) & mask; keep |= nd.binary_opening(Lc, disk)
thin = mask & ~keep
if thin.any() and keep.any():
    _, (iy, ix) = nd.distance_transform_edt(~keep, return_indices=True); L[thin] = L[iy[thin], ix[thin]]
area = np.bincount(L[mask], minlength=4) / mask.sum()
if X == 'b':
    yy_, xx_ = np.mgrid[:N, :N]; rad = np.hypot(yy_ - cy, xx_ - cx); Rm = rad[mask].max()
    for c in range(4):                           # чужой цвет с краю (кусок соседа) — убрать из фигуры
        if 0 < area[c] < 0.03 and np.median(rad[mask & (L == c)]) > 0.55 * Rm: mask &= L != c
    if 'часы' in NAME:                           # часы круглые: всё за зубцами шестерни — от соседей
        cov = np.array([mask[(rad >= q) & (rad < q + 2)].mean() for q in range(0, int(Rm), 2)])
        rcut = (np.where(cov > 0.5)[0].max() + 2) * 2; mask &= rad <= rcut
        body_ = nd.binary_dilation(nd.binary_erosion(nd.binary_fill_holes(mask), iterations=13), iterations=13)
        mask &= nd.binary_dilation(body_, iterations=12)
    lab_, n_ = nd.label(mask); sz = np.bincount(lab_.ravel()); sz[0] = 0; mask = lab_ == sz.argmax()
    area = np.bincount(L[mask], minlength=4) / mask.sum()
# кнопка: цвет в центре
bcol = np.bincount(L[(rr < 0.06 * ext) & mask].ravel() if False else L[np.hypot(*np.meshgrid(np.arange(N) - cy, np.arange(N) - cx, indexing='ij')) < 0.05 * ext], minlength=4).argmax()
# одноцветный (чёрная воронка): рисунок — рельефом: канавки 0,6 мм на лицевой стороне
relief = None
if area.max() > 0.85:
    from scipy.ndimage import gaussian_filter
    Hs = np.where(mask, H, np.nan); loc = nd.maximum_filter(np.nan_to_num(Hs, nan=-1e9), size=int(1.5 / mpp))
    dep = (loc - np.nan_to_num(Hs, nan=-1e9)) * (mpp / d['s'])    # мм
    relief = mask & (dep > 0.35) & (rr > 0.2 * ext)
    relief = nd.binary_opening(relief, iterations=2)

def to_cs(m):
    """маска → сечение в мм (центр вращения в 0, ось Y вверх)."""
    ms = np.pad(m, 2).astype(float); polys = []
    for c in measure.find_contours(ms, 0.5):
        c = measure.approximate_polygon(c, 0.6)
        if len(c) < 4: continue
        x = (c[:, 1] - 2 - cx) * mpp; y = -(c[:, 0] - 2 - cy) * mpp
        polys.append(np.c_[x, y])
    if not polys: return mf.CrossSection()
    return mf.CrossSection(polys, mf.FillRule.EvenOdd)

def circ(rad, n=96):
    u = np.linspace(0, 2 * np.pi, n, endpoint=False); return mf.CrossSection([np.c_[rad * np.cos(u), rad * np.sin(u)]])

outline = to_cs(mask).offset(0.0, mf.JoinType.Round) + circ(RHUB)
# ось, поясок, колокол, пробка (как в 7.6; печать: лицо спиннера на столе, пробка сверху)
z_fl = T + 0.5; z_rim = z_fl + (R_BASE - RA); z_top = z_rim + 1.2
axle = [(0.0, 0.0), (RA - 0.4, 0.0), (RA, 0.4), (RA, Z1), (RR, Z1 + (RR - RA)), (RA, Z1 + 2 * (RR - RA)), (RA, z_fl), (R_BASE, z_rim), (R_BASE, z_top), (0.0, z_top)]
stand = mf.Manifold.revolve(mf.CrossSection([np.array(axle)]), SEG)
def oval(w, l, n=96):
    u = np.linspace(0, 2 * np.pi, n, endpoint=False); return mf.CrossSection([np.c_[l / 2 * np.cos(u), w / 2 * np.sin(u)]])
plug = mf.Manifold.batch_hull([oval(PW, PL).extrude(PH - 0.4).translate((0, 0, z_top - 0.01)), oval(PW - 0.8, PL - 0.8).extrude(0.01).translate((0, 0, z_top + PH - 0.01))])
stand = stand + plug
bore_prof = [(0.0, -1.0)] + [p for p in axle if p[1] <= T + 0.4][1:] + [(RA, T + 1.0), (0.0, T + 1.0)]
bore_prof[1] = (RA - 0.4, -1.0)
bore = mf.Manifold.revolve(mf.CrossSection([np.array(bore_prof)]).offset(CL, mf.JoinType.Round, 2.0, 48), SEG)
bore = bore + mf.Manifold.revolve(mf.CrossSection([np.array([(0, -0.5), (RA + 1.0, -0.5), (RA + 1.0, 0.0), (RA + 0.4, 0.6), (0, 0.6)])]), SEG)
body = outline.extrude(T)
# цветные столбики по рисунку (лицо на столе: картинку зеркалим по X, чтобы стоя смотрелась как в модели)
order = list(np.argsort(-area))
parts = []; used = mf.Manifold()
ringcol = circ(RA + CL + 0.9)                              # кольцо вокруг оси — цвет кнопки (кнопка = торец оси + кольцо)
for i, c in enumerate(order):
    if area[c] == 0 and c != bcol: continue
    m = to_cs((L == c) & mask)
    m = mf.CrossSection.compose([m]) if False else m
    if c == bcol: m = m + ringcol
    else: m = m - ringcol
    reg = (body ^ m.offset(0.02, mf.JoinType.Round).extrude(T)) - used if i < len(order) - 1 else body - used
    reg = reg - bore
    if reg.volume() > 0.05: parts.append((PN[c], c, reg)); used = used + reg
# остаток (щели между контурами) — к основному цвету
rest = body - bore - used
if rest.volume() > 1e-3:
    j = [k for k, p in enumerate(parts) if p[1] == order[0]][0]; parts[j] = (parts[j][0], parts[j][1], parts[j][2] + rest)
if relief is not None:                                      # канавки рисунка: 0,6 мм с лица (лицо на столе)
    gro = to_cs(relief).extrude(0.6).translate((0, 0, -0.01))
    parts = [(n, c, p - gro) for n, c, p in parts]
# зеркало X: при печати лицо вниз
mir = lambda m: m.mirror((1, 0, 0))
parts = [(n, c, mir(p)) for n, c, p in parts]
rotor = mf.Manifold.batch_boolean([p for _, _, p in parts], mf.OpType.Add)
# --- проверки механики (как в 7.6)
def gap(a, bm):
    g = 1e9
    for ang in range(0, 360, 15): g = min(g, a.rotate((0, 0, float(ang))).min_gap(bm, 1.0))
    return g
g = gap(rotor, stand)
held = rotor.translate((0, 0, 1.0)).min_gap(stand, 0.5) < 1e-3 and rotor.translate((0, 0, -1.0)).min_gap(stand, 0.5) < 1e-3
ok_gap = g >= CL * 0.85
bodies = len([p for p in rotor.decompose() if p.volume() > 0.01])
print(f'{NAME}: {D:.0f} мм, цвета {[PN[c] for c in order if area[c] > 0]}, кнопка {PN[bcol]}, зазор ротор↔ось {g:.2f} мм {"✓" if ok_gap else "✗"}, '
      f'ротор не снимается {"✓" if held else "✗"}, тел ротора {bodies}, рельеф {"да" if relief is not None else "нет"}')
# --- экспорт: печать (как лежит на столе) и вид стоя
def mesh(m, col):
    me = m.to_mesh(); v = np.asarray(me.vert_properties)[:, :3].astype(float); f = np.asarray(me.tri_verts)
    return v, f, col
pr = [('подставка_' + PN[bcol], *mesh(stand, PAL[bcol]))] + [(f'ротор_{n}', *mesh(p, PAL[c])) for n, c, p in parts]
def write(items, path, stand_up=False):
    sc = trimesh.Scene()
    for n, v, f, col in items:
        if stand_up: v = np.c_[v[:, 0], v[:, 1], z_top + PH - v[:, 2]]; f = f[:, ::-1]
        w = np.c_[v[:, 0], v[:, 2], -v[:, 1]]
        sc.add_geometry(trimesh.Trimesh(w, f, vertex_colors=np.c_[np.tile(col, (len(v), 1)), np.full(len(v), 255)].astype(np.uint8), process=False), n)
    sc.export(path)
os.makedirs('out', exist_ok=True); os.makedirs('view', exist_ok=True)
write(pr, f'out/{NAME}.glb'); write(pr, f'view/{NAME}_стоя.glb', True)
json.dump(dict(name=NAME, gap=g, held=bool(held), bodies=bodies, colors=[PN[c] for c in order if area[c] > 0], button=PN[bcol], height=z_top + PH), open(f'out/{NAME}.json', 'w'), ensure_ascii=False)
