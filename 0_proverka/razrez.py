"""Разрез кармана и крышки: слои по файлу. python3 razrez.py файл.gcode выход.png z1,z2,..  x0 x1 y0 y1 масштаб"""
import sys, numpy as np
from PIL import Image, ImageDraw
A = np.fromfile(sys.argv[1], np.float32).reshape(-1, 8); zs = [float(q) for q in sys.argv[3].split(',')]; x0, x1, y0, y1, k = map(float, sys.argv[4:9]); C = {1: (60, 60, 66), 2: (210, 40, 40), 4: (30, 90, 220), 5: (40, 150, 60)}; I = []
for z in zs:
    zz = A[np.abs(A[:, 4] - z).argmin(), 4]; im = Image.new('RGB', (int((x1 - x0) * k), int((y1 - y0) * k) + 22), 'white'); d = ImageDraw.Draw(im); d.text((4, 2), 'z %.1f' % zz, fill='black')
    for q in A[np.abs(A[:, 4] - zz) < .01]:
        if max(q[0], q[2]) < x0 or min(q[0], q[2]) > x1 or max(q[1], q[3]) < y0 or min(q[1], q[3]) > y1: continue
        p = [((q[0] - x0) * k, 22 + (y1 - q[1]) * k), ((q[2] - x0) * k, 22 + (y1 - q[3]) * k)]; r = q[6] * k / 2; d.line(p, fill=C[int(q[7])], width=max(1, int(q[6] * k))); [d.ellipse((a - r, b - r, a + r, b + r), fill=C[int(q[7])]) for a, b in p]
    I.append(im)
o = Image.new('RGB', (max(i.width for i in I), sum(i.height + 4 for i in I)), (180, 180, 180)); y = 0
for i in I: o.paste(i, (0, y)); y += i.height + 4
o.save(sys.argv[2]); print(o.size)
