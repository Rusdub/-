package app.c5print;

import android.content.Context;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/** Наши модели: список с картинками лежит в репозитории (katalog/index.json), файлы скачиваются по нажатию. Список остаётся на телефоне и без интернета. */
final class Nashi {
    private Nashi() { }

    static final String[] KOREN = {"https://raw.githubusercontent.com/Rusdub/-/refs/heads/claude/3d-model-1l9gwg/", "https://github.com/Rusdub/-/raw/refs/heads/claude/3d-model-1l9gwg/"};
    static final long MESTO = 400_000_000L;                          // столько скачанных файлов держим на телефоне

    interface Hod { boolean idet(long done, long all); }             // false — отменить

    static File dir(Context c) { File f = new File(c.getFilesDir(), "nashi"); f.mkdirs(); return f; }
    static File foto(Context c, String t) { return new File(dir(c), t.replace('/', '_')); }

    static List<JSONObject> spisok(Context c) {
        List<JSONObject> o = new ArrayList<>();
        try {
            JSONArray a = new JSONObject(tekst(new File(dir(c), "index.json"))).getJSONArray("items");
            for (int i = 0; i < a.length(); i++) o.add(a.getJSONObject(i).put("_net", true));
        } catch (Exception ignored) { }
        return o;
    }

    /** Обновить список; true — он изменился. */
    static boolean obnovit(Context c) throws IOException {
        File t = new File(dir(c), "index.new"), f = new File(dir(c), "index.json");
        skachat("katalog/index.json", t, 0, null);
        String n = tekst(t);
        try { if (new JSONObject(n).getJSONArray("items").length() == 0) throw new IOException("список пуст"); } catch (org.json.JSONException e) { t.delete(); throw new IOException("список не прочитан"); }
        boolean nov = !f.exists() || !n.equals(tekst(f));
        if (!t.renameTo(f)) throw new IOException("нет места на телефоне");
        if (nov) { File[] q = dir(c).listFiles((d, s) -> s.startsWith("foto_")); if (q != null) for (File x : q) x.delete(); }       // картинки могли смениться
        return nov;
    }

    static boolean estFoto(Context c, String t) {
        File f = foto(c, t);
        if (f.exists()) return true;
        try { skachat("katalog/" + t, f, 0, null); return true; } catch (IOException e) { return false; }
    }

    static File mesto(Context c, JSONObject fl) { File d = new File(dir(c), "f"); d.mkdirs(); String p = fl.optString("path"); return new File(d, Integer.toHexString(p.hashCode()) + "_" + fl.optLong("bytes") + "_" + p.substring(p.lastIndexOf('/') + 1)); }
    static boolean skachan(Context c, JSONObject fl) { return mesto(c, fl).length() == fl.optLong("bytes", -1); }

    static File fail(Context c, JSONObject fl, Hod h) throws IOException {
        File f = mesto(c, fl);
        if (skachan(c, fl)) { f.setLastModified(System.currentTimeMillis()); return f; }
        chistka(f.getParentFile(), fl.optLong("bytes"));
        skachat(fl.optString("path"), f, fl.optLong("bytes"), h);
        return f;
    }

    private static void chistka(File d, long nado) {
        File[] q = d.listFiles();
        if (q == null) return;
        Arrays.sort(q, (a, b) -> Long.compare(a.lastModified(), b.lastModified()));
        long s = nado;
        for (File x : q) s += x.length();
        for (File x : q) { if (s <= MESTO) break; s -= x.length(); x.delete(); }
    }

    private static void skachat(String put, File out, long bytes, Hod h) throws IOException {
        StringBuilder u = new StringBuilder();
        for (String s : put.split("/")) u.append(u.length() == 0 ? "" : "/").append(URLEncoder.encode(s, "UTF-8").replace("+", "%20"));
        IOException e = null;
        for (String k : KOREN) {
            try { odin(k + u, out, bytes, h); return; }
            catch (Otmena x) { throw x; }
            catch (IOException x) { e = x; }
        }
        throw e;
    }

    static final class Otmena extends IOException { Otmena() { super("отменено"); } }

    private static void odin(String url, File out, long bytes, Hod h) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();          // сжатие gzip Android просит сам
        c.setConnectTimeout(12000); c.setReadTimeout(25000);
        File t = new File(out.getPath() + ".part");
        try {
            if (c.getResponseCode() != 200) throw new IOException(c.getResponseCode() == 404 ? "файла нет в репозитории" : "сервер ответил " + c.getResponseCode());
            long n = 0;
            try (InputStream in = c.getInputStream(); FileOutputStream o = new FileOutputStream(t)) {
                byte[] b = new byte[65536];
                int k;
                while ((k = in.read(b)) > 0) { o.write(b, 0, k); n += k; if (h != null && !h.idet(n, bytes)) throw new Otmena(); }
            }
            if (bytes > 0 && n != bytes) throw new IOException("скачалось не полностью");
            if (!t.renameTo(out)) throw new IOException("нет места на телефоне");
        } finally { t.delete(); c.disconnect(); }
    }

    private static String tekst(File f) throws IOException {
        try (InputStream in = new FileInputStream(f)) {
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            byte[] b = new byte[16384];
            int n;
            while ((n = in.read(b)) > 0) o.write(b, 0, n);
            return new String(o.toByteArray(), "UTF-8");
        }
    }
}
