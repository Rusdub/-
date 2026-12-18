package app.c5print;

import java.io.BufferedWriter;
import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStreamWriter;
import java.nio.charset.StandardCharsets;
import java.util.Locale;

import org.json.JSONObject;

/**
 * «Плетёная» печать: G-code пишется сразу, без нарезчика. Стенка — одна непрерывная спираль (как режим вазы),
 * но сопло идёт волной внутрь-наружу. Волн на оборот — N + ½, поэтому соседние витки в противофазе:
 * нити перекрещиваются и сплавляются в точках пересечения — получается сетка-«вязание», которая не разваливается.
 */
public class Woven {
    public static final String[] MODES = {"🧶 Плетение", "🔮 Бисер", "💧 Капли столбиками", "🌸 Бисер узором", "🔮 Бисер с диагоналями", "🧵 Тканьё волной (полосы)", "⭐ Звёздное плетение", "🕸 Ажурная сетка", "🎄 Рёбра (ёлка)", "💠 Ромбы: дуги и петли", "🔵 Утолщения столбиками", "🖼 Рисунок рельефом", "⭐ Звезда плоскими слоями", "🌀 Петли-пружинка", "🧶 Вязка (V-петли)", "🔴 Мини-бисер (цельный)", "🪑 Ротанг (венское плетение)"};
    public static final String[] SHAPES = {"Тыквы (2 шара)", "Ваза", "Шар", "Чаша", "Цилиндр", "Двойная ваза", "Амфора", "Волчок", "📷 По фото", "Плафон 3 яруса", "Ярусы-диски", "Конус (ёлка)", "Квадрат скруглённый", "📦 По модели", "НЛО (как на видео)"};
    /** Пропорции образца: высота / наибольший диаметр (0 — любая). */
    /** Описание каждой техники для экрана «Виды печати»: что получается и как сопло это делает. */
    public static final String[] INFO = {
        "Нить идёт по кругу волной внутрь-наружу, соседние витки — в противофазе. Получаются петли как у корзины. Прочно.",
        "Сопло останавливается и выдавливает каплю; ряды капель со сдвигом на полкапли — как бисер. Прочно, медленно.",
        "Капли ставятся друг на друга столбиками — ажурная стенка. Красиво, но на большом размере хрупко.",
        "Бисер, где цвет капли задаёт рисунок (ромбы, цветы) из 2–4 слотов.",
        "Это БИСЕР (капли), не нить: фон одним цветом, а пояса с цветными диагоналями, как узор тканья. Настоящее тканьё нитью — «🧵 Тканьё волной».",
        "Как на видео «tejido»: сплошная нить волной вверх-вниз, полосы цветов по виткам. Самая прочная из узорных. Подходит для своей модели.",
        "Как у Rhino-вазы: сечение — звезда на ~80 зубцов, каждые 4 мм полоса повёрнута на ползубца, зубцы соседних полос сцепляются — вид плетения. Полосы цветов через 4 мм.",
        "Сквозная ромбовая сетка: ряды идут волной вверх-вниз и касаются друг друга только в узлах — остаются ромбовые просветы. Лёгкая ажурная чаша.",
        "Сечение-звезда с длинными рёбрами, рёбра закручиваются по высоте — как красная ёлка. Лучше на конусе.",
        "Два масштаба рельефа: крупные дуги очерчивают выпуклые ромбы, по всей стенке — мелкие петли.",
        "Непланарно: на каждом витке ~47 утолщений, сопло приподнимается и выдавливает больше — утолщения складываются в рельефные столбики.",
        "Ваш рисунок (фото, картинка) выдавливается рельефом на стенке, как вязаная ёлка и зайцы: тёмное — выпуклое. Светится на просвет.",
        "Звёздное плетение ровными плоскими слоями 0,3 мм: зубцы чёткие, как шестерёнка, полосы цвета через 4 мм со сдвигом. По желанию — бусины на зубцах и гладкая стенка изнутри (в разы крепче, внутри ровно).",
        "Непланарно, как на видео: сопло идёт по кругу и на каждом шаге поднимается и отходит назад — нить ложится стоячими петлями-пружинками, ряды петель опираются друг на друга. Изнутри гладкая стенка держит форму.",
        "Как вязаное спицами: снаружи столбики петель «V», одна непрерывная нить спиралью, изнутри гладкая стенка — крепко. Полосы цветов через выбранную высоту.",
        "Мелкие капли ~1,8 мм плотной шахматкой, как на видео с красной чашей. Изнутри каждый ряд держит сплошная тонкая стенка: капли вплавляются в неё — изделие цельное и не ломается по каплям. Один цвет, PETG даёт блеск."
    ,
        "Как плетёная мебель: ажурное дно и борт с восьмиугольными дырочками — нити в 4 направлениях (вдоль, поперёк, две диагонали). Низ и верх борта — сплошной обод; со 2-м слотом обод другим цветом (как коричневый край у ротанга). Хорошо для подносов, корзинок, кашпо."
    };
    public static final int[] MODE_SHAPE = {0, 2, 3, 1, 5, 6, 1, 3, 11, 4, 2, 4, 6, 4, 1, 4, 4};       // форма-образец для превью каждой техники
    public static final double[] ASPECT = {1.2, 1.3, 1.0, 0.8, 0, 1.5, 1.205, 0.82, 0, 1.1, 0.62, 1.8, 1.0, 0, 0.8};
    // силуэт амфоры снят с вашей картинки: 41 точка снизу вверх, ширина к наибольшей
    static final double[] AMFORA = {0.60, 0.611, 0.513, 0.493, 0.539, 0.585, 0.631, 0.675, 0.712, 0.749, 0.783, 0.814, 0.84, 0.863, 0.885, 0.907,
            0.928, 0.945, 0.96, 0.975, 0.985, 0.992, 0.998, 0.999, 0.995, 0.986, 0.975, 0.958, 0.934, 0.906, 0.451, 0.42, 0.417, 0.421, 0.432,
            0.451, 0.47, 0.49, 0.51, 0.525, 0.535};
    // волчок с видео: узкий низ, конус к острому «экватору» на середине, конус к горлу
    static final double[] VOLCHOK = {0.44, 0.42, 0.42, 0.43, 0.44, 0.45, 0.46, 0.47, 0.48, 0.49, 0.50, 0.50, 0.54, 0.61, 0.68, 0.75, 0.82, 0.89, 0.95, 0.99,
            1.0, 1.0, 0.98, 0.94, 0.90, 0.86, 0.82, 0.78, 0.74, 0.70, 0.66, 0.62, 0.58, 0.54, 0.50, 0.46, 0.44, 0.43, 0.42, 0.42, 0.43};

    static double table(double[] a, double t) {
        double f = Math.max(0, Math.min(1, t)) * (a.length - 1);
        int i = (int) Math.min(a.length - 2, Math.floor(f));
        return a[i] + (a[i + 1] - a[i]) * (f - i);
    }

    /**
     * Силуэт вазы по фото на однотонном фоне: фон — по углам; в каждой строке — сплошной участок через центр.
     * Возвращает {высота/диаметр, 41 значение ширины снизу вверх} или null.
     */
    public static double[] fromPixels(int[] px, int w, int h) {
        long br = 0, bg = 0, bb = 0; int n = 0;
        for (int y = 0; y < 12; y++) for (int x = 0; x < 12; x++) for (int c : new int[]{px[y * w + x], px[y * w + w - 1 - x]}) { br += (c >> 16) & 255; bg += (c >> 8) & 255; bb += c & 255; n++; }
        int R0 = (int) (br / n), G0 = (int) (bg / n), B0 = (int) (bb / n);
        boolean[] m = new boolean[w * h];
        long sx = 0, cnt = 0;
        for (int i = 0; i < w * h; i++) {
            int c = px[i];
            int d = Math.abs(((c >> 16) & 255) - R0) + Math.abs(((c >> 8) & 255) - G0) + Math.abs((c & 255) - B0);
            if (d > 90) { m[i] = true; sx += i % w; cnt++; }
        }
        if (cnt < 500) return null;
        int cx = (int) (sx / cnt);
        double[] wid = new double[h];
        for (int y = 0; y < h; y++) {
            int o = y * w;
            int c = cx, gap = 0;
            if (!m[o + c]) { int best = -1; for (int dx = 1; dx < w / 6 && best < 0; dx++) { if (c - dx >= 0 && m[o + c - dx]) best = c - dx; else if (c + dx < w && m[o + c + dx]) best = c + dx; } if (best < 0) continue; c = best; }
            int l = c, r = c;
            for (int x = c; x >= 0; x--) { if (m[o + x]) { l = x; gap = 0; } else if (++gap > 6) break; }
            gap = 0;
            for (int x = c; x < w; x++) { if (m[o + x]) { r = x; gap = 0; } else if (++gap > 6) break; }
            wid[y] = r - l;
        }
        double[] med = new double[h];
        for (int y = 0; y < h; y++) {                    // медиана по 15 строкам — убрать ручки, блики, тонкие линии
            double[] win = new double[15]; int k = 0;
            for (int d = -7; d <= 7; d++) win[k++] = wid[Math.max(0, Math.min(h - 1, y + d))];
            java.util.Arrays.sort(win); med[y] = win[7];
        }
        double mx = 0; for (double v : med) mx = Math.max(mx, v);
        int top = -1, bot = -1;
        for (int y = 0; y < h; y++) if (med[y] > mx * 0.15) { if (top < 0) top = y; bot = y; }
        if (top < 0 || bot - top < 20) return null;
        top += 3; bot -= 3;
        double[] out = new double[42];
        out[0] = (bot - top) / mx;
        for (int i = 0; i <= 40; i++) out[i + 1] = med[(int) Math.round(bot - (bot - top) * i / 40.0)] / mx;
        return out;
    }

