package app.c5print;

import java.util.Arrays;
import java.util.HashMap;
import java.util.Map;

/**
 * Тонкие границы цвета, как в Bambu Studio / PrusaSlicer: треугольники на границе двух цветов делятся на мелкие
 * (только там, где граница), сетка остаётся целой — соседние треугольники достраиваются, чтобы не было щелей.
 * Новые мелкие треугольники берут цвет из исходной текстуры модели (если она есть), иначе — по большинству вокруг:
 * «лесенка» из крупных треугольников превращается в плавную линию. Без Android.
 */
public final class Subdiv {
    private Subdiv() { }

    /**
     * levels — сколько раз делить (каждый раз граница вдвое тоньше), maxTris — не больше стольких треугольников всего,
     * minEdge — не мельче этого, мм (ширина линии печати). useSource — брать цвет из текстуры модели.
     * Возвращает число добавленных треугольников.
     */
    public static int refine(MeshIO.Mesh m, int levels, int maxTris, double minEdge, boolean useSource) {
        if (m.tc == null) return 0;
        int before = m.tris();
        boolean[] fresh = null;                                  // треугольники, появившиеся при делении
        for (int lv = 0; lv < levels; lv++) {
            int nt = m.tris();
            int[] w = Topo.weld(m.v);
            int nw = w[w.length - 1];
            int[] nb = Topo.neighbors(m.t, w, nw);
            boolean[] mark = new boolean[nt];
            int nm = 0;
            double min2 = minEdge * minEdge;
            for (int t = 0; t < nt; t++) {
                boolean border = false;
                for (int e = 0; e < 3; e++) { int u = nb[t * 3 + e]; if (u >= 0 && m.tc[u] != m.tc[t]) { border = true; break; } }
                if (!border || maxEdge2(m, t) < min2 * 4) continue;
                mark[t] = true;
                nm++;
            }
            if (nm == 0 || nt + nm * 4L > maxTris) break;
            // середины рёбер отмеченных треугольников (по сваренным вершинам — одна точка на ребро для обоих соседей)
            Map<Long, Integer> mid = new HashMap<>(nm * 4);
            MeshIO.FloatList nv = new MeshIO.FloatList();
            for (float x : m.v) nv.add(x);
            int next = m.v.length / 3;
            for (int t = 0; t < nt; t++) {
                if (!mark[t]) continue;
                for (int e = 0; e < 3; e++) {
                    int a = m.t[t * 3 + e], b = m.t[t * 3 + (e + 1) % 3];
                    long key = key(w[a], w[b], nw);
                    if (mid.containsKey(key)) continue;
                    mid.put(key, next++);
                    for (int q = 0; q < 3; q++) nv.add((m.v[a * 3 + q] + m.v[b * 3 + q]) / 2);
                }
            }
            MeshIO.IntList ntri = new MeshIO.IntList(), ncol = new MeshIO.IntList(), norig = new MeshIO.IntList(), nfresh = new MeshIO.IntList();
            int[] mids = new int[3];
            for (int t = 0; t < nt; t++) {
                int a = m.t[t * 3], b = m.t[t * 3 + 1], c = m.t[t * 3 + 2];
                int o = m.orig == null ? t : m.orig[t];
                int n = 0;
                boolean touch = mark[t];
                if (!touch) for (int e = 0; e < 3; e++) { int u = nb[t * 3 + e]; if (u >= 0 && mark[u]) { touch = true; break; } }
                if (touch) for (int e = 0; e < 3; e++) {
                    Integer q = mid.get(key(w[m.t[t * 3 + e]], w[m.t[t * 3 + (e + 1) % 3]], nw));
                    mids[e] = q == null ? -1 : q;
                    if (q != null) n++;
                }
                if (n == 0) { add(ntri, ncol, norig, nfresh, a, b, c, m.tc[t], o, fresh != null && fresh[t]); continue; }
                int col = m.tc[t];
                int[] v3 = {a, b, c};
                if (n == 3) {
                    int m0 = mids[0], m1 = mids[1], m2 = mids[2];
                    add(ntri, ncol, norig, nfresh, a, m0, m2, col, o, true);
                    add(ntri, ncol, norig, nfresh, m0, b, m1, col, o, true);
                    add(ntri, ncol, norig, nfresh, m2, m1, c, col, o, true);
                    add(ntri, ncol, norig, nfresh, m0, m1, m2, col, o, true);
                } else if (n == 1) {
                    int e = mids[0] >= 0 ? 0 : mids[1] >= 0 ? 1 : 2;
                    int p0 = v3[e], p1 = v3[(e + 1) % 3], p2 = v3[(e + 2) % 3], mm = mids[e];
                    add(ntri, ncol, norig, nfresh, p0, mm, p2, col, o, true);
                    add(ntri, ncol, norig, nfresh, mm, p1, p2, col, o, true);
                } else {                                                  // два ребра: e — без середины
                    int e = mids[0] < 0 ? 0 : mids[1] < 0 ? 1 : 2;
                    int p0 = v3[e], p1 = v3[(e + 1) % 3], p2 = v3[(e + 2) % 3];
                    int m1 = mids[(e + 1) % 3], m2 = mids[(e + 2) % 3];       // m1 — на ребре p1-p2, m2 — на p2-p0
                    add(ntri, ncol, norig, nfresh, m1, p2, m2, col, o, true);
                    add(ntri, ncol, norig, nfresh, p0, p1, m1, col, o, true);
                    add(ntri, ncol, norig, nfresh, p0, m1, m2, col, o, true);
                }
            }
            m.v = nv.toArray();
            m.t = ntri.toArray();
            m.tc = ncol.toArray();
            m.orig = norig.toArray();
            int[] fr = nfresh.toArray();
            fresh = new boolean[fr.length];
            for (int i = 0; i < fr.length; i++) fresh[i] = fr[i] != 0;
            recolor(m, fresh, useSource);
        }
        return m.tris() - before;
    }

