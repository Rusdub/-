"""Виды лампы 1:1: python3 vid2.py выход.jpg путей W H кадр... ; кадр = цвет[:общий|крупно|чаша|части|вечер]"""
import os, sys; A = sys.argv; sys.argv = ['x']; T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T); import model2 as M2
L_ = T + '/../lampy_10/'; os.chdir(L_); sys.path.insert(0, L_); s = open('podstavki_cveta.py').read(); s = s[:s.index("b = v.seg(")].replace("A = sys.argv;", ""); exec(s.replace("spp = int(A[2]) if len(A) > 2 else 22", "spp = 1")); os.chdir(T)
spp, W, H = int(A[2]), int(A[3]), int(A[4]); I = []
for k in A[5:]:
    c, _, kd = k.partition(':'); kd = kd or 'общий'; r = kd == 'части'; P, Z0 = M2.lampa(r); D = dict(niz=0, korpus=45, kupol=90) if r else {}; q = M2.otrezki(P, Z0, D); h = 380 + 90 * r
    foc, zc = {'крупно': (7.6, 306), 'чаша': (9.5, 178), 'низ': (9.5, 62)}.get(kd, (min(1620 / h, 1.02 * W / H * 1700 / 262), h / 2)); L = ((0., 0., 345., 24.),) if kd == 'вечер' else ()
    sv = (.16, .8, (.12, .11, .10), (.40, .37, .34)) if L else (.95, 5.0, (.80, .79, .76), (.74, .73, .70)); I.append(p.snimok(v.sob(q, ham(q, c)), (0, -1700, zc + 75), (0, 0, zc), foc * H, W, H, spp, L, *sv, **(dict(gl=45000) if L else {})).convert('RGB'))
O = Image.new('RGB', (sum(i.width + 10 for i in I) - 10, H), 'white'); x = 0
for i in I: O.paste(i, (x, 0)); x += i.width + 10
O.save(A[1], quality=93); print(O.size)
