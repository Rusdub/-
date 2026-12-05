"""Набор 2, чистовая: рисунок как в модели (без крапа, теней и обрывков соседей), гладкие контуры, детали не тоньше 0,5 мм.
Механика — как у рабочего спиннера 7.6, пробка №9. python3 build_b.py K NAME"""
import sys, os, json, numpy as np
import manifold3d as mf
from scipy import ndimage as nd
from skimage import measure, morphology, draw
from PIL import Image, ImageDraw, ImageFont
import trimesh
K, NAME = int(sys.argv[1]), sys.argv[2]
D = float(os.environ.get('D', 28.0)); SEG = 128
PICD = float(os.environ.get('PICD', D))   # рисунок разбирается на этом размере, потом просто уменьшается до D — вид как у образца
CL, T, RA, RR, Z1, R_BASE = 0.55, float(os.environ.get("T", 3.4)), 3.1, 3.9, 0.8, 7.4   # после пробы: ось Ø5,6 ломалась у фланца, зазор 0,4 забивался нитками — ось Ø6,2, зазор 0,55
LIFT = float(os.environ.get('LIFT', 0))   # шейка оси выше: крутилка дальше от крышки, пальцы пролезают   # ось Ø5,6 (была 4,6 — ломалась шейка)
RHUB = 5.8
PW, PL, PH = 8.55, 12.8, 2.2
ALL = {'красный': (200, 32, 40), 'зелёный': (38, 150, 75), 'белый': (242, 240, 234), 'чёрный': (28, 28, 32),
       'фиолетовый': (110, 50, 160), 'жёлтый': (235, 185, 20), 'коричневый': (150, 85, 50), 'голубой': (90, 170, 225)}
CFG = {'пряник': ['коричневый', 'белый', 'зелёный'], 'кристалл': ['голубой', 'белый'], 'сюрикен': ['зелёный', 'красный'],
       'рога_вихрь': ['фиолетовый', 'красный'], 'часы': ['фиолетовый', 'жёлтый', 'чёрный'], 'леденцы': ['красный', 'белый'],
       # набор 1
       'остролист': ['зелёный', 'белый', 'красный'], 'ёлка': ['красный', 'зелёный', 'белый'], 'звезда': ['белый', 'красный', 'чёрный'],
       'воронка': ['чёрный', 'зелёный'], 'баран': ['белый', 'чёрный', 'красный'], 'снежинка': ['белый', 'чёрный', 'красный'],
       'бант': ['зелёный', 'белый'], 'леденец': ['красный', 'белый', 'чёрный']}
X = os.environ.get('SET', 'b')
kind = [k for k in CFG if k == NAME.split('_', 1)[1]][0]; use = CFG[kind]
PN = use + ['-'] * (4 - len(use)); PAL = np.array([ALL[k] for k in use] + [(0, 0, 0)] * (4 - len(use)))

d = np.load(f'top_{X}_{K}.npz'); img = d['img'].astype(float); H = d['H']; N = img.shape[0]
raw = np.isfinite(H)
# --- крап (тёмные точки текстуры) → медиана соседей
med = np.stack([nd.median_filter(img[..., c], 7) for c in range(3)], -1)
dark = img.max(-1) < 0.7 * med.max(-1)
img = np.where(dark[..., None], med, img)
img = np.stack([nd.median_filter(img[..., c], 3) for c in range(3)], -1)
f = img / 255; mxv = f.max(-1); mnv = f.min(-1); dl = np.maximum(mxv - mnv, 1e-6)
sat = np.where(mxv > 0, dl / np.maximum(mxv, 1e-6), 0)
rr_, gg_, bb_ = f[..., 0], f[..., 1], f[..., 2]
hue = np.where(mxv == rr_, ((gg_ - bb_) / dl) % 6, np.where(mxv == gg_, (bb_ - rr_) / dl + 2, (rr_ - gg_) / dl + 4)) * 60
name = np.full(raw.shape, 'чёрный', dtype=object)
name[(sat < 0.25) & (mxv > 0.55)] = 'белый'
col_ = (sat >= 0.25) & (mxv > 0.12)
name[col_ & ((hue < 14) | (hue >= 335))] = 'красный'
name[col_ & (hue >= 14) & (hue < 40) & (mxv < 0.8)] = 'коричневый'
name[col_ & (hue >= 14) & (hue < 40) & (mxv >= 0.8)] = 'жёлтый'
name[col_ & (hue >= 40) & (hue < 75)] = 'жёлтый'
name[col_ & (hue >= 75) & (hue < 170)] = 'зелёный'
name[col_ & (hue >= 170) & (hue < 250)] = 'голубой'
name[col_ & (hue >= 250) & (hue < 335)] = 'фиолетовый'
if kind == 'пряник':
    name[np.isin(name, ['жёлтый', 'красный'])] = 'коричневый'
