"""Вид пары: python3 vid.py выход.png [шаг=.7] [быстро|стекло] [путей] [W] [H] [аз накл расст фокус cx cy cz]"""
import sys, os, subprocess, numpy as np
from multiprocessing import get_context
from PIL import Image
import klog as k
S = '/tmp/claude-0/s/129253375569/scratchpad/klog/'; a = sys.argv; out = a[1]; st = float(a[2]); g = None
PORYAD = 1            # левый клог ближе к зрителю, мизинцем наружу
def one(i): F, C = k.sloi(g, (i + .5) * st); return np.clip(F * 100, -127, 127).astype(np.int8), C
def obem():
    global g
    g = k.Grid(st); n = int(152 / st)
    with get_context('fork').Pool(4) as p: L = p.map(one, range(n), chunksize=3)
    V = np.array([q for q, _ in L]); C = np.array([q for _, q in L]); sh = int(round(34 / st)); w = V.shape[2]; zz = lambda A, o: np.concatenate([np.concatenate([np.full((n, sh, w), o, A.dtype), A[:, :, ::-1]], 1), np.concatenate([A, np.full((n, sh, w), o, A.dtype)], 1)][::PORYAD], 2)
    pV, pC = zz(V, -127), zz(C, 0); pV.tofile(S + 'f.bin'); pC.tofile(S + 'c.bin'); open(S + 'dim', 'w').write('%d %d %d %g' % (pV.shape[2], pV.shape[1], pV.shape[0], st)); print('объём', pV.shape, 'материал см³ одного (с ремешком) %.1f' % ((V > 0).sum() * (st * k.K) ** 3 / 1000))
def steklo(a, out):
    """С прозрачностью TPU: зелёный, синий, красный прозрачные, белый плотный (plastiki.md)."""
    Z = os.path.dirname(k.f.__file__) + '/../../8_idei_dizain/'; sys.path.insert(0, Z + 'sumka_yurta'); q = sys.argv; sys.argv = q[:1]; import vid_yurta as v; sys.argv = q
    v.S = S + 'st/'; v.bins(); d = open(S + 'dim').read().split(); m = S + 'mat.txt'; mm = lambda n: 1; W, H, spp = int(a[5]), int(a[6]), a[4]; open(m, 'w').write('1 1 ' + os.environ.get('ZEL', '.62 .95 .66 1.0') + '\n2 0 .80 .80 .79 .5\n3 0 .02 .13 .58 .6\n4 0 .72 .045 .035 .6\n'); vv = a[7:14] if len(a) > 13 else ['142', '33', '900', '2150', '150', '170', '52']; o = S + 'st.f32'
    subprocess.run([v.S + 'steklo', S + 'f.bin', S + 'c.bin', *d, *vv[:4], str(W), str(H), o, *vv[4:], m, spp, '1', '1'], check=True); A, B = np.fromfile(o, np.float32).reshape(2, H, W, 3); Image.fromarray((255 * v.chisto(v.ton(A, .62), v.ton(B, .62), 4, .33)).clip(0, 255).astype(np.uint8)).save(out)
if __name__ == '__main__':
    if not os.path.exists(S + 'f.bin') or 'старый' not in a: obem()
    if not os.path.exists(S + 'svet'): subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', k.os.path.dirname(k.f.__file__) + '/svet.c', '-o', S + 'svet', '-lm'], check=True)
    if 'стекло' in a: steklo(a, out); sys.exit()
    d = open(S + 'dim').read().split(); open(S + 'pal.txt', 'w').write('1 .13 .66 .24 .12\n2 .82 .84 .84 .06\n3 .03 .16 .62 .08\n4 .75 .05 .04 .08\n'); W, H = a[5:7] if len(a) > 6 else ('1152', '864'); vv = a[7:14] if len(a) > 13 else ['142', '33', '900', '2500', '148', '170', '58']
    subprocess.run([S + 'svet', S + 'f.bin', S + 'c.bin', *d, *vv[:4], W, H, S + 'o.ppm', *vv[4:], S + 'pal.txt', '2', '1'], check=True); Image.open(S + 'o.ppm').save(out)
