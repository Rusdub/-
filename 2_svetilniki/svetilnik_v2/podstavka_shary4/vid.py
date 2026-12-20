import re, math, numpy as np, trimesh, sys
from PIL import Image
F = sys.argv[1]; OUT = sys.argv[2]
P = []; Nn = []; C = []; t = 'T1'; x = y = z = 0.0
COL = {'T0': np.array([236, 90, 190.]), 'T1': np.array([105, 62, 42.])}
for l in open(F):
    if l[:1] == 'T' and l[1:2].isdigit(): t = l.strip(); continue
    if not l.startswith(('G1', 'G0')): continue
    m = dict(re.findall(r'([XYZE])(-?[\d.]+)', l))
    nx = float(m.get('X', x)); ny = float(m.get('Y', y)); z = float(m.get('Z', z))
    if l.startswith('G1') and 'E' in m and float(m['E']) > 0 and ('X' in m or 'Y' in m):
        L = math.hypot(nx - x, ny - y)
        if 0 < L < 30:
            n = max(1, int(L / 0.6)); s = np.linspace(0, 1, n, endpoint=False)
            px = x + (nx - x) * s; py = y + (ny - y) * s
            tx, ty = (nx - x) / L, (ny - y) / L; nn = np.array([ty, -tx, 0.])
            rr = np.c_[px - 128, py - 128]
            sg = np.sign(rr @ nn[:2]); sg[sg == 0] = 1
            P.append(np.c_[px, py, np.full(n, z)]); Nn.append(np.outer(sg, nn)); C.append(np.tile(COL.get(t, COL['T1']), (n, 1)))
    x, y = nx, ny
P = np.vstack(P); P[:, :2] -= 128; Nn = np.vstack(Nn); C = np.vstack(C); ZT = P[:, 2].max()
SX, SZ = 236 / 152.6, 156 / 124.5
pl = trimesh.load('../plafon_scaled.stl'); v = pl.vertices.copy()
v[:, 0] = (v[:, 0] - 128) * SX; v[:, 1] = (v[:, 1] - 128) * SX; v[:, 2] = v[:, 2] * SZ + ZT; pl.vertices = v
pp, fi = trimesh.sample.sample_surface(pl, 1500000)
P = np.vstack([P, pp]); Nn = np.vstack([Nn, pl.face_normals[fi]]); C = np.vstack([C, np.tile([236, 90, 190.], (len(pp), 1))])
S = 2.0; W = int(300 * S); H = int((ZT + 175) * S)
img = np.full((H, W, 3), 245.)
a = math.radians(-25); Rm = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]); el = math.radians(10)
q = P @ Rm.T; n = Nn @ Rm.T
y2 = q[:, 1] * math.cos(el) - q[:, 2] * math.sin(el); z2 = q[:, 1] * math.sin(el) + q[:, 2] * math.cos(el)
ny2 = n[:, 1] * math.cos(el) - n[:, 2] * math.sin(el); nz2 = n[:, 1] * math.sin(el) + n[:, 2] * math.cos(el)
px = (W / 2 + q[:, 0] * S).astype(int); py = (H - 15 - z2 * S).astype(int)
Lv = np.array([0.4, -0.8, 0.45]); Lv /= np.linalg.norm(Lv)
sh = 0.35 + 0.65 * np.clip(n[:, 0] * Lv[0] + ny2 * Lv[1] + nz2 * Lv[2], 0, 1)
ok = (px >= 0) & (px < W) & (py >= 0) & (py < H); o = np.argsort(y2[ok])[::-1]
X_, Y_, col = px[ok][o], py[ok][o], (C[ok] * sh[ok][:, None])[o]
for dx in (0, 1):
    for dy in (0, 1): img[np.clip(Y_ + dy, 0, H - 1), np.clip(X_ + dx, 0, W - 1)] = col
Image.fromarray(img.clip(0, 255).astype(np.uint8)).save(OUT); print(img.shape)
