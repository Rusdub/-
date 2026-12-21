"""Линейка 0–255 мм (для замера размеров). Полоска 15×0,9 мм, деления выпуклые 0,6 мм: 1 мм / 5 мм / 10 мм, цифры — сантиметры.
Лежит по X от центра: «0» на X=0,5, «255» на X=255,5 — проверка, сколько стол даёт. PLA 225°/стол 60, слот 4 (T3)."""
import math, sys
sys.path.insert(0, '/home/user/-/2_svetilniki/lampa_plisse')
import gen as G                                    # O, write
G.T = 2
L0, LEN, WID, M = 0.0, 255.0, 15.0, 0.25          # линейка 0…255 без полей: проверка, сколько стол даёт по X
A = 0.0; ux, uy = math.cos(A), math.sin(A); vx, vy = -uy, ux
X0 = 128 - LEN / 2; Y0 = 128 - WID / 2      # точка «0» на нижнем крае
def P(s, t): return (X0 + ux * s + vx * t, Y0 + uy * s + vy * t)   # s — вдоль, t — поперёк от края с делениями
SEG = {0: "abcfed", 1: "bc", 2: "abged", 3: "abgcd", 4: "fgbc", 5: "afgcd", 6: "afgedc", 7: "abc", 8: "abcdefg", 9: "abcdfg"}
def digit(d, s0, t0, w=2.2, h=3.6):      # 7 сегментов; читаются, если смотреть с края делений
    pt = {'a': ((0, h), (w, h)), 'b': ((w, h), (w, h / 2)), 'c': ((w, h / 2), (w, 0)), 'd': ((w, 0), (0, 0)),
          'e': ((0, 0), (0, h / 2)), 'f': ((0, h / 2), (0, h)), 'g': ((0, h / 2), (w, h / 2))}
    return [[P(s0 + p[0], t0 + p[1]) for p in pt[c]] for c in SEG[d]]
o = G.O(); W = 0.45
z = 0.3
for i in range(3):                                   # основа: 3 слоя, линии вдоль
    o.layer(z); h = 0.3
    if i == 1: o.b.append("M106 S255")
    n = int((WID - W) / W) + 1
    for k in range(n):
        t = W / 2 + k * (WID - W) / (n - 1)
        a, b = P(-M + W / 2, t), P(LEN + M - W / 2, t)
        o.run([a, b] if k % 2 == 0 else [b, a], W, h, 25 if i == 0 else 90)
    z = round(z + 0.3, 3)
for i in range(2):                                   # деления и цифры: 2 слоя
    o.layer(z)
    for mm in range(0, 256):
        ln = 6.0 if mm % 10 == 0 else 4.0 if mm % 5 == 0 else 2.5
        pts = [P(mm, 0.6), P(mm, 0.6 + ln)]
        o.run(pts if mm % 2 == 0 else pts[::-1], W, 0.3, 25)
    for cm in range(0, 26):
        s = cm * 10.0; ds = str(cm); x = s - (len(ds) * 3.0 - 0.8) / 2 if cm else 1.0   # «0» правее риски, чтобы не уйти за край стола
        for ch in ds:
            for seg in digit(int(ch), x, 7.6): o.run(seg, W, 0.3, 20)
            x += 3.0
    z = round(z + 0.3, 3)
o.b.append("G1 E-0.8 F2400"); o.b.append("G0 Z%.3f F1200" % (o.z + 10))
G.write(o, "Lineyka_255mm_X_slot3_PLA.gcode", "Lineyka 255 mm")
import gen3
_h = G.gen3.HEAD; G.gen3.HEAD = _h.replace("S236", "S2XX")   # PETG: write() меняет 236→225, вернём 240
G.write(o, "Lineyka_255mm_X_slot3_PETG.gcode", "Lineyka 255 mm")
