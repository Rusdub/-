package app.c5print;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * Объём для вычитания — полость горшка. Режим «по форме»: полость повторяет внешнюю форму детали с ровной стенкой
 * (по каждому направлению от оси берётся самая дальняя точка контура слоя минус толщина стенки); стенка полости
 * не нависает круче 45°. Режим «цилиндр»: прямое отверстие заданного диаметра и глубины. Плюс дренажное отверстие в дне.
 * Движку полость отдаётся «режущей» деталью без стенок, заполнения и крышек — то есть пустотой. Без Android.
 */
public final class Cavity {
    public static final int SHAPE = 0, CYLINDER = 1;
    public int mode = SHAPE;
    public double wall = 3, bottom = 4, drain = 0, diam = 60, depth = 80;
    static final int N = 96;                           // направлений по кругу
    static final double DZ = 1.0;                      // шаг по высоте, мм

    public Cavity copy() {
        Cavity c = new Cavity();
        c.mode = mode; c.wall = wall; c.bottom = bottom; c.drain = drain; c.diam = diam; c.depth = depth;
        return c;
    }

    /** Готовая полость. */
    public static final class Shape {
        public double cx, cy, top;                     // ось и верх (выше детали — горловина открыта)
        public double[] z;                             // уровни снизу вверх
        public double[][] r;                           // радиус полости по направлениям на каждом уровне
        public List<MeshIO.Mesh> meshes = new ArrayList<>();   // полость (+ дренаж) для движка

        /** Точка (x, y, z) внутри полости? Для показа: прячем «крышку» детали над полостью. */
        public boolean inside(double x, double y, double zz) {
            if (z == null || z.length == 0 || zz < z[0]) return false;
            double dx = x - cx, dy = y - cy, rr = Math.hypot(dx, dy);
            int j = (int) Math.round((Math.atan2(dy, dx) / (2 * Math.PI) + 1) * N) % N;
            int k = zz >= z[z.length - 1] ? z.length - 1 : (int) Math.floor((zz - z[0]) / DZ);
            k = Math.max(0, Math.min(z.length - 1, k));
            return rr < r[k][j];
        }
    }

    /** meshes — части детали в одних координатах (низ на z = 0 не обязателен). */
    public Shape build(List<MeshIO.Mesh> meshes) {
        double x0 = 1e18, y0 = 1e18, z0 = 1e18, x1 = -1e18, y1 = -1e18, z1 = -1e18;
        for (MeshIO.Mesh m : meshes) {
            float[] b = m.bounds();
            x0 = Math.min(x0, b[0]); y0 = Math.min(y0, b[1]); z0 = Math.min(z0, b[2]);
            x1 = Math.max(x1, b[3]); y1 = Math.max(y1, b[4]); z1 = Math.max(z1, b[5]);
        }
        Shape s = new Shape();
        s.cx = (x0 + x1) / 2; s.cy = (y0 + y1) / 2; s.top = z1 + 1;
        double zb = z0 + Math.max(0.6, bottom);
        List<double[]> rows = new ArrayList<>();
        List<Double> zs = new ArrayList<>();
        if (mode == CYLINDER) {
            double from = Math.max(zb, z1 - depth);
            double[] row = new double[N];
            java.util.Arrays.fill(row, diam / 2);
            zs.add(from); rows.add(row);
            zs.add(z1); rows.add(row.clone());
        } else {
            for (double z = zb; z < z1; z += DZ) {
                double[] R = outline(meshes, z, s.cx, s.cy);
                double[] row = new double[N];
                for (int j = 0; j < N; j++) {                     // самая близкая к оси наружная точка рядом — запас стенки
                    double m = 1e18;
                    for (int q = -3; q <= 3; q++) m = Math.min(m, R[(j + q + N) % N]);
                    row[j] = Math.max(0, m - wall);
                }
                zs.add(z); rows.add(row);
            }
            if (rows.isEmpty()) return s;
            for (int k = rows.size() - 2; k >= 0; k--)                // свод полости не круче 45°
                for (int j = 0; j < N; j++) rows.get(k)[j] = Math.min(rows.get(k)[j], rows.get(k + 1)[j] + DZ);
            int start = rows.size() - 1;                              // полость — сверху вниз, пока есть место
            while (start > 0 && avg(rows.get(start - 1)) > 2) start--;
            if (avg(rows.get(rows.size() - 1)) <= 2) return s;        // горловина слишком узкая
            rows = new ArrayList<>(rows.subList(start, rows.size()));
            zs = new ArrayList<>(zs.subList(start, zs.size()));
        }
        s.z = new double[zs.size()];
        s.r = new double[zs.size()][];
        for (int k = 0; k < s.z.length; k++) { s.z[k] = zs.get(k); s.r[k] = rows.get(k); }
        // меш: кольца + продолжение над деталью (открытая горловина) + крышки
        List<double[]> rr = new ArrayList<>(rows);
        List<Double> zz = new ArrayList<>(zs);
        rr.add(rows.get(rows.size() - 1).clone());
        zz.add(s.top);
        s.meshes.add(loft(rr, zz, s.cx, s.cy));
        if (drain > 0) {
            List<double[]> dr = new ArrayList<>();
            double[] ring = new double[N];
            java.util.Arrays.fill(ring, drain / 2);
            dr.add(ring); dr.add(ring.clone());
            List<Double> dz = new ArrayList<>();
            dz.add(z0 - 1); dz.add(zb + 0.5);
            s.meshes.add(loft(dr, dz, s.cx, s.cy));
        }
        return s;
    }