    public static class Params {
        public int shape = 0;
        public double height = 110, diameter = 90;       // мм
        public int slot = 0;                            // 0..3
        public String mat = "PETG", color = "#C8102E";
        public double amp = 2.4;                        // размах волны, мм (в каждую сторону)
        public double cell = 8.0;                       // длина одной «петли» по окружности, мм
        public double layer = 0.4, width = 0.7;        // высота витка и ширина нити
        public int strong = 1;                          // прочность: 0 обычная, 1 прочнее (горячее, медленнее, обдув слабее, нить толще), 2 + внутренняя гладкая стенка
        public double band = 4.0;                       // высота полосы у «звезды», мм
        public boolean purgeIn = true;                  // прочистка при смене цвета внутрь изделия (в пустоту), а не на край стола
        public boolean smoothIn = false;                // звезда: гладкая стенка изнутри на каждом витке (крепче, внутри ровно)
        public int starBeads = 0;                       // звезда: бусины цветом полосы на кончиках зубцов (0 нет, 1 через зубец, 2 на каждом)
        public double gs = 1;                           // масштаб своей модели
        public float[][] grid;                          // своя модель: радиус [z через 0.5 мм][градус], мм
        public double[] bandTop; public int[] bandSlot;   // пояса модели: верх пояса (мм) и слот
        public float[][] pic;                           // «рисунок рельефом»: яркость 0..1 [строка снизу вверх][столбец]
        public double[] custom;                         // своя форма (по фото): 41 точка ширины снизу вверх
        public double k = 0;                            // размер капли/петли: 0 — авто по размеру изделия, иначе 0.8…1.4
        public boolean calib;                           // тест: 4 пояса по высоте с разной каплей / петлёй
        public static final double[] CAL = {0.8, 0.95, 1.1, 1.25};
        public int mode = 0;                            // 0 плетение, 1 бисер, 2 капли столбиками, 3 бисер узором
        public int[] slots = {0};                       // для узора: какие слоты (первый — фон)
        public String[] mats = {"PETG", "PETG", "PETG", "PETG"}, cols = {"#C8102E", "#FFFFFF", "#F4A7B9", "#7B2D8E"};
    }

    public static class Result {
        public int seconds; public double grams, meters; public int turns, beads, changes; public double[] slotGrams = new double[4]; public String warn = "";
        public double kUsed;
        public float[] prev = new float[0]; public int prevN;          // предпросмотр сбоку: x, z, слот, 1 — капля / 0 — нить
        public float[] p3 = new float[0]; public int p3N; private int skip = 1, cnt;   // объёмный предпросмотр: x, y, z, слот + 10·капля
        /** Поверхность изделия: внешний радиус и цвет по углу (GT шагов) и высоте (GZ мм) — из всех точек пути, без прореживания. */
        public static final int GT = 360; public static final float GZ = 0.25f;
        public float[] gr = new float[0]; public byte[] gc = new byte[0]; public int gRows; public Object surf;
        private void grid(double x, double y, double z, int slot, boolean bead) {
            double dx = x - 128, dy = y - 128, r = Math.hypot(dx, dy);
            if (r < 1) return;
            int row = (int) (z / GZ);
            if (row < 0 || row >= 4800) return;
            if (row >= gRows) {
                int need = (row + 1) * GT;
                if (need > gr.length) { int cap = Math.max(need, gr.length * 2); gr = java.util.Arrays.copyOf(gr, cap); gc = java.util.Arrays.copyOf(gc, cap); }
                gRows = row + 1;
            }
            double a = Math.atan2(dy, dx);
            int col = (int) Math.floor((a + Math.PI) / (2 * Math.PI) * GT) % GT;
            if (!bead) { int k = row * GT + col; if (r > gr[k]) { gr[k] = (float) r; gc[k] = (byte) slot; } return; }
            double br = 1.3, cw = r * 2 * Math.PI / GT;                   // капля: купол Ø2.6 мм
            int dr = (int) Math.ceil(br / GZ), dc = (int) Math.ceil(br / cw);
            for (int j = -dr; j <= dr; j++) {
                int rr = row + j; if (rr < 0 || rr >= gRows) continue;
                for (int i = -dc; i <= dc; i++) {
                    double d2 = (j * GZ) * (j * GZ) + (i * cw) * (i * cw);
                    if (d2 > br * br) continue;
                    double h = r + 0.9 * Math.sqrt(1 - d2 / (br * br));
                    int k = rr * GT + ((col + i) % GT + GT) % GT;
                    if (h > gr[k]) { gr[k] = (float) h; gc[k] = (byte) slot; }
                }
            }
        }
        void pt(double x, double y, double z, int slot, boolean bead) {
            grid(x, y, z, slot, bead);
            if (cnt++ % skip == 0) {
                if (p3N * 4 + 4 > p3.length) {
                    if (p3N >= 90000) { for (int i = 0; i < p3N / 2; i++) System.arraycopy(p3, i * 8, p3, i * 4, 4); p3N /= 2; skip *= 2; }
                    else p3 = java.util.Arrays.copyOf(p3, Math.max(4096, p3.length * 2));
                }
                if (p3N * 4 + 4 <= p3.length) { p3[p3N * 4] = (float) x; p3[p3N * 4 + 1] = (float) y; p3[p3N * 4 + 2] = (float) z; p3[p3N * 4 + 3] = slot + (bead ? 10 : 0); p3N++; }
            }
            if (y > 128) return;                                       // вид сбоку: только передняя половина
            if (prevN * 4 + 4 > prev.length) { if (prevN > 60000) return; prev = java.util.Arrays.copyOf(prev, Math.max(4096, prev.length * 2)); }
            prev[prevN * 4] = (float) x; prev[prevN * 4 + 1] = (float) z; prev[prevN * 4 + 2] = slot; prev[prevN * 4 + 3] = bead ? 1 : 0; prevN++;
        }
    }

    /** Размер капли/петли под размер изделия: крупное — крупнее капля (прочнее и быстрее), мелкое — мельче. */
    public static double autoK(Params p) {
        double sz = Math.max(p.height, p.diameter);
        return Math.max(1.0, Math.min(1.3, 1.0 + (sz - 60) / 360));
    }

    static int HOT = 0; static double FLOW = 1, SPD = 1; static String FAN = "M106 S255\n";   // настройки прочности текущего расчёта
    /** Сопло для художественной печати: петли и капли висят в воздухе — горячий PETG течёт и тянет нити, поэтому ниже обычного. */
    /** Температура слота с катушкой со склада (Silk PLA и т.п.): середина диапазона производителя −5° — петли и капли висят в воздухе. 0 — нет. */
    static int[] TS = new int[4];
    static int tSlot(Params p, int s) { return s >= 0 && s < 4 && TS[s] > 0 ? TS[s] + HOT : nozzleT(p.mats[s]); }
    static int nozzleT(String mat) { int mi = Materials.index(mat); return ("PETG".equals(mat) ? 232 : Math.max(200, Materials.NOZZLE[mi] - 10)) + HOT; }
    static double density(String mat) { return "PLA".equals(mat) ? 1.24 : "TPU".equals(mat) ? 1.21 : "PETG".equals(mat) ? 1.27 : 1.05; }

    /** Профиль: радиус (доля от максимального) на относительной высоте t ∈ [0,1]. */
    static double profile(int shape, double t) {
        t = Math.max(0, Math.min(1, t));
        switch (shape) {
            case 0: {                                   // как на видео: маленький шар снизу, большой сверху, перехват посередине
                if (t < 0.42) { double s = t / 0.42; return 0.30 + 0.42 * Math.pow(Math.max(0, Math.sin(Math.PI * s)), 0.75); }
                double s = (t - 0.42) / 0.58; return 0.30 + 0.70 * Math.pow(Math.max(0, Math.sin(Math.PI * s)), 0.7) - 0.06 * s;
            }
            case 1: return 0.48 + 0.42 * Math.sin(Math.PI * (0.15 + 0.85 * t)) - 0.12 * t + 0.16 * Math.pow(t, 6);   // ваза с раскрытым горлом
            case 2: return Math.max(0.28, Math.sqrt(Math.max(0, 1 - Math.pow(1.9 * t - 0.95, 2))));
            case 3: return 0.45 + 0.55 * Math.sin(Math.PI / 2 * t);                                                  // чаша, расширяется вверх
            case 5: {                                   // как «тканьё» на видео: нижний шар, перехват, верхний шар, горло
                if (t < 0.46) { double s0 = t / 0.46; return 0.62 + 0.30 * Math.sin(Math.PI * s0) - 0.08 * (1 - s0); }
                if (t < 0.9) { double s0 = (t - 0.46) / 0.44; return 0.62 + 0.38 * Math.sin(Math.PI * s0); }
                return 0.62 - 0.04 * (t - 0.9) / 0.1;
            }
            case 6: return table(AMFORA, t);
            case 7: return table(VOLCHOK, t);
            case 9: { double s0 = t * 3, f0 = s0 - Math.floor(Math.min(2.999, s0)); int tier = (int) Math.min(2, s0);   // три яруса, кверху меньше
                return (0.42 + 0.58 * Math.pow(Math.sin(Math.PI * Math.min(0.97, Math.max(0.03, f0))), 0.6)) * (1 - 0.16 * tier); }
            case 10: { if (t < 0.5) { double s0 = t / 0.5; return 0.3 + 0.7 * Math.pow(Math.sin(Math.PI * (0.06 + 0.88 * s0)), 0.45); }
                double s0 = (t - 0.5) / 0.5; return 0.3 + 0.62 * Math.pow(Math.sin(Math.PI * (0.06 + 0.88 * s0)), 0.45); }
            case 11: return Math.max(0.12, 1 - 0.86 * t);
            case 14: return table(UFO, t);
            default: return 1;
        }
    }

