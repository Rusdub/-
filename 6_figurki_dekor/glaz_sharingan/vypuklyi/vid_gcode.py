"""Вид и опора по самому G-code: растр слоёв (без прозрачного и дорожек прочистки) -> карта высот и цвета -> лучи через заливку."""
import re, sys, math, numpy as np
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
import vid_yamka as v
S = 20; NX, NY = v.X.shape[1], v.X.shape[0]
def load(F, H_):
    T = {}; t = 0; L = 0; z = 0; x = y = 0.; mx = [1e9, -1e9, 1e9, -1e9]; clr = 0
    for l in open(F):
        if l.startswith(';LAYER:'): L = int(l[7:])
        m = re.match(r'T(\d)$', l)
        if m: t = int(m[1])
        if l[:2] in ('G0', 'G1'):
            d = {a: float(b) for a, b in re.findall(r'([XYZE])(-?[\d.]+)', l)}; nx, ny = d.get('X', x), d.get('Y', y)
            if d.get('E', 0) > 0 and (nx, ny) != (x, y) and ny > 105:
                if t == 3: clr += d['E']
                else:
                    im = T.setdefault(L, [Image.new('L', (NX, NY)) for _ in range(3)])[t]; w = d['E'] * 2.405 / H_ / max(.01, math.hypot(nx - x, ny - y)); q = lambda a, b: ((a - 106) * S, (b - 113) * S)
                    ImageDraw.Draw(im).line([q(x, y), q(nx, ny)], fill=255, width=max(3, round(min(w, .6) * S)))
            x, y = nx, ny
    return T, clr * 2.405
if __name__ == '__main__':
    F, OUT = sys.argv[1:3]; H_, ZR_ = (float(a) for a in (sys.argv[3:5] or (.2, 6.2))); T, vol = load(F, H_); Z = np.zeros((NY, NX)); C = np.ones((NY, NX), int); prev = None; bad = 0; top = np.logical_or.reduce([np.asarray(i) > 0 for i in T[max(T)]]); top = ndimage.binary_closing(top, iterations=4); OPN = ndimage.binary_fill_holes(top) & ~top; gaps = []
    for L in sorted(T):
        A = [ndimage.binary_closing(np.asarray(i) > 0, iterations=3) for i in T[L]]; al = A[0] | A[1] | A[2]
        for k, c in ((0, 1), (2, 2), (1, 0)): C[A[k]] = c
        Z[al] = (L + 1) * H_
        if prev is not None: far = al & ~ndimage.binary_dilation(prev, iterations=9); bad += far.sum() / S / S
        n = ndimage.label(ndimage.binary_closing(al, iterations=5))[1]; h = ndimage.binary_fill_holes(al) & ~al; big = ndimage.binary_opening(h, iterations=5) & ~OPN; gaps.append(round(big.sum() / S / S, 2)); prev = al
        if n != 1: print('слой', L, 'кусков', n)
    print('слоёв %d, висит дальше 0,45 мм: %.1f мм2; дыры вне ямки: %s; прозрачного %.0f мм3' % (len(T), bad, max(gaps), vol)); free = np.sum((ZR_ - Z)[OPN].clip(0)) / S / S; print('пустота ямки по G-code %.0f мм3' % free)
    v.Zg, v.Cg = Z, C; I = [Z, C]; np.save(OUT + '.npy', np.stack(I + [OPN, np.full(Z.shape, ZR_)]))
