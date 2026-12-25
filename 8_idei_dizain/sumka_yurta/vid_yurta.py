"""Вид сумки по нитям из файла, с настоящей прозрачностью цветного TPU: python3 vid_yurta.py файл.gcode выход.jpg [шаг=0.22] [путей=100] [кадры]
Сколько света пропускает TPU владельца, не измерено: взят средний прозрачный пластик. Карта в кармане двери — для масштаба."""
import sys, os, re, math, subprocess, time, numpy as np
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ThreadPoolExecutor
from scipy.ndimage import uniform_filter
import gen_yurta as g, uzor as uz
S = os.environ.get('VID', '/tmp/claude-0/s/129253375569/scratchpad/yurta/vid/'); TUT = os.path.dirname(os.path.abspath(__file__)) + '/'; K8 = os.path.normpath(TUT + '../../8_krossovki/slipon') + '/'
def bins():
    os.makedirs(S, exist_ok=True)
    for n, k in (('vid_gcode', K8), ('steklo', TUT)):
        if not os.path.exists(S + n) or os.path.getmtime(S + n) < os.path.getmtime(k + n + '.c'): subprocess.run(['gcc', '-O3', '-march=native', '-fopenmp', '-ffast-math', '-o', S + n, k + n + '.c', '-lm'], check=True)
def niti(fn):
    x = y = z = 0.; h = .3; t = 0; L = -1; R = []; r = re.compile(r'([XYZE])(-?\d*\.?\d+)')
    for l in open(fn, errors='ignore'):
        if l.startswith(';LAYER:'): L += 1; continue
        if l.startswith(';H') and l[2:3].isdigit(): h = float(l[2:]); continue
        if l[0] == 'T' and l[1:2].isdigit(): t = int(l[1]); continue
        if l[:3] not in ('G0 ', 'G1 '): continue
        v = {a: float(b) for a, b in r.findall(l.split(';')[0])}; nx, ny, z = v.get('X', x), v.get('Y', y), v.get('Z', z); d = math.hypot(nx - x, ny - y); e = v.get('E', 0.)
        if L >= 0 and e > 0 and d > 1e-3 and max(nx, x) < 212 and max(ny, y) > 31.5: R.append((x - g.BX, y - g.BY, nx - g.BX, ny - g.BY, z, h, min(e * 2.40528 / h / d / 1.02, 1.1), {0: 1, 1: 4, 2: 2, 3: 5}[t]))
        x, y = nx, ny
    return np.array(R, np.float32)
CV = {'k': '.965 .50 .36', 's': '.22 .58 .92', 'z': '.66 .85 .46'}         # пропускание на 1 мм: красный, синий, зелёный — подобрано по фото напечатанной пробы 24.12.2026
def obem(A, st):
    A.tofile(S + 'niti.f32'); P = np.vstack([A[:, :2], A[:, 2:4]]); lo = P.min(0) - 1.5; hi = P.max(0) + 1.5; n = [int((hi[0] - lo[0]) / st), int((hi[1] - lo[1]) / st), int((A[:, 4].max() + 1) / st)]
    subprocess.run([S + 'vid_gcode', S + 'niti.f32', str(len(A))] + ['%g' % q for q in (*lo, 0)] + [str(q) for q in n] + [str(st), S + 'f.bin', S + 'c.bin'], check=True); return n, lo
def karta(n, lo, st, F, C):
    """Банковская карта 54 × 85,6 мм в кармане (поле — расстояние до неё, иначе луч проскакивает внутрь)."""
    nx, ny, nz = n; Cc, _, _ = g.krug(40.); y0 = Cc[0, 1] - 2.75; x = np.abs(lo[0] + (np.arange(nx) + .5) * st); y = np.abs(lo[1] + (np.arange(ny) + .5) * st - y0); z = np.abs((np.arange(nz) + .5) * st - 44.4)
    ix, iy, iz = [np.nonzero(q < h + 1.3)[0] for q, h in ((x, 27.), (y, .4), (z, 42.8))]; X, Z = np.meshgrid(x[ix], z[iz]); r = 3.; dx, dz = X - 27. + r, Z - 42.8 + r; d = np.hypot(np.maximum(dx, 0), np.maximum(dz, 0)) + np.minimum(np.maximum(dx, dz), 0) - r; dy = (y[iy] - .4)[:, None]
    for i, k in enumerate(iz):
        e = np.hypot(np.maximum(d[i][None], 0), np.maximum(dy, 0)) + np.minimum(np.maximum(d[i][None], dy), 0); s = np.ix_([k], iy, ix); m = (e <= 0) & (F[s][0] <= 0); q = C[s]; q[0][m] = 3; C[s] = q; F[s] = np.maximum(F[s], np.clip(-100 * e, -127, 127).astype(np.int8)[None])
def ton(I, k):
    x = np.maximum(I * k, 0); x = np.where(x > .75, .75 + .25 * (1 - np.exp(-(x - .75) / .25)), x); return np.where(x < .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - .055).astype(np.float32)
