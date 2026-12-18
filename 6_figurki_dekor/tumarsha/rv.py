import trimesh, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
s = trimesh.load('m.glb'); K = 245 / 130 * 1000; P = 4.0      # px/mm
W, H = int(245 * P) + 40, int(229 * P) + 40
Z = np.full((H, W), -1.0); ID = np.zeros((H, W), int); N = np.zeros((H, W, 3))
for pid, (n, g) in enumerate(sorted(s.geometry.items())):
    v = g.vertices * K; X = v[:, 0] * P + 20; Yp = -v[:, 2] * P + 20; D = v[:, 1]
    fn = g.face_normals
    for f, nn in zip(g.faces, fn):
        if nn[1] < 0.05: continue
        xs, ys, ds = X[f], Yp[f], D[f]
        x0, x1 = int(xs.min()), int(np.ceil(xs.max())); y0, y1 = int(ys.min()), int(np.ceil(ys.max()))
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        (ax, bx, cx), (ay, by, cy) = xs, ys
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9: continue
        l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
        l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
        l3 = 1 - l1 - l2; m = (l1 >= -1e-3) & (l2 >= -1e-3) & (l3 >= -1e-3)
        d = l1 * ds[0] + l2 * ds[1] + l3 * ds[2]
        sub = Z[y0:y1 + 1, x0:x1 + 1]; m &= d > sub; m &= (gy < H) & (gx < W)
        sub[m] = d[m]; ID[y0:y1 + 1, x0:x1 + 1][m] = pid + 1; N[y0:y1 + 1, x0:x1 + 1][m] = nn
np.savez('zb.npz', Z=Z, ID=ID, N=N)
print('ok', (ID > 0).sum())
