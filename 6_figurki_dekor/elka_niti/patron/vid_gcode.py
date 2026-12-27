"""Вид готового по нитям из файлов: python3 vid_gcode.py переходник.gcode колпачок.gcode подставка.gcode папка"""
import sys, os, numpy as np
A = sys.argv; HERE = os.path.dirname(os.path.abspath(__file__)); sys.argv = ['x', 'y']; sys.path[:0] = [HERE, HERE + '/..', HERE + '/../podstavki', HERE + '/../zvezda']
import vid, svet, podstavki as p, vid_patron as V
up = lambda q, d: q + np.array([0, 0, d] + [0] * (q.shape[1] - 3), np.float32); D = A[4]
P, K, S = [svet.dob(vid.niti(f), m) for f, m in ((A[1], 'zelpetg'), (A[2], 'med'), (A[3], 'med'))]; V.ZP = 9.9
lamp = V.reflektor(); pat = V.patron(); E = p.elka(54.); z = lambda q, y=-8.: q[q[:, 1] > y]; Zv = 9.6
I = [p.snimok(np.vstack([z(S), z(E[E[:, 2] < 215]), up(P, .6), up(pat, .6), up(lamp, .6), up(z(K, 0.), Zv)]), (0, -800, 300), (0, 0, 98), 2.55 * 800, 800, 800, 30),
     p.snimok(np.vstack([P, up(pat, 45), up(lamp, 65), up(K, 190)]), (0, -950, 430), (0, 0, 160), 2.0 * 800, 700, 800, 30),
     p.snimok(np.vstack([z(S, 40.), z(E[E[:, 2] < 75], 40.), up(z(P, 40.), .6)]), (0, -40, 105), (30, 104, 42), 1.25 * 800, 760, 800, 40)]
from PIL import Image, ImageDraw, ImageFont
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20); o = Image.new('RGB', (sum(i.width + 8 for i in I) - 8, 800), 'white'); x = 0
for i, t in zip(I, ('В сборе (разрез)', 'Что печатать', 'Лапка держит ёлку (изнутри)')): ImageDraw.Draw(i).text((14, 12), t, font=f, fill='black'); o.paste(i, (x, 0)); x += i.width + 8
o.save(D + '/vg.jpg', quality=92); print(o.size)
