"""Рог, каким он будет на половине печати и готовый: видно, что внутри пусто. python3 rog_vnutri.py ПАПКА(с luch2) выход.jpg"""
import sys, math, subprocess, numpy as np
from scena import niti, zapis
from forma import *
from PIL import Image, ImageDraw, ImageFont
B, OUT = sys.argv[1:3]; A = niti(F2); m = (A[:, 1] + A[:, 3]) / 2; A = A[(m < 126) & (m > 5)]; c = [(A[:, 1].min() + A[:, 1].max()) / 2, (A[:, 2].min() + A[:, 2].max()) / 2]; W, H = 760, 620
t = math.radians(-38); R = np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]]); f1 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 28); f2 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 19)
o = Image.new('RGB', (W * 2 + 10, H + 90), (34, 36, 42)); d = ImageDraw.Draw(o)
for i, (zm, a, b) in enumerate([(15., 'НА ПОЛОВИНЕ ПЕЧАТИ', 'внутри пусто, стенка 0,7 мм'), (99., 'ГОТОВЫЙ РОГ', 'сверху закрыт')]):
    fn = B + '/pol%d' % i; zapis(fn + '.bin', A[A[:, 5] <= zm], 3, (c[0], c[1], 8.)); open(fn + '.list', 'w').write(fn + '.bin ' + ' '.join('%.6f' % x for x in R.ravel()) + ' 0 0 0\n')
    subprocess.run([B + '/luch2', fn + '.list', fn + '.ppm'] + [str(x) for x in (W, H, 8, 0, 0, 600, 0, 4, 0, 11.5, -400)], check=True); x = i * (W + 10); o.paste(Image.open(fn + '.ppm'), (x, 90)); d.text((x + 14, 12), a, font=f1, fill='white'); d.text((x + 14, 52), b, font=f2, fill=(150, 235, 150))
o.save(OUT, quality=91); print(o.size)
