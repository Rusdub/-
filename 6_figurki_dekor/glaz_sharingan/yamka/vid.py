"""Вид ямки по G-code: цвета и высоты из настоящих нитей. Картинка (5 ракурсов) и видео с поворотом двух глаз."""
import re, math, os, numpy as np
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
S = 12; N = 30 * S; H = .2; vol = np.full((60, N, N), -1, np.int8); t = 2; x = y = 0.; L = -1; cur = {}
def flush():
    for c, im in cur.items(): vol[L][np.asarray(im) > 0] = c
    cur.clear()
for l in open('Glaz_yamka_2sht.gcode'):
    if l.startswith(';LAYER:'): flush(); L += 1
    if re.match(r'T\d$', l): t = int(l[1])
    if l[:2] not in ('G0', 'G1'): continue
    v = {a: float(b) for a, b in re.findall(r'([XYE])([-\d.]+)', l)}; nx, ny = v.get('X', x), v.get('Y', y)
    if L >= 0 and v.get('E', 0) > 0 and 'X' in v and ny > 110 and nx < 128:
        k = 0 if t == 0 else 1
        if k not in cur: cur[k] = Image.new('L', (N, N))
        f = lambda a, b: ((a - 93) * S, (b - 113) * S); ImageDraw.Draw(cur[k]).line([f(x, y), f(nx, ny)], fill=1, width=6)
    x, y = nx, ny
flush(); top = np.where((vol >= 0).any(0), 60 - np.argmax((vol >= 0)[::-1], 0), 0) * H; hs = ndimage.gaussian_filter(top, 3); gy, gx = np.gradient(hs, 1 / S); COL = np.array([(205, 20, 30), (24, 24, 28)], float)
def look(ang, M=300):
    M2 = M * 2; a = math.radians(ang); V = np.array([math.sin(a), 0, math.cos(a)]); u = np.array([math.cos(a), 0, -math.sin(a)]); g = np.linspace(-15.5, 15.5, M2); X, Y = np.meshgrid(g, -g); p = X[..., None] * u + Y[..., None] * np.array([0, 1., 0]) + V * 16 + np.array([0, 0, 5.]); img = np.full((M2, M2, 3), 62.); live = np.ones((M2, M2), bool)
    for k in range(700):
        q = p - V * k * .05; i = np.floor((q[..., 0] + 15) * S).astype(int); j = np.floor((q[..., 1] + 15) * S).astype(int); h = np.floor(q[..., 2] / H).astype(int); ok = live & (i >= 0) & (i < N) & (j >= 0) & (j < N) & (h >= 0) & (h < 60)
        c = np.full((M2, M2), -1); c[ok] = vol[h[ok], j[ok], i[ok]]; m = c >= 0
        if m.any():
            jj, ii = j[m], i[m]; n = np.stack([-gx[jj, ii], -gy[jj, ii], np.ones(m.sum())], -1); n /= np.linalg.norm(n, axis=1, keepdims=True); Lt = np.array([-.35, .55, .76]); Hh = Lt + V; Hh /= np.linalg.norm(Hh); dep = np.clip(q[..., 2][m] / 9, 0, 1); lay = .93 + .07 * np.cos(2 * math.pi * (q[..., 2][m] / H % 1))
            sh = (.45 + .25 * dep + .4 * np.clip(n @ Lt, 0, 1)) * lay; img[m] = COL[c[m]] * sh[:, None] + 60 * (np.clip(n @ Hh, 0, 1) ** 40)[:, None]; live &= ~m
    return img.reshape(M, 2, M, 2, 3).mean((1, 3)).clip(0, 255).astype(np.uint8)
if __name__ == '__main__':
    A = [-50, -25, 0, 25, 50]; fr = [45 * math.sin(2 * math.pi * k / 60) for k in range(60)]; uq = sorted(set(round(a, 1) for a in fr))
    with Pool(4) as P: I = P.map(look, A + uq)
    im = Image.fromarray(np.hstack(I[:5])); d = ImageDraw.Draw(im); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 15)
    for k, s in enumerate(('слева 50°', 'слева 25°', 'прямо', 'справа 25°', 'справа 50°')): d.text((k * 300 + 8, 6), s, font=f, fill='white')
    im.save('vid.png'); F = dict(zip(uq, I[5:])); os.makedirs('/tmp/claude-0/s/129253375569/scratchpad/yam', exist_ok=True)
    for k, a in enumerate(fr): Image.fromarray(np.hstack([F[round(a, 1)]] * 2)).save('/tmp/claude-0/s/129253375569/scratchpad/yam/%03d.png' % k)
    os.system("ffmpeg -v error -y -framerate 20 -stream_loop 2 -i /tmp/claude-0/s/129253375569/scratchpad/yam/%03d.png -c:v libx264 -pix_fmt yuv420p -crf 18 povorot.mp4")
    for a, p in zip(A, I[:5]):
        q = p[150].astype(int); rd = np.nonzero((q[:, 0] > 85) & (q[:, 1] < 75) & (q[:, 0] - q[:, 1] > 45))[0]; pc = np.array([i for i in range(rd[0], rd[-1]) if q[i, 0] - q[i, 1] < 30]); run = max(np.split(pc, np.nonzero(np.diff(pc) > 1)[0] + 1), key=len); print(a, 'сдвиг зрачка %.0f%%' % (100 * ((run[0] + run[-1]) - (rd[0] + rd[-1])) / (rd[-1] - rd[0])))
