package app.c5print;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;

/**
 * Модель по фото через Meshy (сайт, который делает 3D по картинке): фото → модель с текстурой (GLB) → дальше приложение
 * само очищает цвета и раскладывает по соплам. По желанию — раскраска Meshy «для многоцветной печати» (3MF).
 * Ключ — личный ключ API Meshy (meshy.ai → API). Без Android.
 */
public final class PhotoTo3D {
    public static final String BASE = "https://api.meshy.ai/openapi/v1/";
    /** Пробный ключ Meshy: отдаёт пример модели, кредиты не тратит — проверить, что всё работает. */
    public static final String TEST_KEY = "msy_dummy_api_key_for_test_mode_12345678";

    public interface Progress { void on(String stage, int percent); }

    public static final class Result { public File file; public String kind; public String note = ""; }

    final String key, base;
    public volatile boolean cancelled;

    public PhotoTo3D(String key) { this(key, BASE); }

    public PhotoTo3D(String key, String base) { this.key = key.trim(); this.base = base; }

    /** Создать задачу «фото → 3D». polycount — сколько треугольников (телефону — до ~150 тыс.). */
    public String create(byte[] jpeg, int polycount) throws IOException {
        JSONObject b = new JSONObject();
        try {
            b.put("image_url", "data:image/jpeg;base64," + base64(jpeg));
            b.put("ai_model", "latest");
            b.put("should_texture", true);
            b.put("enable_pbr", false);
            b.put("should_remesh", true);
            b.put("topology", "triangle");
            b.put("target_polycount", polycount);
            b.put("symmetry_mode", "auto");
        } catch (Exception e) { throw new IOException(e); }
        JSONObject r = call("POST", "image-to-3d", b);
        String id = r.optString("result", "");
        if (id.isEmpty()) throw new IOException("Meshy не вернул номер задачи");
        return id;
    }

    /** Многоцветная раскраска Meshy для печати: из готовой модели — 3MF с maxColors цветами. */
    public String createMultiColor(String taskId, int maxColors) throws IOException {
        JSONObject b = new JSONObject();
        try { b.put("input_task_id", taskId); b.put("max_colors", maxColors); } catch (Exception e) { throw new IOException(e); }
        String id = call("POST", "print/multi-color", b).optString("result", "");
        if (id.isEmpty()) throw new IOException("Meshy не вернул номер задачи раскраски");
        return id;
    }

    /** Ждать задачу (kind — "image-to-3d" или "print/multi-color"); вернуть её описание после SUCCEEDED. */
    public JSONObject await(String kind, String id, Progress p, int timeoutSec) throws IOException {
        long end = System.currentTimeMillis() + timeoutSec * 1000L;
        int fails = 0;
        while (true) {
            if (cancelled) throw new IOException("отменено");
            JSONObject t;
            try { t = call("GET", kind + "/" + id, null); fails = 0; }
            catch (IOException e) { if (++fails > 5 || e.getMessage() != null && e.getMessage().startsWith("Meshy:")) throw e; t = null; }
            if (t != null) {
                String st = t.optString("status", "");
                int pr = t.optInt("progress", 0);
                if (p != null) p.on(st, pr);
                if (st.equals("SUCCEEDED")) return t;
                if (st.equals("FAILED") || st.equals("CANCELED") || st.equals("EXPIRED")) {
                    JSONObject er = t.optJSONObject("task_error");
                    throw new IOException("Meshy: не получилось" + (er != null && !er.optString("message").isEmpty() ? " — " + er.optString("message") : ""));
                }
            }
            if (System.currentTimeMillis() > end) throw new IOException("Meshy думает слишком долго — попробуйте позже (задача сохранена)");
            try { Thread.sleep(4000); } catch (InterruptedException e) { throw new IOException("прервано"); }
        }
    }

    /** Ссылка на файл из model_urls (glb, 3mf…). */
    public static String url(JSONObject task, String fmt) {
        JSONObject u = task.optJSONObject("model_urls");
        return u == null ? "" : u.optString(fmt, "");
    }

