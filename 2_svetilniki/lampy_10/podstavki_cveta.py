"""«Домбра» с медным абажуром и подставкой в четырёх цветах: python3 podstavki_cveta.py выход.jpg [путей]"""
import sys; A = sys.argv; sys.argv = ['x']; import vid_sborka as v, numpy as np, os
from PIL import Image, ImageDraw, ImageFont
p = v.p; spp = int(A[2]) if len(A) > 2 else 22; W, H = 560, 860
p.MAT.update(med2=(.50, .18, .07, .03, .45, .3), oliv=(.20, .17, .03, .03, .4, .4), o1=(.50, .18, .07, .03, .45, .3), o2=(.010, .115, .066, .0, .25, .5), o3=(.13, .04, .46, .0, .3, .4), o4=(.40, .41, .43, .03, .75, .18)); p.IDX.update({k: i for i, k in enumerate(p.MAT)})
b = v.seg('Lampa_1_5_Dombra_korpus_255_rezba_4slota_PLA.gcode', 106., 100., True); m = np.array([p.IDX[c] for c in ('p_ser', 'oliv', 'med2', 'p_zel')])[b[:, 6].astype(int)]; b[:, 2] += 24.9; b[:, [0, 1, 3, 4]] *= -1
o = v.seg('Lampy_abazhur_230_rezba_slot2_PLA.gcode', 128., 128.); o[:, 2] += 24.9 + 243.3; Q = [v.sob(b, m), v.sob(o, np.full(len(o), p.IDX['med2']))]
d = v.seg('Lampa_1_7_osnovanie_v3_slot3_seryi_PETG.gcode', 128., 128.); d[:, 2] = 25.2 - d[:, 2]; d[:, [1, 4]] *= -1; N = ['1. Медная', '2. Тёмно-зелёная', '3. Фиолетовая', '4. Серый хром']; I = []
for i in range(4): I.append(p.snimok(np.vstack(Q + [v.sob(d, np.full(len(d), p.IDX['o%d' % (i + 1)]))]), (0, -1500, 420), (0, 0, 212), 3.15 * H, W, H, spp, (), .95, 5.0, (.80, .79, .76), (.74, .73, .70)).convert('RGB'))
O = Image.new('RGB', (4 * W + 30, H + 64 + 330), 'white'); D = ImageDraw.Draw(O); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 32)
for i, q in enumerate(I): x = i * (W + 10); D.text((x + 14, 12), N[i], font=f, fill='black'); O.paste(q, (x, 60)); O.paste(q.crop((90, 640, 470, 860)).resize((W, 324), 3), (x, H + 68))
O.save(A[1], quality=93); print(O.size)
for f in ('Lampa_1_5_Dombra_korpus_255_rezba_4slota_PLA', 'Lampy_abazhur_230_rezba_slot2_PLA'): os.path.exists(f + '.gcode.npy') and os.remove(f + '.gcode.npy')
