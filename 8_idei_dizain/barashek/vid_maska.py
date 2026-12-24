"""Маска и резинка так, как они лягут на стол, по самому G-code. python3 vid_maska.py ПАПКА(с luch2) выход.jpg"""
import sys, math, subprocess
from scena import niti, zapis
from forma import F3
from PIL import Image
B, OUT = sys.argv[1:3]; A = niti(F3, 1.02); A = A[((A[:, 1] + A[:, 3]) / 2 < 253) & ((A[:, 2] + A[:, 4]) / 2 > 3)]          # без полоски промывки
t = math.radians(-25); R = [1, 0, 0, 0, math.cos(t), -math.sin(t), 0, math.sin(t), math.cos(t)]; fn = B + '/maska_stol'
zapis(fn + '.bin', A, 6, (128, 126, 2.)); open(fn + '.list', 'w').write(fn + '.bin ' + ' '.join('%.6f' % x for x in R) + ' 0 0 0\n')
subprocess.run([B + '/luch2', fn + '.list', fn + '.ppm'] + [str(x) for x in (1180, 960, 5, 0, 0, 700, 0, 0, 0, 21.4, -400)], check=True); Image.open(fn + '.ppm').save(OUT, quality=91)
