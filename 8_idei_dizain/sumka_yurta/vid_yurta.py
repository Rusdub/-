"""Вид сумки по нитям из файла: python3 vid_yurta.py файл.gcode выход.jpg [шаг=0.25]. Карта в кармане двери — для масштаба."""
import sys, os, re, math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
import gen_yurta as g, uzor as uz
B = '/tmp/claude-0/s/129253375569/scratchpad/slip/'; S = os.environ.get('VID', '/tmp/claude-0/s/129253375569/scratchpad/yurta/'); K8 = '/home/user/-/8_krossovki/slipon/'
def bins():
    for n in ('vid_gcode', 'svet'):
        if not os.path.exists(B + n): os.makedirs(B, exist_ok=True); subprocess.run(['gcc', '-O3', '-march=native', '-fopenmp', '-ffast-math', '-o', B + n, K8 + n + '.c', '-lm'], check=True)
def niti(fn):
    x = y = z = 0.; h = .3; t = 0; L = -1; R = []; r = re.compile(r'([XYZE])(-?\d*\.?\d+)')
    for l in open(fn, errors='ignore'):
        if l.startswith(';LAYER:'): L += 1; continue
        if l.startswith(';H') and l[2:3].isdigit(): h = float(l[2:]); continue
        if l[0] == 'T' and l[1:2].isdigit(): t = int(l[1]); continue
        if l[:3] not in ('G0 ', 'G1 '): continue
        v = {a: float(b) for a, b in r.findall(l.split(';')[0])}; nx, ny, z = v.get('X', x), v.get('Y', y), v.get('Z', z); d = math.hypot(nx - x, ny - y); e = v.get('E', 0.)
        if L >= 0 and e > 0 and d > 1e-3 and not (max(nx, x) > 180 and max(ny, y) < 66): R.append((x - g.BX, y - g.BY, nx - g.BX, ny - g.BY, z, h, min(e * 2.40528 / h / d / 1.02, 1.1), 1 if t == 0 else 2))
        x, y = nx, ny
    return np.array(R, np.float32)
PAL = {'ck': ((.030, .030, .034, .10), (.56, .022, .024, .08), (.80, .62, .22, .30), (.10, .11, .13, .3)), 'bk': ((.90, .885, .85, .06), (.60, .028, .028, .08), (.80, .62, .22, .30), (.10, .11, .13, .3)), 'sb': ((.03, .13, .52, .09), (.90, .885, .85, .06), (.80, .62, .22, .30), (.10, .11, .13, .3))}
def obem(A, st):
    A.tofile(S + 'niti.f32'); P = np.vstack([A[:, :2], A[:, 2:4]]); lo = P.min(0) - 1.5; hi = P.max(0) + 1.5; n = [int((hi[0] - lo[0]) / st), int((hi[1] - lo[1]) / st), int((A[:, 4].max() + 1) / st)]
    subprocess.run([B + 'vid_gcode', S + 'niti.f32', str(len(A))] + ['%g' % q for q in (*lo, 0)] + [str(q) for q in n] + [str(st), S + 'f.bin', S + 'c.bin'], check=True); return n, lo
def karta(n, lo, st, F, C):
    """Банковская карта 54 × 85,6 мм в кармане."""
    nx, ny, nz = n; Cc, Nn, P = g.krug(40.); y0 = Cc[0, 1] - 2.75; x = lo[0] + (np.arange(nx) + .5) * st; y = lo[1] + (np.arange(ny) + .5) * st; ix = np.nonzero(np.abs(x) < 27)[0]; iy = np.nonzero(np.abs(y - y0) < .55)[0]; z0, z1 = int(1.6 / st), int(87.2 / st)
    for k in range(z0, z1):
        zz = (k + .5) * st; ox = 3 - np.sqrt(max(0., 9 - max(0, 3 - (87.2 - zz)) ** 2)); a = ix[np.abs(x[ix]) < 27 - ox]; s = np.ix_([k], iy, a); m = F[s] <= 0; q = F[s]; q[m] = 60; F[s] = q; q = C[s]; q[m] = 3; C[s] = q
