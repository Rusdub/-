"""Быстрый вид сетки (до нарезки): python3 vid_setka.py папка выход.png"""
import sys, numpy as np, trimesh
sys.argv, a = [sys.argv[0], '/dev/null', '/dev/null'], sys.argv
src = open(__file__.replace('vid_setka', 'vid_niti')).read(); i, j = src.index('PAL = '), src.index('A, CA = pts'); from PIL import Image
exec(src[i:src.index('def pts')].replace("R = np.array(R); ", "") + src[src.index('def kadr'):j])
P = []; C = []
for c, t in ((1, 3), (3, 1), (4, 2)):
    try: m = trimesh.load(a[1] + '/c%d.stl' % c)
    except Exception: continue
    p, _ = trimesh.sample.sample_surface(m, 5000000, seed=1); P.append(p); C.append(np.full(len(p), t))
P = np.vstack(P); C = np.concatenate(C); o = Image.new('RGB', (2220, 860), 'white'); o.paste(kadr(P, C, 118, 32), (0, 0)); o.paste(kadr(P, C, 165, 18), (1120, 0)); o.save(a[2])
