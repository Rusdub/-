package app.c5print;

import java.util.Arrays;

/**
 * Упрощение сетки для показа «без потери вида»: схлопывание рёбер по квадрикам ошибки (Garland–Heckbert, по схеме
 * Fast Quadric Mesh Simplification). В отличие от сетки-решётки сохраняет тонкие детали — шпили, полумесяцы, рёбра:
 * сначала уходят рёбра на ровных местах. Края и границы цветов не трогаются. Каждый оставшийся треугольник —
 * один из исходных (keep), поэтому цвет и редактор работают по исходной детали. Без Android.
 */
public final class Decimate {
    private Decimate() { }

    // треугольники
    int nt;
    int[] tv;           // 3 вершины
    double[] terr;      // 4 ошибки: по рёбрам и наименьшая
    boolean[] tdel, tdirty;
    double[] tn;        // нормаль
    int[] torig;        // исходный номер
    // вершины
    int nv;
    double[] p;         // x, y, z
    double[] q;         // квадрика, 10 чисел
    int[] tstart, tcount;
    boolean[] border;
    // ссылки вершина → треугольники
    int[] rtid = new int[16];
    byte[] rtv = new byte[16];
    int nr;

    /**
     * v, t — сетка; tc — цвет треугольника (null — без цветов). Возвращает {float[] v, int[] t, int[] keep} или исходную,
     * если треугольников и так не больше target.
     */
    public static Object[] run(float[] v, int[] t, int[] tc, int target) {
        int n = t.length / 3;
        if (n <= target) return new Object[]{v, t, null};
        Decimate d = new Decimate();
        int[] w = Topo.weld(v);
        int nw = w[w.length - 1];
        d.nv = nw;
        d.p = new double[nw * 3];
        for (int i = 0; i < v.length / 3; i++) { int k = w[i]; d.p[k * 3] = v[i * 3]; d.p[k * 3 + 1] = v[i * 3 + 1]; d.p[k * 3 + 2] = v[i * 3 + 2]; }
        d.nt = n;
        d.tv = new int[n * 3];
        for (int i = 0; i < n * 3; i++) d.tv[i] = w[t[i]];
        d.terr = new double[n * 4];
        d.tdel = new boolean[n];
        d.tdirty = new boolean[n];
        d.tn = new double[n * 3];
        d.torig = new int[n];
        for (int i = 0; i < n; i++) { d.torig[i] = i; int a = d.tv[i * 3], b = d.tv[i * 3 + 1], c = d.tv[i * 3 + 2]; if (a == b || b == c || a == c) d.tdel[i] = true; }
        d.q = new double[nw * 10];
        d.tstart = new int[nw];
        d.tcount = new int[nw];
        d.border = new boolean[nw];
        // границы цветов — как края: не схлопывать через них
        if (tc != null) {
            int[] nb = Topo.neighbors(d.tv, identity(nw + 1, nw), nw);
            for (int i = 0; i < n; i++) for (int e = 0; e < 3; e++) {
                int u = nb[i * 3 + e];
                if (u >= 0 && tc[d.torig[u]] != tc[d.torig[i]]) { d.border[d.tv[i * 3 + e]] = true; d.border[d.tv[i * 3 + (e + 1) % 3]] = true; }
            }
        }
        d.simplify(target, 7);
        Object[] r = d.compact();
        if (tc != null && ((int[]) r[1]).length / 3 > target * 1.5) return run(v, t, null, target);   // цвета слишком пёстрые — без них
        return r;
    }

    static int[] identity(int len, int nw) { int[] a = new int[len]; for (int i = 0; i < nw; i++) a[i] = i; a[nw] = nw; return a; }

