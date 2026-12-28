"""Только для плетёных корпусов ламп и ваз, НЕ для абажуров. Темп, на котором владелец напечатал «Солнце и луну» за 12 часов (файл на 150 %, 28.12.2026):
первые 30 минут 20 мм/с, дальше скорость файла × 1,5 (не выше 72), на критичных местах 10 и сразу после них снова полная.
python3 -I skorost.py готовый.gcode выход.gcode [20 1.5 10 минут=30]. Печатать в «Стандартном» на 100 %.
После смены цвета первые 25 мм нити идут не быстрее 25 мм/с: иначе мелкие куски рвутся (серый у горлышка «Солнца и луны», 28.12.2026).
Критично — где под нитью ничего нет: до нитей ниже дальше 0,45 мм. Путь, пластик и температуры те же."""
import sys, os, re, math, numpy as np
from scipy.spatial import cKDTree
A = sys.argv; V1, KR, VK, MIN = [float(q) for q in A[3:7]] + [20., 1.5, 10., 30.][len(A[3:7]):]; VMAX = 72.
W = re.compile(r'([XYZEF])(-?\d*\.?\d+)'); DAL = .45
def tochki(a, b): n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / .3)); t = np.linspace(0, 1, n + 1)[:, None]; return np.array(a) + (np.array(b) - np.array(a)) * t
def main(src, dst):
    L = open(src, errors='ignore').read().split('\n'); assert any(l.startswith('M83') for l in L[:80]), 'нужен относительный E'
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../8_idei_dizain/sumka_yurta'); from vremya import est
    x = y = z = 0.; f = 1800.; on = False; S = []; D = {}                   # S: нити (строка, a, b, z, скорость в файле)
    for i, l in enumerate(L):
        if l.startswith(';LAYER:'): on = True
        elif l.startswith(';end_gcode'): on = False
        if l[:3] not in ('G0 ', 'G1 '): continue
        v = {a: float(b) for a, b in W.findall(l.split(';')[0])}; f = v.get('F', f); nx, ny, z = v.get('X', x), v.get('Y', y), v.get('Z', z)
        if on and v.get('E', 0) > 0 and (nx, ny) != (x, y): S.append((i, (x, y), (nx, ny), round(z, 2), f / 60, v['E'])); D.setdefault(round(z, 2), []).append(tochki((x, y), (nx, ny)))
        x, y = nx, ny
    D = {k: np.vstack(v) for k, v in D.items()}; ZZ = sorted(D); T = {}; z0 = ZZ[0]
    def derevo(q):
        if q not in T:
            p = [D[u] for u in ZZ if q - .36 < u < q - .01]; T[q] = cKDTree(np.vstack(p)) if p else None
        return T[q]
    zam = {}; vsego = krit = 0.; pr = None; cur = None; P = []
    for s in S:                                                          # куски не длиннее 1,5 мм, у каждого — есть ли под ним опора
        i, a, b, q, vf, e = s; d = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, int(math.ceil(d / 1.5))) if d > 2.5 else 1
        for j in range(n): P.append([i, n, j, tuple(np.array(a) + (np.array(b) - np.array(a)) * ((j + 1) / n)), (np.array(a) + (np.array(b) - np.array(a)) * ((j + .5) / n)), d / n, e / n, vf, q, False])
    M = np.array([p[4] for p in P]); Q = np.array([p[8] for p in P]); K = np.zeros(len(P), bool)
    for q in ZZ[1:]:
        m = np.flatnonzero(Q == q); t = derevo(q); K[m] = t.query(M[m])[0] > DAL if t is not None else True
    dl = np.array([p[5] for p in P]); st = np.array([p[0] for p in P]); i = 0
    while i < len(P):                                                    # ровный ход: просвет короче 1,2 мм между критичными не ускорять, огрызок короче 0,4 мм не тормозить
        j = i; r = 0.
        while j < len(P) and K[j] == K[i] and (j == i or st[j] - st[j - 1] <= 1): r += dl[j]; j += 1
        if K[i] and r < .4: K[i:j] = False
        elif not K[i] and r < 1.2 and i and j < len(P) and K[i - 1] and K[j] and st[i] - st[i - 1] <= 1 and st[j] - st[j - 1] <= 1: K[i:j] = True
        i = j
    G = {}
    for p, k in zip(P, K): G.setdefault(p[0], []).append((p, k))
    T0, _ = est(src); o = []; t = 0.; last = None; ON = False; star = 99.; f = 1800.; x = y = 0.; lay = 0; tm = {}
    for i, l in enumerate(L):
        if i in G:
            g = G[i]; qs = []
            for p, k in g:
                v = min(p[7], V1) if t < MIN * 60 else min(p[7] * KR, VMAX); v = min(v, 25.) if star < 25 else v; v = min(v, VK) if k else v; star += p[5]; t += p[5] / v; vsego += p[5]; krit += p[5] * k
                if qs and qs[-1][2] == v: qs[-1] = (p[3], qs[-1][1] + p[6], v)
                else: qs.append((p[3], p[6], v))
            for xy, e, v in qs: F = '' if v == last else ' F%d' % round(v * 60); last = v; o.append('G1 X%.3f Y%.3f E%.5f%s' % (*xy, e, F))
            continue
        if l.startswith(';LAYER:1'): ON = True                           # перелёты и отводы тоже × 1,5, как было на его 150 %; первый слой — как в файле
        if l[:3] in ('G0 ', 'G1 '):
            v = {a: float(b) for a, b in W.findall(l.split(';')[0])}
            if 'F' in v:
                f = v['F']
                if ON: l = re.sub(r'F\d+\S*', 'F%d' % (f * KR), l)
            elif last is not None: l += ' F%d' % (f * KR if ON else f)                       # своя скорость переезда не должна сбиться на скорость нити
            last = None; t += .06 if 'E' in v or 'Z' in v else .1
        elif l[:1] == 'T' and l[1:2].isdigit(): t += 10; star = 0.
        elif l.startswith(';TIME_ELAPSED'): l = ';TIME_ELAPSED:%d' % t
        o.append(l)
    open(dst, 'w').write('\n'.join(o)); T1, tc = est(dst); s = int(sum(T1.values()) + 9 * tc + 60); s0 = int(sum(T0.values()) + 9 * tc + 60); h = lambda s: '%d ч %02d мин' % (s // 3600, s % 3600 // 60)
    q = open(dst).read(); q = re.sub(r'(; estimated printing time \(normal mode\) = ).*', r'\g<1>%dh %dm %ds' % (s // 3600, s % 3600 // 60, s % 60), q, count=1); k_ = s / max(t, 1.); q = re.sub(r';TIME_ELAPSED:(\d+)', lambda m: ';TIME_ELAPSED:%d' % (int(m[1]) * k_), q); open(dst, 'w').write(q)
    e = lambda fn: sum(float(m) for m in re.findall(r'^G1 X\S+ Y\S+ E([\d.]+)', open(fn).read(), re.M)); print('%s: было %s, стало %s; критичных мест %.1f %% пути; пластик %.1f → %.1f мм' % (os.path.basename(dst), h(s0), h(s), 100 * krit / vsego, e(src), e(dst)))
if __name__ == '__main__': main(A[1], A[2])
