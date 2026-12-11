"""Визуал: баран из бисера и вязки (полый, крышка-спина, внутри конфеты). Каждый слой — нить по контуру сечения."""
import numpy as np, scipy.ndimage as nd
from skimage.measure import find_contours
from PIL import Image, ImageDraw
import sys

d = np.load('final_p.npz'); L = d['L']; p = float(d['pitch']); o = d['origin']
s = L > 0
L = L.copy()
lb0, n0 = nd.label(s); sz0 = nd.sum(s, lb0, range(1, n0 + 1)); s = lb0 == (np.argmax(sz0) + 1); L[~s] = 0
# чистка цвета: глаза станут золотыми бусинами (отдельно), мелкие пятна цвета на шерсти -> белый
EYES = np.array([[-46.5, 11.0, 109.5], [-38.0, 23.5, 110.0]])
FD = np.array([-0.891, 0.454, 0.0]); SD = np.array([0.454, 0.891, 0.0]); C0 = np.array([-35.0, 0.0, 110.0])
L[L == 5] = 1
L[(L == 3) & (np.arange(L.shape[2])[None, None, :] * p > 95)] = 1   # старый нос не на месте
srf = s & ~nd.binary_erosion(s)
Kz = np.arange(L.shape[2]) * p
for c_ in (2, 3, 4):
    m_ = srf & (L == c_)
    lb_, n_ = nd.label(m_, np.ones((3, 3, 3)))
    if n_ == 0: continue
    sz_ = nd.sum(m_, lb_, np.arange(1, n_ + 1))
    small = np.isin(lb_, np.nonzero(sz_ < (60 if c_ == 2 else 150))[0] + 1)
    L[small] = 1
    print('цвет', c_, 'убрано пятен', int((sz_ < (60 if c_ == 2 else 150)).sum()))
# мода по окрестности, чтобы края полос были ровные
_, ind = nd.distance_transform_edt(~s, return_indices=True)
G = nd.gaussian_filter(s.astype(np.float32), 1.5)
gx, gy, gz = np.gradient(G)
PAL = {1: (0.97, 0.95, 0.9), 2: (0.98, 0.74, 0.16), 3: (0.86, 0.08, 0.1), 4: (0.1, 0.62, 0.25), 5: (0.04, 0.04, 0.05)}
ZCUT, XLID = 72.0, 22.0
pts, nrm, col, kind, uu = [], [], [], [], []
STEP = 0.3
for k in range(1, s.shape[2]):
    sl = s[:, :, k]
    if not sl.any(): continue
    z = k * p
    for c in find_contours(np.pad(sl, 1).astype(np.float32), 0.5):
        c = c - 1
        seg = np.linalg.norm(np.diff(c, axis=0), axis=1); sarc = np.r_[0, np.cumsum(seg)] * p
        if sarc[-1] < 1.5: continue
        t = np.arange(0, sarc[-1], STEP)
        ci = np.stack([np.interp(t, sarc, c[:, 0]), np.interp(t, sarc, c[:, 1])], 1)
        ii = np.clip(np.round(ci).astype(int), 0, [s.shape[0] - 1, s.shape[1] - 1])
        kk = np.full(len(t), k)
        n = -np.stack([gx[ii[:, 0], ii[:, 1], kk], gy[ii[:, 0], ii[:, 1], kk], gz[ii[:, 0], ii[:, 1], kk]], 1)
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-6
        a, b, cc_ = ind[:, ii[:, 0], ii[:, 1], kk]
        lab = L[a, b, cc_]; lab[lab == 0] = 1
        X = o[0] + ci[:, 0] * p; Y = o[1] + ci[:, 1] * p
        cen = ci.mean(0); rad_ = np.linalg.norm(ci - cen, axis=1).mean() * p; U_ = np.arctan2(ci[:, 1] - cen[1], ci[:, 0] - cen[0]) * rad_; uu.append(U_)
        pts.append(np.stack([X, Y, np.full(len(t), z), t], 1)); nrm.append(n); col.append(lab)
