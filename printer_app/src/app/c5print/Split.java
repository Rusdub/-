package app.c5print;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Разрезать деталь на n частей для печати по отдельности (сбой портит одну часть, а не всё). Разрезы — по самым
 * узким местам рядом с равными долями (не через купола). На каждом стыке — встроенные шипы-ромбы на одной части
 * и гнёзда с зазором в другой: части вставляются друг в друга и разбираются. Без Android.
 */
public final class Split {
    private Split() { }

    public static final double PIN = 3.5, GAP = 0.2, OUT = 6, DEPTH = 6.6;   // полудиагональ ромба, зазор, выступ, глубина гнезда

    public static final class Plan { public int axis; public double[] cuts; public double min, max; public int pins; public String note = ""; }

    /** Детали в осях детали: центр по X/Y, низ на 0, с масштабом и поворотами. */
    static List<MeshIO.Mesh> local(Item it) {
        List<MeshIO.Mesh> out = new ArrayList<>();
        double[] lm = it.localMatrix();
        for (MeshIO.Mesh m : it.parts) out.add(m.transformed(lm));
        return out;
    }

    public static Plan plan(List<MeshIO.Mesh> parts, int n) { return plan(parts, n, false); }

    /**
     * Где резать: across=false — по длинной стороне, true — поперёк высоты (верх / низ). У каждой доли i/n — место
     * с наименьшим сечением в пределах ±12 % длины (шея вазы, промежуток между куполами).
     */
    public static Plan plan(List<MeshIO.Mesh> parts, int n, boolean across) {
        Plan p = new Plan();
        double x0 = 1e18, x1 = -1e18, y0 = 1e18, y1 = -1e18, z0 = 1e18, z1 = -1e18;
        for (MeshIO.Mesh m : parts) { float[] b = m.bounds(); x0 = Math.min(x0, b[0]); x1 = Math.max(x1, b[3]); y0 = Math.min(y0, b[1]); y1 = Math.max(y1, b[4]); z0 = Math.min(z0, b[2]); z1 = Math.max(z1, b[5]); }
        p.axis = across ? 2 : x1 - x0 >= y1 - y0 ? 0 : 1;
        p.min = p.axis == 0 ? x0 : p.axis == 1 ? y0 : z0; p.max = p.axis == 0 ? x1 : p.axis == 1 ? y1 : z1;
        double span = p.max - p.min;
        p.cuts = new double[n - 1];
        for (int i = 1; i < n; i++) {
            double target = p.min + span * i / n, best = target, bl = 1e18;
            for (double c = target - span * 0.12; c <= target + span * 0.12; c += Math.max(0.5, span / 200)) {
                double len = MeshCut.perimeter(parts, p.axis, c) * (1 + Math.abs(c - target) / span);   // уже и ближе к доле
                if (len < bl) { bl = len; best = c; }
            }
            p.cuts[i - 1] = best + 0.013;                                                 // не ровно по вершинам
        }
        return p;
    }

    /** Места шипов на срезе: внутри материала, не ближе 6 мм к краю, пониже (основание крепче), по краям среза. */
    static List<double[]> pinSpots(List<double[]> loops, List<List<double[]>> shells) { return pinSpots(loops, shells, false); }

    /** spread — поперечный срез: шипы по кругу, как можно дальше друг от друга (до трёх). */
    static List<double[]> pinSpots(List<double[]> loops, List<List<double[]>> shells, boolean spread) {
        double u0 = 1e18, u1 = -1e18, z0 = 1e18, z1 = -1e18;
        for (double[] q : loops) for (int i = 0; i < q.length; i += 2) { u0 = Math.min(u0, q[i]); u1 = Math.max(u1, q[i]); z0 = Math.min(z0, q[i + 1]); z1 = Math.max(z1, q[i + 1]); }
        List<double[]> cand = new ArrayList<>();
        double need = PIN + GAP + 2.5;
        double step = Math.max(1.5, Math.max(u1 - u0, z1 - z0) / 160);                    // большой срез — сетка реже
        for (double z = z0; z <= z1; z += step) for (double u = u0; u <= u1; u += step)
            if (MeshCut.solidAny(shells, u, z) && edgeOk(shells, u, z, need)) cand.add(new double[]{u, z});
        List<double[]> out = new ArrayList<>();
        if (cand.isEmpty()) return out;
        if (spread) {                                                                   // дальняя точка от уже выбранных
            out.add(cand.get(0));
            for (int k = 1; k < 3; k++) {
                double[] best = null; double bd = -1;
                for (double[] c : cand) { double dm = 1e18; for (double[] o : out) dm = Math.min(dm, Math.hypot(c[0] - o[0], c[1] - o[1])); if (dm > bd) { bd = dm; best = c; } }
                if (best == null || bd < PIN * 6) break;
                out.add(best);
            }
            return out;
        }
        double zLow = 1e18;
        for (double[] c : cand) zLow = Math.min(zLow, c[1]);
        List<double[]> low = new ArrayList<>();
        for (double[] c : cand) if (c[1] <= zLow + 12) low.add(c);
        double[] a = low.get(0), b = low.get(0);
        for (double[] c : low) { if (c[0] < a[0]) a = c; if (c[0] > b[0]) b = c; }
        out.add(a);
        if (b[0] - a[0] > PIN * 4) out.add(b);
        if (b[0] - a[0] > 120) {                                                        // широкий срез — ещё один посередине
            double mid = (a[0] + b[0]) / 2;
            double[] m = null;
            for (double[] c : low) if (m == null || Math.abs(c[0] - mid) < Math.abs(m[0] - mid)) m = c;
            if (m != null) out.add(m);
        }
        return out;
    }