    void simplify(int target, double agg) {
        int deleted = 0, n0 = nt;                                           // n0 — до сжатия списков (удалённые считаются от него)
        for (int i = 0; i < nt; i++) if (tdel[i]) deleted++;
        int[] del0 = new int[64], del1 = new int[64];
        double[] pr = new double[3];
        for (int it = 0; it < 100; it++) {
            if (n0 - deleted <= target) break;
            if (it % 5 == 0) update(it);
            Arrays.fill(tdirty, 0, nt, false);
            double threshold = 1e-9 * Math.pow(it + 3, agg);
            for (int i = 0; i < nt; i++) {
                if (terr[i * 4 + 3] > threshold || tdel[i] || tdirty[i]) continue;
                for (int j = 0; j < 3; j++) {
                    if (terr[i * 4 + j] >= threshold) continue;
                    int i0 = tv[i * 3 + j], i1 = tv[i * 3 + (j + 1) % 3];
                    if (border[i0] != border[i1]) continue;                 // край — только вдоль края
                    error(i0, i1, pr);
                    if (del0.length < tcount[i0]) del0 = new int[tcount[i0] * 2];
                    if (del1.length < tcount[i1]) del1 = new int[tcount[i1] * 2];
                    if (flipped(pr, i0, i1, del0) || flipped(pr, i1, i0, del1)) continue;
                    p[i0 * 3] = pr[0]; p[i0 * 3 + 1] = pr[1]; p[i0 * 3 + 2] = pr[2];
                    for (int k = 0; k < 10; k++) q[i0 * 10 + k] += q[i1 * 10 + k];
                    int start = nr;
                    deleted += updateTris(i0, i0, del0);
                    deleted += updateTris(i0, i1, del1);
                    int cnt = nr - start;
                    if (cnt <= tcount[i0]) {
                        if (cnt > 0) { System.arraycopy(rtid, start, rtid, tstart[i0], cnt); System.arraycopy(rtv, start, rtv, tstart[i0], cnt); }
                    } else tstart[i0] = start;
                    tcount[i0] = cnt;
                    break;
                }
                if (n0 - deleted <= target) break;
            }
        }
    }

    boolean flipped(double[] pt, int i0, int i1, int[] deleted) {
        for (int k = 0; k < tcount[i0]; k++) {
            int r = tstart[i0] + k, t = rtid[r], s = rtv[r];
            if (tdel[t]) continue;
            int id1 = tv[t * 3 + (s + 1) % 3], id2 = tv[t * 3 + (s + 2) % 3];
            if (id1 == i1 || id2 == i1) { deleted[k] = 1; continue; }
            double ax = p[id1 * 3] - pt[0], ay = p[id1 * 3 + 1] - pt[1], az = p[id1 * 3 + 2] - pt[2];
            double bx = p[id2 * 3] - pt[0], by = p[id2 * 3 + 1] - pt[1], bz = p[id2 * 3 + 2] - pt[2];
            double la = Math.sqrt(ax * ax + ay * ay + az * az), lb = Math.sqrt(bx * bx + by * by + bz * bz);
            if (la == 0 || lb == 0) return true;
            ax /= la; ay /= la; az /= la; bx /= lb; by /= lb; bz /= lb;
            if (Math.abs(ax * bx + ay * by + az * bz) > 0.999) return true;
            double nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx, ln = Math.sqrt(nx * nx + ny * ny + nz * nz);
            if (ln == 0) return true;
            deleted[k] = 0;
            if ((nx * tn[t * 3] + ny * tn[t * 3 + 1] + nz * tn[t * 3 + 2]) / ln < 0.2) return true;
        }
        return false;
    }

    int updateTris(int i0, int v, int[] deleted) {
        int dt = 0;
        double[] tmp = new double[3];
        for (int k = 0; k < tcount[v]; k++) {
            int r = tstart[v] + k, t = rtid[r];
            if (tdel[t]) continue;
            if (deleted[k] == 1) { tdel[t] = true; dt++; continue; }
            tv[t * 3 + rtv[r]] = i0;
            tdirty[t] = true;
            terr[t * 4] = error(tv[t * 3], tv[t * 3 + 1], tmp);
            terr[t * 4 + 1] = error(tv[t * 3 + 1], tv[t * 3 + 2], tmp);
            terr[t * 4 + 2] = error(tv[t * 3 + 2], tv[t * 3], tmp);
            terr[t * 4 + 3] = Math.min(terr[t * 4], Math.min(terr[t * 4 + 1], terr[t * 4 + 2]));
            addRef(t, rtv[r]);
        }
        return dt;
    }