    /** Ваза-«НЛО» с видео nicolassanchezav: прямая ножка, острый край на 54 % высоты, конус к горлу. Снято с кадра. */
    static final double[] UFO = {0.42, 0.415, 0.41, 0.41, 0.415, 0.42, 0.425, 0.43, 0.44, 0.47, 0.52, 0.56, 0.60, 0.67, 0.74, 0.80, 0.86, 0.905, 0.95, 0.975, 1.0,
            0.995, 0.97, 0.94, 0.88, 0.82, 0.76, 0.70, 0.645, 0.59, 0.54, 0.50, 0.46, 0.43, 0.415, 0.405, 0.40, 0.40, 0.40, 0.395, 0.385};
    /** Полосы «НЛО» по рядам звезды снизу вверх (0 фон-жёлтый, 1 красный, 2 синий, 3 зелёный), 48 рядов. */
    static final int[] UFO_BANDS = {0,3,2,1,0,1,2, 0,0,0,0,0,0,0, 3,2,1,2, 0,0,0, 2,3,1,0,2,1,3,2,1, 0,0,0,0,0,0, 2,1,2, 0,0,0, 3,2,1,2,3, 0};

    /** Сечение: у «квадрата» радиус меняется по углу (скруглённый квадрат), у остальных — круг. */
    static double sec(Params p, double a) {
        if (p.shape != 12 || p.grid != null) return 1;
        double c = Math.abs(Math.cos(a)), s = Math.abs(Math.sin(a));
        return 1 / Math.pow(Math.pow(c, 5) + Math.pow(s, 5), 0.2);
    }

    /** Подогнать размер так, чтобы печать уложилась в maxHours (меньше — пропорционально по высоте и ширине). */
    public static Result makeFit(JSONObject pack, Params p, File out, double maxHours) throws Exception {
        Result r = make(pack, p, out);
        for (int it = 0; it < 5 && maxHours > 0 && r.seconds > maxHours * 3600; it++) {
            double f = Math.max(0.6, Math.sqrt(maxHours * 3600 / r.seconds) * 0.98);
            p.height = Math.round(p.height * f); p.diameter = Math.round(p.diameter * f);
            r = make(pack, p, out);
            r.warn = (r.warn.isEmpty() ? "" : r.warn + "\n") + "Уменьшил до " + (int) p.height + "×" + (int) p.diameter + " мм, чтобы уложиться в " + (int) maxHours + " ч.";
        }
        return r;
    }

    public static Result make(JSONObject pack, Params p, File out) throws Exception {
        Result r = new Result();
        double K = p.k > 0 ? p.k : autoK(p);
        r.kUsed = K;
        if (p.grid != null) { float m = 0; for (float[] g : p.grid) for (float v : g) m = Math.max(m, v); p.diameter = 2 * m * p.gs; }
        double R = p.diameter / 2, H = p.height, h = p.layer, w = p.width;
        double area = w * h, fil = Math.PI * 0.875 * 0.875;
        double ePerMm = area / fil * 1.05;
        double cx = 128, cy = 128;
        int mi = Materials.index(p.mat);
        HOT = p.strong > 0 ? 4 : 0; FLOW = p.strong > 0 ? 1.05 : 1; SPD = p.strong > 0 ? 0.85 : 1; FAN = p.strong > 0 ? "M106 S170\n" : "M106 S255\n";
        int nozzle = tSlot(p, p.slot), bed = Materials.BED[mi];
        double dens = "PLA".equals(p.mat) ? 1.24 : "TPU".equals(p.mat) ? 1.21 : "PETG".equals(p.mat) ? 1.27 : 1.05;
        int N = (int) Math.max(8, Math.round(2 * Math.PI * R / (p.cell * K)));
        // профиль в мм с ограничением наклона стенки (~48°): сетка держит нависание, но не горизонталь
        int nz = (int) Math.ceil(H / 0.1) + 2;
        double[] prof = new double[nz];
        if (p.grid != null) { H = p.height = p.grid.length * 0.5 * p.gs; nz = (int) Math.ceil(H / 0.1) + 2; prof = new double[nz]; }
        for (int i = 0; i < nz; i++) prof[i] = p.grid != null ? gmax(p, i * 0.1) : R * (p.shape == 8 && p.custom != null ? table(p.custom, i * 0.1 / H) : profile(p.shape, i * 0.1 / H));
        p.mats[p.slot] = p.mat; p.cols[p.slot] = p.color;
        if (p.slots == null || p.slots.length == 0 || p.mode < 3) p.slots = new int[]{p.slot};
        double kk = (p.mode == 0 ? 1.1 : p.mode == 5 ? 1.7 : p.mode == 2 || p.mode == 10 ? 0.6 : p.mode == 7 ? 0.8 : p.mode == 6 || p.mode == 12 ? 1.4 : p.mode >= 6 ? 1.0 : 0.5) * 0.1, changed = 0;
        // только «срезаем» внутрь: расширение вверх — не круче предела (снизу вверх), сужение вверх — тоже (сверху вниз);
        // так горло и края остаются на месте, а слишком плоские плечи начинаются чуть раньше
        double[] orig = prof.clone();
        for (int i = 1; i < nz; i++) prof[i] = Math.min(prof[i], prof[i - 1] + kk);
        for (int i = nz - 2; i >= 0; i--) prof[i] = Math.min(prof[i], prof[i + 1] + kk);
        for (int i = 0; i < nz; i++) changed = Math.max(changed, orig[i] - prof[i]);
        if (changed > 0.08 * R) r.warn = "Где стенка слишком пологая (плечи, «экватор»), срезал её до печатного наклона — смотрите предпросмотр. Ближе к образцу — выше ваза или «🧵 Тканьё волной» (держит до 60°).";

        String pa = String.valueOf(pack.getJSONObject("pa").opt(p.mat) == null ? 0.03 : pack.getJSONObject("pa").get(p.mat));
        String start = pack.getString("start")
                .replace("{pa}", pa)
                .replace("{material_bed_temperature_layer_0}", String.valueOf(bed))
                .replace("{material_print_temperature_layer_0, initial_extruder_nr}", String.valueOf(nozzle))
                .replace("{initial_extruder_nr}", String.valueOf(p.slot));

        StringBuilder body = new StringBuilder(1 << 20);
        double[] st = new double[9];                     // длина пути, длина пластика, время, последний F, слот, пластик по слотам
        st[4] = p.slot;
        for (int k = 1; k < p.slots.length; k++) body.append("M104 S").append(tSlot(p, p.slots[k]) - 40).append(" T").append(p.slots[k]).append('\n');
        double[] pos = {cx, cy, 0};
        int layerNo = 0;
        // --- дно: 3 сплошных слоя концентрическими кругами
        double r0 = prof[0];
        int baseLayers = p.mode == 16 ? 0 : 3;                  // ротанг: дно — своя ажурная сетка
        for (int L = 0; L < baseLayers; L++) {
            double z = h * (L + 1) + (L == 0 ? -0.04 : 0);
            body.append(";LAYER:").append(layerNo++).append('\n');body.append(";TIME_ELAPSED:").append(String.format(Locale.ROOT, "%.1f", st[2])).append('\n');
            if (L == 1) body.append("M106 S").append("PETG".equals(p.mat) ? 120 : 200).append('\n');
            double sp = L == 0 ? 20 : 35;
            boolean first = true;
            for (double rr = r0 - w / 2; rr > w * 0.6; rr -= w * 0.95) {
                int seg = Math.max(24, (int) (2 * Math.PI * rr / 1.2));
                for (int k = 0; k <= seg; k++) {
                    double a = 2 * Math.PI * k / seg, q = p.grid == null ? rr * sec(p, a) : rr / r0 * gr(p, 0, a);
                    double x = cx + q * Math.cos(a), y = cy + q * Math.sin(a);
                    if (first) { travel(body, st, pos, x, y, z); first = false; }
                    else { extrude(body, st, pos, x, y, z, ePerMm * (L == 0 ? 1.15 : 1.0), sp); if (L == baseLayers - 1 && k % 3 == 0) r.pt(x, y, z, p.slot, false); }
                }
            }
        }
        double z0 = h * baseLayers;
        if (p.mode == 16) rotang(body, st, pos, p, prof, H, pack, r);
        else if (p.mode == 5) wave(body, st, pos, p, prof, z0, H, pack, r, K, fil);
        else if (p.mode >= 6 && p.mode != 15) art(body, st, pos, p, prof, z0, H, pack, r, K, fil);
        else if (p.mode != 0) beads(body, st, pos, p, prof, z0, H, pack, r, K);
        else {
        // --- стенка: одна спираль, волна с N + ½ периодами на оборот
        int turns = (int) Math.ceil((H - z0) / h);
        r.turns = turns;
        int segPerTurn = (int) Math.max(120, (N + 0.5) * 14);
        double wallSpeed = "PETG".equals(p.mat) ? 22 : 28;
        boolean firstW = true;
        for (int tn = 0; tn < turns; tn++) {
            body.append(";LAYER:").append(layerNo++).append('\n');body.append(";TIME_ELAPSED:").append(String.format(Locale.ROOT, "%.1f", st[2])).append('\n');
            for (int k = 0; k < segPerTurn; k++) {
                double f = tn + (double) k / segPerTurn;               // сколько оборотов пройдено
                double z = z0 + f * h;
                if (z > H) break;
                double a = 2 * Math.PI * f;
                double ramp = Math.min(1, Math.min(f / 1.5, (H - z) / (1.5 * h)));   // плавно с дна и к верхнему краю
                double amp = K / 1.0 * (p.calib ? p.amp * Params.CAL[Math.min(3, (int) (4 * (z - z0) / (H - z0)))] : p.amp);
                double rr = prof[Math.min(nz - 1, (int) (z / 0.1))] + amp * Math.max(0, ramp) * Math.sin((N + 0.5) * a);
                double x = cx + rr * Math.cos(a), y = cy + rr * Math.sin(a);
                if (firstW) { travel(body, st, pos, x, y, z); firstW = false; continue; }
                extrude(body, st, pos, x, y, z, ePerMm, tn < 2 ? 15 : wallSpeed);
                r.pt(x, y, z, p.slot, false);
            }
            if (tn == 2) body.append(FAN);
        }
        }
        r.meters = st[1] / 1000;
        r.grams = 0;
        for (int e = 0; e < 4; e++) { r.slotGrams[e] = st[5 + e] * fil / 1000 * density(p.mats[e]); r.grams += r.slotGrams[e]; }
        r.seconds = (int) (st[2] + 240);
        int hh = r.seconds / 3600, mm = r.seconds % 3600 / 60, ss = r.seconds % 60;

        StringBuilder types = new StringBuilder(), cols = new StringBuilder(), gr = new StringBuilder();
        for (int e = 0; e < 4; e++) {
            if (e > 0) { types.append(';'); cols.append(';'); gr.append(','); }
            types.append(p.mats[e]); cols.append(p.cols[e]);
            gr.append(String.format(Locale.ROOT, "%.2f", r.slotGrams[e]));
        }
        try (BufferedWriter o = new BufferedWriter(new OutputStreamWriter(new FileOutputStream(out), StandardCharsets.UTF_8), 1 << 16)) {
            o.write("; HEADER_BLOCK_START\n; generated by Pechat C5 — woven\n;ART_MODE:" + p.mode + "\n");
            o.write(String.format(Locale.ROOT, "; estimated printing time (normal mode) = %dh %dm %ds\n", hh, mm, ss));
            StringBuilder ids = new StringBuilder();
            for (int k = 0; k < p.slots.length; k++) { if (k > 0) ids.append(','); ids.append(p.slots[k] + 1); }
            o.write("; filament: " + ids + "\n; total layer number: " + layerNo + "\n; HEADER_BLOCK_END\n");
            o.write(";C5MODE:slow\n");
            o.write(start); o.write('\n');
            o.write(body.toString());
            o.write(pack.getString("end")); o.write('\n');
            o.write("; filament used [g] = " + gr + "\n");
            o.write(String.format(Locale.ROOT, "; total filament used [g] = %.2f\n", r.grams));
            o.write("; filament_type = " + types + "\n; filament_colour = " + cols + "\n; printer_model = Flashforge Creator 5 Pro\n");
        }
        return r;
    }

