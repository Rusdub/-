package app.c5print;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;

/**
 * Проверка кадра с камеры нейросетью Claude: «печать идёт нормально или явный брак?».
 * Запрос идёт напрямую в Claude API (HTTPS) ключом, который пользователь ввёл в настройках.
 * Сырой HTTP вместо SDK — приложение собирается без менеджера зависимостей.
 */
public class AiWatch {
    public static String BASE = "https://api.anthropic.com";          // подменяется в тестах
    public static final String OPUS = "claude-opus-5-5", HAIKU = "claude-haiku-5-5";

    public static class Result {
        public boolean problem;
        public double confidence;
        public String reason = "";
        public boolean unknown;          // модель не ответила по существу
    }

    private static final String SYSTEM =
            "Ты следишь за 3D-печатью по кадрам с камеры внутри принтера Flashforge Creator 5 Pro (FDM, четыре головки, "
            + "стол опускается вниз). Тебе дают один кадр и сведения о ходе печати. Реши, виден ли на кадре явный брак, "
            + "из-за которого печать надо остановить: «лапша» из пластика в воздухе или на столе, деталь оторвалась от стола или "
            + "сдвинулась, большой ком пластика на сопле, сопло печатает в воздухе, на столе пусто при заметном прогрессе. "
            + "Будь осторожен: ложная тревога стоит пользователю испорченной печати. Поддержки, кайма, черновая башня, нити-паутинки, "
            + "блики, тёмный или размытый кадр, головка, закрывающая деталь, — не брак. Если по кадру нельзя уверенно судить, "
            + "отвечай problem=false с низкой уверенностью. Поле reason — одно короткое предложение по-русски о том, что видно.";

    public static Result check(String apiKey, String model, byte[] jpeg, String progressInfo) throws IOException {
        try {
            JSONObject schema = new JSONObject()
                    .put("type", "object")
                    .put("properties", new JSONObject()
                            .put("problem", new JSONObject().put("type", "boolean"))
                            .put("confidence", new JSONObject().put("type", "number"))
                            .put("reason", new JSONObject().put("type", "string")))
                    .put("required", new JSONArray().put("problem").put("confidence").put("reason"))
                    .put("additionalProperties", false);
            JSONArray content = new JSONArray()
                    .put(new JSONObject().put("type", "image").put("source", new JSONObject()
                            .put("type", "base64").put("media_type", "image/jpeg").put("data", b64(jpeg))))
                    .put(new JSONObject().put("type", "text").put("text", "Ход печати: " + progressInfo + ". Есть ли явный брак?"));
            JSONObject body = new JSONObject()
                    .put("model", model)
                    .put("max_tokens", 4000)
                    .put("system", SYSTEM)
                    .put("output_config", new JSONObject().put("effort", "low")
                            .put("format", new JSONObject().put("type", "json_schema").put("schema", schema)))
                    .put("messages", new JSONArray().put(new JSONObject().put("role", "user").put("content", content)));
            boolean fallback = OPUS.equals(model);       // если модель отклонит запрос, сервер сам повторит его на запасной
            if (fallback) body.put("fallbacks", "default");

            HttpURLConnection c = (HttpURLConnection) new URL(BASE + "/v1/messages").openConnection();
            try {
                c.setConnectTimeout(15000);
                c.setReadTimeout(120000);
                c.setRequestMethod("POST");
                c.setDoOutput(true);
                c.setRequestProperty("Content-Type", "application/json");
                c.setRequestProperty("x-api-key", apiKey.trim());
                c.setRequestProperty("anthropic-version", "2026-10-21");
                if (fallback) c.setRequestProperty("anthropic-beta", "server-side-fallback-2026-07-01");
                byte[] data = body.toString().getBytes(StandardCharsets.UTF_8);
                c.setFixedLengthStreamingMode(data.length);
                try (OutputStream os = c.getOutputStream()) { os.write(data); }
                int http = c.getResponseCode();
                String text = readAll(http >= 400 ? c.getErrorStream() : c.getInputStream());
                if (http == 401 || http == 403) throw new IOException("ключ Claude API не принят (ошибка " + http + ")");
                if (http == 429) throw new IOException("превышен лимит запросов Claude API");
                if (http >= 400) {
                    String m = "";
                    try { m = new JSONObject(text).getJSONObject("error").optString("message", ""); } catch (Exception ignored) { }
                    throw new IOException("Claude API: ошибка " + http + (m.isEmpty() ? "" : " — " + m));
                }
                JSONObject r = new JSONObject(text);
                Result res = new Result();
                if (!"end_turn".equals(r.optString("stop_reason"))) { res.unknown = true; return res; }   // отказ или обрыв по длине
                JSONArray blocks = r.optJSONArray("content");
                String json = null;
                if (blocks != null) for (int i = 0; i < blocks.length(); i++)
                    if ("text".equals(blocks.getJSONObject(i).optString("type"))) json = blocks.getJSONObject(i).optString("text");
                if (json == null) { res.unknown = true; return res; }
                JSONObject o = new JSONObject(json);
                res.problem = o.optBoolean("problem", false);
                res.confidence = o.optDouble("confidence", 0);
                res.reason = o.optString("reason", "");
                return res;
            } finally { c.disconnect(); }
        } catch (org.json.JSONException e) { throw new IOException("непонятный ответ Claude API", e); }
    }