    void addRef(int t, int s) {
        if (nr == rtid.length) { rtid = Arrays.copyOf(rtid, nr * 2); rtv = Arrays.copyOf(rtv, nr * 2); }
        rtid[nr] = t; rtv[nr] = (byte) s; nr++;
    }

    void update(int it) {
        if (it > 0) {                                                       // убрать удалённые
            int dst = 0;
            for (int i = 0; i < nt; i++) {
                if (tdel[i]) continue;
                System.arraycopy(tv, i * 3, tv, dst * 3, 3);
                System.arraycopy(terr, i * 4, terr, dst * 4, 4);
                System.arraycopy(tn, i * 3, tn, dst * 3, 3);
                torig[dst] = torig[i];
                tdel[dst] = false;
                dst++;
            }
            nt = dst;
        } else {
            for (int i = 0; i < nt; i++) {
                if (tdel[i]) continue;
                int a = tv[i * 3], b = tv[i * 3 + 1], c = tv[i * 3 + 2];
                double ux = p[b * 3] - p[a * 3], uy = p[b * 3 + 1] - p[a * 3 + 1], uz = p[b * 3 + 2] - p[a * 3 + 2];
                double vx = p[c * 3] - p[a * 3], vy = p[c * 3 + 1] - p[a * 3 + 1], vz = p[c * 3 + 2] - p[a * 3 + 2];
                double nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, l = Math.sqrt(nx * nx + ny * ny + nz * nz);
                if (l > 0) { nx /= l; ny /= l; nz /= l; }
                tn[i * 3] = nx; tn[i * 3 + 1] = ny; tn[i * 3 + 2] = nz;
                double dd = -(nx * p[a * 3] + ny * p[a * 3 + 1] + nz * p[a * 3 + 2]);
                double[] m = {nx * nx, nx * ny, nx * nz, nx * dd, ny * ny, ny * nz, ny * dd, nz * nz, nz * dd, dd * dd};
                for (int j = 0; j < 3; j++) { int vi = tv[i * 3 + j]; for (int k = 0; k < 10; k++) q[vi * 10 + k] += m[k]; }
            }
            double[] tmp = new double[3];
            for (int i = 0; i < nt; i++) {
                for (int j = 0; j < 3; j++) terr[i * 4 + j] = error(tv[i * 3 + j], tv[i * 3 + (j + 1) % 3], tmp);
                terr[i * 4 + 3] = Math.min(terr[i * 4], Math.min(terr[i * 4 + 1], terr[i * 4 + 2]));
            }
        }
        // ссылки
        Arrays.fill(tcount, 0);
        for (int i = 0; i < nt; i++) if (!tdel[i]) for (int j = 0; j < 3; j++) tcount[tv[i * 3 + j]]++;
        int s = 0;
        for (int v = 0; v < nv; v++) { tstart[v] = s; s += tcount[v]; tcount[v] = 0; }
        if (rtid.length < s) { rtid = new int[s]; rtv = new byte[s]; }
        nr = s;
        for (int i = 0; i < nt; i++) if (!tdel[i]) for (int j = 0; j < 3; j++) {
            int v = tv[i * 3 + j];
            rtid[tstart[v] + tcount[v]] = i; rtv[tstart[v] + tcount[v]] = (byte) j; tcount[v]++;
        }
        if (it == 0) {                                                      // края сетки: ребро только у одного треугольника
            int[] cnt = new int[nv];
            int[] ids = new int[nv];
            int[] seen = new int[nv];
            Arrays.fill(seen, -1);
            for (int v = 0; v < nv; v++) {
                int m = 0;
                for (int k = 0; k < tcount[v]; k++) {
                    int t = rtid[tstart[v] + k];
                    for (int j = 0; j < 3; j++) {
                        int id = tv[t * 3 + j];
                        if (seen[id] != v) { seen[id] = v; cnt[id] = 0; ids[m++] = id; }
                        cnt[id]++;
                    }
                }
                for (int k = 0; k < m; k++) if (cnt[ids[k]] == 1) border[ids[k]] = true;
            }
        }
    }

