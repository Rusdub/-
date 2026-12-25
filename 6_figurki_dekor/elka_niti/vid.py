"""Вид ёлки по нитям из обоих файлов: python3 vid.py низ.gcode верх.gcode выход.png [день|вечер|изнутри|стык|низ|верх] [цвет=красный] [путей] [ширина] [высота]"""
import sys, re, os, math, subprocess, tempfile, numpy as np
from gen_elka import ZS as STYK                                     # высота стыка: на столько поднята верхняя часть
from PIL import Image
CV = {'зелёный_шёлк': (.03, .34, .09), 'красный': (.62, .012, .025), 'зелёный': (.02, .30, .07), 'золотой': (.70, .42, .06)}
def niti(fn, dz=0., top=1e9, bot=-1e9):
    r = re.compile(r'([XYZE])(-?\d*\.?\d+)'); x = y = z = 0.; R = []
    for l in open(fn):
        if l[:3] not in ('G0 ', 'G1 '): continue
        v = dict(r.findall(l.split(';')[0])); nx, ny, z = float(v.get('X', x)), float(v.get('Y', y)), float(v.get('Z', z)); e = float(v.get('E', 0)); d = math.hypot(nx - x, ny - y)
        if e > 0 and d > .02 and not (x > 206 and y < 14) and bot < z + dz < top:
            a = min(.6, e * 2.40528 / d / .3) if e * 2.40528 / d > .06 else W0; W0 = a; m = max(1, int(math.ceil(d / 12)))
            for i in range(m): R.append((x + (nx - x) * i / m - 128, y + (ny - y) * i / m - 128, z + dz - .15, x + (nx - x) * (i + 1) / m - 128, y + (ny - y) * (i + 1) / m - 128, a / 2 + .03, .18))
        x, y = nx, ny
    return np.array(R, np.float32)
def snimok(Q, L, eye, look, foc, W, H, spp, col, kt, sky, key, bg, tab, gl):
    d = os.environ.get('KESH', '/tmp/claude-0/s/129253375569/scratchpad/elka'); ex = d + '/niti'; src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'niti.c')
    if not os.path.exists(ex) or os.path.getmtime(ex) < os.path.getmtime(src): subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', src, '-o', ex, '-lm'], check=True)
    with tempfile.TemporaryDirectory(dir=d) as t:
        Q.tofile(t + '/q'); np.array(L, np.float32).tofile(t + '/l'); subprocess.run([ex, t + '/q', str(len(Q)), t + '/l', str(len(L))] + [str(q) for q in (*eye, *look, foc, W, H, spp, t + '/o', *col, kt, sky, key, *bg, *tab, gl)], check=True); im = np.fromfile(t + '/o', np.float32).reshape(H, W, 3)
    im = im / (1 + im * .28); return Image.fromarray((np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))
def ogni(n=70, top=450.):
    L = []
    for i in range(n): u = (i + .5) / n; z = 12 + (top - 12) * (1 - (1 - u) ** 1.7); r = max(3., .45 * (125 - .267 * max(0, z - 35))); a = 2.4 * i; L.append((r * math.cos(a), r * math.sin(a), z, 2.2))
    return L
def cam(kind):
    if kind == 'изнутри': return (6, -4, -48), (0, 0, 200), .62
    if kind == 'стык': return (0, -330, 330), (0, 0, STYK + 3), 2.0
    if kind == 'язычки': return (60, -210, 400), (0, 0, STYK - 4), 1.45
    if kind == 'крупно': return (0, -330, 170), (0, -100, 62), 2.6
    if kind == 'бок': return (0, -1250, 300), (0, 0, 246), 2.35
    return (0, -640, 520), (0, 0, 210), 1.09
if __name__ == '__main__':
    a, b, out = sys.argv[1:4]; kind = sys.argv[4] if len(sys.argv) > 4 else 'день'; col = CV[sys.argv[5] if len(sys.argv) > 5 else 'красный']; spp = int(sys.argv[6]) if len(sys.argv) > 6 else 32; W = int(sys.argv[7]) if len(sys.argv) > 7 else 760; H = int(sys.argv[8]) if len(sys.argv) > 8 else 1100
    Q = niti(a) if kind == 'низ' else niti(b) if kind == 'верх' else np.concatenate([niti(a), niti(b, STYK)]); ev = kind == 'вечер'; e, l, f = cam(kind); L = ogni() if ev else []
    im = snimok(Q, L, e, l, f * H, W, H, spp, col, .06 if 'шёлк' in ' '.join(sys.argv) else .22,   # шёлк PLA почти не просвечивает
               .05 if ev else .95, .35 if ev else 6.5, (.012, .012, .016) if ev else (.62, .50, .36), (.10, .075, .055) if ev else (.045, .038, .034), 620.); im.save(out); print(out, im.size, len(Q))
