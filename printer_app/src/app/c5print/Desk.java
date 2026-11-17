package app.c5print;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.zip.ZipEntry;
import java.util.zip.ZipOutputStream;

/** Связь телефона с ноутбуком-мостом по Wi-Fi: поиск, привязка по коду, отправка стола и файла печати. Без Android. */
public final class Desk {
    public static final int PORT = 18089;
    private Desk() { }

    public static final class Found { public String ip, name; public boolean paired; }

    static String get(String url, int timeout) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        try {
            c.setConnectTimeout(timeout); c.setReadTimeout(timeout * 3);
            return read(c.getResponseCode() >= 400 ? c.getErrorStream() : c.getInputStream());
        } finally { c.disconnect(); }
    }

    static String read(InputStream in) throws IOException {
        if (in == null) return "";
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        byte[] b = new byte[8192]; int n;
        while ((n = in.read(b)) > 0) bo.write(b, 0, n);
        in.close();
        return new String(bo.toByteArray(), StandardCharsets.UTF_8);
    }

    /** Ноутбуки-мосты в домашней сети (prefix — «192.168.0.»). */
    public static List<Found> find(String prefix) {
        List<Found> r = Collections.synchronizedList(new ArrayList<>());
        ExecutorService ex = Executors.newFixedThreadPool(48);
        for (int i = 1; i < 255; i++) {
            final String ip = prefix + i;
            ex.execute(() -> {
                try {
                    JSONObject o = new JSONObject(get("http://" + ip + ":" + PORT + "/hello", 500));
                    if (!"c5most".equals(o.optString("app"))) return;
                    Found f = new Found(); f.ip = ip; f.name = o.optString("name", ip); f.paired = o.optBoolean("paired");
                    r.add(f);
                } catch (Throwable ignored) { }
            });
        }
        ex.shutdown();
        try { ex.awaitTermination(15, TimeUnit.SECONDS); } catch (InterruptedException ignored) { }
        return new ArrayList<>(r);
    }

    /** Отправить настройки. code — 4 цифры с экрана ноутбука (или пусто, если уже привязан и есть token). Ответ: token, name, tgCode. */
    public static JSONObject pair(String ip, String code, String token, JSONObject settings) throws IOException {
        try {
            byte[] body = new JSONObject().put("pairCode", code == null ? "" : code).put("settings", settings).toString().getBytes(StandardCharsets.UTF_8);
            JSONObject r = new JSONObject(post("http://" + ip + ":" + PORT + "/pair", token, body, null, 8000));
            if (r.has("error")) throw new IOException(r.getString("error"));
            return r;
        } catch (org.json.JSONException e) { throw new IOException("ноутбук ответил непонятно"); }
    }

    static String post(String url, String token, byte[] body, File file, int timeout) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        try {
            c.setConnectTimeout(timeout); c.setReadTimeout(120000);
            c.setRequestMethod("POST"); c.setDoOutput(true);
            if (token != null && !token.isEmpty()) c.setRequestProperty("X-Token", token);
            if (file != null) {
                c.setFixedLengthStreamingMode(file.length());
                try (OutputStream o = c.getOutputStream(); InputStream in = new FileInputStream(file)) { byte[] b = new byte[65536]; int n; while ((n = in.read(b)) > 0) o.write(b, 0, n); }
            } else {
                c.setFixedLengthStreamingMode(body.length);
                try (OutputStream o = c.getOutputStream()) { o.write(body); }
            }
            int code = c.getResponseCode();
            String t = read(code >= 400 ? c.getErrorStream() : c.getInputStream());
            if (code == 403) {
                String m = "";
                try { m = new JSONObject(t).optString("error", ""); } catch (Exception ignored) { }
                throw new IOException(m.contains("код") ? "неверный код — посмотрите 4 цифры на экране ноутбука" : "ноутбук не принял — подключите его заново");
            }
            return t;
        } finally { c.disconnect(); }
    }

    /** Стол последней нарезки (папка scene) — одним zip. */
    public static void pushScene(String ip, String token, File sceneDir) throws IOException {
        File zip = new File(sceneDir.getParentFile(), "scene_push.zip");
        try (ZipOutputStream z = new ZipOutputStream(new java.io.FileOutputStream(zip))) {
            File[] fs = sceneDir.listFiles();
            if (fs != null) for (File f : fs) {
                if (!f.isFile()) continue;
                z.putNextEntry(new ZipEntry(f.getName()));
                try (InputStream in = new FileInputStream(f)) { byte[] b = new byte[65536]; int n; while ((n = in.read(b)) > 0) z.write(b, 0, n); }
                z.closeEntry();
            }
        }
        try { post("http://" + ip + ":" + PORT + "/scene", token, null, zip, 5000); } finally { zip.delete(); }
    }

    public static void pushPrint(String ip, String token, File gcode, String name) throws IOException {
        post("http://" + ip + ":" + PORT + "/lastprint?name=" + java.net.URLEncoder.encode(name, "UTF-8"), token, null, gcode, 5000);
    }

    /** Ноутбук на связи? (для того, чтобы телефонный агент не дублировал ноутбучного). */
    public static boolean alive(String ip) {
        try { return new JSONObject(get("http://" + ip + ":" + PORT + "/hello", 1500)).optBoolean("paired"); } catch (Throwable e) { return false; }
    }
}
