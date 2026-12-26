"""Замки ёлки, вид по нитям из файлов на печать: python3 vid_zamki.py часть выход.png [путей=14]; часть: vse | kolco | podstavka | shtyr"""
import sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + '/../podstavki', HERE + '/../zvezda', HERE + '/..', HERE]
import podstavki as p, vid, gen_zvezda as g, svet, gen_kolco as K
from vid_zv import stoya
E = HERE + '/../'; HF = svet.HF; N_, V_, K_, P_, Z_ = E + 'Elka_kak_na_video_2_NIZ_slot1_PLA_shelk.gcode', E + 'Elka_VERH_pod_zvezdu_slot1_PLA_shelk.gcode', HERE + '/Kolco_zamok_v_styk_slot1_PLA_shelk.gcode', E + 'podstavki/Podstavka_elki_s_zamkom_slot1_PLA_shelk.gcode', E + 'Zvezda_s_kryuchkom_2_slot3_PETG.gcode'
chast, out = sys.argv[1], sys.argv[2]; spp = int(sys.argv[3]) if len(sys.argv) > 3 else 14
def kolco(dz=0., m='elka'):
    """Кольцо в рабочем положении (в файле оно лежит вверх ногами); dz — на сколько поднято над своим местом."""
    q = vid.niti(K_); q[:, [1, 4]] *= -1; q[:, 2] = K.HU - q[:, 2] + vid.STYK + HF + dz; return svet.dob(q, m)
def T(f, m, dz, **k): return svet.dob(vid.niti(f, dz, **k), m)
if chast == 'vse':
    a, b, c, d = 45., 75., 118., 160.; v = T(V_, 'elka', vid.STYK + HF + c); zt = float(v[:, 2].max()) + .15
    Q = np.vstack([T(P_, 'med', 0.), T(N_, 'elka', HF + a), kolco(b), v, stoya(Z_, g.CX, g.CY, zt - g.YF + d - c, 'med')]); im = p.snimok(Q, (0, -1900, 650), (0, 0, 386), 2440, 560, 1060, spp)
elif chast == 'kolco': Q = np.vstack([T(N_, 'elka', HF, bot=vid.STYK + HF - 26), kolco(17.)]); z = vid.STYK + HF; im = p.snimok(Q, (70, -230, z + 150), (4, -8, z + 3), 1010, 560, 345, spp)
elif chast == 'podstavka': im = p.snimok(T(P_, 'med', 0.), (0, -230, 235), (0, 64, 40), 1180, 560, 345, spp)
else: im = p.snimok(stoya(Z_, g.CX, g.CY, 60 - g.YF, 'med'), (-62, -120, 78), (0, 0, 56), 1130, 560, 345, spp)
im.save(out); print(im.size)
