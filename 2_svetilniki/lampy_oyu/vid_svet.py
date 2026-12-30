"""Рядом: фото | вид днём | лампа включена. python3 vid_svet.py N(1-4) путей [одна часть H]. Свет через абажур посчитан по толщине пластика из G-code (ослабление в e раз на 1,1 мм)."""
import os, sys, subprocess, math, re, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as gf
T = os.path.dirname(os.path.abspath(__file__)); n, spp = int(sys.argv[1]), sys.argv[2]; N = ('', 'Dombyra', 'Saukele', 'Torsyk', 'Shanyrak')[n]; HP = (0, 46., 22., 30., 28.)[n]; HK = (0, 238.9, 235.8, 227.6, 200.3)[n]; Z0 = HP + HK - 19.4
f = [T + '/%s_%s.gcode' % (N, q) for q in ('1_podstavka_v3_legkaya_slot3_PLA' if n == 1 else '1_podstavka_v3_chasha_slot2_PLA', '2_korpus_v2_slot2_PLA', '3_abazhur_v%d_slot4_PLA' % {1: 2, 2: 2, 3: 4, 4: 3}[n])]; f[2] = sys.argv[3] if len(sys.argv) > 3 else f[2]; dv = len(sys.argv) > 3; W, H = 850, 1200; ze, fo, zc = 330, 3.25, 205; den = T + '/_den%d.png' % n
subprocess.run([sys.executable, T + '/vid.py', den, spp, str(W), str(H), str(ze), str(fo), str(zc), f[0] + ':0', f[1] + ':%g' % HP, f[2] + ':%g:0:s%s' % (Z0, '3' if dv else '')], check=True, cwd=T); D = np.asarray(Image.open(den).convert('RGB')).astype(float) / 255; os.remove(den)
r_ = re.compile(r'([XYZE])(-?\d*\.?\d+)'); x = y = z = 0.; S = []; on = False; tl = 3
for l in open(f[2]):
    on |= l.startswith(';LAYER')
    if l[0] == 'T': tl = int(l[1])
    if l[:3] in ('G0 ', 'G1 '):
        q = dict(r_.findall(l)); nx, ny, z = float(q.get('X', x)), float(q.get('Y', y)), float(q.get('Z', z)); e = float(q.get('E', 0))
        if on and e > 0 and (nx, ny) != (x, y) and z < 200 and not (dv and x > 225 and y > 225): S.append((x - 128, y - 128, nx - 128, ny - 128, z + Z0, e * 2.405 * (2.2 if dv and tl == 2 else 1)))
        x, y = nx, ny
S = np.array(S); L = np.hypot(S[:, 2] - S[:, 0], S[:, 3] - S[:, 1]); k = np.maximum(1, (L / .25).astype(int)); i = np.repeat(np.arange(len(S)), k); t = (np.arange(len(i)) - np.repeat(np.r_[0, np.cumsum(k)[:-1]], k) + .5) / k[i]
X = S[i, 0] + (S[i, 2] - S[i, 0]) * t; Y = S[i, 1] + (S[i, 3] - S[i, 1]) * t; Z = S[i, 4]; V = S[i, 5] / k[i]; m = Y < 0; X, Y, Z, V = X[m], Y[m], Z[m], V[m]
eye = np.array((0, -1700., ze)); d = np.array((0, 0., zc)) - eye; d /= np.linalg.norm(d); u = np.array((0, d[2], -d[1])) * -1; u = u if u[2] > 0 else -u
P = np.c_[X, Y, Z] - eye; w = P @ d; px = W / 2 + P[:, 0] / w * fo * H; py = H / 2 - (P @ u) / w * fo * H; s = fo * H / w
A = np.zeros((H, W)); np.add.at(A, (np.clip(py.astype(int), 0, H - 1), np.clip(px.astype(int), 0, W - 1)), V * s * s); A = gf(A, .8)                             # мм пластика на пути луча
from scipy.ndimage import binary_erosion as be; ma = gf(be(A > .15, iterations=2).astype(float), 1.); r = np.hypot((np.arange(W)[None] - W / 2), (np.arange(H)[:, None] - (H / 2 - ((np.array((0, 0, Z0 + 55.)) - eye) @ u) / 1700 * fo * H))); sv = .55 + .9 * np.exp(-(r / 210) ** 2); G = np.exp(-A / 1.1) * sv
G = np.clip(G, 0, 1.2)[..., None]; b_ = np.clip((A - .75) / .9, 0, 1)[..., None]; cv = (np.array((1.6, 1.25, .28)) * (1 - b_) + np.array((.62, 1.15, .16)) * b_) * G * 1.5; no = D ** 1.5 * np.array((.50, .44, .38)); zar = gf(ma, 60)[..., None] * np.array((.30, .22, .10))
O = no * (1 + 0 * ma[..., None]) + zar * (1 - ma[..., None] * .7) + ma[..., None] * cv; O = 1 - np.exp(-1.35 * O)
fo_ = Image.open(T + '/obrazec.jpg').convert('RGB'); C = np.hstack([D, np.ones((H, 10, 3)), O]); C = Image.fromarray((C * 255).clip(0, 255).astype(np.uint8)); x0 = (0, 0, 216, 433, 649)[n]
q = fo_.crop((KR := {1: (0, 0, 216, 270), 2: (208, 0, 424, 270), 3: (433, 0, 649, 270), 4: (880, 0, 1096, 270)}[n])) if not os.path.exists(T + '/_c%d.png' % n) else Image.open(T + '/_c%d.png' % n).convert('RGB'); q = q.resize((int(q.width * H / q.height), H), 3)
o = Image.new('RGB', (q.width + 10 + C.width, H), 'white'); o.paste(q, (0, 0)); o.paste(C, (q.width + 10, 0)); o.save(T + '/vid_%d_%s%s.jpg' % (n, N.lower(), '_2cveta' if dv else ''), quality=92); print(o.size)
