"""Вид собранной лампы по готовым файлам печати: python3 vid_gcode.py выход.jpg путей W H цвет[+цвет слота 4] z_камеры foc zc [razn]"""
import os, sys; A = sys.argv; sys.argv = ['x']; T = os.path.dirname(os.path.abspath(__file__)); L_ = T + '/../lampy_10/'; os.chdir(L_); sys.path.insert(0, L_)
s = open('podstavki_cveta.py').read(); s = s[:s.index("b = v.seg(")].replace("A = sys.argv;", ""); import re as R_
def rr(s, k, v): s, n = R_.subn(r"ramp\('%s', \[.*?\]\)" % k, "ramp('%s', %s)" % (k, v), s, count=1); assert n == 1; return s
s = rr(s, 'h2', '[(.62, .36, .04), (.70, .20, .03), (.54, .06, .03), (.36, .05, .05)]'); s = rr(s, 'zz', '[(.05, .30, .09), (.22, .13, .13), (.36, .06, .17), (.22, .04, .17)]')      # цвета с фото напечатанного низа 29.12.2026
exec(s.replace("spp = int(A[2]) if len(A) > 2 else 22", "spp = 1")); os.chdir(A[9] if len(A) > 9 else T)
import re, math
use = tuple(A[5].split('+')); [p.MAT.pop(k) for k in list(p.MAT) if k[:2] in ('zz', 'ff', 'h1', 'h2', 'h3') and k[2:].isdigit() and k[:2] not in use]; p.IDX.clear(); p.IDX.update({k: i for i, k in enumerate(p.MAT)})      # программе рисования хватает места не на все цвета сразу
def nit(fn, dz):
    r = re.compile(r'([XYZE])(-?\d*\.?\d+)'); x = y = z = 0.; o = []; on = False; zs = [0.]; t = 0
    for l in open(fn):
        if l[0] == 'T': t = int(l[1])
        if l[0] == ';':
            on |= l.startswith(';LAYER:')
            if l.startswith(';end_gcode'): break
        elif l[:3] in ('G0 ', 'G1 '):
            q = dict(r.findall(l)); nx = float(q.get('X', x)); ny = float(q.get('Y', y)); z = float(q.get('Z', z)); e = float(q.get('E', 0))
            if on and e > 0 and (nx, ny) != (x, y):
                if z != zs[-1]: zs.append(z)
                h = max(.1, zs[-1] - zs[-2]); o.append((x - 128, y - 128, z + dz, nx - 128, ny - 128, e * 2.40528 / math.hypot(nx - x, ny - y) / h / 2, t))
            x, y = nx, ny
    return np.array(o, np.float32)
F = [('Mukarnas_1_niz_slot1_4_PLA.gcode', 0.), ('Mukarnas_2_korpus_slot1_4_PLA.gcode', 75.3), ('Mukarnas_3_abazhur_slot1_4_PLA.gcode', 75.3 + 153.6 + 14.1)]
if len(A) > 10: F = [F[int(A[10])]]; F[0] = (F[0][0], 0.)
C = (A[5] + '+' + A[5]).split('+')[:2]; q = np.vstack([nit(f, d) for f, d in F]); foc, zk, zc = float(A[7]), float(A[6]), float(A[8]); W, H = int(A[3]), int(A[4]); p.snimok(v.sob(q, np.where((q[:, 6] == 3) | (q[:, 6] == 1), cvet(q, C[1]), cvet(q, C[0]))), (0, -1700, zk), (0, 0, zc), foc * H, W, H, int(A[2]), (), .95, 5.0, (.80, .79, .76), (.74, .73, .70)).convert('RGB').save(A[1], quality=93)
