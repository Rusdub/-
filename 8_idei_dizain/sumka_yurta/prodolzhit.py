"""Продолжение сумки поверх начатой (пауза на слое 8, 2,4 мм). Слой 8 мог остаться недопечатанным, поэтому всё опущено на 0,15 мм:
есть слой — нить ложится с нажимом, нет — достаёт до слоя 7. Первый проход с добавкой пластика 15 %.
python3 prodolzhit.py отрезанный.gcode выход.gcode секунды"""
import re, sys
L = open(sys.argv[1], errors='ignore').read().split('\n'); i = next(k for k, l in enumerate(L) if l == ';start_gcode end'); s = int(sys.argv[3]); o = []; n = -1; first = True
for k, l in enumerate(L):
    if l.startswith('; estimated printing time'): l = '; estimated printing time (normal mode) = %dh %dm %ds' % (s // 3600, s % 3600 // 60, s % 60)
    if k == i: o += ['G1 E-1.60 F2100']                                             # не тянуть нитку от угла к сумке
    if k > i:
        if l.startswith(';LAYER:'): n += 1
        if l.startswith('G') and ' Z' in l: l = re.sub(r' Z([\d.]+)', lambda m: ' Z%.2f' % (float(m[1]) - .15), l)
        if n == 0 and l.startswith('G1 X') and ' E' in l: l = re.sub(r' E([\d.]+)', lambda m: ' E%.4f' % (float(m[1]) * 1.15), l)
        if n == 0 and l.startswith('G1 X') and ' F' in l: l = re.sub(r' F(\d+)', lambda m: ' F%d' % (int(m[1]) * .75), l)
        if first and n == 0 and l.startswith('G0 Z'): continue
        if first and n == 0 and l.startswith('G0 X'): o += [re.sub(r' F\d+', ' F9000', l)]; continue      # к сумке — на безопасной высоте
        if first and n == 0 and l.startswith('G1 Z'): o += [l, 'G1 E1.60 F1800']; first = False; continue
    o.append(l)
open(sys.argv[2], 'w').write('\n'.join(o))
