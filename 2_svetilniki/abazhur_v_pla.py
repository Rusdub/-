"""Готовый одноцветный абажур или крышка из PETG — в PLA: python3 abazhur_v_pla.py готовый.gcode выход.gcode слот(1..4)
225/60, прижим нити 0,025, обдув как у PLA-абажуров lampy_4 (низ 100, дальше 200, на пролётах 230). Путь сопла не меняется."""
import re, sys
VR = '/home/user/-/8_idei_dizain/barashek'                  # расчёт времени vremya.py
def pere(src, dst, sl):
    n = int(sl) - 1; o = []; seen = set(); L = 0
    OB = {0: 0, 100: 100, 90: 200, 170: 230, 200: 230}
    T = open(src).readlines(); st = {int(l[1]) for l in T if re.match(r'T\d', l)}; assert len(st) == 1, st; s = st.pop()
    p = lambda t: n if t == s else s if t == n else t
    for l in T:
        if re.match(r'T\d', l): l = 'T%d\n' % n
        elif l.startswith(('M104 ', 'M109 ')):
            a, b = map(int, re.match(r'M10[49] S(\d+) T(\d)', l).groups()); l = '%s S%d T%d\n' % (l[:4], {240: 225, 0: 0}[a], p(b))
        elif l.startswith('M106 S'): v = int(l[6:]); seen.add(v); l = 'M106 S%d\n' % OB[v]
        elif l.startswith(('M140 S80', 'M190 S80')): l = l[:4] + ' S60\n'
        elif 'ADVANCE=0.0325' in l: l = l.replace('0.0325', '0.025')
        elif l.startswith('; filament used [g]'): g = sum(map(float, l.split('=')[1].split(','))) * 1.24 / 1.27; l = '; filament used [g] = ' + ','.join('%.2f' % (g if i == n else 0) for i in range(4)) + '\n'
        elif l.startswith('; total filament used [g]'): l = '; total filament used [g] = %.2f\n' % (float(l.split('=')[1]) * 1.24 / 1.27)
        elif l.startswith('; filament_type'): l = l.replace('PETG', 'PLA')
        elif l.startswith('; filament: '): l = '; filament: %d\n' % (n + 1)
        o.append(l)
    # шёлк PLA: подача не больше 7 мм³/с — где больше, ход медленнее, путь и пластик те же
    x = y = 0.; f = fo = 0.; r = []; k = 0
    for l in o:
        if l[:3] in ('G0 ', 'G1 '):
            d = dict((a, float(v)) for a, v in re.findall(r'([XYZEF])([-\d.]+)', l)); f = d.get('F', f); nx, ny = d.get('X', x), d.get('Y', y); s_ = ((nx - x) ** 2 + (ny - y) ** 2) ** .5; w = f
            if s_ > .02 and d.get('E', 0) > 0: w = min(f, int(7 * 60 * s_ / (d['E'] * 2.405)))
            if w != fo or 'F' in d: l = re.sub(r' F[\d.]+', '', l.rstrip()) + ' F%d\n' % w; k += w < f
            fo = w; x, y = nx, ny
        r.append(l)
    bez = lambda t: [re.sub(r' F[\d.]+', '', l).rstrip() for l in t if l[:3] in ('G0 ', 'G1 ')]
    assert bez(T) == bez(r); open(dst, 'w').writelines(r)
    sys.path.insert(0, VR); import vremya; q = int(sum(vremya.est(dst)[0].values()) + 60)
    r = ['; estimated printing time (normal mode) = %dh %dm %ds\n' % (q // 3600, q % 3600 // 60, q % 60) if l.startswith('; estimated printing') else l for l in r]; open(dst, 'w').writelines(r)
    print(dst, '%.0f г, %d ч %02d мин' % (g, q // 3600, q % 3600 // 60), 'ходов', len(bez(r)), 'путь тот же, строк с новой скоростью', k)
if __name__ == '__main__': pere(*sys.argv[1:4])
