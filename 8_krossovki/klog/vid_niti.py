"""Вид по нитям из готового файла: python3 vid_niti.py файл.gcode выход.png [слева=0]. Сверху — готовая вещь, снизу — на столе с опорами PLA."""
import sys, re, numpy as np
from PIL import Image
R = []; x = y = z = 0.; t = 0; ty = ''; rx = re.compile(r'([XYZE])(-?[\d.]+)')
for l in open(sys.argv[1], errors='ignore'):
    if l[0] == ';':
        if l.startswith(';TYPE:'): ty = l[6:].strip()
    elif l[0] == 'T' and l[1:2].isdigit(): t = int(l[1])
    elif l[:3] in ('G1 ', 'G0 '):
        d = dict(rx.findall(l.split(';')[0])); nx, ny = float(d.get('X', x)), float(d.get('Y', y)); z = float(d.get('Z', z))
        if float(d.get('E', 0)) > 0 and (nx, ny) != (x, y) and ty not in ('PRIME-TOWER', 'SKIRT') and not (nx > 215 and ny > 215): R.append((x, y, nx, ny, z, t))
        x, y = nx, ny
R = np.array(R); PAL = np.array([[200, 200, 205], [35, 80, 225], [225, 45, 40], [60, 185, 85]], float)
def pts(R, st=.2):
    n = np.maximum(1, np.ceil(np.hypot(R[:, 2] - R[:, 0], R[:, 3] - R[:, 1]) / st)).astype(int); i = np.repeat(np.arange(len(R)), n); k = (np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + .5) / n[i]; return np.c_[R[i, 0] + (R[i, 2] - R[i, 0]) * k, R[i, 1] + (R[i, 3] - R[i, 1]) * k, R[i, 4]].astype(np.float32), R[i, 5].astype(int)
def kadr(P, C, az, el, W=1100, H=850):
    a, e = np.radians(az), np.radians(el); r = np.array([np.cos(a), np.sin(a), 0]); f = np.array([-np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), -np.sin(e)]); up = np.cross(r, f); u, v = P @ r, P @ up; m = min(.94 * H / np.ptp(v), .94 * W / np.ptp(u)); X = (W / 2 + (u - (u.min() + u.max()) / 2) * m).astype(int); Y = (H / 2 - (v - (v.min() + v.max()) / 2) * m).astype(int); D = -(P @ f)
    Z = np.full((H, W), -1e9); K = np.zeros((H, W), int); j = np.argsort(D, kind='stable'); s = max(1, int(np.ceil(m * .22)))
    for dx in range(-s, s + 1):
        for dy in range(-s, s + 1): x2, y2 = np.clip(X[j] + dx, 0, W - 1), np.clip(Y[j] + dy, 0, H - 1); q = np.full((H, W), -1e9); q[y2, x2] = D[j]; c = np.zeros((H, W), int); c[y2, x2] = C[j]; b = q > Z + 1e-3; Z = np.where(b, q, Z); K = np.where(b, c, K)
    from scipy.ndimage import gaussian_filter as GF
    bg = Z < -1e8; Zs = np.where(bg, Z[~bg].min(), Z); S = GF(Zs, 1.2); gy, gx = np.gradient(S * m); n = np.stack([-gx, gy, np.ones_like(gx) * 1.0], -1); n /= np.linalg.norm(n, axis=2)[..., None]; L = np.array([-.45, .6, .66]); sh = .35 + .75 * np.clip(n @ L, 0, 1); I = PAL[K] * sh[..., None]; I[bg] = 240; return Image.fromarray(I.clip(0, 255).astype(np.uint8))
A, CA = pts(R[R[:, 5] > 0]); B, CB = pts(R); m = A[:, 0] < 135; A1, C1 = A[m], CA[m]; o = Image.new('RGB', (2220, 1720), 'white')
if not (len(sys.argv) > 3 and sys.argv[3] == '1'): V = (118, 62, 200)
else: V = (-118 + 360, -62, 160)
for k, i in enumerate((kadr(A1, C1, V[0], 32), kadr(A1, C1, V[1], 12), kadr(A1, C1, 0, 89), kadr(B, CB, V[0], 28))): o.paste(i, (k % 2 * 1120, k // 2 * 870))
o.save(sys.argv[2])
