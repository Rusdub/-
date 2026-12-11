"""Баран 2027 в стиле образца, под печать без поддержек. Воксели 0.5 мм, метки: 1 белый, 2 золото, 3 красный, 4 зелёный (и глаза)."""
import numpy as np, scipy.ndimage as nd
from PIL import Image, ImageDraw, ImageFont
P = 0.5
X0, X1, Y0, Y1, Z0, Z1 = -66, 84, -64, 64, 0, 156
xs = np.arange(X0, X1, P); ys = np.arange(Y0, Y1, P); zs = np.arange(Z0, Z1, P)
X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
L = np.zeros(X.shape, np.uint8)
rng = np.random.default_rng(7)
def ell(c, a): return ((X - c[0]) / a[0]) ** 2 + ((Y - c[1]) / a[1]) ** 2 + ((Z - c[2]) / a[2]) ** 2 <= 1
def sph(c, r):
    r2 = r * r; i0 = [max(0, int((c[k] - r - o) / P)) for k, o in enumerate((X0, Y0, Z0))]; i1 = [int((c[k] + r - o) / P) + 2 for k, o in enumerate((X0, Y0, Z0))]
    sl = tuple(slice(a, b) for a, b in zip(i0, i1))
    m = (X[sl] - c[0]) ** 2 + (Y[sl] - c[1]) ** 2 + (Z[sl] - c[2]) ** 2 <= r2
    return sl, m
def put(c, r, lab, only_empty=False):
    sl, m = sph(c, r)
    if only_empty: m &= L[sl] == 0
    L[sl][m] = lab
# ---------- подставка: снежный диск + «2027» золотом спереди
R = np.hypot(X, Y)
snow = 15 + 2.2 * np.sin(X / 6.3) * np.sin(Y / 5.1) + 1.4 * np.sin(X / 3.1 + Y / 4.3)
L[(R <= 60) & (Z <= 12)] = 1
L[(R <= 57 - (Z - 12) * 0.9) & (Z > 12) & (Z <= snow) ] = 1
L[(R > 60) & (R <= 61) & (Z <= 11) & (Z >= 1)] = 1                      # фаска не нужна: край прямой
img = Image.new('L', (400, 120), 0); d = ImageDraw.Draw(img)
try: f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 110)
except Exception: f = ImageFont.load_default()
d.text((200, 60), '2027', fill=255, font=f, anchor='mm'); T = np.array(img) > 128
ang = np.arctan2(Y, X)                                                # спереди — +X
u = (-ang) * 60 / 40 * 400 / 1.0                                       # 40 мм текста по дуге
col_ = (200 + (ang * 60) / 52 * 400).astype(int); row_ = ((11 - Z) / 9 * 120).astype(int)
ok = (np.abs(ang) < 0.5) & (R > 59.5) & (R <= 61.2) & (Z > 2) & (Z < 11) & (col_ >= 0) & (col_ < 400) & (row_ >= 0) & (row_ < 120)
txt = np.zeros_like(ok); txt[ok] = T[row_[ok], col_[ok]]
L[txt] = 2
# ---------- ноги с копытцами (толстые, прямо в подставку)
legs = [(24, 17), (24, -17), (-26, 17), (-26, -17)]
for lx, ly in legs:
    rr = np.hypot(X - lx, Y - ly)
    L[(rr <= 9.5 - 0.02 * (Z - 12)) & (Z >= 10) & (Z <= 44)] = 1
    L[(rr > 8.2) & (rr <= 9.2) & (Z >= 12) & (Z <= 20)] = 1             # копытце чуть шире
    L[(np.abs((X - lx) * 1) < 0.6) & (rr <= 9.3) & (Z > 13) & (Z < 19) & (X > lx)] = 0   # щель копытца спереди