def chisto(A, B, r=5, k=.55):
    """Убрать зернистость: каждая половина усредняется по похожим местам, найденным в другой половине."""
    v = uniform_filter(((A - B) ** 2 / 2).mean(2), 5) + 1e-6; sh = [(dy, dx) for dy in range(-r, r + 1) for dx in range(-r, r + 1)]
    def odin(sl):
        N = [np.zeros_like(A), np.zeros_like(A)]; Z = [np.zeros(v.shape, np.float32), np.zeros(v.shape, np.float32)]
        for dy, dx in sl:
            v2 = np.roll(v, (dy, dx), (0, 1))
            for i, (X, Y) in enumerate(((A, B), (B, A))): w = np.exp(-np.maximum(0, uniform_filter((((Y - np.roll(Y, (dy, dx), (0, 1))) ** 2).mean(2) - (v + np.minimum(v, v2))) / (1e-6 + k * k * (v + v2)), 3))).astype(np.float32); N[i] += w[..., None] * np.roll(X, (dy, dx), (0, 1)); Z[i] += w
        return N, Z
    with ThreadPoolExecutor(4) as p: R = list(p.map(odin, [sh[i::4] for i in range(4)]))
    return sum(sum(q[0][i] for q in R) / sum(q[1][i] for q in R)[..., None] for i in (0, 1)) / 2
def kadr(v, W, H, cv, n, lo, st, spp, noch=False, f='f.bin'):
    az, el, di, fo, cx, cy, cz = v; m = S + 'mat_%s.txt' % cv; open(m, 'w').write('1 0 .020 .020 .023 .55\n2 1 %s .3\n3 0 .80 .62 .22 .5\n4 1 %s .3\n5 1 %s .3\n' % (CV[cv], CV['s'], CV['z'])); o = S + 'k%d.f32' % os.getpid(); a = [S + 'steklo', S + f, S + 'c.bin', *map(str, n), '%g' % st, str(az), str(el), str(di), str(fo), str(W), str(H), o, str(cx - lo[0]), str(cy - lo[1]), str(cz), m, str(spp), '0' if el < 0 else '1', '.07' if noch else '1']
    if noch: a += [str(-lo[0]), str(-lo[1]), '47', '19', '3.2']
    subprocess.run(a, check=True); A, B = np.fromfile(o, np.float32).reshape(2, H, W, 3); os.remove(o); k = 1.25 if noch else .62; return Image.fromarray((255 * chisto(ton(A, k), ton(B, k))).clip(0, 255).astype(np.uint8))
VS = {'g': (-62, 21, 1000, 5750, 2, 0, 80), 'b': (-12, 14, 1000, 3000, 0, 0, 84), 'z': (78, 10, 1000, 3150, 0, 0, 84), 'n': (-62, 17, 1000, 3100, 2, 0, 80), 'd': (-66, 6, 400, 3000, 58, -38, 50), 's': (-64, 19, 1000, 3000, 0, 0, 74), 'v': (-116, 19, 1000, 3000, 0, 0, 74)}
KD = {'g': ('k', 0), 'b': ('k', 0), 'z': ('k', 0), 'n': ('k', 1), 'd': ('k', 0), 's': ('s', 0), 'v': ('z', 0)}
def sdelat(q, n, lo, st, spp, W=760, H=640):
    t = time.time(); cv, noch = KD[q]; kadr(VS[q], *((1540, 1290) if q == 'g' else (W, H)), cv, n, lo, st, spp * 2 if noch else spp, bool(noch), 'f3.bin' if noch else 'f.bin').save(S + 'v_%s.png' % q); print('кадр', q, '%.0f с' % (time.time() - t), flush=True)
def list_(out):
    """Общая картинка с подписями."""
    ft = lambda k, b=1: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if b else ''), k); W, H, G = 760, 640, 10; o = Image.new('RGB', (1540 + G + W, 1290 + G + H), 'white')
    def nad(im, t, k=27):
        d = ImageDraw.Draw(im); h = im.height; b = d.textbbox((22, h - 54), t, font=ft(k)); d.rounded_rectangle((b[0] - 12, b[1] - 9, b[2] + 12, b[3] + 9), 8, fill='white'); d.text((22, h - 54), t, font=ft(k), fill=(25, 25, 28)); return im
    P = lambda q: Image.open(S + 'v_%s.png' % q); o.paste(nad(P('g'), 'Чёрный и прозрачный красный TPU · 19,5 × 9 × 17 см', 34), (0, 0))
    for q, t, x, y in (('z', 'Сзади', 1540 + G, 0), ('n', 'Вечером, со светом внутри', 1540 + G, H + G), ('v', 'Если вместо красного зелёный', 1540 + G, 2 * (H + G)), ('d', 'Вблизи', 0, 1290 + G), ('s', 'Если вместо красного синий', 770, 1290 + G)): o.paste(nad(P(q), t), (x, y))
    o.save(out, quality=91)
if __name__ == '__main__':
    fn, out = sys.argv[1:3]; st = float(sys.argv[3]) if len(sys.argv) > 3 else .22; spp = int(sys.argv[4]) if len(sys.argv) > 4 else 100; kd = sys.argv[5] if len(sys.argv) > 5 else 'gzndsv'; bins(); A = niti(fn); n, lo = obem(A, st); nx, ny, nz = n; F, C = np.fromfile(S + 'f.bin', np.int8).reshape(nz, ny, nx), np.fromfile(S + 'c.bin', np.uint8).reshape(nz, ny, nx); F.tofile(S + 'f3.bin'); karta(n, lo, st, F, C); F.tofile(S + 'f.bin'); C.tofile(S + 'c.bin'); print('нитей', len(A), 'объём', n, flush=True)
    [sdelat(q, n, lo, st, spp) for q in kd]
    if set('gzndsv') <= set(kd): list_(out)