if kind == 'часы':
    name[raw & (name == 'чёрный')] = '?'                           # чёрное на модели — крап и тени; цифры рисуются ниже
if kind == 'кристалл':
    name[raw] = 'голубой'                                   # грани — отдельно, ниже
# --- силуэт: без кусков соседей (чужой яркий цвет), без мостиков
alien = raw & np.isin(name, list(ALL)) & ~np.isin(name, use + ['чёрный', 'белый', '?']) & (sat > 0.35)
mask = raw & ~nd.binary_dilation(alien, iterations=2)
mask = nd.binary_closing(mask, iterations=2)
_h = nd.binary_fill_holes(mask) & ~mask; _l, _n = nd.label(_h); _s = nd.sum(_h, _l, range(1, _n + 1))
mask |= np.isin(_l, np.where(_s < 0.004 * N * N)[0] + 1)
core = nd.binary_erosion(mask, iterations=6); lc, nc = nd.label(core)
if nc > 1:
    sc_ = np.bincount(lc.ravel()); sc_[0] = 0; mask &= nd.binary_dilation(np.isin(lc, np.where(sc_ > 0.06 * sc_.max())[0]), iterations=9)
lab_, n_ = nd.label(mask); sz = np.bincount(lab_.ravel()); sz[0] = 0; mask = lab_ == sz.argmax()
ys, xs = np.nonzero(mask); ext = max(np.ptp(xs), np.ptp(ys)) + 1; mpp = PICD / ext
px = lambda mm: max(1, int(round(mm / mpp)))
# центр вращения — центр кнопки (верх около центра)
cy, cx = N / 2, N / 2
Hc = np.where(mask, H, -np.inf); rr = np.hypot(*np.meshgrid(np.arange(N) - N / 2, np.arange(N) - N / 2, indexing='ij'))
near = (rr < 0.18 * ext) & mask
if near.any():
    top = near & (Hc > np.percentile(Hc[near], 70)); cy, cx = nd.center_of_mass(top)
yy, xx = np.mgrid[:N, :N]; rad = np.hypot(yy - cy, xx - cx)