    /** Один запрос «кадр + вопрос» с ответом строго по JSON-схеме. null — модель отказалась или ответ оборвался. */
    public static JSONObject ask(String apiKey, String model, String system, byte[] jpeg, String question, JSONObject schema) throws IOException {
        try {
            JSONArray content = new JSONArray()
                    .put(new JSONObject().put("type", "image").put("source", new JSONObject()
                            .put("type", "base64").put("media_type", "image/jpeg").put("data", b64(jpeg))))
                    .put(new JSONObject().put("type", "text").put("text", question));
            JSONObject body = new JSONObject().put("model", model).put("max_tokens", 4000).put("system", system)
                    .put("output_config", new JSONObject().put("effort", "low").put("format", new JSONObject().put("type", "json_schema").put("schema", schema)))
                    .put("messages", new JSONArray().put(new JSONObject().put("role", "user").put("content", content)));
            boolean fallback = OPUS.equals(model);
            if (fallback) body.put("fallbacks", "default");
            JSONObject r = post(apiKey, body, fallback);
            if (!"end_turn".equals(r.optString("stop_reason"))) return null;
            JSONArray blocks = r.optJSONArray("content");
            if (blocks != null) for (int i = 0; i < blocks.length(); i++)
                if ("text".equals(blocks.getJSONObject(i).optString("type"))) return new JSONObject(blocks.getJSONObject(i).optString("text"));
            return null;
        } catch (org.json.JSONException e) { throw new IOException("непонятный ответ Claude API", e); }
    }

    private static JSONObject post(String apiKey, JSONObject body, boolean fallback) throws IOException, org.json.JSONException {
        HttpURLConnection c = (HttpURLConnection) new URL(BASE + "/v1/messages").openConnection();
        try {
            c.setConnectTimeout(15000);
            c.setReadTimeout(120000);
            c.setRequestMethod("POST");
            c.setDoOutput(true);
            c.setRequestProperty("Content-Type", "application/json");
            c.setRequestProperty("x-api-key", apiKey.trim());
            c.setRequestProperty("anthropic-version", "2026-10-21");
            if (fallback) c.setRequestProperty("anthropic-beta", "server-side-fallback-2026-07-01");
            byte[] data = body.toString().getBytes(StandardCharsets.UTF_8);
            c.setFixedLengthStreamingMode(data.length);
            try (OutputStream os = c.getOutputStream()) { os.write(data); }
            int http = c.getResponseCode();
            String text = readAll(http >= 400 ? c.getErrorStream() : c.getInputStream());
            if (http == 401 || http == 403) throw new IOException("ключ Claude API не принят (ошибка " + http + ")");
            if (http == 429) throw new IOException("превышен лимит запросов Claude API");
            if (http >= 400) {
                String m = "";
                try { m = new JSONObject(text).getJSONObject("error").optString("message", ""); } catch (Exception ignored) { }
                throw new IOException("Claude API: ошибка " + http + (m.isEmpty() ? "" : " — " + m));
            }
            return new JSONObject(text);
        } finally { c.disconnect(); }
    }

    /** Брак и качество для режима «Авто»: problem — явный брак; speed — «slower» / «same» / «faster». */
    public static class Quality { public boolean problem; public double confidence; public String speed = "same", reason = ""; }

    private static final String QSYSTEM = SYSTEM_BASE()
            + " Кроме брака оцени качество текущих слоёв для подбора скорости: если видны отклеивающиеся углы, наплывы, "
            + "нитки между деталями, рыхлые или провисающие слои — speed=slower; если печать аккуратная и деталь крупная и простая — "
            + "speed=faster; иначе same. Не меняй совет без видимой причины.";

    private static String SYSTEM_BASE() { return SYSTEM; }

    public static Quality quality(String apiKey, String model, byte[] jpeg, String progressInfo) throws IOException {
        try {
            JSONObject schema = new JSONObject().put("type", "object").put("additionalProperties", false)
                    .put("properties", new JSONObject()
                            .put("problem", new JSONObject().put("type", "boolean"))
                            .put("confidence", new JSONObject().put("type", "number"))
                            .put("speed", new JSONObject().put("type", "string").put("enum", new JSONArray().put("slower").put("same").put("faster")))
                            .put("reason", new JSONObject().put("type", "string")))
                    .put("required", new JSONArray().put("problem").put("confidence").put("speed").put("reason"));
            JSONObject o = ask(apiKey, model, QSYSTEM, jpeg, "Ход печати: " + progressInfo + ". Есть ли брак и какой совет по скорости?", schema);
            Quality q = new Quality();
            if (o == null) return q;
            q.problem = o.optBoolean("problem");
            q.confidence = o.optDouble("confidence", 0);
            q.speed = o.optString("speed", "same");
            q.reason = o.optString("reason");
            return q;
        } catch (org.json.JSONException e) { throw new IOException(e); }
    }

    private static String readAll(InputStream in) throws IOException {
        if (in == null) return "";
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        byte[] b = new byte[8192];
        int n;
        while ((n = in.read(b)) > 0) bo.write(b, 0, n);
        return new String(bo.toByteArray(), StandardCharsets.UTF_8);
    }

    private static final char[] B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/".toCharArray();

    static String b64(byte[] d) {                       // свой base64: один и тот же код на Android и в тестах
        StringBuilder s = new StringBuilder((d.length + 2) / 3 * 4);
        for (int i = 0; i < d.length; i += 3) {
            int b0 = d[i] & 0xFF, b1 = i + 1 < d.length ? d[i + 1] & 0xFF : 0, b2 = i + 2 < d.length ? d[i + 2] & 0xFF : 0;
            s.append(B64[b0 >> 2]).append(B64[(b0 & 3) << 4 | b1 >> 4]);
            s.append(i + 1 < d.length ? B64[(b1 & 15) << 2 | b2 >> 6] : '=');
            s.append(i + 2 < d.length ? B64[b2 & 63] : '=');
        }
        return s.toString();
    }
}
