"""Слои быстрее 3 с: маленькая вершина не успевает остыть и плывёт (полумесяц лестницы-календаря, 02.01.2027: 2 с на слой). python3 -I bystro.py файл.gcode
Лечить: печатать медленнее и холоднее, обдув сильнее, пауза рядом с деталью (`G4`), сделать вершину толще."""
import sys, re
def bystro(f, lim=3.):
    """высоты слоёв, на которые уходит меньше lim секунд; первые три слоя не считаются; нет отметок времени — пустой список."""
    T = []
    for l in open(f, errors='ignore'):
        if l.startswith(';TIME_ELAPSED:'): T.append([float(l[14:]), 0.])
        elif T and l[:2] == 'G1' and ' E' in l and not T[-1][1] and z: T[-1][1] = z
        if l[:2] in ('G0', 'G1') and ' Z' in l: m = re.search(r'Z(-?[\d.]+)', l); z = float(m[1]) if m else z
        elif l.startswith(';LAYER:0'): z = 0.
        elif l.startswith(';end_gcode'): break
    return [a[1] for a, b in list(zip(T, T[1:]))[3:] if 0 <= b[0] - a[0] < lim and a[1]]
if __name__ == '__main__':
    for f in sys.argv[1:]: q = bystro(f); print('%s: слоёв быстрее 3 с: %d%s' % (f.split('/')[-1], len(q), ', z %.1f–%.1f' % (min(q), max(q)) if q else ''))
