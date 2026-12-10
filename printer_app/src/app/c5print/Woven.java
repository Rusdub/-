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
    public static final String[] SHAPES = {"Тыквы (2 шара)", "Ваза", "Шар", "Чаша", "Цилиндр"};

    public static class Params {
        public int shape = 0;
        public double height = 110, diameter = 90;       // мм
        public int slot = 0;                            // 0..3
        public String mat = "PETG", color = "#C8102E";
        public double amp = 1.6;                        // размах волны, мм (в каждую сторону)
        public double cell = 5.5;                       // длина одной «петли» по окружности, мм
        public double layer = 0.32, width = 0.6;        // высота витка и ширина нити
    }

    public static class Result { public int seconds; public double grams, meters; public int turns; public String warn = ""; }

    /** Профиль: радиус (доля от максимального) на относительной высоте t ∈ [0,1]. */
    static double profile(int shape, double t) {
        t = Math.max(0, Math.min(1, t));
        switch (shape) {
            case 0: {                                   // как на видео: маленький шар снизу, большой сверху, перехват посередине
                if (t < 0.42) { double s = t / 0.42; return 0.30 + 0.42 * Math.pow(Math.sin(Math.PI * s), 0.75); }
                double s = (t - 0.42) / 0.58; return 0.30 + 0.70 * Math.pow(Math.sin(Math.PI * s), 0.7) - 0.06 * s;
            }
            case 1: return 0.48 + 0.42 * Math.sin(Math.PI * (0.15 + 0.85 * t)) - 0.12 * t + 0.16 * Math.pow(t, 6);   // ваза с раскрытым горлом
            case 2: return Math.max(0.28, Math.sqrt(Math.max(0, 1 - Math.pow(1.9 * t - 0.95, 2))));
            case 3: return 0.45 + 0.55 * Math.sin(Math.PI / 2 * t);                                                  // чаша, расширяется вверх
            default: return 1;
        }
    }

    public static Result make(JSONObject pack, Params p, File out) throws Exception {
        Result r = new Result();
        double R = p.diameter / 2, H = p.height, h = p.layer, w = p.width;
        double area = w * h, fil = Math.PI * 0.875 * 0.875;
        double ePerMm = area / fil * 1.05;
        double cx = 128, cy = 128;
        int mi = Materials.index(p.mat);
        int nozzle = Math.max(200, Materials.NOZZLE[mi] - ("PETG".equals(p.mat) ? 10 : 0)), bed = Materials.BED[mi];
        double dens = "PLA".equals(p.mat) ? 1.24 : "TPU".equals(p.mat) ? 1.21 : "PETG".equals(p.mat) ? 1.27 : 1.05;
        int N = (int) Math.max(8, Math.round(2 * Math.PI * R / p.cell));
        // профиль в мм с ограничением наклона стенки (~48°): сетка держит нависание, но не горизонталь
        int nz = (int) Math.ceil(H / 0.1) + 2;
        double[] prof = new double[nz];
        for (int i = 0; i < nz; i++) prof[i] = R * profile(p.shape, i * 0.1 / H);
        double kk = 1.1 * 0.1, changed = 0;
        for (int i = 1; i < nz; i++) { double c = Math.max(prof[i - 1] - kk, Math.min(prof[i - 1] + kk, prof[i])); changed = Math.max(changed, Math.abs(c - prof[i])); prof[i] = c; }
        if (changed > 0.08 * R) r.warn = "Форма слишком пологая для такой высоты — сгладил наклон стенок до печатного. Чтобы было ближе к задуманному, сделайте выше.";

        String pa = String.valueOf(pack.getJSONObject("pa").opt(p.mat) == null ? 0.03 : pack.getJSONObject("pa").get(p.mat));
        String start = pack.getString("start")
                .replace("{pa}", pa)
                .replace("{material_bed_temperature_layer_0}", String.valueOf(bed))
                .replace("{material_print_temperature_layer_0, initial_extruder_nr}", String.valueOf(nozzle))
                .replace("{initial_extruder_nr}", String.valueOf(p.slot));

        StringBuilder body = new StringBuilder(1 << 20);
        double[] st = {0, 0, 0, 0};                      // длина пути, длина пластика, время, последний F
        double[] pos = {cx, cy, 0};
        int layerNo = 0;
        // --- дно: 3 сплошных слоя концентрическими кругами
        double r0 = prof[0];
        int baseLayers = 3;
        for (int L = 0; L < baseLayers; L++) {
            double z = h * (L + 1) + (L == 0 ? -0.04 : 0);
            body.append(";LAYER:").append(layerNo++).append('\n');
            if (L == 1) body.append("M106 S").append("PETG".equals(p.mat) ? 120 : 200).append('\n');
            double sp = L == 0 ? 20 : 35;
            boolean first = true;
            for (double rr = r0 - w / 2; rr > w * 0.6; rr -= w * 0.95) {
                int seg = Math.max(24, (int) (2 * Math.PI * rr / 1.2));
                for (int k = 0; k <= seg; k++) {
                    double a = 2 * Math.PI * k / seg;
                    double x = cx + rr * Math.cos(a), y = cy + rr * Math.sin(a);
                    if (first) { travel(body, st, pos, x, y, z); first = false; }
                    else extrude(body, st, pos, x, y, z, ePerMm * (L == 0 ? 1.15 : 1.0), sp);
                }
            }
        }
        // --- стенка: одна спираль, волна с N + ½ периодами на оборот
        double z0 = h * baseLayers;
        int turns = (int) Math.ceil((H - z0) / h);
        r.turns = turns;
        int segPerTurn = (int) Math.max(120, (N + 0.5) * 14);
        double wallSpeed = "PETG".equals(p.mat) ? 22 : 28;
        boolean firstW = true;
        for (int tn = 0; tn < turns; tn++) {
            body.append(";LAYER:").append(layerNo++).append('\n');
            for (int k = 0; k < segPerTurn; k++) {
                double f = tn + (double) k / segPerTurn;               // сколько оборотов пройдено
                double z = z0 + f * h;
                if (z > H) break;
                double a = 2 * Math.PI * f;
                double ramp = Math.min(1, Math.min(f / 1.5, (H - z) / (1.5 * h)));   // плавно с дна и к верхнему краю
                double rr = prof[Math.min(nz - 1, (int) (z / 0.1))] + p.amp * Math.max(0, ramp) * Math.sin((N + 0.5) * a);
                double x = cx + rr * Math.cos(a), y = cy + rr * Math.sin(a);
                if (firstW) { travel(body, st, pos, x, y, z); firstW = false; continue; }
                extrude(body, st, pos, x, y, z, ePerMm, tn < 2 ? 15 : wallSpeed);
            }
            if (tn == 2) body.append("M106 S255\n");
        }
        r.meters = st[1] / 1000;
        r.grams = st[1] * fil / 1000 * dens;
        r.seconds = (int) (st[2] + 240);
        int hh = r.seconds / 3600, mm = r.seconds % 3600 / 60, ss = r.seconds % 60;

        StringBuilder types = new StringBuilder(), cols = new StringBuilder(), gr = new StringBuilder();
        for (int e = 0; e < 4; e++) {
            if (e > 0) { types.append(';'); cols.append(';'); gr.append(','); }
            types.append(e == p.slot ? p.mat : "PLA"); cols.append(e == p.slot ? p.color : "#FFFFFF");
            gr.append(String.format(Locale.ROOT, "%.2f", e == p.slot ? r.grams : 0));
        }
        try (BufferedWriter o = new BufferedWriter(new OutputStreamWriter(new FileOutputStream(out), StandardCharsets.UTF_8), 1 << 16)) {
            o.write("; HEADER_BLOCK_START\n; generated by Pechat C5 — woven\n");
            o.write(String.format(Locale.ROOT, "; estimated printing time (normal mode) = %dh %dm %ds\n", hh, mm, ss));
            o.write("; filament: " + (p.slot + 1) + "\n; total layer number: " + layerNo + "\n; HEADER_BLOCK_END\n");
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

    private static void travel(StringBuilder b, double[] st, double[] pos, double x, double y, double z) {
        b.append(String.format(Locale.ROOT, "G1 Z%.3f F1200\nG0 X%.3f Y%.3f F9000\n", z + 0.6, x, y));
        b.append(String.format(Locale.ROOT, "G1 Z%.3f F1200\n", z));
        st[2] += Math.hypot(x - pos[0], y - pos[1]) / 150 + 1;
        pos[0] = x; pos[1] = y; pos[2] = z;
    }

    private static void extrude(StringBuilder b, double[] st, double[] pos, double x, double y, double z, double ePerMm, double speed) {
        double d = Math.sqrt((x - pos[0]) * (x - pos[0]) + (y - pos[1]) * (y - pos[1]) + (z - pos[2]) * (z - pos[2]));
        if (d < 1e-4) return;
        double e = d * ePerMm;
        b.append(String.format(Locale.ROOT, "G1 X%.3f Y%.3f Z%.3f E%.5f", x, y, z, e));
        if (st[3] != speed) { b.append(String.format(Locale.ROOT, " F%d", (int) (speed * 60))); st[3] = speed; }
        b.append('\n');
        st[0] += d; st[1] += e; st[2] += d / speed;
        pos[0] = x; pos[1] = y; pos[2] = z;
    }
}
