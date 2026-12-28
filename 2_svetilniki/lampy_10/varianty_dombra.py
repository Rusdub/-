"""Шесть расцветок «Домбры» из катушек владельца (28.12.2026): python3 varianty_dombra.py корпус основание абажур папка номер|list выход.jpg
Слоты: 1 лица и струны, 2 фон, 3 контур, 4 яркое; пластик корпуса; абажур PETG."""
import sys; A = sys.argv; sys.argv = ['x']; import vid_sborka as v, numpy as np; p = v.p
V = [('PLA', 'zol dva med zel', 'fiol', 'золотой, розово-синий, медный, тёмно-зелёный', 'фиолетовый'), ('PLA', 'sal zel med dva', 'zel', 'салатовый, тёмно-зелёный, медный, розово-синий', 'зелёный'),
     ('PLA', 'zol ser med dva', 'sir', 'золотой, тёмно-серый, медный, розово-синий', 'сиреневый'), ('PLA', 'sal ser zol med', 'kras', 'салатовый, тёмно-серый, золотой, медный', 'красный'),
     ('PLA', 'zol zel med ser', 'zol', 'золотой, тёмно-зелёный, медный, тёмно-серый', 'золотой'), ('PLA', 'zol dva ser sal', 'zhel', 'золотой, розово-синий, тёмно-серый, салатовый', 'жёлтый')]      # корпус ТОЛЬКО PLA (владелец, 28.12.2026)
if A[5] != 'list':
    n = int(A[5]); mt, cv, ab = V[n][:3]; cv = cv.split(); pr = 'p_' if mt == 'PLA' else 't_'; b = v.seg(A[1], 106., 100., True); ND = v.ND
    f = np.clip((np.sin(np.arctan2(b[:, 1] + b[:, 4], b[:, 0] + b[:, 3]) * 2 + .6) + 1) / 2 * ND, 0, ND - 1).astype(int); m = np.zeros(len(b), int)
    for t, c in enumerate(cv): s = b[:, 6] == t; m[s] = [p.IDX['d%d' % j] for j in f[s]] if c == 'dva' else p.IDX[pr + c]
    b[:, 2] += 24.9; Q = [v.sob(b, m)]; o = v.seg(A[3], 128., 128.); o[:, 2] += 238.2; Q.append(v.sob(o, np.full(len(o), p.IDX['t_' + ab])))
    o = v.seg(A[2], 128., 128.); o[:, 2] = 25.2 - o[:, 2]; o[:, [1, 4]] *= -1; Q.append(v.sob(o, np.full(len(o), p.IDX['t_ser'])))
    p.snimok(np.vstack(Q), (0, -1500, 300), (0, 0, 190), 3.2 * 1140, 780, 1140, 22, (), .95, 5., (.80, .79, .76), (.74, .73, .70)).save('%s/%d.png' % (A[4], n))
else:
    from PIL import Image, ImageDraw, ImageFont
    F = lambda s, b='': ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % b, s); o = Image.new('RGB', (3 * 780, 2 * 1150), 'white'); d = ImageDraw.Draw(o)
    for n, (mt, _, _, t, ab) in enumerate(V): x, y = n % 3 * 780, n // 3 * 1150; o.paste(Image.open('%s/%d.png' % (A[4], n)).convert('RGB').crop((0, 40, 780, 1060)), (x, y)); d.text((x + 390, y + 1050), 'Вариант %d · корпус %s' % (n + 1, mt), font=F(30, '-Bold'), fill=(25, 25, 25), anchor='mm'); d.text((x + 390, y + 1088), t, font=F(23), fill=(50, 50, 50), anchor='mm'); d.text((x + 390, y + 1118), 'абажур PETG ' + ab, font=F(23), fill=(50, 50, 50), anchor='mm')
    o.save(A[6], quality=92)
