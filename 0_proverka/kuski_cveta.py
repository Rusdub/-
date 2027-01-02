"""Короткие кусочки второго цвета: python3 -I kuski_cveta.py файл.gcode
Головка опускается, выдавливает меньше 3 мм нити и уходит: остаются комок и волосок (абажур «Домбыра» v4, 30.12.2026). Считает такие куски у каждого цвета, кроме главного."""
import sys, re, math
def kuski_cveta(f, lim=3.):
    """[(головка, кусков, коротких, самая плохая высота, сколько там)]; главный цвет (больше всего нити) не считается."""
    t = None; x = y = z = 0.; cur = 0.; L = {}; idet = False
    for l in open(f, errors='ignore'):
        if l[:1] == 'T' and l[1:2].isdigit():
            if cur: L.setdefault(t, []).append((cur, z)); cur = 0.
            t = l[:2]; continue
        if l[0] == ';':
            if l.startswith(';end_gcode'): break
            if l.startswith(';LAYER:'): idet = True
            continue
        if l[:3] not in ('G0 ', 'G1 '): continue
        q = {a[0]: float(a[1:]) for a in l.split(';')[0].split()[1:] if a[0] in 'XYZE' and len(a) > 1}; nx, ny = q.get('X', x), q.get('Y', y); d = math.hypot(nx - x, ny - y)
        if q.get('E', 0.) > 0 and d > 0:
            if idet: cur += d
        elif d > .7 or q.get('E', 0.) < 0:          # пролёт до 0,7 мм без отвода нити (над другим цветом) нить не обрывает
            if cur: L.setdefault(t, []).append((cur, z)); cur = 0.
        z = q.get('Z', z); x, y = nx, ny
    if cur: L.setdefault(t, []).append((cur, z))
    if len(L) < 2: return []
    gl = max(L, key=lambda k: sum(a for a, _ in L[k])); O = []
    for k in sorted(L, key=str):
        if k == gl: continue
        m = [b for a, b in L[k] if a < lim]; h = {}
        for b in m: h[int(b // 5)] = h.get(int(b // 5), 0) + 1
        w = max(h, key=h.get) if h else 0; O.append((k, len(L[k]), len(m), w * 5, h.get(w, 0)))
    return O
if __name__ == '__main__':
    for f in sys.argv[1:]:
        for k, n, m, z, c in kuski_cveta(f): print('%s %s: кусков %d, короче 3 мм %d (%.0f %%)%s' % (f.split('/')[-1], k, n, m, 100. * m / n, ', больше всего на z %d–%d: %d' % (z, z + 5, c) if m else ''))
