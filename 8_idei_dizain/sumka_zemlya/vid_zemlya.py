"""Вид сумки «Земля» по нитям из файла: python3 vid_zemlya.py файл.gcode папка кадры [шаг=.27] [путей=10] [ширина=1200]
кадры: p перёд, z зад, b бок, g три четверти, c сверху; o — крышка откинута (нити крышки повёрнуты на ребре расчётом)."""
import sys, os, types, numpy as np
Z = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [Z, Z + '/../sumka_yurta', Z + '/../sumki']
import vid_yurta as v
BX, BY = 103.6, 130.
def belyi():
    """Краска 1 — белый TPU, 2 — чёрный."""
    r0 = v.subprocess.run
    def run(q, **k):
        if 'steklo' in q[0]:
            for f in q:
                if 'mat_' in str(f): t = open(f).read().split('\n'); t[0] = '1 0 .66 .655 .63 .5'; t[1] = '2 0 .020 .020 .023 .55'; open(f, 'w').write('\n'.join(t))
        return r0(q, **k)
    v.subprocess = types.SimpleNamespace(run=run)
_ch = v.chisto; v.chisto = lambda A, B, r=4, k=.38: _ch(A, B, r, k)      # мягче: жгутики не замыливать
def niti(fn):
    A = v.niti(fn); t = A[:, 7].copy(); A[t == 2, 7] = 1; A[t == 1, 7] = 2      # слот 1 чёрный, 3 белый
    A[:, [0, 2]] += v.g.BX - BX; A[:, [1, 3]] += v.g.BY - BY; return A[(np.maximum(A[:, 0], A[:, 2]) < 106)]
def otkryt(A, ugol=150.):
    """Крышку откинуть: нити крышки повернуть вокруг ребра."""
    import forma as f, relief as rl
    D = rl.soberi(); C, N, KR = D['C'], D['N'], D['KR']; m = (A[:, :2] + A[:, 2:4]) / 2; zc = A[:, 4] - A[:, 5] / 2; k = np.clip(np.searchsorted(f.ZB, A[:, 4] - 1e-3), 0, f.NL - 1); kr = np.zeros(len(A), bool)
    for q in np.unique(k):
        i = np.nonzero(k == q)[0]; o = np.arange(0, f.M, 2)
        if not KR[q].any(): continue
        P, Nn = C[q, o], N[q, o]; d = ((m[i, None] - P[None]) ** 2).sum(2); j = d.argmin(1); of = ((m[i] - P[j]) * Nn[j]).sum(1); kr[i] = KR[q, o[j]] & (of > -.72)
    kr |= (np.abs(m[:, 0]) < 15) & (m[:, 1] < 0) & (zc > 49.8) & (zc < 64.4) & (np.abs(m[:, 0]) < 10.4) & (np.array([1.0 < -(y - C[q, 1700 % f.M, 1]) or 1 for y, q in zip(m[:, 1], k)], bool)) & tong(m, k, C)
    B, F = A[~kr], A[kr]; r = []
    for a in F:
        L = np.hypot(a[2] - a[0], a[3] - a[1]); n = max(1, int(L / .5)); t = (np.arange(n) + .5) / n; r.append(np.c_[a[0] + (a[2] - a[0]) * t, a[1] + (a[3] - a[1]) * t, np.full(n, a[4] - a[5] / 2), np.full(n, a[6]), np.full(n, a[7]), np.full(n, a[5])])
    Q = np.vstack(r); zh = f.ZV - .8; s = zh - Q[:, 2]; s0 = np.hypot(np.maximum(s, 0), Q[:, 1]); th = np.radians(ugol) * np.clip(s0 / 9, 0, 1); y, z = Q[:, 1], Q[:, 2] - zh
    Q[:, 1], Q[:, 2] = y * np.cos(th) + z * np.sin(th), -y * np.sin(th) + z * np.cos(th) + zh
    G = np.c_[Q[:, 0] - .27, Q[:, 1], Q[:, 0] + .27, Q[:, 1], Q[:, 2] + .24, np.full(len(Q), .48), np.maximum(Q[:, 3], .46), Q[:, 4]].astype(np.float32); return np.vstack([B, G]).astype(np.float32)
def tong(m, k, C):
    """Язычок: внутри кармана, на 1–3,6 мм наружу от середины каркаса."""
    y0 = np.array([np.interp(0., *zip(*sorted(zip(C[q][C[q][:, 1] < 0][:, 0], C[q][C[q][:, 1] < 0][:, 1])))) for q in range(len(C))]); d = y0[k] - m[:, 1]; return (d > .95) & (d < 3.62)
def main():
    fn, out, q = sys.argv[1:4]; st = float(sys.argv[4]) if len(sys.argv) > 4 else .27; spp = int(sys.argv[5]) if len(sys.argv) > 5 else 10; W = int(sys.argv[6]) if len(sys.argv) > 6 else 1200; os.makedirs(out, exist_ok=True); v.S = out + '/tmp_%d/' % os.getpid(); os.makedirs(v.S); belyi(); v.bins(); A = niti(fn)
    if 'o' in q: A = otkryt(A)
    n, lo = v.obem(A, st); h = 75.
    K = {'p': (-90, 9, 1000, 4600, 0, 0, h), 'z': (90, 9, 1000, 4600, 0, 0, h), 'b': (0, 5, 1000, 4600, 0, 0, h), 'g': (-58, 17, 1000, 4300, 0, 0, h), 'c': (-78, 50, 1000, 4300, 0, 0, h), 'o': (-64, 24, 1000, 3300, 0, 4, 112)}
    for a in q: v.kadr(K[a], W, int(W * .86), 'k', n, lo, st, spp).save(out + '/' + a + '.png')
    for f_ in os.listdir(v.S): os.remove(v.S + f_)
    os.rmdir(v.S)
if __name__ == '__main__': main()
