"""Насколько наружная (видимая) нить съезжает мимо слоя под ней: python3 -I 0_proverka/sdvig.py файл.gcode [cx cy]
Порог взят с настоящего брака (корпус «Мукарнас», фото 30.12.2026): на плечах сдвиг больше 0,34 мм был у 20–30 % нити, стенка в одну нить сползла.
Плохо: больше 0,34 мм у 8 % наружной нити в полосе 3 мм по высоте. Хорошо: меньше 3 %."""
import sys, os; import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../2_svetilniki/lampy_oyu')); import visyat as V
f = sys.argv[1]; C = np.array([float(q) for q in sys.argv[2:4]] or [128., 128.]); pr = None; zp = 0; B = {}; NB = 1440
for z, P in V.sloi(f):
    A = np.vstack([V.gust(p) for p in P]) - C; r = np.hypot(*A.T); b = ((np.arctan2(A[:, 1], A[:, 0]) / 2 / np.pi + .5) * NB).astype(int) % NB; mx = np.zeros(NB); np.maximum.at(mx, b, r)
    if pr is not None:
        m = r > mx[b] - .25; d = cKDTree(pr).query(A[m])[0]; B.setdefault(int(z // 3) * 3, []).append(((d > .34).mean() * 100, (d > .5).mean() * 100, np.percentile(d, 95), z - zp))
    pr = A; zp = z
P = [(k, *np.mean(v, 0)) for k, v in sorted(B.items())]; bad = [q for q in P if q[1] > 8]
print('%s: полос с браком %d из %d%s' % (os.path.basename(f), len(bad), len(P), '' if bad else ' — хорошо'))
for q in sorted(bad, key=lambda q: -q[1])[:12]: print('  z %d–%d: дальше 0,34 мм %.0f %% нити, дальше 0,5 мм %.0f %%, 95 %% нити до %.2f мм, слой %.2f' % (q[0], q[0] + 3, *q[1:]))
