"""Несколько камней на одном столе: python3 gen_vmeste.py 1,3 выход.gcode — ряды сзади вперёд, смены цвета общие. Нити те же, что в gen_kamen.py."""
import sys; A = sys.argv; import gen_kamen as K; from gen_kamen import G, Z, Kam
NOM = [int(q) - 1 for q in A[1].split(',')]; RYAD = {2: (74., 156.), 3: (39., 115., 191.)}[len(NOM)]; FS = []
def plan(k):
    O = {t: [] for t in range(4)}
    for F, y in FS:
        if k >= F.NZ + (Z.NM if F.j else 0): continue
        for t, v in (F.plan(k) if k < F.NZ else F.verh(k - F.NZ)).items(): O[t] += [(a, P + (0., y - 115.), w) for a, P, w in v]
    return O
if __name__ == '__main__':
    FS = [(Kam(j), y) for j, y in zip(NOM, RYAD)]; F = FS[0][0]; G.F = F; G.plan = plan; G.Fig = lambda _: F; G.NZ = max(f.NZ + (Z.NM if f.j else 0) for f, _ in FS); G.TG = 0; G.VV = (40., 60.); G.ZF = 1e3; G.PX, G.PY = 92., 115.
    G.r.IMYA[0] = 'камни ' + A[1]; G.golova.HEAD = G.golova.HEAD.replace('table lamp body', 'star weave stone lamp'); G.main(0, A[2])
