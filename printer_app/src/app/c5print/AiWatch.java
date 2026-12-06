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
 * Проверка кадра с камеры нейросетью: «печать идёт нормально или явный брак?».
 * Запрос идёт напрямую в Claude API или Google Gemini (HTTPS) ключом, который пользователь ввёл в настройках.
 * Сырой HTTP вместо SDK — приложение собирается без менеджера зависимостей.
 */
public class AiWatch {
    /** Временный сбой у сервиса ИИ (перегружен, 5xx, нет ответа) — не поломка: проверка пропускается и повторяется позже. */
    public static class Busy extends IOException { public Busy(String m) { super(m); } }

    /** Код HTTP → понятное объяснение по-русски (сообщения сервисов приходят на английском — их не показываем). */
    static String ruHttp(String who, int http) {
        String why = http == 400 ? "сервис не понял запрос" : http == 404 ? "модель не найдена — выберите другую в настройках ИИ"
                : http == 413 ? "кадр слишком большой" : http >= 500 ? "сбой на стороне сервиса" : "запрос отклонён";
        return who + ": " + why + " (код " + http + ")";
    }

    public static String BASE = "https://api.anthropic.com";          // подменяется в тестах
    public static final String OPUS = "claude-opus-5-5", HAIKU = "claude-haiku-5-5";
    public static String GBASE = "https://generativelanguage.googleapis.com";   // Google Gemini (ключ из aistudio.google.com)
    public static final String GEMINI_LITE = "gemini-flash-lite-latest", GEMINI = "gemini-flash-latest";
    static boolean gemini(String model) { return model != null && model.startsWith("gemini"); }
    /** Модель по ключу: ключ Google (AIza…) — Gemini, ключ Claude (sk-ant…) — Claude. Сохранённый выбор, если подходит к ключу. */
    public static String model(String saved, String key) {
        boolean g = isGoogle(key);
        if (saved != null && !saved.isEmpty() && gemini(saved) == g) return saved;
        return g ? GEMINI_LITE : OPUS;
    }
    /** Ключ Claude всегда начинается с sk-ant-; всё остальное считаем ключом Google AI Studio. */
    public static boolean isGoogle(String key) { key = key == null ? "" : key.trim(); return !key.isEmpty() && !key.startsWith("sk-ant"); }
    public static String provider(String model) { return gemini(model) ? "Google Gemini" : "Claude API"; }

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
            JSONObject o = ask(apiKey, model, SYSTEM, jpeg, "Ход печати: " + progressInfo + ". Есть ли явный брак?", schema);
            Result res = new Result();
            if (o == null) { res.unknown = true; return res; }
            res.problem = o.optBoolean("problem", false);
            res.confidence = o.optDouble("confidence", 0);
            res.reason = o.optString("reason", "");
            return res;
        } catch (org.json.JSONException e) { throw new IOException("непонятный ответ ИИ", e); }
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
        } catch (org.json.JSONException e) { throw new IOException("непонятный ответ ИИ", e); }
    }

    static JSONObject post(String apiKey, JSONObject body, boolean fallback) throws IOException, org.json.JSONException {
        if (gemini(body.optString("model"))) return geminiPost(apiKey, body);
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
            if (http == 401 || http == 403) throw new IOException("ключ Claude API не принят (ошибка " + http + "). Ключ Claude начинается с sk-ant-, ключ Google — с AIza");
            if (http == 429) throw new IOException("превышен лимит запросов Claude API");
            if (http == 529 || http >= 500) throw new Busy("Claude API сейчас перегружен (код " + http + ") — это временно и не у вас. Проверка пропущена, повторю через несколько минут");
            if (http >= 400) throw new IOException(ruHttp("Claude API", http));
            return new JSONObject(text);
        } finally { c.disconnect(); }
    }

    // ------------------------------------------------------------------ Google Gemini
    /** Тот же запрос (в форме Claude Messages) — в Gemini generateContent; ответ приводится к форме Claude: stop_reason + content[text]. */
    static JSONObject geminiPost(String apiKey, JSONObject body) throws IOException, org.json.JSONException {
        String model = body.getString("model");
        JSONArray parts = new JSONArray();
        JSONArray content = body.getJSONArray("messages").getJSONObject(0).getJSONArray("content");
        for (int i = 0; i < content.length(); i++) {
            JSONObject b = content.getJSONObject(i);
            if ("text".equals(b.optString("type"))) parts.put(new JSONObject().put("text", b.getString("text")));
            else if ("image".equals(b.optString("type"))) {
                JSONObject src = b.getJSONObject("source");
                parts.put(new JSONObject().put("inline_data", new JSONObject().put("mime_type", src.getString("media_type")).put("data", src.getString("data"))));
            }
        }
        JSONObject schema = body.optJSONObject("output_config") == null ? null
                : body.getJSONObject("output_config").optJSONObject("format") == null ? null : body.getJSONObject("output_config").getJSONObject("format").optJSONObject("schema");
        boolean withSchema = schema != null;
        int busy = 0;
        for (int attempt = 0; attempt < 7; attempt++) {
            JSONObject gc = new JSONObject().put("responseMimeType", "application/json").put("temperature", 0.2);
            JSONArray ps = new JSONArray(parts.toString());
            if (schema != null) {
                if (withSchema) gc.put("responseJsonSchema", schema);
                else ps.put(new JSONObject().put("text", "Ответь только JSON-объектом по схеме: " + schema));
            }
            JSONObject req = new JSONObject().put("contents", new JSONArray().put(new JSONObject().put("role", "user").put("parts", ps)))
                    .put("generationConfig", gc);
            if (!body.optString("system").isEmpty())
                req.put("systemInstruction", new JSONObject().put("parts", new JSONArray().put(new JSONObject().put("text", body.getString("system")))));
            HttpURLConnection c = (HttpURLConnection) new URL(GBASE + "/v1beta/models/" + model + ":generateContent").openConnection();
            int http; String text;
            try {
                c.setConnectTimeout(15000);
                c.setReadTimeout(120000);
                c.setRequestMethod("POST");
                c.setDoOutput(true);
                c.setRequestProperty("Content-Type", "application/json");
                c.setRequestProperty("x-goog-api-key", apiKey.trim());
                byte[] data = req.toString().getBytes(StandardCharsets.UTF_8);
                c.setFixedLengthStreamingMode(data.length);
                try (OutputStream os = c.getOutputStream()) { os.write(data); }
                http = c.getResponseCode();
                text = readAll(http >= 400 ? c.getErrorStream() : c.getInputStream());
            } catch (java.net.SocketTimeoutException | java.net.UnknownHostException | java.net.ConnectException e) {
                throw new Busy("нет ответа от Google AI (интернет или сервис) — проверка пропущена, повторю позже");
            } finally { c.disconnect(); }
            String m = "";
            if (http >= 400) try { m = new JSONObject(text).getJSONObject("error").optString("message", ""); } catch (Exception ignored) { }
            if (http == 401 || http == 403 || (http == 400 && (m.contains("API key") || text.contains("API_KEY_INVALID"))))
                throw new IOException("ключ Google AI не принят (ошибка " + http + ")");
            if (http == 429) throw new IOException("исчерпан лимит запросов Google AI (бесплатный — в сутки/минуту); проверки отложены");
            if (http == 404 && model.endsWith("-latest")) { model = model.equals(GEMINI) ? "gemini-2.5-flash" : "gemini-2.5-flash-lite"; continue; }
            if (http == 400 && withSchema && (m.toLowerCase().contains("schema") || m.contains("responseJsonSchema"))) { withSchema = false; continue; }
            if (http >= 500) {                                         // 503 «high demand» и т.п.: подождать и попробовать другую модель
                if (++busy >= 4) throw new Busy("Google AI сейчас перегружен (код " + http + ") — у Google временно не хватает мощности, это не у вас. Проверка пропущена, повторю через несколько минут");
                try { Thread.sleep(busy * 3000L); } catch (InterruptedException ie) { throw new Busy("проверка прервана"); }
                model = model.contains("lite") ? (busy % 2 == 1 ? "gemini-2.5-flash-lite" : GEMINI_LITE) : (busy % 2 == 1 ? "gemini-2.5-flash" : GEMINI);
                continue;
            }
            if (http >= 400) throw new IOException(ruHttp("Google AI", http));
            JSONObject r = new JSONObject(text);
            JSONArray cands = r.optJSONArray("candidates");
            JSONObject out = new JSONObject();
            if (cands == null || cands.length() == 0 || !"STOP".equals(cands.getJSONObject(0).optString("finishReason"))) return out.put("stop_reason", "refusal");
            StringBuilder sb = new StringBuilder();
            JSONArray rp = cands.getJSONObject(0).optJSONObject("content") == null ? null : cands.getJSONObject(0).getJSONObject("content").optJSONArray("parts");
            if (rp != null) for (int i = 0; i < rp.length(); i++)
                if (!rp.getJSONObject(i).optBoolean("thought")) sb.append(rp.getJSONObject(i).optString("text"));
            String t = sb.toString().trim();
            if (t.startsWith("```")) t = t.replaceAll("^```(json)?\\s*", "").replaceAll("\\s*```$", "");
            return out.put("stop_reason", "end_turn").put("content", new JSONArray().put(new JSONObject().put("type", "text").put("text", t)));
        }
        throw new IOException("Google AI: не удалось получить ответ");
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
