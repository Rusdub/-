"""Абажур «Домбыра» двумя цветами: python3 lampa1_uzor.py выход.gcode слот_стенки слот_узора
Стенка — одна сплошная нить; ромбы — ещё две нити снаружи вторым цветом; кромки и поясок — целые слои вторым цветом.
Смена цвета раз в слой (порядок цветов через слой меняется), прочистка на башне в дальнем углу."""
import sys; ARG_ = sys.argv; sys.argv = ['x']
import lampa1 as L1; from yadro import *; import yadro as Y
rnd = np.random.default_rng(5); TX, TY, TW = 232., 232., 18.
class Ab(L1.Abazhur):
    ZP = 2.4; HM = .25; VN = .27
    def amp(s, z): return L1.Abazhur.amp(s, z) * min(1., (z + 1.) / 15.)                            # складки у низа растут плавнее: было 13 % нити мимо на 6–9 мм
    def pol_(s, z):
        """высота кромок и пояска, мм: у краёв скат 45 град."""
        f = lambda c, h: min(1., max(0., (h + .7 - abs(z - c)) / 2.8)); return 1.6 * max(f(0., 3.6), f(L1.zb(238), 3.), f(s.H, 3.))
    def cel(s, z): return 1.1 * math.tanh(s.pol_(z) / .9) > .12
    def relef(s, P, n, z):
        t = np.arctan2(P[:, 1], P[:, 0]); b = s.romb(t, z); O = np.zeros(len(P)); w = PI2 * float(L1.RA(z)) / L1.NR / 2 * .87
        for c in (.03, .5): O = np.maximum(O, 1.5 * np.sqrt(np.clip(1 - ((b - c) * w / 2.) ** 2, 0, 1)))
        return np.maximum(O, s.pol_(z))
    def dva(s, z, h):
        """(нити стенки, нити узора) в слое."""
        if s.cel(z):                                                     # кромка, поясок: внутренняя нить всегда на стенке, остальные добавляются наружу по мере роста
            p = s.kont(z)[0]; p = ravno(p, .35, s.nach(p)); n = norm(p); r = 1.1 * math.tanh(s.pol_(z) / .9); m = 1 if r < .22 else max(2, int(round(r / .45)) + 1); s.wk = min(W, (r + .45) / m) if m > 1 else W; q = lambda a: np.vstack([a, a[:1]])
            return [q(p + n * ((r * j / (m - 1) if m > 1 else r) - .225)) for j in range(m)], []
        p = s.kont(z)[0]; p = ravno(p, .35, s.nach(p)); n = norm(p); R = s.rel(p, n, z); gl = s.plet(z); d = rasst(p); L = d[-1]; m = max(3, int(round(L / 4.4))); f = d[:-1] / L * m; sm = float(np.clip(2.1 * math.cos(math.pi * z / s.ZP), -1, 1))
        k = np.clip(1 - R / 1., 0, 1); q = R + k * (-gl / 2 + gl / 2 * sm * np.clip(1.35 * np.cos(PI2 * f), -1, 1)); M = R > .45; N = len(p); U = []
        if M.any():
            i0 = int(np.flatnonzero(~M & np.roll(M, 1))[0]); p, n, R, q, M = [np.roll(a, -i0, axis=0) for a in (p, n, R, q, M)]; i = 0
            while i < N:
                j = i
                while j < N and M[j] == M[i]: j += 1
                if M[i]:
                    if j - i < 11: M[i:j] = False                              # короче 3 мм не красить: точки у остриёв давали комки и волоски (печать 30.12.2026)
                    else:
                        a, b = [p[i:j] + n[i:j] * (u - .225) for u in (.42, .84)]; g = np.flatnonzero(R[i:j] > 1.); a = a[1:-1]      # вплотную к стенке; вторая нить только на середине линии: край скруглён
                        U.append(np.vstack([a, b[g[0]:g[-1] + 1][::-1]]) if len(g) > 3 else a)
                i = j
        r = np.where(M, 0., np.minimum(q, .5)); X = p + n * (r - .225)[:, None]                                        # стенка идёт под узором сплошь
        a = np.degrees(np.arctan2(X[:, 1], X[:, 0])); c = np.flatnonzero(~M & (a > 5) & (a < 175)); X = np.roll(X, -int(rnd.choice(c)), axis=0); return [np.vstack([X, X[:1]])], U      # начало каждый раз в новом месте задней стороны
