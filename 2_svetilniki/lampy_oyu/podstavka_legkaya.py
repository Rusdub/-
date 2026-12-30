"""Лёгкая подставка Ø124 и крышка дна к ней (резьба RS 52): python3 podstavka_legkaya.py podstavka|kryshka выход.gcode слот
Верх крутой, около 40 град. и больше от стола: свод внутри идёт следом за стенкой, потолка и рёбер под ним нет (была Ø152: внутренности 84 г из 108)."""
import sys; A_ = sys.argv; sys.argv = ['x']
import lampa1 as L1; from yadro import *
class Podstavka(L1.Podstavka):
    H = 46.; RSD = 52.; NN = 14; HMN = .14; HM = .25; VN = .2; NAR = .2; ZP = 2.6; KV = 1.45; R = PCH([0, 8, 14, 16, 21, 28, 35, 40, 46], [62., 62., 61., 59.2, 53.3, 44.7, 36.2, 31.9, 30.8])
    def __init__(s): s.L = PI2 * 61 / s.NN; s.K = L1.volny(s.L, 3.2, 9.6, s.NN)
    def plet(s, z): k = min(1., max(0., (z - 13.) / 3.)); return Detal.plet(s, z) * (1 - .5 * k)      # на склоне зубцы вдвое ниже, иначе нить ложится мимо нижней
def kryshka(fn, slot):
    MG.RD = 52.; src = __import__('inspect').getsource(MG.dno).replace('73.6', '59.6'); exec(src, MG.__dict__); o = E.Out(); o.w = W; z = 0.; E.T0 = 220
    for k, (h, O, G) in enumerate(MG.dno()):
        z += h; o.layer(z); o.blow(0 if k == 0 else 200); v = 20. if k == 0 else 45.; Q = [np.asarray(q) for q in O]; G = [np.asarray(q) for q in G]
        for q in Q + G:
            p = q + C0
            if math.hypot(p[0, 0] - o.x, p[0, 1] - o.y) > .6 or abs(o.z - o.zl) > 1e-6: o.go([tuple(p[0])])
            else: o.ext(*p[0], h / E.H, v, W)
            for x, y in p[1:]: o.ext(x, y, h / E.H, v, W)
    MG.itog(o, fn, 'kryshka dna 119', slot - 1, {slot - 1: o.vol}, [], {})
if __name__ == '__main__':
    if A_[1] == 'podstavka': pechat(Podstavka(), A_[2], int(A_[3]), 'dombyra podstavka legkaya')
    else: kryshka(A_[2], int(A_[3]))
