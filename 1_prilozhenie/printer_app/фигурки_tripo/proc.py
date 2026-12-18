"""Фигурка из Tripo → печать на C5: 25 мм с пробкой №9, без поддержек (45°), толщина ≥0,8 мм, 4 цвета.
python3 proc.py K   (0 козёл, 1 кот, 2 пингвин, 3 снеговик, 4 дед мороз)"""
import sys, os, time, json
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from PIL import Image

K = int(sys.argv[1]); HERE = os.path.dirname(os.path.abspath(__file__)); t0 = time.time()
NAMES = ['козёл', 'кот', 'пингвин', 'снеговик', 'дед_мороз']
R = 0.08                     # воксель, мм (сопло 0,4 — с запасом)
TOTAL, PH = 25.0, 2.2        # вся высота и высота пробки
PW, PL = 8.55, 12.8          # пробка №9 (подошла на пробнике)
MINW = 0.8                   # тоньше — не пропечатается
PAL = np.array([[200, 32, 40], [38, 150, 75], [242, 240, 234], [28, 28, 32]], float)   # красный, зелёный, белый, чёрный
PALN = ['красный', 'зелёный', 'белый', 'чёрный']
log = lambda *a: print(f'[{time.time()-t0:5.0f} с]', *a, flush=True)

d = np.load(os.path.join(HERE, 'mesh.npz')); fig = np.load(os.path.join(HERE, 'fig.npy'))
f = d['f'][fig == K]; used = np.unique(f); remap = -np.ones(len(d['v']), int); remap[used] = np.arange(len(used))
V = d['v'][used].astype(np.float64); UV = d['uv'][used]; F = remap[f]
tex = np.asarray(Image.open(os.path.join(HERE, 'color.png')).convert('RGB'))
th, tw = tex.shape[:2]
col = tex[np.clip(((1 - UV[:, 1]) % 1) * th, 0, th - 1).astype(int),       # trimesh отдаёт V снизу вверх
          np.clip((UV[:, 0] % 1) * tw, 0, tw - 1).astype(int)].astype(float)
# glTF (x, y↑, z вдоль ряда) → печать (X = z, Y = −x, Z = y)
P = np.c_[V[:, 2], -V[:, 0], V[:, 1]]
s = (TOTAL - PH) / (P[:, 2].max() - P[:, 2].min())
P = (P - [0, 0, P[:, 2].min()]) * s
P[:, 2] += PH
log(NAMES[K], 'треугольников', len(F), 'масштаб', round(s, 2))

# --- вокселизация: поверхность (вершины, середины рёбер, центры) → заливка замкнутых полостей
lo = P.min(0) - 2.0; lo[2] = 0.0; hi = P.max(0) + 2.0
shape = np.ceil((hi - lo) / R).astype(int) + 1
L3 = np.max(np.linalg.norm(P[F] - P[F][:, [1, 2, 0]], axis=2), 1)
nsub = np.clip(np.ceil(L3 / (R * 0.5)).astype(int), 1, 40)
S = np.zeros(shape, bool)
for n in np.unique(nsub):
    T = P[F[nsub == n]]
    a, b = np.meshgrid(np.arange(n + 1), np.arange(n + 1)); m = a + b <= n
    w = np.c_[a[m], b[m], n - a[m] - b[m]] / n
    for i in range(0, len(T), 20000):
        pts = np.einsum('kw,twc->tkc', w, T[i:i + 20000]).reshape(-1, 3)
        ijk = np.clip(np.round((pts - lo) / R).astype(int), 0, shape - 1)
        S[ijk[:, 0], ijk[:, 1], ijk[:, 2]] = True
# сетка снизу открыта (у основания нет дна): заливка по срезам вдоль трёх осей, голосование 2 из 3
S = nd.binary_closing(S, iterations=1)
def fill2d(A, ax):
    out = np.zeros_like(A)
    for i in range(A.shape[ax]):
        sl = [slice(None)] * 3; sl[ax] = i; out[tuple(sl)] = nd.binary_fill_holes(A[tuple(sl)])
    return out
X = (fill2d(S, 0).astype(np.uint8) + fill2d(S, 1) + fill2d(S, 2) >= 2) | S
log('вокселей', X.sum(), 'сетка', shape, 'заливка', round(X.sum() / max(S.sum(), 1), 2))
orig = X.copy()

# --- тонкие места → до MINW
rr = MINW / 2 / R
inner = nd.distance_transform_edt(X) > rr
opened = nd.distance_transform_edt(~inner) <= rr + 0.5
thin = X & ~opened
grow = nd.distance_transform_edt(~thin) <= (MINW / 2 / R) * 0.6
THIN = grow & nd.binary_dilation(X, iterations=3) & ~X
X |= THIN
log('утолщено вокселей', (X & ~orig).sum())

# --- пробка №9 под центром тяжести
zi = lambda z: int(round(z / R))
kp = zi(PH)
cm = np.array(nd.center_of_mass(X[:, :, kp:])[:2])
ii, jj = np.meshgrid(np.arange(shape[0]), np.arange(shape[1]), indexing='ij')
def oval(dw):
    a, b = (PL - dw) / 2 / R, (PW - dw) / 2 / R
    return ((ii - cm[0]) / a) ** 2 + ((jj - cm[1]) / b) ** 2 <= 1
