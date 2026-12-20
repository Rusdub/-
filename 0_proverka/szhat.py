"""Сжатие G-code: подряд идущие G1-нити (одна скорость) упрощаются (Дуглас–Пекер, допуск TOL мм),
пластик E суммируется — сколько выдавлено, столько и останется. F пишется только при смене. Запуск: szhat.py in out [TOL]"""
import re, sys, math
src, dst = sys.argv[1], sys.argv[2]; TOL = float(sys.argv[3]) if len(sys.argv) > 3 else 0.015
rx = re.compile(r'^G1 X(-?[\d.]+) Y(-?[\d.]+) E([\d.]+)(?: F(\d+))?\s*$')
def rdp(P, tol):
    keep = [False] * len(P); keep[0] = keep[-1] = True; st = [(0, len(P) - 1)]
    while st:
        a, b = st.pop(); ax, ay = P[a]; bx, by = P[b]; dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy); best, bi = 0, -1
        for i in range(a + 1, b):
            px, py = P[i]
            d = abs(dx * (ay - py) - dy * (ax - px)) / L if L > 1e-9 else math.hypot(px - ax, py - ay)
            if d > best: best, bi = d, i
        if best > tol: keep[bi] = True; st += [(a, bi), (bi, b)]
    return keep
out = open(dst, 'w'); run = []; runF = None; cur = (0.0, 0.0); lastF = None; nin = nout = 0
def flush():
    global run, lastF
    if not run: return
    P = [cur0] + [(x, y) for x, y, e in run]; E = [0.0] + [e for x, y, e in run]
    keep = rdp(P, TOL); acc = 0.0
    for i in range(1, len(P)):
        acc += E[i]
        if keep[i]:
            f = '' if runF == lastF else ' F%s' % runF
            out.write('G1 X%.3f Y%.3f E%.5f%s\n' % (P[i][0], P[i][1], acc, f)); lastF = runF; acc = 0.0
    run = []
cur0 = cur
for l in open(src):
    nin += 1
    m = rx.match(l)
    if m:
        x, y, e = float(m[1]), float(m[2]), float(m[3]); F = m[4] if m[4] else lastF if not run else runF
        if run and F != runF: flush(); cur0 = cur
        if not run: cur0 = cur; runF = F
        run.append((x, y, e)); cur = (x, y); continue
    flush()
    out.write(l)
    mm = re.match(r'^G[01] .*?X(-?[\d.]+) Y(-?[\d.]+)', l)
    if mm: cur = (float(mm[1]), float(mm[2]))
    mf = re.search(r' F(\d+)', l)
    if l.startswith(('G0', 'G1')) and mf: lastF = mf[1]
flush(); out.close()
print('строк было', nin)