tops = s & ~np.concatenate([s[:, :, 1:], np.zeros_like(s[:, :, :1])], 2)
ti = np.argwhere(tops)
tn = -np.stack([gx[tuple(ti.T)], gy[tuple(ti.T)], gz[tuple(ti.T)]], 1); tn /= np.linalg.norm(tn, axis=1, keepdims=True) + 1e-6
tl = L[tuple(ti.T)]
pts.append(np.stack([o[0] + ti[:, 0] * p, o[1] + ti[:, 1] * p, ti[:, 2] * p + p * 0.5, (ti[:, 0] + ti[:, 1] * 0.7) * p], 1)); nrm.append(tn); col.append(tl)
uu.append((ti[:, 0] + ti[:, 1] * 0.7) * p)
NTOP = len(ti)
P = np.concatenate(pts); UU = np.concatenate(uu); N = np.concatenate(nrm); LB = np.concatenate(col)
X, Y, Z, S = P.T
k = np.round(Z / p).astype(int)
print('точек', len(P))
# --- зоны техник: тело/ноги/голова-шерсть — бусины; морда, шарф, рога — вязка; столбики — гладкие
fa = (P[:, :3] - C0) @ SD; ft = P[:, :3] @ FD
LB = LB.copy()
LB[(LB == 1) & (Z > 88) & (Z < 122) & (fa < -9) & (ft > 30)] = 2     # внутренний завиток рога — золото
face = (Z > 90) & (Z < 116) & (fa > -8) & (fa < 30) & (ft > 38) & (LB != 2)
horn = (LB == 2) & (Z > 86)
# белые островки на рогах (корень, верх дальнего рога) и полоска между рогом и мордой — в золото рога
from scipy.spatial import cKDTree as _KD0
from scipy.sparse import coo_matrix as _coo
from scipy.sparse.csgraph import connected_components as _cc
_w = np.where((LB == 1) & (Z > 86))[0]
_pr = _KD0(P[_w, :3]).query_pairs(0.9, output_type='ndarray')
_n, _lab = _cc(_coo((np.ones(len(_pr)), (_pr[:, 0], _pr[:, 1])), shape=(len(_w), len(_w))), directed=False)
_sz = np.bincount(_lab); _main = np.argmax(_sz)
_isl = _w[_lab != _main]
_dh, _ = _KD0(P[horn, :3]).query(P[_isl, :3])
LB[_isl[_dh < 6]] = 2
_dh2, _ = _KD0(P[horn, :3]).query(P[_w, :3]); _df, _ = _KD0(P[face, :3]).query(P[_w, :3])
LB[_w[(_dh2 < 3.5) & (_df < 5.0)]] = 2                                    # щель рог—морда
horn = (LB == 2) & (Z > 86)
face = face & ~horn
print('рогам вернул точек', int((_dh < 6).sum()), '+', int(((_dh2 < 3.5) & (_df < 5.0)).sum()))
zring = 88.0 + 0 * X
ring = (np.abs(Z - zring) < 4.5) & (X < 6) & ~face & ~horn & (Z > 70)
tail = np.isin(LB, (3, 4)) & (X < -40) & (Z < 90) & (Y > 0) & (Y < 29)
_ty = Y[tail & (Z > np.percentile(Z[tail], 70))]
tail |= (X < -40) & (Z < 90) & (Z > Z[tail].max() - 4) & (Y > np.percentile(_ty, 3)) & (Y < np.percentile(_ty, 97)) & ~face & ~horn   # хвост — до самого кольца
LB[ring | tail] = 3
LB[(ring & ((np.floor(np.arctan2(Y - 3.0, X + 20.0) * 30.0 / 5.0) % 3) == 0)) | (tail & ((np.floor(Z / 5.0) % 3) == 0))] = 4
hoof = (LB == 2) & (Z < 26)
base = Z < 17
pillar = (LB == 2) & (Z >= 17) & (Z < 40) & ~hoof
scarf = ring | tail
body = ~face & ~horn & ~hoof & ~base & ~pillar & ~scarf
disp = np.zeros(len(P)); dz = np.zeros(len(P)); ds = np.zeros(len(P)); big = np.zeros(len(P), bool)
LB = LB.copy()
def knit(m, w=2.4, h=2.0, amp=0.45, twist=0.0):
    """Чулочная вязка: две наклонные дольки на петлю (V)."""
    ss = S[m] + twist * Z[m]
    xq = (ss % w) - w / 2; zq = (Z[m] % h) - h / 2
    lobe = np.abs(xq) - w / 4 + zq * 0.35
    v = np.clip(1 - (lobe / (w / 4)) ** 2, 0, 1) * np.clip(1 - (zq / (h / 2)) ** 2 * 0.6, 0, 1)
    disp[m] = amp * v
    e = 0.05
    lobe2 = np.abs(((ss + e) % w) - w / 2) - w / 4 + zq * 0.35
    ds[m] = amp * (np.clip(1 - (lobe2 / (w / 4)) ** 2, 0, 1) * np.clip(1 - (zq / (h / 2)) ** 2 * 0.6, 0, 1) - v) / e * 0.4