    static double avg(double[] a) { double s = 0; for (double x : a) s += x; return s / a.length; }

    /** Для каждого направления от оси — самая дальняя точка пересечения сечения на высоте z с контуром детали. */
    static double[] outline(List<MeshIO.Mesh> meshes, double z, double cx, double cy) {
        double[] R = new double[N];
        for (MeshIO.Mesh m : meshes) {
            float[] v = m.v;
            int[] t = m.t;
            for (int i = 0; i < t.length; i += 3) {
                int a = t[i] * 3, b = t[i + 1] * 3, c = t[i + 2] * 3;
                double za = v[a + 2], zb = v[b + 2], zc = v[c + 2];
                if (za < z && zb < z && zc < z || za > z && zb > z && zc > z) continue;
                double[] p = new double[4];
                int n = 0;
                int[][] es = {{a, b}, {b, c}, {c, a}};
                for (int[] e : es) {
                    double p1 = v[e[0] + 2], p2 = v[e[1] + 2];
                    if ((p1 - z) * (p2 - z) > 0 || p1 == p2 || n >= 4) continue;
                    double f = (z - p1) / (p2 - p1);
                    p[n++] = v[e[0]] + (v[e[1]] - v[e[0]]) * f - cx;
                    p[n++] = v[e[0] + 1] + (v[e[1] + 1] - v[e[0] + 1]) * f - cy;
                }
                if (n < 4) continue;
                ray(R, p[0], p[1], p[2], p[3]);
            }
        }
        return R;
    }

    /** Лучи от оси по направлениям, которые пересекает отрезок: запомнить самую дальнюю точку. */
    static void ray(double[] R, double ax, double ay, double bx, double by) {
        double a1 = Math.atan2(ay, ax), a2 = Math.atan2(by, bx);
        double d = a2 - a1;
        while (d > Math.PI) d -= 2 * Math.PI;
        while (d < -Math.PI) d += 2 * Math.PI;
        double from = Math.min(a1, a1 + d), to = Math.max(a1, a1 + d);
        int j0 = (int) Math.ceil(from / (2 * Math.PI) * N), j1 = (int) Math.floor(to / (2 * Math.PI) * N);
        double ex = bx - ax, ey = by - ay;
        for (int j = j0; j <= j1; j++) {
            double th = 2 * Math.PI * j / N, ux = Math.cos(th), uy = Math.sin(th);
            double den = ux * ey - uy * ex;
            if (Math.abs(den) < 1e-12) continue;
            double tt = (ax * ey - ay * ex) / den;                    // расстояние по лучу
            if (tt > 0) { int jj = ((j % N) + N) % N; if (tt > R[jj]) R[jj] = tt; }
        }
    }

    /** Замкнутая «труба» по кольцам (нормали наружу) с дном и крышкой. */
    static MeshIO.Mesh loft(List<double[]> rings, List<Double> zs, double cx, double cy) {
        int K = rings.size();
        float[] v = new float[(K * N + 2) * 3];
        for (int k = 0; k < K; k++)
            for (int j = 0; j < N; j++) {
                double th = 2 * Math.PI * j / N, r = Math.max(0.05, rings.get(k)[j]);
                int o = (k * N + j) * 3;
                v[o] = (float) (cx + r * Math.cos(th)); v[o + 1] = (float) (cy + r * Math.sin(th)); v[o + 2] = (float) (double) zs.get(k);
            }
        int cb = K * N, ct = K * N + 1;
        v[cb * 3] = (float) cx; v[cb * 3 + 1] = (float) cy; v[cb * 3 + 2] = (float) (double) zs.get(0);
        v[ct * 3] = (float) cx; v[ct * 3 + 1] = (float) cy; v[ct * 3 + 2] = (float) (double) zs.get(K - 1);
        int[] t = new int[((K - 1) * N * 2 + 2 * N) * 3];
        int q = 0;
        for (int k = 0; k < K - 1; k++)
            for (int j = 0; j < N; j++) {
                int a = k * N + j, b = k * N + (j + 1) % N, c = (k + 1) * N + (j + 1) % N, d = (k + 1) * N + j;
                t[q++] = a; t[q++] = b; t[q++] = c;
                t[q++] = a; t[q++] = c; t[q++] = d;
            }
        for (int j = 0; j < N; j++) {
            t[q++] = cb; t[q++] = (j + 1) % N; t[q++] = j;
            int top = (K - 1) * N;
            t[q++] = ct; t[q++] = top + j; t[q++] = top + (j + 1) % N;
        }
        MeshIO.Mesh m = new MeshIO.Mesh();
        m.v = v; m.t = t; m.name = "полость";
        return m;
    }

