package app.c5print;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * ИИ-агент печати (без Android): сверяет кадры камер с задуманным (фото-оригинал и картинка нарезки) — брак, цвета, рисунок;
 * следит за параметрами; умеет переразложить цвета по соплам под реально заправленный пластик и собрать продолжение печати.
 */
public final class Agent {
    private Agent() { }

    public static final class Verdict {
        public boolean failure;          // физический брак: лапша, отрыв, ком, печать в воздухе
        public boolean mismatch;         // цвет или рисунок не как задумано
        public double confidence;
        public String reason = "", fix = "none";
        public boolean unknown;
    }

    static final String SYSTEM = "Ты — агент, который следит за многоцветной 3D-печатью на Flashforge Creator 5 Pro (4 сопла, стол опускается вниз). "
            + "Тебе дают кадры с камер (камера принтера и, если есть, дополнительная камера), картинку того, как модель должна выглядеть "
            + "после нарезки (цвета деталей), иногда фото-оригинал, по которому её красили, и сведения о печати: высота, слой, "
            + "какой цвет задуман в каком сопле и какой пластик в нём реально заправлен. Реши:\n"
            + "failure — явный физический брак, из-за которого печать надо остановить (лапша, отрыв, большой ком, печать в воздухе);\n"
            + "mismatch — уже напечатанная часть заметно не того цвета или узор явно не тот, что задуман (например, вместо золотого печатает "
            + "оранжевый, потому что в сопле не тот пластик; цвета перепутаны местами; нужного цвета нет вовсе). Сравнивай только то, что "
            + "уже напечатано до текущей высоты; блики, тени, освещение, полупрозрачность, лёгкие оттенки и мелкие неточности рисунка — не повод.\n"
            + "fix: none | remap (переразложить цвета по соплам, где заправлен похожий пластик) | slower (снизить скорость) | pause_only "
            + "(нужен человек). failure ставь ТОЛЬКО за физический брак, который испортит печать дальше; не тот цвет — это mismatch, не failure. "
            + "Будь осторожен: ложная тревога останавливает печать. Если не уверен — false с низкой уверенностью. "
            + "reason — одно-два коротких предложения по-русски: что видно и почему.";

    /** Один запрос к Claude: все картинки сразу. Пустые (null) пропускаются. */
    public static Verdict check(String key, String model, byte[] cam1, byte[] cam2, byte[] expected, byte[] photo, String info) throws IOException {
        try {
            JSONArray content = new JSONArray();
            addImg(content, cam1, "Кадр камеры принтера:");
            addImg(content, cam2, "Кадр дополнительной камеры:");
            addImg(content, expected, "Как модель должна выглядеть (картинка нарезки, цвета = задуманные):");
            addImg(content, photo, "Фото-оригинал, по которому красили:");
            content.put(new JSONObject().put("type", "text").put("text", "Сведения о печати: " + info + "\nЕсть ли брак или несовпадение цвета/рисунка?"));
            JSONObject schema = new JSONObject().put("type", "object")
                    .put("properties", new JSONObject()
                            .put("failure", new JSONObject().put("type", "boolean"))
                            .put("mismatch", new JSONObject().put("type", "boolean"))
                            .put("confidence", new JSONObject().put("type", "number"))
                            .put("fix", new JSONObject().put("type", "string").put("enum", new JSONArray().put("none").put("remap").put("slower").put("pause_only")))
                            .put("reason", new JSONObject().put("type", "string")))
                    .put("required", new JSONArray().put("failure").put("mismatch").put("confidence").put("fix").put("reason"))
                    .put("additionalProperties", false);
            JSONObject body = new JSONObject().put("model", model).put("max_tokens", 4000).put("system", SYSTEM)
                    .put("output_config", new JSONObject().put("effort", "low").put("format", new JSONObject().put("type", "json_schema").put("schema", schema)))
                    .put("messages", new JSONArray().put(new JSONObject().put("role", "user").put("content", content)));
            boolean fallback = AiWatch.OPUS.equals(model);
            if (fallback) body.put("fallbacks", "default");
            JSONObject r = AiWatch.post(key, body, fallback);
            Verdict v = new Verdict();
            if (!"end_turn".equals(r.optString("stop_reason"))) { v.unknown = true; return v; }
            JSONArray blocks = r.optJSONArray("content");
            String json = null;
            if (blocks != null) for (int i = 0; i < blocks.length(); i++)
                if ("text".equals(blocks.getJSONObject(i).optString("type"))) json = blocks.getJSONObject(i).optString("text");
            if (json == null) { v.unknown = true; return v; }
            JSONObject o = new JSONObject(json);
            v.failure = o.optBoolean("failure"); v.mismatch = o.optBoolean("mismatch");
            v.confidence = o.optDouble("confidence", 0); v.fix = o.optString("fix", "none"); v.reason = o.optString("reason", "");
            return v;
        } catch (org.json.JSONException e) { throw new IOException("непонятный ответ ИИ", e); }
    }

