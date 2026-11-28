package app.c5print;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Разрез детали плоскостью (поперёк оси X или Y) на две целые части: треугольники на линии разреза делятся,
 * срез закрывается «крышкой» (многоугольники с дырками, триангуляция отрезанием ушей). Сетка остаётся замкнутой,
 * цвета треугольников сохраняются, крышка — цветом основы. Без Android.
 */
public final class MeshCut {
    private MeshCut() { }

    /** Результат: части «до» и «после» плоскости; контуры среза (в координатах плоскости u, v = z). */
    public static final class Result {
        public MeshIO.Mesh lo, hi;
        public List<double[]> loops = new ArrayList<>();      // по 2 числа на точку: u (вторая горизонтальная ось), z
        public List<List<double[]>> shells = new ArrayList<>();  // те же контуры по отдельным оболочкам (наложенные куски модели)
    }

    /** axis: 0 — плоскость x = c, 1 — плоскость y = c. */
    public static Result cut(MeshIO.Mesh m, int axis, double c) {
        int[] w = Topo.weld(m.v);
        int nw = w[w.length - 1];
        double[] p = new double[nw * 3];
        for (int i = 0; i < m.v.length / 3; i++) for (int k = 0; k < 3; k++) p[w[i] * 3 + k] = m.v[i * 3 + k];
        int nt = m.tris();
        int ua = uAxis(axis), va = vAxis(axis);                       // оси на плоскости среза
        double[] d = new double[nw];
        for (int i = 0; i < nw; i++) { d[i] = p[i * 3 + axis] - c; if (Math.abs(d[i]) < 1e-7) d[i] = 1e-7; }   // на плоскости — чуть «после»
        MeshIO.FloatList nv = new MeshIO.FloatList();
        for (double x : p) nv.add((float) x);
        // оболочки: куски модели, наложенные друг на друга (купол, вставленный в крышу), закрываются каждая своей крышкой
        int[] nb = Topo.neighbors(m.t, w, nw);
        int[] comp = new int[nt];
        java.util.Arrays.fill(comp, -1);
        int[] stack = new int[nt];
        for (int s0 = 0; s0 < nt; s0++) {
            if (comp[s0] >= 0) continue;
            int sp = 0;
            stack[sp++] = s0; comp[s0] = s0;
            while (sp > 0) { int t = stack[--sp]; for (int e = 0; e < 3; e++) { int u = nb[t * 3 + e]; if (u >= 0 && comp[u] < 0) { comp[u] = s0; stack[sp++] = u; } } }
        }
        Map<Integer, List<int[]>> segByShell = new HashMap<>();
        Map<Integer, Double> shellVol = new HashMap<>();                 // знак объёма: «вывернутая» оболочка — полость
        for (int t = 0; t < nt; t++) {
            int a = w[m.t[t * 3]] * 3, b = w[m.t[t * 3 + 1]] * 3, c2 = w[m.t[t * 3 + 2]] * 3;
            double vv = p[a] * (p[b + 1] * p[c2 + 2] - p[b + 2] * p[c2 + 1]) - p[a + 1] * (p[b] * p[c2 + 2] - p[b + 2] * p[c2]) + p[a + 2] * (p[b] * p[c2 + 1] - p[b + 1] * p[c2]);
            shellVol.merge(comp[t], vv, Double::sum);
        }
        Map<Long, Integer> mid = new HashMap<>();
        MeshIO.IntList loT = new MeshIO.IntList(), hiT = new MeshIO.IntList(), loC = new MeshIO.IntList(), hiC = new MeshIO.IntList();
        List<int[]> segs = new ArrayList<>();
        Map<Integer, Integer> colorCount = new HashMap<>();
        int base = m.tc != null ? 0 : m.color;
        for (int t = 0; t < nt; t++) {
            int[] v = {w[m.t[t * 3]], w[m.t[t * 3 + 1]], w[m.t[t * 3 + 2]]};
            int col = m.tc != null ? m.tc[t] : 0;
            if (v[0] == v[1] || v[1] == v[2] || v[0] == v[2]) continue;
            boolean s0 = d[v[0]] > 0, s1 = d[v[1]] > 0, s2 = d[v[2]] > 0;
            if (s0 == s1 && s1 == s2) { add(s0 ? hiT : loT, s0 ? hiC : loC, v[0], v[1], v[2], col); continue; }
            // одна вершина на своей стороне (lone), две — на другой
            int k = s0 == s1 ? 2 : s0 == s2 ? 1 : 0;
            int a = v[k], b = v[(k + 1) % 3], cc = v[(k + 2) % 3];
            int ab = midpoint(a, b, d, p, nv, mid, nw), ac = midpoint(a, cc, d, p, nv, mid, nw);
            boolean loneHi = d[a] > 0;
            add(loneHi ? hiT : loT, loneHi ? hiC : loC, a, ab, ac, col);
            add(loneHi ? loT : hiT, loneHi ? loC : hiC, ab, b, cc, col);
            add(loneHi ? loT : hiT, loneHi ? loC : hiC, ab, cc, ac, col);
            segs.add(new int[]{ab, ac});
            segByShell.computeIfAbsent(comp[t], k2 -> new ArrayList<>()).add(new int[]{ab, ac});
            colorCount.merge(col, 1, Integer::sum);
        }
        int capColor = base;
        int bestN = -1;
        for (Map.Entry<Integer, Integer> e : colorCount.entrySet()) if (e.getValue() > bestN) { bestN = e.getValue(); capColor = e.getKey(); }
        float[] pts = nv.toArray();
        // контуры среза — по оболочкам; крышка: внешние контуры против часовой (в осях u, z), дырки — по часовой
        Result r = new Result();
        List<int[]> capTris = new ArrayList<>();
        List<List<int[]>> gLoops = new ArrayList<>();                    // по оболочкам: контуры (вершины) и их точки
        List<List<double[]>> gPoly = new ArrayList<>();
        List<int[]> cavLoops = new ArrayList<>();
        List<double[]> cavPoly = new ArrayList<>();
        for (Map.Entry<Integer, List<int[]>> en : segByShell.entrySet()) {
            boolean cavity = shellVol.getOrDefault(en.getKey(), 0.0) < 0;
            List<int[]> loops = chain(en.getValue());
            List<double[]> poly = new ArrayList<>();
            for (int[] lp : loops) {
                double[] q = new double[lp.length * 2];
                for (int i = 0; i < lp.length; i++) { q[i * 2] = pts[lp[i] * 3 + ua]; q[i * 2 + 1] = pts[lp[i] * 3 + va]; }
                poly.add(q);
                r.loops.add(q);
            }
            if (cavity) { cavLoops.addAll(loops); cavPoly.addAll(poly); }
            else if (!loops.isEmpty()) { gLoops.add(loops); gPoly.add(poly); }
        }
        // полости — дырками в той оболочке, внутри которой лежат
        for (int ci = 0; ci < cavLoops.size(); ci++) {
            double[] q = cavPoly.get(ci);
            for (int g = 0; g < gPoly.size(); g++) {
                boolean in = false;
                for (double[] o : gPoly.get(g)) if (inside(o, q[0], q[1])) in = !in;
                if (in) { gLoops.get(g).add(cavLoops.get(ci)); gPoly.get(g).add(q); break; }
            }
        }
        for (int g = 0; g < gLoops.size(); g++) {
            r.shells.add(gPoly.get(g));
            capTris.addAll(triangulate(gLoops.get(g), gPoly.get(g)));
        }
        // нормаль крышки: у части «до» — по +оси, у «после» — по −оси; ориентируем треугольники по факту
        for (int[] tr : capTris) {
            double nrm = normalAlong(pts, tr, axis);
            boolean pos = nrm > 0;
            add(loT, loC, tr[0], pos ? tr[1] : tr[2], pos ? tr[2] : tr[1], capColor);
            add(hiT, hiC, tr[0], pos ? tr[2] : tr[1], pos ? tr[1] : tr[2], capColor);
        }
        r.lo = pack(m, pts, loT, loC);
        r.hi = pack(m, pts, hiT, hiC);
        return r;
    }

