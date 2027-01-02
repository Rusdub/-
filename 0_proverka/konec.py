"""Не втягивает ли файл всю нить назад: python3 -I konec.py файл.gcode …
Движок приложения перед концовкой сам ставит M82 (счёт нити от начала печати), и «G1 X150 Y150 E-1.2» значило «вернись к −1,2 мм» — втянуть метры нити;
принтер на этом отменял печать (пробы лестницы из чата с календарями, 01.01.2027). Исправлено в приложении 23.1: после «;end_gcode» стоит M83."""
import sys, re
E = re.compile(r' E(-?\d*\.?\d+)')
def konec(fn):
    """Самое длинное втягивание нити, мм, и номер строки."""
    rel = False; e = 0.; hud = (0., 0)
    for n, l in enumerate(open(fn, errors='ignore'), 1):
        c = l[:3]
        if c == 'M83': rel = True
        elif c == 'M82': rel = False
        elif c in ('G1 ', 'G0 ', 'G92') and ' E' in l:
            m = E.search(l.split(';')[0])
            if not m: continue
            v = float(m[1])
            if c == 'G92': e = v; continue
            d = v if rel else v - e; e = e + v if rel else v
            if d < hud[0]: hud = (d, n)
    return -hud[0], hud[1]
if __name__ == '__main__':
    for f in sys.argv[1:]:
        d, n = konec(f); print('%s втягивание %.1f мм, строка %d: %s' % ('СТОП' if d > 30 else 'ок', d, n, f))
