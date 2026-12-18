package app.c5print;

/**
 * Честный вид готового изделия: поверхность, собранная из всего пути сопла (внешний радиус по углу и высоте),
 * рисуется сплошной, со светом и тенью — видно петли, капли и бусины как рельеф, а не кружки поверх друг друга.
 */
public final class WovenSurf {
    final int nr, nc;            // строк (по высоте) и столбцов (по кругу)
    final float[] x, y, z;       // вершины (мм, центр — ось изделия)
    final float[] nx, ny, nz;    // нормали
    final int[] col;             // слот 0…3 у вершины, −1 — пусто
    final float zMid, rMax, hgt;
    private float[] vb; private int[] cb; private float[] dep; private int[] ord;

    /** maxRows/cols — подробность (для значка меньше). */
    public static WovenSurf of(Woven.Result r, int maxRows, int cols) {
        if (r == null || r.gRows < 2) return null;
        int GT = Woven.Result.GT;
        int r0 = 0, r1 = r.gRows - 1;
        while (r0 < r1 && empty(r, r0)) r0++;
        while (r1 > r0 && empty(r, r1)) r1--;
        int rows = r1 - r0 + 1, fz = Math.max(1, (rows + maxRows - 1) / maxRows), fc = Math.max(1, GT / cols);
        int nr = (rows + fz - 1) / fz, nc = GT / fc;
        float[] R = new float[nr * nc]; int[] C = new int[nr * nc];
        java.util.Arrays.fill(C, -1);
        for (int j = 0; j < nr; j++)
            for (int i = 0; i < nc; i++) {
                float best = 0; int bc = -1;
                for (int a = 0; a < fz; a++) {
                    int row = r0 + j * fz + a; if (row > r1) break;
                    for (int b = 0; b < fc; b++) { int k = row * GT + i * fc + b; if (r.gr[k] > best) { best = r.gr[k]; bc = r.gc[k]; } }
                }
                R[j * nc + i] = best; C[j * nc + i] = best > 0 ? bc : -1;
            }
        // дыры (нить прошла мимо клетки): заполняем от соседей, сначала по кругу, потом по высоте
        for (int pass = 0; pass < 6; pass++) {
            boolean any = false;
            float[] R2 = R.clone(); int[] C2 = C.clone();
            for (int j = 0; j < nr; j++)
                for (int i = 0; i < nc; i++) {
                    int k = j * nc + i; if (C[k] >= 0) continue;
                    float s = 0; int n = 0, cc = -1;
                    int[][] nb = {{j, i - 1}, {j, i + 1}, {j - 1, i}, {j + 1, i}};
                    for (int[] q : nb) {
                        if (q[0] < 0 || q[0] >= nr) continue;
                        int kk = q[0] * nc + ((q[1] % nc) + nc) % nc;
                        if (C[kk] >= 0) { s += R[kk]; n++; cc = C[kk]; }
                    }
                    if (n > 0) { R2[k] = s / n; C2[k] = cc; any = true; }
                }
            R = R2; C = C2;
            if (!any) break;
        }
        return new WovenSurf(R, C, nr, nc, r0 * Woven.Result.GZ, fz * Woven.Result.GZ);
    }

    private static boolean empty(Woven.Result r, int row) {
        for (int i = 0; i < Woven.Result.GT; i++) if (r.gr[row * Woven.Result.GT + i] > 0) return false;
        return true;
    }

    private WovenSurf(float[] R, int[] C, int nr, int nc, float z0, float dz) {
        this.nr = nr; this.nc = nc; col = C;
        int n = nr * nc; x = new float[n]; y = new float[n]; z = new float[n]; nx = new float[n]; ny = new float[n]; nz = new float[n];
        float rm = 1;
        for (int j = 0; j < nr; j++)
            for (int i = 0; i < nc; i++) {
                int k = j * nc + i; double a = -Math.PI + (i + 0.5) * 2 * Math.PI / nc;
                x[k] = (float) (R[k] * Math.cos(a)); y[k] = (float) (R[k] * Math.sin(a)); z[k] = z0 + (j + 0.5f) * dz; rm = Math.max(rm, R[k]);
            }
        for (int j = 0; j < nr; j++)
            for (int i = 0; i < nc; i++) {
                int k = j * nc + i, kl = j * nc + (i + nc - 1) % nc, kr = j * nc + (i + 1) % nc;
                int kd = Math.max(0, j - 1) * nc + i, ku = Math.min(nr - 1, j + 1) * nc + i;
                float ax = x[kr] - x[kl], ay = y[kr] - y[kl], az = z[kr] - z[kl];
                float bx = x[ku] - x[kd], by = y[ku] - y[kd], bz = z[ku] - z[kd];
                float cx = ay * bz - az * by, cy = az * bx - ax * bz, cz = ax * by - ay * bx;
                if (cx * x[k] + cy * y[k] < 0) { cx = -cx; cy = -cy; cz = -cz; }
                float l = (float) Math.sqrt(cx * cx + cy * cy + cz * cz) + 1e-6f;
                nx[k] = cx / l; ny[k] = cy / l; nz[k] = cz / l;
            }
        zMid = z0 + nr * dz / 2; rMax = rm; hgt = nr * dz;
    }

