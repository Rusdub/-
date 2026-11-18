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

    /** Сварка совпадающих вершин без упаковки чисел: номер сваренной вершины для каждой; [последний] — их число. */
    public static int[] weld(float[] v) {
        int nv = v.length / 3;
        long[] key = new long[nv];
        for (int i = 0; i < nv; i++) {
            long qx = Math.round(v[i * 3] * 1000.0) + (1L << 20), qy = Math.round(v[i * 3 + 1] * 1000.0) + (1L << 20), qz = Math.round(v[i * 3 + 2] * 1000.0) + (1L << 20);
            key[i] = ((qx & 0x1FFFFF) << 42) | ((qy & 0x1FFFFF) << 21) | (qz & 0x1FFFFF);
        }
        long[] u = key.clone();
        Arrays.sort(u);
        int n = 0;
        for (int i = 0; i < u.length; i++) if (i == 0 || u[i] != u[n - 1]) u[n++] = u[i];
        int[] w = new int[nv + 1];
        for (int i = 0; i < nv; i++) w[i] = Arrays.binarySearch(u, 0, n, key[i]);
        w[nv] = n;
        return w;
    }

    /** Соседи треугольников по рёбрам (сортировка рёбер, без таблиц с упаковкой чисел — бережёт память телефона). */
    public static int[] neighbors(int[] t, int[] weld, int nw) {
        int nt = t.length / 3, nh = nt * 3;
        int[] nb = new int[nh];
        Arrays.fill(nb, -1);
        if (nw < (1 << 20) && nh < (1 << 23)) {
            long[] k = new long[nh];
            for (int h = 0; h < nh; h++) {
                int tri = h / 3, e = h % 3;
                int a = weld[t[tri * 3 + e]], b = weld[t[tri * 3 + (e + 1) % 3]];
                long ek = Math.min(a, b) * (long) nw + Math.max(a, b);
                k[h] = (ek << 23) | h;
            }
            Arrays.sort(k);
            for (int i = 0; i + 1 < nh; i++) {
                if ((k[i] >>> 23) != (k[i + 1] >>> 23)) continue;
                int h1 = (int) (k[i] & 0x7FFFFF), h2 = (int) (k[i + 1] & 0x7FFFFF);
                if (nb[h1] < 0 && nb[h2] < 0) { nb[h1] = h2 / 3; nb[h2] = h1 / 3; }
                i++;
            }
        } else {
            java.util.HashMap<Long, Integer> first = new java.util.HashMap<>();
            for (int h = 0; h < nh; h++) {
                int tri = h / 3, e = h % 3;
                int a = weld[t[tri * 3 + e]], b = weld[t[tri * 3 + (e + 1) % 3]];
                long ek = Math.min(a, b) * (long) nw + Math.max(a, b);
                Integer o = first.remove(ek);
                if (o == null) first.put(ek, h); else { nb[h] = o / 3; nb[o] = tri; }
            }
        }
        return nb;
    }

    public Topo(MeshIO.Mesh m, double creaseDeg) {
        this.m = m;
        nt = m.t.length / 3;
        int[] w = weld(m.v);
        int nw = w[w.length - 1];
        nb = neighbors(m.t, w, nw);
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
    /** Треугольники-«стенки»: хоть одно ребро с изломом круче deg (или край сетки). */
    public boolean[] walls(double deg) {
        double cos = Math.cos(Math.toRadians(deg));
        boolean[] wall = new boolean[nt];
        for (int t = 0; t < nt; t++) for (int e = 0; e < 3; e++) {
            int u = nb[t * 3 + e];
            if (u < 0) { wall[t] = true; continue; }
            double d = n[t * 3] * n[u * 3] + n[t * 3 + 1] * n[u * 3 + 1] + n[t * 3 + 2] * n[u * 3 + 2];
            if (d < cos) wall[t] = true;
        }
        return wall;
    }

    public int[] segmentsSoft(double deg) {
        boolean[] wall = walls(deg);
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
