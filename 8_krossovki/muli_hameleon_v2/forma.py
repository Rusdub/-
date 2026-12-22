"""Мюля-хамелеон по картинке. Верх — цилиндрическая (разворачиваемая) поверхность с наклоном ALF к носку: рёбра прямые,
поэтому цветной панцирь печатается плоско и оборачивается вокруг основы. X — поперёк, Y — к носку, Z — вверх, мм."""
import math, numpy as np
import maski2
ALF = math.radians(31); P = 8.0; HR = 7.0                  # наклон верха, шаг и высота рёбер
ZR = 23.0; HW = 51.0; HA = 50.0                            # верх подошвы у носка, полуширина, высота свода над подошвой
YT = 132.0                                                 # кончик носка
Y0 = YT - HA / math.tan(ALF)                               # здесь верх свода на полной высоте
NC = 9                                                     # рёбер цвета в каждую сторону от оси, дальше — чёрные (основа)
AX = np.array([0, math.cos(ALF), -math.sin(ALF)])
# дуга свода: верх пологий, бока круче; ниже подошвы — отвесные стенки
th = np.linspace(0, math.pi / 2, 4000); ex = 2.75
ax_ = HW * np.sin(th) ** (2 / ex); az_ = HA * np.cos(th) ** (2 / ex)
ax_ = np.r_[ax_, HW]; az_ = np.r_[az_, -60.0]
sl = np.r_[0, np.cumsum(np.hypot(np.diff(ax_), np.diff(az_) * math.cos(ALF)))]      # длина в плоскости, перпендикулярной рёбрам = развёртка
def prof(s):
    a = np.abs(s); return np.sign(s) * np.interp(a, sl, ax_), np.interp(a, sl, az_)
def surf(s, y):                                            # точка верха: развёртка s, Y -> XYZ
    x, za = prof(s); return np.stack([x + 0 * y, y + 0 * x, ZR + za - (y - Y0) * math.tan(ALF)], -1)
def normal(s):
    e = 0.05; x1, z1 = prof(s - e); x2, z2 = prof(s + e); dx, dz = x2 - x1, z2 - z1
    n = np.stack([-dz, dx * math.tan(ALF), dx], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)
def ytoe(s): return Y0 + prof(s)[1] / math.tan(ALF)        # где ребро приходит на подошву
def yopen(s):                                              # проём для ноги: сверху дальше к носку, по бокам к пятке
    x, za = prof(s); return np.minimum(Y0 - 4 - 0.62 * (HA - za), ytoe(s) - 12)
VL = np.array([-0.62, 0.66, 0.43]); VL /= np.linalg.norm(VL)   # откуда смотрят слева; справа — зеркально
def art(side, Q3):
    """цвет грани: точка -> картинка, видимая с этой стороны"""
    m = -1.0 if side < 0 else 1.0; v = VL * np.array([-m, 1, 1])
    e = np.cross(v, AX); e /= np.linalg.norm(e); e = e if e[0] > 0 else -e; ap = AX - v * (AX @ v); la = np.linalg.norm(ap); ap = ap / la
    C = surf(np.array(CS * (1 if side < 0 else -1)), np.array(CY)); Q = Q3 - C
    u = Q @ e / FH; w = Q @ ap / FH + 0.5
    A = IR if side < 0 else DM
    i = np.clip(((u - maski2.X0) * maski2.R).astype(int), 0, A.shape[1] - 1); j = np.clip(((w - maski2.Y0) * maski2.R).astype(int), 0, A.shape[0] - 1); return A[j, i]
IR, DM = maski2.iron(), maski2.doom()
CS, CY, FH = 3.5, Y0 + 34.0, 77.0                          # центр лица: чуть к зрителю, по длине; высота лица в мм
def rib(s, y, y0, y1):
    """высота ребра: конёк сходит к подошве остриём, наклон граней не меняется — цвет каждой стороны чистый до конца"""
    k = np.round(s / P); d = np.abs(s - k * P); return np.maximum(0, HR * np.minimum(1, np.minimum((y1 - y) / 15.0, (y - y0) / 5.0)) - HR * d / (P / 2))
if __name__ == '__main__': print('развёртка до подошвы', round(float(np.interp(0, -az_, sl)), 1), 'Y0', round(Y0, 1))
