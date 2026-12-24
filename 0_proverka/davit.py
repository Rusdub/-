"""Где сопло будет давить на деталь (сумка-юрта 24.12.2026: продолжение вдавило и сломало начатую сумку).
1) в слое пластика больше, чем места: нить раздаётся вбок, а где некуда — вверх, и сопло упирается;
2) зазор до того, что уже напечатано, меньше толщины нити (продолжение поверх детали, сдвиг по высоте).
python3 -I davit.py файл.gcode [что уже стоит на столе.gcode до_высоты]"""
import sys, re, math, os, subprocess, tempfile, numpy as np
def niti(fn, top=1e9):
    r = re.compile(r'([XYZE])(-?\d*\.?\d+)'); x = y = z = 0.; h = .3; L = -1; R = []
    for l in open(fn, errors='ignore'):
        if l.startswith(';LAYER:'): L += 1; continue
        if l.startswith(';H') and l[2:3].isdigit(): h = float(l[2:]); continue
        if l[:3] not in ('G0 ', 'G1 '): continue
        v = {a: float(b) for a, b in r.findall(l.split(';')[0])}; nx, ny, z = v.get('X', x), v.get('Y', y), v.get('Z', z); d = math.hypot(nx - x, ny - y); e = v.get('E', 0.)
        if L >= 0 and e > 0 and d > 1e-3 and z <= top + 1e-6: R.append((x, y, nx, ny, z, h, e * 2.40528 / d, L))
        x, y = nx, ny
    return np.array(R, np.float32)
if __name__ == '__main__':
    A = niti(sys.argv[1]); T = tempfile.mkdtemp(); K = os.path.dirname(os.path.abspath(__file__)); subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-o', T + '/d', K + '/davit.c', '-lm'], check=True); A.tofile(T + '/n.f32')
    Q = np.frombuffer(subprocess.run([T + '/d', T + '/n.f32'], check=True, stdout=subprocess.PIPE).stdout, np.float32).reshape(-1, 5)
    # зазор по высоте: самая высокая нить под каждой точкой, клетка 0,5 мм
    top = np.zeros((520, 520), np.float32)
    if len(sys.argv) > 3:
        for q in niti(sys.argv[2], float(sys.argv[3])): n = max(1, int(math.hypot(q[2] - q[0], q[3] - q[1]) / .3)); t = np.linspace(0, 1, n + 1); i, j = ((q[1] + (q[3] - q[1]) * t) * 2).astype(int), ((q[0] + (q[2] - q[0]) * t) * 2).astype(int); top[i, j] = np.maximum(top[i, j], q[4])
    n = np.maximum(1, (np.hypot(A[:, 2] - A[:, 0], A[:, 3] - A[:, 1]) / .3).astype(int)); w = np.repeat(np.arange(len(A)), n); t = (np.arange(len(w)) - np.repeat(np.cumsum(n) - n, n) + .5) / n[w]; ix = ((A[w, 1] + (A[w, 3] - A[w, 1]) * t) * 2).astype(int).clip(0, 519); jx = ((A[w, 0] + (A[w, 2] - A[w, 0]) * t) * 2).astype(int).clip(0, 519); lay = A[w, 7].astype(int); zz = A[w, 4]; hh = A[w, 5]; b = np.searchsorted(lay, np.arange(lay.max() + 2)); plo = []
    for l in range(lay.max() + 1):
        s = slice(b[l], b[l + 1])
        if b[l + 1] <= b[l]: continue
        g = zz[s] - top[ix[s], jx[s]]; m = g < .75 * hh[s]
        if m.mean() > .02: plo.append((l, float(zz[s][0]), 100 * m.mean(), float(g[m].min())))
        np.maximum.at(top, (ix[s], jx[s]), zz[s])
    print('зазор до прошлого слоя меньше нормы:', 'нигде' if not plo else ''); [print('  слой %d z %.2f: %.0f %% нитей, зазор всего %.2f мм' % q) for q in plo[:8]]
    o = np.argsort(-Q[:, 1]); print('лишний пластик в слое: в среднем %.1f %%, больше 4 %% — слоёв %d' % (100 * np.average(Q[:, 1]), (Q[:, 1] > .04).sum()))
    for k in o[:10]: print('  слой %d z %.2f: лишнего %.1f %%, самое тесное место +%.0f %% около X %.0f Y %.0f' % (k, Q[k, 0], 100 * Q[k, 1], 100 * Q[k, 2], Q[k, 3], Q[k, 4]))