    static void add(MeshIO.IntList t, MeshIO.IntList c, int a, int b, int cc, int col) { t.add(a); t.add(b); t.add(cc); c.add(col); }

    static int midpoint(int a, int b, double[] d, double[] p, MeshIO.FloatList nv, Map<Long, Integer> mid, int nw) {
        long key = Math.min(a, b) * (long) (nw + 1) + Math.max(a, b);
        Integer q = mid.get(key);
        if (q != null) return q;
        double f = d[a] / (d[a] - d[b]);
        int id = nv.n / 3;
        for (int k = 0; k < 3; k++) nv.add((float) (p[a * 3 + k] + (p[b * 3 + k] - p[a * 3 + k]) * f));
        mid.put(key, id);
        return id;
    }

    static double normalAlong(float[] p, int[] t, int axis) {
        double ux = p[t[1] * 3] - p[t[0] * 3], uy = p[t[1] * 3 + 1] - p[t[0] * 3 + 1], uz = p[t[1] * 3 + 2] - p[t[0] * 3 + 2];
        double vx = p[t[2] * 3] - p[t[0] * 3], vy = p[t[2] * 3 + 1] - p[t[0] * 3 + 1], vz = p[t[2] * 3 + 2] - p[t[0] * 3 + 2];
        return axis == 0 ? uy * vz - uz * vy : axis == 1 ? uz * vx - ux * vz : ux * vy - uy * vx;
    }