    /**
     * Тканьё волной (как на видео с вазами-«tejido»): непрерывная нить идёт по кругу и волной вверх-вниз;
     * волн на виток N + ½ — соседние витки в противофазе, стежки ложатся кирпичиком. Цвет меняется по виткам — полосы.
     */
    private static void wave(StringBuilder b, double[] st, double[] pos, Params p, double[] prof, double z0, double H, JSONObject pack, Result r, double K, double fil) throws Exception {
        double h = 1.0 * K, w = 0.75, lineH = 0.6;
        double ePer = w * lineH / fil * 1.05;
        double Rm = 0; for (double v : prof) Rm = Math.max(Rm, v);
        int N = (int) Math.max(10, Math.round(2 * Math.PI * Rm / (4.5 * K)));
        int seg = (int) ((N + 0.5) * 10);
        int turns = (int) ((H - z0 - 0.4) / h);
        r.turns = turns;
        b.append(FAN);
        if (p.grid != null) { waveGrid(b, st, pos, p, prof, z0, H, pack, r, K, ePer, N, seg); return; }
        // шаг витка — по наклону стенки: виток сдвигается вбок не больше чем на 0.42 мм (нить 0.75), иначе ложится мимо
        // предыдущего и падает в воздух (амфора 24 см рассыпалась «гнездом» на 2 см: сдвиг был 0.86 мм за виток)
        boolean first = true; double zb = z0, h0 = h; int tn = 0;
        double relK = p.shape == 6 && p.slots.length >= 4 ? 1 : 0;
        while (zb < H - 0.6) {
            double s = 0;
            for (double dz = -1; dz <= h0 + 1; dz += 0.5) {
                double za = zb + dz;
                s = Math.max(s, Math.abs(prof[pi(prof, za + 2)] - prof[pi(prof, za - 2)]) / 4);
            }
            double hh = Math.max(0.2, Math.min(h0, 0.42 / Math.max(1e-3, s))), q = hh / h0;
            b.append(";LAYER:").append(3 + tn).append('\n').append(";TIME_ELAPSED:").append(String.format(Locale.ROOT, "%.1f", st[2])).append('\n');
            int col = stripe(p, (int) Math.min(turns - 1, Math.round((zb - z0) / h0)), turns);
            if (col != (int) st[4]) {
                toolChange(b, st, p, (int) st[4], col, zb + 0.4, pack, prof[pi(prof, zb)] + 14, r.changes++);
                first = true;
            }
            b.append(q < 0.6 ? "M106 S255\n" : FAN);
            for (int k = 0; k <= seg; k++) {
                double f = (double) k / seg, a = 2 * Math.PI * f;
                double ramp = Math.min(1, Math.min(tn + f, (H - zb) / h0));
                double Az = 0.32 * K * q * q * Math.max(0, ramp) * (p.calib ? Params.CAL[Math.min(3, (int) (4 * (zb - z0) / Math.max(1, H - z0)))] : 1);
                double z = zb + 0.4 + f * hh + Az * (1 + Math.sin((N + 0.5) * 2 * Math.PI * (tn + f)));
                double rr = prof[pi(prof, z)] * sec(p, a) - w / 2;
                if (relK > 0) rr += relief((z - z0) / (H - z0), f);
                double x = 128 + rr * Math.cos(a), y = 128 + rr * Math.sin(a);
                if (first) { travel(b, st, pos, x, y, z); b.append("G1 E1.2 F1800\n"); first = false; continue; }
                extrude(b, st, pos, x, y, z, ePer * Math.max(0.45, Math.sqrt(q)), tn < 1 || q < 0.6 ? 10 : 18);
                r.pt(x, y, z, col, false);
            }
            zb += hh; tn++;
        }
        r.turns = tn;
    }

    static int pi(double[] prof, double z) { return (int) Math.max(0, Math.min(prof.length - 1, z / 0.1)); }