    /**
     * Вкладыш-горшок под готовую полость: снаружи — полость минус зазор, своя стенка и дно, дренаж в дне.
     * Низ вкладыша на z = 0, ось в (0, 0). Сетка замкнутая, нормали наружу. null — места нет.
     */
    public static MeshIO.Mesh insert(Shape s, double gap, double wall, double bottom, double drain) {
        if (s == null || s.z == null || s.z.length == 0) return null;
        List<double[]> outer = new ArrayList<>();
        List<Double> oz = new ArrayList<>();
        double zTop = s.top - 1, z0 = s.z[0] + gap;
        for (int k = 0; k < s.z.length; k++) {
            if (s.z[k] < z0 - 1e-6 && k + 1 < s.z.length && s.z[k + 1] <= z0) continue;
            double[] r = new double[N];
            for (int j = 0; j < N; j++) r[j] = s.r[k][j] - gap;
            outer.add(r); oz.add(Math.max(z0, s.z[k]) - z0);
        }
        double[] last = outer.get(outer.size() - 1).clone();
        if (zTop - z0 > oz.get(oz.size() - 1) + 0.1) { outer.add(last); oz.add(zTop - z0); }
        for (double[] r : outer) if (avg(r) < wall + Math.max(drain / 2, 2) + 0.5) return null;
        double floor = Math.max(0.8, bottom);
        List<double[]> rings = new ArrayList<>();
        List<Double> zs = new ArrayList<>();
        for (int k = 0; k < outer.size(); k++) { rings.add(outer.get(k)); zs.add(oz.get(k)); }
        for (int k = outer.size() - 1; k >= 0; k--) {                // внутренняя стенка — сверху вниз до пола
            if (oz.get(k) < floor && k > 0) continue;
            double[] r = new double[N];
            for (int j = 0; j < N; j++) r[j] = Math.max(0.5, outer.get(k)[j] - wall);
            rings.add(r); zs.add(Math.max(floor, oz.get(k)));
        }
        boolean hole = drain > 0;
        if (hole) {
            double[] d = new double[N];
            Arrays.fill(d, drain / 2);
            rings.add(d); zs.add(floor);
            rings.add(d.clone()); zs.add(0.0);
        }
        return lathe(rings, zs, !hole);
    }

    /** Тело вращения по замкнутому профилю колец (против часовой в плоскости r–z): последнее кольцо соединяется с первым; caps — закрыть пол и низ точками на оси. */
    static MeshIO.Mesh lathe(List<double[]> rings, List<Double> zs, boolean caps) {
        int K = rings.size();
        float[] v = new float[(K * N + 2) * 3];
        for (int k = 0; k < K; k++)
            for (int j = 0; j < N; j++) {
                double th = 2 * Math.PI * j / N, r = Math.max(0.05, rings.get(k)[j]);
                int o = (k * N + j) * 3;
                v[o] = (float) (r * Math.cos(th)); v[o + 1] = (float) (r * Math.sin(th)); v[o + 2] = (float) (double) zs.get(k);
            }
        int cb = K * N, cf = K * N + 1;
        v[cb * 3 + 2] = (float) (double) zs.get(0);
        v[cf * 3 + 2] = (float) (double) zs.get(K - 1);
        MeshIO.IntList t = new MeshIO.IntList();
        int segs = caps ? K - 1 : K;
        for (int k = 0; k < segs; k++) {
            int k2 = (k + 1) % K;
            for (int j = 0; j < N; j++) {
                int a = k * N + j, b = k * N + (j + 1) % N, c = k2 * N + (j + 1) % N, d = k2 * N + j;
                t.add(a); t.add(b); t.add(c);
                t.add(a); t.add(c); t.add(d);
            }
        }
        if (caps) {
            int fl = (K - 1) * N;
            for (int j = 0; j < N; j++) {
                t.add(cb); t.add((j + 1) % N); t.add(j);                    // низ — вниз
                t.add(cf); t.add(fl + j); t.add(fl + (j + 1) % N);           // пол внутри — вверх
            }
        }
        MeshIO.Mesh m = new MeshIO.Mesh();
        m.v = v; m.t = t.toArray(); m.name = "вкладыш";
        return m;
    }
}
