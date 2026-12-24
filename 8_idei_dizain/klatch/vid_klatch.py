"""Вид клатча по нитям из файла, с прозрачностью цветного TPU: python3 vid_klatch.py файл.gcode папка кадры [шаг=0.24] [путей=20]"""
import sys, os, math, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.abspath(__file__)) + '/../sumka_yurta']
import gen_klatch as gk, vid_yurta as v
V = {'R': ((-68, 13, 1000, 3900, -8, 0, 98), 1500, 1500), 'g': ((-68, 15, 1000, 4700, 2, 0, 72), 1500, 1150), 'p': ((-90, 4, 1000, 5000, 0, 0, 74), 1300, 1000), 'z': ((76, 14, 1000, 3300, 0, 0, 72), 900, 720), 'b': ((-8, 14, 1000, 3300, 0, 0, 72), 720, 720), 'v': ((-90, 58, 1000, 3300, 0, 0, 90), 900, 720), 'u': ((-55, 18, 400, 3000, 80, 0, 100), 900, 720), 'k': ((-80, 8, 400, 2400, 0, -26, 40), 900, 720), 'c': ((-90, 25, 400, 2300, 0, -10, 112), 1000, 720)}
def remni(zt=236.):
    """Ремешки на сумке: длинный уходит вверх из кадра, петля на руку висит слева. Форма косы условная, крепление настоящее: шейка в ушке, перекладина сзади."""
    r = []; zu = gk.UZ
    def pol(X, Z, w0=4.4, t0=2.4):
        s = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Z)))]
        for z in np.arange(min(Z) + .15, max(Z), .3):
            for i in np.nonzero((Z[:-1] - z) * (Z[1:] - z) <= 0)[0]:
                if Z[i] == Z[i + 1]: continue
                f = (z - Z[i]) / (Z[i + 1] - Z[i]); x = X[i] + f * (X[i + 1] - X[i]); q = s[i] + f * (s[i + 1] - s[i]); k = min(5., math.hypot(X[i + 1] - X[i], Z[i + 1] - Z[i]) / abs(Z[i + 1] - Z[i])); n = 1.9 if min(q, s[-1] - q) < 13 else w0
                for j, y0 in enumerate((-.62, 0., .62)): h = .5 + .5 * math.sin(2 * math.pi * (q / 9. + j / 3)); r.append((x, (y0 - .36) * n, x, (y0 + .36) * n, z, .3, (t0 * (.62 + .5 * h) if n > 2 else t0) * k, 1))
    for sg in (-1, 1):
        t = np.linspace(0, 1, 160); pol(sg * (gk.UX - 1. - 52 * t ** 1.7), zu + 2. + (zt - zu) * t)
        r += [(sg * gk.UX - 1.9, 5.2, sg * gk.UX + 1.9, 5.2, z, .3, 2.4, 1) for z in np.arange(zu - 7, zu + 7, .3)] + [(sg * gk.UX, -4., sg * gk.UX, 6., z, .3, 3.8, 1) for z in np.arange(zu - 1.2, zu + 1.2, .3)]
    t = np.linspace(0, 1, 260); a = 2 * math.pi * t; X = -gk.UX - 3.5 - 17 * np.sin(math.pi * t) ** 1.2 * np.where(t < .5, 1, .25) - 6 * np.sin(math.pi * t); Z = zu - 2 - 88 * np.sin(math.pi * t) ** .75; pol(X, Z, 4.6); i = np.nonzero(Z < Z.min() + 5)[0]; r += [(min(X[i]) - .6, y, max(X[i]) + .6, y, z, .3, 2., 1) for z in np.arange(Z.min(), Z.min() + 2.6, .3) for y in (-3.6, -1.8, 0, 1.8, 3.6)]
    return np.array(r, np.float32)
if __name__ == '__main__':
    fn, out, kd = sys.argv[1:4]; st = float(sys.argv[4]) if len(sys.argv) > 4 else .24; spp = int(sys.argv[5]) if len(sys.argv) > 5 else 20
    os.makedirs(out, exist_ok=True); v.S = out + '/'; v.bins(); A = v.niti(fn); A = A[np.maximum(A[:, 0], A[:, 2]) < 101.5]; A = np.vstack([A, remni()]) if 'r' in sys.argv[6:] else A; n, lo = v.obem(A, st); print('нитей', len(A), 'поле', n, flush=True)
    for q in kd: c, W, H = V[q]; v.kadr(c, W, H, 'k', n, lo, st, spp).save(out + '/%s.png' % q); print('кадр', q, flush=True)
