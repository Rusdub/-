"""Как светит ёлка вечером, по нитям из файлов: гирлянда, лампочка внизу в подставке, лампочка на ножке, длинная лампа-трубка. Выдержка у всех одна.
python3 svet.py выход.png [масштаб=.5] [путей=40] [варианты=0,1,2,3]"""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/..', HERE + '/../zvezda']
import podstavki as p, vid, gen_zvezda as g
from vid_zv import stoya
from PIL import Image, ImageDraw, ImageFont
HF = 54.; E = HERE + '/../'; D = p.D
def dob(q, m): return np.c_[q, np.full(len(q), p.IDX[m])].astype(np.float32)
def scena():
    f = D + '/scena.npy'; src = [E + 'Elka_VERH_pod_zvezdu_slot1_PLA_shelk.gcode', E + 'Zvezda_s_kryuchkom_2_slot3_PETG.gcode', HERE + '/Podstavka_elki_s_zamkom_slot1_PLA_shelk.gcode']
    if os.path.exists(f) and os.path.getmtime(f) > max(map(os.path.getmtime, src)): return np.load(f)
    V = dob(vid.niti(src[0], vid.STYK + HF), 'elka'); zt = float(V[:, 2].max()) + .15; Q = np.vstack([p.elka(HF), V, dob(vid.niti(src[2]), 'med'), stoya(src[1], g.CX, g.CY, zt - g.YF, 'med')]); np.save(f, Q); return Q
def girlyanda(n=70): return [(x, y, z + HF, r) for x, y, z, r in vid.ogni(n, 425.)]
def trubka(l=300., z0=20., r=15.): n = int(l / 12); return [(0, 0, HF + z0 + (k + .5) * l / n, r) for k in range(n)]      # длинная лампа-трубка T30
SV = 2.2; VAR = [('Гирлянда', girlyanda(), 620. * SV), ('Лампочка внизу, в подставке', [(0, 0, HF + 58, 30.)], 87000. * SV), ('Лампочка на ножке 11 см', [(0, 0, HF + 168, 30.)], 87000. * SV), ('Лампа-трубка 30 см, патрон внизу', trubka(), 87000. * SV / len(trubka()))]      # свет: гирлянда около 250 лм, лампы 5 Вт около 500 лм
def kadr(Q, L, gl, W, H, spp, eye=(0, -1500, 760), look=(0, 0, 296), fo=2.12): return p.snimok(Q, eye, look, fo * H, W, H, spp, L, .05, .30, (.012, .012, .016), (.16, .12, .09), gl)
if __name__ == '__main__':
    out = sys.argv[1]; ms = float(sys.argv[2]) if len(sys.argv) > 2 else .5; spp = int(sys.argv[3]) if len(sys.argv) > 3 else 40; N = [int(q) for q in sys.argv[4].split(',')] if len(sys.argv) > 4 else range(len(VAR)); Q = scena(); W, H = int(520 * ms), int(1000 * ms); I = []
    for i in N:
        t, L, gl = VAR[i]; im = kadr(Q, L, gl, W, H, spp); a = np.asarray(im, float); m = (a / 255) ** 2.2 @ (.2126, .7152, .0722); I.append((t, im)); k = H / 1000.; print(t, '| яркость сверху вниз:', [round(float(m[int(y0 * H):int(y1 * H), int(.2 * W):int(.8 * W)].mean()) * 1000, 1) for y0, y1 in ((.18, .30), (.30, .43), (.43, .56), (.56, .69), (.69, .82))], flush=True)
    F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', max(12, int(26 * ms))); o = Image.new('RGB', (W * len(I) + 8 * (len(I) - 1), H), 'white')
    for j, (t, im) in enumerate(I): d = ImageDraw.Draw(im); d.text((14 * ms, 12 * ms), t, font=F, fill='white'); o.paste(im, (j * (W + 8), 0))
    o.save(out); print(o.size)
