package app.c5print;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;

/** Telegram Bot API — ровно то, что нужно мосту: приём команд, сообщения с кнопками, фото с камеры. */
public class Telegram {
    public static String BASE = "https://api.telegram.org";     // подменяется в тестах
    private final String token;

    public Telegram(String token) { this.token = token.trim(); }

    private String url(String method) { return BASE + "/bot" + token + "/" + method; }

    private static String readAll(InputStream in) throws IOException {
        if (in == null) return "";
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        byte[] b = new byte[8192];
        int n;
        while ((n = in.read(b)) > 0) bo.write(b, 0, n);
        return new String(bo.toByteArray(), StandardCharsets.UTF_8);
    }

    private JSONObject call(String method, JSONObject body, int readTimeout) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(url(method)).openConnection();
        try {
            c.setConnectTimeout(15000);
            c.setReadTimeout(readTimeout);
            c.setRequestMethod("POST");
            c.setDoOutput(true);
            c.setRequestProperty("Content-Type", "application/json");
            byte[] d = body.toString().getBytes(StandardCharsets.UTF_8);
            c.setFixedLengthStreamingMode(d.length);
            try (OutputStream os = c.getOutputStream()) { os.write(d); }
            int http;
            try { http = c.getResponseCode(); }
            catch (java.net.HttpRetryException e) { throw new IOException("Telegram не принял токен бота"); }   // 401 при потоковой отправке
            if (http == 401 || http == 404) throw new IOException("Telegram не принял токен бота");
            String t = readAll(http >= 400 ? c.getErrorStream() : c.getInputStream());
            JSONObject o;
            try { o = new JSONObject(t); } catch (Exception e) { throw new IOException("Telegram: ответ не JSON (HTTP " + http + ")"); }
            if (!o.optBoolean("ok")) {
                if (http == 401 || http == 404) throw new IOException("Telegram не принял токен бота");
                throw new IOException("Telegram: " + o.optString("description", "ошибка " + http));
            }
            return o;
        } finally { c.disconnect(); }
    }

    /** Длинный опрос: ждёт новые сообщения до timeout секунд. */
    public JSONArray updates(long offset, int timeout) throws IOException {
        try {
            JSONObject b = new JSONObject().put("offset", offset).put("timeout", timeout)
                    .put("allowed_updates", new JSONArray().put("message").put("callback_query"));
            return call("getUpdates", b, (timeout + 15) * 1000).optJSONArray("result");
        } catch (org.json.JSONException e) { throw new IOException(e); }
    }

    public String botName() throws IOException {
        return call("getMe", new JSONObject(), 15000).optJSONObject("result").optString("username");
    }

    /** buttons: строки кнопок, каждая кнопка {текст, данные}. */
    public static JSONObject keyboard(String[][][] rows) {
        try {
            JSONArray kb = new JSONArray();
            for (String[][] row : rows) {
                JSONArray r = new JSONArray();
                for (String[] b : row) r.put(new JSONObject().put("text", b[0]).put("callback_data", b[1]));
                kb.put(r);
            }
            return new JSONObject().put("inline_keyboard", kb);
        } catch (org.json.JSONException e) { throw new RuntimeException(e); }
    }

    public long send(long chat, String text, JSONObject markup) throws IOException {
        try {
            JSONObject b = new JSONObject().put("chat_id", chat).put("text", text).put("parse_mode", "HTML")
                    .put("disable_web_page_preview", true);
            if (markup != null) b.put("reply_markup", markup);
            return call("sendMessage", b, 20000).optJSONObject("result").optLong("message_id");
        } catch (org.json.JSONException e) { throw new IOException(e); }
    }

    public void edit(long chat, long msg, String text, JSONObject markup) throws IOException {
        try {
            JSONObject b = new JSONObject().put("chat_id", chat).put("message_id", msg).put("text", text).put("parse_mode", "HTML");
            if (markup != null) b.put("reply_markup", markup);
            call("editMessageText", b, 20000);
        } catch (org.json.JSONException e) { throw new IOException(e); }
    }

    public void answer(String callbackId, String text) {
        try { call("answerCallbackQuery", new JSONObject().put("callback_query_id", callbackId).put("text", text == null ? "" : text), 15000); }
        catch (Exception ignored) { }
    }

    public void document(long chat, byte[] data, String name, String caption) throws IOException {
        String bnd = "----c5tg" + System.nanoTime();
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        field(bo, bnd, "chat_id", Long.toString(chat));
        if (caption != null) field(bo, bnd, "caption", caption);
        bo.write(("--" + bnd + "\r\nContent-Disposition: form-data; name=\"document\"; filename=\"" + name + "\"\r\nContent-Type: application/octet-stream\r\n\r\n").getBytes(StandardCharsets.UTF_8));
        bo.write(data);
        bo.write(("\r\n--" + bnd + "--\r\n").getBytes(StandardCharsets.UTF_8));
        HttpURLConnection c = (HttpURLConnection) new URL(url("sendDocument")).openConnection();
        try {
            c.setConnectTimeout(15000);
            c.setReadTimeout(120000);
            c.setRequestMethod("POST");
            c.setDoOutput(true);
            c.setRequestProperty("Content-Type", "multipart/form-data; boundary=" + bnd);
            byte[] d = bo.toByteArray();
            c.setFixedLengthStreamingMode(d.length);
            try (OutputStream os = c.getOutputStream()) { os.write(d); }
            int http = c.getResponseCode();
            String t = readAll(http >= 400 ? c.getErrorStream() : c.getInputStream());
            if (http >= 400) throw new IOException("Telegram: файл не отправлен (" + http + ") " + t);
        } finally { c.disconnect(); }
    }

    public void photo(long chat, byte[] jpeg, String caption, JSONObject markup) throws IOException {
        String bnd = "----c5tg" + System.nanoTime();
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        try {
            field(bo, bnd, "chat_id", Long.toString(chat));
            if (caption != null) { field(bo, bnd, "caption", caption); field(bo, bnd, "parse_mode", "HTML"); }
            if (markup != null) field(bo, bnd, "reply_markup", markup.toString());
            bo.write(("--" + bnd + "\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"cam.jpg\"\r\nContent-Type: image/jpeg\r\n\r\n").getBytes(StandardCharsets.UTF_8));
            bo.write(jpeg);
            bo.write(("\r\n--" + bnd + "--\r\n").getBytes(StandardCharsets.UTF_8));
        } catch (IOException e) { throw e; }
        HttpURLConnection c = (HttpURLConnection) new URL(url("sendPhoto")).openConnection();
        try {
            c.setConnectTimeout(15000);
            c.setReadTimeout(60000);
            c.setRequestMethod("POST");
            c.setDoOutput(true);
            c.setRequestProperty("Content-Type", "multipart/form-data; boundary=" + bnd);
            byte[] d = bo.toByteArray();
            c.setFixedLengthStreamingMode(d.length);
            try (OutputStream os = c.getOutputStream()) { os.write(d); }
            int http = c.getResponseCode();
            String t = readAll(http >= 400 ? c.getErrorStream() : c.getInputStream());
            if (http >= 400) throw new IOException("Telegram: фото не отправлено (" + http + ") " + t);
        } finally { c.disconnect(); }
    }

    private static void field(ByteArrayOutputStream bo, String bnd, String name, String value) throws IOException {
        bo.write(("--" + bnd + "\r\nContent-Disposition: form-data; name=\"" + name + "\"\r\n\r\n" + value + "\r\n").getBytes(StandardCharsets.UTF_8));
    }

    static String esc(String s) { return s == null ? "" : s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"); }

    @SuppressWarnings("unused")
    private static String enc(String s) { try { return URLEncoder.encode(s, "UTF-8"); } catch (Exception e) { return s; } }
}