    /** Оси на плоскости среза: x = c → (y, z); y = c → (x, z); z = c → (x, y). */
    public static int uAxis(int axis) { return axis == 0 ? 1 : 0; }

    public static int vAxis(int axis) { return axis == 2 ? 1 : 2; }

    /** Отрезки среза → замкнутые контуры (по общим вершинам). Незамкнутые обрывки отбрасываются. */
    static List<int[]> chain(List<int[]> segs) {
        Map<Integer, List<int[]>> at = new HashMap<>();
        for (int[] s : segs) { at.computeIfAbsent(s[0], k -> new ArrayList<>()).add(s); at.computeIfAbsent(s[1], k -> new ArrayList<>()).add(s); }
        java.util.Set<int[]> used = java.util.Collections.newSetFromMap(new java.util.IdentityHashMap<>());
        List<int[]> out = new ArrayList<>();
        for (int[] s0 : segs) {
            if (used.contains(s0)) continue;
            MeshIO.IntList lp = new MeshIO.IntList();
            used.add(s0);
            lp.add(s0[0]);
            int cur = s0[1], start = s0[0];
            boolean closed = false;
            for (int guard = 0; guard < segs.size() + 2; guard++) {
                if (cur == start) { closed = true; break; }
                lp.add(cur);
                int[] next = null;
                for (int[] s : at.get(cur)) if (!used.contains(s)) { next = s; break; }
                if (next == null) break;
                used.add(next);
                cur = next[0] == cur ? next[1] : next[0];
            }
            if (closed && lp.n >= 3) out.add(lp.toArray());
        }
        return out;
    }

    static double area(double[] q) {
        double a = 0;
        int n = q.length / 2;
        for (int i = 0, j = n - 1; i < n; j = i++) a += (q[j * 2] * q[i * 2 + 1] - q[i * 2] * q[j * 2 + 1]);
        return a / 2;
    }