# --- часы: ровная шестерня по контуру модели (эллипс + зубцы 0,6 мм)
if kind == 'часы':
    Rm = rad[mask].max()
    cov = np.array([mask[(rad >= q) & (rad < q + 2)].mean() for q in range(0, int(Rm), 2)])
    rcut = (np.where(cov > 0.5)[0].max() + 2) * 2; m2 = mask & (rad <= rcut)
    m2 = nd.binary_fill_holes(m2); m2 = nd.binary_opening(m2, iterations=14)
    lb, _ = nd.label(m2); s2 = np.bincount(lb.ravel()); s2[0] = 0; m2 = lb == s2.argmax()
    rp = measure.regionprops(m2.astype(int))[0]
    ey, ex = rp.centroid; ea, eb = rp.axis_major_length / 2, rp.axis_minor_length / 2
    eth = np.pi / 2 - rp.orientation                       # угол большой оси от оси x (x вправо, y вниз)
    if True:                                               # проверка: точка на большой оси лежит в маске
        tx, ty = int(ex + 0.9 * ea * np.cos(eth)), int(ey + 0.9 * ea * np.sin(eth))
        if not m2[np.clip(ty, 0, N - 1), np.clip(tx, 0, N - 1)]: eth = -eth
    xr = (xx - ex) * np.cos(eth) + (yy - ey) * np.sin(eth); yr = -(xx - ex) * np.sin(eth) + (yy - ey) * np.cos(eth)
    q = np.hypot(xr / ea, yr / eb)                         # 1 = контур эллипса
    th = np.arctan2(yr / eb, xr / ea); NT = 44
    tooth = (np.cos(th * NT) > 0) * px(0.6) / ((ea + eb) / 2)
    outer = q <= 1 - px(0.3) / ((ea + eb) / 2) + tooth
    win = (q < 0.9) & ~mask                                 # окна между цветочками — сквозь них на модели темно: заливаем чёрным
    mask = (mask & (q < 0.97)) | (outer & (q >= 0.85)) | win
    name[outer & (q >= 0.85) & ~raw] = 'фиолетовый'; name[win] = 'чёрный'
    lab_, n_ = nd.label(mask); sz = np.bincount(lab_.ravel()); sz[0] = 0; mask = lab_ == sz.argmax()

# --- цвета: только катушки фигуры; тени/прочее — цвет соседа
L = np.full(raw.shape, -1, int)
for i, k in enumerate(use): L[name == k] = i
known = (L >= 0) & mask
_, (iy, ix) = nd.distance_transform_edt(~known, return_indices=True); L = L[iy, ix]
# грани кристалла: светлые рёбра текстуры → линии 0,5 мм
if kind == 'кристалл':
    Hf = np.nan_to_num(np.where(raw, H, np.nan), nan=np.nanmin(np.where(raw, H, np.nan))); Hf = nd.median_filter(Hf, 5)
    Hs = nd.gaussian_filter(Hf, 1.5) / d['s']; gy, gx = np.gradient(Hs)
    cur = np.sqrt(np.gradient(gx, axis=1) ** 2 + np.gradient(gy, axis=0) ** 2 + 2 * np.gradient(gx, axis=0) ** 2)
    Rm_ = rad[mask].max(); flat = (cur < 0.05 + 0.13 * (rad / Rm_) ** 2) & mask; lf, nf = nd.label(flat); sf = np.bincount(lf.ravel()); sf[0] = 0
    big = np.isin(lf, np.where(sf > 1.2 / mpp ** 2)[0])              # грани (плоские куски > 1,2 мм²)
    big = nd.binary_opening(big, morphology.disk(2))
    edge = mask & ~big & nd.binary_erosion(mask, iterations=px(0.9))
    sk = morphology.skeletonize(edge); sk = morphology.remove_small_objects(sk, max_size=px(0.8), connectivity=2)
    lines = nd.binary_dilation(sk, morphology.disk(px(0.24)))
    L[:] = 0; L[lines] = 1
    # светлый край кромки — тоже белый (как блик на ребре силуэта)
    L[mask & ~nd.binary_erosion(mask, morphology.disk(px(0.45)))] = 1
# сглаживание границ цветов
oh = np.stack([nd.gaussian_filter((L == i).astype(np.float32), 1.6) for i in range(4)], -1); L = oh.argmax(-1)
# силуэт гладкий
mask = nd.gaussian_filter(mask.astype(np.float32), 2.0) > 0.5
lab_, n_ = nd.label(mask); sz = np.bincount(lab_.ravel()); sz[0] = 0; mask = lab_ == sz.argmax()
# ось — в центр тяжести фигуры (у часов — в центр шестерни): ротор крутится ровно, не бьёт
cx0, cy0 = cx, cy                                       # центр нарисованной кнопки
for _ in range(2):
    if kind == 'часы': cx, cy = ex, ey
    else:
        hub = np.hypot(yy - cy, xx - cx) < RHUB / mpp
        cy, cx = nd.center_of_mass(mask | hub)