knit(face, 1.8, 1.5, 0.3)
knit(scarf, 2.6, 2.0, 0.55)
knit(horn, 2.4, 2.0, 0.5, twist=0.6)
ph = 2 * np.pi * S[base] / 3.2 + np.pi * ((k[base] // 4) % 2); disp[base] = 0.25 * np.sin(ph)
# бусины: ряды, шахматный сдвиг; цвет решается по центру бусины (бусина целиком одного цвета)
R = 1.45; PER = 3.0; RH = 6
xc = 5.0
zb = k * p
inband = body & (zb > 37) & (zb < 69) & (X > -40)
UU = np.where(inband, np.arctan2(Y, X - xc) * 32.0, UU)
row = k // RH; zc = (row * RH + RH / 2) * p
col_ = np.floor((UU + (row % 2) * PER / 2) / PER)
sc = (UU + (row % 2) * PER / 2) % PER - PER / 2
rz = Z - zc
r2 = (sc ** 2 + rz ** 2) / R ** 2
m = body
inb = m & (r2 < 1)
disp[m] = -0.4
ds[m] = 0 * np.where(r2[m] < 1, -sc[m] / np.sqrt(np.clip(1 - r2[m], 0.05, 1)), 0)
dz[m] = 0 * np.where(r2[m] < 1, -rz[m] / np.sqrt(np.clip(1 - r2[m], 0.05, 1)), 0)
big |= inb
LB[m] = 1
# золотые бусины вразброс (~12%)
hsh = (np.sin(row * 12.9898 + col_ * 78.233 + np.round(X / 8) * 3.1) * 43758.5453) % 1
LB[m & (hsh < 0.0)] = 2                        # тело — только белый жемчуг, как на образце
# орнамент пояса бусинами: ромбы считаются по центру бусины
xc = 5.0
crow = int(round((52.5 / p - RH / 2) / RH))
dr = row - crow
band = m & inband & (np.abs(dr) <= 4)
cc8 = (col_ % 8) - 4 + (row % 2) * 0.5
tri = np.abs(cc8) - 2                                   # зигзаг -2..2 по рядам
gold = band & ((np.abs(dr - tri) < 0.6) | (np.abs(dr - tri + 1.5) < 0.6))   # двойной золотой зигзаг
red = band & (dr == 4) & (np.abs(cc8) < 0.6)                                  # красная над вершиной «V»
grn = band & (dr == -4) & (np.abs(np.abs(cc8) - 4) < 0.6)                     # зелёная под впадиной
red |= band & (dr == 1) & (np.abs(np.abs(cc8) - 4) < 0.6)                     # красная внутри ромба
seam = m & inband & (np.abs(dr) == 6) & (col_ % 2 == 0)                       # шов-стежки: через одну бусину золотом
LB[band] = 1; LB[gold] = 2; LB[red] = 3; LB[grn] = 4; LB[seam] = 2
LB[body & np.isin(LB, (3, 4)) & ~red & ~grn] = 1   # остатки старых меток на теле
# черты лица золотом: нос (бусина), рот-улыбка, ободки глаз
nose = np.array([-52.5, 23.0, 102.5]); fdir = FD; side = SD
rel = P[:, :3] - nose; aa = rel @ side; bb = rel[:, 2]; ff = rel @ fdir
front = face & (ff > -7)
smile = front & (np.abs(aa) < 4.5) & (np.abs(bb - (-5.5 + 1.8 * (aa / 4.5) ** 2)) < 0.55)
philtrum = front & (np.abs(aa) < 0.5) & (bb < -1.5) & (bb > -5.5)
LB[face & (LB == 3)] = 1
LB[smile | philtrum] = 2
for e in EYES:
    de = np.linalg.norm(P[:, :3] - e, axis=1)
    LB[face & (de > 4.6) & (de < 5.6)] = 2
# --- крышка: спина зада, по линии реза золотой бисерный обод
lid = (X > XLID) & (Z > ZCUT) & (Z < 92) & ~horn
rim = (X > XLID) & (np.abs(Z - ZCUT) < 1.6) | ((np.abs(X - XLID) < 1.2) & (Z > ZCUT) & (Z < 90))
LB[rim & body] = 2
# смещённые точки
Pd = P[:, :3] + N * disp[:, None]

# нормаль с учётом рельефа: касательная вдоль контура ~ (-ny, nx, 0)
T = np.stack([-N[:, 1], N[:, 0], np.zeros(len(P))], 1); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-6
Nd = N - T * ds[:, None] * 0.5 - np.array([0, 0, 1.0]) * dz[:, None] * 0.5
Nd /= np.linalg.norm(Nd, axis=1, keepdims=True)
C = np.array([PAL[int(v)] if int(v) in PAL else PAL[1] for v in range(6)])[LB]
# --- конфеты внутри (видны в проёме)
rng = np.random.default_rng(3)
inner = s[:, :, int(ZCUT / p) - 2] & nd.binary_erosion(s[:, :, int(ZCUT / p) - 2], iterations=8)
ij = np.argwhere(inner); ij = ij[(o[0] + ij[:, 0] * p) > XLID + 4]
cand = []
top = P[lid & (X > XLID + 8)][:, :3]; kn = top[np.argmax(top[:, 2])] + np.array([0, 0, 1.5])
u = rng.normal(size=(5000, 3)); u /= np.linalg.norm(u, axis=1, keepdims=True)
cand.append((kn + u * 3.2, u, np.tile([0.98, 0.76, 0.12], (5000, 1))))
for q in ij[rng.choice(len(ij), 30, replace=False)]:
    cx, cy = o[0] + q[0] * p, o[1] + q[1] * p; cz = ZCUT - 3.5 + rng.uniform(0, 2); rr = rng.uniform(2.2, 3.2)
    u = rng.normal(size=(900, 3)); u /= np.linalg.norm(u, axis=1, keepdims=True)
    cc = [(0.9, 0.1, 0.12), (0.98, 0.98, 0.95), (0.98, 0.75, 0.15), (0.1, 0.6, 0.25), (0.35, 0.2, 0.1)][rng.integers(5)]
    stripe = (np.sin((u[:, 0] + u[:, 2]) * 9) > 0.3)
    colc = np.where(stripe[:, None], np.array(cc), np.array((0.98, 0.96, 0.92)))
    cand.append((np.array([cx, cy, cz]) + u * rr, u, colc))
eyeN = np.array([-0.891, 0.454, 0.15]); eyeN /= np.linalg.norm(eyeN)
for e in EYES:
    u = rng.normal(size=(6000, 3)); u /= np.linalg.norm(u, axis=1, keepdims=True)
    cand.append((e + eyeN * 1.6 + u * 4.2, u, np.tile([0.97, 0.96, 0.93], (6000, 1))))   # глаза белые — под покраску
u = rng.normal(size=(5000, 3)); u /= np.linalg.norm(u, axis=1, keepdims=True)
cand.append((nose + fdir * 1.5 + u * 3.2, u, np.tile([0.98, 0.76, 0.12], (5000, 1))))
# бусины — настоящие шарики в центрах ячеек
istop = np.zeros(len(P), bool); istop[-NTOP:] = True
ctrm = body & ~istop & (k == row * RH + RH // 2) & (np.abs(sc) < STEP / 2 + 1e-3)
gxq = X / 3.0; gyq = Y / 3.0 + 0.5 * (np.round(gxq) % 2)
ctrm |= body & istop & (N[:, 2] > 0.5) & (np.abs(gxq - np.round(gxq)) < 0.01) & (np.abs(gyq - np.round(gyq)) < 0.09)
bc = P[ctrm, :3] + N[ctrm] * 0.5
bcol = C[ctrm]
# бусины не лезут на шарф/морду/рога; дубли ближе 2.3 мм убрать
from scipy.spatial import cKDTree as _KD
other = P[scarf | face | horn | hoof, :3]
dd_o, _ = _KD(other).query(bc)
ok = dd_o > 1.9
bc, bcol = bc[ok], bcol[ok]
tr_ = _KD(bc); pairs = tr_.query_pairs(2.3, output_type='ndarray')
drop = np.zeros(len(bc), bool); drop[np.maximum(pairs[:, 0], pairs[:, 1])] = True
bc, bcol = bc[~drop], bcol[~drop]
# дозаполнение пропусков: где рядом нет бусины — ставим (иначе слабое место)
from scipy.spatial import cKDTree
cand_i = np.nonzero(body)[0]
_do, _ = _KD(other).query(P[cand_i, :3]); cand_i = cand_i[_do > 1.6]
for _ in range(5):
    dd_, _i = cKDTree(bc).query(P[cand_i, :3] + N[cand_i] * 0.5)
    gap = cand_i[dd_ > 2.7]
    if len(gap) == 0: break
    key = np.floor((P[gap, :3]) / 2.9).astype(int)
    _, first = np.unique(key, axis=0, return_index=True)
    new = gap[first]
    dn, _i = cKDTree(bc).query(P[new, :3] + N[new] * 0.5); new = new[dn > 2.7]
    # между собой не ближе 2.6
    keep = []; tr = []
    for j in new:
        q = P[j, :3] + N[j] * 0.5
        if all(np.linalg.norm(q - t_) > 2.6 for t_ in tr[-40:]): keep.append(j); tr.append(q)
    keep = np.array(keep, int)
    bc = np.vstack([bc, P[keep, :3] + N[keep] * 0.5]); bcol = np.vstack([bcol, C[keep]])
    print('добавлено бусин', len(keep))
nb = len(bc); print('бусин', nb)
np.savez_compressed('beads.npz', bc=bc, bcol=bcol, P=P[:, :3], N=N, LB=LB, face=face, horn=horn, scarf=scarf, hoof=hoof, pillar=pillar, base=base,
                    eyes=EYES, nose=nose, knob=kn, FD=FD, SD=SD)
NS = 260
u = rng.normal(size=(NS, 3)); u /= np.linalg.norm(u, axis=1, keepdims=True)
bp = (bc[:, None, :] + u[None] * 1.5).reshape(-1, 3); bn = np.tile(u, (nb, 1)); bcc = np.repeat(bcol, NS, 0)

cand.append((bp, bn, bcc))
Pc = np.concatenate([a for a, _, _ in cand]); Nc = np.concatenate([b for _, b, _ in cand]); Cc = np.concatenate([c for _, _, c in cand])
C[body] = np.array(PAL[1]) * 0.8   # под бусинами — белая стенка, без цветных линий
ALLP = np.concatenate([Pd, Pc]); ALLN = np.concatenate([Nd, Nc]); ALLC = np.concatenate([C, Cc])
# крышка на петлях: ось вдоль Y у хвостового края, крышка откинута назад
XH, ZH, TH = 53.0, ZCUT + 1.0, np.radians(-62)
# изнутри крышки — гладкая белая стенка; спереди — золотой язычок-защёлка
lin = Pd[lid] - N[lid] * 2.2
ty, tz = np.meshgrid(np.linspace(-5, 5, 60), np.linspace(ZCUT - 4, ZCUT + 1, 30)); ty = ty.ravel(); tz = tz.ravel()
tab = np.stack([np.full(len(ty), XLID + 1.5), ty, tz], 1)
ALLP = np.concatenate([ALLP, lin, tab]); ALLN = np.concatenate([ALLN, -N[lid], np.tile([-1.0, 0, 0], (len(tab), 1))])
ALLC = np.concatenate([ALLC, np.tile(np.array(PAL[1]) * 0.85, (len(lin), 1)), np.tile([0.98, 0.76, 0.12], (len(tab), 1))])
NLIN, NTAB = len(lin), len(tab)
notc = np.ones(len(ALLP), bool); notc[len(Pd) + 5000: len(Pd) + 5000 + 30 * 900] = False
lidm = notc & (ALLP[:, 0] > XLID - 0.5) & (ALLP[:, 2] > ZCUT - 0.3) & (ALLP[:, 2] < 96) & (ALLP[:, 0] < XH + 6)
lidm[len(ALLP) - NTAB - NLIN:] = True
cth, sth = np.cos(TH), np.sin(TH)
dx = ALLP[lidm, 0] - XH; dz = ALLP[lidm, 2] - ZH
ALLP[lidm, 0] = XH + dx * cth - dz * sth; ALLP[lidm, 2] = ZH + dx * sth + dz * cth
nx_, nz_ = ALLN[lidm, 0].copy(), ALLN[lidm, 2].copy()
ALLN[lidm, 0] = nx_ * cth - nz_ * sth; ALLN[lidm, 2] = nx_ * sth + nz_ * cth
# петли: 3 золотые втулки на оси (печатаются сразу собранными, зазор 0.4 мм)
hp, hn = [], []
for y0, y1 in ((-16, -9), (-3.2, 3.2), (9, 16)):
    yy = rng.uniform(y0, y1, 4000); a_ = rng.uniform(0, 2 * np.pi, 4000)
    hp.append(np.stack([XH + 2.4 * np.cos(a_), yy, ZH + 2.4 * np.sin(a_)], 1)); hn.append(np.stack([np.cos(a_), 0 * a_, np.sin(a_)], 1))
hp = np.concatenate(hp); hn = np.concatenate(hn)
ALLP = np.concatenate([ALLP, hp]); ALLN = np.concatenate([ALLN, hn]); ALLC = np.concatenate([ALLC, np.tile([0.98, 0.76, 0.12], (len(hp), 1))])
GLOSS = np.r_[np.where(big, 1.3, np.where(horn | hoof | pillar, 0.8, 0.25)), np.ones(len(Pc)), np.full(NLIN, 0.2), np.ones(NTAB), np.ones(len(hp))]

def view(yaw, pitch, size, ctr=None, ext=None, out=None):
    Q = ALLP - (ctr if ctr is not None else ALLP.mean(0))
    e = ext or np.abs(Q).max() * 2.0
    c, s_ = np.cos(yaw), np.sin(yaw)
    x = Q[:, 0] * c - Q[:, 1] * s_; dd = Q[:, 0] * s_ + Q[:, 1] * c; zz = Q[:, 2]
    nx = ALLN[:, 0] * c - ALLN[:, 1] * s_; nd_ = ALLN[:, 0] * s_ + ALLN[:, 1] * c; nz = ALLN[:, 2]
    cp, sp = np.cos(pitch), np.sin(pitch)
    y2 = zz * cp - dd * sp; d2 = zz * sp + dd * cp
    ny2 = nz * cp - nd_ * sp; nd2 = nz * sp + nd_ * cp
    Lg = np.array([0.45, 0.7, -0.55]); Lg /= np.linalg.norm(Lg)
    cl = ALLC
    sc = size / e
    fx = x * sc + size / 2; fy = size * 0.5 - y2 * sc
    rad = max(1.0, sc * 0.32)
    img = np.zeros((size * size, 3)); img[:] = (0.05, 0.06, 0.11)
    ks, ds_, cs, gs = [], [], [], []
    rr = int(np.ceil(rad))
    for ox in range(-rr, rr + 1):
        for oy in range(-rr, rr + 1):
            q = (ox * ox + oy * oy) / (rad * rad)
            if q > 1: continue
            px = np.round(fx + ox).astype(int); py = np.round(fy + oy).astype(int)
            ok = (px >= 0) & (px < size) & (py >= 0) & (py < size)
            sh = 1 - 0.35 * q   # нить-трубочка: тень к краю
            ks.append((py * size + px)[ok]); ds_.append((d2 + np.sqrt(1 - q) * 0.15)[ok]); cs.append(cl[ok]); gs.append(GLOSS[ok])
    kk_ = np.concatenate(ks); dv = np.concatenate(ds_); cv = np.concatenate(cs)
    order = np.lexsort((-dv, kk_)); kk_, cv = kk_[order], cv[order]
    first = np.r_[True, kk_[1:] != kk_[:-1]]
    dep = np.full(size * size, np.nan); dep[kk_[first]] = np.concatenate(ds_)[order][first]
    img[kk_[first]] = cv[first]
    gl = np.zeros(size * size); gl[kk_[first]] = np.concatenate(gs)[order][first]
    D = dep.reshape(size, size) * sc; msk = ~np.isnan(D)
    Df = np.where(msk, D, np.nanmin(D) - 50)
    Ds = nd.gaussian_filter(Df, 0.7)
    gy_, gx_ = np.gradient(Ds)
    gx_ = np.clip(gx_, -4, 4); gy_ = np.clip(gy_, -4, 4)
    Nn = np.stack([-gx_, gy_, np.ones_like(Ds)], -1); Nn /= np.linalg.norm(Nn, axis=-1, keepdims=True)
    Lg = np.array([-0.45, 0.6, 0.66]); Lg /= np.linalg.norm(Lg)
    lam = np.clip(Nn @ Lg, 0, 1)
    H = Lg + np.array([0, 0, 1.0]); H /= np.linalg.norm(H)
    spec = np.clip(Nn @ H, 0, 1) ** 40 * gl.reshape(size, size)
    ao = np.clip(1 - np.clip(nd.gaussian_filter(Ds, 4) - Ds, 0, 6) / 8, 0.55, 1)   # впадины темнее
    base = img.reshape(size, size, 3)
    out = base * (0.48 + 0.62 * lam)[..., None] * ao[..., None] + 0.5 * spec[..., None]
    out[~msk] = (0.05, 0.06, 0.11)
    im = (np.clip(out, 0, 1)[:, ::-1] * 255).astype(np.uint8)
    return im

ctr = ALLP.mean(0)
a = view(-2.55, 0.3, 1000, ctr)
b = view(-0.6, 0.3, 1000, ctr)
c = view(-1.9, 0.6, 1000, ctr=np.array([32, 0, 80.0]), ext=95)   # крупно: голова, бисер и вязка
d_ = view(-1.1, 0.12, 1000, ctr=np.array([-40, 10, 100.0]), ext=70)   # крупно: открытая спина с конфетами
top = np.hstack([a, b]); bot = np.hstack([c, d_])
im = Image.fromarray(np.vstack([top, bot]))
from PIL import ImageFont
ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30)
dr = ImageDraw.Draw(im)
for (x0, y0, t) in ((20, 20, 'Қошқар 2027 — 24 см, бисер + вязка'), (20, 1020, 'крышка на петлях открыта, внутри конфеты'), (1020, 1020, 'морда вязкой, глаза-бусины, черты лица золотом')):
    dr.text((x0, y0), t, fill=(235, 225, 200), font=ft)
im.save(sys.argv[1] if len(sys.argv) > 1 else 'weave_viz.png')
