"""Вид глаза по G-code через окошко (снизу стола), лучи сквозь воздух полости. Блеск и лёгкая матовость окошка НЕ учтены."""
import re, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
S = 10; N = 320; NZ = 60; vol = np.full((NZ, 2, N, N), -1, int); t = 3; x = y = 0.; L = -1; cur = {}; strings = 0
def flush():
    for (c, e), im in cur.items(): vol[L, e][np.asarray(im) > 0] = c
    cur.clear()
for l in open('Glaz_okoshko_PETG_sloty_1_3_4.gcode'):
    if l.startswith(';LAYER:'): flush(); L += 1
    if re.match(r'T\d$', l): t = int(l[1])
    if l[:2] not in ('G0', 'G1'): continue
    v = {a: float(b) for a, b in re.findall(r'([XYE])([-\d.]+)', l)}; nx, ny = v.get('X', x), v.get('Y', y)
    if L >= 2 and ny > 100 and y > 100 and 'X' in v:
        e = 0 if nx < 128 else 1; cx = (108, 148)[e]
        if v.get('E', 0) > 0:
            if (t, e) not in cur: cur[(t, e)] = Image.new('L', (N, N))
            f = lambda a, b: ((a - cx + 16) * S, (b - 128 + 16) * S); ImageDraw.Draw(cur[(t, e)]).line([f(x, y), f(nx, ny)], fill=1, width=5)
        else:
            r0 = RI = 12.2 - max(0, L - 2) * (.35, .25)[e]; dx, dy = nx - x, ny - y; q = max(0, min(1, -((x - cx) * dx + (y - 128) * dy) / (dx * dx + dy * dy + 1e-9))); strings += math.hypot(x + q * dx - cx, y + q * dy - 128) < r0 - .6 and L < 30
    x, y = nx, ny
flush(); print('проездов через полость:', strings); M = 420; COL = np.array([(196, 18, 28), (20, 20, 23)], float)
def look(e, ang):
    a = math.radians(-ang); V = np.array([math.sin(a), 0, -math.cos(a)]); D = -V; w = np.array([0, 1., 0]); u = np.cross(w, V); g = np.linspace(-15, 15, M); X, Y = np.meshgrid(g, -g)
    Q = X[..., None] * u + Y[..., None] * w; Q = Q + D * ((.4 - Q[..., 2]) / D[2])[..., None]; hit = Q[..., 0] ** 2 + Q[..., 1] ** 2 < 14 * 14; img = np.full((M, M, 3), 62.); done = np.zeros((M, M), bool)
    for k in range(260):
        q = Q + D * k * .06; i = np.clip(((q[..., 0] + 16) * S).astype(int), 0, N - 1); j = np.clip(((q[..., 1] + 16) * S).astype(int), 0, N - 1); h = np.clip((q[..., 2] / .2 + 1e-6).astype(int), 0, NZ - 1); c = vol[h, e, j, i]; m = hit & ~done & (c >= 0); img[m] = COL[np.minimum(c[m], 1)] * np.exp(-.055 * k * .06); done |= m
    img[hit & ~done] = (90, 90, 200); return img, (hit & ~done).sum()
im = []
for e in (0, 1):
    rw = []
    for a in (-50, 0, 50):
        p, holes = look(e, a); rw.append(p); q = p[M // 2]; rd = np.nonzero((q[:, 0] > 75) & (q[:, 1] < 50))[0]; pc = [i for i in np.nonzero(q[:, 0] < 60)[0] if rd[0] < i < rd[-1]]; run = max(np.split(pc, np.nonzero(np.diff(pc) > 1)[0] + 1), key=len); print(e, a, 'просветов насквозь', holes, 'сдвиг зрачка %.0f%%' % (100 * ((run[0] + run[-1]) - (rd[0] + rd[-1])) / (rd[-1] - rd[0])))
    im.append(np.hstack(rw))
im = Image.fromarray(np.vstack(im).clip(0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 15)
for r, t_ in enumerate(('мельче (с язычком)', 'глубже')):
    for c, s in enumerate(('слева 50°', 'прямо — ' + t_, 'справа 50°')): d.text((c * M + 10, r * M + 6), s, font=f, fill='white')
im.save('vid.png')