plug = np.zeros(shape, bool)
for k in range(kp + 1):
    plug[:, :, k] = oval(0.4 * max(0.0, 1 - k * R / 0.4))       # фаска 0,4 на кончике
X[:, :, :kp + 1] = False
# основание: от пробки вверх — не шире конуса 45°
pl2 = oval(0)
dist_pl = nd.distance_transform_edt(~pl2)
for k in range(kp + 1, shape[2]):
    X[:, :, k] &= dist_pl <= (k - kp) + 0.5
X |= plug

# --- без поддержек: сверху вниз под каждым висящим местом — кронштейн к телу под 45°
cross = nd.generate_binary_structure(2, 1)
body_d = nd.distance_transform_edt(~X)              # куда клонить кронштейн (к ближайшему телу снизу)
added = np.zeros(shape, bool)
C = np.zeros(shape, np.int16) - 1                   # цвет добавленного: как у нависания над ним
for k in range(shape[2] - 2, kp, -1):
    up = X[:, :, k + 1]; here = X[:, :, k]
    sup = nd.binary_dilation(here, cross)
    U = up & ~sup
    if not U.any(): continue
    # опора под U — сосед снизу, ближайший к телу (наклон к телу, 45°)
    ui, uj = np.nonzero(U)
    best = None; bd = None
    for di, dj in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
        a, b = np.clip(ui + di, 0, shape[0] - 1), np.clip(uj + dj, 0, shape[1] - 1)
        dd = body_d[a, b, k - 1] if k > 0 else np.zeros(len(a))
        if best is None: best = np.c_[a, b]; bd = dd
        else:
            m = dd < bd; best[m] = np.c_[a, b][m]; bd = np.where(m, dd, bd)
    X[best[:, 0], best[:, 1], k] = True; added[best[:, 0], best[:, 1], k] = True
log('кронштейны вокселей', added.sum(), f'({added.sum() / orig.sum() * 100:.1f}% объёма)')

# --- строгая проверка снизу вверх: слой опирается на предыдущий (сдвиг ≤ 1 вокселя = 45°)
pruned = 0; PR = np.zeros(shape, bool)
for k in range(kp + 1, shape[2]):
    ok = X[:, :, k] & nd.binary_dilation(X[:, :, k - 1], cross)
    PR[:, :, k] = X[:, :, k] & ~ok; pruned += PR[:, :, k].sum(); X[:, :, k] = ok
log('снято висящего вокселей', pruned)
# одно тело: мелкие оторванные крошки убрать
lab, n = nd.label(X); sz = np.bincount(lab.ravel()); sz[0] = 0
X = lab == sz.argmax()

# --- цвет: с исходной поверхности; кронштейн — цвет нависания над ним
tree = cKDTree(P); vc = np.array([[0, 0, 0]])
q = np.argwhere(X & ~added)
Xc = np.zeros(shape, np.int8) - 1
Lc = col.mean(1); sat = col.max(1) - col.min(1)
cid = np.where(col[:, 0] > col[:, 1], 0, 1)                         # насыщенные: красный / зелёный
cid = np.where(sat < 55, np.where(Lc > 105, 2, 3), cid)            # серые: белый / чёрный
cid = np.where((Lc > 150) & (sat < 115), 2, cid)                   # светлые (лицо, блики) — белый
cid = np.where(Lc < 60, 3, cid)                                    # тёмные — чёрный
_, nn = tree.query(lo + q * R, k=1, workers=-1)
Xc[q[:, 0], q[:, 1], q[:, 2]] = cid[nn]
for k in range(shape[2] - 2, -1, -1):                 # кронштейн и пробка: цвет сверху
    m = X[:, :, k] & (Xc[:, :, k] < 0)
    if m.any():
        src = Xc[:, :, k + 1]
        idx = nd.distance_transform_edt(src < 0, return_distances=False, return_indices=True)
        Xc[:, :, k][m] = src[idx[0], idx[1]][m]
pc = Xc[:, :, kp + 1][X[:, :, kp + 1]]
base_col = np.bincount(pc[pc >= 0], minlength=4).argmax() if (pc >= 0).any() else 2
Xc[plug & X] = base_col
Xc[X & (Xc < 0)] = base_col

np.savez_compressed(os.path.join(HERE, f'vox{K}.npz'), X=X, X0=orig, C=Xc, added=added & X, lo=lo, R=R, plugc=cm, P=P.astype(np.float32), F=F.astype(np.int32), THIN=THIN, PR=PR, plug=plug, kp=kp, dist_pl=dist_pl.astype(np.float32))
info = dict(name=NAMES[K], scale=s, size=((np.ptp(np.argwhere(X), 0) + 1) * R).round(1).tolist(), added=int((added & X).sum()), vol=int(X.sum()),
            pruned=int(pruned), colors=[PALN[i] for i in np.unique(Xc[X])])
json.dump(info, open(os.path.join(HERE, f'info{K}.json'), 'w'), ensure_ascii=False)
log(info)