    private static void addImg(JSONArray content, byte[] jpg, String label) throws org.json.JSONException {
        if (jpg == null || jpg.length == 0) return;
        String mt = jpg.length > 3 && (jpg[0] & 0xFF) == 0x89 && jpg[1] == 'P' ? "image/png" : "image/jpeg";
        content.put(new JSONObject().put("type", "text").put("text", label));
        content.put(new JSONObject().put("type", "image").put("source", new JSONObject().put("type", "base64").put("media_type", mt).put("data", AiWatch.b64(jpg))));
    }

    // ------------------------------------------------------------------ цвета → сопла по заправленному пластику
    static double dist(int a, int b) { return Colors.dist(a, b); }

    static double[] lab(int c) { return Colors.lab(c); }

    /**
     * Лучшее распределение цветов детали по соплам, где заправлен похожий пластик (перебор всех вариантов, сопел ≤ 4).
     * slot[i] — цвет пластика в сопле i (0 — пусто). Возвращает сопло для каждой группы; группы без цвета — как были.
     */
    public static int[] remap(List<ColorPlan.Group> groups, int[] slot) {
        int n = groups.size();
        int[] best = new int[n], cur = new int[n];
        for (int i = 0; i < n; i++) best[i] = groups.get(i).ext;
        double[] bestCost = {Double.MAX_VALUE};
        boolean[] used = new boolean[4];
        search(groups, slot, 0, cur, used, 0, best, bestCost);
        return best;
    }

    private static void search(List<ColorPlan.Group> g, int[] slot, int i, int[] cur, boolean[] used, double cost, int[] best, double[] bestCost) {
        if (cost >= bestCost[0]) return;
        if (i == g.size()) { bestCost[0] = cost; System.arraycopy(cur, 0, best, 0, cur.length); return; }
        for (int e = 0; e < 4; e++) {
            boolean share = used[e] && g.size() > 4;            // больше 4 цветов — можно делить сопло
            if (used[e] && !share) continue;
            if (slot[e] == 0) continue;                           // пустое сопло не берём
            int rgb = g.get(i).rgb;
            double c = rgb == 0 ? (e == g.get(i).ext ? 0 : 1) : dist(rgb, slot[e]) * Math.max(0.05, g.get(i).amount);
            boolean was = used[e];
            used[e] = true; cur[i] = e;
            search(g, slot, i + 1, cur, used, cost + c, best, bestCost);
            used[e] = was;
        }
    }

    /** Цвета деталей и какой пластик где — строкой для нейросети и сообщений. */
    public static String colorsInfo(List<Item> items, int[] slot, String[] mats) {
        StringBuilder sb = new StringBuilder();
        for (Item it : items) {
            sb.append(it.name).append(": ");
            for (ColorPlan.Group g : it.plan.groups)
                sb.append(String.format(Locale.ROOT, "цвет #%06X (%.0f%%) → сопло %d; ", g.rgb & 0xFFFFFF, g.amount / Math.max(1e-9, it.plan.total) * 100, g.ext + 1));
        }
        sb.append("заправлено: ");
        for (int e = 0; e < 4; e++) sb.append(String.format(Locale.ROOT, "сопло %d — %s%s; ", e + 1, slot[e] == 0 ? "пусто" : String.format("#%06X", slot[e] & 0xFFFFFF), mats != null && mats[e] != null ? " " + mats[e] : ""));
        return sb.toString();
    }

    // ------------------------------------------------------------------ продолжение без экрана (для автоисправления)
    public static final class Fix { public File file; public String name, report = ""; public Resume.Info info; }

