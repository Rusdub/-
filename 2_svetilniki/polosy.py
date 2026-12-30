"""Кромки готового одноцветного абажура вторым цветом целыми слоями (путь сопла тот же, без башни):
python3 polosy.py готовый.gcode выход.gcode слот_кромок низ_слоёв верх_слоёв"""
import re, sys, math
src, dst, sp, NIZ, VERH = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
L = open(src).read().split('\n'); a = int(next(l for l in L if re.fullmatch(r'T\d', l))[1]); b = sp - 1
T = int(next(l for l in L if l.startswith('M109 ')).split('S')[1].split()[0]); PA = next(l for l in L if l.startswith('SET_PRESSURE'))
N = sum(l.startswith(';LAYER:') for l in L); k = L.index(';start_gcode end')
L[:k] = [re.sub(r'\bT%d\b' % a, 'T%d' % b, l) for l in L[:k]]                  # начинает головка кромок
k = L.index(';start_gcode end') + 1                                              # вторая головка прочищается у края ДО печати
pr = lambda u, v, y, E1: ['G0 Z3.00 F1200', 'M104 S%d T%d' % (T, v), 'T%d' % v, 'M109 S%d T%d' % (T, v), PA] + E1
L[k:k] = ['G1 E-1.20 F2100'] + pr(b, a, 4.4, ['G0 X250.00 Y4.40 F12000', 'G0 Z0.30 F1200', 'G1 E8.20 F200', 'G1 X214.00 Y4.40 E2.70 F840', 'G1 X214.00 Y4.95 E0.04', 'G1 X246.00 Y4.95 E2.40', 'G1 E-1.20 F2100', 'G0 X238 Y4.95 F6000',
    'G0 Z3.00 F1200', 'M104 S0 T%d' % a, 'T%d' % b, 'M109 S%d T%d' % (T, b), PA, 'G1 E1.20 F2100'])
smeny = {NIZ: (b, a, 5.), N - VERH: (a, b, 8.)}; O = []; fan = 'M106 S0'; lay = -1; i = 0
def RVN(k):                                                                      # внутренний радиус стенки в слое k
    a_ = L.index(';LAYER:%d' % k); q = []
    for l in L[a_ + 1:]:
        if l.startswith(';LAYER:') or l == ';end_gcode': break
        m = re.match(r'G1 X([\d.]+) Y([\d.]+) E', l)
        if m: q.append(math.hypot(float(m[1]) - 128, float(m[2]) - 128))
    return min(w for w in q if w > max(q) - 2.2)
def xy(j):
    for l in L[j:]:
        m = re.match(r'G[01] X([\d.]+) Y([\d.]+)', l)
        if m: return m.group(1), m.group(2)
while i < len(L):
    l = L[i]
    if l.startswith('M106 S'): fan = l
    if l.startswith(';LAYER:'):
        lay = int(l[7:])
        for s, (u, v, _) in smeny.items():
            if lay == s - 5: O.append('M104 S%d T%d' % (T, v))                    # греть следующую головку заранее
        if lay in smeny:
            u, v, py = smeny[lay]; z = .3 * (lay + 1) + 2.; X, Y = xy(i + 1)
            while not L[i].startswith(';H'): O.append(L[i]); i += 1
            # смена НА МЕСТЕ, над деталью: спускаться чиститься к столу нельзя — 30.12.2026 каретка смяла готовый абажур
            f0 = math.atan2(float(Y) - 128, float(X) - 128); q = math.hypot(float(X) - 128, float(Y) - 128); r = RVN(lay) - .1; n_ = 60; D_ = 150. / r
            P = [(128 + r * math.cos(f0 + D_ * (k / n_ - 1)), 128 + r * math.sin(f0 + D_ * (k / n_ - 1))) for k in range(n_ + 1)]
            O.append(L[i]); O += ['G1 E-1.20 F2100', 'G0 Z%.2f F1200' % z, 'M104 S0 T%d' % u, 'T%d' % v, 'M109 S%d T%d' % (T, v), PA, 'G1 E2.40 F1200', 'G0 X%.2f Y%.2f F13200' % P[0], 'G0 Z%.2f F1200' % (.3 * (lay + 1)), fan]
            O += ['G1 X%.2f Y%.2f E%.4f F900' % (*p, D_ * r / n_ * .0624) for p in P[1:]]      # разгон: дуга 15 см по внутренней стороне стенки
            i += 1; continue
    if l == ';end_gcode': O.append('M104 S0 T%d' % b)
    O.append(l); i += 1
g = {a: 0., b: 0.}; t = None
for l in O:
    if re.fullmatch(r'T\d', l): t = int(l[1])
    m = re.match(r'G1 [^;]*E(-?[\d.]+)', l)
    if m: g[t] += float(m.group(1)) * math.pi * .875 ** 2 * 1.27 / 1000
u = [0.] * 4; u[a], u[b] = g[a], g[b]
for j, l in enumerate(O):
    if l.startswith('; filament: '): O[j] = '; filament: %d,%d' % (min(a, b) + 1, max(a, b) + 1)
    elif l.startswith('; filament used [g]'): O[j] = '; filament used [g] = ' + ','.join('%.2f' % q for q in u)
    elif l.startswith('; total filament used [g]'): O[j] = '; total filament used [g] = %.2f' % sum(u)
open(dst, 'w').write('\n'.join(O)); print('слоёв', N, 'г по слотам', ['%.0f' % q for q in u])
