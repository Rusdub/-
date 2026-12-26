"""Готовая вещь по нитям из файлов: python3 vid_niti.py корпус.gcode подошва.gcode выход.png левый(0/1) [опоры] [cx cy cx2 cy2 угол]. Ракурсы как на картинке владельца; подошва вставлена в корпус."""
import sys, re, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as GF
fk, fp, OUT, lev = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] == '1'; OP = 'опоры' in sys.argv; n_ = [float(q) for q in sys.argv[5:] if q != 'опоры']; cx, cy, cx2, cy2, w = n_ if n_ else (131.5, 129.3, 128, 128, 45); rx = re.compile(r'([XYZE])(-?[\d.]+)'); a = np.radians(w)
def chit(f, cx, cy, dz, skip):
    R = []; x = y = z = 0.; t = 0; ty = ''; ms = ''
    for l in open(f, errors='ignore'):
        c = l[0]
        if c == ';':
            if l.startswith(';TYPE:'): ty = l[6:].strip()
            elif l.startswith(';MESH:'): ms = l.strip().split('/')[-1][:-4]
        elif c == 'T' and l[1:2].isdigit(): t = int(l[1])
        elif c == 'G' and l[1] in '01' and l[2] == ' ':
            d = dict(rx.findall(l.split(';')[0])); nx, ny = float(d.get('X', x)), float(d.get('Y', y)); z = float(d.get('Z', z))
            if float(d.get('E', 0)) > 0 and (nx, ny) != (x, y) and ty not in ('PRIME-TOWER', 'SKIRT', 'FILL') and ms not in skip: R.append((x, y, nx, ny, z + dz, t))
            x, y = nx, ny
    R = np.array(R)
    def tr(X, Y): X, Y = X - cx, Y - cy; u, v = X * np.cos(a) + Y * np.sin(a), -X * np.sin(a) + Y * np.cos(a); return (-u if lev else u), v
    x0, y0 = tr(R[:, 0], R[:, 1]); x1, y1 = tr(R[:, 2], R[:, 3]); L = np.hypot(x1 - x0, y1 - y0); n = np.maximum(1, np.ceil(L / .32)).astype(int); i = np.repeat(np.arange(len(R)), n); k = (np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + .5) / n[i]; return np.c_[x0[i] + (x1 - x0)[i] * k, y0[i] + (y1 - y0)[i] * k, R[i, 4] - .1].astype(np.float32), R[i, 5].astype(int)
A = [chit(fk, cx, cy, 0, () if OP else ('part3', 'part4', 'part5'))] + ([chit(fp, cx2, cy2, 10.3, ())] if fp != '-' else []); P = np.concatenate([q[0] for q in A]); C = np.concatenate([q[1] for q in A]); PAL = np.array([[44, 44, 48], [36, 82, 168], [205, 42, 52], [240, 240, 236]], float); print('точек', len(P))
def kadr(e, up, W, H, s):
    e = np.array(e, float); e /= np.linalg.norm(e); r = np.cross(up, e); r /= np.linalg.norm(r); u = np.cross(e, r); q = P - np.float32([0, 0, 55]); X = (q @ r * s + W / 2).astype(int); Y = (H / 2 - q @ u * s).astype(int); D = q @ e * s; g = int(np.ceil(s * .2)); Z = np.full(H * W, -1e9); K = np.zeros(H * W, int); o = np.argsort(D, kind='stable'); X, Y, D, c = X[o], Y[o], D[o], C[o]
    for dx in range(-g, g + 1):
        for dy in range(-g, g + 1):
            xx, yy = X + dx, Y + dy; m = (xx >= 0) & (xx < W) & (yy >= 0) & (yy < H); j = yy[m] * W + xx[m]; z_ = np.full(H * W, -1e9); z_[j] = D[m]; k_ = np.zeros(H * W, int); k_[j] = c[m]; b = z_ > Z + .01; Z = np.where(b, z_, Z); K = np.where(b, k_, K)
    Z = Z.reshape(H, W); K = K.reshape(H, W); bg = Z < -1e8; Zs = GF(np.where(bg, Z[~bg].min(), Z), .9); gy, gx = np.gradient(Zs); N = np.stack([-gx, gy, np.ones_like(gx)], -1); N /= np.linalg.norm(N, axis=2)[..., None]; sh = .38 + .72 * np.clip(N @ np.array([-.4, .62, .67]), 0, 1); I = PAL[K] * sh[..., None]; I[bg] = 245; return Image.fromarray(I.clip(0, 255).astype(np.uint8))
o = Image.new('RGB', (2220, 1740), 'white')
for k_, q in enumerate((((1, 0, .12), (0, 0, 1), 3.6), ((0, 0, 1), (0, 1, 0), 2.8), ((.8, .62, .62), (0, 0, 1), 3.5), ((0, 0, -1), (1, 0, 0), 3.6))): o.paste(kadr(q[0], q[1], 1100, 860, q[2]), (k_ % 2 * 1120, k_ // 2 * 880))
o.save(OUT)