    /** Новые техники из «Кадры и способы печати»: одна непрерывная спираль, форма стенки задаётся полем по углу и высоте.
     *  6 звезда 80 зубцов с поворотом полос через 4 мм; 7 ажурная сетка (ряды-волны касаются только в узлах);
     *  8 рёбра с закруткой; 9 крупные дуги-ромбы + мелкие петли; 10 утолщения, которые складываются в столбики; 11 рисунок рельефом. */
    private static void art(StringBuilder b, double[] st, double[] pos, Params p, double[] prof, double z0, double H, JSONObject pack, Result r, double K, double fil) throws Exception {
        int m = p.mode; final boolean smoothIn = m == 6 && p.smoothIn;   // звезда: по желанию гладкая сплошная стенка изнутри
        final int beadsK = m == 6 ? p.starBeads : 0;
        if (m == 12) { planarStar(b, st, pos, p, prof, z0, H, pack, r, K, fil); return; }
        double Rm = 0; for (double v : prof) Rm = Math.max(Rm, v);
        double h = m == 14 ? 0.3 : m == 13 ? 1.0 : m == 6 ? 0.4 : m == 7 ? 3.0 * K : m == 8 ? 0.32 : m == 9 ? 0.36 : m == 10 ? 0.9 * K : 0.3;
        double w = m == 13 ? 0.7 : m == 7 || m == 10 ? 0.8 : m == 6 || m == 9 ? 0.75 : 0.6, lineH = m == 7 ? 0.45 : m == 10 ? 0.6 : h;
        if (m == 13) lineH = 0.5;
        double ePer = w * lineH / fil * 1.05, sp = m == 13 ? 9 : m == 7 ? 12 : m == 10 ? 14 : 24;
        int N = m == 6 ? (int) Math.max(24, Math.round(2 * Math.PI * Rm / (3.9 * K)))
              : m == 7 ? (int) Math.max(12, Math.round(2 * Math.PI * Rm / (6.5 * K)))
              : m == 8 ? (int) Math.max(8, Math.round(2 * Math.PI * Rm / 14))
              : m == 9 ? (int) Math.max(4, Math.round(2 * Math.PI * Rm / (22 * K)))
              : m == 10 ? (int) Math.max(12, Math.round(2 * Math.PI * Rm / (4.2 * K)))
              : m == 13 ? (int) Math.max(24, Math.round(2 * Math.PI * Rm / 2.4))
              : m == 14 ? (int) Math.max(16, Math.round(2 * Math.PI * Rm / (4.5 * K))) : 1;
        int Ns = (int) Math.round(2 * Math.PI * Rm / 2.4);             // мелкие петли (ромбы)
        int seg = (int) Math.max(2 * Math.PI * Rm / 0.8, (N + 1) * (m == 9 || m == 11 ? 2 : m == 13 || m == 14 ? 16 : 12));
        if (m == 9) seg = Math.max(seg, (Ns + 1) * 8);
        int turns = (int) ((H - z0 - 0.2) / h);
        r.turns = turns;
        b.append(FAN);
        double A7 = (h - 0.45) / 2, T6 = 2.2 * K, D8 = Math.min(0.35 * Rm, 9 * K), A9 = 1.6 * K, L9 = 26 * K, A10 = 0.9 * K;
        boolean first = true;
        for (int tn = 0; tn < turns; tn++) {
            b.append(";LAYER:").append(3 + tn).append('\n').append(";TIME_ELAPSED:").append(String.format(Locale.ROOT, "%.1f", st[2])).append('\n');
            int bandNo = (int) ((tn * h) / p.band);
            int col = m == 6 && p.shape == 14 && p.slots.length >= 4 ? p.slots[UFO_BANDS[(int) Math.min(UFO_BANDS.length - 1, (long) bandNo * UFO_BANDS.length / Math.max(1, (int) Math.ceil((H - z0) / p.band)))]]
                    : (m == 6 || m == 14) && p.slots.length > 1 ? p.slots[bandNo % p.slots.length] : m == 10 ? stripe(p, (int) (tn * h), (int) (turns * h)) : p.slots[0];
            if (col != (int) st[4]) { toolChange(b, st, p, (int) st[4], col, z0 + tn * h + 0.4, pack, Rm + 14, r.changes++); first = true; }
            for (int k = 0; k <= seg; k++) {
                double f = tn + (double) k / seg, a = 2 * Math.PI * k / seg, u = (double) k / seg;
                double ramp = Math.max(0, Math.min(1, Math.min(f, turns - f)));
                double z = z0 + 0.25 + f * h, flow = 1, spd = tn < 1 ? 10 : sp;
                double r0 = prof[(int) Math.min(prof.length - 1, z / 0.1)] * sec(p, a), rr = r0;
                if (m == 6) { double qq = N * u + ((int) ((z - z0 - 0.25) / p.band) & 1) * 0.5, q = qq - Math.floor(qq); rr = r0 - T6 * (1 - Math.abs(2 * q - 1)) * ramp;
                    if (beadsK > 0) {   // бусина: кончик зубца в середине полосы плавно выходит наружу, тот же цвет — без лишних смен
                        int tip = (int) Math.round(qq); double dq = Math.abs(qq - tip), zb = (z - z0 - 0.25) % p.band - p.band / 2, hz = 0.5 * p.band;
                        if ((beadsK == 2 || (tip & 1) == 0) && dq < 0.3 && Math.abs(zb) < hz && tn >= 2) {
                            double wq = Math.cos(dq / 0.3 * Math.PI / 2), wv = Math.cos(zb / hz * Math.PI / 2), bb = wq * wq * wv * wv * ramp;
                            rr += 2.0 * K * bb; flow = 1 + 1.5 * bb; spd = sp * (1 - 0.4 * bb); } } }
                else if (m == 7) z += A7 * ramp * (1 + Math.sin((N + 0.5) * 2 * Math.PI * f));
                else if (m == 8) { double q = N * (u + 0.6 * z / H); q -= Math.floor(q); rr = r0 - D8 * (1 - Math.abs(2 * q - 1)) * ramp; }
                else if (m == 9) { double fu = N * u, fv = (z - z0) / L9; fu -= Math.floor(fu); fv -= Math.floor(fv);
                    double e = Math.abs(2 * fu - 1) + Math.abs(2 * fv - 1), ridge = Math.max(0, 1 - Math.abs(e - 1) * 2.2);
                    rr = r0 + ramp * (A9 * ridge + 0.35 * Math.sin((Ns + 0.5) * 2 * Math.PI * f)); }
                else if (m == 10) { double bump = Math.pow(Math.max(0, Math.sin(N * a)), 3) * ramp; z += A10 * bump; rr = r0 + 0.8 * K * bump; flow = 1 + 2.2 * bump; spd = sp * (1 - 0.5 * bump); }
                else if (m == 14) {   // вязка: столбики петель «V» (две косые дорожки, сходящиеся книзу), ряды петель по 3 мм
                    double cu = N * u - Math.floor(N * u), cv = (z - z0) / (3.0 * K); cv -= Math.floor(cv);
                    double d = Math.abs(Math.abs(cu - 0.5) * 2 - cv);
                    rr = r0 + ramp * K * (0.9 * Math.max(0, 1 - d / 0.3) - 0.3); spd = tn < 1 ? 10 : 20; }
                else if (m == 13) {   // петля-пружинка: шаг по кругу, подъём и откат назад (циклоида) — нить ложится стоячей петлёй
                    double sL = 2 * Math.PI * N * u, back = 1.05 * Math.sin(sL) * ramp;
                    a -= back / Math.max(5, r0);
                    z += 1.6 * (1 - Math.cos(sL)) / 2 * ramp; rr = r0 + 0.5 * Math.sin(sL / 2) * Math.sin(sL / 2) * ramp;
                    spd = tn < 1 ? 8 : sp * (0.6 + 0.4 * Math.cos(sL / 2) * Math.cos(sL / 2)); flow = 1.1; }
                else if (m == 11 && p.pic != null) { int rows = p.pic.length, cols = p.pic[0].length;
                    int ri = (int) Math.min(rows - 1, Math.max(0, (z - z0) / Math.max(1, H - z0) * rows));
                    double uu = (u * 2) % 1.0; int ci = (int) Math.min(cols - 1, (1 - uu) * cols);   // рисунок дважды по кругу, читается снаружи
                    rr = r0 + 1.2 * K * p.pic[ri][ci] * ramp; }
                rr -= w / 2;
                double x = 128 + rr * Math.cos(a), y = 128 + rr * Math.sin(a);
                if (first) { travel(b, st, pos, x, y, z); b.append("G1 E1.2 F1800\n"); first = false; continue; }
                extrude(b, st, pos, x, y, z, ePer * flow, spd);
                r.pt(x, y, z, col, false);
            }
            if ((p.strong >= 2 || smoothIn || m == 13 || m == 14) && (m == 6 || m == 8 || m == 9 || m == 11 || m == 13 || m == 14) && tn >= 1 && tn < turns - 1) {   // внутренняя гладкая стенка: держит рельеф изнутри
                double dep = m == 6 ? T6 : m == 8 ? D8 : m == 9 ? 0.35 : m == 13 || m == 14 ? 0.3 : 0;
                for (int pass = 0; pass < (m == 13 ? 2 : 1); pass++)
                for (int k = 0; k <= seg; k += 2) {
                    double f = tn + (double) k / seg, a = 2 * Math.PI * k / seg, z = z0 + 0.25 + f * h - (m == 13 ? 0.5 - 0.5 * pass : 0);
                    double rin = prof[(int) Math.min(prof.length - 1, z / 0.1)] * sec(p, a) - dep - w * 1.4;
                    extrude(b, st, pos, 128 + rin * Math.cos(a), 128 + rin * Math.sin(a), z, ePer * (k == 0 ? 0.3 : 1), sp);
                }
            }
        }
    }

    /** 12: звезда плоскими слоями (как проба «звезда + бусины»): каждый слой — замкнутый круг-звезда на своей высоте,
     *  полосы через p.band со сдвигом на пол-зубца (поворот в 2 слоя); по желанию гладкое кольцо изнутри и бусины на кончиках. */
    private static void planarStar(StringBuilder b, double[] st, double[] pos, Params p, double[] prof, double z0, double H, JSONObject pack, Result r, double K, double fil) throws Exception {
        double Rm = 0; for (double v : prof) Rm = Math.max(Rm, v);
        double h = 0.3, w = 0.75, ePer = w * h / fil * 1.05, sp = 24, T = 2.2 * K;
        int N = 2 * (int) Math.max(12, Math.round(Math.PI * Rm / (3.9 * K))), SEGT = 10, seg = N * SEGT;
        int layers = (int) ((H - z0 - 0.2) / h);
        r.turns = layers;
        b.append(FAN);
        for (int L = 0; L < layers; L++) {
            double z = z0 + (L + 1) * h, zin = z - z0;
            b.append(";LAYER:").append(3 + L).append('\n').append(";TIME_ELAPSED:").append(String.format(Locale.ROOT, "%.1f", st[2])).append('\n');
            int band = (int) ((zin - 1e-6) / p.band);
            int col = p.slots.length > 1 ? p.slots[band % p.slots.length] : p.slots[0];
            if (col != (int) st[4]) toolChange(b, st, p, (int) st[4], col, z, pack, Rm + 14, r.changes++);
            double ph = 0.5 * (band & 1);
            if (band > 0 && zin - band * p.band < h * 0.99) ph = 0.25;          // поворот полосы в 2 слоя — кончик меньше висит
            double spd = L < 1 ? 10 : sp;
            if (p.smoothIn && L >= 1) {                                          // гладкое кольцо изнутри — держит зубцы
                for (int k = 0; k <= 360; k++) {
                    double a = 2 * Math.PI * k / 360, rin = prof[pi(prof, z)] * sec(p, a) - T - w * 1.4;
                    double x = 128 + rin * Math.cos(a), y = 128 + rin * Math.sin(a);
                    if (k == 0) travel(b, st, pos, x, y, z); else extrude(b, st, pos, x, y, z, ePer, spd * 1.4);
                }
            }
            for (int k = 0; k <= seg; k++) {
                double u = (double) k / seg, a = 2 * Math.PI * u, qq = N * u + ph, f = qq - Math.floor(qq);
                double r0 = prof[pi(prof, z)] * sec(p, a), rr = r0 - w / 2 - T * (1 - Math.abs(2 * f - 1)), flow = 1, s2 = spd;
                if (p.starBeads > 0 && L >= 3) {
                    int tip = (int) Math.round(qq); double dq = Math.abs(qq - tip), zb = (zin - band * p.band) - p.band / 2, hz = 0.5 * p.band;
                    if ((p.starBeads == 2 || ((tip + band) & 1) == 0) && dq < 0.3 && Math.abs(zb) < hz) {
                        double wq = Math.cos(dq / 0.3 * Math.PI / 2), wv = Math.cos(zb / hz * Math.PI / 2), bb = wq * wq * wv * wv;
                        rr += 2.0 * K * bb; flow = 1 + 1.5 * bb; s2 = spd * (1 - 0.4 * bb); }
                }
                double x = 128 + rr * Math.cos(a), y = 128 + rr * Math.sin(a);
                if (k == 0) { travel(b, st, pos, x, y, z); continue; }
                extrude(b, st, pos, x, y, z, ePer * flow, s2);
                r.pt(x, y, z, col, false);
            }
        }
    }