rad = np.hypot(yy - cy, xx - cx)
# нарисованная кнопка (у часов — циферблат с кольцом) переезжает целиком на ось: кольцо оси ровно в её центре
ddx, ddy = cx - cx0, cy - cy0
if np.hypot(ddx, ddy) > 0.1 / mpp:
    dold = np.hypot(yy - cy0, xx - cx0)
    bo = np.bincount(L[mask & (dold < 0.05 * ext)], minlength=4).argmax()
    hubc = [bo] + ([use.index('фиолетовый')] if kind == 'часы' else [])
    Rb = 0
    for r in range(2, int(0.45 * ext)):
        ring = mask & (dold >= r) & (dold < r + 1)
        if ring.sum() == 0 or np.isin(L[ring], hubc).mean() < 0.6: break
        Rb = r
    if os.environ.get('DBG'): print('bo', PN[bo], [round(float(np.isin(L[mask & (dold >= r) & (dold < r + 1)], hubc).mean()), 2) for r in range(2, 140, 8)])
    if Rb * mpp > 6.0 and kind != 'часы': Rb = 0          # «кнопка» того же цвета, что и тело (бант, сюрикен, пряник) — не видна, не двигаем
    Rb = max(Rb, (RA + CL + 0.9) / mpp) + 1
    old_d = mask & (dold <= Rb); new_d = np.hypot(yy - cy, xx - cx) <= Rb
    outside = mask & ~old_d & ~new_d
    _, (iy, ix) = nd.distance_transform_edt(~outside, return_indices=True)
    Ln = L.copy(); Ln[old_d] = L[iy, ix][old_d]
    sy = np.clip(np.round(yy - ddy).astype(int), 0, N - 1); sx = np.clip(np.round(xx - ddx).astype(int), 0, N - 1)
    Ln[new_d] = L[sy, sx][new_d]
    mask = mask | (new_d & mask[sy, sx]); L = Ln
    print(f'кнопка сдвинута на ось: {np.hypot(ddx, ddy) * mpp:.2f} мм, радиус {Rb * mpp:.1f} мм')
if kind == 'леденец':                                   # круглый леденец: ровный круг и сплошной чёрный ободок 0,7 мм
    Rl = np.sqrt(nd.binary_fill_holes(mask).sum() / np.pi)
    mask = rad <= Rl
    bi = use.index('чёрный'); inner = mask & (rad <= Rl - px(0.7))
    ok = inner & (L != bi)
    _, (iy, ix) = nd.distance_transform_edt(~ok, return_indices=True); L = np.where(inner, L[iy, ix], L)
    L[mask & ~inner] = bi
# мелкие пятна (< 0,4 мм²) — в цвет соседей
amin = 0.4 / mpp ** 2
for _ in range(4):
    changed = False
    for c in range(len(use)):
        lb, n = nd.label((L == c) & mask); s = nd.sum(np.ones_like(lb), lb, range(1, n + 1))
        for i in np.where(s < amin)[0] + 1:
            reg = lb == i; ring = nd.binary_dilation(reg, iterations=2) & ~reg & mask
            if ring.any(): L[reg] = np.bincount(L[ring], minlength=4).argmax(); changed = True
    if not changed: break
# полоски уже 0,45 мм — к соседу (кроме цифр часов, они уже толстые)
k6 = px(0.22); disk = morphology.disk(k6); keep = np.zeros_like(mask)
for c in range(len(use)): keep |= nd.binary_opening((L == c) & mask, disk)
thin = mask & ~keep
if thin.any() and keep.any():
    _, (iy, ix) = nd.distance_transform_edt(~keep, return_indices=True); L[thin] = L[iy[thin], ix[thin]]
