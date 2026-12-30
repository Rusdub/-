"""Посадка резьб по готовым файлам: зазор, доворот до упора, держит ли вверх. python3 -I posadka.py"""
import re, sys, math, os, numpy as np
RX = re.compile(r'([XYZE])(-?\d*\.?\d+)'); NA = 1440; D0 = os.path.dirname(os.path.abspath(__file__)) + '/'
def krai(fn, z0, z1, r0, r1, vnut):
    """край нитей по углам: vnut — отверстие (самое малое r), иначе самое большое."""
    x = y = z = 0.; D = {}; zp = [0., 0.]
    for l in open(fn):
        if l[:3] not in ('G0 ', 'G1 '): continue
        v = dict(RX.findall(l)); nx = float(v.get('X', x)); ny = float(v.get('Y', y)); z = float(v.get('Z', z)); e = float(v.get('E', 0)); d = math.hypot(nx - x, ny - y)
        if z > z1 + 1 and z < z1 + 30: break
        if e > 0 and d > .01 and z < z1 + 1:
            if z != zp[-1]: zp = [zp[-1], z]
            if z0 < z < z1:
                h = max(.1, zp[1] - zp[0]); w = min(.75, e * 2.40528 / d / h); a = D.setdefault(round(z - z0 - h / 2, 3), np.full(NA, 999. if vnut else 0.)); q = np.linspace(0, 1, max(2, int(d / .05))); X, Y = x + (nx - x) * q - 128, y + (ny - y) * q - 128; r = np.hypot(X, Y); m = (r > r0) & (r < r1); i = (np.arctan2(Y, X)[m] / 2 / math.pi * NA).astype(int) % NA
                (np.minimum if vnut else np.maximum).at(a, i, r[m] + (-w / 2 if vnut else w / 2))
        x, y = nx, ny
    k = sorted(D); return np.array(k), np.array([D[q] for q in k])
def para(im, muzh, zm, gn, R):
    zb, B = krai(D0 + muzh, zm, zm + 11.4, R - 7, R + 4.5, False); zs, H = krai(D0 + gn, .01, 11.4, R - 4, R + 4.5, True)
    def zaz(dz, i): G = np.roll(H, i, 1); j = np.abs(zb[:, None] - zs[None] - dz).argmin(0); o = G - B[j]; return o[(np.abs(zb[j] - zs - dz) < .2) & (zs > 1.)]
    I = range(-NA // 6, NA // 6, 4); f = lambda dz: [i for i in I if np.percentile(zaz(dz, i), 1) > -.03]
    ok = f(0.); m = np.median(ok) if ok else None; best = max(np.percentile(zaz(0., i), 1) for i in I)
    print('%-22s сидит до упора: свободный поворот %s град., зазор в лучшем месте %.2f; на полрезьбы (поднят на 6 мм) проходит: %s; тянуть вверх на 1,5 мм без поворота — задевает на %.2f мм' % (im, (min(ok) / 4., max(ok) / 4.) if ok else 'НЕТ', best, bool(f(6.)), max(0, -np.percentile(zaz(1.5, int(m)), 2)) if ok else 0))
if __name__ == '__main__':
    N = dict(Dombyra=(42., 212.6, 20.), Saukele=(30., 215.7, 50.), Torsyk=(32., 194.9 + 0, 34.), Shanyrak=(32., 0, 34.))
    for n in sys.argv[1:] or N:
        z, _, R = N[n]; k = n + '_%s_v2_slot%d_PLA.gcode'; hk = max(float(m) for m in re.findall(r' Z(\d+\.?\d*)', open(D0 + k % ('2_korpus', 2)).read()) if float(m) < 256); hk = [float(l.split(':')[1]) for l in open(D0 + k % ('2_korpus', 2)) if l.startswith(';Z:')][-1] if False else None
        T = re.findall(r'^G[01] [^\n]*Z(\d+\.?\d*)', open(D0 + k % ('2_korpus', 2)).read(), re.M); Zs = sorted({float(t) for t in T}); e = [q for q in Zs if q < 250]; import collections; top = {'Dombyra': 238.91, 'Saukele': 235.8, 'Torsyk': 227.64, 'Shanyrak': 200.33}[n]
        para(n + ' корпус–подставка', k % ('1_podstavka', 2), z, k % ('2_korpus', 2), R); para(n + ' абажур–корпус', k % ('2_korpus', 2), top - 19.5, (k % ('3_abazhur', 4)).replace('v2', 'v3' if n in ('Torsyk', 'Shanyrak') else 'v2'), 18.3)
