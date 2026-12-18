import sys, numpy as np
from PIL import Image
d = np.load(sys.argv[1]); V, F, S = d['VB'], d['FB'], d['SB']
T = V[F]; C = T.mean(1); Nn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-9
PAL = np.array([[0, 0, 0], [240, 236, 226], [232, 176, 32], [198, 40, 40], [31, 122, 67]], float)
W = 700; out = []
C0 = (C.max(0) + C.min(0)) / 2
for yaw in (-2.6, -1.2, 0.4, 2.0):
    cy, sy = np.cos(yaw), np.sin(yaw)
    R = np.array([[cy, sy, 0], [-sy * .94, cy * .94, -.34], [-sy * .34, cy * .34, .94]])
    q = (C - C0) @ R.T; n = Nn @ R.T
    sc = W * 0.9 / np.ptp(V, 0).max()
    u = (q[:, 0] * sc + W / 2).astype(int); v = (W / 2 - q[:, 2] * sc).astype(int)
    ok = (u >= 0) & (u < W) & (v >= 0) & (v < W) & (n[:, 1] < 0)
    o = np.argsort(q[ok, 1])[::-1]; idx = np.where(ok)[0][o]
    img = np.full((W, W, 3), 20.0)
    sh = np.clip(-n[idx, 1] * 0.7 + n[idx, 2] * 0.3 + 0.25, 0.2, 1)[:, None]
    col = PAL[S[idx]] * sh
    for du in (0, 1):
        for dv in (0, 1):
            img[np.clip(v[idx] + dv, 0, W - 1), np.clip(u[idx] + du, 0, W - 1)] = col
    out.append(img)
Image.fromarray(np.clip(np.hstack(out), 0, 255).astype(np.uint8)).save(sys.argv[2])
