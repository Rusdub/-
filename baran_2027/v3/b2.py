"""Баран 2027 как на образце. Воксели 0.5 мм. Метки: 1 белый, 2 золото, 3 красный, 4 зелёный, 5 глаз (белый, под покраску).
Части для печати: база+ноги / низ тела (вверх ногами) / верх тела с головой / 2 рога плашмя."""
import numpy as np, scipy.ndimage as nd
from PIL import Image, ImageDraw, ImageFont
P = 0.5; X0, Y0, Z0 = -52, -58, 0
xs = np.arange(X0, 76, P, dtype=np.float32); ys = np.arange(Y0, 58, P, dtype=np.float32); zs = np.arange(Z0, 154, P, dtype=np.float32)
X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
L = np.zeros(X.shape, np.uint8); HORN = np.zeros(X.shape, bool)
rng = np.random.default_rng(11)
def box(c, r):
    i0 = [max(0, int((c[k] - r - o) / P)) for k, o in enumerate((X0, Y0, Z0))]
    return tuple(slice(a, int((c[k] + r - o) / P) + 2) for k, (a, o) in enumerate(zip(i0, (X0, Y0, Z0))))
def put(c, r, lab, empty=False, mask=None):
    sl = box(c, r); m = (X[sl] - c[0]) ** 2 + (Y[sl] - c[1]) ** 2 + (Z[sl] - c[2]) ** 2 <= r * r
    if empty: m &= L[sl] == 0
    L[sl][m] = lab
    if mask is not None: mask[sl][m] = True
def ell(c, a): return ((X - c[0]) / a[0]) ** 2 + ((Y - c[1]) / a[1]) ** 2 + ((Z - c[2]) / a[2]) ** 2 <= 1
def blue(c, a, n, zone, mind, ex=2.0):
    u = rng.normal(size=(n * 6, 3)); u /= (np.sum(np.abs(u) ** ex, 1) ** (1 / ex))[:, None]
    p = np.array(c) + u * np.array(a); p = p[zone(p)]; keep = []
    for q in p:
        if not keep or np.min(np.sum((np.array(keep) - q) ** 2, 1)) > mind ** 2: keep.append(q)
        if len(keep) >= n: break
    return keep
R = np.hypot(X, Y)
# ---------- подставка: диск 13 мм + снежный холм, «2027» золотом спереди
L[(R <= 55) & (Z <= 13)] = 1
mound = 13 + 7.5 * np.clip(1 - (R / 52) ** 2, 0, 1) + 2.0 * np.sin(X / 5.3 + np.sin(Y / 7)) * np.sin(Y / 4.7) * (R < 50)
L[(R <= 53) & (Z > 13) & (Z <= mound)] = 1
img = Image.new('L', (520, 130), 0)
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf', 128)
ImageDraw.Draw(img).text((260, 66), '2027', fill=255, font=f, anchor='mm'); T = np.array(img) > 128
ang = np.arctan2(Y, X)
col_ = (260 + (ang - 0.55) * 55 / 50 * 520).astype(np.int32); row_ = ((11.5 - Z) / 9.5 * 130).astype(np.int32)
ok = (R > 54.5) & (R <= 56.2) & (Z > 2) & (Z < 11.5) & (col_ >= 0) & (col_ < 520) & (row_ >= 0) & (row_ < 130) & (np.abs(ang - 0.55) < 0.7)
L[ok] = np.where(T[np.clip(row_, 0, 129), np.clip(col_, 0, 519)], 2, 0)[ok]
# ---------- ноги: короткие, толстые, копытца с разрезом
legs = [(22, 16), (22, -16), (-25, 16), (-25, -16)]
for lx, ly in legs:
    rr = np.hypot(X - lx, Y - ly)
    L[(rr <= 8.4 + 0.12 * np.clip(30 - Z, 0, 10)) & (Z >= 12) & (Z <= 42)] = 1
    L[(rr <= 9.6 - 0.12 * np.clip(Z - 17, 0, 9)) & (Z >= 15) & (Z <= 26)] = 1
    L[(np.abs(Y - ly) < 0.5) & (X > lx + 3) & (rr <= 9.3) & (Z > 17) & (Z < 22.3)] = 0   # разрез копытца
