"""Опускается ли сопло ниже уже напечатанного: python3 -I spusk.py файл.gcode …  Абажур с полосами 30.12.2026: после 137 мм головка ушла чиститься на стол (Z0,3) и каретка смяла деталь."""
import sys, re
RZ = re.compile(r' Z(-?\d*\.?\d+)'); RE = re.compile(r' E(\d*\.?\d+)')
def spusk(fn, dopusk=1.):
    z = verh = 0.; o = []; on = False; low = False; rel = False
    for n, l in enumerate(open(fn, errors='ignore'), 1):
        if l.startswith(';LAYER:'): on = True
        elif l.startswith(';end_gcode'): break
        elif l[:3] in ('G90', 'G91'): rel = l[2] == '1'          # G91: «G1 Z2» — на 2 мм выше, а не на высоту 2 мм (ложный СТОП у файлов приложения, 02.01.2027)
        if not on or l[:3] not in ('G0 ', 'G1 '): continue
        l = l.split(';')[0]
        if ' Z' in l:
            m = RZ.search(l)
            if m:
                z = float(m.group(1)) + z * rel; d = z < verh - dopusk
                if d and not low: o.append((n, z, verh))
                low = d
        if z > verh and ' E' in l and (' X' in l or ' Y' in l) and RE.search(l): verh = z
    return o
if __name__ == '__main__':
    for f in sys.argv[1:]:
        q = spusk(f)
        if q: print('СТОП спуск %d: %s — строка %d, сопло на Z%.1f при детали высотой %.1f мм' % (len(q), f, *max(q, key=lambda t: t[2] - t[1])))