    public void download(String url, File dst) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setConnectTimeout(20000);
        c.setReadTimeout(60000);
        try (InputStream in = c.getInputStream(); OutputStream out = new FileOutputStream(dst)) {
            byte[] buf = new byte[1 << 16];
            int n;
            while ((n = in.read(buf)) > 0) { if (cancelled) throw new IOException("отменено"); out.write(buf, 0, n); }
        } finally { c.disconnect(); }
    }

    JSONObject call(String method, String path, JSONObject body) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(base + path).openConnection();
        c.setRequestMethod(method);
        c.setConnectTimeout(20000);
        c.setReadTimeout(60000);
        c.setRequestProperty("Authorization", "Bearer " + key);
        c.setRequestProperty("Accept", "application/json");
        try {
            if (body != null) {
                c.setDoOutput(true);
                c.setRequestProperty("Content-Type", "application/json");
                try (OutputStream o = c.getOutputStream()) { o.write(body.toString().getBytes(StandardCharsets.UTF_8)); }
            }
            int code = c.getResponseCode();
            InputStream in = code < 400 ? c.getInputStream() : c.getErrorStream();
            String txt = in == null ? "" : read(in);
            if (code == 401) throw new IOException("Meshy: ключ не подходит — проверьте ключ API");
            if (code == 402) throw new IOException("Meshy: закончились кредиты на счёте Meshy");
            if (code == 429) throw new IOException("Meshy: слишком много запросов — подождите минуту");
            if (code >= 400) {
                String msg = txt;
                try { msg = new JSONObject(txt).optString("message", txt); } catch (Exception ignored) { }
                throw new IOException("Meshy: ошибка " + code + (msg.isEmpty() ? "" : " — " + msg));
            }
            try { return new JSONObject(txt); } catch (Exception e) { throw new IOException("Meshy: непонятный ответ"); }
        } finally { c.disconnect(); }
    }

    /** Base64 без java.util.Base64 (его нет на Android 7). */
    static String base64(byte[] d) {
        final char[] A = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/".toCharArray();
        StringBuilder sb = new StringBuilder((d.length + 2) / 3 * 4);
        for (int i = 0; i < d.length; i += 3) {
            int b0 = d[i] & 255, b1 = i + 1 < d.length ? d[i + 1] & 255 : 0, b2 = i + 2 < d.length ? d[i + 2] & 255 : 0;
            sb.append(A[b0 >> 2]).append(A[(b0 & 3) << 4 | b1 >> 4]);
            sb.append(i + 1 < d.length ? A[(b1 & 15) << 2 | b2 >> 6] : '=');
            sb.append(i + 2 < d.length ? A[b2 & 63] : '=');
        }
        return sb.toString();
    }

    static String read(InputStream in) throws IOException {
        ByteArrayOutputStream b = new ByteArrayOutputStream();
        byte[] buf = new byte[8192];
        int n;
        while ((n = in.read(buf)) > 0) b.write(buf, 0, n);
        return new String(b.toByteArray(), StandardCharsets.UTF_8);
    }

    /**
     * Всё сразу: фото → модель → (по желанию) раскраска Meshy для печати. Возвращает скачанный файл: 3MF, если раскраска
     * удалась, иначе GLB с текстурой (его приложение раскрасит само). taskOut[0] — номер задачи (чтобы продолжить).
     */
    public Result run(byte[] jpeg, int polycount, int colors, boolean meshyColors, File dir, Progress p, String[] taskOut, String resumeId) throws IOException {
        String id = resumeId != null && !resumeId.isEmpty() ? resumeId : create(jpeg, polycount);
        if (taskOut != null) taskOut[0] = id;
        JSONObject t = await("image-to-3d", id, (s, pr) -> { if (p != null) p.on("Делаю модель по фото", pr); }, 900);
        Result r = new Result();
        if (meshyColors) {
            try {
                String mid = createMultiColor(id, colors);
                JSONObject mt = await("print/multi-color", mid, (s, pr) -> { if (p != null) p.on("Раскраска для печати", pr); }, 600);
                String u3 = url(mt, "3mf");
                if (!u3.isEmpty()) {
                    if (p != null) p.on("Скачиваю 3MF", 100);
                    File f = new File(dir, "photo_" + id + ".3mf");
                    download(u3, f);
                    r.file = f; r.kind = "3mf";
                    return r;
                }
            } catch (IOException e) { r.note = "Раскраска Meshy не получилась (" + e.getMessage() + ") — раскрашу сам. "; }
        }
        String ug = url(t, "glb");
        if (ug.isEmpty()) throw new IOException("Meshy не дал файл GLB");
        if (p != null) p.on("Скачиваю модель", 100);
        File f = new File(dir, "photo_" + id + ".glb");
        download(ug, f);
        r.file = f; r.kind = "glb";
        return r;
    }
}