# ---------- тело: овал + свод между ногами (45°) вместо висящего живота
bc, ba = (-2, 0, 62), (46, 32, 27)
body = ell(bc, ba)
dl = np.min([np.hypot(X - lx, Y - ly) - 8 for lx, ly in legs], 0)
inside_fp = ((X - bc[0]) / ba[0]) ** 2 + ((Y - bc[1]) / ba[1]) ** 2 <= 0.92
arch = inside_fp & (Z >= 38 + np.clip(dl, 0, None) * 1.0) & (Z <= bc[2])
L[body | arch] = 1
L[ell(bc, (ba[0] * 1.07, ba[1] * 1.08, ba[2] * 1.0)) & (Z > 47) & (Z < 76)] = 1
# ---------- шерсть-«барашки» по телу (кроме пояса с бусинами) и по голове
def surf_pts(c, a, n, zone):
    u = rng.normal(size=(n * 4, 3)); u /= np.linalg.norm(u, axis=1, keepdims=True)
    p = np.array(c) + u * np.array(a); p = p[zone(p)]
    keep = []                                                          # синий шум: не ближе 6.5 мм
    for q in p:
        if all(np.sum((q - k) ** 2) > 6.0 ** 2 for k in keep[-400:]): keep.append(q)
        if len(keep) >= n: break
    return keep
band = lambda p: (p[:, 2] > 47) & (p[:, 2] < 76)
for q in surf_pts(bc, ba, 900, lambda p: ~band(p) & (p[:, 2] > 36) & ~((p[:, 0] > 24) & (p[:, 2] > 64))):
    put(q, 4.3 + rng.random() * 0.8, 1, True) if 44 < q[2] < 79 else put(q, 4.3 + rng.random() * 0.8, 1)
# ---------- голова: шапка шерсти + гладкая мордочка
hc = (40, 0, 104)
L[ell(hc, (22, 24, 22))] = 1
for q in surf_pts(hc, (20, 22, 21), 300, lambda p: (p[:, 0] < 46) | (p[:, 2] > 116)):
    put(q, 4.0 + rng.random() * 0.6, 1)
fc = (53, 0, 93)
L[ell(fc, (17, 18.5, 19))] = 1
L[ell((64, 0, 85), (10, 12.5, 10))] = 1                                   # нос-мордочка
# подбородок под 45°: заполняем под мордочкой конусом к шее
chin = (Z >= 72) & (Z < 86) & (((X - 54) / 14) ** 2 + (Y / 13) ** 2 <= ((Z - 64) / 22) ** 2)
L[chin] = 1
# шея
L[ell((30, 0, 80), (17, 20, 16))] = 1
# уши — вниз-вбок, толстые (печать без поддержки)
for s in (1, -1):
    c = np.array([47, 25 * s, 97]); a = np.array([7, 12, 4.5])
    d0 = np.stack([X - c[0], Y - c[1], Z - c[2]], -1)
    th = -0.45 * s; cy, sy = np.cos(th), np.sin(th)                     # наклон вниз
    yy = d0[..., 1] * cy - d0[..., 2] * sy; zz = d0[..., 1] * sy + d0[..., 2] * cy
    L[(d0[..., 0] / a[0]) ** 2 + (yy / a[1]) ** 2 + (zz / a[2]) ** 2 <= 1] = 1
# ---------- рога: спираль сбоку, рифлёные, середина завитка залита (печать без нависания)
for s in (1, -1):
    t = np.linspace(0, 1, 500)
    th = np.pi * 0.55 + t * 2.15 * np.pi                                # от макушки назад-вниз-вперёд-вверх
    rad = 17 * (1 - 0.72 * t)
    cx, cz = 32, 101
    px = cx + rad * np.cos(th) * -1; pz = cz + rad * np.sin(th)
    py = s * (21 + 7 * np.sin(np.pi * np.minimum(t * 1.3, 1)) + 2 * t)
    rt = 6.5 - 3.6 * t
    sl_ = np.r_[0, np.cumsum(np.hypot(np.diff(px), np.diff(pz)))]
    for i in range(0, 500, 2):
        rib = 1.3 * abs(np.sin(sl_[i] * np.pi / 3.2))
        put((px[i], py[i], pz[i]), rt[i] - 1.1 + rib, 2)
    # заливка середины завитка — тонкий диск в плоскости рога
    m = (np.hypot(X - cx, Z - cz) < 9) & (np.abs(Y - s * 29) < 2.5)
    L[m] = 2
