package app.c5print;

import java.util.ArrayList;
import java.util.List;

/**
 * Кинетический топпер «печать в сборе» (print-in-place): вертушка на оси, без поддержек, без сборки. Без Android.
 *
 * Как устроено (разрез по оси):
 *  - подиум (цвет 1): два яруса с фаской 45° между ними, стоит на столе; в центре — сквозное отверстие с «ромбовой» канавкой;
 *  - ось (цвет 2): тоже стоит на столе (z = 0) внутри отверстия подиума; на ней «ромб»-воротник 45°/45° — он сидит в канавке
 *    подиума с зазором clearance со всех сторон: ось крутится, но вверх не вынимается (воротник шире горла канавки);
 *  - ротор (цвет 3): над подиумом, снизу — конус 45° (печатается без поддержек), по краю — обод с лопастями; сросся с осью;
 *  - декор (цвет 4): купол-шапочка на верхушке оси.
 * Все нависания ≤ 45°, ни одного моста. Между подиумом и вращающимися частями везде зазор не меньше clearance.
 */
public final class Kinetic {
    private Kinetic() { }

    public static final class Params {
        public double height = 25;        // общая высота, мм (до 25)
        public double baseD = 20;         // диаметр подиума, мм (до 20)
        public double clearance = 0.4;    // зазор: 0.35–0.4 для сопла 0.4; 0.25 для сопла 0.25
        public double nozzle = 0.4;
        public int blades = 6;            // лопастей на роторе (0 — гладкий обод-гироскоп)
        public int seg = 96;              // гладкость окружностей
    }

    public static final class Result {
        public final List<MeshIO.Mesh> parts = new ArrayList<>();   // подиум, ось, ротор, декор
        public String note = "";
        public double podiumTop, rotorBottom, collarOverlap, minWall;
    }

    public static Result spinner(Params p) {
        Result r = new Result();
        double cl = Math.max(0.15, p.clearance);
        double H = Math.max(14, Math.min(25, p.height)), R = Math.max(12, Math.min(20, p.baseD)) / 2;
        double wall = Math.max(1.2, 3 * p.nozzle);
        double rs = Math.max(1.8, Math.min(2.4, R * 0.2));         // радиус оси
        double ch = Math.max(1.0, Math.min(1.4, wall));             // вынос воротника (на столько он шире оси)
        double a = 0.8;                                             // воротник начинается над столом
        double collarTop = a + 2 * ch;
        double hp = collarTop + cl * 1.5 + wall;                    // верх подиума: над канавкой — стенка ≥ wall
        double t1 = Math.max(1.6, hp * 0.45);                       // нижний ярус
        double rTop = R - Math.min(1.5, R * 0.15);                  // верхний ярус уже на фаску 45°
        // --- подиум: профиль (r, z) снаружи и канавка внутри
        double s2 = Math.sqrt(2);
        double[][] collar = {{rs, 0}, {rs, a}, {rs + ch, a + ch}, {rs, a + 2 * ch}, {rs, hp + 1}};
        double[][] hole = offset(collar, cl);                       // профиль отверстия = воротник + зазор по нормали
        List<double[]> pod = new ArrayList<>();
        pod.add(new double[]{rTop, hp});
        pod.add(new double[]{rTop, t1 + (R - rTop)});
        pod.add(new double[]{R, t1});
        pod.add(new double[]{R, 0});
        for (double[] h : hole) pod.add(new double[]{Math.max(h[0], 0), Math.max(0, Math.min(hp, h[1]))});
        clean(pod, hp);
        r.parts.add(named(revolve(pod, p.seg, true), "подиум"));
        // --- ось с воротником (на столе), до верха ротора
        double zb = hp + cl;                                        // низ ротора у оси
        double rr = R - 0.3;                                        // радиус ротора
        double cone = rr - rs;                                      // конус 45° от оси до обода
        double rim = Math.max(2.4, 2 * wall);                      // обод — массивный: инерция, крутится дольше
        double capH = Math.min(4, Math.max(2.5, H * 0.14));
        double finH = p.blades > 0 ? Math.min(3.5, Math.max(2, H * 0.12)) : 0;
        double rimTop = H - capH - finH * 0.2;                        // верх обода
        if (rimTop < zb + cone + 1.6) rimTop = zb + cone + 1.6;
        double topZ = rimTop + finH;                                  // верх лопастей
        List<double[]> ax = new ArrayList<>();
        ax.add(new double[]{0, rimTop});
        ax.add(new double[]{0, 0});
        for (double[] c : collar) ax.add(new double[]{c[0], Math.min(c[1], rimTop)});
        ax.set(ax.size() - 1, new double[]{rs, rimTop});
        r.parts.add(named(revolve(ax, p.seg, false), "ось"));
        // --- ротор: конус 45° снизу, обод, чаша внутри (легче и красивее), лопасти по ободу
        double coneTop = zb + cone;
        double bowl = Math.max(0.0, rimTop - coneTop - 1.2);         // глубина чаши
        List<double[]> ro = new ArrayList<>();
        ro.add(new double[]{rs - 0.3, rimTop});                       // заходит в ось — срастается
        ro.add(new double[]{rs - 0.3, zb - 0.3});
        ro.add(new double[]{rr, zb - 0.3 + (rr - rs + 0.3)});
        ro.add(new double[]{rr, rimTop});
        if (bowl > 0.8) {                                            // чаша: стенки 45° внутрь — без нависаний
            double ri = rr - rim, zf = rimTop - Math.min(bowl, ri - rs - 1.2);
            ro.add(new double[]{ri, rimTop});
            ro.add(new double[]{ri - (rimTop - zf), zf});
            ro.add(new double[]{rs + 0.6, zf});
            ro.add(new double[]{rs + 0.6, rimTop});
        }
        r.parts.add(named(revolve(ro, p.seg, false), "ротор"));
        // лопасти — косые пластины по ободу (той же детали, что ротор, — их цвет отдельный: декор)
        List<MeshIO.Mesh> decoParts = new ArrayList<>();
        for (int i = 0; i < p.blades; i++) {
            double ang = 2 * Math.PI * i / p.blades;
            decoParts.add(box(ang, rr - rim * 0.5, Math.max(1.2, wall), rim - 0.4, rimTop - 0.2, topZ, 25));   // стоит целиком на ободе
        }
        // купол на оси: конус 45° от оси вверх + полусфера (нависаний нет)
        List<double[]> cap = new ArrayList<>();
        double cr = Math.min(rs + 1.6, rr - rim - 0.8);
        double cz = rimTop - 0.2;
        cap.add(new double[]{0, cz});
        cap.add(new double[]{rs - 0.2, cz});
        cap.add(new double[]{cr, cz + (cr - rs + 0.2)});
        double top = Math.min(H, Math.max(cz + (cr - rs + 0.2) + 1, H));
        int k = 8;
        double z0 = cz + (cr - rs + 0.2), hh = Math.max(0.8, top - z0);
        for (int i = 1; i <= k; i++) {                                // купол: угол к вертикали растёт до 90° у вершины, но там уже опора снизу
            double t = Math.PI / 2 * i / k;
            cap.add(new double[]{cr * Math.cos(t), z0 + hh * Math.sin(t)});
        }
        decoParts.add(revolve(cap, p.seg, false));
        r.parts.add(named(merge(decoParts), "декор"));
        r.podiumTop = hp; r.rotorBottom = zb; r.collarOverlap = ch - cl * s2; r.minWall = Math.min(rTop - (rs + ch + cl * s2), wall);
        r.note = String.format(java.util.Locale.ROOT, "Ø%.0f × %.1f мм · зазор %.2f мм · воротник держит ось с запасом %.1f мм · стенка подиума ≥ %.1f мм",
                2 * R, Math.max(topZ, top), cl, r.collarOverlap, r.minWall);
        return r;
    }

