"""Вид подставки по нитям из файла, с ёлкой сверху и отдельно: python3 vid_pod.py подставка.gcode выход.png [путей=24] [масштаб=1] [цвет=med] [пол паза=54]"""
import sys, numpy as np
import podstavki as p, vid
from PIL import Image
fn, out = sys.argv[1:3]; spp = int(sys.argv[3]) if len(sys.argv) > 3 else 24; ms = float(sys.argv[4]) if len(sys.argv) > 4 else 1.; col = sys.argv[5] if len(sys.argv) > 5 else 'med'; H = float(sys.argv[6]) if len(sys.argv) > 6 else 54.
q = vid.niti(fn); S = np.c_[q, np.full(len(q), p.IDX[col])].astype(np.float32); W, HH = int(760 * ms), int(640 * ms); I = []
for Q, eye, look, f in ((np.vstack([S, p.elka(H)]), (0, -760, 250), (0, 0, 60), 2.42), (S, (0, -640, 520), (0, 0, 22), 2.62), (np.vstack([S, p.elka(H)]), (0, -420, 118), (0, -100, 52), 2.7)): I.append(p.snimok(Q, eye, look, f * W, W, HH, spp))
o = Image.new('RGB', (sum(i.width for i in I) + 20, HH), 'white'); x = 0
for i in I: o.paste(i, (x, 0)); x += i.width + 10
o.save(out); print(o.size, len(S))
