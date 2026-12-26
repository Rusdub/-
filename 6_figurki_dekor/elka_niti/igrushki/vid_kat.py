"""Все игрушки лицом: python3 vid_kat.py выход.png [путей]"""
import sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../podstavki', HERE + '/..']
from PIL import Image, ImageDraw, ImageFont
import podstavki as p, risunki as r
NL, LH = 8, .2
def otr(name):
    """Отрезки: x, y, слой."""
    fr, F = r.VSE[name][1](); o = []
    for l in range(NL):
        for P in fr + F[l % len(F)]:
            for a, b in zip(P[:-1], P[1:]):
                if np.hypot(*(b - a)) > 1e-3: o.append((*a, *b, l))
    return np.array(o)
if __name__ == '__main__':
    I = []; ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 24)
    for i in range(8):
        S = otr(i); S = S[np.argsort(S[:, 4])]; Q = np.c_[S[:, 0], S[:, 1] + 60, -S[:, 4] * LH * -1, S[:, 2], S[:, 3] + 60, np.full(len(S), .26), np.full(len(S), .12), np.full(len(S), p.IDX['med' if i % 2 == 0 else 'serebro'] + 100)].astype(np.float32)
        Q[:, 2] = S[:, 4] * LH; im = p.snimok(Q, (-60, -330, 90), (0, 0, 57), 2650, 480, 500, int(sys.argv[2]) if len(sys.argv) > 2 else 12, bg=(.10, .16, .14), tab=(.05, .09, .075)); ImageDraw.Draw(im).text((14, 10), '%d. %s' % (i + 1, r.VSE[i][0]), font=ft, fill=(240, 240, 235)); I.append(im)
    o = Image.new('RGB', (4 * 488, 2 * 508), 'white')
    for i, m in enumerate(I): o.paste(m, (i % 4 * 488, i // 4 * 508))
    o.save(sys.argv[1])
