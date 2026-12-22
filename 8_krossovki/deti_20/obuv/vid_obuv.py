"""Вид собранной обуви: подошва, верх, ремешок и щиток — по нитям из G-code."""
import re, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
import gen_obuv as g, forma as f
K = g.KD if hasattr(g, 'KD') else f.KD; COL = np.array([(240, 190, 26), (200, 24, 26), (22, 140, 60), (236, 236, 232), (58, 60, 68)], float)
def read(F, keep, st):
    P, N, C = [], [], []; t = 1; x = y = z = 0.; pr = False
    for l in open(F):
        if l.startswith(';LAYER:'): pr = True
        if re.match(r'T\d$', l): t = int(l[1])
        if l[:2] not in ('G0', 'G1'): continue
        v = dict((a, float(b)) for a, b in re.findall(r'([XYZE])([-\d.]+)', l)); nx, ny = v.get('X', x), v.get('Y', y); z = v.get('Z', z); d = math.hypot(nx - x, ny - y)
        if pr and v.get('E', 0) > 0 and d > .03 and keep(nx, ny):
            n = max(2, int(d / st) + 1); s = np.linspace(0, 1, n); ux, uy = (nx - x) / d, (ny - y) / d
            for a in np.linspace(-1.5, 1.5, 4): P.append(np.c_[x + (nx - x) * s - uy * .225 * math.sin(a), y + (ny - y) * s + ux * .225 * math.sin(a), np.full(n, z - .15 + .15 * math.cos(a))]); N.append(np.tile((-uy * math.sin(a), ux * math.sin(a), math.cos(a)), (n, 1))); C.append(np.full(n, t))
        x, y = nx, ny
    return np.concatenate(P), np.concatenate(N), np.concatenate(C)
def lay(s, v, h, M):                                        # выкройка -> поверхность
    a = s / K; n = f.normal(a); p0 = f.surf(a, f.yfold(a)); tn = np.cross(n, f.AX); tn *= np.where((tn[:, 0] >= 0) == (s >= 0), 1, 1)[:, None]; c = np.cross(f.AX, n); e = np.where((c[:, :1] > 0), c, -c)
    p = (p0 - f.AX * (p0 @ f.AX)[:, None]) * K; return p + v[:, None] * f.AX + h[:, None] * n - np.array([0, 0, g.DZ]), M[:, :1] * e + M[:, 1:2] * f.AX + M[:, 2:] * n
G = 'Obuv_v2_nosok_zakryt_TPU_slot2.gcode'; A = [];
bb = lambda T, r: [min(r[0] * T[0] + r[1] * T[1], 1e9)]
P, N, C = read(G, lambda x, y: x < 104 and not (x > 101.4 and False), .2); m = P[:, 0] < 103.9; P, N = P[m], N[m]
from shapely import affinity, contains_xy
U = affinity.affine_transform(g.UP, g.TUP).buffer(.6); inU = lambda P: contains_xy(U, P[:, 0], P[:, 1])
P, N, C = read(G, lambda x, y: x < 232, .2); u = inU(P)
so = ~u; A.append((P[so] - (g.TSO[4], g.TSO[5], 0), N[so], np.full(so.sum(), 4)))
q, M = P[u], N[u]; v = q[:, 0] - g.TUP[4]; e = q[:, 1] - g.TUP[5]; sg = np.linspace(0, 130, 5201); s = np.sign(e) * np.interp(np.abs(e), g.flat(sg), sg); a = lay(s, v, q[:, 2] - g.TT, np.c_[M[:, 1], M[:, 0], M[:, 2]]); A.append((*a, np.full(len(q), 4)))
print('верх собран: низ язычков z %.1f, полуширина до %.1f; прорезь дно 2.1, X %.1f..%.1f' % (a[0][:, 2].min(), np.abs(a[0][:, 0]).max(), g.XT0, g.XT1))
mp = np.load('/tmp/claude-0/s/129253375569/scratchpad/mul/map_deti.npz'); XS, C1, VC, PP, XT = [float(mp[k]) for k in ('XS', 'C1', 'VC', 'PP', 'XT')]
P, N, C = read('../Lico_zvenya_1zh_2kr_3zel_4bel.gcode', lambda x, y: y > 128 and x < XT, .13); s = XS - P[:, 0]; v = C1 + VC - P[:, 1]; h = P[:, 2]; kk = np.where(np.abs(s) > 5.5 * PP, np.sign(s) * 6, np.clip(np.round(s / PP), -5, 5))
Q = np.zeros_like(P); MM = np.zeros_like(P)
for k in np.unique(kk):
    m = kk == k; c = np.sign(k) * min(abs(k) * PP, 44.5); a = np.array([c / K]); n = f.normal(a)[0]; b = np.cross(f.AX, n); b = b if b[0] > 0 else -b; p = f.surf(a, f.yfold(a))[0]; p = (p - f.AX * (p @ f.AX)) * K - np.array([0, 0, g.DZ])
    Q[m] = p + np.outer(v[m], f.AX) + np.outer(h[m] + .3, n) + np.outer(s[m] - c, b); MM[m] = -np.outer(N[m, 0], b) - np.outer(N[m, 1], f.AX) + np.outer(N[m, 2], n)