    /** Модель (STL/3MF) → сетка радиусов для печати «по модели»: дыры заделаны, фактура модели сглажена,
     *  выпуклый узор усилен до ~2 мм, нависания круче 80° чуть срезаны; пояса цветов — по частям модели. */
    public static Object[] gridFromMeshes(java.util.List<MeshIO.Mesh> ms) {
        float x0 = Float.MAX_VALUE, x1 = -Float.MAX_VALUE, y0 = x0, y1 = x1, zmin = x0, zmax = x1;
        for (MeshIO.Mesh mm : ms) { float[] bb = mm.bounds(); x0 = Math.min(x0, bb[0]); y0 = Math.min(y0, bb[1]); zmin = Math.min(zmin, bb[2]); x1 = Math.max(x1, bb[3]); y1 = Math.max(y1, bb[4]); zmax = Math.max(zmax, bb[5]); }
        float cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
        int nz = (int) ((zmax - zmin) / 0.5) + 1;
        if (nz < 10 || nz > 1200) return null;
        float[][] R = new float[nz][360];
        java.util.List<double[]> parts = new java.util.ArrayList<>();
        int idx = 0;
        for (MeshIO.Mesh mm : ms) {
            float pz0 = Float.MAX_VALUE, pz1 = -Float.MAX_VALUE;
            float[] v = mm.v; int[] t = mm.t;
            for (int i = 0; i + 2 < t.length; i += 3) {
                int a = t[i] * 3, bq = t[i + 1] * 3, c = t[i + 2] * 3;
                for (int s0 = 0; s0 < 4; s0++) {
                    float px, py, pz;
                    if (s0 < 3) { int o = s0 == 0 ? a : s0 == 1 ? bq : c; px = v[o]; py = v[o + 1]; pz = v[o + 2]; }
                    else { px = (v[a] + v[bq] + v[c]) / 3; py = (v[a + 1] + v[bq + 1] + v[c + 1]) / 3; pz = (v[a + 2] + v[bq + 2] + v[c + 2]) / 3; }
                    double dx = px - cx, dy = py - cy, rr = Math.hypot(dx, dy);
                    int zi = (int) Math.min(nz - 1, Math.max(0, (pz - zmin) / 0.5)), di = ((int) Math.toDegrees(Math.atan2(dy, dx)) + 360) % 360;
                    if (rr > R[zi][di]) R[zi][di] = (float) rr;
                    pz0 = Math.min(pz0, pz); pz1 = Math.max(pz1, pz);
                }
            }
            int slot = idx % 4;
            if (mm.extOf != null && mm.extOf.get(mm.color) != null) slot = Math.max(0, Math.min(3, mm.extOf.get(mm.color) - 1));
            parts.add(new double[]{pz0 - zmin, pz1 - zmin, slot});
            idx++;
        }
        for (int it = 0; it < 4; it++)                                     // дыры: соседний максимум
            for (int i = 0; i < nz; i++) for (int d = 0; d < 360; d++) if (R[i][d] < 3) {
                float mx = 0; for (int di = -1; di <= 1; di++) for (int dd = -1; dd <= 1; dd++) { int ii = Math.max(0, Math.min(nz - 1, i + di)); mx = Math.max(mx, R[ii][(d + dd + 360) % 360]); }
                R[i][d] = mx; }
        float[][] M = new float[nz][360];                                  // фактура модели (мелкие валики) — максимум по 2 мм
        for (int i = 0; i < nz; i++) for (int d = 0; d < 360; d++) { float mx = 0; for (int j = Math.max(0, i - 2); j <= Math.min(nz - 1, i + 1); j++) mx = Math.max(mx, R[j][d]); M[i][d] = mx; }
        float[][] B = new float[nz][360]; float[] tmp = new float[21];       // плавная основа: медиана 21° × 6.5 мм
        float[][] T1 = new float[nz][360];
        for (int i = 0; i < nz; i++) for (int d = 0; d < 360; d++) { for (int k = 0; k < 21; k++) tmp[k] = M[i][(d + k - 10 + 360) % 360]; java.util.Arrays.sort(tmp); T1[i][d] = tmp[10]; }
        float[] tz = new float[13];
        for (int i = 0; i < nz; i++) for (int d = 0; d < 360; d++) { for (int k = 0; k < 13; k++) tz[k] = T1[Math.max(0, Math.min(nz - 1, i + k - 6))][d]; java.util.Arrays.sort(tz); B[i][d] = tz[6]; }
        float[][] G = new float[nz][360];
        for (int i = 0; i < nz; i++) for (int d = 0; d < 360; d++) {
            float D = M[i][d] - B[i][d];
            G[i][d] = D > 2.5f ? M[i][d] : B[i][d] + (D > 0.35f ? Math.min(2f, D * 1.8f) : 0);
        }
        float kk = 2.8f;
        for (int i = 1; i < nz; i++) for (int d = 0; d < 360; d++) G[i][d] = Math.min(G[i][d], G[i - 1][d] + kk);
        for (int i = nz - 2; i >= 0; i--) for (int d = 0; d < 360; d++) G[i][d] = Math.min(G[i][d], G[i + 1][d] + kk);
        double[] top = null; int[] sl = null;
        if (parts.size() > 1) {
            parts.sort((pa, pb) -> Double.compare(pa[0], pb[0]));
            boolean stacked = true;
            for (int i = 1; i < parts.size(); i++) if (parts.get(i)[0] < parts.get(i - 1)[1] - 3) stacked = false;
            if (stacked) { top = new double[parts.size()]; sl = new int[parts.size()];
                for (int i = 0; i < top.length; i++) { top[i] = i == top.length - 1 ? 1e9 : parts.get(i)[1]; sl[i] = (int) parts.get(i)[2]; } }
        }
        return new Object[]{G, top, sl};
    }

    /** Волна по своей модели без изменения формы: шаг витка по высоте сам уменьшается там, где стенка пологая
     *  (плечи, ручки) — каждый виток сдвигается вбок не больше чем на 0.42 мм и ложится на предыдущий. */
    private static void waveGrid(StringBuilder b, double[] st, double[] pos, Params p, double[] prof, double z0, double H, JSONObject pack, Result r, double K, double ePer, int N, int seg) throws Exception {
        double w = 0.75, h0 = 1.0 * K, zb = z0, Rm = 0; for (double v : prof) Rm = Math.max(Rm, v);
        boolean first = true; int tn = 0;
        while (zb < H - 0.6) {
            double s = 0;                                          // наибольший сдвиг стенки вбок на 1 мм высоты в этом витке
            for (int d = 0; d < 360; d += 2) { double a = Math.toRadians(d);
                for (double dz = -1; dz <= h0 + 1; dz += 1) s = Math.max(s, Math.abs(gr(p, zb + dz + 2, a) - gr(p, zb + dz - 2, a)) / 4); }   // по 4 мм: мелкий узор не в счёт
            double h = Math.max(0.18, Math.min(h0, 0.42 / Math.max(1e-3, s))), q = h / h0;
            b.append(";LAYER:").append(3 + tn).append('\n').append(";TIME_ELAPSED:").append(String.format(Locale.ROOT, "%.1f", st[2])).append('\n');
            int col;
            if (p.bandTop == null) col = stripe(p, tn, (int) ((H - z0) / h0));
            else { col = p.bandSlot[p.bandSlot.length - 1]; for (int i = 0; i < p.bandTop.length; i++) if (zb + 0.5 * h < p.bandTop[i] * p.gs) { col = p.bandSlot[i]; break; } }
            if (col != (int) st[4]) { toolChange(b, st, p, (int) st[4], col, zb + 0.4, pack, Rm + 14, r.changes++); first = true; }
            b.append(q < 0.6 ? "M106 S255\n" : FAN);
            double[] sl = new double[seg + 1]; double L = 0, px = 0, py = 0;
            for (int k = 0; k <= seg; k++) { double a = 2 * Math.PI * k / seg, rq = gr(p, zb + 0.6, a), x = rq * Math.cos(a), y = rq * Math.sin(a); if (k > 0) L += Math.hypot(x - px, y - py); sl[k] = L; px = x; py = y; }
            for (int k = 0; k <= seg; k++) {
                double a = 2 * Math.PI * k / seg, ph = 2 * Math.PI * (tn + sl[k] / L);
                double ramp = Math.min(1, Math.min(tn + (double) k / seg, (H - zb) / h0));
                double Az = 0.32 * K * q * Math.max(0, ramp);
                double z = zb + 0.4 + h * k / seg + Az * (1 + Math.sin((N + 0.5) * ph));
                double rr = gr(p, z, a) - w / 2;
                double x = 128 + rr * Math.cos(a), y = 128 + rr * Math.sin(a);
                if (first) { travel(b, st, pos, x, y, z); b.append("G1 E1.2 F1800\n"); first = false; continue; }
                extrude(b, st, pos, x, y, z, ePer * Math.max(0.45, Math.sqrt(q)), tn < 1 ? 10 : q < 0.6 ? 10 : 18);
                r.pt(x, y, z, col, false);
            }
            zb += h; tn++;
        }
        r.turns = tn;
    }

