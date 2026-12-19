import pickle, numpy as np, shapely, sys
from PIL import Image, ImageFilter
from scipy import ndimage
D, HGT, COL = pickle.load(open(sys.argv[1], 'rb'))
S = 4; Rr = 118; N = 2 * Rr * S
xs = (np.arange(N) + 0.5) / S - Rr; X, Y = np.meshgrid(xs, -xs)
H = np.full((N, N), -1.0); C = np.zeros((N, N), '<U1')
for k in sorted(D, key=lambda q: HGT[q]):
    m = shapely.contains_xy(D[k], X, Y); H[m] = HGT[k]; C[m] = COL[k]
inside = H >= 0
Hs = ndimage.gaussian_filter(np.where(inside, H, 0), 1.6)
gy, gx = np.gradient(Hs); L = np.array([-0.6, 0.6, 0.55]); L /= np.linalg.norm(L)
nx, ny, nz = -gx * 3, gy * 3, np.ones_like(gx); nn = np.sqrt(nx**2 + ny**2 + nz**2)
sh = np.clip((nx * L[0] + ny * L[1] + nz * L[2]) / nn, 0, 1)
r = np.hypot(X, Y)
base = {'K': (88, 58, 40), 'Y': (196, 158, 82), 'W': (250, 232, 196), 'G': (40, 200, 255)}
img = np.zeros((N, N, 3)); 
for c, v in base.items():
    m = C == c; img[m] = np.array(v) * (0.55 + 0.6 * sh[m, None]) if c in 'KY' else np.array(v)
# свет за окнами: ярче к центру окна
W = C == 'W'; img[W] *= (0.85 + 0.15 * np.cos(np.clip((r[W] - 93) / 14, -1.5, 1.5)))[:, None]
# свечение надписи
G = (C == 'G').astype(float); halo = ndimage.gaussian_filter(G, 6) * 1.4
img += halo[..., None] * np.array([20, 120, 200]); img = np.clip(img, 0, 255)
img[~inside] = (58, 56, 54)
Image.fromarray(img.astype(np.uint8)).resize((700, 700), Image.LANCZOS).save(sys.argv[2])