def kadr(v, W, H, pal, n, lo, st, f='f.bin', c='c.bin', spp=2):
    az, el, di, fo, cx, cy, cz = v; pf = S + 'pal_%s.txt' % pal; open(pf, 'w').write(''.join('%d %g %g %g %g\n' % ((i + 1,) + q) for i, q in enumerate(PAL[pal]))); o = S + 'k%d.ppm' % os.getpid()
    subprocess.run([B + 'svet', S + f, S + c, *map(str, n), '%g' % st, str(az), str(el), str(di), str(fo), str(W), str(H), o, str(cx - lo[0]), str(cy - lo[1]), str(cz), pf, str(spp), '0' if el < 0 else '1'], check=True); return Image.open(o).copy()
VS = {'g': (-62, 21, 1000, 5750, 2, 0, 80), 'z': (78, 10, 1000, 3150, 0, 0, 84), 'd': (-66, 6, 400, 3000, 58, -38, 50), 'n': (-90, -89, 1000, 3000, 0, 0, 1), 'w': (-116, 19, 1000, 3000, 0, 0, 74), 'b': (-64, 19, 1000, 3000, 0, 0, 74), 'c': (-80, 16, 1000, 3150, 0, 0, 84), 'l': (-14, 14, 1000, 3300, 0, 0, 84)}
def sdelat(q, n, lo, st, W=760, H=640):
    pal = {'w': 'bk', 'b': 'sb'}.get(q, 'ck'); kadr(VS[q], *((1540, 1290) if q == 'g' else (W, H)), pal, n, lo, st, 'f2.bin' if q == 'c' else 'f.bin', spp=3 if q == 'g' else 2).save(S + 'v_%s.png' % q)
def list_(out):
    """Общая картинка с подписями."""
    ft = lambda k, b=1: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if b else ''), k); W, H, G = 760, 640, 10; o = Image.new('RGB', (1540 + G + W, 1290 + G + H), 'white')
    def nad(im, t, k=27):
        d = ImageDraw.Draw(im); h = im.height; b = d.textbbox((22, h - 54), t, font=ft(k)); d.rounded_rectangle((b[0] - 12, b[1] - 9, b[2] + 12, b[3] + 9), 8, fill='white'); d.text((22, h - 54), t, font=ft(k), fill=(25, 25, 28)); return im
    P = lambda q: Image.open(S + 'v_%s.png' % q); o.paste(nad(P('g'), 'Чёрный и красный TPU · 19,5 × 9 × 17 см', 34), (0, 0))
    for q, t, x, y in (('z', 'Сзади', 1540 + G, 0), ('c', 'Внутри тот же узор, цвета наоборот', 1540 + G, H + G), ('w', 'Белый с красным', 1540 + G, 2 * (H + G)), ('d', 'Тканьё вблизи', 0, 1290 + G), ('b', 'Синий с белым', 770, 1290 + G)): o.paste(nad(P(q), t), (x, y))
    o.save(out, quality=91)
if __name__ == '__main__':
    fn, out = sys.argv[1:3]; st = float(sys.argv[3]) if len(sys.argv) > 3 else .22; bins(); A = niti(fn); n, lo = obem(A, st); nx, ny, nz = n; F, C = np.fromfile(S + 'f.bin', np.int8).reshape(nz, ny, nx), np.fromfile(S + 'c.bin', np.uint8).reshape(nz, ny, nx); karta(n, lo, st, F, C); F.tofile(S + 'f.bin'); C.tofile(S + 'c.bin'); F[:, :int((-.5 - lo[1]) / st)] = -127; F.tofile(S + 'f2.bin'); print('нитей', len(A), 'объём', n)
    [sdelat(q, n, lo, st) for q in 'gzcwdb']; list_(out)
