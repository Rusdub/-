"""Вид по G-code: python3 vid.py выход.jpg путей W H z_камеры foc zc файл:dz[:поворот][:s] ...   s — салатовый (абажур); s3 — салатовый, а нити головки T2 (слот 3) сливовые, башня не рисуется."""
import os, sys; A = sys.argv; sys.argv = ['x']; T = os.path.dirname(os.path.abspath(__file__)); D0 = os.getcwd(); L_ = T + '/../lampy_10/'; os.chdir(L_); sys.path.insert(0, L_)
import re as R_, math
s = open('podstavki_cveta.py').read(); s = s[:s.index("b = v.seg(")].replace("A = sys.argv;", "")
def rr(s, k, v): s, n = R_.subn(r"ramp\('%s', \[.*?\]\)" % k, "ramp('%s', %s)" % (k, v), s, count=1); assert n == 1; return s
s = rr(s, 'zz', '[(.06, .34, .16), (.03, .30, .22), (.10, .16, .24), (.26, .07, .22)]'); s = rr(s, 'h1', '[(.52, .72, .10), (.40, .66, .10), (.33, .60, .10), (.28, .52, .10)]')
exec(s.replace("spp = int(A[2]) if len(A) > 2 else 22", "spp = 1")); os.chdir(D0)
use = ('zz', 'h1'); [p.MAT.pop(k) for k in list(p.MAT) if k[:2] in ('zz', 'ff', 'h1', 'h2', 'h3') and k[2:].isdigit() and k[:2] not in use]; p.IDX.clear(); p.IDX.update({k: i for i, k in enumerate(p.MAT)})
def nit(fn, dz, a=0.):
    r = R_.compile(r'([XYZE])(-?\d*\.?\d+)'); x = y = z = 0.; o = []; on = False; zs = [0.]; tl = 0
    for l in open(fn):
        if l[0] == 'T': tl = int(l[1])
        if l[0] == ';':
            on |= l.startswith(';LAYER:')
            if l.startswith(';end_gcode'): break
        elif l[:3] in ('G0 ', 'G1 '):
            q = dict(r.findall(l)); nx = float(q.get('X', x)); ny = float(q.get('Y', y)); z = float(q.get('Z', z)); e = float(q.get('E', 0))
            if on and e > 0 and (nx, ny) != (x, y):
                if z != zs[-1]: zs.append(z)
                h = max(.1, zs[-1] - zs[-2]); o.append((x - 128, y - 128, z + dz, nx - 128, ny - 128, min(.4, e * 2.40528 / math.hypot(nx - x, ny - y) / h / 2), tl))
            x, y = nx, ny
    b = np.array(o, np.float32); c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    for i in (0, 3): u, w = b[:, i].copy(), b[:, i + 1].copy(); b[:, i], b[:, i + 1] = u * c - w * s, u * s + w * c
    return b
Q = []
for f in A[8:]:
    q = f.split(':'); sal = q[-1] in ('s', 's3'); dv = q[-1] == 's3'; q = q[:-1] if sal else q; b = nit(q[0], float(q[1]), float(q[2]) if len(q) > 2 else 0.); b = b[~((b[:, 0] > 97) & (b[:, 1] > 97))] if dv else b; Q.append(v.sob(b, np.where(b[:, 6] == 2, cvet(b, 'zz'), cvet(b, 'h1')) if dv else cvet(b, 'h1' if sal else 'zz')))
W, H = int(A[3]), int(A[4]); p.snimok(np.vstack(Q), (0, -1700, float(A[5])), (0, 0, float(A[7])), float(A[6]) * H, W, H, int(A[2]), (), .95, 5.0, (.80, .79, .76), (.74, .73, .70)).convert('RGB').save(os.path.join(D0, A[1]), quality=93)