    /** Полосы по виткам: края — цветом 2-го слота; через каждые ~10 витков фона — группа узких полос из остальных цветов. */
    static final double[] AMF_TOP = {0.05, 0.20, 0.215, 0.30, 0.315, 0.335, 0.35, 0.55, 0.565, 0.59, 0.605, 0.625, 0.64, 0.885, 0.91, 0.945, 1.01};
    static final int[]    AMF_COL = {3,    0,    1,     2,    1,     0,     1,    3,    1,     0,    1,     2,     1,    0,    3,     2,     1};
    /** Выпуклый узор амфоры (мм наружу): ромбы с цветком спереди на синем поясе, зигзаг на зелёном. fz — доля высоты, u — доля оборота. */
    static double relief(double fz, double u) {
        double t;
        if (fz > 0.375 && fz < 0.545) {                           // синий пояс: цепь ромбов, 8 по кругу, один — спереди
            double v = (fz - 0.375) / 0.17, n = 8, q = (u - 0.75 + 0.5 / n) * n; q -= Math.floor(q);
            double x = 2 * q - 1, y = 2 * v - 1, d = Math.abs(Math.abs(Math.abs(x) - Math.abs(y)) - 0.0);
            t = d < 0.16 ? 1 : 0;
            double uu = u - 0.75; uu -= Math.round(uu);
            if (Math.abs(uu) < 0.5 / n && Math.abs(x) + Math.abs(y) < 0.75) {   // цветок в переднем ромбе
                t = Math.abs(x) < 0.09 || Math.abs(y) < 0.09 || Math.abs(Math.abs(x) - Math.abs(y)) < 0.09 ? 1 : 0;
                if (Math.abs(x) + Math.abs(y) > 0.95) t = 1;
            } else if (Math.abs(x) + Math.abs(y) < 0.35) t = 1;         // точка в остальных ромбах
            return 0.4 * t;
        }
        if (fz > 0.225 && fz < 0.29) {                            // зелёный пояс: зигзаг, 14 зубцов
            double v = (fz - 0.225) / 0.065, q = u * 14; q -= Math.floor(q);
            return Math.abs(Math.abs(2 * q - 1) - v) < 0.22 ? 0.4 : 0;
        }
        return 0;
    }
    static double gr(Params p, double z, double a) {
        int zi = (int) Math.max(0, Math.min(p.grid.length - 1, z / (0.5 * p.gs)));
        double d = Math.toDegrees(a) % 360; if (d < 0) d += 360;
        int i0 = (int) d; double t = d - i0; float[] g = p.grid[zi];
        return (g[i0 % 360] * (1 - t) + g[(i0 + 1) % 360] * t) * p.gs;
    }
    static double gmax(Params p, double z) { int zi = (int) Math.max(0, Math.min(p.grid.length - 1, z / (0.5 * p.gs))); float m = 0; for (float v : p.grid[zi]) m = Math.max(m, v); return m * p.gs; }
    static int stripe(Params p, int tn, int turns) {
        int[] s = p.slots;
        if (s.length == 1) return s[0];
        if (p.bandTop != null) { double zz = (tn + 0.5) / turns * p.height; for (int i = 0; i < p.bandTop.length; i++) if (zz < p.bandTop[i] * p.gs) return p.bandSlot[i]; return p.bandSlot[p.bandSlot.length - 1]; }
        if (p.shape == 6 && s.length >= 4) {                      // Амфора: окрас как на фото (0 фон-красный, 1 жёлтый, 2 зелёный, 3 синий)
            double f = (tn + 0.5) / turns;
            for (int i = 0; i < AMF_TOP.length; i++) if (f < AMF_TOP[i]) return s[AMF_COL[i]];
            return s[1];
        }
        int m = s.length - 1;
        if (tn < 2 || tn >= turns - 2) return s[1];
        int P = 2 * m + 9, q = (tn - 2) % P;
        if (q < 2 * m) return s[1 + q % m];
        return s[0];
    }

    /** Бисер и капли: сопло стоит на месте и выдавливает каплю; ряды капель растут вверх. */
    private static void beads(StringBuilder b, double[] st, double[] pos, Params p, double[] prof, double z0, double H, JSONObject pack, Result r, double K) throws Exception {
        boolean cols = p.mode == 2, mini = p.mode == 15;
        double km = mini ? 0.68 : 1;                                       // мини-бисер: капли ~1,8 мм
        double hb = 1.6 * K * km, pitch = 2.7 * K * km, eB = 2.4 * K * K * K * km * km * km, eCol = 4.2 * K * K * K, rate = 100;      // ряд, шаг капель, пластик на каплю (мм нити), скорость выдавливания мм/мин
        int rows = (int) ((H - z0) / hb);
        double rc0 = prof[(int) Math.min(prof.length - 1, z0 / 0.1)] - 1.3;
        int nCol = (int) Math.max(8, Math.floor(2 * Math.PI * rc0 / (6.0 * K)));     // столбики: через ~6 мм, число одно на всю высоту
        b.append(FAN);
        boolean extra = false;
        for (int row = 0; row < rows; row++) {
            b.append(";LAYER:").append(3 + row).append('\n').append(";TIME_ELAPSED:").append(String.format(Locale.ROOT, "%.1f", st[2])).append('\n');
            double zb = z0 + row * hb, zn = zb + (row < 2 ? 0.7 : 0.9);    // нижние ряды — ниже и крупнее: держатся за дно
            double rr = prof[(int) Math.min(prof.length - 1, (zb + hb / 2) / 0.1)] - 1.3;
            boolean dense = !cols || row < 2 || row >= rows - 2;               // у капель низ и верх — сплошные кольца
            int n = dense ? (int) Math.max(8, Math.floor(2 * Math.PI * rr / pitch)) : nCol;
            double off = dense ? (row % 2) * 0.5 : 0;
            if (mini) zn = zb + (row < 2 ? 0.55 : 0.65);
            double e = (dense ? eB * 1.05 : eCol) * (p.calib ? Params.CAL[Math.min(3, 4 * row / Math.max(1, rows))] : 1) * (row < 2 ? 1.3 : 1);
            int[] col = new int[n];
            for (int i = 0; i < n; i++) col[i] = colour(p, row, rows, i, n);
            if (mini) {   // сплошная стенка изнутри: капли вплавляются в неё — изделие цельное, не ломается по каплям
                double ri = rr - 1.0 * K, lh = hb / 3;
                int seg = Math.max(48, (int) (2 * Math.PI * ri / 1.5));
                for (double zl = zb + lh; zl <= zb + hb + 1e-6; zl += lh) {
                    travel(b, st, pos, 128 + ri, 128, zl);
                    if (zl < zb + lh * 1.5) b.append("G1 E1.0 F1800\n");
                    for (int q = 1; q <= seg; q++) { double a = 2 * Math.PI * q / seg; extrude(b, st, pos, 128 + ri * Math.cos(a), 128 + ri * Math.sin(a), zl, 0.8 * lh / 2.405, 25); }
                }
                b.append("G1 E-1.0 F2700\n");
            }
            // сначала цвет, который уже в сопле, потом остальные — меньше смен головки
            java.util.List<Integer> order = new java.util.ArrayList<>();
            order.add((int) st[4]);
            for (int s0 : p.slots) if (!order.contains(s0)) order.add(s0);
            for (int sl : order) {
                boolean any = false;
                for (int i = 0; i < n; i++) if (col[i] == sl) { any = true; break; }
                if (!any) continue;
                if (sl != (int) st[4]) { toolChange(b, st, p, (int) st[4], sl, zn, pack, rr + 12, r.changes); r.changes++; extra = true; }
                for (int i = 0; i < n; i++) {
                    if (col[i] != sl) continue;
                    double a = 2 * Math.PI * (i + off) / n;
                    double x = 128 + rr * Math.cos(a), y = 128 + rr * Math.sin(a);
                    double ee = e + (extra ? 0.8 : 0); extra = false;
                    b.append(String.format(Locale.ROOT, "G1 Z%.3f F1500\nG0 X%.3f Y%.3f F9000\nG1 Z%.3f F1500\nG1 E1.0 F1800\nG1 E%.3f F%d\nG4 P450\nG1 E-1.0 F2700\nG1 Z%.3f F600\n",
                            zn + 1.2, x, y, zn, ee, (int) rate, zn + 1.2));
                    st[2] += Math.hypot(x - pos[0], y - pos[1]) / 120 + 2 * 1.2 / 25 + ee / (rate / 60) + 0.25 + 0.15;
                    st[1] += ee; st[5 + sl] += ee;
                    pos[0] = x; pos[1] = y; pos[2] = zn + 1.2;
                    r.beads++;
                    r.pt(x, y, zn, sl, true);
                }
            }
        }
        r.turns = rows;
    }

