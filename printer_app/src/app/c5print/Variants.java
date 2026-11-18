package app.c5print;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * «🎨 Варианты» покраски одной детали: как в модели, элементы целиком (доводка), фон + рельеф, контур рельефа,
 * фон + рельеф + контур. Каждый вариант — свои массивы цветов треугольников (исходная деталь не трогается)
 * и картинка-миниатюра. Без Android.
 */
public final class Variants {
    public static final class V {
        public String name, note;
        public int[][] tc;           // цвета треугольников по частям
        public int[] px;             // миниатюра w×h
    }

    /** Покраска как есть (у части без раскраски — цвет её группы). */
    static int[][] base(Item it) {
        int[][] r = new int[it.parts.size()][];
        for (int p = 0; p < r.length; p++) {
            MeshIO.Mesh m = it.parts.get(p);
            if (m.tc != null) r[p] = m.tc.clone();
            else { r[p] = new int[m.tris()]; Arrays.fill(r[p], it.plan.groups.get(it.plan.partGroup[p]).rgb | 0xFF000000); }
        }
        return r;
    }

    /** palette — цвета пластика в соплах (0 — пусто): ими дополняются недостающие цвета. */
    public static List<V> build(Item it, int[] palette) {
        List<V> out = new ArrayList<>();
        int np = it.parts.size();
        int[][] b0 = base(it);
        V as = new V(); as.name = "Сейчас"; as.note = "как на столе"; as.tc = b0; out.add(as);
        if (it.rawParts != null && it.rawParts.size() == np) {          // как пришло из файла, без фильтра
            V raw = new V(); raw.name = "Без фильтра"; raw.note = "сырые цвета файла"; raw.tc = new int[np][];
            boolean ok = true;
            for (int p = 0; p < np && ok; p++) {
                MeshIO.Mesh m = it.parts.get(p);
                int[] rt = it.rawParts.get(p).tc;
                if (rt == null) { raw.tc[p] = b0[p]; continue; }
                raw.tc[p] = new int[m.tris()];
                for (int i = 0; i < m.tris(); i++) { int o = m.orig == null ? i : m.orig[i]; if (o >= rt.length) { ok = false; break; } raw.tc[p][i] = rt[o]; }
            }
            if (ok) out.add(raw);
        }

        // элементы целиком — доводка на копиях
        List<MeshIO.Mesh> cp = new ArrayList<>();
        for (int p = 0; p < np; p++) {
            MeshIO.Mesh m = it.parts.get(p), c = new MeshIO.Mesh();
            c.v = m.v; c.t = m.t; c.tc = b0[p].clone(); c.name = m.name; c.group = m.group;
            cp.add(c);
        }
        int n = Painter.refine(cp, 3);
        V rf = new V(); rf.name = "Чисто, крупно"; rf.note = n == 0 ? "уже ровно" : "без мелких пятен"; rf.tc = new int[np][];
        for (int p = 0; p < np; p++) rf.tc[p] = cp.get(p).tc;
        out.add(rf);

        // фон и рельеф: части поверхности между изломами. Если в модели уже 2+ цвета — часть берёт свой преобладающий
        // цвет (фон или рельеф); если цвет один — фон = крупные части (от 40% самой большой) и плоские крышки
        int[][] src = rf.tc;                                        // цвета после доводки — без шума
        Topo[] tp = new Topo[np];
        boolean[][] wall = new boolean[np][];
        boolean[][] big = new boolean[np][];
        int[][] segs = new int[np][];
        boolean[][] cap = new boolean[np][];
        double total = 0;
        for (int p = 0; p < np; p++) { tp[p] = new Topo(it.parts.get(p), 35); for (double a : tp[p].area) total += a; }
        java.util.Map<Integer, Double> colArea = new java.util.HashMap<>();
        for (int p = 0; p < np; p++) for (int i = 0; i < tp[p].nt; i++) colArea.merge(src[p][i], tp[p].area[i], Double::sum);
        int bgGuess = top(colArea, 0, 0xFF808080), relGuess = top(colArea, bgGuess, bgGuess);
        colArea.clear();
        boolean[][] capBg = new boolean[np][];
        double largest = 0;
        List<double[]> segAreas = new ArrayList<>();
        for (int p = 0; p < np; p++) {
            Topo t = tp[p];
            wall[p] = t.walls(12);
            segs[p] = t.segmentsSoft(12);
            int ns = 0;
            for (int s : segs[p]) ns = Math.max(ns, s + 1);
            double[] sa = new double[ns];
            for (int i = 0; i < t.nt; i++) { sa[segs[p][i]] += t.area[i]; if (!wall[p][i]) colArea.merge(src[p][i], t.area[i], Double::sum); }
            for (double x : sa) largest = Math.max(largest, x);
            segAreas.add(sa);
            // плоские крышки из одних «стенок» (веер треугольников у края) — свои части по рёбрам без излома
            cap[p] = new boolean[t.nt];
            capBg[p] = new boolean[t.nt];
            Topo t12 = new Topo(it.parts.get(p), 12);
            boolean[] seen = new boolean[t.nt];
            int[] stack = new int[t.nt];
            for (int s0 = 0; s0 < t.nt; s0++) {
                if (!wall[p][s0] || seen[s0]) continue;
                int sp = 0; double ar = 0;
                stack[sp++] = s0; seen[s0] = true;
                List<Integer> comp = new ArrayList<>();
                while (sp > 0) {
                    int q = stack[--sp];
                    comp.add(q); ar += t.area[q];
                    for (int e = 0; e < 3; e++) {
                        int u = t12.nb[q * 3 + e];
                        if (u >= 0 && wall[p][u] && !seen[u] && !t12.crease[q * 3 + e]) { seen[u] = true; stack[sp++] = u; }
                    }
                }
                if (ar >= total * 0.05) {                       // крышка целиком — по преобладающему цвету
                    double toBg = 0, toRel = 0;
                    for (int q : comp) if (Colors.dist(src[p][q], bgGuess) <= Colors.dist(src[p][q], relGuess)) toBg += t.area[q]; else toRel += t.area[q];
                    for (int q : comp) { cap[p][q] = true; capBg[p][q] = toBg >= toRel; }
                }
            }
        }
        int bg = top(colArea, 0, 0xFF808080);
        int rel0 = top(colArea, bg, 0);
        boolean multi = rel0 != 0 && colArea.get(rel0) >= total * 0.01;
        java.util.Map<Integer, Double> relArea = new java.util.HashMap<>();
        for (int p = 0; p < np; p++) {
            Topo t = tp[p];
            double[] sa = segAreas.get(p);
            boolean[] segBg = new boolean[sa.length];
            if (multi) {                                            // преобладающий цвет части: ближе к фону или к рельефу
                double[] onBg = new double[sa.length], onRel = new double[sa.length];
                for (int i = 0; i < t.nt; i++) {
                    int c = src[p][i];
                    if (Colors.dist(c, bg) <= Colors.dist(c, rel0)) onBg[segs[p][i]] += t.area[i]; else onRel[segs[p][i]] += t.area[i];
                }
                for (int s = 0; s < sa.length; s++) segBg[s] = onBg[s] >= onRel[s];
            } else for (int s = 0; s < sa.length; s++) segBg[s] = sa[s] >= largest * 0.4;
            big[p] = new boolean[t.nt];
            for (int i = 0; i < t.nt; i++) {
                big[p][i] = cap[p][i] && (!multi || capBg[p][i]) || !cap[p][i] && segBg[segs[p][i]];
                if (!big[p][i] && !wall[p][i]) relArea.merge(src[p][i], t.area[i], Double::sum);
            }
        }
        int rel = multi ? rel0 : top(relArea, bg, 0);
        if (rel == 0) rel = contrast(bg, palette, 0, 0xFFD4AF37);
        int line = contrast(bg, palette, rel, rel == 0xFF202020 ? 0xFFD4AF37 : 0xFF202020);
        boolean anyRelief = !relArea.isEmpty();

        V two = new V(); two.name = "Фон + рельеф"; two.note = "2 цвета"; two.tc = new int[np][];
        V cont = new V(); cont.name = "Контур"; cont.note = "края рельефа"; cont.tc = new int[np][];
        V three = new V(); three.name = "Рельеф + контур"; three.note = "3 цвета"; three.tc = new int[np][];
        for (int p = 0; p < np; p++) {
            int nt = tp[p].nt;
            two.tc[p] = new int[nt]; cont.tc[p] = new int[nt]; three.tc[p] = new int[nt];
            for (int i = 0; i < nt; i++) {
                boolean w = wall[p][i] && !big[p][i] || wall[p][i] && nearSmall(tp[p], big[p], i);
                two.tc[p][i] = big[p][i] && !w ? bg : rel;
                cont.tc[p][i] = w ? rel : bg;
                three.tc[p][i] = w ? line : big[p][i] ? bg : rel;
            }
        }
        if (anyRelief) { out.add(two); out.add(cont); out.add(three); }
        else { two.note = "рельеф не найден"; out.add(two); }
        return out;
    }