    static long key(int a, int b, int nw) { return Math.min(a, b) * (long) nw + Math.max(a, b); }

    static double maxEdge2(MeshIO.Mesh m, int t) {
        double best = 0;
        for (int e = 0; e < 3; e++) {
            int a = m.t[t * 3 + e] * 3, b = m.t[t * 3 + (e + 1) % 3] * 3;
            double dx = m.v[a] - m.v[b], dy = m.v[a + 1] - m.v[b + 1], dz = m.v[a + 2] - m.v[b + 2];
            best = Math.max(best, dx * dx + dy * dy + dz * dz);
        }
        return best;
    }

    static void add(MeshIO.IntList t, MeshIO.IntList c, MeshIO.IntList o, MeshIO.IntList f, int a, int b, int cc, int col, int orig, boolean fresh) {
        t.add(a); t.add(b); t.add(cc); c.add(col); o.add(orig); f.add(fresh ? 1 : 0);
    }

    /**
     * Цвет новых треугольников: только из цветов, что уже есть рядом (новых цветов не появляется). С текстурой — ближайший
     * к цвету текстуры в этой точке; без неё — по большинству площади вокруг вершин (сглаживает лесенку).
     */
    static void recolor(MeshIO.Mesh m, boolean[] fresh, boolean useSource) {
        int nt = m.tris();
        int[] w = Topo.weld(m.v);
        int nw = w[w.length - 1];
        int[] nb = Topo.neighbors(m.t, w, nw);
        boolean src = useSource && m.sampler != null && m.st != null;
        if (src) {
            int[] nc = m.tc.clone();
            int[] cand = new int[4];
            for (int t = 0; t < nt; t++) {
                if (!fresh[t]) continue;
                int n = 0;
                cand[n++] = m.tc[t];
                for (int e = 0; e < 3; e++) { int u = nb[t * 3 + e]; if (u >= 0) { int c = m.tc[u]; boolean has = false; for (int i = 0; i < n; i++) has |= cand[i] == c; if (!has) cand[n++] = c; } }
                if (n == 1) continue;
                int raw = sampleAt(m, t);
                if (raw == 0) continue;
                int best = cand[0];
                double bd = Double.MAX_VALUE;
                for (int i = 0; i < n; i++) { double d = Colors.dist(raw, cand[i]) - (cand[i] == m.tc[t] ? 1.5 : 0); if (d < bd) { bd = d; best = cand[i]; } }
                nc[t] = best;
            }
            m.tc = nc;
        }
        // сглаживание лесенки: новые треугольники — по большинству площади вокруг своих вершин
        java.util.List<Integer> pal = new java.util.ArrayList<>();
        int[] tl = new int[nt];
        for (int t = 0; t < nt; t++) { int i = pal.indexOf(m.tc[t]); if (i < 0) { pal.add(m.tc[t]); i = pal.size() - 1; } tl[t] = i; }
        int k = pal.size();
        if (k < 2 || k > 16) return;
        double[] area = new double[nt];
        for (int t = 0; t < nt; t++) area[t] = ColorPlan.area(m.v, m.t, t * 3);
        for (int it = 0; it < (src ? 1 : 3); it++) {
            double[] acc = new double[nw * k];
            for (int t = 0; t < nt; t++) for (int q = 0; q < 3; q++) acc[w[m.t[t * 3 + q]] * k + tl[t]] += area[t];
            int[] nl = tl.clone();
            for (int t = 0; t < nt; t++) {
                if (!fresh[t]) continue;
                int best = tl[t];
                double bv = -1;
                for (int c = 0; c < k; c++) {
                    double s = 0;
                    for (int q = 0; q < 3; q++) s += acc[w[m.t[t * 3 + q]] * k + c];
                    if (c == tl[t]) s *= src ? 1.6 : 1.05;                     // с текстурой — доверяем ей больше
                    if (s > bv) { bv = s; best = c; }
                }
                nl[t] = best;
            }
            tl = nl;
        }
        for (int t = 0; t < nt; t++) m.tc[t] = pal.get(tl[t]);
    }