    /**
     * Ротанг (венское плетение). Дно: 8 слоёв по 0,25 мм, в каждом нити одного направления (вдоль, поперёк, две диагонали
     * через середины рёбер клеток) — вместе восьмиугольные дырочки; по краю дна сплошное кольцо 3 мм. Борт по профилю:
     * та же сетка на развёртке — слой печатается дугами только там, где проходит нить (2 нити рядом). Низ и верх борта —
     * сплошной обод 1,5 мм (со 2-м слотом — другим цветом).
     */
    private static void rotang(StringBuilder b, double[] st, double[] pos, Params p, double[] prof, double H, JSONObject pack, Result r) throws Exception {
        final double h = 0.25, w = 0.6, P = 5.0, RIM = 3.0, band = 1.5, cx = 128, cy = 128;
        final double ePer = w * h / (Math.PI * 0.875 * 0.875) * 1.05;
        int cane = p.slots[0], rim = p.slots.length > 1 ? p.slots[1] : p.slots[0];
        int nb = 8, L = 0;
        double R0 = prof[0];
        b.append("M106 S0\n");
        for (; L < nb; L++) {
            double z = h * (L + 1);
            b.append(";LAYER:").append(L).append('\n').append(";TIME_ELAPSED:").append(String.format(Locale.ROOT, "%.1f", st[2])).append('\n');
            if (L == 2) b.append(FAN);
            double f = L == 0 ? 15 : 30, k = L == 0 ? 1.15 : 1;
            int kind = L % 4;
            double dx, dy, offs, step;
            if (kind < 2) { dx = kind == 0 ? 1 : 0; dy = kind == 0 ? 0 : 1; offs = 0; step = P; }
            else { double s2 = Math.sqrt(0.5); dx = s2; dy = kind == 2 ? s2 : -s2; offs = 0.5; step = P * s2; }
            double nx = -dy, ny = dx, rin = R0 - RIM + w / 2;
            int n = (int) (rin / step) + 2;
            boolean flip = false;
            for (int q = -n; q <= n; q++) {
                double c = (q + offs) * step, x0 = c * nx, y0 = c * ny;
                double bb = x0 * dx + y0 * dy, cc = x0 * x0 + y0 * y0 - rin * rin, dd = bb * bb - cc;
                if (dd <= 0) continue;
                double sq = Math.sqrt(dd), t0 = -bb - sq, t1 = -bb + sq;
                if (t1 - t0 < 1) continue;
                double ta = flip ? t1 : t0, tb = flip ? t0 : t1;
                hop(b, st, pos, cx + x0 + ta * dx, cy + y0 + ta * dy, z);
                extrude(b, st, pos, cx + x0 + tb * dx, cy + y0 + tb * dy, z, ePer * k, f);
                flip = !flip;
            }
            for (double rr = R0 - w / 2; rr >= R0 - RIM - 1e-6; rr -= w * 0.9) circle(b, st, pos, rr, z, ePer * k, f);
            r.pt(cx + R0, cy, z, cane, false);
        }
        double zw0 = h * nb, top = H;
        for (double z = zw0 + h; z <= top + 1e-6; z += h, L++) {
            b.append(";LAYER:").append(L).append('\n').append(";TIME_ELAPSED:").append(String.format(Locale.ROOT, "%.1f", st[2])).append('\n');
            double zz = z - zw0, rr = prof[(int) Math.min(prof.length - 1, z / 0.1)] - w / 2;
            boolean solid = zz < band || zz > top - zw0 - band;
            int want = solid ? rim : cane;
            if (want != (int) st[4]) { toolChange(b, st, p, (int) st[4], want, z, pack, rr + 12, r.changes); r.changes++; }
            for (int ring = 0; ring < 2; ring++) {
                double rad = rr - ring * w * 0.95;
                if (solid) { circle(b, st, pos, rad, z, ePer, 25); continue; }
                double Lc = 2 * Math.PI * rad, N = P * Math.max(1, Math.round(Lc / P));   // целое число клеток по кругу
                int np = Math.max(400, (int) (Lc / 0.25));
                boolean[] sol = new boolean[np];
                int i0 = -1;
                for (int i = 0; i < np; i++) { sol[i] = cane(i * N / np, zz - band, w, P); if (!sol[i] && i0 < 0) i0 = i; }
                if (i0 < 0) { circle(b, st, pos, rad, z, ePer, 25); continue; }
                int i = 0;
                while (i < np) {
                    if (!sol[(i0 + i) % np]) { i++; continue; }
                    int s0 = i;
                    while (i < np && sol[(i0 + i) % np]) i++;
                    if ((i - s0) * Lc / np < 0.4) continue;
                    for (int q = s0; q <= i; q++) {
                        double a = 2 * Math.PI * ((i0 + q) % np) / np, x = cx + rad * Math.cos(a), y = cy + rad * Math.sin(a);
                        if (q == s0) hop(b, st, pos, x, y, z); else extrude(b, st, pos, x, y, z, ePer, 20);
                    }
                }
            }
            if (L % 4 == 0) r.pt(cx + rr, cy, z, want, true);
        }
        r.turns = L;
    }

    /** Есть ли нить венской сетки в точке развёртки (s — вдоль окружности, zz — по высоте). */
    static boolean cane(double s, double zz, double w, double P) {
        double hw = w / 2 + 0.05;
        double a = ((zz % P) + P) % P, c = ((s % P) + P) % P, d1 = (((s - zz) % P) + P) % P, d2 = (((s + zz) % P) + P) % P;
        return Math.min(a, P - a) < hw || Math.min(c, P - c) < hw || Math.abs(d1 - P / 2) / Math.sqrt(2) < hw || Math.abs(d2 - P / 2) / Math.sqrt(2) < hw;
    }

    /** Переезд для сетки: короткий (над дырочкой) — без подъёма, с откатом; длинный — как обычно, с подъёмом. */
    private static void hop(StringBuilder b, double[] st, double[] pos, double x, double y, double z) {
        double d = Math.hypot(x - pos[0], y - pos[1]);
        if (d > 4 || Math.abs(z - pos[2]) > 0.01) { travel(b, st, pos, x, y, z); return; }
        b.append(String.format(Locale.ROOT, "G1 E-0.6 F2400\nG0 X%.3f Y%.3f F9000\nG1 E0.6 F2400\n", x, y));
        st[2] += d / 150 + 0.25;
        pos[0] = x; pos[1] = y;
    }

    private static void circle(StringBuilder b, double[] st, double[] pos, double rad, double z, double ePer, double f) {
        int n = Math.max(64, (int) (2 * Math.PI * rad / 0.8));
        hop(b, st, pos, 128 + rad, 128, z);
        for (int i = 1; i <= n; i++) { double a = 2 * Math.PI * i / n; extrude(b, st, pos, 128 + rad * Math.cos(a), 128 + rad * Math.sin(a), z, ePer, f); }
    }

    /** Цвет капли: один цвет; для узора — полосы-рамки снизу и сверху и ромбы посередине. */
    static int colour(Params p, int row, int rows, int i, int n) {
        int[] s = p.slots;
        if (s.length == 1) return s[0];
        if (p.mode == 4) {                              // тканьё: полосы фона и пояса с цветными диагоналями
            int band = row % 9;
            if (row < 2 || row >= rows - 2 || band < 3) return s[0];
            int m = s.length;
            int k = Math.floorMod(i - row, 2 * (m - 1));          // диагонали по одной капле: цвет, фон, следующий цвет, фон…
            return k % 2 == 1 ? s[0] : s[k / 2 + 1];
        }
        if (row < 3 || row >= rows - 3) return s[s.length > 2 ? 2 : 1];
        if (row == 3 || row == rows - 4) return s[0];
        int P = 10, Q = 10;
        int per = Math.max(1, Math.round((float) n / P)); P = Math.max(4, n / per);   // целое число ромбов по кругу
        int u = Math.abs((i % P) - P / 2), v = Math.abs(((row - 4) % Q) - Q / 2);
        int d = u + v;
        if (d <= 1 && s.length > 3) return s[3];
        if (d <= 2) return s[1];
        if (d <= 4 && s.length > 2) return s[2];
        return s[0];
    }

    /** Смена головки: старую — втянуть и в ожидание; новую — догреть и прочистить сбоку от изделия (иначе первые капли пустые и с нитками). */
    private static void toolChange(StringBuilder b, double[] st, Params p, int from, int to, double z, JSONObject pack, double purgeR, int k) throws Exception {
        Object pa = pack.getJSONObject("pa").opt(p.mats[to]);
        double a = 0.35 * k;                                              // каждый раз в новом месте — не копится горка
        if (p.purgeIn) purgeR = Math.max(0, purgeR - 14) * 0.3;              // внутрь: у центра, где пусто; нити и капли падают на дно изнутри
        else for (int t = 0; t < 64 && (Math.abs(purgeR * Math.cos(a)) > 121 || Math.abs(purgeR * Math.sin(a)) > 121); t++) a += 0.1;   // широкое изделие — капаем в углах стола
        purgeR = Math.min(purgeR, 170);
        double px = Math.max(6, Math.min(250, 128 + purgeR * Math.cos(a))), py = Math.max(6, Math.min(250, 128 + purgeR * Math.sin(a)));
        px = Math.max(5, Math.min(251, px)); py = Math.max(5, Math.min(251, py));
        b.append(String.format(Locale.ROOT, "G1 E-3 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM109 S%d T%d\nSET_PRESSURE_ADVANCE ADVANCE=%s\n",
                z + 3, tSlot(p, from) - 70, from, to, tSlot(p, to), to, pa == null ? "0.03" : pa.toString()));
        double wl = p.purgeIn ? Math.min(4, purgeR * 0.5 + 1.5) : 4, wx = wl * Math.cos(a + 1.57), wy = wl * Math.sin(a + 1.57);
        b.append(String.format(Locale.ROOT, "G0 X%.3f Y%.3f F9000\nG1 E3.5 F1200\nG1 E3.0 F300\nG4 P600\nG1 E-1.5 F2700\nG4 P300\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000\nG1 Z%.3f F1500\n",
                px, py, px + wx, py + wy, px - wx, py - wy, px + wx, py + wy, z + 4));
        st[2] += 45; st[4] = to; st[1] += 6.5; st[5 + to] += 6.5;
    }

    private static void travel(StringBuilder b, double[] st, double[] pos, double x, double y, double z) {
        b.append(String.format(Locale.ROOT, "G1 Z%.3f F1200\nG0 X%.3f Y%.3f F9000\n", z + 0.6, x, y));
        b.append(String.format(Locale.ROOT, "G1 Z%.3f F1200\n", z));
        st[2] += Math.hypot(x - pos[0], y - pos[1]) / 150 + 1;
        pos[0] = x; pos[1] = y; pos[2] = z;
    }

    private static void extrude(StringBuilder b, double[] st, double[] pos, double x, double y, double z, double ePerMm, double speed) {
        double d = Math.sqrt((x - pos[0]) * (x - pos[0]) + (y - pos[1]) * (y - pos[1]) + (z - pos[2]) * (z - pos[2]));
        if (d < 1e-4) return;
        double e = d * ePerMm * FLOW; speed *= SPD;
        b.append(String.format(Locale.ROOT, "G1 X%.3f Y%.3f Z%.3f E%.5f", x, y, z, e));
        if (st[3] != speed) { b.append(String.format(Locale.ROOT, " F%d", (int) (speed * 60))); st[3] = speed; }
        b.append('\n');
        st[0] += d; st[1] += e; st[2] += d / speed; st[5 + (int) st[4]] += e;
        pos[0] = x; pos[1] = y; pos[2] = z;
    }
}
