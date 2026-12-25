"""Вид по объёму: python3 vid.py папка выход.png — четыре ракурса, как на картинке владельца."""
import sys, numpy as np
from PIL import Image
from skimage.measure import marching_cubes
from scipy import ndimage as nd
D = sys.argv[1]; F = np.load(D + '/F.npy'); C = np.load(D + '/C.npy'); o = np.load(D + '/os.npz'); st = o['x'][1] - o['x'][0]; m = nd.gaussian_filter(np.clip(F, -2, 2), .6)
V, f, N, _ = marching_cubes(m, 0); T = V[f]; a, b = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; n = np.cross(a, b); ar = np.linalg.norm(n, axis=1); r = np.random.default_rng(1)
G = np.array(np.gradient(m)); 
def tochki(M):
    i = r.choice(len(f), M, p=ar / ar.sum()); w = r.random((M, 2)); w = np.where(w.sum(1)[:, None] > 1, 1 - w, w); p = T[i, 0] + a[i] * w[:, :1] + b[i] * w[:, 1:]; g = -np.stack([nd.map_coordinates(G[k], p.T, order=1) for k in range(3)], 1); g /= np.linalg.norm(g, axis=1)[:, None] + 1e-9
    j = tuple(np.clip(np.round(p - g * .6).astype(int), 0, np.array(C.shape) - 1).T); return p * st + [o['x'][0], o['y'][0], o['z'][0]], g, C[j]
P, g, c = tochki(9000000); PAL = np.array([[0, 0, 0], [38, 38, 42], [36, 82, 168], [205, 42, 52], [240, 240, 236]], float)
def kadr(e, up, W=1100, H=860, s=3.6):
    e = np.array(e, float); e /= np.linalg.norm(e); r_ = np.cross(up, e); r_ /= np.linalg.norm(r_); u = np.cross(e, r_); q = P - [0, 0, 50]; X = (q @ r_ * s + W / 2).astype(int); Y = (H / 2 - q @ u * s).astype(int); z = q @ e; v = (g @ e > -.05) & (X >= 0) & (X < W) & (Y >= 0) & (Y < H); i = np.nonzero(v)[0]; i = i[np.argsort(z[i])]
    im = np.full((H, W, 3), 246.); lt = e * .55 + u * .75 + r_ * -.35; lt /= np.linalg.norm(lt); sh = .42 + .62 * np.clip(g[i] @ lt, 0, 1); im[Y[i], X[i]] = np.clip(PAL[c[i]] * sh[:, None], 0, 255); return Image.fromarray(np.stack([nd.median_filter(im[..., k], 3) for k in range(3)], -1).astype(np.uint8))
f_ = Image.open('/root/.claude/uploads/ad066143-3e20-5ec4-8667-cc54b6dff996/f233e235-image.jpg').convert('RGB'); o_ = Image.new('RGB', (1960, 1960), 'white'); R = [((40, 160, 480, 380), (1, 0, .12), (0, 0, 1), 3.05), ((650, 30, 890, 480), (0, 0, 1), (0, 1, 0), 1.55), ((40, 620, 480, 930), (.8, .62, .62), (0, 0, 1), 2.95), ((550, 665, 990, 875), (0, 0, -1), (1, 0, 0), 3.05)]
for i, (b, e, u, s) in enumerate(R): t = f_.crop(b); t.thumbnail((970, 485)); t = t.resize((int(t.width * min(970 / t.width, 485 / t.height)), int(t.height * min(970 / t.width, 485 / t.height))), 3); o_.paste(t, ((970 - t.width) // 2, i * 490)); o_.paste(kadr(e, u, 970, 485, s), (985, i * 490))
o_.save(sys.argv[2])