    static boolean inside(double[] q, double x, double y) {
        boolean in = false;
        int n = q.length / 2;
        for (int i = 0, j = n - 1; i < n; j = i++) {
            double xi = q[i * 2], yi = q[i * 2 + 1], xj = q[j * 2], yj = q[j * 2 + 1];
            if ((yi > y) != (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) in = !in;
        }
        return in;
    }

    /** Точка внутри материала хоть одной оболочки (внутри каждой — чётно-нечётно). */
    public static boolean solidAny(List<List<double[]>> shells, double u, double v) {
        for (List<double[]> sh : shells) if (solid(sh, u, v)) return true;
        return false;
    }

    /** Точка внутри материала среза (чётно-нечётно по всем контурам). */
    public static boolean solid(List<double[]> loops, double u, double v) {
        boolean in = false;
        for (double[] q : loops) if (inside(q, u, v)) in = !in;
        return in;
    }

    /** Расстояние от точки до ближайшего края среза. */
    public static double edgeDist(List<double[]> loops, double u, double v) {
        double best = 1e18;
        for (double[] q : loops) {
            int n = q.length / 2;
            for (int i = 0, j = n - 1; i < n; j = i++) {
                double ax = q[j * 2], ay = q[j * 2 + 1], bx = q[i * 2], by = q[i * 2 + 1];
                double ex = bx - ax, ey = by - ay, l2 = ex * ex + ey * ey;
                double t = l2 > 0 ? Math.max(0, Math.min(1, ((u - ax) * ex + (v - ay) * ey) / l2)) : 0;
                double dx = ax + ex * t - u, dy = ay + ey * t - v;
                best = Math.min(best, dx * dx + dy * dy);
            }
        }
        return Math.sqrt(best);
    }

    /** Треугольники крышки (индексы вершин) для контуров: вложенность по чётности, дырки «мостиками» к внешнему контуру. */
    static List<int[]> triangulate(List<int[]> loops, List<double[]> poly) {
        int n = loops.size();
        int[] depth = new int[n];
        for (int i = 0; i < n; i++) {
            double[] q = poly.get(i);
            double x = q[0], y = q[1];
            for (int j = 0; j < n; j++) if (j != i && inside(poly.get(j), x, y)) depth[i]++;
        }
        List<int[]> tris = new ArrayList<>();
        for (int i = 0; i < n; i++) {
            if (depth[i] % 2 != 0) continue;
            List<Integer> idx = new ArrayList<>();
            List<double[]> xy = new ArrayList<>();
            boolean ccw = area(poly.get(i)) > 0;
            addLoop(loops.get(i), poly.get(i), ccw, idx, xy);
            // дырки этого контура: на уровень глубже и внутри него
            List<Integer> holes = new ArrayList<>();
            for (int j = 0; j < n; j++) if (depth[j] == depth[i] + 1 && inside(poly.get(i), poly.get(j)[0], poly.get(j)[1])) holes.add(j);
            holes.sort((a, b) -> Double.compare(maxX(poly.get(b)), maxX(poly.get(a))));
            for (int h : holes) bridge(idx, xy, loops.get(h), poly.get(h));
            earClip(idx, xy, tris);
        }
        return tris;
    }

    static double maxX(double[] q) { double m = -1e18; for (int i = 0; i < q.length; i += 2) m = Math.max(m, q[i]); return m; }

    static void addLoop(int[] lp, double[] q, boolean asIs, List<Integer> idx, List<double[]> xy) {
        int n = lp.length;
        for (int k = 0; k < n; k++) {
            int i = asIs ? k : n - 1 - k;
            idx.add(lp[i]);
            xy.add(new double[]{q[i * 2], q[i * 2 + 1]});
        }
    }

    /** Дырку (по часовой) соединить с внешним контуром отрезком к ближайшей видимой вершине. */
    static void bridge(List<Integer> idx, List<double[]> xy, int[] lp, double[] q) {
        List<Integer> hi = new ArrayList<>();
        List<double[]> hxy = new ArrayList<>();
        addLoop(lp, q, area(q) < 0, hi, hxy);                         // дырка — по часовой
        int hm = 0;
        for (int i = 1; i < hxy.size(); i++) if (hxy.get(i)[0] > hxy.get(hm)[0]) hm = i;
        double[] M = hxy.get(hm);
        int best = -1;
        double bd = 1e18;
        for (int i = 0; i < xy.size(); i++) {
            double[] P = xy.get(i);
            double dd = (P[0] - M[0]) * (P[0] - M[0]) + (P[1] - M[1]) * (P[1] - M[1]);
            if (dd >= bd) continue;
            if (!crosses(xy, hxy, M, P)) { bd = dd; best = i; }
        }
        if (best < 0) {                                               // не нашли видимую — ближайшая
            for (int i = 0; i < xy.size(); i++) { double[] P = xy.get(i); double dd = (P[0] - M[0]) * (P[0] - M[0]) + (P[1] - M[1]) * (P[1] - M[1]); if (dd < bd) { bd = dd; best = i; } }
        }
        List<Integer> ni = new ArrayList<>(idx.subList(0, best + 1));
        List<double[]> nx = new ArrayList<>(xy.subList(0, best + 1));
        int hn = hi.size();
        for (int k = 0; k <= hn; k++) { int j = (hm + k) % hn; ni.add(hi.get(j)); nx.add(hxy.get(j)); }
        ni.add(idx.get(best)); nx.add(xy.get(best));
        ni.addAll(idx.subList(best + 1, idx.size())); nx.addAll(xy.subList(best + 1, xy.size()));
        idx.clear(); idx.addAll(ni); xy.clear(); xy.addAll(nx);
    }

    static boolean crosses(List<double[]> a, List<double[]> b, double[] M, double[] P) {
        for (List<double[]> L : java.util.Arrays.asList(a, b)) {
            int n = L.size();
            for (int i = 0; i < n; i++) {
                double[] A = L.get(i), B = L.get((i + 1) % n);
                if (A == M || B == M || A == P || B == P) continue;
                if (same(A, M) || same(B, M) || same(A, P) || same(B, P)) continue;
                if (segX(M, P, A, B)) return true;
            }
        }
        return false;
    }

    static boolean same(double[] a, double[] b) { return Math.abs(a[0] - b[0]) < 1e-9 && Math.abs(a[1] - b[1]) < 1e-9; }

    static double cross(double[] o, double[] a, double[] b) { return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); }