    /** Треугольники для Canvas.drawVertices: вершины (x,y экрана) и цвета, от дальних к ближним. Возвращает число вершин. */
    public int project(float yaw, float pitch, float w, float h, int[] slotColors) {
        float cyw = (float) Math.cos(yaw), syw = (float) Math.sin(yaw), cp = (float) Math.cos(pitch), sp = (float) Math.sin(pitch);
        float s = Math.min(w * 0.92f / (2 * rMax), h * 0.92f / Math.max(1, hgt * cp + 2 * rMax * Math.abs(sp)));
        int n = nr * nc;
        float[] SX = new float[n], SY = new float[n], DP = new float[n]; int[] CL = new int[n];
        float lx = -0.45f, ly = 0.55f, lz = -0.70f; float ll = (float) Math.sqrt(lx * lx + ly * ly + lz * lz); lx /= ll; ly /= ll; lz /= ll;
        float hx = lx, hy = ly, hz = lz - 1; float hl = (float) Math.sqrt(hx * hx + hy * hy + hz * hz); hx /= hl; hy /= hl; hz /= hl;
        for (int k = 0; k < n; k++) {
            float X = x[k] * cyw - y[k] * syw, D = x[k] * syw + y[k] * cyw, Z = z[k] - zMid;
            SX[k] = w / 2 + X * s; SY[k] = h / 2 + (-Z * cp - D * sp) * s; DP[k] = D * cp - Z * sp;
            float NX = nx[k] * cyw - ny[k] * syw, ND = nx[k] * syw + ny[k] * cyw;
            float nU = nz[k] * cp + ND * sp, nD = ND * cp - nz[k] * sp;
            float lam = Math.max(0, NX * lx + nU * ly + nD * lz);
            float spec = (float) Math.pow(Math.max(0, NX * hx + nU * hy + nD * hz), 24) * 0.35f;
            int c = col[k] < 0 ? 0xFF333333 : slotColors[Math.max(0, Math.min(3, col[k]))];
            float kf = 0.22f + 0.85f * lam;
            if (nD > 0) kf *= 0.45f;                                        // изнутри / обратная сторона — темнее
            int rr = Math.min(255, (int) (((c >> 16) & 255) * kf + 255 * spec)), gg = Math.min(255, (int) (((c >> 8) & 255) * kf + 255 * spec)), bb = Math.min(255, (int) ((c & 255) * kf + 255 * spec));
            CL[k] = 0xFF000000 | (rr << 16) | (gg << 8) | bb;
        }
        int q = (nr - 1) * nc;
        if (dep == null || dep.length < q) { dep = new float[q]; ord = new int[q]; vb = new float[q * 12]; cb = new int[q * 12]; }
        int m = 0;
        for (int j = 0; j < nr - 1; j++)
            for (int i = 0; i < nc; i++) {
                int a = j * nc + i, b = j * nc + (i + 1) % nc;
                if (col[a] < 0 && col[b] < 0) continue;
                dep[m] = (DP[a] + DP[b] + DP[a + nc] + DP[b + nc]) * 0.25f; ord[m] = j * nc + i; m++;
            }
        sortDesc(m);
        int v = 0;
        for (int t = 0; t < m; t++) {
            int j = ord[t] / nc, i = ord[t] % nc;
            int a = j * nc + i, b = j * nc + (i + 1) % nc, c = a + nc, d = b + nc;
            int[] tri = {a, b, d, a, d, c};
            for (int e : tri) { vb[v * 2] = SX[e]; vb[v * 2 + 1] = SY[e]; cb[v] = CL[e]; v++; }
        }
        return v;
    }
    public float[] verts() { return vb; }
    public int[] colors() { return cb; }

    private void sortDesc(int m) {                                          // по глубине: дальние первыми (корзинами — быстро)
        if (m == 0) return;
        float lo = Float.MAX_VALUE, hi = -Float.MAX_VALUE;
        for (int i = 0; i < m; i++) { lo = Math.min(lo, dep[i]); hi = Math.max(hi, dep[i]); }
        int B = 2048; int[] cnt = new int[B + 1]; float sc = (B - 1) / Math.max(1e-3f, hi - lo);
        int[] bk = new int[m];
        for (int i = 0; i < m; i++) { bk[i] = B - 1 - (int) ((dep[i] - lo) * sc); cnt[bk[i] + 1]++; }
        for (int i = 0; i < B; i++) cnt[i + 1] += cnt[i];
        int[] o2 = new int[m];
        for (int i = 0; i < m; i++) o2[cnt[bk[i]]++] = ord[i];
        System.arraycopy(o2, 0, ord, 0, m);
    }
}
