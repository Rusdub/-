"""Пролёты по G-code: где нить идёт без опоры снизу (дальше TOL от нитей прошлого слоя) — длина такого куска, есть ли опора с обоих концов, насколько далеко до опоры.
python3 proliot.py файл [TOL]"""
import sys, math, numpy as np
from scipy.spatial import cKDTree
def main(fn, tol=.5):
    x = y = 0.; L = []; cur = None; H = []
    for l in open(fn):
        if l.startswith(';LAYER:'): cur = []; L.append(cur); p = None; continue
        if cur is None or l[:2] not in ('G0', 'G1'): continue
        v = {w[0]: float(w[1:]) for w in l.split(';')[0].split()[1:]}; nx, ny = v.get('X', x), v.get('Y', y); d = math.hypot(nx - x, ny - y)
        if v.get('E', 0) > 0 and d > 1e-3 and not (min(x, nx) > 230 and 115 < y < 195 and max(x, nx) < 243):
            if p is None: p = [(x, y)]; cur.append(p)
            p.append((nx, ny))
        elif d > 1e-3: p = None
        x, y = nx, ny
    def seg(P, st=.25): P = np.array(P); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; u = np.linspace(0, s[-1], max(2, int(s[-1] / st) + 1)); return np.c_[np.interp(u, s, P[:, 0]), np.interp(u, s, P[:, 1])], (u[1] - u[0])
    R = []; pr = None
    for i, c in enumerate(L):
        S = [seg(p) for p in c]
        if pr is not None and S:
            t = cKDTree(pr); A = np.vstack([s[0] for s in S]); d, _ = t.query(A); k = 0
            for s, st in S:
                e = d[k:k + len(s)]; k += len(s); b = e > tol
                if not b.any(): continue
                j = np.where(np.diff(np.r_[0, b.astype(int), 0]))[0].reshape(-1, 2)
                for a, z in j: R.append(((z - a) * st, float(e[a:z].max()), a > 0 and z < len(s), i, s[(a + z) // 2].round(1).tolist()))
        if S: pr = np.vstack([s[0] for s in S])
    m = [r for r in R if r[2]]; k = [r for r in R if not r[2]]
    print(fn.split('/')[-1], 'кусков без опоры', len(R)); print('  с опорой по концам, самые длинные:', [(round(r[0], 1), 'до опоры %.1f' % r[1], 'слой', r[3], r[4]) for r in sorted(m, reverse=True)[:5]]); print('  свободный конец:', [(round(r[0], 1), 'до опоры %.1f' % r[1], 'слой', r[3], r[4]) for r in sorted(k, key=lambda r: -r[1])[:6]])
    print('  дальше всего от опоры:', [(round(r[1], 1), 'кусок %.1f' % r[0], 'слой', r[3], r[4]) for r in sorted(R, key=lambda r: -r[1])[:6]], '| длиннее 7 мм:', sum(r[0] > 7 for r in R), '| до опоры больше 1,5 мм:', sum(r[1] > 1.5 for r in R))
if __name__ == '__main__': main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else .5)
