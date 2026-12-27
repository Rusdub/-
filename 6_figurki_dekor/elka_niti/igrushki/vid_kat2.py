"""Версия 2 лицом: python3 vid_kat2.py выход.png [путей] [номера через запятую]"""
import sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../podstavki', HERE + '/..']
from PIL import Image, ImageDraw, ImageFont
import podstavki as p, risunki2 as r
LH = .2
CV = {'krasn': 'zelpetg', 'zoloto': 'zheltyi'} if os.environ.get('CVET', '1') == '1' else {'krasn': 'zheltyi', 'zoloto': 'zelpetg'}
def niti(D, vse=True):
    """Нити лицом к зрителю: x0, y0, z, x1, y1, полуширина, полувысота, материал."""
    o = []
    for q in D:
        if q[0] == 'kap': _, c, x, y, R, l = q; o.append((x - .005, y, l * LH, x + .005, y, R, R * .75, p.IDX[CV[c]] + 100)); continue
        c, a, b, L = q
        for P in L:
            P = np.asarray(P)
            for l in (range(a, b) if vse else (b - 1,)):
                for A, B in zip(P[:-1], P[1:]):
                    if np.hypot(*(B - A)) > 1e-3: o.append((*A, l * LH + .1, *B, .26, .125, p.IDX[CV[c]] + 100))
    return np.array(o, np.float32)
if __name__ == '__main__':
    I = []; ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 26); T = 560; N = [int(q) for q in sys.argv[3].split(',')] if len(sys.argv) > 3 else range(1, 9)
    for i in N:
        S = niti(r.igrushka(i - 1)); S[:, [1, 4]] += 60 + (2 if i == 7 else -2 if i in (1, 5) else 0); im = p.snimok(S, (-70, -330, 110), (0, 0, 58), 2450, T, T, int(sys.argv[2]) if len(sys.argv) > 2 else 16, bg=(.13, .13, .15), tab=(.075, .072, .08)); ImageDraw.Draw(im).text((14, 10), '%d. %s' % (i, r.VSE[i - 1][0]), font=ft, fill=(240, 240, 235)); I.append(im)
    n = min(4, len(I)); o = Image.new('RGB', (n * (T + 8), -(-len(I) // n) * (T + 8)), 'white')
    for i, m in enumerate(I): o.paste(m, (i % n * (T + 8), i // n * (T + 8)))
    o.save(sys.argv[1])
