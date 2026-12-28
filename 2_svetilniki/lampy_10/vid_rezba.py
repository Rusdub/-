"""Резьба крупно по нитям: python3 vid_rezba.py корпус.gcode абажур.gcode выход.png"""
import sys; A = sys.argv; sys.argv = ['x']; import vid_sborka as v, numpy as np; p = v.p; K = []
b = v.seg(A[1], 106., 100., True); b = b[b[:, 2] > 150]; b[:, 2] -= 150; m = np.array([p.IDX['p_' + c] for c in v.CV[9][:4]])[b[:, 6].astype(int)]; B = v.sob(b, m)
for dz, sr in ((26., 1), (0., 1), (0., 0)):
    o = v.seg(A[2], 128., 128.); o = o[(o[:, 2] < 12) & (np.hypot(o[:, 0], o[:, 1]) < 72)]; o[:, 2] += 63.3 + dz; BB = B
    if not sr: f = lambda q: q[(q[:, 1] > -.3) & (q[:, 4] > -.3)]; o, BB = f(o), f(B)      # разрез по оси
    K.append(p.snimok(np.vstack([BB, v.sob(o, np.full(len(o), p.IDX['t_zol']))]), (0, -600, 230 if sr else 130), (0, 0, 66 if sr else 62), 5200, 760, 760, 16, (), .95, 5., (.80, .79, .76), (.74, .73, .70)))
from PIL import Image, ImageDraw, ImageFont
o = Image.new('RGB', (2300, 820), 'white'); d = ImageDraw.Draw(o); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 28)
for i, (k, t) in enumerate(zip(K, ('Абажур над горлышком', 'Закручен до упора', 'Разрез: витки в витках'))): o.paste(k, (770 * i, 0)); d.text((770 * i + 380, 790), t, font=f, fill=(30, 30, 30), anchor='mm')
o.save(A[3])
