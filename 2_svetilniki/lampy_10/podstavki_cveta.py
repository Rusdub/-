"""«Домбра» с медным абажуром и подставкой в четырёх цветах: python3 podstavki_cveta.py выход.jpg [путей]"""
import sys; A = sys.argv; sys.argv = ['x']; import vid_sborka as v, numpy as np, os
from PIL import Image, ImageDraw, ImageFont
p = v.p; spp = int(A[2]) if len(A) > 2 else 22; W, H = 560, 860
p.MAT.update(med2=(.50, .18, .07, .03, .45, .3), hrom=(.15, .16, .18, .03, .75, .2)); NG = 12
def ramp(im, T):      # хамелеоны: цвет зависит от того, под каким углом видна нить (фото владельца 29.12.2026)
    for k in range(NG): q = k / (NG - 1) * (len(T) - 1); a = min(int(q), len(T) - 2); p.MAT['%s%d' % (im, k)] = (*(np.array(T[a]) * (a + 1 - q) + np.array(T[a + 1]) * (q - a)), .03, .5, .28)
ramp('zz', [(.50, .33, .02), (.34, .33, .03), (.05, .33, .11), (.02, .26, .12)]); ramp('h1', [(.50, .52, .06), (.07, .40, .09), (.03, .31, .27), (.03, .15, .42)]); ramp('h2', [(.72, .23, .04), (.55, .05, .04), (.44, .03, .12), (.13, .07, .36)]); ramp('h3', [(.55, .27, .14), (.52, .06, .16), (.24, .04, .22), (.07, .05, .24)])      # новые трёхцветные, фото 29.12.2026
ramp('ff', [(.30, .03, .30), (.12, .035, .50), (.03, .06, .52), (.015, .20, .42), (.01, .30, .25)]); p.IDX.update({k: i for i, k in enumerate(p.MAT)})
def ham(q, im):
    a = np.arctan2(q[:, 4] - q[:, 1], q[:, 3] - q[:, 0]); f = np.arctan2(q[:, 1] + q[:, 4], q[:, 0] + q[:, 3]); d = np.mod(a - f - np.pi / 2 + np.pi / 2, np.pi) - np.pi / 2      # наклон грани клетки к стенке
    w = .5 + .30 * np.cos(f + np.pi / 2 - .5) * -1 + .15 + 1.1 * d; return np.array([p.IDX['%s%d' % (im, k)] for k in range(NG)])[np.clip((w * NG).astype(int), 0, NG - 1)]
def cvet(q, c): return ham(q, c) if c in ('zz', 'ff', 'h1', 'h2', 'h3') else np.full(len(q), p.IDX[c])
b = v.seg('Lampa_1_5_Dombra_korpus_255_rezba_4slota_PLA.gcode', 106., 100., True); b[:, 2] += 24.9; b[:, [0, 1, 3, 4]] *= -1; m = np.zeros(len(b), int); T = b[:, 6].astype(int)
for t, c in enumerate(('hrom', 'zz', 'med2', 'ff')): m[T == t] = cvet(b[T == t], c)
o = v.seg('Lampy_abazhur_230_rezba_slot2_PLA.gcode', 128., 128.); o[:, 2] += 24.9 + 243.3; Q = [v.sob(b, m), v.sob(o, np.full(len(o), p.IDX['med2']))]
d = v.seg('Lampa_1_7_osnovanie_v3_slot3_seryi_PETG.gcode', 128., 128.); d[:, 2] = 25.2 - d[:, 2]; d[:, [1, 4]] *= -1; N = ['1. Медная', '2. Зелёная (зел.-золот.)', '3. Фиолетовая (хамел.)', '4. Серый хром']; I = []
for i in range(4): I.append(p.snimok(np.vstack(Q + [v.sob(d, cvet(d, ('med2', 'zz', 'ff', 'hrom')[i]))]), (0, -1500, 420), (0, 0, 212), 3.15 * H, W, H, spp, (), .95, 5.0, (.80, .79, .76), (.74, .73, .70)).convert('RGB'))
O = Image.new('RGB', (4 * W + 30, H + 64 + 330), 'white'); D = ImageDraw.Draw(O); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 32)
for i, q in enumerate(I): x = i * (W + 10); D.text((x + 14, 12), N[i], font=f, fill='black'); O.paste(q, (x, 60)); O.paste(q.crop((90, 640, 470, 860)).resize((W, 324), 3), (x, H + 68))
O.save(A[1], quality=93); print(O.size)
for f in ('Lampa_1_5_Dombra_korpus_255_rezba_4slota_PLA', 'Lampy_abazhur_230_rezba_slot2_PLA'): os.path.exists(f + '.gcode.npy') and os.remove(f + '.gcode.npy')