    static boolean nearSmall(Topo t, boolean[] big, int i) {
        for (int e = 0; e < 3; e++) { int u = t.nb[i * 3 + e]; if (u >= 0 && !big[u]) return true; }
        return false;
    }

    static int top(java.util.Map<Integer, Double> m, int not, int def) {
        int best = def; double ba = -1;
        for (java.util.Map.Entry<Integer, Double> e : m.entrySet())
            if (e.getKey() != not && e.getValue() > ba) { ba = e.getValue(); best = e.getKey(); }
        return best;
    }

    /** Цвет пластика из сопел, самый непохожий на фон (и не not); нет пластика — def. */
    static int contrast(int bg, int[] palette, int not, int def) {
        int best = 0; double bd = -1;
        if (palette != null) for (int c : palette) {
            if (c == 0 || (c | 0xFF000000) == (bg | 0xFF000000) || (c | 0xFF000000) == (not | 0xFF000000)) continue;
            double d = Colors.dist(c, bg);
            if (d > bd) { bd = d; best = c | 0xFF000000; }
        }
        return best != 0 ? best : def;
    }

    /** Миниатюра детали в цветах tc (по упрощённой сетке показа), вид az/el как на столе. */
    public static int[] render(Item it, int[][] tc, int w, int h, double az, double el, int bgc) {
        int[] px = new int[w * h];
        Arrays.fill(px, bgc);
        if (it.pv == null || it.pt == null) return px;
        float[] zb = new float[w * h];
        Arrays.fill(zb, -Float.MAX_VALUE);
        float[] v = it.pv;
        double x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, z1 = 0;
        for (int i = 0; i < v.length; i += 3) { x0 = Math.min(x0, v[i]); x1 = Math.max(x1, v[i]); y0 = Math.min(y0, v[i + 1]); y1 = Math.max(y1, v[i + 1]); z1 = Math.max(z1, v[i + 2]); }
        double ca = Math.cos(Math.toRadians(az)), sa = Math.sin(Math.toRadians(az)), ce = Math.cos(Math.toRadians(el)), se = Math.sin(Math.toRadians(el));
        double cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, rad = Math.max(1, Math.hypot(x1 - x0, y1 - y0) / 2);
        double sc = Math.min(w / (2.1 * rad), h / (z1 * ce + 2 * rad * se + 1) * 0.92);
        double ox = w / 2.0, oy = h / 2.0 + (z1 * ce - 2 * rad * se * 0) * sc / 2;
        int nv = v.length / 3;
        float[] sx = new float[nv], sy = new float[nv], sd = new float[nv];
        for (int i = 0; i < nv; i++) {
            double ax = v[i * 3] - cx, ay = v[i * 3 + 1] - cy, z = v[i * 3 + 2];
            double a1 = ca * ax + sa * ay, a2 = -sa * ax + ca * ay;
            sx[i] = (float) (ox + sc * a1); sy[i] = (float) (oy - sc * (a2 * se + z * ce)); sd[i] = (float) (-a2 * ce + z * se);
        }
        double lx = -0.45, ly = 0.65, lz = 0.62;
        int[] t = it.pt;
        for (int k = 0; k < t.length / 3; k++) {
            int a = t[k * 3], b = t[k * 3 + 1], c = t[k * 3 + 2];
            double ux = v[b * 3] - v[a * 3], uy = v[b * 3 + 1] - v[a * 3 + 1], uz = v[b * 3 + 2] - v[a * 3 + 2];
            double wx = v[c * 3] - v[a * 3], wy = v[c * 3 + 1] - v[a * 3 + 1], wz = v[c * 3 + 2] - v[a * 3 + 2];
            double nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx, nl = Math.sqrt(nx * nx + ny * ny + nz * nz);
            if (nl == 0) continue;
            nx /= nl; ny /= nl; nz /= nl;
            double n1 = ca * nx + sa * ny, n2 = -sa * nx + ca * ny;                  // в осях экрана
            double toward = -n2 * ce + nz * se, up = n2 * se + nz * ce;
            if (toward < -0.05) continue;                                              // задняя сторона
            double lam = Math.max(0, n1 * lx + up * ly + toward * lz);
            int col = 0xFF808080;
            if (it.pk != null && k < it.pk.length) {
                int[] pc = tc[it.ppart[k]];
                if (it.pk[k] < pc.length) col = pc[it.pk[k]];
            }
            double shade = 0.3 + 0.7 * lam;
            int cc = 0xFF000000 | (int) Math.min(255, ((col >> 16) & 255) * shade + 10) << 16 | (int) Math.min(255, ((col >> 8) & 255) * shade + 10) << 8 | (int) Math.min(255, (col & 255) * shade + 10);
            tri(px, zb, w, h, sx[a], sy[a], sd[a], sx[b], sy[b], sd[b], sx[c], sy[c], sd[c], cc);
        }
        return px;
    }