    /** Исходный цвет модели в центре треугольника t (по весам вершин исходного треугольника). 0 — неизвестно. */
    static int sampleAt(MeshIO.Mesh m, int t) {
        int o = m.orig == null ? t : m.orig[t];
        if (o * 3 + 2 >= m.st.length) return 0;
        double px = 0, py = 0, pz = 0;
        for (int q = 0; q < 3; q++) { int i = m.t[t * 3 + q] * 3; px += m.v[i]; py += m.v[i + 1]; pz += m.v[i + 2]; }
        px /= 3; py /= 3; pz /= 3;
        int a = m.st[o * 3] * 3, b = m.st[o * 3 + 1] * 3, c = m.st[o * 3 + 2] * 3;
        double e0x = m.v[b] - m.v[a], e0y = m.v[b + 1] - m.v[a + 1], e0z = m.v[b + 2] - m.v[a + 2];
        double e1x = m.v[c] - m.v[a], e1y = m.v[c + 1] - m.v[a + 1], e1z = m.v[c + 2] - m.v[a + 2];
        double qx = px - m.v[a], qy = py - m.v[a + 1], qz = pz - m.v[a + 2];
        double d00 = e0x * e0x + e0y * e0y + e0z * e0z, d01 = e0x * e1x + e0y * e1y + e0z * e1z, d11 = e1x * e1x + e1y * e1y + e1z * e1z;
        double d20 = qx * e0x + qy * e0y + qz * e0z, d21 = qx * e1x + qy * e1y + qz * e1z;
        double den = d00 * d11 - d01 * d01;
        if (Math.abs(den) < 1e-12) return 0;
        double w1 = (d11 * d20 - d01 * d21) / den, w2 = (d00 * d21 - d01 * d20) / den;
        w1 = Math.max(0, Math.min(1, w1)); w2 = Math.max(0, Math.min(1 - w1, w2));
        try { return m.sampler.at(o, 1 - w1 - w2, w1, w2); } catch (RuntimeException e) { return 0; }
    }
}