    /**
     * Сохранённый стол → цвета по заправленному пластику → нарезка → только слои выше z.
     * slot — цвета пластика в соплах (0 — пусто), mats — материалы (null — как было).
     */
    public static Fix reslice(File sceneDir, File engine, JSONObject pack, int[] slot, String[] mats, double z, boolean noTower, File outDir) throws Exception {
        SliceJob.Options o = new SliceJob.Options();
        List<Item> items = Scene.load(sceneDir, o);
        StringBuilder rep = new StringBuilder();
        for (Item it : items) {
            int[] before = new int[it.plan.groups.size()];
            for (int i = 0; i < before.length; i++) before[i] = it.plan.groups.get(i).ext;
            int[] after = remap(it.plan.groups, slot);
            for (int i = 0; i < after.length; i++) {
                it.plan.groups.get(i).ext = after[i];
                if (after[i] != before[i]) rep.append(String.format(Locale.ROOT, "цвет #%06X: сопло %d → %d; ", it.plan.groups.get(i).rgb & 0xFFFFFF, before[i] + 1, after[i] + 1));
            }
        }
        for (int e = 0; e < 4; e++) {
            if (mats != null && mats[e] != null) for (String k : SliceJob.MATS) if (mats[e].toUpperCase(Locale.ROOT).startsWith(k)) o.mats[e] = k;
            if (slot[e] != 0) o.colors[e] = String.format("#%06X", slot[e] & 0xFFFFFF);
        }
        o.noTower = noTower;
        String out = Scene.output(sceneDir).replaceAll("(_prodolzhenie)*\\.gcode$", "") + "_prodolzhenie.gcode";
        out = SliceInfo.safeName(out);
        File work = new File(outDir, "agent_work");
        work.mkdirs();
        SliceJob.Result r = SliceJob.run(engine, pack, o, Item.partsFor(items), work, "full.gcode", null);
        Fix f = new Fix();
        f.name = out;
        f.file = new File(outDir, out);
        f.info = Resume.cut(r.gcode, f.file, z, 1.27);
        r.gcode.delete();
        Scene.save(sceneDir, items, o, out);                 // следующая супер-пауза — уже по новому файлу
        f.report = rep.length() == 0 ? "сопла оставлены как были" : rep.toString();
        return f;
    }

    /** Можно ли исправить цвет тем, что уже заправлено: changes — после переразложения хоть один цвет уходит в другое сопло;
     *  missing — задуманные цвета, похожего на которые нет ни в одном сопле (тогда исправлять нечем — только уведомить). */
    public static final class ColorCheck { public boolean changes; public List<String> missing = new ArrayList<>(); }
    static final double SIMILAR = 30 * 30;                 // «похожий пластик»: разница цвета до ~30 (Lab)
    public static ColorCheck colorCheck(File sceneDir, int[] slot) throws Exception {
        ColorCheck r = new ColorCheck();
        List<Item> items = Scene.load(sceneDir, new SliceJob.Options());
        for (Item it : items) {
            int[] after = remap(it.plan.groups, slot);
            for (int i = 0; i < after.length; i++) {
                ColorPlan.Group g = it.plan.groups.get(i);
                if (after[i] != g.ext) r.changes = true;
                if (g.rgb != 0 && (slot[after[i]] == 0 || dist(g.rgb, slot[after[i]]) > SIMILAR)) {
                    String c = String.format("#%06X", g.rgb & 0xFFFFFF);
                    if (!r.missing.contains(c)) r.missing.add(c);
                }
            }
        }
        return r;
    }

    /** Пластик по соплам из ответа принтера (matlStationInfo). */
    public static int[] slots(JSONObject d, String[] matsOut) {
        int[] s = new int[4];
        JSONObject ms = d == null ? null : d.optJSONObject("matlStationInfo");
        JSONArray a = ms == null ? null : ms.optJSONArray("slotInfos");
        if (a != null) for (int i = 0; i < a.length(); i++) {
            JSONObject o = a.optJSONObject(i);
            if (o == null) continue;
            int id = o.optInt("slotId", i + 1);
            if (id < 1 || id > 4 || !o.optBoolean("hasFilament", false)) continue;
            s[id - 1] = MeshIO.parseColor(o.optString("materialColor", "#808080"));
            if (s[id - 1] == 0) s[id - 1] = 0xFF808080;
            if (matsOut != null) matsOut[id - 1] = o.optString("materialName", "");
        }
        return s;
    }

    /** Ожидаемые температуры по файлу: {стол, макс. сопло для каждого используемого сопла…}; −1 — не нашли. */
    public static int[] expectedTemps(File gcode) throws IOException {
        int[] t = {-1, -1, -1, -1, -1};
        try (java.io.BufferedReader r = new java.io.BufferedReader(new java.io.FileReader(gcode))) {
            String l;
            int tool = 0;
            while ((l = r.readLine()) != null) {
                if (l.length() == 2 && l.charAt(0) == 'T' && Character.isDigit(l.charAt(1))) tool = l.charAt(1) - '0';
                if (l.startsWith("M190 S") || l.startsWith("M140 S")) { int v = (int) Double.parseDouble(l.substring(6).split(" ")[0]); if (v > 0) t[0] = v; }
                if (l.startsWith("M104") || l.startsWith("M109")) {
                    java.util.regex.Matcher s = java.util.regex.Pattern.compile("S(\\d+)").matcher(l), tt = java.util.regex.Pattern.compile("T(\\d)").matcher(l);
                    if (s.find()) { int v = Integer.parseInt(s.group(1)), k = tt.find() ? Integer.parseInt(tt.group(1)) : tool; if (k < 4 && v > 0) t[k + 1] = Math.max(t[k + 1], v); }
                }
            }
        }
        return t;
    }

    static List<String> list(String... s) { List<String> l = new ArrayList<>(); for (String x : s) l.add(x); return l; }
}
