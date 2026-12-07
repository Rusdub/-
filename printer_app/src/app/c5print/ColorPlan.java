package app.c5print;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Цвета детали → головки. Сколько цветов (не больше 4) — столько головок; чем больше пластика уходит на цвет, тем меньше
 * номер головки (больше всего — головка 1). Если цветов больше 4, похожие сливаются.
 * Раскраска по треугольникам печатается так: вся деталь — основным цветом, а каждый другой цвет — «режущей» оболочкой
 * толщиной {@link #DEPTH} мм под окрашенной поверхностью (cutting mesh в CuraEngine). Без Android.
 */
public final class ColorPlan {
    public static final double DEPTH = 1.2;            // толщина цветного слоя, мм (≈ 3 линии)
    public static final double DEPTH_SMALL = 0.4, SMALL = 40;   // мелкая фигурка (ниже 40 мм): слой в 1 линию — иначе на тонких местах (шарф, лицо) слой проходит насквозь и цвет крошится
    static final int NONE = 0x80000001;                // треугольник без цвета (цвет объекта не задан)

    public static final class Group {
        public int rgb;                                // цвет из файла, 0 — не задан
        public double amount;                          // пластик, мм³ (оценка)
        public int ext;                                // головка 0…3
    }

    public final List<Group> groups = new ArrayList<>();
    public int[] partGroup;                            // основной цвет каждой части
    public int[][] triGroup;                           // цвет каждого треугольника (null — часть одного цвета)
    public double total;
    /** «Спектрум»: рецепт каждого треугольника = три головки слоями под поверхностью (внутри·16 + середина·4 + снаружи), −1 — без рецепта. */
    public int[][] spec;
    public static final double BAND = 0.4;             // толщина одного цветного слоя спектрума (1 линия)
    /** Толщина слоя рецепта у этой детали: 0,4 — объёмные модели (бока — линия сопла); 0,12 — плоские (пластина, картина): тонкие слои просвечивают, как в ТЗ. */
    public double band = BAND;

    private ColorPlan() { }

    /** План «Спектрум»: группы — сами головки (цвет пластика), тело — головкой body, под поверхностью три слоя по рецептам. */
    public static ColorPlan spectrum(List<MeshIO.Mesh> parts, int[] ink, int body, int[][] spec) {
        ColorPlan p = new ColorPlan();
        for (int e = 0; e < 4; e++) { Group g = new Group(); g.rgb = ink[e]; g.ext = e; p.groups.add(g); }
        p.spec = spec;
        p.partGroup = new int[parts.size()];
        p.triGroup = new int[parts.size()][];
        for (int pi = 0; pi < parts.size(); pi++) {
            MeshIO.Mesh m = parts.get(pi);
            p.partGroup[pi] = body;
            double vol = volume(m), shells = 0;
            int[] sp = spec[pi];
            if (sp != null) {
                int[] tg = new int[sp.length];
                for (int i = 0; i < sp.length; i++) {
                    int r = sp[i];
                    tg[i] = r < 0 ? body : r & 3;                  // на экране — цвет наружного слоя
                    if (r < 0) continue;
                    double a = area(m.v, m.t, i * 3) * BAND;
                    for (int k = 0; k < 3; k++) { int e = (r >> (2 * k)) & 3; if (e != body) { p.groups.get(e).amount += a; shells += a; } }
                }
                p.triGroup[pi] = tg;
            }
            p.groups.get(body).amount += Math.max(0, vol - shells);
        }
        for (Group g : p.groups) p.total += g.amount;
        return p;
    }

    static double volume(MeshIO.Mesh m) {
        double s = 0;
        float[] v = m.v;
        int[] t = m.t;
        for (int i = 0; i < t.length; i += 3) {
            int a = t[i] * 3, b = t[i + 1] * 3, c = t[i + 2] * 3;
            s += v[a] * (v[b + 1] * v[c + 2] - v[b + 2] * v[c + 1]) - v[a + 1] * (v[b] * v[c + 2] - v[b + 2] * v[c]) + v[a + 2] * (v[b] * v[c + 1] - v[b + 1] * v[c]);
        }
        return Math.abs(s / 6);
    }

    static double area(float[] v, int[] t, int i) {
        int a = t[i] * 3, b = t[i + 1] * 3, c = t[i + 2] * 3;
        double ux = v[b] - v[a], uy = v[b + 1] - v[a + 1], uz = v[b + 2] - v[a + 2], wx = v[c] - v[a], wy = v[c + 1] - v[a + 1], wz = v[c + 2] - v[a + 2];
        double nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx;
        return Math.sqrt(nx * nx + ny * ny + nz * nz) / 2;
    }

    public static ColorPlan build(List<MeshIO.Mesh> parts) {
        ColorPlan p = new ColorPlan();
        Map<Integer, Double> amount = new LinkedHashMap<>();        // ключ цвета → пластик
        List<Map<Integer, Double>> partAreas = new ArrayList<>();
        int pseudo = 1;                                             // часть без цвета — свой «цвет» (1, 2, …)
        int[] partKey = new int[parts.size()];
        for (int pi = 0; pi < parts.size(); pi++) {
            MeshIO.Mesh m = parts.get(pi);
            double vol = volume(m);
            if (m.tc == null) {
                int key = m.color != 0 ? m.color : pseudo++;
                partKey[pi] = key;
                amount.merge(key, vol, Double::sum);
                partAreas.add(null);
                continue;
            }
            Map<Integer, Double> ar = new HashMap<>();
            {                                                       // без упаковки чисел на каждый треугольник: цветов мало
                int[] keys = new int[16];
                double[] sums = new double[16];
                int nk = 0, lastK = -1, lastC = 0;
                for (int i = 0; i < m.t.length; i += 3) {
                    int c = m.tc[i / 3] == 0 ? NONE : m.tc[i / 3];
                    int k;
                    if (lastK >= 0 && c == lastC) k = lastK;
                    else {
                        k = -1;
                        for (int q = 0; q < nk; q++) if (keys[q] == c) { k = q; break; }
                        if (k < 0) {
                            if (nk == keys.length) { keys = java.util.Arrays.copyOf(keys, nk * 2); sums = java.util.Arrays.copyOf(sums, nk * 2); }
                            keys[nk] = c; k = nk++;
                        }
                        lastK = k; lastC = c;
                    }
                    sums[k] += area(m.v, m.t, i);
                }
                for (int q = 0; q < nk; q++) ar.put(keys[q], sums[q]);
            }
            int main = 0;
            double best = -1;
            for (Map.Entry<Integer, Double> e : ar.entrySet()) if (e.getValue() > best) { best = e.getValue(); main = e.getKey(); }
            double totalArea = 0, shells = 0;
            for (double x : ar.values()) totalArea += x;
            for (Map.Entry<Integer, Double> e : ar.entrySet()) if (e.getKey() != main) {
                // цветной слой: площадь × толщина, но у тонкостенной детали не больше её доли по площади
                double a = Math.min(e.getValue() * DEPTH, vol * e.getValue() / Math.max(1e-9, totalArea));
                shells += a;
                amount.merge(e.getKey(), a, Double::sum);
            }
            amount.merge(main, Math.max(0, vol - shells), Double::sum);
            partKey[pi] = main;
            partAreas.add(ar);
        }
        // больше 4 цветов — слить похожие (k-средних по RGB с весом пластика)
        List<Integer> keys = new ArrayList<>(amount.keySet());
        Map<Integer, Integer> toGroup = new HashMap<>();
        int k = Math.min(4, keys.size());
        if (keys.size() <= 4) {
            for (int i = 0; i < keys.size(); i++) toGroup.put(keys.get(i), i);
            for (int key : keys) { Group g = new Group(); g.rgb = (key >>> 24) == 0xFF ? key : 0; p.groups.add(g); }
        } else {
            double[][] c = new double[k][3];
            keys.sort((a, b) -> Double.compare(amount.get(b), amount.get(a)));
            c[0] = rgb(keys.get(0));
            for (int j = 1; j < k; j++) {                             // самые непохожие — начальные центры
                double bd = -1;
                for (int key : keys) {
                    double d = 1e18;
                    for (int q = 0; q < j; q++) d = Math.min(d, dist(rgb(key), c[q]));
                    d *= Math.sqrt(amount.get(key));
                    if (d > bd) { bd = d; c[j] = rgb(key); }
                }
            }
            for (int it = 0; it < 12; it++) {
                double[][] sum = new double[k][4];
                for (int key : keys) {
                    int j = nearest(rgb(key), c);
                    toGroup.put(key, j);
                    double w = amount.get(key);
                    double[] x = rgb(key);
                    sum[j][0] += x[0] * w; sum[j][1] += x[1] * w; sum[j][2] += x[2] * w; sum[j][3] += w;
                }
                for (int j = 0; j < k; j++) if (sum[j][3] > 0) c[j] = new double[]{sum[j][0] / sum[j][3], sum[j][1] / sum[j][3], sum[j][2] / sum[j][3]};
            }
            for (int j = 0; j < k; j++) {
                Group g = new Group();
                g.rgb = 0xFF000000 | ((int) Math.round(c[j][0]) << 16) | ((int) Math.round(c[j][1]) << 8) | (int) Math.round(c[j][2]);
                p.groups.add(g);
            }
        }
        for (int key : keys) p.groups.get(toGroup.get(key)).amount += amount.get(key);
        // пустые группы убрать, остальные — по убыванию пластика → головки 1, 2, 3, 4
        int[] order = new int[p.groups.size()];
        Integer[] idx = new Integer[p.groups.size()];
        for (int i = 0; i < idx.length; i++) idx[i] = i;
        Arrays.sort(idx, (a, b) -> Double.compare(p.groups.get(b).amount, p.groups.get(a).amount));
        List<Group> sorted = new ArrayList<>();
        for (int i = 0; i < idx.length; i++) { order[idx[i]] = i; sorted.add(p.groups.get(idx[i])); }
        p.groups.clear();
        p.groups.addAll(sorted);
        for (int i = 0; i < p.groups.size(); i++) { p.groups.get(i).ext = i; p.total += p.groups.get(i).amount; }
        p.partGroup = new int[parts.size()];
        p.triGroup = new int[parts.size()][];
        for (int pi = 0; pi < parts.size(); pi++) {
            MeshIO.Mesh m = parts.get(pi);
            if (m.tc == null) { p.partGroup[pi] = order[toGroup.get(partKey[pi])]; continue; }
            int[] tg = new int[m.tc.length];
            double[] ga = new double[p.groups.size()];
            int lastC = 0, lastG = -1;
            for (int i = 0; i < tg.length; i++) {
                int c = m.tc[i] == 0 ? NONE : m.tc[i];
                if (lastG < 0 || c != lastC) { lastG = order[toGroup.get(c)]; lastC = c; }
                tg[i] = lastG;
                ga[tg[i]] += area(m.v, m.t, i * 3);
            }
            int main = 0;
            for (int g = 1; g < ga.length; g++) if (ga[g] > ga[main]) main = g;
            p.partGroup[pi] = main;
            p.triGroup[pi] = tg;
        }
        return p;
    }

    /** Копия со своими головками (для «Копия» детали). */
    public ColorPlan copy() {
        ColorPlan c = new ColorPlan();
        for (Group g : groups) { Group n = new Group(); n.rgb = g.rgb; n.amount = g.amount; n.ext = g.ext; c.groups.add(n); }
        c.partGroup = partGroup; c.triGroup = triGroup; c.total = total; c.spec = spec; c.band = band;
        return c;
    }

    static double[] rgb(int c) { return new double[]{(c >> 16) & 255, (c >> 8) & 255, c & 255}; }

    static double dist(double[] a, double[] b) { double r = a[0] - b[0], g = a[1] - b[1], bl = a[2] - b[2]; return 0.3 * r * r + 0.59 * g * g + 0.11 * bl * bl; }

    static int nearest(double[] x, double[][] c) {
        int b = 0;
        for (int j = 1; j < c.length; j++) if (dist(x, c[j]) < dist(x, c[b])) b = j;
        return b;
    }

    /** Части для движка: тело — головкой основного цвета, остальные цвета — режущими оболочками. placed — части уже на столе. */
    public List<SliceJob.Part> sliceParts(List<MeshIO.Mesh> placed) {
        List<SliceJob.Part> out = new ArrayList<>();
        MeshIO.Mesh[] band = new MeshIO.Mesh[12];                   // спектрум: одна оболочка на (глубина, головка) для всех частей
        for (int pi = 0; pi < placed.size(); pi++) {
            MeshIO.Mesh m = placed.get(pi);
            int body = groups.get(partGroup[pi]).ext;
            out.add(new SliceJob.Part(m, body));
            if (spec != null && spec[pi] != null) {                 // спектрум: снаружи → внутрь три слоя по BAND, каждая головка — своей оболочкой
                int[] sp = spec[pi];
                for (int k = 0; k < 3; k++) for (int e = 0; e < 4; e++) {
                    if (e == body) continue;                         // тело и так этой головкой
                    boolean[] sel = new boolean[sp.length];
                    int n = 0;
                    for (int i = 0; i < sp.length; i++) if (sp[i] >= 0 && ((sp[i] >> (2 * k)) & 3) == e) { sel[i] = true; n++; }
                    if (n == 0) continue;
                    MeshIO.Mesh sh = shell(m, sel, k * this.band, (k + 1) * this.band);
                    if (sh.t.length == 0) continue;
                    band[k * 4 + e] = join(band[k * 4 + e], sh);
                }
                continue;
            }
            int[] tg = triGroup[pi];
            if (tg == null) continue;
            for (int e = 0; e < 4; e++) {
                if (e == body) continue;
                boolean[] sel = new boolean[tg.length];
                int n = 0;
                for (int i = 0; i < tg.length; i++) if (groups.get(tg[i]).ext == e) { sel[i] = true; n++; }
                if (n == 0) continue;
                MeshIO.Mesh sh = shell(m, sel, depthFor(m));
                if (sh.t.length == 0) continue;
                SliceJob.Part sp = new SliceJob.Part(sh, e);
                sp.cutting = true;
                out.add(sp);
            }
        }
        for (int b = 0; b < band.length; b++) if (band[b] != null) {
            SliceJob.Part sp = new SliceJob.Part(band[b], b & 3);
            sp.cutting = true;
            out.add(sp);
        }
        return out;
    }

    static MeshIO.Mesh join(MeshIO.Mesh a, MeshIO.Mesh b) {
        if (a == null) { b.name = "спектрум"; return b; }
        int nv = a.v.length / 3;
        float[] v = Arrays.copyOf(a.v, a.v.length + b.v.length);
        System.arraycopy(b.v, 0, v, a.v.length, b.v.length);
        int[] t = Arrays.copyOf(a.t, a.t.length + b.t.length);
        for (int i = 0; i < b.t.length; i++) t[a.t.length + i] = b.t[i] + nv;
        a.v = v; a.t = t;
        return a;
    }

    /** Толщина цветного слоя по размеру детали. */
    static double depthFor(MeshIO.Mesh m) {
        float[] v = m.v; double[] lo = {1e9, 1e9, 1e9}, hi = {-1e9, -1e9, -1e9};
        for (int i = 0; i < v.length; i++) { lo[i % 3] = Math.min(lo[i % 3], v[i]); hi[i % 3] = Math.max(hi[i % 3], v[i]); }
        double height = hi[2] - lo[2];                     // по высоте: стол с рядом мелких фигурок тоже мелкий
        return height < SMALL ? DEPTH_SMALL : DEPTH;
    }

    /** Замкнутая оболочка под выбранными треугольниками: наружу на 0,05 мм, внутрь на depth, по краю — стенки. */
    static MeshIO.Mesh shell(MeshIO.Mesh m, boolean[] sel, double depth) { return shell(m, sel, 0, depth); }

    /** Слой под поверхностью от d0 до d1 мм вглубь (d0 = 0 — с запасом 0,05 мм наружу). */
    static MeshIO.Mesh shell(MeshIO.Mesh m, boolean[] sel, double d0, double depth) {
        double out0 = d0 <= 0 ? 0.05 : -d0;
        float[] v = m.v;
        int nv = v.length / 3;
        // сварка совпадающих вершин (STL и многие 3MF хранят вершины у каждого треугольника отдельно)
        int[] weld = Topo.weld(v);
        int nw = weld[weld.length - 1];
        double[] pos = new double[nw * 3], nrm = new double[nw * 3];
        for (int i = 0; i < nv; i++) { int w = weld[i]; pos[w * 3] = v[i * 3]; pos[w * 3 + 1] = v[i * 3 + 1]; pos[w * 3 + 2] = v[i * 3 + 2]; }
        int[] t = m.t;
        for (int i = 0; i < t.length; i += 3) {                       // нормали вершин по всей детали (с весом площади)
            int a = weld[t[i]], b = weld[t[i + 1]], c = weld[t[i + 2]];
            double ux = pos[b * 3] - pos[a * 3], uy = pos[b * 3 + 1] - pos[a * 3 + 1], uz = pos[b * 3 + 2] - pos[a * 3 + 2];
            double wx = pos[c * 3] - pos[a * 3], wy = pos[c * 3 + 1] - pos[a * 3 + 1], wz = pos[c * 3 + 2] - pos[a * 3 + 2];
            double nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx;
            for (int q : new int[]{a, b, c}) { nrm[q * 3] += nx; nrm[q * 3 + 1] += ny; nrm[q * 3 + 2] += nz; }
        }
        int[] map = new int[nw];
        Arrays.fill(map, -1);
        MeshIO.FloatList ov = new MeshIO.FloatList();
        MeshIO.IntList ot = new MeshIO.IntList();
        Map<Long, int[]> edges = new HashMap<>();
        for (int i = 0; i < t.length; i += 3) {
            if (!sel[i / 3]) continue;
            int[] w = {weld[t[i]], weld[t[i + 1]], weld[t[i + 2]]};
            if (w[0] == w[1] || w[1] == w[2] || w[0] == w[2]) continue;
            for (int q : w) if (map[q] < 0) {
                double l = Math.sqrt(nrm[q * 3] * nrm[q * 3] + nrm[q * 3 + 1] * nrm[q * 3 + 1] + nrm[q * 3 + 2] * nrm[q * 3 + 2]);
                double nx = l > 0 ? nrm[q * 3] / l : 0, ny = l > 0 ? nrm[q * 3 + 1] / l : 0, nz = l > 0 ? nrm[q * 3 + 2] / l : 0;
                map[q] = ov.size() / 6;
                ov.add((float) (pos[q * 3] + nx * out0)); ov.add((float) (pos[q * 3 + 1] + ny * out0)); ov.add((float) (pos[q * 3 + 2] + nz * out0));
                ov.add((float) (pos[q * 3] - nx * depth)); ov.add((float) (pos[q * 3 + 1] - ny * depth)); ov.add((float) (pos[q * 3 + 2] - nz * depth));
            }
            int a = map[w[0]], b = map[w[1]], c = map[w[2]];
            ot.add(2 * a); ot.add(2 * b); ot.add(2 * c);                    // снаружи
            ot.add(2 * a + 1); ot.add(2 * c + 1); ot.add(2 * b + 1);        // внутри (обратный обход)
            int[][] es = {{w[0], w[1]}, {w[1], w[2]}, {w[2], w[0]}};
            for (int[] e : es) {
                long k = Math.min(e[0], e[1]) * (long) nw + Math.max(e[0], e[1]);
                int[] prev = edges.get(k);
                if (prev == null) edges.put(k, new int[]{e[0], e[1], 1}); else prev[2]++;
            }
        }
        for (int[] e : edges.values()) {                              // край окрашенной области — боковая стенка
            if (e[2] != 1) continue;
            int a = map[e[0]], b = map[e[1]];
            ot.add(2 * b); ot.add(2 * a); ot.add(2 * a + 1);
            ot.add(2 * b); ot.add(2 * a + 1); ot.add(2 * b + 1);
        }
        // вершины лежат парами (наружная, внутренняя) → индексы 2a и 2a+1
        MeshIO.Mesh r = new MeshIO.Mesh();
        r.v = ov.toArray();
        r.t = ot.toArray();
        r.name = m.name + " цвет";
        return r;
    }
}
