"""Быстрый вид по рельефу (до файла для принтера): python3 vid_bystro.py рельеф.npz выход.png"""
import sys, math, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
import forma as f, uzor_z as u
def vid(D, az, el=8., s=5., W=1100, H=900, sub=3):
    C, N, O, L = D['C'], D['N'], D['O'], D['L']; P = np.dstack([C + N * (O + .25)[..., None], np.repeat(f.ZM[:, None], f.M, 1)]); a, e = math.radians(az), math.radians(el)
    r = np.array([-math.sin(a), math.cos(a), 0]); w = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)]); up = np.cross(w, r) * 1.; up = np.array([-math.sin(e) * math.cos(a), -math.sin(e) * math.sin(a), math.cos(e)])
    dz = np.gradient(P, axis=0); di = (np.roll(P, -1, 1) - np.roll(P, 1, 1)); n = np.cross(di, dz); n /= np.linalg.norm(n, axis=2)[..., None] + 1e-9
    col = np.array([u.CV[i] for i in range(u.NM)], float) / 255; col = col[L] ** 2.2; l1 = .35 * w - .5 * r + .9 * up; l1 /= np.linalg.norm(l1); sh = .42 + .75 * np.clip((n * l1).sum(2), 0, 1); hv = w + l1; hv /= np.linalg.norm(hv); gl = .18 * np.clip((n * hv).sum(2), 0, 1) ** 30; K = np.clip(col * sh[..., None] + gl[..., None], 0, 1)
    im = np.ones((H * W, 3)) * .82; zb = np.full(H * W, -1e9)
    for kk in range(sub):
        for ii in range(sub):
            a1, b1 = kk / sub, ii / sub; Q = P[:-1] * (1 - a1) + P[1:] * a1; Q = Q * (1 - b1) + np.roll(Q, -1, 1) * b1; x = ((Q @ r) * s + W / 2).astype(int).ravel(); y = (H * .5 - (Q @ up - 72) * s).astype(int).ravel(); d = (Q @ w).ravel(); m = (x >= 0) & (x < W) & (y >= 0) & (y < H) & ((n[:-1] @ w).ravel() > -.2); j = y[m] * W + x[m]; o = np.argsort(d[m]); j, dd, c = j[o], d[m][o], K[:-1].reshape(-1, 3)[m][o]; vis = dd > zb[j] - 1e-6; j, dd, c = j[vis], dd[vis], c[vis]; im[j] = c; zb[j] = dd
    return Image.fromarray((255 * im.reshape(H, W, 3) ** (1 / 2.2)).astype(np.uint8))
if __name__ == '__main__':
    D = dict(np.load(sys.argv[1])); A = [vid(D, q) for q in (-90, 90)]; o = Image.new('RGB', (2210, 900), 'white'); [o.paste(a, (1110 * i, 0)) for i, a in enumerate(A)]; o.save(sys.argv[2])
