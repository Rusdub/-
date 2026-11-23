package app.c5print;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.util.Locale;

/**
 * «Чёрный ящик» печати: всё, что принтер сообщает (файл, слой, доля, температуры всех сопел, стола, камеры, скорость),
 * плюс точное место по файлу (X, Y, Z, головка, температуры из файла). Пишется непрерывно — после отключения света
 * остаётся последняя запись, и с неё собирается продолжение.
 */
final class BlackBox {
    private BlackBox() { }

    /** Записать состояние принтера (быстро, каждый опрос). */
    static void record(SharedPreferences prefs, JSONObject d) {
        if (d == null || d.optInt("printLayer", 0) <= 0) return;
        JSONObject t = new JSONObject();
        try {
            t.put("n", d.optJSONArray("nozzleTemps")).put("nt", d.optJSONArray("nozzleTargetTemps"))
                    .put("b", d.optDouble("platTemp", 0)).put("bt", d.optDouble("platTargetTemp", 0))
                    .put("c", d.optDouble("chamberTemp", 0)).put("sp", d.optDouble("printSpeedAdjust", 100))
                    .put("dur", d.optDouble("printDuration", 0)).put("tl", d.optInt("targetPrintLayer", 0));
        } catch (Exception ignored) { }
        prefs.edit().putString("runFile", d.optString("printFileName", "")).putInt("runLayer", d.optInt("printLayer", 0))
                .putString("runProgS", String.valueOf(d.optDouble("printProgress", 0))).putFloat("runProg", (float) d.optDouble("printProgress", 0))
                .putString("runTemps", t.toString()).putLong("runAt", System.currentTimeMillis()).apply();
    }

    /** Локальная копия печатаемого файла (её отправляло приложение), или null. */
    static File localFile(Context c, SharedPreferences prefs, String fn) {
        File lp = new File(c.getFilesDir(), "lastprint.gcode");
        if (lp.exists() && fn.equals(prefs.getString("lastPrintName", ""))) return lp;
        File s = new File(new File(c.getFilesDir(), "sliced"), fn);
        return s.exists() ? s : null;
    }

    /** Точное место по файлу для последней записи (медленно — в фоне, раз в несколько секунд). */
    static Resume.Point locate(Context c, SharedPreferences prefs) {
        String fn = prefs.getString("runFile", "");
        File f = localFile(c, prefs, fn);
        if (f == null) return null;
        double prog;
        try { prog = Double.parseDouble(prefs.getString("runProgS", "0")); } catch (Exception e) { prog = prefs.getFloat("runProg", 0); }
        try {
            Resume.Point p = Resume.locate(f, (long) (prog * f.length()), prefs.getInt("runLayer", 0));
            prefs.edit().putString("runPt", String.format(Locale.ROOT, "%.2f %.2f %.2f %d %d %s", p.x, p.y, p.z, p.tool, p.layer,
                    p.note.startsWith("точно") ? "exact" : "layer")).apply();
            return p;
        } catch (Exception e) { return null; }
    }

    /** Всё записанное — одной-двумя строками для экрана и уведомления. */
    static String line(SharedPreferences prefs) {
        long at = prefs.getLong("runAt", 0);
        if (at == 0) return "";
        StringBuilder s = new StringBuilder();
        s.append("⚡ Записано ").append(new java.text.SimpleDateFormat("HH:mm:ss", Locale.ROOT).format(new java.util.Date(at)))
                .append(" · слой ").append(prefs.getInt("runLayer", 0))
                .append(String.format(Locale.ROOT, " · %.2f%%", prefs.getFloat("runProg", 0) * 100));
        String pt = prefs.getString("runPt", "");
        if (!pt.isEmpty()) {
            String[] q = pt.split(" ");
            if (q.length >= 6) s.append(String.format(Locale.ROOT, "\nСопло T%d: X %s · Y %s · Z %s мм%s", Integer.parseInt(q[3]) + 1, q[0], q[1], q[2],
                    q[5].equals("exact") ? "" : " (начало слоя)"));
        }
        try {
            JSONObject t = new JSONObject(prefs.getString("runTemps", "{}"));
            JSONArray n = t.optJSONArray("n"), nt = t.optJSONArray("nt");
            if (n != null) {
                s.append("\nСопла:");
                for (int i = 0; i < n.length(); i++) {
                    double tg = nt != null && i < nt.length() ? nt.optDouble(i, 0) : 0;
                    s.append(String.format(Locale.ROOT, " %d) %.0f°%s", i + 1, n.optDouble(i, 0), tg > 0 ? "→" + Math.round(tg) : ""));
                }
            }
            s.append(String.format(Locale.ROOT, "\nСтол %.0f°→%.0f · камера %.0f° · скорость %.0f%%", t.optDouble("b", 0), t.optDouble("bt", 0), t.optDouble("c", 0), t.optDouble("sp", 100)));
        } catch (Exception ignored) { }
        return s.toString();
    }
}
