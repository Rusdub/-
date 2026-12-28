"""Насколько ровные края контуров: python3 rovnost.py номер [номер…]. Полочка — насколько слой шнура выступает над слоем ниже или выше в той же точке стенки (мм); обрывок — кусок шнура короче 1,5 мм."""
import sys, os, numpy as np
A = sys.argv; sys.argv = ['x', 'y'] + [q for q in A if q == 'v255']; sys.path.insert(0, os.environ.get('GEN', os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib; g = importlib.import_module(os.environ.get('MOD', 'gen')); g.G.na_pla()
for i in map(int, [q for q in A[1:] if q != 'v255']):
    F = g.sdelat(i); pr = None; V = []; B = []; n = 0
    for k in sorted(F.rel):
        if k < 6: continue
        h = F.rel[k]; m = h > .05; f = np.arange(len(h)) / len(h)
        if pr is not None: q = np.interp(f, np.arange(len(pr)) / len(pr), pr, period=1); V.append(h - q); 
        e = np.flatnonzero(m != np.roll(m, 1)); B.append(np.maximum(h[e], h[e - 1]))
        if len(e) > 1: L = np.diff(np.r_[e, e[0] + len(h)]); n += int((L[[bool(m[x]) for x in e]] < 7.5).sum())
        pr = h
    V = np.concatenate(V); B = np.concatenate(B); d = -V[V < -.02]; print('%d: полочка сверху средняя %.2f, больше 0,6 мм %.1f %% | высота шнура на обрыве средняя %.2f мм | обрывков %d | рельеф до %.2f' % (i, d.mean(), 100 * (d > .6).mean(), B.mean(), n, max(h.max() for h in F.rel.values())), flush=True)