    static boolean segX(double[] p1, double[] p2, double[] p3, double[] p4) {
        double d1 = cross(p3, p4, p1), d2 = cross(p3, p4, p2), d3 = cross(p1, p2, p3), d4 = cross(p1, p2, p4);
        return (d1 > 0) != (d2 > 0) && (d3 > 0) != (d4 > 0);
    }

    /** Отрезание ушей (многоугольник против часовой, возможно с мостиками). */
    static void earClip(List<Integer> idx, List<double[]> xy, List<int[]> out) {
        int n = idx.size();
        if (n < 3) return;
        int[] prev = new int[n], next = new int[n];
        for (int i = 0; i < n; i++) { prev[i] = (i + n - 1) % n; next[i] = (i + 1) % n; }
        boolean[] gone = new boolean[n];
        int left = n, cur = 0, stall = 0;
        while (left > 3 && stall < left * 2) {
            int a = prev[cur], b = cur, c = next[cur];
            double[] A = xy.get(a), B = xy.get(b), C = xy.get(c);
            boolean ear = cross(A, B, C) > 1e-12;
            if (ear) {
                for (int k = next[c]; k != a; k = next[k]) {
                    double[] P = xy.get(k);
                    if (same(P, A) || same(P, B) || same(P, C)) continue;
                    if (cross(A, B, P) >= 0 && cross(B, C, P) >= 0 && cross(C, A, P) >= 0) { ear = false; break; }
                }
            }
            if (ear) {
                out.add(new int[]{idx.get(a), idx.get(b), idx.get(c)});
                gone[b] = true; next[a] = c; prev[c] = a; left--; stall = 0; cur = c;
            } else { cur = next[cur]; stall++; }
        }
        if (left == 3) { int a = prev[cur], b = cur, c = next[cur]; double[] A = xy.get(a), B = xy.get(b), C = xy.get(c); if (Math.abs(cross(A, B, C)) > 1e-12) out.add(new int[]{idx.get(a), idx.get(b), idx.get(c)}); }
        else if (left > 3) {                                          // не удалось — веером (лучше, чем дыра)
            int s = cur;
            for (int k = next[s]; next[k] != s; k = next[k]) out.add(new int[]{idx.get(s), idx.get(k), idx.get(next[k])});
        }
    }

