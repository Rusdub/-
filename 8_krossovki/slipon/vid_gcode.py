"""Вид готовой вещи по самому G-code: python3 vid_gcode.py файл.gcode выход.png [шаг=0.25] [виды] [палитра]; нити рисуются такими, какими лягут."""
import sys, os, re, math, subprocess, numpy as np
S = os.environ.setdefault('VID', '/tmp/claude-0/s/129253375569/scratchpad/slip/g/')
def niti(fn):
    """x0 y0 x1 y1 zверх h ширина цвет — в осях обуви."""
    import gen_slipon as gs
    x = y = z = 0.; h = .3; t = 0; L = -1; R = []; r = re.compile(r'([XYZE])(-?\d*\.?\d+)')
    for l in open(fn, errors='ignore'):
        if l.startswith(';LAYER:'): L += 1; continue
        if l.startswith(';H') and l[2:3].isdigit(): h = float(l[2:]); continue
        if l[0] == 'T' and l[1:2].isdigit(): t = int(l[1]); continue
        if l[:3] not in ('G0 ', 'G1 '): continue
        v = {a: float(b) for a, b in r.findall(l.split(';')[0])}; nx, ny, z = v.get('X', x), v.get('Y', y), v.get('Z', z); d = math.hypot(nx - x, ny - y); e = v.get('E', 0.)
        if L >= 0 and e > 0 and d > 1e-3 and not (max(nx, x) > 188 and max(ny, y) < 66): R.append((x, y, nx, ny, z, h, min(e * 2.40528 / h / d / 1.02, 1.1), {0: 2, 1: 1, 2: 3, 3: 4}[t]))
        x, y = nx, ny
    A = np.array(R, np.float32); P = np.vstack([A[:, :2], A[:, 2:4]]); lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2
    for i in (0, 2): q = A[:, i:i + 2] - c; X = q[:, 0] * gs.CA + q[:, 1] * gs.SA; Y = -q[:, 0] * gs.SA + q[:, 1] * gs.CA; A[:, i] = -X if gs.LEV else X; A[:, i + 1] = Y
    return A
def sdvig(L):
    """Где в осях обуви лежит точка, вокруг которой niti() повернула файл (середина габарита на столе)."""
    import gen_slipon as gs
    B = np.vstack([np.array(p.exterior.coords) for l in L[::5] for p in gs.parts(l['A'])]); s = -1. if gs.LEV else 1.; x, y = B[:, 0] * s, B[:, 1]; R = np.c_[x * gs.CA - y * gs.SA, x * gs.SA + y * gs.CA]; m = (R.min(0) + R.max(0)) / 2; return float((m[0] * gs.CA + m[1] * gs.SA) * s), float(-m[0] * gs.SA + m[1] * gs.CA)
def obem(fn, st):
    A = niti(fn); A.astype(np.float32).tofile(S + 'niti.f32'); P = np.vstack([A[:, :2], A[:, 2:4]]); lo = P.min(0) - 1.5; hi = P.max(0) + 1.5; n = [int((hi[0] - lo[0]) / st), int((hi[1] - lo[1]) / st), int((A[:, 4].max() + 1) / st)]
    subprocess.run([os.path.dirname(S.rstrip('/')) + '/vid_gcode', S + 'niti.f32', str(len(A))] + ['%g' % q for q in (*lo, 0)] + [str(q) for q in n] + [str(st), S + 'f.bin', S + 'c.bin'], check=True); open(S + 'dim', 'w').write('%d %d %d %g %g %g' % (*n, st, *lo)); return A, n
if __name__ == '__main__':
    fn, out = sys.argv[1:3]; st = float(sys.argv[3]) if len(sys.argv) > 3 else .25; vs = sys.argv[4] if len(sys.argv) > 4 else 'fsnp'; pal = sys.argv[5] if len(sys.argv) > 5 else '1'; sys.argv = ['vid.py', 'x', '0']
    import vid
    from PIL import Image
    vid.S = S
    if not os.path.exists(S + 'svet'): os.symlink(os.path.dirname(S.rstrip('/')) + '/svet', S + 'svet')
    if st > 0: A, n = obem(fn, st); print('нитей', len(A), 'объём', n)
    W, H = 900, 640; L = [vid.kadr(vid.VI[c], W, H, pal) for c in vs]; o = Image.new('RGB', (W * 2, H * ((len(L) + 1) // 2)), 'white'); [o.paste(q, ((i % 2) * W, (i // 2) * H)) for i, q in enumerate(L)]; o.save(out)
