# Реалистичный вид: поверхность модели, слои 0.2 мм как валики PETG, цвета по деталям
import numpy as np
from scipy.ndimage import zoom
from PIL import Image, ImageFilter
import sys
d = np.load(sys.argv[1])
G, T, Z, TH = d["G"], d["T"], d["Z"], d["TH"]; Zf, Zr = float(d["Zf"]), float(d["Zr"])
up = 2
T2 = zoom(T, (up, up), order=1); G2 = zoom(G, (up, up), order=1)
Z2 = np.linspace(Z[0], Z[-1], T2.shape[0]); TH2 = np.arange(T2.shape[1]) * 2 * np.pi / T2.shape[1]
X = T2 * np.cos(TH2)[None]; Y = T2 * np.sin(TH2)[None]; ZZ = np.repeat(Z2[:, None], len(TH2), 1)
P = np.stack([X, Y, ZZ], -1)
du = np.roll(P, -1, 1) - np.roll(P, 1, 1); dv = np.gradient(P, axis=0)
Nn = np.cross(du, dv); Nn /= np.linalg.norm(Nn, axis=-1, keepdims=True)
lay = np.sin(2 * np.pi * ZZ / 0.2) * 0.35                       # валики слоёв
Nn[..., 2] += lay; Nn /= np.linalg.norm(Nn, axis=-1, keepdims=True)
C = np.zeros(P.shape); C[:] = [0x1F, 0x7A, 0x43]
YM2 = zoom(d['YM'].astype(float), (up, up), order=0)[:T2.shape[0], :T2.shape[1]] > 0.5
C[((T2 - G2) > 0.12) & YM2] = [0xF2, 0xB0, 0x10]
C[ZZ < Zf] = [0xC6, 0x28, 0x28]; C[ZZ > Zr] = [0x6A, 0x2C, 0x91]
INC = np.array([0x3A, 0x18, 0x55])
if 'CI' in d.files:
    PAL = np.array([[0x6A, 0x2C, 0x91], [0xB2, 0x3A, 0x2A], [0x1F, 0x7A, 0x43], [0xF2, 0xB0, 0x10]])
    C = PAL[zoom(d['CI'], (up, up), order=0)[:T2.shape[0], :T2.shape[1]]].astype(float); INC = PAL[d['CI'][-1, 0]] * 0.6
C /= 255
pitch = np.radians(-12); cp, sp = np.cos(pitch), np.sin(pitch)
L = np.array([-0.55, -0.75, 0.5]); L /= np.linalg.norm(L); V = np.array([0, -cp, -sp])
Hh = L + np.array([0, -1, 0.2]); Hh /= np.linalg.norm(Hh)
lam = np.clip(Nn @ L, 0, 1); fill = np.clip(Nn @ np.array([0.7, -0.5, 0.1]), 0, 1) * 0.22
spec = np.clip(Nn @ Hh, 0, 1) ** 30 * 0.35
# мягкое затенение впадин
from scipy.ndimage import gaussian_filter
occ = np.clip(0.8 + (T2 - gaussian_filter(T2, 6)) * 0.2, 0.55, 1.0)
col = np.clip(C * (0.16 + 0.88 * lam + fill)[..., None] * occ[..., None] + spec[..., None], 0, 1)
vis = (Nn @ V) > -0.05
sc = 6.0
Px, Py, Pz = P[..., 0][vis], P[..., 1][vis], P[..., 2][vis]; cc = col[vis]
D = Py * cp + Pz * sp; Yv = -Pz * cp + Py * sp
Wd, Hd = int(200 * sc), int(275 * sc)
px = (Px * sc + Wd / 2).astype(int); py = (Yv * sc + 255 * sc).astype(int)
img = np.zeros((Hd, Wd, 3)); zb = np.full(Hd * Wd, 1e9); imf = img.reshape(-1, 3)
o = np.argsort(-D); px, py, D, cc = px[o], py[o], D[o], cc[o]
for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
    qx, qy = px + dx, py + dy; ok = (qx >= 0) & (qx < Wd) & (qy >= 0) & (qy < Hd); k = qy[ok] * Wd + qx[ok]
    imf[k] = cc[ok]; zb[k] = np.minimum(zb[k], D[ok])
# горло изнутри: тёмный эллипс
mask = (zb.reshape(Hd, Wd) < 1e8)
r_in = float(d['RIN']) if 'RIN' in d.files else 54.8; yy, xx = np.mgrid[0:Hd, 0:Wd]
ctr = (-240 * cp) * sc + 255 * sc
ell = ((xx - Wd / 2) / (r_in * sc)) ** 2 + ((yy - ctr) / (r_in * abs(sp) * sc)) ** 2 < 1
inside = ell & ~mask
img[inside] = INC / 255 * (0.35 + 0.4 * ((yy[inside] - ctr) / (r_in * abs(sp) * sc) + 1) / 2)[:, None]
mask |= inside
bg = np.linspace(0.94, 0.86, Hd)[:, None, None] * np.ones((1, Wd, 3))
floor_y = 255 * sc + 0 * sc
bg[int(floor_y) + 6:] = np.linspace(0.70, 0.62, Hd - int(floor_y) - 6)[:, None, None]
sh = np.exp(-(((xx - Wd / 2) / (80 * sc)) ** 2 + ((yy - floor_y - 10) / (9 * sc)) ** 2) * 2)
out = np.where(mask[:, :, None], img, bg * (1 - 0.45 * sh[:, :, None]))
im = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
im = im.resize((im.width * 2 // 3, im.height * 2 // 3), Image.LANCZOS)
im.save(sys.argv[2], quality=92); print(im.size)
