package app.c5print;

import java.util.ArrayList;
import java.util.List;

/**
 * Редактор покраски «как в фотошопе», работает с исходными треугольниками детали (не с упрощённым показом):
 * кисть, волшебная палочка (по цвету или по элементу рельефа), контур (лассо), отмена. Экранные координаты
 * треугольников и их видимость считаются для текущего вида (projector) — красится только то, что видно. Без Android.
 */
public final class PaintEditor {
    /** Мир (мм стола) → экран: out[0], out[1] — пиксели, out[2] — глубина (больше — ближе к зрителю), в мм. */
    public interface Projector { void project(double x, double y, double z, float[] out); }

    final Item it;
    final Topo[] topo;
    float[][] sx, sy, dep;
    boolean[][] vis, face;
    float[][] wvBuf;
    int gw, gh, cell = 6;
    int[] gridStart, gridItems;                      // треугольники по ячейкам экрана: {часть << 24 | номер}
    public int lastChanged;

    public PaintEditor(Item it, int defaultColor) {
        this.it = it;
        topo = new Topo[it.parts.size()];
        for (int p = 0; p < it.parts.size(); p++) {                // у части без раскраски — сплошной цвет её сопла
            MeshIO.Mesh m = it.parts.get(p);
            if (m.tc == null) {
                int c = it.plan.groups.get(it.plan.partGroup[p]).rgb;
                m.tc = new int[m.tris()];
                java.util.Arrays.fill(m.tc, c != 0 ? c : defaultColor);
            }
        }
    }

    final Topo[] relief = new Topo[64];

    Topo relief(int p) { if (relief[p] == null) relief[p] = new Topo(it.parts.get(p), 12); return relief[p]; }

    Topo topo(int p) { if (topo[p] == null) topo[p] = new Topo(it.parts.get(p), 35); return topo[p]; }

