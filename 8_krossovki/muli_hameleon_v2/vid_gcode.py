"""Вид по G-code: щиток согнут на место, основа — модель. python3 vid_gcode.py имя картинка"""
import re, sys, math, os, numpy as np
from PIL import Image, ImageDraw, ImageFont
import forma as f
NM, OUT = sys.argv[1:3]; mp = np.load('/tmp/claude-0/s/129253375569/scratchpad/mul/map_%s.npz' % NM); XC, VC, HB = float(mp['XC']), float(mp['VC']), float(mp['HB'])
COL = np.array([(178, 16, 24), (24, 24, 27), (16, 128, 58), (232, 232, 228), (30, 31, 35)], float)
P, C, N = [], [], []; t = 1; x = y = z = 0.0; pr = False
for l in open(NM + '.gcode'):
    if l.startswith(';LAYER:'): pr = True
    if l[:2] in ('T0', 'T1', 'T2', 'T3'): t = int(l[1])
    if l[:2] not in ('G0', 'G1'): continue
    v = dict((a, float(b)) for a, b in re.findall(r'([XYZE])([-\d.]+)', l)); nx, ny = v.get('X', x), v.get('Y', y); z = v.get('Z', z); d = math.hypot(nx - x, ny - y)
    if pr and v.get('E', 0) > 0 and d > 0.03 and (z > HB - 0.05):
        n = max(2, int(d / 0.16) + 1); s = np.linspace(0, 1, n); ux, uy = (nx - x) / d, (ny - y) / d
        for a in np.linspace(-1.5, 1.5, 5): P.append(np.c_[x + (nx - x) * s - uy * .22 * math.sin(a), y + (ny - y) * s + ux * .22 * math.sin(a), np.full(n, z - 0.1 + 0.1 * math.cos(a))]); N.append(np.tile((-uy * math.sin(a), ux * math.sin(a), math.cos(a)), (n, 1))); C.append(np.full(n, t))
    x, y = nx, ny
P, N, C = np.concatenate(P), np.concatenate(N), np.concatenate(C); m = P[:, 0] < (float(mp['XT']) if 'XT' in mp else 999); P, N, C = P[m], N[m], C[m]; s = 128 - P[:, 0] + XC; v = 128 - P[:, 1] + VC; h = P[:, 2] - HB; Q = np.zeros_like(P); M = np.zeros_like(P); kk = np.round(s / f.P)
for k in np.unique(kk):
    m = kk == k; a = np.array([k * f.P]); n = f.normal(a)[0]; tn = np.cross(n, f.AX); tn = tn if tn[0] * 1 + tn[2] * (-np.sign(k + .01)) > 0 or k == 0 and tn[0] > 0 else -tn
    p = f.surf(a, f.yfold(a))[0]; p = p - f.AX * (p @ f.AX); Q[m] = p + np.outer(v[m], f.AX) + np.outer(h[m], n) + np.outer(s[m] - k * f.P, tn); M[m] = np.outer(-N[m, 0], tn) + np.outer(-N[m, 1], f.AX) + np.outer(N[m, 2], n)
d = np.load('/tmp/claude-0/s/129253375569/scratchpad/mul/v2%s.npz' % ('_m' if f.MELKO else '')); V, F, c = d['V'], d['F'], d['C']; T = V[F[:, :3]]; ce = V[F].mean(1); vv = ce @ f.AX
nr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ar = np.linalg.norm(nr, axis=1) + 1e-9; keep = (c == 5) | (c == 6) | ((ce[:, 2] < 44) & (c == 4)); fi = np.random.default_rng(1).choice(np.nonzero(keep)[0], 2200000, p=ar[keep] / ar[keep].sum()); r = np.random.default_rng(2).random((len(fi), 2)); r[r.sum(1) > 1] = 1 - r[r.sum(1) > 1]
q4 = r; S = T[fi, 0] + (T[fi, 1] - T[fi, 0]) * r[:, :1] + (T[fi, 2] - T[fi, 0]) * r[:, 1:]; flip = np.random.default_rng(3).random(len(fi)) < .5; T2 = V[F[fi][:, [0, 2, 3]]]; S2 = T2[:, 0] + (T2[:, 1] - T2[:, 0]) * r[:, :1] + (T2[:, 2] - T2[:, 0]) * r[:, 1:]; S[flip] = S2[flip]
Q = np.r_[Q, S]; M = np.r_[M, nr[fi] / ar[fi, None]]; two = np.r_[np.zeros(len(P), bool), np.ones(len(S), bool)]; C = np.r_[C, np.full(len(S), 4)]
def view(v, W=1000, H=820, sc=5.0, cen=(0, 62, 48)):
    fw = np.array(v) / np.linalg.norm(v); rx = np.cross([0, 0, 1.0], fw); rx /= np.linalg.norm(rx); uy = np.cross(fw, rx); q = Q - np.array(cen); u = (W / 2 + q @ rx * sc).astype(int); w = (H / 2 - q @ uy * sc).astype(int); dep = q @ fw; nd = M @ fw; Mn = np.where((two & (nd < 0))[:, None], -M, M)
    k = (u >= 0) & (u < W - 2) & (w >= 0) & (w < H - 2) & (two | (nd > 0)); lt = fw + .8 * uy - .3 * rx; lt /= np.linalg.norm(lt); b = np.clip(Mn @ lt, 0, 1); sh = .30 + .75 * b + .25 * b ** 20; idx = np.nonzero(k)[0]; idx = idx[np.argsort(dep[idx])]; zb = np.full(W * H, -1e9); im = np.tile(np.array([66.0, 71, 80]), (W * H, 1))
    for a in (0, 1):
        for e in (0, 1): t_ = (w[idx] + e) * W + u[idx] + a; ok = dep[idx] >= zb[t_] - .2; im[t_[ok]] = np.clip(COL[C[idx][ok]] * sh[idx][ok, None], 0, 255); zb[t_[ok]] = dep[idx][ok]
    return im.reshape(H, W, 3).astype(np.uint8)
im = Image.fromarray(np.hstack([view((-.60, .70, .36)), view((.60, .70, .36))])); im.save(OUT); print(im.size)