    static MeshIO.Mesh append(MeshIO.Mesh a, MeshIO.Mesh b, int col) {
        MeshIO.Mesh m = new MeshIO.Mesh();
        m.name = a.name; m.group = a.group; m.color = a.color; m.extOf = a.extOf;
        m.v = java.util.Arrays.copyOf(a.v, a.v.length + b.v.length);
        System.arraycopy(b.v, 0, m.v, a.v.length, b.v.length);
        m.t = java.util.Arrays.copyOf(a.t, a.t.length + b.t.length);
        int base = a.v.length / 3;
        for (int i = 0; i < b.t.length; i++) m.t[a.t.length + i] = b.t[i] + base;
        if (a.tc != null) {
            m.tc = java.util.Arrays.copyOf(a.tc, a.tc.length + b.tris());
            java.util.Arrays.fill(m.tc, a.tc.length, m.tc.length, col != 0 ? col : a.tc.length > 0 ? a.tc[0] : 0xFFFFFFFF);
        }
        return m;
    }

    /** Край — только настоящий: точки на расстоянии need вокруг тоже внутри материала (наложенные куски не мешают). */
    static boolean edgeOk(List<List<double[]>> shells, double u, double z, double need) {
        for (int k = 0; k < 12; k++) {
            double a = Math.PI * 2 * k / 12;
            if (!MeshCut.solidAny(shells, u + Math.cos(a) * need, z + Math.sin(a) * need)) return false;
        }
        return true;
    }

    /** Разрезать: части по порядку вдоль оси; на стыке — шипы на предыдущей части, гнёзда — в следующей. */
    public static List<Item> split(Item it, Plan p, boolean pins) {
        List<MeshIO.Mesh> rest = local(it);
        List<List<MeshIO.Mesh>> slabs = new ArrayList<>();
        List<List<MeshIO.Mesh>> holes = new ArrayList<>();
        List<MeshIO.Mesh> carryHoles = new ArrayList<>();
        p.pins = 0;
        for (double c : p.cuts) {
            List<MeshIO.Mesh> lo = new ArrayList<>(), hi = new ArrayList<>();
            List<double[]> loops = new ArrayList<>();
            List<List<double[]>> shells = new ArrayList<>();
            Map<Integer, Double> colArea = new HashMap<>();
            for (MeshIO.Mesh m : rest) {
                MeshCut.Result r = MeshCut.cut(m, p.axis, c);
                if (r.lo.tris() > 0) lo.add(r.lo);
                if (r.hi.tris() > 0) hi.add(r.hi);
                loops.addAll(r.loops);
                shells.addAll(r.shells);
                int col = m.tc == null ? m.color : 0;
                if (m.tc != null) for (int t = 0; t < m.tc.length; t++) colArea.merge(m.tc[t], 1.0, Double::sum);
                else colArea.merge(col, (double) m.tris(), Double::sum);
            }
            int body = 0;
            double ba = -1;
            for (Map.Entry<Integer, Double> e : colArea.entrySet()) if (e.getValue() > ba) { ba = e.getValue(); body = e.getKey(); }
            List<MeshIO.Mesh> hiHoles = new ArrayList<>();
            if (pins) for (double[] s : pinSpots(loops, shells, p.axis == 2)) {
                MeshIO.Mesh pin = MeshCut.pin(p.axis, c, s[0], s[1], c - 1.0, c + OUT, PIN);
                MeshIO.Mesh host = null;                                       // шип — в саму деталь (одна сетка: срастается при нарезке)
                for (MeshIO.Mesh m : lo) if (host == null || m.tris() > host.tris()) host = m;
                if (host == null) { lo.add(pin); continue; }
                lo.set(lo.indexOf(host), append(host, pin, body));
                hiHoles.add(MeshCut.pin(p.axis, c, s[0], s[1], c - 0.5, c + DEPTH, PIN + GAP));
                p.pins++;
            }
            slabs.add(lo);
            holes.add(carryHoles);
            carryHoles = hiHoles;
            rest = hi;
        }
        slabs.add(rest);
        holes.add(carryHoles);
        List<Item> out = new ArrayList<>();
        for (int i = 0; i < slabs.size(); i++) {
            if (slabs.get(i).isEmpty()) continue;
            Item n = new Item();
            n.name = it.name + " · часть " + (i + 1);
            n.parts.addAll(slabs.get(i));
            n.holes = holes.get(i);
            n.plan = ColorPlan.build(n.parts);
            for (ColorPlan.Group g : n.plan.groups) for (ColorPlan.Group og : it.plan.groups) if (og.rgb != 0 && og.rgb == g.rgb) g.ext = og.ext;
            n.measure();
            out.add(n);
        }
        return out;
    }
}
