package app.c5print;

import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Context;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Build;
import android.provider.MediaStore;

import org.json.JSONObject;

import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.Iterator;
import java.util.Map;

/** Копия настроек в «Загрузки» (PechatC5_nastroyki.json): переживает удаление приложения; восстановление — выбором файла. */
final class SettingsBackup {
    static final String NAME = "PechatC5_nastroyki.json";
    private static String lastSaved = "";

    static String dump(SharedPreferences p) {
        JSONObject o = new JSONObject();
        try {
            for (Map.Entry<String, ?> e : p.getAll().entrySet()) {
                Object v = e.getValue();
                if (v instanceof String && ((String) v).length() > 4000) continue;     // кадры, очереди и прочее тяжёлое — не нужно
                if (v instanceof java.util.Set) continue;
                JSONObject t = new JSONObject();
                t.put("t", v instanceof Boolean ? "b" : v instanceof Integer ? "i" : v instanceof Long ? "l" : v instanceof Float ? "f" : "s");
                t.put("v", v);
                o.put(e.getKey(), t);
            }
            o.put("_app", new JSONObject().put("t", "s").put("v", "PechatC5"));
        } catch (Exception ignored) { }
        return o.toString();
    }

    /** Сохранить, если что-то поменялось. Только Android 10+ (без разрешений). */
    static void save(Context c) {
        if (Build.VERSION.SDK_INT < 29) return;
        SharedPreferences p = c.getSharedPreferences("printer", Context.MODE_PRIVATE);
        if (p.getString("code", "").isEmpty()) return;                              // нечего беречь
        String s = dump(p);
        if (s.equals(lastSaved)) return;
        new Thread(() -> {
            try {
                ContentResolver cr = c.getContentResolver();
                Uri col = MediaStore.Downloads.EXTERNAL_CONTENT_URI;
                Uri uri = null;
                String old = p.getString("backupUri", "");
                if (!old.isEmpty()) uri = Uri.parse(old);
                OutputStream os = null;
                try { if (uri != null) os = cr.openOutputStream(uri, "wt"); } catch (Exception e) { os = null; }
                if (os == null) {
                    ContentValues v = new ContentValues();
                    v.put(MediaStore.MediaColumns.DISPLAY_NAME, NAME);
                    v.put(MediaStore.MediaColumns.MIME_TYPE, "application/json");
                    uri = cr.insert(col, v);
                    if (uri == null) return;
                    os = cr.openOutputStream(uri, "wt");
                    p.edit().putString("backupUri", uri.toString()).apply();
                }
                try (OutputStream o = os) { o.write(s.getBytes(StandardCharsets.UTF_8)); }
                lastSaved = s;
            } catch (Throwable ignored) { }
        }, "settings-backup").start();
    }

    /** Восстановить из выбранного файла. Возвращает число восстановленных настроек. */
    static int restore(Context c, Uri uri) throws Exception {
        byte[] b;
        try (InputStream in = c.getContentResolver().openInputStream(uri)) {
            java.io.ByteArrayOutputStream bo = new java.io.ByteArrayOutputStream();
            byte[] buf = new byte[8192]; int n;
            while ((n = in.read(buf)) > 0 && bo.size() < 2_000_000) bo.write(buf, 0, n);
            b = bo.toByteArray();
        }
        JSONObject o = new JSONObject(new String(b, StandardCharsets.UTF_8));
        if (!o.has("ip") && !o.has("code")) throw new Exception("это не файл настроек");
        SharedPreferences.Editor e = c.getSharedPreferences("printer", Context.MODE_PRIVATE).edit();
        int k = 0;
        for (Iterator<String> it = o.keys(); it.hasNext(); ) {
            String key = it.next();
            if (key.startsWith("_") || key.equals("backupUri")) continue;
            JSONObject t = o.optJSONObject(key);
            if (t == null) continue;
            switch (t.optString("t")) {
                case "b": e.putBoolean(key, t.optBoolean("v")); break;
                case "i": e.putInt(key, t.optInt("v")); break;
                case "l": e.putLong(key, t.optLong("v")); break;
                case "f": e.putFloat(key, (float) t.optDouble("v")); break;
                default: e.putString(key, t.optString("v"));
            }
            k++;
        }
        e.apply();
        return k;
    }
}