    static void tri(int[] px, float[] zb, int w, int h, float ax, float ay, float ad, float bx, float by, float bd, float cx, float cy, float cd, int col) {
        int minX = Math.max(0, (int) Math.floor(Math.min(ax, Math.min(bx, cx)))), maxX = Math.min(w - 1, (int) Math.ceil(Math.max(ax, Math.max(bx, cx))));
        int minY = Math.max(0, (int) Math.floor(Math.min(ay, Math.min(by, cy)))), maxY = Math.min(h - 1, (int) Math.ceil(Math.max(ay, Math.max(by, cy))));
        float area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax);
        if (Math.abs(area) < 1e-6f) {                                                  // крошечный — точкой
            int X = Math.round(ax), Y = Math.round(ay);
            if (X >= 0 && Y >= 0 && X < w && Y < h && ad > zb[Y * w + X]) { zb[Y * w + X] = ad; px[Y * w + X] = col; }
            return;
        }
        for (int y = minY; y <= maxY; y++) for (int x = minX; x <= maxX; x++) {
            float qx = x + 0.5f, qy = y + 0.5f;
            float w0 = ((bx - qx) * (cy - qy) - (by - qy) * (cx - qx)) / area;
            float w1 = ((cx - qx) * (ay - qy) - (cy - qy) * (ax - qx)) / area;
            float w2 = 1 - w0 - w1;
            if (w0 < -0.01f || w1 < -0.01f || w2 < -0.01f) continue;
            float d = w0 * ad + w1 * bd + w2 * cd;
            int q = y * w + x;
            if (d > zb[q]) { zb[q] = d; px[q] = col; }
        }
    }
}
