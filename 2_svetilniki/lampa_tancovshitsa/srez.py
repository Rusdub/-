"""Срезы по слоям из G-code: python3 srez.py файл выход.png слой,слой,… [x0,x1,y0,y1]"""
import sys, re; from PIL import Image, ImageDraw
A = sys.argv; want = [int(q) for q in A[3].split(',')]; B = list(map(float, A[4].split(','))) if len(A) > 4 else [0, 185, 20, 140]; D = {k: [] for k in want}; L = -1; t = 0; x = y = 0.
for l in open(A[1]):
    if l.startswith(';LAYER:'): L += 1
    elif l[0] == 'T' and l[1:2].isdigit(): t = int(l[1])
    elif l[:3] in ('G0 ', 'G1 '):
        v = dict(re.findall(r'([XYE])(-?\d*\.?\d+)', l)); nx, ny = float(v.get('X', x)), float(v.get('Y', y))
        if L in D and float(v.get('E', 0)) > 0: D[L].append((x, y, nx, ny, t))
        x, y = nx, ny
m = 5 if len(want) > 3 else 7; m = min(m, 1900 / (min(3, len(want)) * (B[1] - B[0]))); w, h = int((B[1] - B[0]) * m), int((B[3] - B[2]) * m); n = min(3, len(want)); o = Image.new('RGB', (n * w, -(-len(want) // n) * h), 'white'); d = ImageDraw.Draw(o); C = ['#222', '#d22', '#1a8a4a', '#c9a24a']
for i, k in enumerate(want):
    X, Y = i % n * w, i // n * h
    for a, b, c, e, t in D[k]:
        if B[0] < a < B[1] and B[2] < b < B[3] and B[0] < c < B[1] and B[2] < e < B[3]: d.line([(X + (a - B[0]) * m, Y + (B[3] - b) * m), (X + (c - B[0]) * m, Y + (B[3] - e) * m)], fill=C[t], width=max(1, int(.38 * m)))
    d.text((X + 5, Y + 4), 'sloy %d' % k, fill='blue')
o.save(A[2])
