"""Вид щитка на шлёпке, по нитям из G-code. Чёрная шлёпка под ним условная (форма верха, на которую щиток рассчитан)."""
import re, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
import forma as f
mp = np.load('/tmp/claude-0/s/129253375569/scratchpad/mul/map_deti.npz'); XS, C1, VC, PP, XT = [float(mp[k]) for k in ('XS', 'C1', 'VC', 'PP', 'XT')]; KD = f.KD
COL = np.array([(240, 190, 26), (200, 24, 26), (22, 140, 60), (236, 236, 232), (52, 54, 60)], float); P, N, C = [], [], []; t = 1; x = y = z = 0.; pr = False
for l in open('Lico_zvenya_1zh_2kr_3zel_4bel.gcode'):
    if l.startswith(';LAYER:'): pr = True
    if re.match(r'T\d$', l): t = int(l[1])
    if l[:2] not in ('G0', 'G1'): continue
    v = dict((a, float(b)) for a, b in re.findall(r'([XYZE])([-\d.]+)', l)); nx, ny = v.get('X', x), v.get('Y', y); z = v.get('Z', z); d = math.hypot(nx - x, ny - y)
    if pr and v.get('E', 0) > 0 and d > .03 and ny > 128 and nx < XT:
        n = max(2, int(d / .13) + 1); s = np.linspace(0, 1, n); ux, uy = (nx - x) / d, (ny - y) / d
        for a in np.linspace(-1.5, 1.5, 5): P.append(np.c_[x + (nx - x) * s - uy * .225 * math.sin(a), y + (ny - y) * s + ux * .225 * math.sin(a), np.full(n, z - .1 + .1 * math.cos(a))]); N.append(np.tile((-uy * math.sin(a), ux * math.sin(a), math.cos(a)), (n, 1))); C.append(np.full(n, t))
    x, y = nx, ny
P, N, C = np.concatenate(P), np.concatenate(N), np.concatenate(C); s = XS - P[:, 0]; v = C1 + VC - P[:, 1]; h = P[:, 2] - .4 + .6; Q = np.zeros_like(P); M = np.zeros_like(P); kk = np.where(np.abs(s) > 5.5 * PP, np.sign(s) * np.minimum(8, np.round(np.abs(s) / PP * 2) / 2), np.clip(np.round(s / PP), -5, 5))
for k in np.unique(kk):
    m = kk == k; a = np.array([k * f.P]); n = f.normal(a)[0]; tn = np.cross(n, f.AX); p = f.surf(a, f.yfold(a))[0]; tn = tn if tn @ (f.surf(a + .1, f.yfold(a))[0] - p) > 0 else -tn; p = (p - f.AX * (p @ f.AX)) * KD
    Q[m] = p + np.outer(v[m], f.AX) + np.outer(h[m], n) + np.outer(s[m] - k * PP, tn); M[m] = -np.outer(N[m, 0], tn) - np.outer(N[m, 1], f.AX) + np.outer(N[m, 2], n)
d = np.load('/tmp/claude-0/s/129253375569/scratchpad/mul/deti.npz'); V, F = d['V'] * KD, d['F']; T = V[F[:, :3]]; nr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ar = np.linalg.norm(nr, axis=1) + 1e-9; rg = np.random.default_rng(1); fi = rg.choice(len(F), 2600000, p=ar / ar.sum()); r = rg.random((len(fi), 2)); r[r.sum(1) > 1] = 1 - r[r.sum(1) > 1]
fl = rg.random(len(fi)) < .5; T2 = V[F[fi][:, [0, 2, 3]]]; T1 = T[fi]; T1 = np.where(fl[:, None, None], T2, T1); S = T1[:, 0] + (T1[:, 1] - T1[:, 0]) * r[:, :1] + (T1[:, 2] - T1[:, 0]) * r[:, 1:]
Q = np.r_[Q, S]; M = np.r_[M, nr[fi] / ar[fi, None]]; C = np.r_[C, np.full(len(S), 4)]; two = C == 4
def view(v, W=1000, H=860, sc=7.4, cen=(0, 40, 36)):
    fw = np.array(v) / np.linalg.norm(v); rx = np.cross([0, 0, 1.], fw); rx /= np.linalg.norm(rx); uy = np.cross(fw, rx); q = Q - np.array(cen); u = (W / 2 + q @ rx * sc).astype(int); w = (H / 2 - q @ uy * sc).astype(int); dep = q @ fw; nd = M @ fw; Mn = np.where((two & (nd < 0))[:, None], -M, M)
    k = (u >= 0) & (u < W - 2) & (w >= 0) & (w < H - 2) & (two | (nd > 0)); lt = fw + .8 * uy - .3 * rx; lt /= np.linalg.norm(lt); b = np.clip(Mn @ lt, 0, 1); sh = .35 + .7 * b + .2 * b ** 20; idx = np.nonzero(k)[0]; idx = idx[np.argsort(dep[idx])]; zb = np.full(W * H, -1e9); im = np.tile(np.array([120., 128, 138]), (W * H, 1))
    for a in (0, 1):
        for e in (0, 1): t_ = (w[idx] + e) * W + u[idx] + a; ok = dep[idx] >= zb[t_] - .2; im[t_[ok]] = np.clip(COL[C[idx][ok]] * sh[idx][ok, None], 0, 255); zb[t_[ok]] = dep[idx][ok]
    return im.reshape(H, W, 3).astype(np.uint8)
A = [((-.60, .70, .36), 'Слева'), ((.60, .70, .36), 'Справа'), ((0, .8, .6), 'Прямо'), ((-1, .05, .25), 'Сбоку')]; I = [view(a) for a, _ in A]
o = Image.fromarray(np.vstack([np.hstack(I[:2]), np.hstack(I[2:])])); D = ImageDraw.Draw(o); ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34)
for i, (_, s_) in enumerate(A): D.text((20 + 1000 * (i % 2), 16 + 860 * (i // 2)), s_, font=ft, fill='white')
o.save('vid_zvenya.png')
