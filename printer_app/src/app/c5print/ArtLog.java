package app.c5print;

import android.content.SharedPreferences;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;

/** Учёт художественной печати по видам: в начале файла метка «;ART_MODE:n», при старте запоминаем вид,
 *  в конце печати — допечатано (зелёная галочка) или нет (красный крестик). Счётчики и история по каждому виду. */
public final class ArtLog {
    private ArtLog() {}

    /** Вид печати из метки в начале G-кода, -1 — не художественная. */
    public static int modeOf(File f) {
        try (BufferedReader r = new BufferedReader(new FileReader(f))) {
            String l; int n = 0;
            while ((l = r.readLine()) != null && n++ < 300)
                if (l.startsWith(";ART_MODE:")) return Integer.parseInt(l.substring(10).trim());
        } catch (Throwable ignored) {}
        return -1;
    }

    /** Печать запущена: запомнить вид для имени файла на принтере. */
    public static void started(SharedPreferences sp, String name, File f) {
        int m = modeOf(f);
        if (m < 0) { sp.edit().remove("artCurName").apply(); return; }
        sp.edit().putString("artCurName", name).putInt("artCurMode", m).apply();
    }

    /** Печать кончилась: ok — допечатана. */
    public static void finished(SharedPreferences sp, String file, boolean ok) {
        String cur = sp.getString("artCurName", null);
        if (cur == null) return;
        String a = cur.replaceAll("\\.gcode(\\.3mf)?$", ""), b = file.replaceAll("\\.gcode(\\.3mf)?$", "");
        if (!b.isEmpty() && !a.equals(b) && !b.contains(a) && !a.contains(b)) return;
        int m = sp.getInt("artCurMode", -1);
        if (m < 0) return;
        try {
            JSONArray h = new JSONArray(sp.getString("artHist" + m, "[]"));
            h.put(new JSONObject().put("n", a).put("ok", ok).put("t", System.currentTimeMillis()));
            while (h.length() > 30) h.remove(0);
            sp.edit().putString("artHist" + m, h.toString())
                    .putInt((ok ? "artOk" : "artBad") + m, sp.getInt((ok ? "artOk" : "artBad") + m, 0) + 1)
                    .remove("artCurName").apply();
        } catch (Throwable ignored) {}
    }

    public static int ok(SharedPreferences sp, int m) { return sp.getInt("artOk" + m, 0); }
    public static int bad(SharedPreferences sp, int m) { return sp.getInt("artBad" + m, 0); }
    public static JSONArray hist(SharedPreferences sp, int m) {
        try { return new JSONArray(sp.getString("artHist" + m, "[]")); } catch (Throwable e) { return new JSONArray(); }
    }
}