# ---------- глаза — круглые бусины
for s in (1, -1): put((63.5, 10.5 * s, 95), 4.4, 5)                # лунка под чёрную бусину 8 мм (вклеить)
# мелкая улыбка-шов (бороздка)
for k in np.linspace(-1, 1, 9): put((73.6 - 1.5 * k * k, 4.5 * k, 81 + 1.2 * k * k), 0.75, 0)
# ---------- шарф: вязаное кольцо + хвост на груди, полосы красный/зелёный
ax = np.array([0.55, 0, 0.83]); ax /= np.linalg.norm(ax)
sc_c = np.array([32, 0, 76])
d0 = np.stack([X - sc_c[0], Y - sc_c[1], Z - sc_c[2]], -1)
h = d0 @ ax; rr = np.linalg.norm(d0 - h[..., None] * ax, axis=-1)
phi = np.arctan2(Y, (X - sc_c[0]))
knit = 1.6 * np.abs(np.sin(phi * 34 + 2.2 * np.abs(np.sin(h * 0.6))))
ring = ((rr - 21) / 6.5) ** 2 + (h / 6) ** 2 <= 1 + knit / 5
stripe = (np.floor((phi + np.pi) / (2 * np.pi) * 14) % 2).astype(int)
L[ring & (stripe == 0)] = 3; L[ring & (stripe == 1)] = 4
# ---------- пояс с бусинами: зигзаги жемчуга, золото в узлах, красные/зелёные в ромбах
def on_body(theta, z):
    t = (z - bc[2]) / ba[2]; k = np.sqrt(max(0, 1 - t * t))
    return np.array([bc[0] + ba[0] * 1.07 * k * np.cos(theta), ba[1] * 1.08 * k * np.sin(theta), z]), k
N = 22
for side in (1, -1):
    for i in range(N + 1):
        th0 = side * (0.3 + i / N * (np.pi - 0.75))
        for j in range(8):
            f = j / 8
            th = th0 + side * f * (np.pi - 0.75) / N
            z1 = 62 + 12 * abs(2 * (i % 2 + f if i % 2 == 0 else 1 - f) - 1) if False else 0
        # жемчужины на двух зигзагах
    for zz_line in (0, 1):
        for k in range(150):
            f = k / 149; th = side * (0.28 + f * (np.pi - 0.62))
            tri = np.abs(((f * 9 + zz_line * 0.5) % 1) * 2 - 1)
            z = 54 + 16 * tri
            p, kk = on_body(th, z); n = (p - np.array(bc)) / np.array(ba) ** 2; n /= np.linalg.norm(n)
            if k % 2 == 0: put(p + n * 1.0, 2.3, 1)
    for k in range(9 * 2 + 1):
        f = k / 18; th = side * (0.28 + f * (np.pi - 0.62))
        for z, lab, r in ((62, 2, 2.7), (54, 2, 2.5), (70, 2, 2.5)):
            if z != 62 and k % 2: continue
            if z == 62 and k % 2 == 0: lab, r = (3 if (k // 2) % 2 else 4), 2.8
            p, _ = on_body(th, z); n = (p - np.array(bc)) / np.array(ba) ** 2; n /= np.linalg.norm(n)
            put(p + n * 0.9, r, lab)
# швы-заплатки (бороздки со стежками) по краям пояса
for z in (47.5, 76.5):
    for k in range(260):
        th = -np.pi + 2 * np.pi * k / 260
        p, _ = on_body(th, z)
        if p[0] > 30: continue
        n = (p - np.array(bc)) / np.array(ba) ** 2; n /= np.linalg.norm(n)
        put(p + n * 0.4, 0.55, 0)
        if k % 6 == 0:
            for dz in (-1.6, 1.6): put(p + n * 0.5 + np.array([0, 0, dz]), 0.5, 0)
# ---------- хвост шарфа поверх пояса
# хвост: лежит на груди слева от мордочки (не висит в воздухе)
xs_ = bc[0] + ba[0] * 1.08 * np.sqrt(np.clip(1 - (Y / (ba[1] * 1.08)) ** 2 - ((Z - bc[2]) / ba[2]) ** 2, 0, None))
tail = (Z >= 44) & (Z <= 74) & (Y > -25) & (Y < -10) & (X > xs_ - 1) & (X < xs_ + 5 + 0.9 * np.abs(np.sin(Y * 1.6 + (Z % 3))))
tail &= ~((Z < 48) & ((np.floor(Y) % 3) == 0))                          # бахрома
tst = (np.floor((74 - Z) / 7) % 2).astype(int)
L[tail & (tst == 0)] = 3; L[tail & (tst == 1)] = 4
for zz in np.arange(44, 74, 1.0):
    pass
np.savez_compressed('ram2.npz', L=L, o=np.array([X0, Y0, Z0]), p=P)
print('метки', np.bincount(L.ravel(), minlength=5)[1:], 'габарит', L.shape)
