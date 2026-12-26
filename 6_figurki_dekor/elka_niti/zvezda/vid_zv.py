"""Вид звезды по нитям: python3 vid_zv.py выход.png звезда.gcode [ещё.gcode …] — каждая стоя, лицом и вполоборота."""
import sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + '/../podstavki', HERE + '/..']
import podstavki as p, vid
from PIL import Image
def stoya(fn, cx, cy, z0, mat, t=2.7):
    """Нити лежачей детали, поставленной лицом к зрителю: cx, cy — её место на столе, z0 — высота, t — середина толщины."""
    q = vid.niti(fn); q[:, [0, 3]] -= cx - 128; q[:, [1, 4]] += 128 - cy + z0; q[:, 2] -= t; return np.c_[q, np.full(len(q), p.IDX[mat] + 100)].astype(np.float32)
if __name__ == '__main__':
    I = []
    for fn in sys.argv[2:]:
        S = stoya(fn, 128, 124, 60, 'med')
        for eye in ((0, -420, 90), (-260, -330, 120)): I.append(p.snimok(S, eye, (0, 0, 60), 1500, 520, 520, 24))
    o = Image.new('RGB', (sum(i.width for i in I) + 10 * len(I) - 10, 520), 'white'); x = 0
    for i in I: o.paste(i, (x, 0)); x += i.width + 10
    o.save(sys.argv[1]); print(o.size)
