"""Опрокинется ли арка 1.3: python3 -I ustoi.py файл.gcode — центр тяжести с абажуром 180 г и патроном с лампой 70 г, угол опрокидывания и сила у верха абажура; без груза и с песком в ногах."""
import sys, re, math, numpy as np
r = re.compile(r'([XYZE])(-?\d*\.?\d+)'); x = y = z = 0.; M = np.zeros(4); lo = []
for l in open(sys.argv[1], errors='ignore'):
    if l[:3] not in ('G0 ', 'G1 '): continue
    v = {a: float(b) for a, b in r.findall(l.split(';')[0])}; nx, ny, z = v.get('X', x), v.get('Y', y), v.get('Z', z); e = v.get('E', 0)
    if e > 0 and (nx, ny) != (x, y) and nx < 214 and 50 < ny < 150 and 50 < y < 150:
        op = 100 < (x + nx) / 2 < 129 and z < 95                          # опора под сводом вынимается
        if not op:
            M += np.array([(x + nx) / 2, (y + ny) / 2, z, 1]) * e
            if z < .7: lo.append((nx, ny))
    x, y = nx, ny
lo = np.array(lo); g = M[3] * 2.405 * 1.24e-3; c = M[:3] / M[3]; D = np.ptp(lo[:, 1]); print('корпус без опоры %.0f г, ц.т. z %.0f; пятно на столе %.0f × %.0f мм' % (g, c[2], np.ptp(lo[:, 0]), D))
for p in (0, 300, 600):
    m = g + 250 + p; zc = (g * c[2] + 180 * 330 + 70 * 270 + p * 25) / m; print('песок %d г: всего %.0f г, ц.т. %.0f мм, падает вперёд/назад с наклона %.0f°, толчок у верха абажура (400 мм) %.1f Н' % (p, m, zc, math.degrees(math.atan(D / 2 / zc)), m * 9.81e-3 * D / 2 / 400))
