"""Игрушки на ёлке: python3 na_elke.py выход.png [путей] [ширина] [высота]. Игрушка висит на кончике луча и опирается на следующий гребень (на 27 мм ниже)."""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); arg = sys.argv[1:]; sys.argv = ['x']; sys.path[:0] = [HERE, HERE + '/../podstavki', HERE + '/../zvezda', HERE + '/..']
import podstavki as p, svet, gen_elka as ge, risunki as r
from vid_kat import otr, LH, NL
def kontur(s, a):
    """Радиус ёлки на ступеньке s в направлении a (наружный край двух шестиугольников)."""
    R, f = ge.step(s); d = (np.asarray(a) - f + math.radians(15)) % math.radians(30) - math.radians(15); return R * .8660254 / np.cos(math.radians(30) - np.abs(d))
def posadka(s, k, i, m):
    """Точки игрушки i масштаба m на кончике k ступеньки s: базис и наклон, при котором она ни во что не входит."""
    R, f = ge.step(s); a = f + k * math.radians(30); z0 = (s + 1) * 3. + svet.HF; n = np.array((math.cos(a), math.sin(a), 0)); t = np.array((-n[1], n[0], 0)); S = otr(i); X = np.r_[S[:, 0], S[:, 2]] * m; Y = (np.r_[S[:, 1], S[:, 3]] - r.VERH[i]) * m - 1.
    q = 0.; o = R + .3
    for h in np.arange(2., 60., 1.5):                       # на сколько выступает ёлка под крючком
        x = X[np.abs(Y + h) < 1.2]
        if len(x) and s - h / 3 > 0:
            u = np.linspace(x.min(), x.max(), 25); b = a + np.arctan2(u, o); rr = kontur(s - h / 3., b); q = max(q, float(((rr * np.cos(b - a) - o) / h).max()))
    return S, m, n, t, z0, o, math.atan(q)
def niti(S, m, n, t, z0, o, u, i, mat):
    up = np.array((0, 0, 1.)) * math.cos(u) - n * math.sin(u); out = n * math.cos(u) + np.array((0, 0, 1.)) * math.sin(u); P = []
    for x0, y0, x1, y1, l in S:
        A = np.array((x0 * m, (y0 - r.VERH[i]) * m - 1., (NL - 1 - l) * LH + .15)); B = np.array((x1 * m, (y1 - r.VERH[i]) * m - 1., A[2])); c = max(1, int(np.hypot(*(B - A)[:2]) / .45)); w = (np.arange(c) + .5) / c; Q = A + (B - A) * w[:, None]; P.append(Q)
    Q = np.vstack(P); W = n * o + np.array((0, 0, z0)) + Q[:, :1] * t + Q[:, 1:2] * up + Q[:, 2:] * out; e = .15 * t[:2]
    return np.c_[W[:, 0] - e[0], W[:, 1] - e[1], W[:, 2], W[:, 0] + e[0], W[:, 1] + e[1], np.full(len(W), .27), np.full(len(W), .24), np.full(len(W), p.IDX[mat])].astype(np.float32)
def razveska():
    """Где что висит: ступенька, угол (−90° — к зрителю), рисунок, масштаб."""
    O = []; j = 0
    for s, n, m in ((20, 8, 1.), (39, 7, 1.), (58, 7, .95), (76, 6, .9), (98, 5, .8), (118, 5, .7)):
        f = ge.step(s)[1]
        for q in range(n):
            a = -math.pi / 2 + (q + .5 * (s % 2) + .25) * 2 * math.pi / n; O.append((s, round((a - f) / math.radians(30)), j % 8, m)); j += 1
        j += 2
    # перемешать: соседи (ближе 75 мм) не повторяются
    X = [np.array((ge.step(s)[0] * math.cos(ge.step(s)[1] + k * math.radians(30)), ge.step(s)[0] * math.sin(ge.step(s)[1] + k * math.radians(30)), 3. * s)) for s, k, _, _ in O]; B = (1e9, None)
    for z in range(400):
        w = np.random.RandomState(z).permutation(np.arange(len(O)) % 8); n = sum(1 for i in range(len(O)) for j in range(i) if w[i] == w[j] and np.linalg.norm(X[i] - X[j]) < 110)
        if n < B[0]: B = (n, w)
    return [(s, k, int(i), m) for (s, k, _, m), i in zip(O, B[1])]
if __name__ == '__main__':
    out = arg[0]; spp = int(arg[1]) if len(arg) > 1 else 10; W = int(arg[2]) if len(arg) > 2 else 760; HH = int(arg[3]) if len(arg) > 3 else 1150; Q = [svet.scena()]; K = []
    for q, (s, k, i, m) in enumerate(razveska()): b = posadka(s, k, i, m); K.append(math.degrees(b[-1])); Q.append(niti(*b, i, 'med' if q % 2 == 0 else 'serebro'))
    print('игрушек', len(K), 'наклон от стойки, °: %.0f…%.0f' % (min(K), max(K))); Q = np.vstack(Q); print(len(Q))
    e, l, f = ((0, -1250, 430), (0, 0, 312), 1.93) if len(arg) < 5 else ((-40, -420, 215), (-8, -90, 165), 1.55)
    p.snimok(Q, e, l, f * HH * (1. if len(arg) < 5 else 1.), W, HH, spp, bg=(.34, .33, .32), tab=(.22, .20, .18)).save(out)