    double vErr(int qi, double x, double y, double z) {
        double[] m = q;
        int o = qi;
        return m[o] * x * x + 2 * m[o + 1] * x * y + 2 * m[o + 2] * x * z + 2 * m[o + 3] * x + m[o + 4] * y * y
                + 2 * m[o + 5] * y * z + 2 * m[o + 6] * y + m[o + 7] * z * z + 2 * m[o + 8] * z + m[o + 9];
    }

    final double[] qs = new double[10];

    double det(int a11, int a12, int a13, int a21, int a22, int a23, int a31, int a32, int a33) {
        double[] m = qs;
        return m[a11] * m[a22] * m[a33] + m[a13] * m[a21] * m[a32] + m[a12] * m[a23] * m[a31]
                - m[a13] * m[a22] * m[a31] - m[a11] * m[a23] * m[a32] - m[a12] * m[a21] * m[a33];
    }

    double qsErr(double x, double y, double z) {
        double[] m = qs;
        return m[0] * x * x + 2 * m[1] * x * y + 2 * m[2] * x * z + 2 * m[3] * x + m[4] * y * y
                + 2 * m[5] * y * z + 2 * m[6] * y + m[7] * z * z + 2 * m[8] * z + m[9];
    }

    /** Ошибка схлопывания ребра a-b и лучшая точка в out. */
    double error(int a, int b, double[] out) {
        for (int k = 0; k < 10; k++) qs[k] = q[a * 10 + k] + q[b * 10 + k];
        boolean bd = border[a] && border[b];
        double dt = det(0, 1, 2, 1, 4, 5, 2, 5, 7);
        if (dt != 0 && !bd) {
            out[0] = -1 / dt * det(1, 2, 3, 4, 5, 6, 5, 7, 8);
            out[1] = 1 / dt * det(0, 2, 3, 1, 5, 6, 2, 7, 8);
            out[2] = -1 / dt * det(0, 1, 3, 1, 4, 6, 2, 5, 8);
            return qsErr(out[0], out[1], out[2]);
        }
        double ax = p[a * 3], ay = p[a * 3 + 1], az = p[a * 3 + 2], bx = p[b * 3], by = p[b * 3 + 1], bz = p[b * 3 + 2];
        double mx = (ax + bx) / 2, my = (ay + by) / 2, mz = (az + bz) / 2;
        double e1 = qsErr(ax, ay, az), e2 = qsErr(bx, by, bz), e3 = qsErr(mx, my, mz);
        double e = Math.min(e1, Math.min(e2, e3));
        if (e == e1) { out[0] = ax; out[1] = ay; out[2] = az; }
        else if (e == e2) { out[0] = bx; out[1] = by; out[2] = bz; }
        else { out[0] = mx; out[1] = my; out[2] = mz; }
        return e;
    }

    Object[] compact() {
        int[] map = new int[nv];
        Arrays.fill(map, -1);
        int k = 0, m = 0;
        for (int i = 0; i < nt; i++) if (!tdel[i]) { k++; for (int j = 0; j < 3; j++) { int v = tv[i * 3 + j]; if (map[v] < 0) map[v] = m++; } }
        float[] ov = new float[m * 3];
        for (int v = 0; v < nv; v++) if (map[v] >= 0) { ov[map[v] * 3] = (float) p[v * 3]; ov[map[v] * 3 + 1] = (float) p[v * 3 + 1]; ov[map[v] * 3 + 2] = (float) p[v * 3 + 2]; }
        int[] ot = new int[k * 3], keep = new int[k];
        int o = 0;
        for (int i = 0; i < nt; i++) if (!tdel[i]) { keep[o / 3] = torig[i]; for (int j = 0; j < 3; j++) ot[o++] = map[tv[i * 3 + j]]; }
        return new Object[]{ov, ot, keep};
    }
}
