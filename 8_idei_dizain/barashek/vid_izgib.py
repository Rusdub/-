"""Маска сверху: плоская со стола и надетая, форма изгиба из izgib.py. PAPKA=папка (в ней luch2) python3 vid_izgib.py выход.jpg"""
import os, sys; VYH = os.path.abspath(sys.argv[1])
import izgib as upr, numpy as np, subprocess, vid
from scena import niti
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import cKDTree
B = upr.PAPKA; OUT = VYH; P = upr.P; att = upr.att; a = upr.reshit(1.0); print({k: round(float(a[k]), 2) for k in ('ob', 'T', 'zaz', 'naz', 'shir')})
A = niti(os.environ.get('FAIL') or P.FP, 1.03); A = A[(A[:, 2] + A[:, 4]) / 2 > 5]; m_ = np.maximum(1, np.ceil(np.hypot(A[:, 3] - A[:, 1], A[:, 4] - A[:, 2]) / 1.5)).astype(int); r_ = np.repeat(np.arange(len(A)), m_); j_ = np.arange(len(r_)) - np.repeat(np.cumsum(m_) - m_, m_); Q = A[r_].copy(); d_ = (A[:, 3:5] - A[:, 1:3])[r_]; Q[:, 1:3] = A[r_, 1:3] + d_ * (j_ / m_[r_])[:, None]; Q[:, 3:5] = A[r_, 1:3] + d_ * ((j_ + 1) / m_[r_])[:, None]; A = Q          # длинные нити — на кусочки по 1,5 мм
ma = (A[:, 2] + A[:, 4]) / 2 < 140; Am, Ar = A[ma], A[~ma]; x0, y0_, x1, y1 = P.kon.bounds; D = (128. - (x0 + x1) / 2, 16.2 - y0_); rad = lambda A: np.sqrt(A[:, 6] * A[:, 7]) * 1.22; yk = upr.y0
G = upr.G; zt = np.asarray(a['W'].exterior.coords)[:, 1].max()
def krivaya(q):                                             # полная симметричная кривая по длине s, за концом — прямо
    s = np.r_[0, (np.arange(len(q)) + 1) * upr.ds]; p = np.r_[[[0, a['v'][-1] if q is a['q'] else zt]], q]; s2 = np.r_[-s[:0:-1], s]; p2 = np.r_[p[:0:-1] * (-1, 1), p]; t = np.gradient(p2, s2, axis=0); t /= np.hypot(*t.T)[:, None]
    def F(u, z):
        c = np.clip(u, -s[-1], s[-1]); q_ = np.c_[np.interp(c, s2, p2[:, 0]), np.interp(c, s2, p2[:, 1])]; tt = np.c_[np.interp(c, s2, t[:, 0]), np.interp(c, s2, t[:, 1])]; tt /= np.hypot(*tt.T)[:, None]; n = np.c_[-tt[:, 1], tt[:, 0]]; return q_ + tt * (u - c)[:, None] + n * z[:, None]
    return F
def maska(fn, F): f = lambda i: (lambda X: np.c_[X[:, 0], Am[:, i + 1] - D[1] + yk, X[:, 1]])(F(Am[:, i] - D[0], Am[:, 5] - Am[:, 7] - .25)); vid.kapsuly(fn, f(1), f(3), rad(Am), 8)
pl = np.c_[(np.arange(upr.n) + 1) * upr.ds, np.full(upr.n, zt)]; maska(B + '/m0.bin', krivaya(pl)); maska(B + '/m1.bin', krivaya(a['q']))
R = a['R'][::-1]; tn = np.gradient(a['R'], axis=0); tn /= np.hypot(*tn.T)[:, None]; no = np.c_[tn[:, 1], -tn[:, 0]]; no = no * np.sign((no * (a['R'] - (0, 0))).sum(1))[:, None]; Ro = (a['R'] + no * 2.2)[::-1]; Ro[-1, 0] = 0
pr = np.r_[[[0, a['v'][-1]]], a['q'], Ro]; C = np.r_[pr, pr[-2::-1] * (-1, 1)]; l = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]; LL = l[-1]; C = np.c_[np.interp(np.arange(0, LL, .5), l, C[:, 0]), np.interp(np.arange(0, LL, .5), l, C[:, 1])]; l = np.arange(0, LL, .5); T = np.gradient(C, l, axis=0); T /= np.hypot(*T.T)[:, None]; N = np.c_[-T[:, 1], T[:, 0]]; N = -N if N[0, 1] < 0 else N; f = lambda A, s: np.c_[np.interp(s % LL, l, A[:, 0]), np.interp(s % LL, l, A[:, 1])]
K = P.Zmeika().K if hasattr(P.Zmeika(), 'K') else None; zk = P.Zmeika(); c = zk.KN; k = (LL - 2 * att) / (K.L - 2 * c); q = np.linspace(0, K.L, int(K.L / .05)); p, n = K.at(q); tr = cKDTree(p); sd = getattr(zk, 'sdv', (0., 0.)); print('змейка растянута на %.0f %%' % (100 * (k - 1)), 'до осевой в среднем', round(float(np.median(tr.query(Ar[:, 1:3])[0])), 2))
def vv(x, y, z): _, i = tr.query(np.c_[x, y]); d = np.c_[x, y] - p[i]; ro = (d * n[i]).sum(1); s_ = -att - (q[i] + (d * np.c_[n[i][:, 1], -n[i][:, 0]]).sum(1) - c) * k; X = f(C, s_) + f(N, s_) * (z - zk.TL - .1)[:, None]; return np.c_[X[:, 0], yk + upr.hy + ro, X[:, 1]]
vid.kapsuly(B + '/z1.bin', vv(Ar[:, 1], Ar[:, 2], Ar[:, 5] - Ar[:, 7]), vv(Ar[:, 3], Ar[:, 4], Ar[:, 5] - Ar[:, 7]), rad(Ar), 8); G.setka(B + '/golova.bin')
W, H = 720, 760; I = '1 0 0 0 1 0 0 0 1 0 0 0\n'; pc = []
for i, L in enumerate((['golova.bin', 'm0.bin'], ['golova.bin', 'm1.bin', 'z1.bin'])): open(B + '/s%d.list' % i, 'w').write(''.join(B + '/' + n + ' ' + I for n in L)); pc.append(subprocess.Popen([B + '/luch2', B + '/s%d.list' % i, B + '/s%d.ppm' % i] + [str(x) for x in (W, H, 3, 0., 900., 520., 0., yk + 40., 14., 15.5, -400)]))
[x.wait() for x in pc]; o = Image.new('RGB', (W * 2 + 10, H + 64), (34, 36, 42)); d = ImageDraw.Draw(o); ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 25)
for i, t in enumerate(('СО СТОЛА: ПЛОСКАЯ', 'НАДЕТА: ЗМЕЙКА ТЯНЕТ, ЛИСТ СОГНУЛСЯ')): o.paste(Image.open(B + '/s%d.ppm' % i), (i * (W + 10), 64)); d.text((i * (W + 10) + 16, 17), t, font=ft, fill=(255, 225, 90))
o.save(OUT, quality=92); print(o.size)
