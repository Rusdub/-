"""Входит ли телефон: по собранной из G-code сумке (sborka.py). SUMKA=255 python3 telefon.py a.bin [ширина длина толщина радиус]"""
import sys
from sborka import *
fn = sys.argv[1]; w, l, t, r = map(float, sys.argv[2:6]) if len(sys.argv) > 5 else (75.8, 166.8, 11.6, 9.)
rd = lambda q: np.fromfile(fn + q, np.uint8).reshape(NZ, NY, NX) > 0
body, sp, kr, ba = rd('.body'), rd('.sp'), rd('.kr'), rd('.ba'); mid = int((X0 - KG[0]) / s); iz = lambda z: int(round((z - Z0) / s)); iy = lambda y: (y - KG[1]) / s
# свободная глубина посередине живота, между спинкой и лицом
c = (body | sp)[:, int(iy(XY(0, 20)[1])), mid]; i0 = next(i for i in range(iz(2.), NZ) if not c[i]); i1 = next(i for i in range(i0, NZ) if c[i]); z0, z1 = Z0 + i0 * s, Z0 + i1 * s; print('глубина внутри: z %.1f–%.1f = %.1f мм' % (z0, z1, z1 - z0))
for nm, a in (('телефон у спинки', z0 + .4), ('посередине', (z0 + z1 - t) / 2), ('у лица', z1 - .4 - t)):
    M = 3; sm = lambda g: g[:NY // M * M, :NX // M * M].reshape(NY // M, M, NX // M, M).any((1, 3)); A = sm((body | sp | ba)[iz(a):iz(a + t)].any(0)); K = sm(kr[iz(a):iz(a + t)].any(0)); S = s * M          # клетка 0,6 мм: занятая хоть краем считается занятой
    def rect(yb, ww, ll):
        """Пятно телефона (скруглённые углы), низ на yb."""
        yy, xx = np.ogrid[:NY // M, :NX // M]; dx = np.abs(xx + .5 - (X0 - KG[0]) / S) * S - (ww / 2 - r); dy = np.abs((yy + .5) * S + KG[1] - yb - ll / 2) - (ll / 2 - r); return np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0) <= r
    def free(ww, ll, yb): m = rect(yb, ww, 420.); return not (A & m).any(), not (K & rect(yb, ww, ll)).any()          # без крышки: весь ход сверху вниз; с крышкой: на месте
    yb = next((y for y in np.arange(10, 120, .5) if free(w, l, y)[0]), None)
    if yb is None: print(nm, 'НЕ входит'); continue
    Lm = next((q for q in np.arange(260, 60, -1.) if free(w, q, yb)[1]), 0); wm = next((q for q in np.arange(140, 40, -.5) if any(free(q, l, y) == (True, True) for y in np.arange(yb - 4, yb + 40, 2.))), 0)
    print('%s: %.1f×%.1f×%.1f проходит сверху до y %.1f, с закрытой крышкой %s; запас по длине %.0f мм; самая большая ширина при этой длине %.1f мм' % (nm, w, l, t, yb, 'свободно' if free(w, l, yb)[1] else 'МЕШАЕТ', Lm - l, wm))