    /** Пересчитать экранные места и видимость треугольников для текущего вида. */
    public synchronized void view(Projector pr, int w, int h) {
        double[] mt = it.matrix();
        int np = it.parts.size();
        if (sx == null || sx.length != np) { sx = new float[np][]; sy = new float[np][]; dep = new float[np][]; vis = new boolean[np][]; face = new boolean[np][]; wvBuf = new float[np][]; }
        gw = w / cell + 1; gh = h / cell + 1;
        float[] zbuf = new float[gw * gh];
        java.util.Arrays.fill(zbuf, -Float.MAX_VALUE);
        float[] o = new float[3], o2 = new float[3];
        int total = 0;
        for (int p = 0; p < np; p++) {
            MeshIO.Mesh m = it.parts.get(p);
            int nt = m.tris();
            if (sx[p] == null || sx[p].length != nt) { sx[p] = new float[nt]; sy[p] = new float[nt]; dep[p] = new float[nt]; face[p] = new boolean[nt]; vis[p] = new boolean[nt]; }
            if (wvBuf[p] == null || wvBuf[p].length != m.v.length) wvBuf[p] = new float[m.v.length];
            float[] wv = wvBuf[p];                                    // вершины на столе — массивы переиспользуются между видами
            for (int i = 0; i < m.v.length; i += 3) {
                double X = m.v[i], Y = m.v[i + 1], Z = m.v[i + 2];
                wv[i] = (float) (mt[0] * X + mt[1] * Y + mt[2] * Z + mt[3]);
                wv[i + 1] = (float) (mt[4] * X + mt[5] * Y + mt[6] * Z + mt[7]);
                wv[i + 2] = (float) (mt[8] * X + mt[9] * Y + mt[10] * Z + mt[11]);
            }
            for (int t = 0; t < nt; t++) {
                int a = m.t[t * 3] * 3, b = m.t[t * 3 + 1] * 3, c = m.t[t * 3 + 2] * 3;
                double x = (wv[a] + wv[b] + wv[c]) / 3, y = (wv[a + 1] + wv[b + 1] + wv[c + 1]) / 3, z = (wv[a + 2] + wv[b + 2] + wv[c + 2]) / 3;
                double ux = wv[b] - wv[a], uy = wv[b + 1] - wv[a + 1], uz = wv[b + 2] - wv[a + 2], vx = wv[c] - wv[a], vy = wv[c + 1] - wv[a + 1], vz = wv[c + 2] - wv[a + 2];
                double nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, nl = Math.sqrt(nx * nx + ny * ny + nz * nz);
                pr.project(x, y, z, o);
                sx[p][t] = o[0]; sy[p][t] = o[1]; dep[p][t] = o[2];
                face[p][t] = false;
                if (nl > 0) { pr.project(x + nx / nl, y + ny / nl, z + nz / nl, o2); face[p][t] = o2[2] > o[2]; }
                if (face[p][t]) {
                    int gx = (int) (o[0] / cell), gy = (int) (o[1] / cell);
                    if (gx >= 0 && gy >= 0 && gx < gw && gy < gh && o[2] > zbuf[gy * gw + gx]) zbuf[gy * gw + gx] = o[2];
                }
            }
            total += nt;
        }
        int[] count = new int[gw * gh + 1];
        for (int p = 0; p < np; p++) {
            java.util.Arrays.fill(vis[p], false);
            for (int t = 0; t < sx[p].length; t++) {
                int gx = (int) (sx[p][t] / cell), gy = (int) (sy[p][t] / cell);
                if (!face[p][t] || gx < 0 || gy < 0 || gx >= gw || gy >= gh) continue;
                float zmax = zbuf[gy * gw + gx];                         // соседние ячейки тоже: тонкие края
                for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) {
                    int xx = gx + dx, yy = gy + dy;
                    if (xx >= 0 && yy >= 0 && xx < gw && yy < gh) zmax = Math.max(zmax, zbuf[yy * gw + xx]);
                }
                vis[p][t] = dep[p][t] >= zmax - 2.0f;
                if (vis[p][t]) count[gy * gw + gx + 1]++;
            }
        }
        for (int i = 1; i <= gw * gh; i++) count[i] += count[i - 1];
        gridStart = count.clone();
        gridItems = new int[count[gw * gh]];
        int[] fill = count.clone();
        for (int p = 0; p < np; p++) for (int t = 0; t < sx[p].length; t++) if (vis[p][t]) {
            int g = (int) (sy[p][t] / cell) * gw + (int) (sx[p][t] / cell);
            gridItems[fill[g]++] = p << 24 | t;
        }
    }

    /** Перед действием: запомнить для «Отменить». */
    /** Перед действием: старые массивы цветов остаются как были (их держит история), правим копию. */
    public synchronized void begin() {
        for (MeshIO.Mesh m : it.parts) if (m.tc != null) m.tc = m.tc.clone();
    }


    /** Видимые треугольники в круге радиуса r пикселей. */
    void around(float x, float y, float r, java.util.function.IntConsumer pt) {
        int g0x = Math.max(0, (int) ((x - r) / cell)), g1x = Math.min(gw - 1, (int) ((x + r) / cell));
        int g0y = Math.max(0, (int) ((y - r) / cell)), g1y = Math.min(gh - 1, (int) ((y + r) / cell));
        for (int gy = g0y; gy <= g1y; gy++) for (int gx = g0x; gx <= g1x; gx++) {
            int g = gy * gw + gx;
            for (int i = gridStart[g]; i < gridStart[g + 1]; i++) {
                int v = gridItems[i], p = v >>> 24, t = v & 0xFFFFFF;
                float dx = sx[p][t] - x, dy = sy[p][t] - y;
                if (dx * dx + dy * dy <= r * r) pt.accept(v);
            }
        }
    }

    public synchronized int brush(float x, float y, float r, int color) {
        int[] n = {0};
        around(x, y, r, v -> { MeshIO.Mesh m = it.parts.get(v >>> 24); int t = v & 0xFFFFFF; if (m.tc[t] != color) { m.tc[t] = color; n[0]++; } });
        lastChanged = n[0];
        return n[0];
    }

    /** Ближайший к зрителю видимый треугольник под пальцем; -1 — мимо. */
    int pick(float x, float y) {
        int[] best = {-1};
        float[] bd = {-Float.MAX_VALUE};
        for (float r = 6; r <= 30 && best[0] < 0; r *= 1.6f)
            around(x, y, r, v -> { int p = v >>> 24, t = v & 0xFFFFFF; if (dep[p][t] > bd[0]) { bd[0] = dep[p][t]; best[0] = v; } });
        return best[0];
    }

    /** Волшебная палочка: от треугольника под пальцем — вся связная область того же цвета или весь элемент рельефа. */
    public synchronized int wand(float x, float y, int color, boolean byRelief) {
        int v = pick(x, y);
        if (v < 0) return 0;
        int p = v >>> 24, t0 = v & 0xFFFFFF;
        MeshIO.Mesh m = it.parts.get(p);
        Topo tp = topo(p);
        int c0 = m.tc[t0];
        List<Integer> reg;
        if (byRelief) {
            // элемент рельефа: треугольник у заметного излома (≥ 12°) — «стенка», дальше него заливка не идёт (закрывает щели)
            Topo soft = relief(p);
            boolean[] wall = new boolean[soft.nt];
            for (int t = 0; t < soft.nt; t++) for (int e = 0; e < 3; e++) if (soft.crease[t * 3 + e]) wall[t] = true;
            reg = soft.flood(t0, (a, b) -> !wall[a] || a == t0);
        } else reg = tp.flood(t0, (a, b) -> m.tc[b] == c0);
        int n = 0;
        for (int t : reg) if (m.tc[t] != color) { m.tc[t] = color; n++; }
        lastChanged = n;
        return n;
    }

    /** Высота (мм над столом) видимой точки детали под пальцем; NaN — мимо. */
    public synchronized double pickZ(float x, float y) {
        int v = pick(x, y);
        if (v < 0) return Double.NaN;
        MeshIO.Mesh m = it.parts.get(v >>> 24);
        int t = v & 0xFFFFFF;
        double[] mt = it.matrix();
        double z = 0;
        for (int q = 0; q < 3; q++) { int i = m.t[t * 3 + q] * 3; z += mt[8] * m.v[i] + mt[9] * m.v[i + 1] + mt[10] * m.v[i + 2] + mt[11]; }
        return z / 3;
    }

    /** Пояс: все треугольники детали (со всех сторон, не только видимые) между высотами z0 и z1. */
    public synchronized int band(double z0, double z1, int color) {
        double lo = Math.min(z0, z1), hi = Math.max(z0, z1);
        double[] mt = it.matrix();
        int n = 0;
        for (MeshIO.Mesh m : it.parts) {
            int nt = m.tris();
            for (int t = 0; t < nt; t++) {
                double z = 0;
                for (int q = 0; q < 3; q++) { int i = m.t[t * 3 + q] * 3; z += mt[8] * m.v[i] + mt[9] * m.v[i + 1] + mt[10] * m.v[i + 2] + mt[11]; }
                z /= 3;
                if (z >= lo && z <= hi && m.tc[t] != color) { m.tc[t] = color; n++; }
            }
        }
        lastChanged = n;
        return n;
    }

    /** Под пальцем: часть << 24 | треугольник, или -1. */
    public synchronized int pickAt(float x, float y) { return pick(x, y); }

    /** Видимые треугольники внутри контура (для удаления элементов). */
    public synchronized java.util.List<Integer> inLasso(float[] poly) {
        java.util.List<Integer> out = new ArrayList<>();
        if (poly.length < 6) return out;
        float x0 = Float.MAX_VALUE, y0 = Float.MAX_VALUE, x1 = -Float.MAX_VALUE, y1 = -Float.MAX_VALUE;
        for (int i = 0; i < poly.length; i += 2) { x0 = Math.min(x0, poly[i]); x1 = Math.max(x1, poly[i]); y0 = Math.min(y0, poly[i + 1]); y1 = Math.max(y1, poly[i + 1]); }
        for (int gy = Math.max(0, (int) (y0 / cell)); gy <= Math.min(gh - 1, (int) (y1 / cell)); gy++)
            for (int gx = Math.max(0, (int) (x0 / cell)); gx <= Math.min(gw - 1, (int) (x1 / cell)); gx++) {
                int g = gy * gw + gx;
                for (int i = gridStart[g]; i < gridStart[g + 1]; i++) { int v = gridItems[i]; if (inside(poly, sx[v >>> 24][v & 0xFFFFFF], sy[v >>> 24][v & 0xFFFFFF])) out.add(v); }
            }
        return out;
    }

    /** Контур: видимые треугольники внутри многоугольника (x0,y0,x1,y1,…). */
    public synchronized int lasso(float[] poly, int color) {
        if (poly.length < 6) return 0;
        float x0 = Float.MAX_VALUE, y0 = Float.MAX_VALUE, x1 = -Float.MAX_VALUE, y1 = -Float.MAX_VALUE;
        for (int i = 0; i < poly.length; i += 2) { x0 = Math.min(x0, poly[i]); x1 = Math.max(x1, poly[i]); y0 = Math.min(y0, poly[i + 1]); y1 = Math.max(y1, poly[i + 1]); }
        int n = 0;
        for (int gy = Math.max(0, (int) (y0 / cell)); gy <= Math.min(gh - 1, (int) (y1 / cell)); gy++)
            for (int gx = Math.max(0, (int) (x0 / cell)); gx <= Math.min(gw - 1, (int) (x1 / cell)); gx++) {
                int g = gy * gw + gx;
                for (int i = gridStart[g]; i < gridStart[g + 1]; i++) {
                    int v = gridItems[i], p = v >>> 24, t = v & 0xFFFFFF;
                    if (inside(poly, sx[p][t], sy[p][t]) && it.parts.get(p).tc[t] != color) { it.parts.get(p).tc[t] = color; n++; }
                }
            }
        lastChanged = n;
        return n;
    }

    static boolean inside(float[] poly, float x, float y) {
        boolean in = false;
        for (int i = 0, j = poly.length - 2; i < poly.length; j = i, i += 2) {
            float xi = poly[i], yi = poly[i + 1], xj = poly[j], yj = poly[j + 1];
            if ((yi > y) != (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi + 1e-9f) + xi) in = !in;
        }
        return in;
    }
}
