"""Вид по G-code: щиток согнут по дуге и стоит в основе. python3 vid.py файл.gcode картинка"""
import re, sys, math, numpy as np, trimesh, os
from PIL import Image, ImageDraw, ImageFont
D = os.path.dirname(os.path.abspath(__file__)); F, OUT = sys.argv[1:3]
RED = (22, 22, 24) if len(sys.argv) > 3 else (196, 24, 30)
COL = np.array([(16, 135, 62), RED, (226, 234, 214), (226, 160, 36)], float)
P = []; C = []; N = []; t = 1; x = y = z = 0.0; pr = False
for l in open(F):
    if l.startswith(';LAYER:'): pr = True
    if l[:2] in ('T0', 'T1', 'T2', 'T3'): t = int(l[1])
    if l[:2] not in ('G0', 'G1'): continue
    v = dict((a, float(b)) for a, b in re.findall(r'([XYZE])([-\d.]+)', l)); nx, ny = v.get('X', x), v.get('Y', y); z = v.get('Z', z)
    d = math.hypot(nx - x, ny - y)
    if pr and v.get('E', 0) > 0 and d > 0.05:
        w = v['E'] * 2.405 / d / 0.2; n = max(2, int(d / 0.13)); s = np.linspace(0, 1, n); ux, uy = (nx - x) / d, (ny - y) / d
        for a in (np.linspace(-1.4, 1.4, 5) if z > 0.9 else (0,)):
            q = w / 2 * math.sin(a); P.append(np.c_[x + (nx - x) * s - uy * q, y + (ny - y) * s + ux * q, np.full(n, z - 0.1 + 0.1 * math.cos(a))]); N.append(np.tile((-uy * math.sin(a), ux * math.sin(a), math.cos(a)), (n, 1))); C.append(np.full(n, t))
    x, y = nx, ny
P, N, C = np.concatenate(P), np.concatenate(N), COL[np.concatenate(C)]
R = 128.9; th = (P[:, 0] - 128) / R; r = R + P[:, 2]; zz = 128 + 59.6 - P[:, 1]
Q = np.c_[r * np.sin(th), r * np.cos(th) - R, zz]; M = np.c_[N[:, 0] * np.cos(th) + N[:, 2] * np.sin(th), -N[:, 0] * np.sin(th) + N[:, 2] * np.cos(th), -N[:, 1]]
L = trimesh.load(D + '/osnova_v2_40.stl'); s, fi = trimesh.sample.sample_surface(L, 1500000, seed=1); Q = np.r_[Q, s]; M = np.r_[M, L.face_normals[fi]]; C = np.r_[C, np.full((len(s), 3), 34.0)]
def view(az, el, W=900, H=900, sc=4.1, cen=(0, -30, 20)):
    # смотрим на носок: ось z щитка — к носку, y — вверх от щитка
    f = np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)]); up = np.array([0, 1.0, 0]); rx = np.cross(up, f); rx /= np.linalg.norm(rx); uy = np.cross(f, rx)
    q = Q - np.array(cen); u = (W / 2 + q @ rx * sc).astype(int); v = (H / 2 - q @ uy * sc).astype(int); dep = q @ f; nd = M @ f
    k = (u >= 1) & (u < W - 2) & (v >= 1) & (v < H - 2) & (nd > 0.0); lt = f + 0.55 * uy - 0.35 * rx; lt /= np.linalg.norm(lt); sh = 0.30 + 0.72 * np.clip(M @ lt, 0, 1) + 0.22 * np.clip(M @ lt, 0, 1) ** 18
    zb = np.full(W * H, -1e9); im = np.tile(np.array([62.0, 66, 74]), (W * H, 1)); idx = np.nonzero(k)[0]; idx = idx[np.argsort(dep[idx])]
    for a in (0, 1):
        for b in (0, 1):
            t_ = (v[idx] + b) * W + u[idx] + a; ok = dep[idx] >= zb[t_] - 0.15; im[t_[ok]] = np.clip(C[idx][ok] * sh[idx][ok, None], 0, 255); zb[t_[ok]] = dep[idx][ok]
    return im.reshape(H, W, 3).astype(np.uint8)
E = 0.80; a = [view(math.radians(d), E) for d in (-52, 0, 52)]; im = Image.fromarray(np.hstack(a)); d = ImageDraw.Draw(im); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 34)
for i, s in enumerate(('слева', 'прямо', 'справа')): d.text((20 + 900 * i, 16), s, font=f, fill='white')
im.save(OUT)
