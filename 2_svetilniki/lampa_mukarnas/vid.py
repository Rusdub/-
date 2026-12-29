"""Вид рядом с картинкой владельца: python3 vid.py выход.jpg цвет путей вариант..."""
import os, sys; A = sys.argv; sys.argv = ['x']; T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T); import model
L = T + '/../lampy_10/'; os.chdir(L); sys.path.insert(0, L)
s = open('podstavki_cveta.py').read(); s = s[:s.index("b = v.seg(")].replace("A = sys.argv;", ""); sp = A[3]; exec(s.replace("spp = int(A[2]) if len(A) > 2 else 22", "spp = %s" % sp)); os.chdir(T)
H = 1000; W = 640; I = [Image.open(T + '/obrazec.png').convert('RGB')]; I[0] = I[0].resize((I[0].width * H // I[0].height, H)); C = A[2].split(',')
for i, k in enumerate(A[4:]):
    r = k[1:] == 'r'; P = model.lampa(**model.VAR[k[0]], vint=r); h = P['H'] + 110 * r; D = dict(niz=0, korpus=55, kupol=110)
    if r: P.update({n: (P[n][0] + D[n], P[n][1]) for n in D})
    q = model.otrezki(P); c = C[min(i, len(C) - 1)]
    I.append(p.snimok(v.sob(q, ham(q, c)), (0, -1700, h * .62), (0, 0, h / 2), 3.0 * H * min(1.02, 510 / h), W, H, int(sp), (), .95, 5.0, (.80, .79, .76), (.74, .73, .70)).convert('RGB'))
O = Image.new('RGB', (sum(i.width + 10 for i in I), H), 'white'); x = 0
for i in I: O.paste(i, (x, 0)); x += i.width + 10
O.save(A[1], quality=93); print(O.size)
