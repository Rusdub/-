"""Вид пробного колечка на 4 цвета по нитям из файла, с прозрачностью: python3 vid_proba4.py файл.gcode выход.jpg [шаг=0.13] [путей=64]"""
import sys, os, re, math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
import vid_yurta as v, proba4
KOD = {0: 1, 1: 4, 2: 2, 3: 5}
def niti(fn):
    x = y = z = 0.; h = .3; t = 0; L = -1; R = []; r = re.compile(r'([XYZE])(-?\d*\.?\d+)')
    for l in open(fn, errors='ignore'):
        if l.startswith(';LAYER:'): L += 1; continue
        if l.startswith(';H') and l[2:3].isdigit(): h = float(l[2:]); continue
        if l[0] == 'T' and l[1:2].isdigit(): t = int(l[1]); continue
        if l[:3] not in ('G0 ', 'G1 '): continue
        q = {a: float(b) for a, b in r.findall(l.split(';')[0])}; nx, ny, z = q.get('X', x), q.get('Y', y), q.get('Z', z); d = math.hypot(nx - x, ny - y); e = q.get('E', 0.)
        if L >= 0 and e > 0 and d > 1e-3 and max(nx, x) < 186: R.append((x - 128., y - 128., nx - 128., ny - 128., z, h, min(e * 2.40528 / h / d / 1.02, 1.1), KOD[t]))
        x, y = nx, ny
    return np.array(R, np.float32)
def kadr(c, W, H, n, lo, st, spp, noch):
    az, el, di, fo, cx, cy, cz = c; m = v.S + 'mat4.txt'; open(m, 'w').write('1 0 .020 .020 .023 .55\n2 1 %s .3\n4 1 %s .3\n5 1 %s .3\n' % (v.CV['k'], v.CV['s'], v.CV['z'])); o = v.S + 'p.f32'
    a = [v.S + 'steklo', v.S + 'f.bin', v.S + 'c.bin', *map(str, n), '%g' % st, str(az), str(el), str(di), str(fo), str(W), str(H), o, str(cx - lo[0]), str(cy - lo[1]), str(cz), m, str(spp), '1', '.07' if noch else '1']
    if noch: a += [str(-lo[0]), str(-lo[1]), '12', '7.5', '3.4']
    subprocess.run(a, check=True); A, B = np.fromfile(o, np.float32).reshape(2, H, W, 3); os.remove(o); k = 1.25 if noch else .62; return Image.fromarray((255 * v.chisto(v.ton(A, k), v.ton(B, k))).clip(0, 255).astype(np.uint8))
if __name__ == '__main__':
    fn, out = sys.argv[1:3]; st = float(sys.argv[3]) if len(sys.argv) > 3 else .13; spp = int(sys.argv[4]) if len(sys.argv) > 4 else 64; v.bins(); A = niti(fn); n, lo = v.obem(A, st); W, H = 900, 780; ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 25); r = []
    for c, t, noch in (((-90, 22, 400, 5600, 0, 0, 14), 'Проба Ø49 × 32 мм', 0), ((-90, 22, 400, 5600, 0, 0, 14), 'Если внутрь поставить свет', 1)):
        im = kadr(c, W, H, n, lo, st, spp * (2 if noch else 1), noch); d = ImageDraw.Draw(im); b = d.textbbox((22, H - 54), t, font=ft); d.rounded_rectangle((b[0] - 12, b[1] - 9, b[2] + 12, b[3] + 9), 8, fill='white'); d.text((22, H - 54), t, font=ft, fill=(25, 25, 28)); r.append(im); print('кадр', t, flush=True)
    o = Image.new('RGB', (2 * W + 10, H), 'white'); o.paste(r[0], (0, 0)); o.paste(r[1], (W + 10, 0)); o.save(out, quality=92)