def main(fn, s4, s3):
    a, b = s4 - 1, s3 - 1; s = Ab(); o = E.Out(); o.w = W; s.sloi(); s.polosti(); E.T0 = 220; top = max(z for z in s.Z if s.romb(np.linspace(0, PI2, 900), z).max() > .0) + .6; tek = b; VT = {a: 0., b: 0.}; SM = []; ves = {'стенка': 0., 'узор': 0., 'внутри': 0., 'башня': 0.}; NS_ = [0]
    def put(p, w, v, h):
        P = p + C0
        if math.hypot(P[0, 0] - o.x, P[0, 1] - o.y) > .6 or abs(o.z - o.zl) > 1e-6: o.go([tuple(P[0])], back=1.2)
        else: o.ext(*P[0], h / E.H, v, w)
        for x, y in np.array(LineString(P).simplify(.012, preserve_topology=False).coords)[1:]: o.ext(x, y, h / E.H, v, w)
    def bashnya(z, h, k):
        e = 4.5 * max(0., 1 - z / 40.); v = 20. if k == 0 else 40.
        for j in range(6 if k < 2 else 2):
            t = -e + .47 * j; x0, y0, x1, y1 = TX + t, TY + t, TX + TW - t, TY + TW - t
            if j == 0: o.go([(x0 + 3, y0)], back=1.2) if abs(o.x - x0 - 3) + abs(o.y - y0) > .1 or abs(o.z - o.zl) > 1e-6 else None
            else: o.ext(x0 + 3, y0, h / E.H, v, W)
            for x, y in ((x1, y0), (x1, y1), (x0, y1), (x0, y0), (x0 + 3, y0)): o.ext(x, y, h / E.H, v, W)
    def smena(nov, kuda):
        nonlocal tek
        o.raw('G1 E-1.80 F2100\nG0 Z%.2f F1800\nM104 S185 T%d' % (o.z + 1.2, tek)); SM.append((len(o.b), o.t, nov)); o.raw('T%d\nM109 S%d T%d\nSET_PRESSURE_ADVANCE ADVANCE=%s\nG0 X%.2f Y%.2f F13200\nG0 Z%.2f F1800\nG1 E%.2f F1500' % (nov, E.T0, nov, E.PA, *kuda, o.zl, 1.8 if tek != nov else 0.), 9.); o.f = 0; o.x, o.y = kuda; o.z = o.zl; tek = nov; NS_[0] += 1
    for k, (zv, h) in enumerate(zip(s.Z, s.dh)):
        zv, h = float(zv), float(h); z = zv - h / 2
        if k == 0: MG.prolog(o, a, b); o.b[-1] = o.b[-1].replace('M104 S0 T%d' % a, 'M104 S185 T%d' % a)
        o.layer(zv); o.blow(0 if k == 0 else 100 if k < 3 else 230 if h < .2 else 200); G, U = s.dva(z, h); D = s.vnutri(k, z, h); cel = s.cel(z); wl = s.wk if cel else float(np.clip(s.sd[k] + .26, W, .62)); v = 20. if k == 0 else 48.
        rab = [(b if cel else a, 'стенка')] + ([(b, 'узор')] if U else []); rab.sort(key=lambda q: q[0] != tek); bylo = False
        for t, c in rab:
            v0 = o.vol
            if t != tek:
                if zv <= top: e = 4.5 * max(0., 1 - z / 40.); smena(t, (TX - e + 3, TY - e)); bashnya(z, h, k); bylo = True
                else: smena(t, tuple(G[0][0] + C0))
                ves['башня'] += o.vol - v0; VT[t] += o.vol - v0; v0 = o.vol
            elif zv <= top and not bylo and len({q[0] for q in rab} | {tek}) == 1: bashnya(z, h, k); bylo = True; ves['башня'] += o.vol - v0; VT[t] += o.vol - v0; v0 = o.vol
            if c == 'узор':
                Q = list(U); i = int(rnd.integers(len(Q)))
                while Q: put(Q.pop(i), W, 40., h); i = int(np.argmin([np.hypot(*(q[0] + C0 - (o.x, o.y))) for q in Q])) if Q else 0
            else:
                l = sum(np.hypot(*np.diff(p, axis=0).T).sum() for p in G + D); vv = max(9., min(v, l / 9.)); d = list(D)
                while d:
                    e = np.array([(p[0], p[-1]) for p in d]) + C0; j, r = divmod(int(np.hypot(e[..., 0] - o.x, e[..., 1] - o.y).argmin()), 2); p = d.pop(j); put(p[::-1] if r else p, W, min(vv, 45.), h)
                ves['внутри'] += o.vol - v0; ves['стенка'] -= o.vol - v0
                for p in G: put(p, wl, min(vv, 9. / (wl * h)) if wl > W else vv, h)
            ves[c] += o.vol - v0; VT[t] += o.vol - v0
    pr = []; t = 0.; O = []                                                 # греть следующую головку за 14 с до смены
    F = 3000.; x, y, zz = o.x, o.y, 0.; import re; T_ = [0.]; rx = re.compile(r'([XYZEF])(-?\d*\.?\d+)')
    x = y = zz = 0.
    for l in o.b:
        for u in l.split('\n'):
            if u[:3] in ('G0 ', 'G1 '):
                q = dict(rx.findall(u)); F = float(q.get('F', F)); X, Y_, Z_ = float(q.get('X', x)), float(q.get('Y', y)), float(q.get('Z', zz)); d = math.hypot(X - x, Y_ - y, Z_ - zz) or abs(float(q.get('E', 0))); t += d / F * 60; x, y, zz = X, Y_, Z_
        T_.append(t)
    for i, _, nov in reversed(SM):
        j = int(np.searchsorted(T_, T_[i] - 14.)); pred = max([q[0] for q in SM if q[0] < i], default=0); o.b.insert(max(pred + 1, min(j, i - 1)), 'M104 S%d T%d' % (E.T0, nov))
    MG.itog(o, fn, 'dombyra abazhur 2 cveta', b, VT, [], ves); print('смен', NS_[0], 'башня до', round(top, 1))
if __name__ == '__main__': main(ARG_[1], int(ARG_[2]), int(ARG_[3]))
