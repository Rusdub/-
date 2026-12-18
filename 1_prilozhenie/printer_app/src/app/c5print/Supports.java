package app.c5print;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Где нужны поддержки: нависания круче угла собираются в «места» (связные участки), у каждого — размер, высота от
 * стола или модели под ним, примерный объём и граммы, совет «нужна / можно без». Человек оставляет только нужные места —
 * под ними движок ставит опору (support_mesh с опусканием до стола или модели). Без Android.
 */
public final class Supports {
    private Supports() { }

    /** Самый длинный пролёт «по воздуху», мм: PETG держит нить струной примерно до 40 мм (тест мостов), TPU мягкий — ~15 мм. */
    public static double AIR_SPAN = 40;

    /** Можно ли напечатать нависание по воздуху. Берётся сечение модели чуть ниже его кромки (на что опереться) и каждая
     *  клетка 1 мм под нависанием: мост натягивается, если вдоль X или Y с обеих сторон есть опора и пролёт ≤ AIR_SPAN.
     *  Ответ: 0 — не за что зацепиться (остров), 1 — всё перекрывается мостом, 2 — держится одним краем или пролёт длиннее. */
    static int airCheck(List<MeshIO.Mesh> meshes, Region r) {
        double zt = r.z0 - 0.3, cs = 1.0, pad = AIR_SPAN + 2;
        double gx0 = r.x0 - pad, gy0 = r.y0 - pad;
        int nx = (int) Math.ceil((r.x1 - r.x0 + 2 * pad) / cs) + 1, ny = (int) Math.ceil((r.y1 - r.y0 + 2 * pad) / cs) + 1;
        if ((long) nx * ny > 4_000_000) return 2;
        List<double[]> seg = new ArrayList<>();                                    // сечение на высоте zt: отрезки контура
        for (MeshIO.Mesh mm : meshes) {
            float[] v = mm.v; int[] t = mm.t;
            for (int i = 0; i < t.length; i += 3) {
                double[] p = new double[4]; int k = 0;
                for (int e = 0; e < 3; e++) {
                    int a = t[i + e] * 3, b = t[i + (e + 1) % 3] * 3;
                    double za = v[a + 2], zb = v[b + 2];
                    if ((za - zt) * (zb - zt) < 0 && k < 4) { double f = (zt - za) / (zb - za); p[k++] = v[a] + f * (v[b] - v[a]); p[k++] = v[a + 1] + f * (v[b + 1] - v[a + 1]); }
                }
                if (k == 4) seg.add(p);
            }
        }
        boolean[] occ = new boolean[nx * ny];
        double[] xs = new double[seg.size()];
        for (int j = 0; j < ny; j++) {                                            // заливка по строкам: чёт-нечет пересечений
            double y = gy0 + (j + 0.5) * cs; int n = 0;
            for (double[] p : seg) if ((p[1] - y) * (p[3] - y) < 0) xs[n++] = p[0] + (y - p[1]) / (p[3] - p[1]) * (p[2] - p[0]);
            Arrays.sort(xs, 0, n);
            for (int q = 0; q + 1 < n; q += 2) {
                int i0 = (int) Math.max(0, Math.ceil((xs[q] - gx0) / cs - 0.5)), i1 = (int) Math.min(nx - 1, Math.floor((xs[q + 1] - gx0) / cs - 0.5));
                for (int i = i0; i <= i1; i++) occ[j * nx + i] = true;
            }
        }
        boolean[] over = new boolean[nx * ny];                                    // клетки под нависанием
        for (float[] f : r.faces) {
            double x0 = Math.min(f[0], Math.min(f[3], f[6])), x1 = Math.max(f[0], Math.max(f[3], f[6]));
            double y0 = Math.min(f[1], Math.min(f[4], f[7])), y1 = Math.max(f[1], Math.max(f[4], f[7]));
            for (int j = (int) ((y0 - gy0) / cs); j <= (int) ((y1 - gy0) / cs) && j < ny; j++)
                for (int i = (int) ((x0 - gx0) / cs); i <= (int) ((x1 - gx0) / cs) && i < nx; i++) {
                    if (i < 0 || j < 0) continue;
                    double px = gx0 + (i + 0.5) * cs, py = gy0 + (j + 0.5) * cs;
                    if (inTri(px, py, f)) over[j * nx + i] = true;
                }
        }
        boolean any = false; for (boolean b : occ) if (b) { any = true; break; }
        int lim = (int) Math.round(AIR_SPAN / cs), cells = 0, bad = 0;
        boolean touch = false;
        for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
            if (!over[j * nx + i] || occ[j * nx + i]) continue;
            cells++;
            int l = -1, rr = -1, d = -1, u = -1;
            for (int k = 1; k <= lim + 1 && i - k >= 0; k++) if (occ[j * nx + i - k]) { l = k; break; }
            for (int k = 1; k <= lim + 1 && i + k < nx; k++) if (occ[j * nx + i + k]) { rr = k; break; }
            for (int k = 1; k <= lim + 1 && j - k >= 0; k++) if (occ[(j - k) * nx + i]) { d = k; break; }
            for (int k = 1; k <= lim + 1 && j + k < ny; k++) if (occ[(j + k) * nx + i]) { u = k; break; }
            if (l > 0 || rr > 0 || d > 0 || u > 0) touch = true;
            boolean okx = l > 0 && rr > 0 && l + rr - 1 <= lim, oky = d > 0 && u > 0 && d + u - 1 <= lim;
            if (!okx && !oky) bad++;
        }
        if (cells == 0) return 1;
        if (!any || !touch) return 0;
        return bad <= cells / 50 ? 1 : 2;                                         // пара клеток на углах — не в счёт
    }

    static boolean inTri(double x, double y, float[] f) {
        double d1 = (x - f[3]) * (f[1] - f[4]) - (f[0] - f[3]) * (y - f[4]);
        double d2 = (x - f[6]) * (f[4] - f[7]) - (f[3] - f[6]) * (y - f[7]);
        double d3 = (x - f[0]) * (f[7] - f[1]) - (f[6] - f[0]) * (y - f[1]);
        boolean neg = d1 < 0 || d2 < 0 || d3 < 0, pos = d1 > 0 || d2 > 0 || d3 > 0;
        return !(neg && pos);
    }

    public static final class Region {
        public int id;                       // номер для человека, с 1
        public final List<float[]> faces = new ArrayList<>();   // треугольники нависания: 9 чисел, координаты стола
        public double area, volume, grams;   // мм² (проекция), мм³ опоры, граммы
        public double x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = -1e9, cx, cy, cz;
        public double height;                // средняя высота опоры, мм
        public double flat;                  // насколько потолок плоский: 1 — горизонтальный
        public boolean needed;               // совет
        public int level;                    // 2 — критично, 1 — средне, 0 — по желанию
        public boolean keep;                 // выбор человека (сначала = совет)
        public String why = "";
        public boolean air;                  // перекроется по воздуху мостом (зацеплен краями, пролёт ≤ AIR_SPAN)

        public String label() {
            return String.format(java.util.Locale.ROOT, "№%d · %.0f×%.0f мм на высоте %.0f мм · опора ≈%.1f г — %s",
                    id, x1 - x0, y1 - y0, z0, grams, why);
        }
    }

    /** Найти места. meshes — уже на столе (мм, низ на z = 0). angle — допустимое нависание от вертикали, градусы (50). */
    public static List<Region> find(List<MeshIO.Mesh> meshes, double angle) {
        double lim = -Math.sin(Math.toRadians(angle));
        // все треугольники в одном массиве, вершины — общими номерами (по положению), чтобы найти связные участки
        Map<Long, Integer> vid = new HashMap<>();
        List<float[]> over = new ArrayList<>();
        List<int[]> overV = new ArrayList<>();
        Grid up = new Grid(2.0);
        for (MeshIO.Mesh m : meshes) {
            float[] v = m.v;
            int[] t = m.t;
            for (int i = 0; i < t.length; i += 3) {
                int a = t[i] * 3, b = t[i + 1] * 3, c = t[i + 2] * 3;
                double ux = v[b] - v[a], uy = v[b + 1] - v[a + 1], uz = v[b + 2] - v[a + 2];
                double wx = v[c] - v[a], wy = v[c + 1] - v[a + 1], wz = v[c + 2] - v[a + 2];
                double nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx;
                double len = Math.sqrt(nx * nx + ny * ny + nz * nz);
                if (len < 1e-12) continue;
                nz /= len;
                double zc = (v[a + 2] + v[b + 2] + v[c + 2]) / 3;
                if (nz > 0.2) { up.add((v[a] + v[b] + v[c]) / 3, (v[a + 1] + v[b + 1] + v[c + 1]) / 3, zc); continue; }
                if (nz >= lim) continue;
                double zmin = Math.min(v[a + 2], Math.min(v[b + 2], v[c + 2]));
                if (zmin < 0.4) continue;                                   // лежит на столе
                over.add(new float[]{v[a], v[a + 1], v[a + 2], v[b], v[b + 1], v[b + 2], v[c], v[c + 1], v[c + 2], (float) nz, (float) (len / 2 * -nz)});
                overV.add(new int[]{id(vid, v, a), id(vid, v, b), id(vid, v, c)});
            }
        }
        up.seal();
        int n = over.size();
        int[] par = new int[vid.size()];
        for (int i = 0; i < par.length; i++) par[i] = i;
        for (int[] f : overV) { union(par, f[0], f[1]); union(par, f[0], f[2]); }
        Map<Integer, Region> by = new HashMap<>();
        for (int i = 0; i < n; i++) {
            int root = find(par, overV.get(i)[0]);
            Region r = by.get(root);
            if (r == null) { r = new Region(); by.put(root, r); }
            float[] f = over.get(i);
            r.faces.add(f);
            double ax = f[10];                                                // площадь проекции на стол
            double cx = (f[0] + f[3] + f[6]) / 3, cy = (f[1] + f[4] + f[7]) / 3, cz = (f[2] + f[5] + f[8]) / 3;
            double below = up.below(cx, cy, cz - 0.6);
            double h = Math.max(0, cz - below);
            r.area += ax; r.volume += ax * h; r.height += ax * h; r.flat += ax * -f[9];
            r.cx += ax * cx; r.cy += ax * cy; r.cz += ax * cz;
            for (int k = 0; k < 9; k += 3) {
                r.x0 = Math.min(r.x0, f[k]); r.x1 = Math.max(r.x1, f[k]);
                r.y0 = Math.min(r.y0, f[k + 1]); r.y1 = Math.max(r.y1, f[k + 1]);
                r.z0 = Math.min(r.z0, f[k + 2]); r.z1 = Math.max(r.z1, f[k + 2]);
            }
        }
        List<Region> out = new ArrayList<>();
        for (Region r : by.values()) {
            if (r.area < 1.0) continue;                                       // пылинки: печатаются и так
            r.cx /= r.area; r.cy /= r.area; r.cz /= r.area;
            r.height /= r.area; r.flat /= r.area;
            r.grams = r.volume * 0.24 * 1.27 / 1000;                          // зигзаг 12 % + края и низ — по пробной нарезке ≈ 24 % объёма
            double w = Math.min(r.x1 - r.x0, r.y1 - r.y0);
            int ac = r.height >= 1.0 && r.area >= 2 ? airCheck(meshes, r) : 1;
            if (ac == 0) { r.needed = true; r.level = 2; r.keep = true; r.why = "КРИТИЧНО: висит в воздухе, не за что зацепить — опора обязательна"; out.add(r); continue; }
            r.air = ac == 1 && r.flat > 0.85;
            if (ac == 2 && r.flat > 0.85 && r.area >= 6) {
                r.needed = true; r.level = r.area > 25 ? 2 : 1; r.keep = true;
                r.why = (r.level == 2 ? "КРИТИЧНО: " : "") + "держится одним краем или пролёт длиннее " + (int) AIR_SPAN + " мм — по воздуху не натянуть, нужна опора"; out.add(r); continue; }
            if (r.height < 1.0) { r.needed = false; r.why = "низко, напечатается и так"; }
            else if (r.area < 6) { r.needed = false; r.why = "мелочь — можно без"; }
            else if (r.air) { r.needed = false; r.why = String.format(java.util.Locale.ROOT, "напечатаю по воздуху мостом — опора не нужна"); }
            else if (r.flat > 0.93) { r.needed = true; r.why = String.format(java.util.Locale.ROOT, "плоский потолок, пролёт %.0f мм — длиннее %.0f мм мостом не перекрыть, нужна", w, AIR_SPAN); }
            else if (r.area > 40 && r.flat > 0.85) { r.needed = true; r.why = "крутое нависание — лучше с опорой"; }
            else { r.needed = false; r.why = "наклон — скорее всего без"; }
            r.level = !r.needed ? 0 : r.flat > 0.93 && w > 8 && r.area > 25 ? 2 : 1;
            if (r.level == 2) r.why = "КРИТИЧНО: " + r.why;
            r.keep = r.needed;
            out.add(r);
        }
        out.sort((a, b) -> Double.compare(b.volume, a.volume));
        for (int i = 0; i < out.size(); i++) out.get(i).id = i + 1;
        return out;
    }

    /** Опоры выбранных мест: под каждым треугольником — тонкая призма, движок сам опускает её до стола или модели. */
    public static MeshIO.Mesh mesh(List<Region> regions) {
        int cnt = 0;
        for (Region r : regions) if (r.keep) cnt += r.faces.size();
        if (cnt == 0) return null;
        float[] v = new float[cnt * 18];
        int[] t = new int[cnt * 24];
        int vi = 0, ti = 0, base = 0;
        for (Region r : regions) {
            if (!r.keep) continue;
            for (float[] f : r.faces) {
                for (int k = 0; k < 9; k++) v[vi + k] = f[k];
                for (int k = 0; k < 9; k++) v[vi + 9 + k] = k % 3 == 2 ? f[k] - 1.0f : f[k];
                double cx = (f[0] + f[3] + f[6]) / 3, cy = (f[1] + f[4] + f[7]) / 3, cz = (f[2] + f[5] + f[8]) / 3 - 0.5;
                int[][] tri = {{0, 1, 2}, {3, 5, 4}, {0, 3, 1}, {1, 3, 4}, {1, 4, 2}, {2, 4, 5}, {2, 5, 0}, {0, 5, 3}};
                for (int[] q : tri) {
                    int a = q[0], b = q[1], c = q[2];
                    if (!outward(v, vi, a, b, c, cx, cy, cz)) { int s = b; b = c; c = s; }
                    t[ti++] = base + a; t[ti++] = base + b; t[ti++] = base + c;
                }
                vi += 18; base += 6;
            }
        }
        MeshIO.Mesh m = new MeshIO.Mesh();
        m.v = v; m.t = t; m.name = "опоры";
        return m;
    }

    public static double grams(List<Region> regions) {
        double g = 0;
        for (Region r : regions) if (r.keep) g += r.grams;
        return g;
    }

    private static boolean outward(float[] v, int o, int a, int b, int c, double cx, double cy, double cz) {
        int pa = o + a * 3, pb = o + b * 3, pc = o + c * 3;
        double ux = v[pb] - v[pa], uy = v[pb + 1] - v[pa + 1], uz = v[pb + 2] - v[pa + 2];
        double wx = v[pc] - v[pa], wy = v[pc + 1] - v[pa + 1], wz = v[pc + 2] - v[pa + 2];
        double nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx;
        double mx = (v[pa] + v[pb] + v[pc]) / 3 - cx, my = (v[pa + 1] + v[pb + 1] + v[pc + 1]) / 3 - cy, mz = (v[pa + 2] + v[pb + 2] + v[pc + 2]) / 3 - cz;
        return nx * mx + ny * my + nz * mz >= 0;
    }

    private static int id(Map<Long, Integer> vid, float[] v, int a) {
        long x = Math.round(v[a] * 100.0), y = Math.round(v[a + 1] * 100.0), z = Math.round(v[a + 2] * 100.0);
        long key = (x & 0x1FFFFF) << 42 | (y & 0x1FFFFF) << 21 | (z & 0x1FFFFF);
        Integer i = vid.get(key);
        if (i == null) { i = vid.size(); vid.put(key, i); }
        return i;
    }

    private static int find(int[] p, int i) { while (p[i] != i) { p[i] = p[p[i]]; i = p[i]; } return i; }

    private static void union(int[] p, int a, int b) { a = find(p, a); b = find(p, b); if (a != b) p[a] = b; }

    /** Верхние поверхности по клеткам: самая высокая под заданной высотой (0 — стол). */
    static final class Grid {
        final double cell;
        final Map<Long, float[]> cells = new HashMap<>();
        final Map<Long, Integer> fill = new HashMap<>();

        Grid(double cell) { this.cell = cell; }

        long key(double x, double y) { return (long) Math.floor(x / cell) * 100000L + (long) Math.floor(y / cell); }

        void add(double x, double y, double z) {
            long k = key(x, y);
            float[] a = cells.get(k);
            int n = fill.getOrDefault(k, 0);
            if (a == null) { a = new float[4]; cells.put(k, a); }
            else if (n == a.length) { a = Arrays.copyOf(a, n * 2); cells.put(k, a); }
            a[n] = (float) z;
            fill.put(k, n + 1);
        }

        void seal() {
            for (Map.Entry<Long, float[]> e : cells.entrySet()) {
                float[] a = Arrays.copyOf(e.getValue(), fill.get(e.getKey()));
                Arrays.sort(a);
                e.setValue(a);
            }
        }

        double below(double x, double y, double z) {
            float[] a = cells.get(key(x, y));
            if (a == null) return 0;
            int i = Arrays.binarySearch(a, (float) z);
            if (i < 0) i = -i - 1;
            return i > 0 ? Math.max(0, a[i - 1]) : 0;
        }
    }
}
