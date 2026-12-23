"""Данные для страницы «посмотреть и покрутить» (prosmotr/index.html) прямо из файлов печати.
gcc -O3 -march=native -fopenmp svet.c -o ПАПКА/svet -lm ; python3 prosmotr.py ПАПКА → prosmotr/*.json"""
import sys, os, json, base64, subprocess, math, numpy as np, shapely
B = sys.argv[1]; sys.argv = [sys.argv[0], B]
from scena import niti, zapis
import vid
F = [('obodok', 'Barashek_1z_obodok_ushki_zvezda_PETG.gcode', 1.03), ('roga', 'Barashek_2_roga_zoloto_PETG_v2.gcode', 1.03), ('maska', 'Barashek_3_maska_rezinka_belyi_TPU_v2.gcode', 1.02)]
CV = {0: 6, 1: 4, 2: 2, 3: 3}                               # головка → цвет: белый TPU, розовый, белый PETG, золото
b64 = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
def lom(A, tol=.05, dl=6., dw=.05):
    """Нити → ломаные без лишних точек: сдвиг не больше tol, длинные прямые поделены по dl (для света)."""
    n = len(A); nov = np.ones(n, bool); nov[1:] = (A[1:, 0] != A[:-1, 0]) | (A[1:, 8] != A[:-1, 8]) | (np.hypot(A[1:, 1] - A[:-1, 3], A[1:, 2] - A[:-1, 4]) > .004) | (abs(A[1:, 6] - A[:-1, 6]) > dw)
    st = np.flatnonzero(nov); m = len(st); k = np.cumsum(nov) - 1; P = np.empty((n + m, 2)); ii = np.empty(n + m, int); i = np.arange(n) + k; j = np.r_[st[1:], n] + np.arange(m)
    P[i], P[j], ii[i], ii[j] = A[:, 1:3], A[np.r_[st[1:], n] - 1, 3:5], k, np.arange(m)
    c, q = shapely.get_coordinates(shapely.segmentize(shapely.simplify(shapely.linestrings(P, indices=ii), tol), dl), return_index=True); j = np.flatnonzero(q[1:] == q[:-1]); s = st[q[j]]
    R = np.c_[A[s, 0], c[j], c[j + 1], A[s, 5:9]]; return R[np.hypot(R[:, 3] - R[:, 1], R[:, 4] - R[:, 2]) > 1e-4]
def svet(L, imya, luchei=96):
    with open(B + '/%s.txt' % imya, 'w') as f:
        for n, R, T in L: f.write(n + ' ' + ' '.join('%.6f' % x for x in np.asarray(R).ravel()) + ' ' + ' '.join('%.4f' % x for x in T) + '\n')
    subprocess.run([B + '/svet', f.name, B + '/' + imya, str(luchei)], check=True); return [np.fromfile(B + '/%s_%d.bin' % (imya, i), np.uint8).reshape(-1, 5) for i in range(len(L))]
def okta(S):
    """Направление «наружу» → 2 байта (восьмигранник) + открытость."""
    n = S[:, :3].view(np.int8).astype(float); n /= np.abs(n).sum(1)[:, None] + 1e-9; p = n[:, :2].copy(); m = n[:, 2] < 0; p[m] = (1 - np.abs(n[m][:, ::-1][:, 1:])) * np.where(n[m][:, :2] < 0, -1, 1); return np.c_[np.round((p * .5 + .5) * 255), S[:, 3]].astype(np.uint8)
