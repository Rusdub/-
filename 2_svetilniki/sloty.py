"""Готовый файл лампы — под другие катушки, без пересборки: python3 sloty.py готовый.gcode выход.gcode 3142
Четыре цифры — в какой слот переехали бывшие слоты 1,2,3,4 (для одноцветного: цифра на месте бывшего слота, остальные любые). PLA 225/60 → PETG 240/80, обдув и прижим нити — как в gen_figura.py. Файл уже PETG — меняются только слоты. Путь сопла не меняется."""
import sys, re
TE = {225: 240, 185: 205, 213: 228, 0: 0}; OB = {0: 0, 100: 70, 200: 110, 230: 140}
def pere(src, dst, m):
    m = [int(c) - 1 for c in m]; assert sorted(m) == [0, 1, 2, 3]; o = []; n = 0; pla = 'filament_type = PLA' in open(src).read()[-3000:]
    k = 1.27 / 1.24 if pla else 1.                    # файл уже PETG — меняются только слоты
    for l in open(src):
        c = l[0]
        if c == 'T' and l[1:2].isdigit(): l = 'T%d\n' % m[int(l[1])]
        elif l.startswith(('M104 ', 'M109 ')): a, b = map(int, re.match(r'M10[49] S(\d+) T(\d)', l).groups()); l = '%s S%d T%d\n' % (l[:4], TE[a] if pla else a, m[b])
        elif pla and l.startswith('M106 S'): l = 'M106 S%d\n' % OB[int(l[6:])]
        elif l.startswith(('M140 S60', 'M190 S60')): l = l[:4] + ' S80\n'
        elif 'ADVANCE=0.025' in l: l = 'SET_PRESSURE_ADVANCE ADVANCE=0.0325\n'
        elif l.startswith('; filament used [g]'):
            g = [float(q) for q in l.split('=')[1].split(',')]; q = [0.] * 4
            for i, x in enumerate(g): q[m[i]] = x * k
            l = '; filament used [g] = ' + ','.join('%.2f' % x for x in q) + '\n'; print('г по слотам 1–4:', [round(x) for x in q])
        elif l.startswith('; total filament used [g]'): l = '; total filament used [g] = %.2f\n' % (float(l.split('=')[1]) * k)
        elif l.startswith('; filament_type'): l = l.replace('PLA', 'PETG')
        elif l.startswith('; filament: '): l = '; filament: ' + ','.join(sorted(str(m[int(q) - 1] + 1) for q in l[12:].split(','))) + '\n'
        o.append(l)
    open(dst, 'w').writelines(o)
if __name__ == '__main__': pere(*sys.argv[1:4])