    static MeshIO.Mesh named(MeshIO.Mesh m, String n) { m.name = n; return m; }

    /** Отступ ломаной профиля наружу (к +r) на d по нормали; углы — пересечением соседних линий. */
    static double[][] offset(double[][] pl, double d) {
        int n = pl.length;
        double[][] out = new double[n][];
        double[][] nx = new double[n - 1][];
        for (int i = 0; i + 1 < n; i++) {
            double dx = pl[i + 1][0] - pl[i][0], dz = pl[i + 1][1] - pl[i][1], l = Math.hypot(dx, dz);
            nx[i] = new double[]{dz / l, -dx / l};                    // правая нормаль: для хода вверх — наружу (+r)
        }
        for (int i = 0; i < n; i++) {
            if (i == 0) { out[i] = new double[]{pl[0][0] + nx[0][0] * d, pl[0][1] + nx[0][1] * d}; out[i][1] = pl[0][1]; continue; }
            if (i == n - 1) { out[i] = new double[]{pl[i][0] + nx[i - 1][0] * d, pl[i][1] + nx[i - 1][1] * d}; continue; }
            double[] n1 = nx[i - 1], n2 = nx[i];
            double[] p1 = {pl[i][0] + n1[0] * d, pl[i][1] + n1[1] * d}, p2 = {pl[i][0] + n2[0] * d, pl[i][1] + n2[1] * d};
            double[] d1 = {pl[i][0] - pl[i - 1][0], pl[i][1] - pl[i - 1][1]}, d2 = {pl[i + 1][0] - pl[i][0], pl[i + 1][1] - pl[i][1]};
            double den = d1[0] * d2[1] - d1[1] * d2[0];
            if (Math.abs(den) < 1e-12) { out[i] = p1; continue; }
            double t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / den;
            out[i] = new double[]{p1[0] + d1[0] * t, p1[1] + d1[1] * t};
        }
        return out;
    }