def kod(P, Q, w, h, c, S, sl=None):
    """Отрезки → ломаные: длина (uint16), полуширина, полувысота (0,01 мм), цвет, запас; точки int16 0,01 мм; свет по 3 байта на точку."""
    P, Q = np.round(P * 100).astype(np.int16), np.round(Q * 100).astype(np.int16); n = len(P); sl = np.zeros(n) if sl is None else sl; w, h = np.round(w * 100).astype(np.uint8), np.round(h * 100).astype(np.uint8)
    nov = np.ones(n, bool); nov[1:] = (P[1:] != Q[:-1]).any(1) | (sl[1:] != sl[:-1]) | (c[1:] != c[:-1]) | (w[1:] != w[:-1]) | (h[1:] != h[:-1]); st = np.flatnonzero(nov); en = np.r_[st[1:], n]; dl = en - st + 1; assert dl.max() < 65536
    i = np.arange(n) + np.cumsum(nov) - 1; j = en + np.arange(len(st)); V = np.empty((n + len(st), P.shape[1]), np.int16); T = np.empty((n + len(st), 3), np.uint8); o = okta(S); V[i], V[j], T[i], T[j] = P, Q[en - 1], o, o[en - 1]
    z = np.zeros((len(st), 6), np.uint8); z[:, :2] = dl.astype(np.uint16).view(np.uint8).reshape(-1, 2); z[:, 2], z[:, 3], z[:, 4] = w[st], h[st], c[st]; return dict(n=int(len(V)), lom=b64(z), tochki=b64(V), svet=b64(T)), st
def zapisat(im, d):
    fn = 'prosmotr/%s.json' % im; json.dump(d, open(fn, 'w'), ensure_ascii=False, separators=(',', ':')); print(fn, 'точек', d['n'], '%.2f МБ' % (os.path.getsize(fn) / 1e6))
if __name__ == '__main__':
    AA = [lom(niti(f, k)) for _, f, k in F]; I = np.eye(3); O = np.zeros(3)
    for (im, f, _), A in zip(F, AA):                        # файл как на столе, по слоям
        c = np.array([CV[int(t)] for t in A[:, 8]]); zapis(B + '/st_%s.bin' % im, A, c); S = svet([(B + '/st_%s.bin' % im, I, O)], 'sv_' + im)[0]; d, st = kod(A[:, 1:3], A[:, 3:5], A[:, 6], A[:, 7], c, S, A[:, 0]); L = A[st, 0]; u, i = np.unique(A[:, 0], return_index=True)
        d['sloi'] = [[round(float(A[k, 5]), 3), int((L <= l).sum())] for l, k in zip(u, i)]; zapisat(im, d)
    NH = vid.nabor(AA[0], AA[1], vid.razzhat, 'g'); G = vid.na_golove(AA[2]); TR = vid.RX(math.radians(12)); cm = np.array([0., 72., 12.]); LL = [(n, TR @ r, TR @ (t - cm) + cm + (0, 0, -8)) for n, r, t in NH] + [(n, I, O) for n in G[:2]]; SV = svet(LL, 'sv_golova'); X = []          # манекен в тени не участвует: его можно убрать
    for (n, R, T), S in zip(LL, SV):                        # надето: только то, что видно снаружи
        A = np.fromfile(n, np.float32).reshape(-1, 11).astype(float)
        pl = A[0, 0] == 2; P, Q = (np.c_[A[:, 2:4], A[:, 6]], np.c_[A[:, 4:6], A[:, 6]]) if pl else (A[:, 2:5], A[:, 5:8]); w, h = (A[:, 7], A[:, 8]) if pl else (A[:, 8], A[:, 8])
        if n.endswith(('kol.bin', 'bub.bin')): w = h = np.sqrt(w * h) * 1.22
        m = S[:, 4] > 0; X.append((P[m] @ R.T + T, Q[m] @ R.T + T, w[m], h[m], A[m, 1].astype(int), S[m], np.full(m.sum(), len(X)))); print('  ', os.path.basename(n), 'видно %d из %d' % (m.sum(), len(m)))
    P, Q, w, h, c, S, k = [np.concatenate(q) for q in zip(*X)]; d, _ = kod(P, Q, w, h, c, S, k); d['verh'] = [round(float(x), 5) for x in TR[:, 2]]; d['setki'] = [dict(r=g.shape[0], c=g.shape[1], t=b64(np.round(g * 100).astype(np.int16))) for g in vid.Golova().setki(70, 72)]; zapisat('golova', d)
    print('набор без головы: ширина %.0f, высота %.0f, глубина %.0f мм' % tuple(np.ptp(np.vstack([P, Q]), axis=0)))