# часы: цифры 12-3-6-9 и точки часов, чёрным, штрих ≥0,5 мм
if kind == 'часы':
    dial = (L == use.index('жёлтый')) & mask & (rad < 0.45 * rad[mask].max())
    lb, _ = nd.label(dial); s3 = np.bincount(lb.ravel()); s3[0] = 0
    dl_ = lb == s3.argmax(); dy, dx = nd.center_of_mass(dl_)
    dl_ = nd.binary_fill_holes(dl_)
    rd = np.sqrt(dl_.sum() / np.pi)
    print('циферблат по картинке %.1f мм' % (rd * mpp))
    rd = max(rd, 5.9 / mpp)                                 # как на модели (≈ Ø12 мм): цифрам нужно место между кнопкой и кольцом
    # циферблат и кольцо вокруг — ровные круги с центром на оси (на модели они в перспективе овальные)
    rw = 1.1 / mpp
    L[mask & (rad < rd)] = use.index('жёлтый')
    L[mask & (rad >= rd) & (rad < rd + rw)] = use.index('фиолетовый')
    L[mask & (rad >= rd + rw) & (rad < rd + rw + 0.5 / mpp)] = use.index('чёрный')
    # обрывки старого (смещённого) кольца между кольцом и цветочками — в чёрный зазор
    pv = (L == use.index('фиолетовый')) & mask & (rad >= rd + rw) & (rad < 0.8 * rad[mask].max())
    lb, n_ = nd.label(pv)
    outer_ring = (rad >= 0.8 * rad[mask].max())
    for i in range(1, n_ + 1):
        comp = lb == i
        if not (nd.binary_dilation(comp, iterations=2) & outer_ring & (L == use.index('фиолетовый'))).any(): L[comp] = use.index('чёрный')
    rin = (RA + CL + 0.9) / mpp                             # кольцо кнопки
    rm = (rin + rd) / 2; hh = int((rd - rin) * 0.85)
    canv = Image.new('L', (N, N), 0); dr = ImageDraw.Draw(canv)
    fnt = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(hh * 1.32))
    for h_ in range(12):
        a = np.pi / 2 - h_ * np.pi / 6; px_, py_ = cx + rm * np.cos(a), cy - rm * np.sin(a)
        if h_ % 3 == 0:
            t = '12' if h_ == 0 else str(h_)
            bb = dr.textbbox((0, 0), t, font=fnt); w_, h2 = bb[2] - bb[0], bb[3] - bb[1]
            dr.text((px_ - w_ / 2 - bb[0], py_ - h2 / 2 - bb[1]), t, font=fnt, fill=255)
        else:
            rdot = px(0.42); dr.ellipse((px_ - rdot, py_ - rdot, px_ + rdot, py_ + rdot), fill=255)
    dig = np.asarray(canv) > 127
    dig = nd.binary_dilation(dig, morphology.disk(2))     # штрих цифр ≥0,5 мм
    L[dig & mask] = use.index('чёрный')
# одноцветная фигура (чёрная воронка): рисунок модели (блики-рельеф) — вторым цветом заподлицо, а не канавками:
# канавка на лице печаталась бы «в воздухе» (лицо лежит на столе) и выходила лохматой
_a0 = np.bincount(L[mask], minlength=4) / mask.sum()
relief = None
if _a0.max() > 0.85 and len(use) > 1:
    rad0 = np.hypot(yy - cy, xx - cx)
    Hs = np.where(mask, H, np.nan); loc = nd.maximum_filter(np.nan_to_num(Hs, nan=-1e9), size=px(1.5))
    dep = (loc - np.nan_to_num(Hs, nan=-1e9)) * (mpp / d['s'])
    rel_ = mask & (dep > 0.35) & (rad0 > (RA + CL + 1.6) / mpp)
    rel_ = nd.binary_opening(rel_, morphology.disk(px(0.25)))
    rel_ = nd.gaussian_filter(rel_.astype(np.float32), 1.5) > 0.5
    rel_ = nd.binary_dilation(rel_, morphology.disk(px(0.15))) & nd.binary_erosion(mask, morphology.disk(px(0.8)))
    rel_ = morphology.remove_small_objects(nd.binary_opening(rel_, morphology.disk(px(0.4))), int(1.0 / mpp ** 2))   # не уже 0,8 мм
    L[rel_] = [k for k in range(len(use)) if k != _a0.argmax()][0]