    static void clean(List<double[]> l, double hp) {
        for (int i = l.size() - 1; i > 0; i--) if (Math.abs(l.get(i)[0] - l.get(i - 1)[0]) < 1e-9 && Math.abs(l.get(i)[1] - l.get(i - 1)[1]) < 1e-9) l.remove(i);
    }

    /**
     * Тело вращения вокруг оси z из замкнутого профиля (r, z) — обход против часовой в плоскости (r, z) даёт нормали наружу.
     * Точки на оси (r = 0) сводятся в одну вершину (без вырожденных треугольников).
     */
    static MeshIO.Mesh revolve(List<double[]> prof, int seg, boolean hole) {
        int n = prof.size();
        // ориентация: площадь профиля > 0 — против часовой
        double area = 0;
        for (int i = 0; i < n; i++) { double[] a = prof.get(i), b = prof.get((i + 1) % n); area += a[0] * b[1] - b[0] * a[1]; }
        List<double[]> pr = new ArrayList<>(prof);
        if (area < 0) java.util.Collections.reverse(pr);
        MeshIO.FloatList v = new MeshIO.FloatList();
        MeshIO.IntList t = new MeshIO.IntList();
        int[][] id = new int[n][];
        for (int i = 0; i < n; i++) {
            double[] p = pr.get(i);
            if (p[0] < 1e-9) { id[i] = new int[]{v.size() / 3}; v.add(0); v.add(0); v.add((float) p[1]); continue; }
            id[i] = new int[seg];
            for (int s = 0; s < seg; s++) {
                double a = 2 * Math.PI * s / seg;
                id[i][s] = v.size() / 3;
                v.add((float) (p[0] * Math.cos(a))); v.add((float) (p[0] * Math.sin(a))); v.add((float) p[1]);
            }
        }
        for (int i = 0; i < n; i++) {
            int[] A = id[i], B = id[(i + 1) % n];
            if (A.length == 1 && B.length == 1) continue;
            for (int s = 0; s < seg; s++) {
                int s1 = (s + 1) % seg;
                int a0 = A[A.length == 1 ? 0 : s], a1 = A[A.length == 1 ? 0 : s1], b0 = B[B.length == 1 ? 0 : s], b1 = B[B.length == 1 ? 0 : s1];
                // профиль против часовой в (r,z): при вращении по углу нормаль наружу — обход a0, b0, b1 / a0, b1, a1
                if (A.length > 1 && B.length > 1) { t.add(a0); t.add(a1); t.add(b1); t.add(a0); t.add(b1); t.add(b0); }
                else if (A.length == 1) { t.add(a0); t.add(b1); t.add(b0); }
                else { t.add(a0); t.add(a1); t.add(b0); }
            }
        }
        MeshIO.Mesh m = new MeshIO.Mesh();
        m.v = v.toArray(); m.t = t.toArray();
        MeshIO.fixWinding(m);
        return m;
    }

    /** Лопасть: брусок толщиной th, длиной len по радиусу, на угле ang (с наклоном tilt°), от z0 до z1. */
    static MeshIO.Mesh box(double ang, double rc, double th, double len, double z0, double z1, double tilt) {
        double a = ang;
        double ux = Math.cos(a), uy = Math.sin(a), vx = -uy, vy = ux;
        double tr = Math.toRadians(tilt);
        double dx = Math.cos(tr), dy = Math.sin(tr);                     // пластина повёрнута на tilt вокруг вертикали
        double ax = ux * dx + vx * dy, ay = uy * dx + vy * dy, bx = -ux * dy + vx * dx, by = -uy * dy + vy * dx;
        double cx = ux * rc, cy = uy * rc;
        double[][] q = new double[8][];
        int i = 0;
        for (double z : new double[]{z0, z1}) for (double[] s : new double[][]{{-1, -1}, {1, -1}, {1, 1}, {-1, 1}})
            q[i++] = new double[]{cx + ax * s[0] * len / 2 + bx * s[1] * th / 2, cy + ay * s[0] * len / 2 + by * s[1] * th / 2, z};
        MeshIO.Mesh m = new MeshIO.Mesh();
        m.v = new float[24];
        for (int k = 0; k < 8; k++) for (int c = 0; c < 3; c++) m.v[k * 3 + c] = (float) q[k][c];
        m.t = new int[]{0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 0, 1, 5, 0, 5, 4, 1, 2, 6, 1, 6, 5, 2, 3, 7, 2, 7, 6, 3, 0, 4, 3, 4, 7};
        MeshIO.fixWinding(m);
        return m;
    }

    static MeshIO.Mesh merge(List<MeshIO.Mesh> ms) {
        MeshIO.FloatList v = new MeshIO.FloatList();
        MeshIO.IntList t = new MeshIO.IntList();
        for (MeshIO.Mesh m : ms) {
            int base = v.size() / 3;
            for (float x : m.v) v.add(x);
            for (int x : m.t) t.add(x + base);
        }
        MeshIO.Mesh r = new MeshIO.Mesh();
        r.v = v.toArray(); r.t = t.toArray();
        return r;
    }
}
