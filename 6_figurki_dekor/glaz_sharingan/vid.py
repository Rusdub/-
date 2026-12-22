"""Вид по G-code: объём цветов 0,1 мм из нитей, лучи с преломлением на куполе (n=1,57). Помутнение прозрачного НЕ учтено."""
import re, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
S = 10; HH = .1; N = 300; vol = np.full((46, 2, N, N), -1, int); t = 1; x = y = z = 0.; L = -1; W = {0: .48, 1: .48, 3: .64}; cur = {}
def flush(z):
    k0, k1 = round((z - .2) / HH), round(z / HH)
    for (c, e), im in cur.items():
        a = np.asarray(im) > 0; v = vol[max(0, k0):k1, e]; v[:, a & True] = c
    cur.clear()
for l in open('Glaz_sharingan_2sht.gcode'):
    if l.startswith(';LAYER:'): flush(z if L >= 0 else 0); L += 1; pl = True
    if re.match(r'T\d$', l): t = int(l[1])
    if l[:2] not in ('G0', 'G1'): continue
    v = {a: float(b) for a, b in re.findall(r'([XYZE])([-\d.]+)', l)}; nx, ny = v.get('X', x), v.get('Y', y)
    if L >= 0 and v.get('E', 0) > 0 and 'X' in v and ny > 110:
        if 'Z' not in v:
            e = 0 if nx < 128 else 1; cx = (108, 148)[e]
            if (t, e) not in cur: cur[(t, e)] = Image.new('L', (N, N))
            f = lambda a, b: ((a - cx + 15) * S, (b - 128 + 15) * S); ImageDraw.Draw(cur[(t, e)]).line([f(x, y), f(nx, ny)], fill=1, width=round(W[t] * S)); zl = v.get('Z', z)
    if 'Z' in v and l[:2] == 'G0': z = v['Z']
    if l.startswith('G0 Z') and False: pass
    x, y = nx, ny
R = 14.; M = 420; COL = np.array([(190, 16, 26), (20, 20, 23), (0, 0, 0), (0, 0, 0)], float)
def look(e, ang, az):
    n = (1.57, 1.0001)[e]
    ZE, CAP = 4.0, .4; RS = (R * R + CAP * CAP) / (2 * CAP); zc = ZE + CAP - RS
    a = math.radians(ang); V = np.array([math.sin(a), 0, math.cos(a)]); D = -V; u = np.array([math.cos(a), 0, -math.sin(a)]); w = np.cross(V, u); g = np.linspace(-15, 15, M); X, Y = np.meshgrid(g, -g)
    O = X[..., None] * u + Y[..., None] * w + V * 60 + np.array([0, 0, 2.]); oc = O - np.array([0, 0, zc]); bb = oc @ D; disc = bb * bb - (oc ** 2).sum(-1) + RS * RS; P = O + (-bb - np.sqrt(np.maximum(disc, 0)))[..., None] * D; hit = (disc > 0) & (P[..., 0] ** 2 + P[..., 1] ** 2 < R * R) & (P[..., 2] >= ZE - .01)
    Nn = (P - np.array([0, 0, zc])) / RS; ci = -(Nn @ D); r = 1 / n; T = r * D + (r * ci - np.sqrt(np.maximum(1 - r * r * (1 - ci ** 2), 0)))[..., None] * Nn; img = np.full((M, M, 3), 62.); done = np.zeros((M, M), bool); q = P.copy(); dep = np.zeros((M, M))
    for k in range(120):
        q = q + T * .05; i = np.clip(((q[..., 0] + 15) * S).astype(int), 0, N - 1); j = np.clip(((q[..., 1] + 15) * S).astype(int), 0, N - 1); h = np.clip((q[..., 2] / HH).astype(int), 0, 45); c = vol[h, e, j, i]; m = hit & ~done & ((c == 0) | (c == 1)); f = np.exp(-.10 * k * .05)
        img[m] = COL[c[m]] * f * (1.0 if e >= 0 else 1); done |= m
    img[hit & ~done] = 12; Lh = np.array([-.4, .5, .77]); Hh = Lh / np.linalg.norm(Lh) + V; Hh /= np.linalg.norm(Hh); img[hit] += ((200, 0)[e] * np.clip(Nn @ Hh, 0, 1) ** 900)[hit][:, None]; return img
rows = [np.hstack([look(e, a, z_) for a, z_ in ((-50, 0), (0, 0), (50, 0))]) for e in (0, 1)]
im = Image.fromarray(np.vstack(rows).clip(0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 15)
for r, t_ in enumerate(('чаша под прозрачным (с язычком)', 'открытая чаша, без прозрачного')):
    for c, s in enumerate(('слева 50°', 'прямо', 'справа 50°')): d.text((c * M + 10, r * M + 6), s + ((' — ' + t_) if c == 1 else ''), font=f, fill='white')
im.save('vid.png'); A = np.asarray(im).astype(int)
for r in (0, 1):
    for c in (0, 2):
        q = A[r * M + M // 2, c * M:(c + 1) * M]; rd = np.nonzero(q[:, 0] > 70 + 40 * (q[:, 1] < 40) - 0)[0]; rd = np.nonzero((q[:, 0] > 90) & (q[:, 1] < 50))[0]; m = np.nonzero(q[:, 0] < 60)[0]; pc = [i for i in m if abs(i - M // 2) < 40]; print(('под прозрачным', 'открытая')[r], ('слева', 'справа')[c // 2], 'радужка', rd[0], rd[-1], 'зрачок', pc[0], pc[-1], 'сдвиг %.0f%% полуширины' % (100 * ((pc[0] + pc[-1]) - (rd[0] + rd[-1])) / (rd[-1] - rd[0])))
