"""Ободок и ушки другим цветом на голове: python3 cveta.py ПАПКА W H лучей УГОЛ выход.jpg [золотой,красный,жёлтый] — берёт детали, готовые после `vid.py ПАПКА … sbor`."""
import sys, math, pickle, subprocess, os, numpy as np
from PIL import Image, ImageDraw, ImageFont
B, W, H, SP, UG, OUT = sys.argv[1], *[int(v) for v in sys.argv[2:6]], sys.argv[6]
RX = lambda a: np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); RY = lambda a: np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
N, M, G, NH = pickle.load(open(B + '/nabor.pkl', 'rb')); TR = RX(math.radians(12)); cm = np.array([0., 72., 12.]); NG = [(n, TR @ r, TR @ (t - cm) + cm + (0, 0, -8)) for n, r, t in NH]; R = RY(math.radians(UG))
VAR = [('ЗОЛОТОЙ', 3, (245, 205, 110)), ('КРАСНЫЙ', 1, (255, 130, 130)), ('ЖЁЛТЫЙ', 8, (255, 225, 90))]; VAR = [v for v in VAR if v[0].lower() in sys.argv[7].split(',')] if len(sys.argv) > 7 else VAR[:2]; o = Image.new('RGB', ((W + 10) * len(VAR) - 10, H + 70), (34, 36, 42)); d = ImageDraw.Draw(o); f1 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30)
for i, (nm, c, k) in enumerate(VAR):
    L = []
    for n, r, t in NG:
        b = n.split('/')[-1]
        if b.startswith(('gob', 'guho')): A = np.fromfile(n, np.float32).reshape(-1, 11); A[A[:, 1] == 2, 1] = c; n = B + '/c%d_%s' % (c, b); A.tofile(n)
        L.append((n, R @ r, R @ t))
    L += [(n, R, np.zeros(3)) for n in G]; fn = B + '/cv%d.ppm' % c
    with open(fn + '.list', 'w') as f:
        for n, r, t in L: f.write(n + ' ' + ' '.join('%.6f' % x for x in np.asarray(r).ravel()) + ' ' + ' '.join('%.4f' % x for x in t) + '\n')
    subprocess.run([B + '/luch2', fn + '.list', fn] + [str(x) for x in (W, H, SP, 0., 22., 1000, 0., -4., 0, 17.6, -400)], check=True); o.paste(Image.open(fn), (i * (W + 10), 70)); d.text((i * (W + 10) + 16, 16), nm, font=f1, fill=k)
o.save(OUT, quality=91); print(o.size)