# ---------- тело-бочка
bc, ba = np.array([-4, 0, 62.]), np.array([41, 34, 30.])
EX = 2.7
def sell(c, a): return np.abs((X - c[0]) / a[0]) ** EX + np.abs((Y - c[1]) / a[1]) ** EX + np.abs((Z - c[2]) / a[2]) ** EX <= 1
L[sell(bc, ba)] = 1
BAND = (49, 80)
L[sell(bc, ba * [1.05, 1.06, 1]) & (Z > BAND[0]) & (Z < BAND[1])] = 1     # пояс чуть выпуклый и гладкий
def on_body(th, z, out=0.):
    k = max(0., 1 - abs((z - bc[2]) / ba[2]) ** EX) ** (1 / EX); a = ba * [1.05, 1.06, 1]
    c_, s_ = np.cos(th), np.sin(th); m = (abs(c_) ** EX + abs(s_) ** EX) ** (-1 / EX)
    p = np.array([bc[0] + a[0] * k * m * c_, a[1] * k * m * s_, z])
    n = np.sign(p - bc) * np.abs((p - bc) / a) ** (EX - 1) / a; n /= np.linalg.norm(n) + 1e-9
    return p + n * out
# шерсть-барашки по телу вне пояса
for q in blue(bc, ba, 1400, lambda p: ((p[:, 2] < BAND[0] - 1) | (p[:, 2] > BAND[1] + 1)) & (p[:, 2] > 33), 5.2, EX):
    put(q, 3.6 + rng.random() * 0.9, 1)
# ---------- шея и голова: «парик» из шерсти + большая гладкая мордочка
L[ell((26, 0, 93), (17, 21, 15))] = 1
TH_ = 0.38; PV = np.array([24., 0.])                                         # голова повёрнута к зрителю (как на образце)
Xr = PV[0] + (X - PV[0]) * np.cos(TH_) + Y * np.sin(TH_); Yr = -(X - PV[0]) * np.sin(TH_) + Y * np.cos(TH_)
def rotg(c): c = np.asarray(c, float); return np.array([PV[0] + (c[0] - PV[0]) * np.cos(TH_) - c[1] * np.sin(TH_), (c[0] - PV[0]) * np.sin(TH_) + c[1] * np.cos(TH_), c[2]])
def putH(c, r, lab, empty=False, mask=None): put(rotg(c), r, lab, empty, mask)
def ellH(c, a): return ((Xr - c[0]) / a[0]) ** 2 + ((Yr - c[1]) / a[1]) ** 2 + ((Z - c[2]) / a[2]) ** 2 <= 1
hc = np.array([27, 0, 119.]); ha = np.array([21, 25, 24.])
L[ellH(hc, ha)] = 1
for q in blue(hc, ha, 420, lambda p: (p[:, 0] < hc[0] + 4) | (p[:, 2] > 127), 4.6):
    putH(q, 3.4 + rng.random() * 0.7, 1)
u_ = np.array([0.93, 0, -0.37]); c_ = np.array([38, 0, 108.])
dd = np.stack([Xr - c_[0], Yr - c_[1], Z - c_[2]], -1); al = dd @ u_; per = dd - al[..., None] * u_
w_ = 17 - 5.5 * np.clip((al + 4) / 20, 0, 1)                                    # к носу уже
L[(al / 19) ** 2 + (per[..., 1] / w_) ** 2 + ((per[..., 0] * u_[2] - per[..., 2] * u_[0]) / 16) ** 2 <= 1] = 1
L[(Z > 84) & (Z < 98) & (((Xr - 44) / 13) ** 2 + (Yr / 12) ** 2 <= ((Z - 76) / 22) ** 2)] = 1   # подбородок к груди (45°)
for k in np.linspace(-1, 1, 13): putH((55.6 - 1.6 * k * k, 3.0 * k, 95.5 + 1.3 * k * k), 0.5, 0)    # улыбка
for s in (1, -1):
    for k in np.linspace(0, 1, 4): putH((58.3 - 0.8 * k, 2.3 * s, 100.2 - 1.8 * k), 0.5, 0)          # ноздря-шов
    putH((45.5, 11.8 * s, 113.5), 3.7, 5)                                     # глаз — белая бусина под покраску
    # ухо: в сторону и чуть вверх (печать без поддержки)
    c = np.array([33, 21 * s, 114.]); d = np.stack([Xr - c[0], Yr - c[1], Z - c[2]], -1)
    t_ = 0.35 * s; yy = d[..., 1] * np.cos(t_) + d[..., 2] * np.sin(t_); zz = -d[..., 1] * np.sin(t_) + d[..., 2] * np.cos(t_)
    L[((d[..., 0] / 6) ** 2 + ((yy - 7 * s) / 9) ** 2 + (zz / 3.2) ** 2 <= 1) & (L == 0)] = 1
