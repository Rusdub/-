"""№4: поясная сумка. Щель сверху вместо молнии, пояс с ромбами между двумя арканами, по торцам ушки под ремень."""
import math, numpy as np
import uzor as uy, vidrem as vr
NAME = '4 belt bag'; HD = (0, 1, 2, 3); IM = 'slot 1 black TPU 95A (bag), slot 2 blue TPU, slot 3 red TPU 85A'
SH = True; XL, YB, Z1, H, ZM = 80., 34., 66., 112., 92.; PW = 3.; NIZF = (21., 9., 34., 1.8); USH = 74.; BX, BY = 104., 100.; DW, DH = 30., 0.; KARM = 1; N = 112; KN = 40; KZ = 5.; KA = .15; RB = 3.; NZ = 32; ARK = (); DYR = []
KRYLO = ([(None, 36.), (102., 61.), (102., 87.), (None, 95.)], [(93.2, 69.), (96.8, 69.), (96.8, 77.2), (95., 79.), (93.2, 77.2)])      # крыло под ремень, щель в нём
def relief(z, C, r): return r + sum(1.1 * max(0., 1 - abs(z - q) / 2.7) for q in (70.8, 77.)) * np.clip((np.abs(C[:, 1]) - 8) / 6, 0, 1) * (C[:, 1] < 0)      # два валика спереди: крышка и «молния»
RAP = 10; VITR = (11.5, 68., 1)
def fon(z): return 1 if z < 21.3 else 2
def uzor(z, C, n, P, U):
    if 14.4 <= z <= 19.8: return vr.shov(U, P, z, 14.4, 1)
    if 22.8 <= z <= 24.6 or 56.4 <= z <= 64.5: return vr.shov(U, P, z, 60 if z > 58 else 22.8, 2) if not 58.2 < z < 59.7 else np.zeros(len(U), int)
    if not 24.6 <= z <= 56.4: return np.zeros(len(U), int)
    T = P / RAP; s = (U * RAP + .5) % 1 * T - T / 2; y = np.abs(z - 40.5); v = uy.romb(s, y, T / 2 - .6, 14.6); L = np.where(v > 2.7, 1, np.where((v < 0) & ((v > -4.2) | (v < -6.8)), 2, 0)); return np.where(uy.romb(s, y, 3.4, 3.4) > 0, 0, L)
import vidrem as vr
RUCH = [vr.polosa([(-94, 0, 74), (-112, 22, 78), (-104, 78, 88), (-60, 128, 98), (0, 144, 100), (60, 128, 98), (104, 78, 88), (112, 22, 78), (94, 0, 74)], (0., 0, 1), 11., 1, 5.)]
VID = {'g': (-62, 14, 1000, 4700, 0, 30, 66)}
