"""Пролёты по воздуху: сколько миллиметров нить идёт без опоры на прошлый слой и на нити своего слоя.
python3 -I prolety.py файл.gcode — самые длинные пролёты по высоте, сколько всего нити в воздухе."""
import re, sys, math, numpy as np
from scipy.spatial import cKDTree
r = re.compile(r'([XYZE])(-?\d*\.?\d+)'); x = y = z = 0.; L = -1; Q = {}; ZZ = {}; cur = None; go = False
for l in open(sys.argv[1]):
    if l.startswith(';LAYER:'): L = int(l[7:]); Q[L] = []; cur = None; continue
    if l[:3] not in ('G0 ', 'G1 ') or L < 0: continue
    v = dict(r.findall(l.split(';')[0])); nx, ny, z = float(v.get('X', x)), float(v.get('Y', y)), float(v.get('Z', z)); e = float(v.get('E', 0))
    if e > 0 and (nx, ny) != (x, y):
        if cur is None: cur = [(x, y)]; Q[L].append(cur)
        cur.append((nx, ny)); ZZ[L] = z
    elif (nx, ny) != (x, y): cur = None
    x, y = nx, ny
def samp(p, st):
    p = np.array(p); d = np.hypot(*np.diff(p, axis=0).T); s = np.r_[0, np.cumsum(d)]; n = max(2, int(s[-1] / st) + 1); t = np.linspace(0, s[-1], n); return np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], s[-1] / (n - 1)
prev = None; R = []; air = tot = 0.
for l in sorted(Q):
    if not Q[l]: continue
    P = []; own = []; k = 0
    for p in Q[l]:
        a, st = samp(p, .25); P.append((a, st, k)); own.append(a); k += len(a) + 40
    A = np.concatenate(own); K = np.concatenate([np.arange(len(a)) + k for a, _, k in P])
    if prev is not None:
        T = cKDTree(A); d0 = prev.query(A, distance_upper_bound=.34)[0] < .34; j = 0
        if (~d0).sum() * .25 > 4:
            for i in np.nonzero(~d0)[0]:                              # пересёк нить, уже положенную в этом слое
                if any(K[q] < K[i] - 12 for q in T.query_ball_point(A[i], .24)): d0[i] = True
        for a, st, _ in P:
            ok = d0[j:j + len(a)]; j += len(a); tot += len(a) * st; i = 0
            while i < len(ok):
                if ok[i]: i += 1; continue
                b = i
                while i < len(ok) and not ok[i]: i += 1
                w = (i - b) * st; air += w
                if w > 1.5: m = a[(b + i) // 2]; R.append((w, l, ZZ[l], round(float(m[0])), round(float(m[1])), 'край' if b == 0 or i == len(ok) else ''))
    prev = cKDTree(np.concatenate([samp(p, .12)[0] for p in Q[l]]))
if len(sys.argv) > 2: print([(round(float(w), 1), l, z, X, Y) for w, l, z, X, Y, k in sorted(R, reverse=True) if k][:14])
R.sort(reverse=True); zs = max(ZZ.values()); print(sys.argv[1].split('/')[-1], 'нити всего %.0f м, по воздуху %.0f м (%.0f %%)' % (tot / 1000, air / 1000, 100 * air / tot)); print('самые длинные:', R[:4])
for a in range(0, int(zs) + 1, 50):
    q = [w for w, _, z, *_ in R if a <= z < a + 50]; e = [w for w, _, z, *t in R if a <= z < a + 50 and t[2]]
    if q: print('высота %3d–%3d мм: пролётов %5d, самый длинный %.1f, обычный %.1f; начало или конец нити в воздухе: %d, до %.1f мм' % (a, a + 50, len(q), max(q), float(np.median(q)), len(e), max(e) if e else 0))
n = {}; 
for w, l, *_ in R: n[l] = n.get(l, 0) + 1
print('слоёв с пролётами длиннее 1,5 мм: %d из %d' % (len(n), len(Q)))