HEAD0 = L > 0
# ---------- рога: крупный завиток в вертикальной плоскости, глубокие рёбра; внутренняя сторона плоская (печать плашмя)
for s in (1, -1):
    t = np.linspace(0, 1, 700)
    phi = np.radians(70 + t * 400)
    Rc = 21 * (1 - 0.6 * t)
    cx, cz = 21, 115
    px = cx + Rc * np.cos(phi); pz = cz + Rc * np.sin(phi)
    py = s * (14 + 18 * np.clip(t / 0.22, 0, 1) ** 0.7)
    ar = s * 0.65; qx, qy = px - cx, py - s * 30                          # завиток развёрнут вперёд-наружу
    px, py = cx + qx * np.cos(ar) - qy * np.sin(ar), s * 30 + qx * np.sin(ar) + qy * np.cos(ar)
    rt = 9.0 - 4.8 * t
    sl_ = np.r_[0, np.cumsum(np.sqrt(np.diff(px) ** 2 + np.diff(py) ** 2 + np.diff(pz) ** 2))]
    for i in range(0, 700, 2):
        rib = 0.9 * np.abs(np.sin(sl_[i] * np.pi / 4.2)) ** 0.5
        putH((px[i], py[i], pz[i]), rt[i] - 1.0 + rib, 2, mask=HORN)
# ---------- пояс: швы-стежки сверху/снизу, жемчужный зигзаг, золотой зигзаг, красные и зелёные бусины
for z in BAND:
    for k in range(300):
        th = -np.pi + 2 * np.pi * k / 300; p = on_body(th, z)
        put(p, 0.7, 0)
        if k % 4 == 0:
            for dz in (-1.8, -0.9, 0.9, 1.8): put(on_body(th, z + dz, 0.2), 0.45, 0)
TH0, TH1, NP = 0.10, np.pi - 0.35, 9                                       # от груди назад; NP ромбов на сторону
for s in (1, -1):
    L_arc = TH1 - TH0
    for k in range(900):                                                   # двойной зигзаг: жемчуг сверху, золото параллельно ниже
        f = k / 899; th = s * (TH0 + f * L_arc); tri = np.abs((f * NP) % 1 * 2 - 1)
        if k % 9 == 0: put(on_body(th, 60 + 14 * tri, 1.2), 2.0, 1)
        if k % 9 == 4: put(on_body(th, 55.5 + 14 * tri, 1.2), 2.0, 2)
    for k in range(NP):
        f = (k + 0.5) / NP; th = s * (TH0 + f * L_arc)
        put(on_body(th, 73.5, 1.4), 2.5, 3)                                # красная — в верхней «V»
    for k in range(NP + 1):
        th = s * (TH0 + k / NP * L_arc)
        put(on_body(th, 66.5, 1.4), 2.5, 3 if k % 2 else 4)               # в нижнем ромбе — красная/зелёная
        put(on_body(th, 53, 1.4), 2.3, 4)                                  # зелёные внизу
# ---------- шарф: толстое вязаное кольцо + длинный хвост на груди
ax = np.array([0.33, 0, 0.94]); ax /= np.linalg.norm(ax); sc = np.array([25, 0, 86.])
d = np.stack([X - sc[0], Y - sc[1], Z - sc[2]], -1); h = d @ ax; rr = np.linalg.norm(d - h[..., None] * ax, axis=-1)
phi = np.arctan2(Y, X - sc[0])
u = phi * 30 / np.pi; v = h / 2.2
knit = 0.9 * np.abs(np.sin(np.pi * (u + 0.5 * np.abs((v % 2) - 1))))       # «косички» V
ring = ((rr - 19.5) / 7.4) ** 2 + (h / 7.2) ** 2 <= 1 + 0.14 * knit
seg = (phi + np.pi) / (2 * np.pi) * 12
stripe = np.where((seg % 3) < 2, 3, 4)
L[ring] = stripe[ring]
# 45° подпорка под кольцом (белая, не видна под шарфом)
for zc in np.arange(92, 78, -0.5):
    pass
# хвост: свисает с правой стороны груди до низа пояса, лежит на теле
xs_ = bc[0] + ba[0] * 1.05 * np.clip(1 - np.abs(Y / (ba[1] * 1.06)) ** EX - np.abs((Z - bc[2]) / ba[2]) ** EX, 0, None) ** (1 / EX)
xs_ = np.maximum(xs_, 0)
uu = (Y + 31) / 2.3; vv = Z / 2.4
kt = 0.8 * np.abs(np.sin(np.pi * (uu + 0.5 * np.abs((vv % 2) - 1))))
tail = (Z >= 44) & (Z <= 82) & (Y > -30) & (Y < -10) & (X > xs_ - 1.5) & (X < xs_ + 4.5 + kt) & (xs_ > 5)
tl = np.where((np.floor((88 - Z) / 6.5) % 3) == 2, 4, 3)
L[tail] = tl[tail]
np.savez_compressed('ram3.npz', L=L, H=HORN, o=np.array([X0, Y0, Z0]), p=P)
print('метки', np.bincount(L.ravel(), minlength=6)[1:])