# сплошная обводка там, где она — часть рисунка (на картинке местами тоньше нити или рвётся)
OUTLINE = {'баран': 'чёрный'}
if kind in OUTLINE:
    _band = mask & ~nd.binary_erosion(mask, morphology.disk(px(0.8))) & (np.hypot(yy - cy, xx - cx) > (RA + CL + 1.0) / mpp)
    L[_band] = use.index(OUTLINE[kind])
area = np.bincount(L[mask], minlength=4) / mask.sum()
# цвет края фигуры: фланец оси за телом виден там, где фигура узкая — красим его в цвет края, чтобы не торчал пятном
_edge = mask & ~nd.binary_erosion(mask, morphology.disk(px(1.0)))
ecol = int(np.bincount(L[_edge], minlength=4).argmax())
if os.environ.get('EDGE'): print('край', [(PN[k], round(float((L[_edge] == k).mean()), 2)) for k in range(len(use))])
bcol = np.bincount(L[(rad < 0.05 * ext) & mask], minlength=4).argmax()
if kind == 'кристалл': bcol = 0
# картинка того, что печатается (лицо)
vis = np.zeros((N, N, 3), np.uint8); vis[mask] = PAL[L[mask]]
cv_ = np.hypot(yy - cy, xx - cx) < (RA + CL + 0.9) / mpp; vis[cv_ & mask] = PAL[bcol]
_rg = np.hypot(yy - cy, xx - cx); vis[(_rg >= RA / mpp) & (_rg < (RA + CL) / mpp)] = (20, 20, 24)   # зазор оси — как будет видно
CK = 'chk' if X == 'b' else 'chka'; OUT = 'out2' if X == 'b' else 'outa'; VW = 'view2' if X == 'b' else 'viewa'
os.makedirs(CK, exist_ok=True); Image.fromarray(vis).save(f'{CK}/{NAME}.png')

mpp = mpp * D / PICD                                         # рисунок как на образце, только меньше; ось и кнопка — в мм как были
def to_cs(m):
    ms = np.pad(m, 2).astype(float); polys = []
    for c in measure.find_contours(ms, 0.5):
        c = measure.approximate_polygon(c, 0.5)
        if len(c) < 4: continue
        x = (c[:, 1] - 2 - cx) * mpp; y = -(c[:, 0] - 2 - cy) * mpp
        polys.append(np.c_[x, y])
    if not polys: return mf.CrossSection()
    return mf.CrossSection(polys, mf.FillRule.EvenOdd)
def circ(rad_, n=96):
    u = np.linspace(0, 2 * np.pi, n, endpoint=False); return mf.CrossSection([np.c_[rad_ * np.cos(u), rad_ * np.sin(u)]])

outline = to_cs(mask) + circ(RHUB)
z_fl = T + 0.5 + LIFT; z_rim = z_fl + (R_BASE - RA); z_top = z_rim + 1.2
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
order = list(np.argsort(-area))
parts = []; used = mf.Manifold()
ringcol = circ(RA + CL + 0.9)
for i, c in enumerate(order):
    if area[c] == 0 and c != bcol: continue
    m = to_cs((L == c) & mask)
    m = m + ringcol if c == bcol else m - ringcol
    reg = (body ^ m.offset(0.02, mf.JoinType.Round).extrude(T)) - used if i < len(order) - 1 else body - used
    reg = reg - bore
    if reg.volume() > 0.05: parts.append((PN[c], c, reg)); used = used + reg
