"""python3 vid.py выход.jpg путей W H кадр… ; кадр = цвет плетения+цвет гладкого[:общий|струны|шея|бок|части|вечер]"""
import os, sys, math; A = sys.argv; sys.argv = ['x']; T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T); import model as K
L_ = T + '/../lampy_10/'; os.chdir(L_); sys.path.insert(0, L_); s = open('podstavki_cveta.py').read(); s = s[:s.index("b = v.seg(")].replace("A = sys.argv;", ""); exec(s.replace("spp = int(A[2]) if len(A) > 2 else 22", "spp = 1")); os.chdir(T); NG = 30
ramp('zz', [(.46, .27, .03), (.34, .27, .04), (.09, .24, .10), (.03, .20, .13)]); ramp('h1', [(.42, .38, .06), (.10, .29, .10), (.03, .22, .20), (.03, .10, .28)]); ramp('ff', [(.24, .04, .20), (.13, .04, .32), (.04, .06, .34), (.02, .15, .30), (.02, .22, .20)])
import subprocess; B_ = p.D + '/niti3'; subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', T + '/niti3.c', '-o', B_, '-lm'], check=True); _r = subprocess.run; p.subprocess = type('S', (), dict(run=staticmethod(lambda a, **k: _r([B_] + a[1:], **k))))
for k in p.MAT:
    if k[:2] in ('zz', 'ff', 'h1') and k[2:].isdigit(): p.MAT[k] = (*p.MAT[k][:3], .03, .42, .34)      # шёлк: блик шире
use = {q for k in A[5:] for q in k.split(':')[0].split('+')}; [p.MAT.pop(k) for k in list(p.MAT) if k[:2] in ('zz', 'ff', 'h1', 'h2', 'h3') and k[2:].isdigit() and k[:2] not in use]; p.IDX.clear(); p.IDX.update({k: i for i, k in enumerate(p.MAT)})
spp, W, H = int(A[2]), int(A[3]), int(A[4]); I = []
def seg(L):
    R = []
    for z, h, Q, c in L:
        for q, w in Q: u = np.zeros((len(q) - 1, 7), np.float32); u[:, :2] = q[:-1]; u[:, 2] = z; u[:, 3:5] = q[1:]; u[:, 5] = w / 2; u[:, 6] = c; R.append(u)
    R = np.vstack(R); return R[np.hypot(R[:, 0] - R[:, 3], R[:, 1] - R[:, 4]) > 1e-4]
KE = p.D + '/kobyz.npz'      # нити считаются один раз на версию model.py
if not os.path.exists(KE) or os.path.getmtime(KE) < os.path.getmtime(T + '/model.py'): np.savez(KE, **{n: seg(L) for n, L in K.vse().items()})
G = dict(np.load(KE))
def povorot(q, a): q = q.copy(); c, s = math.cos(a), math.sin(a); q[:, 0], q[:, 1], q[:, 3], q[:, 4] = q[:, 0] * c - q[:, 1] * s, q[:, 0] * s + q[:, 1] * c, q[:, 3] * c - q[:, 4] * s, q[:, 3] * s + q[:, 4] * c; return q
def kr(q, c):
    f = np.arctan2(q[:, 1] + q[:, 4], q[:, 0] + q[:, 3]); a = np.arctan2(q[:, 4] - q[:, 1], q[:, 3] - q[:, 0]); d = np.mod(a - f, np.pi) - np.pi / 2; w = np.random.default_rng(1).uniform(-.012, .012, len(q)) + .46 + .36 * np.cos(f) + .35 * d * (np.abs(d) < 1)
    hv = lambda cc: np.array([p.IDX['%s%d' % (cc, j)] for j in range(NG)])[np.clip((w * NG).astype(int), 0, NG - 1)] if cc in ('zz', 'ff', 'h1', 'h2', 'h3') else np.full(len(q), p.IDX[cc])
    return np.where(q[:, 6] > 0, hv(c[1]), hv(c[0]))
def cv_(b, c):
    w = np.random.default_rng(1).uniform(-.012, .012, len(b)) + .46 + .03 * np.sin(2 * np.arctan2(b[:, 4] - b[:, 1], b[:, 3] - b[:, 0])) * np.sign(b[:, 0]) + b[:, 0] / 230.      # спокойный перелив: слева один край цвета, справа другой
    hv = lambda cc: np.array([p.IDX['%s%d' % (cc, j)] for j in range(NG)])[np.clip((w * NG).astype(int), 0, NG - 1)] if cc in ('zz', 'ff', 'h1', 'h2', 'h3') else np.full(len(b), p.IDX[cc])
    return np.where(b[:, 6] > 0, hv(c[1]), hv(c[0]))
for k in A[5:]:
    c, _, kd = k.partition(':'); c = (c + '+' + c).split('+')[:2]; kd = kd or 'общий'; e = 30. if kd == 'части' else 0.; zk = K.HO + e
    b = G['korpus'].copy(); m = cv_(b, c); b[:, [1, 4]] += zk; b[:, 2] -= K.PD; Q = [v.sob(b, m)]; Q[0][:, 7] += 100
    s_ = G['struny'].copy(); ms = cv_(s_, c); s_[:, [1, 4]] += zk; s_[:, 2] = K.PD + 2.1 + e - s_[:, 2] + .15; s_ = v.sob(s_, ms); s_[:, 7] += 100; Q.append(s_)
    o = G['osnova'].copy(); o[:, 2] = K.HO + .3 - o[:, 2]; o[:, [1, 4]] *= -1; Q.append(v.sob(o, kr(o, c))); o = G['abazhur'].copy(); o[:, 2] += K.HO + K.HK + 2 * e; Q.append(v.sob(o, kr(o, c)))
    h = 380 + 2 * e; f, zc, x = {'струны': (5.6, 105, 0), 'шея': (9., 246, 0), 'бок': (1620 / h, h / 2, 1)}.get(kd, (min(1600 / h, 1.02 * W / H * 1700 / 250), h / 2, 0)); L = ((0., 0., 318., 24.),) if kd != 'части' else ()
    eye = (-820, -900, zc + 40) if x else (0, -1220, zc + 25); f *= 1217 / 1700; sv = (.16, .8, (.12, .11, .10), (.40, .37, .34)) if kd == 'вечер' else (.95, 11., (.86, .83, .77), (.075, .07, .068)); I.append(p.snimok(np.vstack(Q), eye, (0, 0, zc), f * H, W, H, spp, L, *sv, **(dict(gl=45000 if kd == 'вечер' else 60000) if L else {})).convert('RGB'))
O = Image.new('RGB', (sum(i.width + 10 for i in I) - 10, H), 'white'); x = 0
for i in I: O.paste(i, (x, 0)); x += i.width + 10
O.save(A[1], quality=93); print(O.size)
