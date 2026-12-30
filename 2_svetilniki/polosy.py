"""Кромки готового одноцветного абажура вторым цветом целыми слоями (путь сопла тот же, без башни):
python3 polosy.py готовый.gcode выход.gcode слот_кромок низ_слоёв верх_слоёв"""
import re, sys, math
src, dst, sp, NIZ, VERH = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
L = open(src).read().split('\n'); a = int(next(l for l in L if re.fullmatch(r'T\d', l))[1]); b = sp - 1
T = int(next(l for l in L if l.startswith('M109 ')).split('S')[1].split()[0]); PA = next(l for l in L if l.startswith('SET_PRESSURE'))
N = sum(l.startswith(';LAYER:') for l in L); k = L.index(';start_gcode end')
L[:k] = [re.sub(r'\bT%d\b' % a, 'T%d' % b, l) for l in L[:k]]                  # начинает головка кромок
smeny = {NIZ: (b, a, 5.), N - VERH: (a, b, 8.)}; O = []; fan = 'M106 S0'; lay = -1; i = 0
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
            if lay == s - 3: O.append('M104 S%d T%d' % (T, v))                    # греть следующую головку заранее
        if lay in smeny:
            u, v, py = smeny[lay]; z = .3 * (lay + 1) + 2.; X, Y = xy(i + 1)
            while not L[i].startswith(';H'): O.append(L[i]); i += 1
            O.append(L[i]); O += ['G1 E-1.80 F2100', 'G0 Z%.2f F1800' % z, 'M104 S185 T%d' % u, 'T%d' % v, 'M109 S%d T%d' % (T, v), PA,
                'G0 X250.00 Y%.2f F12000' % py, 'G0 Z0.30 F1200', 'G1 E8.00 F200', 'G1 X214.00 Y%.2f E2.70 F840' % py, 'G1 X214.00 Y%.2f E0.04' % (py + .55),
                'G1 X246.00 Y%.2f E2.40' % (py + .55), 'G1 E-1.20 F2100', 'G0 Z%.2f F1800' % z, 'G0 X%s Y%s F13200' % (X, Y), 'G0 Z%.2f F1800' % (.3 * (lay + 1)), 'G1 E1.20 F1800', fan]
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