rest = body - bore - used
if rest.volume() > 1e-3:
    j = [k for k, p in enumerate(parts) if p[1] == order[0]][0]; parts[j] = (parts[j][0], parts[j][1], parts[j][2] + rest)
if relief is not None:
    gro = to_cs(relief).extrude(0.6).translate((0, 0, -0.01)); parts = [(n, c, p - gro) for n, c, p in parts]
mir = lambda m: m.mirror((1, 0, 0))
parts = [(n, c, mir(p)) for n, c, p in parts]
rotor = mf.Manifold.batch_boolean([p for _, _, p in parts], mf.OpType.Add)
def gap(a, bm):
    g = 1e9
    for ang in range(0, 360, 15): g = min(g, a.rotate((0, 0, float(ang))).min_gap(bm, 1.0))
    return g
g = gap(rotor, stand)
held = rotor.translate((0, 0, 1.0)).min_gap(stand, 0.5) < 1e-3 and rotor.translate((0, 0, -1.0)).min_gap(stand, 0.5) < 1e-3
bodies = len([p for p in rotor.decompose() if p.volume() > 0.01])
_rm = rotor.to_mesh(); _t = trimesh.Trimesh(np.asarray(_rm.vert_properties)[:, :3], np.asarray(_rm.tri_verts), process=False)
unbal = float(np.hypot(*_t.center_mass[:2]))                # смещение центра тяжести ротора от оси, мм
print(f'{NAME}: фланец {PN[ecol]}, ', end='')
print(f'{NAME}: {D:.0f} мм, цвета {[PN[c] for c in order if area[c] > 0]}, кнопка {PN[bcol]}, зазор {g:.2f} {"✓" if g >= CL * 0.85 else "✗"}, '
      f'держится {"✓" if held else "✗"}, тел ротора {bodies}, дисбаланс {unbal:.2f} мм')
def mesh(m, col):
    me = m.to_mesh(); return np.asarray(me.vert_properties)[:, :3].astype(float), np.asarray(me.tri_verts), col
_zc = T + 0.25                                              # выше тела ротора: фланец и пробка — цветом края
_box = lambda z0, z1: mf.Manifold.cube((60, 60, z1 - z0)).translate((-30, -30, z0))
if ecol != bcol:
    pr = [('подставка_' + PN[bcol], *mesh(stand ^ _box(-5, _zc), PAL[bcol])), ('фланец_' + PN[ecol], *mesh(stand ^ _box(_zc, 40), PAL[ecol]))]
else:
    pr = [('подставка_' + PN[bcol], *mesh(stand, PAL[bcol]))]
pr += [(f'ротор_{n}', *mesh(p, PAL[c])) for n, c, p in parts]
def write(items, path, stand_up=False):
    sc = trimesh.Scene()
    for n, v, f_, col in items:
        if stand_up: v = np.c_[v[:, 0], v[:, 1], z_top + PH - v[:, 2]]; f_ = f_[:, ::-1]
        w = np.c_[v[:, 0], v[:, 2], -v[:, 1]]
        sc.add_geometry(trimesh.Trimesh(w, f_, vertex_colors=np.c_[np.tile(col, (len(v), 1)), np.full(len(v), 255)].astype(np.uint8), process=False), n)
    sc.export(path)
os.makedirs(OUT, exist_ok=True); os.makedirs(VW, exist_ok=True)
write(pr, f'{OUT}/{NAME}.glb'); write(pr, f'{VW}/{NAME}_стоя.glb', True)
json.dump(dict(name=NAME, gap=g, held=bool(held), bodies=bodies, unbalance=unbal, colors=[PN[c] for c in order if area[c] > 0], button=PN[bcol], height=z_top + PH),
          open(f'{OUT}/{NAME}.json', 'w'), ensure_ascii=False)