A.append((Q, MM, C))
# ремешок: прорезь — пятка — прорезь, по гладкой дуге
P, N, C = read(G, lambda x, y: x > 234, .2); w = P[:, 0] - g.TST[4]; L = P[:, 1] - g.TST[5]; zz = 34.
xs_ = float(f.surf(np.array([g.s_at(g.YS, zz) / K]), np.array([g.YS / K]))[0, 0] * K); c = np.array([(xs_ + 1.0, g.YS + 6), (xs_ + 2.8, g.YS - 4), (44, -40), (38.5, -70), (31, -91), (17, -102), (0, -105.5)]); c = np.r_[c, (c * (-1, 1))[::-1][1:]]
from scipy.interpolate import splprep, splev
tc = splprep(c.T, s=0)[0]; cc = np.array(splev(np.linspace(0, 1, 2000), tc)).T; ll = np.r_[0, np.cumsum(np.hypot(*np.diff(cc, axis=0).T))]; print('ремешок: путь вокруг пятки %.0f мм, длина ремешка %.0f' % (ll[-1], g.LS))
l0 = L + ll[-1] / 2; ok = (l0 > 0) & (l0 < ll[-1]); l0, w, h, M = l0[ok], w[ok], P[ok, 2], N[ok]; X = np.c_[np.interp(l0, ll, cc[:, 0]), np.interp(l0, ll, cc[:, 1])]; d = np.c_[np.interp(l0 + .5, ll, cc[:, 0]), np.interp(l0 + .5, ll, cc[:, 1])] - X; d /= np.hypot(*d.T)[:, None] + 1e-9; no = np.c_[d[:, 1], -d[:, 0]]; no = np.where((no * (X + (0, 40))).sum(1)[:, None] > 0, no, -no)
A.append((np.c_[X + no * h[:, None], zz + w], np.c_[no * M[:, 2:] + d * M[:, 1:2], M[:, 0]], np.full(len(w), 4)))
Q, M, C = [np.concatenate(z) for z in zip(*A)]
def view(v, W=1000, H=800, sc=4.6, cen=(0, 0, 30)):
    fw = np.array(v, float) / np.linalg.norm(v); rx = np.cross([0, 0, 1.], fw); rx /= np.linalg.norm(rx); uy = np.cross(fw, rx); q = Q - np.array(cen); u = (W / 2 + q @ rx * sc).astype(int); w = (H / 2 - q @ uy * sc).astype(int); dep = q @ fw; nd = M @ fw; Mn = np.where((nd < 0)[:, None], -M, M)
    k = (u >= 0) & (u < W - 2) & (w >= 0) & (w < H - 2); lt = fw + .8 * uy - .3 * rx; lt /= np.linalg.norm(lt); b = np.clip(Mn @ lt, 0, 1); sh = .3 + .75 * b + .35 * b ** 16; i = np.nonzero(k)[0]; i = i[np.argsort(dep[i])]; im = np.tile(np.array([150., 160, 172]), (W * H, 1))
    for a in (0, 1):
        for e in (0, 1): im[(w[i] + e) * W + u[i] + a] = np.clip(COL[C[i]] * sh[i][:, None], 0, 255)
    return im.reshape(H, W, 3).astype(np.uint8)
V = [((-.62, .62, .42), 'Слева спереди'), ((.62, .62, .42), 'Справа спереди'), ((-1, 0, .12), 'Сбоку'), ((0, 1, .02), 'Носок прямо')]; I = [view(a) for a, _ in V]; o = Image.fromarray(np.vstack([np.hstack(I[:2]), np.hstack(I[2:])])); D = ImageDraw.Draw(o); ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 32)
for i, (_, t) in enumerate(V): D.text((20 + 1000 * (i % 2), 14 + 800 * (i // 2)), t, font=ft, fill='white')
o.save('vid_obuv.png')
