import re, math, numpy as np, sys
from PIL import Image
F = sys.argv[1]; OUT = sys.argv[2]
P = []; Nn = []; x = y = z = 0.0
for l in open(F):
    if not l.startswith(('G1', 'G0')): continue
    m = dict(re.findall(r'([XYZE])(-?[\d.]+)', l))
    nx = float(m.get('X', x)); ny = float(m.get('Y', y)); z = float(m.get('Z', z))
    if l.startswith('G1') and 'E' in m and float(m['E']) > 0 and ('X' in m or 'Y' in m):
        L = math.hypot(nx - x, ny - y)
        if 0 < L < 30:
            n = max(1, int(L / 0.5)); s = np.linspace(0, 1, n, endpoint=False)
            px = x + (nx - x) * s; py = y + (ny - y) * s
            tx, ty = (nx - x) / L, (ny - y) / L; nn = np.array([ty, -tx, 0.])
            rr = np.c_[px - 128, py - 128]; sg = np.sign(rr @ nn[:2]); sg[sg == 0] = 1
            P.append(np.c_[px, py, np.full(n, z)]); Nn.append(np.outer(sg, nn))
    x, y = nx, ny
P = np.vstack(P); P[:, 0] -= 128; P[:, 1] -= 128; Nn = np.vstack(Nn)
def view(az, el_):
    S = 3.0; W = int(175 * S); H = int(300 * S); img = np.full((H, W, 3), 40.)
    a = math.radians(az); Rm = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]); el = math.radians(el_)
    q = P @ Rm.T; n = Nn @ Rm.T
    y2 = q[:, 1] * math.cos(el) - q[:, 2] * math.sin(el); z2 = q[:, 1] * math.sin(el) + q[:, 2] * math.cos(el)
    ny2 = n[:, 1] * math.cos(el) - n[:, 2] * math.sin(el); nz2 = n[:, 1] * math.sin(el) + n[:, 2] * math.cos(el)
    px = (W / 2 + q[:, 0] * S).astype(int); py = (H - 70 - z2 * S).astype(int)
    Lv = np.array([0.5, -0.75, 0.45]); Lv /= np.linalg.norm(Lv)
    d = np.clip(n[:, 0] * Lv[0] + ny2 * Lv[1] + nz2 * Lv[2], 0, 1)
    hv = np.array([0, -1, 0.]) + Lv; hv /= np.linalg.norm(hv)
    spec = np.clip(n[:, 0] * hv[0] + ny2 * hv[1] + nz2 * hv[2], 0, 1) ** 12
    base = np.where((P[:, 2] <= 27)[:, None], np.array([120, 122, 128.]), np.array([184, 96, 62.]))
    col = base * (0.25 + 0.75 * d)[:, None] + 255 * 0.55 * spec[:, None]
    ok = (px >= 0) & (px < W - 2) & (py >= 0) & (py < H - 2); o = np.argsort(y2[ok])[::-1]
    X_, Y_, c = px[ok][o], py[ok][o], col[ok][o]
    for dx in (0, 1, 2):
        for dy in (0, 1, 2): img[Y_ + dy, X_ + dx] = c
    return img
ims = [view(-25, 10), view(20, 22)]
Image.fromarray(np.hstack(ims).clip(0, 255).astype(np.uint8)).save(OUT); print('ok')
