"""Крючок под звездой и гирлянда на нём, вид по нитям из файлов: python3 vid_girlyanda.py выход.jpg [путей=20]"""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + '/../podstavki', HERE + '/..', HERE]
import podstavki as p, vid, gen_zvezda as g, svet
from vid_zv import stoya
from PIL import Image, ImageDraw, ImageFont
out = sys.argv[1]; spp = int(sys.argv[2]) if len(sys.argv) > 2 else 20; E = HERE + '/../'; FZ = E + 'Zvezda_s_kryuchkom_slot1_PLA_shelk.gcode'; R = np.random.default_rng(5)
V = svet.dob(vid.niti(E + 'Elka_VERH_pod_zvezdu_slot1_PLA_shelk.gcode', vid.STYK + svet.HF), 'elka'); zt = float(V[:, 2].max()) + .15; S = stoya(FZ, g.CX, g.CY, zt - g.YF, 'med'); ZK = zt - g.KD - g.KX + g.KS      # ZK — где лежит петля
def srez(Q, c):
    Q = Q[(Q[:, 1] > c) | (Q[:, 4] > c)].copy(); a = Q[:, 1] < c; b = Q[:, 4] < c; t = (c - Q[:, 1]) / np.where(a | b, Q[:, 4] - Q[:, 1], 1.); x, y = Q[:, 0] + t * (Q[:, 3] - Q[:, 0]), np.full(len(Q), c, np.float32); Q[a, 0], Q[a, 1] = x[a], y[a]; Q[b, 3], Q[b, 4] = x[b], y[b]; return Q
def otves(X, Z, y, r, m): X, Z = np.asarray(X, float), np.asarray(Z, float); n = len(X) - 1; return np.c_[X[:-1], Z[:-1], np.full(n, -y), X[1:], Z[1:], np.full(n, r), np.full(n, r), np.full(n, p.IDX[m] + 100)].astype(np.float32)
def girlyanda(niz, n=11):
    """Петля из нитки на дуге крючка, под ней пучок проводов с лампочками."""
    zu = ZK - 13; Q = [np.array([[0, 1.75, ZK + .5, 0, -1.95, .5, .5, p.IDX['nitka']]], np.float32), otves([0, 0], [ZK + .5, zu], 1.75, .5, 'nitka'), otves([0, 0], [ZK + .5, zu], -1.95, .5, 'nitka'), p.shary([[0, 0, zu]], 2.6, 'nitka')]; L = []
    for i in range(n):
        f = 2.4 * i; z = np.linspace(zu, niz, 60); rr = np.minimum(1.5 + (zu - z) * .19, 36.) * (.45 + .55 * ((i * 7) % n) / n); X = rr * math.cos(f) + 1.6 * np.sin((zu - z) / 9. + i) * np.clip((zu - z) / 20, 0, 1); y = 9. * math.sin(f) * (.4 + .6 * i / n); Q.append(otves(X, z, y, .7, 'provod')); L += [(np.interp(-q, -z, X), y, q) for q in np.arange(zu - 9 - 3.1 * (i % 5), niz, -27.)]
    return np.vstack(Q + [p.shary(L, 2.6, 'lampa')])
def visit(n=100):
    """Огни гирлянды, свисающей с крючка до низа ёлки."""
    L = []
    for i in range(n): u = (i + .5) / n; z = ZK - 18 - u * (ZK - 18 - svet.HF - 15); r = min(3 + (ZK - 13 - z) * .19, 36.) * math.sqrt(R.random()); a = 6.283 * R.random(); L.append((r * math.cos(a), r * math.sin(a), z, 2.2))
    return L
mak = V[V[:, 2] > zt - 150]; F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 23); Sc = svet.scena(); I = []
def pod(im, t): d = ImageDraw.Draw(im); b = d.textbbox((14, 11), t, font=F); d.rectangle((b[0] - 7, b[1] - 6, b[2] + 7, b[3] + 6), fill='white'); d.text((14, 11), t, font=F, fill='black'); return im
a = pod(svet.kadr(Sc, visit(), 620. * 70 / 100 * svet.SV, 520, 1000, spp * 4), 'Гирлянда висит внутри')
b = pod(p.snimok(np.vstack([S]), (-90, -330, zt - 30), (0, 0, zt + 10), 1130, 520, 495, spp), 'Звезда с крючком')
c = pod(p.snimok(np.vstack([srez(mak, 9.5 if len(sys.argv) > 9 else 0.), S, girlyanda(zt - 145)]), (-50, -205, zt - 5), (0, 0, zt - 37), 1010, 520, 495, spp), 'В разрезе')
o = Image.new('RGB', (1050, 1000), 'white'); o.paste(a, (0, 0)); o.paste(b, (530, 0)); o.paste(c, (530, 505)); o.save(out, quality=93); print(o.size)
