"""Вид по объёму: python3 vid.py папка выход.png — четыре ракурса, как на картинке владельца."""
import sys, numpy as np
from PIL import Image
from skimage.measure import marching_cubes
from scipy import ndimage as nd
D = sys.argv[1]; import os; T_ = os.environ.get('CHTO', 'vse'); F = np.load(D + '/F.npy'); S_ = np.load(D + '/S.npy'); F = {'vse': F, 'korpus': F, 'podoshva': np.full_like(F, -9)}[T_]; S_ = np.full_like(S_, -9) if T_ == 'korpus' else S_; C = np.load(D + '/C.npy'); C = np.where(S_ > F, 1, C).astype(np.uint8); F = np.maximum(F, S_); o = np.load(D + '/os.npz'); st = o['x'][1] - o['x'][0]; m = nd.gaussian_filter(np.clip(F, -2, 2), .6)
V, f, N, _ = marching_cubes(m, 0); T = V[f]; aa, bb = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; n = np.cross(aa, bb); ar = np.linalg.norm(n, axis=1); r = np.random.default_rng(1)
G = np.array(np.gradient(m)); 
Pv = T.mean(1); nf = -np.stack([nd.map_coordinates(G[k], Pv.T, order=1) for k in range(3)], 1); PAL = np.array([[0, 0, 0], [40, 40, 44], [38, 84, 170], [205, 42, 52], [240, 240, 236]], float); OX = np.array([o['x'][0], o['y'][0], o['z'][0]])
def kadr(e, up, W=1100, H=860, s=3.6, M=9000000):
    e = np.array(e, float); e /= np.linalg.norm(e); r_ = np.cross(up, e); r_ /= np.linalg.norm(r_); u = np.cross(e, r_); lt = e * .55 + u * .75 + r_ * -.35; lt /= np.linalg.norm(lt); im = np.full((H * W, 3), 246.); zb = np.full(H * W, -1e9)
    vis = np.nonzero(nf @ e > -.02)[0]; pr = ar[vis] * (np.abs(nf[vis] @ e) / (np.linalg.norm(nf[vis], axis=1) + 1e-9) + .15); pr /= pr.sum()
    for _ in range(3):
        i = r.choice(vis, M // 3, p=pr); w = r.random((len(i), 2)); w = np.where(w.sum(1)[:, None] > 1, 1 - w, w); p = T[i, 0] + aa[i] * w[:, :1] + bb[i] * w[:, 1:]; q = p * st + OX - [0, 0, 50]; X = (q @ r_ * s + W / 2).astype(int); Y = (H / 2 - q @ u * s).astype(int); z = q @ e; k = np.nonzero((X >= 0) & (X < W) & (Y >= 0) & (Y < H))[0]; k = k[np.argsort(z[k])]; id_ = Y[k] * W + X[k]
        L_ = np.full(H * W, -1); L_[id_] = k; g_ = np.nonzero(L_ >= 0)[0]; k = L_[g_]; ok = z[k] > zb[g_]; g_, k = g_[ok], k[ok]; pk = p[k]; g = -np.stack([nd.map_coordinates(G[j_], pk.T, order=1) for j_ in range(3)], 1); g /= np.linalg.norm(g, axis=1)[:, None] + 1e-9
        c = C[tuple(np.clip(np.round(pk - g * .6).astype(int), 0, np.array(C.shape) - 1).T)]; sh = .42 + .62 * np.clip(g @ lt, 0, 1); im[g_] = np.clip(PAL[c] * sh[:, None], 0, 255); zb[g_] = z[k]
    im = im.reshape(H, W, 3); return Image.fromarray(np.stack([nd.median_filter(im[..., k], 3) for k in range(3)], -1).astype(np.uint8))
f_ = Image.open('/root/.claude/uploads/ad066143-3e20-5ec4-8667-cc54b6dff996/f233e235-image.jpg').convert('RGB')
if T_ != 'vse':                                                              # одна часть: сбоку и сверху-сбоку
    o_ = Image.new('RGB', (1760, 760), 'white'); o_.paste(kadr((1, 0, .113), (0, 0, 1), 1000, 760, 3.3), (0, 0)); o_.paste(kadr((.7, -.45, .62), (0, 0, 1), 760, 760, 2.7), (1000, 0)); o_.save(sys.argv[2]); sys.exit()
if len(sys.argv) > 3:                                                        # крупно бок рядом с картинкой
    t = f_.crop((40, 175, 480, 380)); t = t.resize((1760, 820), 3); o_ = Image.new('RGB', (1760, 1660), 'white'); o_.paste(t, (0, 0)); o_.paste(kadr((1, 0, .113), (0, 0, 1), 1760, 820, 5.70, 24000000), (0, 840)); o_.save(sys.argv[3])
o_ = Image.new('RGB', (1960, 1960), 'white'); R = [((40, 160, 480, 380), (1, 0, .12), (0, 0, 1), 3.05), ((650, 30, 890, 480), (0, 0, 1), (0, 1, 0), 1.55), ((40, 620, 480, 930), (.8, .62, .62), (0, 0, 1), 2.95), ((550, 665, 990, 875), (0, 0, -1), (1, 0, 0), 3.05)]
for i, (b, e, u, s) in enumerate(R): t = f_.crop(b); t.thumbnail((970, 485)); t = t.resize((int(t.width * min(970 / t.width, 485 / t.height)), int(t.height * min(970 / t.width, 485 / t.height))), 3); o_.paste(t, ((970 - t.width) // 2, i * 490)); o_.paste(kadr(e, u, 970, 485, s), (985, i * 490))
o_.save(sys.argv[2])
