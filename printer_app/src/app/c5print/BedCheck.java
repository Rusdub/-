package app.c5print;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.IOException;

/**
 * Проверка стола перед автоматической печатью.
 *  1) нейросеть Claude по кадру с камеры (если введён ключ): пусто ли, а если нет — где стоит предмет;
 *  2) без ключа — сравнение с запомненным кадром пустого стола (средняя разница яркости).
 * Если уверенности нет — считаем стол занятым: лучше не напечатать, чем напечатать поверх детали.
 */
public final class BedCheck {
    public static class Result {
        public boolean empty, sure;
        public double[][] occupied = new double[0][];     // занятые места в мм стола, (0,0) — передний левый угол
        public String reason = "";
    }

    private BedCheck() { }

    private static final String SYSTEM =
            "Ты смотришь на кадр камеры внутри 3D-принтера Flashforge Creator 5 Pro. Стол квадратный 256×256 мм, текстурная "
            + "пластина. Реши, пустой ли стол: есть ли на нём напечатанные детали, обрезки пластика, инструменты или другие предметы. "
            + "Блики, рисунок пластины, печатающая головка и тени — не предметы. Если стол не пуст, оцени, где лежат предметы, "
            + "прямоугольниками в долях стола: x0,x1 слева направо 0…1, y0,y1 от переднего края к заднему 0…1, с запасом. "
            + "Если не можешь уверенно судить (темно, стол не виден, кадр смазан) — empty=false и низкая уверенность. "
            + "reason — одно короткое предложение по-русски.";

    public static Result ai(String key, String model, byte[] jpeg) throws IOException {
        try {
            JSONObject box = new JSONObject().put("type", "object").put("additionalProperties", false)
                    .put("properties", new JSONObject().put("x0", num()).put("y0", num()).put("x1", num()).put("y1", num()))
                    .put("required", new JSONArray().put("x0").put("y0").put("x1").put("y1"));
            JSONObject schema = new JSONObject().put("type", "object").put("additionalProperties", false)
                    .put("properties", new JSONObject().put("empty", new JSONObject().put("type", "boolean"))
                            .put("confidence", num()).put("occupied", new JSONObject().put("type", "array").put("items", box))
                            .put("reason", new JSONObject().put("type", "string")))
                    .put("required", new JSONArray().put("empty").put("confidence").put("occupied").put("reason"));
            JSONObject o = AiWatch.ask(key, model, SYSTEM, jpeg, "Пустой ли стол? Где предметы?", schema);
            Result r = new Result();
            if (o == null) { r.reason = "нейросеть не дала ответа"; return r; }
            double conf = o.optDouble("confidence", 0);
            r.empty = o.optBoolean("empty") && conf >= 0.75;
            r.sure = conf >= 0.75;
            r.reason = o.optString("reason");
            JSONArray a = o.optJSONArray("occupied");
            if (a != null) {
                r.occupied = new double[a.length()][];
                for (int i = 0; i < a.length(); i++) {
                    JSONObject b = a.getJSONObject(i);
                    r.occupied[i] = new double[]{clamp(b.optDouble("x0")) * 256, clamp(b.optDouble("y0")) * 256,
                            clamp(b.optDouble("x1")) * 256, clamp(b.optDouble("y1")) * 256};
                }
            }
            return r;
        } catch (org.json.JSONException e) { throw new IOException(e); }
    }

    private static JSONObject num() throws org.json.JSONException { return new JSONObject().put("type", "number"); }

    private static double clamp(double v) { return Double.isNaN(v) ? 0 : Math.max(0, Math.min(1, v)); }

    /** Сравнение с эталоном пустого стола: яркости 64×48, средняя разница в нижних 2/3 кадра (там стол). */
    public static Result reference(int[] ref, int[] now) {
        Result r = new Result();
        if (ref == null || now == null || ref.length != now.length) { r.reason = "нет снимка пустого стола"; return r; }
        double sum = 0;
        int n = 0, w = 64, h = ref.length / 64;
        for (int y = h / 3; y < h; y++) for (int x = 0; x < w; x++) { sum += Math.abs(ref[y * w + x] - now[y * w + x]); n++; }
        double diff = sum / Math.max(n, 1);
        r.sure = diff < 6 || diff > 18;
        r.empty = diff < 6;
        r.reason = String.format(java.util.Locale.ROOT, "отличие от снимка пустого стола %.1f%s", diff,
                r.empty ? " — стол пуст" : diff > 18 ? " — на столе что-то есть" : " — не уверен");
        return r;
    }
}