    static MeshIO.Mesh pack(MeshIO.Mesh src, float[] pts, MeshIO.IntList t, MeshIO.IntList c) {
        int[] tt = t.toArray(), cc = c.toArray();
        int[] map = new int[pts.length / 3];
        Arrays.fill(map, -1);
        MeshIO.FloatList v = new MeshIO.FloatList();
        int k = 0;
        for (int i = 0; i < tt.length; i++) { int q = tt[i]; if (map[q] < 0) { map[q] = k++; v.add(pts[q * 3]); v.add(pts[q * 3 + 1]); v.add(pts[q * 3 + 2]); } tt[i] = map[q]; }
        MeshIO.Mesh m = new MeshIO.Mesh();
        m.name = src.name; m.group = src.group; m.color = src.color; m.extOf = src.extOf;
        m.v = v.toArray(); m.t = tt;
        boolean any = false;
        for (int x : cc) any |= x != 0;
        m.tc = src.tc != null && any ? cc : null;
        return m;
    }

    /** Длина среза (периметр сечения) — чем меньше, тем «уже» место: туда и резать. */
    public static double perimeter(List<MeshIO.Mesh> parts, int axis, double c) {
        double len = 0;
        for (MeshIO.Mesh m : parts) {
            float[] v = m.v;
            int[] t = m.t;
            for (int i = 0; i < t.length; i += 3) {
                double[] pt = new double[6];
                int k = 0;
                for (int e = 0; e < 3 && k < 6; e++) {
                    int a = t[i + e] * 3, b = t[i + (e + 1) % 3] * 3;
                    double da = v[a + axis] - c, db = v[b + axis] - c;
                    if ((da > 0) == (db > 0) || da == db) continue;
                    double f = da / (da - db);
                    int ua = uAxis(axis), va = vAxis(axis);
                    pt[k++] = v[a + ua] + (v[b + ua] - v[a + ua]) * f;
                    pt[k++] = v[a + va] + (v[b + va] - v[a + va]) * f;
                }
                if (k == 4) len += Math.hypot(pt[2] - pt[0], pt[3] - pt[1]);
            }
        }
        return len;
    }

    /**
     * Встроенный шип-«ромб» (все скосы 45° — печатается без поддержек) на срезе: ось шипа вдоль оси разреза.
     * at — точка среза (u, z); out — длина выступа; s — полудиагональ ромба. Сетка замкнутая, нормали наружу.
     */
    public static MeshIO.Mesh pin(int axis, double c, double u, double z, double from, double to, double s) {
        double[][] r = {{u + s, z}, {u, z + s}, {u - s, z}, {u, z - s}};    // ромб в плоскости (u, z)
        float[] v = new float[8 * 3];
        for (int e = 0; e < 2; e++) for (int i = 0; i < 4; i++) {
            double a = e == 0 ? from : to;
            int o = (e * 4 + i) * 3;
            v[o + axis] = (float) a; v[o + uAxis(axis)] = (float) r[i][0]; v[o + vAxis(axis)] = (float) r[i][1];
        }
        int[] t = {0, 1, 2, 0, 2, 3, 4, 6, 5, 4, 7, 6};
        MeshIO.IntList tl = new MeshIO.IntList();
        for (int x : t) tl.add(x);
        for (int i = 0; i < 4; i++) { int j = (i + 1) % 4; tl.add(i); tl.add(4 + j); tl.add(j); tl.add(i); tl.add(4 + i); tl.add(4 + j); }
        MeshIO.Mesh m = new MeshIO.Mesh();
        m.v = v; m.t = tl.toArray(); m.name = "шип";
        // наружу: если объём отрицательный — развернуть
        MeshIO.fixWinding(m);
        return m;
    }
}
