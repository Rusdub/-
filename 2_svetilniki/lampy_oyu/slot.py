"""Одноцветный готовый файл в другой слот, путь сопла тот же: python3 slot.py готовый.gcode выход.gcode 3"""
import re, sys
src, dst, n = sys.argv[1], sys.argv[2], int(sys.argv[3]); L = open(src).read().split('\n'); ts = {l for l in L if re.fullmatch(r'T\d', l)}; assert len(ts) == 1, ts
a = int(ts.pop()[1]); b = n - 1; O = []; m = 0
for l in L:
    q = l
    if l == 'T%d' % a: q = 'T%d' % b
    elif re.match(r'M10[49] ', l): q = re.sub(r'T%d\b' % a, 'T%d' % b, l)
    elif l.startswith('; filament: '): q = '; filament: %d' % n
    elif l.startswith('; filament used [g]'): g = l.split('=')[1].split(','); g[a], g[b] = g[b], g[a]; q = '; filament used [g] =' + ','.join(g)
    m += q != l; O.append(q)
open(dst, 'w').write('\n'.join(O)); print(dst, 'слот', a + 1, '->', n, 'строк изменено', m); [print('  ', l[:110]) for l in O if re.match(r'(T\d$|M10[49]|; filament|; estimated)', l)]
