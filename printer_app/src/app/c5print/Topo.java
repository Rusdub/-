package app.c5print;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * Связи треугольников сетки: соседи по рёбрам (вершины свариваются по координатам), нормали, площади, «сгибы» —
 * рёбра с резким изломом поверхности (край рельефа). Нужна доводке покраски и редактору. Без Android.
 */
public final class Topo {
    public final MeshIO.Mesh m;
    public final int nt;
    public final int[] nb;              // 3 соседа на треугольник (-1 — край)
    public final float[] n;             // нормаль треугольника
    public final double[] area;
    public final boolean[] crease;      // ребро t*3+e — излом круче порога

    public Topo(MeshIO.Mesh m, double creaseDeg) {
        this.m = m;
        nt = m.t.length / 3;
        int nv = m.v.length / 3;
        long[] key = new long[nv];
        for (int i = 0; i < nv; i++) {
            long qx = Math.round(m.v[i * 3] * 1000.0) + (1L << 20), qy = Math.round(m.v[i * 3 + 1] * 1000.0) + (1L << 20), qz = Math.round(m.v[i * 3 + 2] * 1000.0) + (1L << 20);
            key[i] = ((qx & 0x1FFFFF) << 42) | ((qy & 0x1FFFFF) << 21) | (qz & 0x1FFFFF);
        }
        Integer[] ord = new Integer[nv];
        for (int i = 0; i < nv; i++) ord[i] = i;
        Arrays.sort(ord, (a, b) -> Long.compare(key[a], key[b]));
        int[] weld = new int[nv];
        int nw = 0;
        for (int i = 0; i < nv; i++) weld[ord[i]] = i > 0 && key[ord[i]] == key[ord[i - 1]] ? nw - 1 : nw++;
        nb = new int[nt * 3];
        Arrays.fill(nb, -1);
        java.util.HashMap<Long, Integer> first = new java.util.HashMap<>(nt * 2);
        for (int t = 0; t < nt; t++) for (int e = 0; e < 3; e++) {
            int a = weld[m.t[t * 3 + e]], b = weld[m.t[t * 3 + (e + 1) % 3]];
            long ek = Math.min(a, b) * (long) nw + Math.max(a, b);
            Integer o = first.remove(ek);
            if (o == null) first.put(ek, t * 3 + e);
            else { nb[t * 3 + e] = o / 3; nb[o] = t; }
        }
        n = new float[nt * 3];
        area = new double[nt];
        for (int t = 0; t < nt; t++) {
            int a = m.t[t * 3] * 3, b = m.t[t * 3 + 1] * 3, c = m.t[t * 3 + 2] * 3;
            double ux = m.v[b] - m.v[a], uy = m.v[b + 1] - m.v[a + 1], uz = m.v[b + 2] - m.v[a + 2];
            double wx = m.v[c] - m.v[a], wy = m.v[c + 1] - m.v[a + 1], wz = m.v[c + 2] - m.v[a + 2];
            double nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx, l = Math.sqrt(nx * nx + ny * ny + nz * nz);
            area[t] = l / 2;
            if (l > 0) { n[t * 3] = (float) (nx / l); n[t * 3 + 1] = (float) (ny / l); n[t * 3 + 2] = (float) (nz / l); }
        }
        crease = new boolean[nt * 3];
        double cos = Math.cos(Math.toRadians(creaseDeg));
        for (int t = 0; t < nt; t++) for (int e = 0; e < 3; e++) {
            int u = nb[t * 3 + e];
            if (u < 0) { crease[t * 3 + e] = true; continue; }
            double d = n[t * 3] * n[u * 3] + n[t * 3 + 1] * n[u * 3 + 1] + n[t * 3 + 2] * n[u * 3 + 2];
            crease[t * 3 + e] = d < cos;
        }
    }

    /** Связная область от треугольника start: same(t, u) — можно ли перейти через ребро. */
    public List<Integer> flood(int start, java.util.function.BiPredicate<Integer, Integer> same) {
        List<Integer> out = new ArrayList<>();
        boolean[] seen = new boolean[nt];
        int[] stack = new int[nt];
        int sp = 0;
        stack[sp++] = start;
        seen[start] = true;
        while (sp > 0) {
            int t = stack[--sp];
            out.add(t);
            for (int e = 0; e < 3; e++) {
                int u = nb[t * 3 + e];
                if (u >= 0 && !seen[u] && same.test(t, u)) { seen[u] = true; stack[sp++] = u; }
            }
        }
        return out;
    }

    /**
     * Части поверхности по «мягким» изломам: треугольник с ребром круче deg — стенка, через неё заливка не идёт
     * (так закрываются щели в плавных краях рельефа). Стенки достаются той части, которая к ним пришла первой.
     */
    public int[] segmentsSoft(double deg) {
        double cos = Math.cos(Math.toRadians(deg));
        boolean[] wall = new boolean[nt];
        for (int t = 0; t < nt; t++) for (int e = 0; e < 3; e++) {
            int u = nb[t * 3 + e];
            if (u < 0) { wall[t] = true; continue; }
            double d = n[t * 3] * n[u * 3] + n[t * 3 + 1] * n[u * 3 + 1] + n[t * 3 + 2] * n[u * 3 + 2];
            if (d < cos) wall[t] = true;
        }
        int[] seg = new int[nt];
        Arrays.fill(seg, -1);
        int[] stack = new int[nt];
        int id = 0;
        for (int s = 0; s < nt; s++) {
            if (seg[s] >= 0 || wall[s]) continue;
            int sp = 0;
            stack[sp++] = s;
            seg[s] = id;
            while (sp > 0) {
                int t = stack[--sp];
                if (wall[t]) continue;
                for (int e = 0; e < 3; e++) {
                    int u = nb[t * 3 + e];
                    if (u >= 0 && seg[u] < 0) { seg[u] = id; stack[sp++] = u; }
                }
            }
            id++;
        }
        for (int t = 0; t < nt; t++) if (seg[t] < 0) seg[t] = id++;
        return seg;
    }

    /** Части поверхности, разделённые изломами (край рельефа): номер части для каждого треугольника. */
    public int[] segments() {
        int[] seg = new int[nt];
        Arrays.fill(seg, -1);
        int[] stack = new int[nt];
        int id = 0;
        for (int s = 0; s < nt; s++) {
            if (seg[s] >= 0) continue;
            int sp = 0;
            stack[sp++] = s;
            seg[s] = id;
            while (sp > 0) {
                int t = stack[--sp];
                for (int e = 0; e < 3; e++) {
                    int u = nb[t * 3 + e];
                    if (u >= 0 && seg[u] < 0 && !crease[t * 3 + e]) { seg[u] = id; stack[sp++] = u; }
                }
            }
            id++;
        }
        return seg;
    }
}
