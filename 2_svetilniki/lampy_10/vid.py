"""Вид низа по нитям из файла: python3 vid.py файл.gcode выход.png поворот° [x,z,масштаб|-] [путей] [moi — цвета PLA владельца] [ось X,Y стола]"""
import sys, os, re, math, numpy as np
A = sys.argv; sys.argv = ['x', 'y']; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../lampy_4')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import vid_g as V; p = V.p
import figury
C = dict(w=(.80, .76, .66), b=(.022, .075, .33), g=(.50, .30, .07), r=(.42, .022, .018)); NM = int(re.search(r'(\d+)', os.path.basename(A[1])).group(1)) if re.search(r'\d', os.path.basename(A[1])) else 2; C.update(figury.FIG[NM]().get('palitra', {}))
if len(A) > 6 and A[6] == 'moi': C.update(w=(.40, .41, .43), b=(.03, .22, .08), g=(.52, .32, .07), r=(.66, .17, .29))      # PLA шёлк владельца: серый, зелёный, золотой, розовый
for k in C: p.MAT['x_' + k] = (*C[k], .0, .28, .45)
p.IDX.update({k: i for i, k in enumerate(p.MAT)})
Q = V.niti(A[1], {0: 'x_w', 1: 'x_b', 2: 'x_g', 3: 'x_r'}, 106., 100.); a = math.radians(float(A[3])); spp = int(A[5]) if len(A) > 5 else 16
for k in (0, 3): x, y = Q[:, k].copy(), Q[:, k + 1].copy(); Q[:, k] = x * math.cos(a) - y * math.sin(a); Q[:, k + 1] = x * math.sin(a) + y * math.cos(a)
e, l, f = ((-8, -1100, 240), (-8, 0, 122), 3.75) if len(A) < 5 or A[4] == '-' else (lambda x, z, k: ((x, -900, z + 90), (x, 0, z), k))(*map(float, A[4].split(',')))
p.snimok(Q, e, l, f * 900, 720, 900, spp, (), .95, 5.0, (.80, .79, .76), (.74, .73, .70)).save(A[2])
