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
        long now = System.currentTimeMillis();
        int layer = d.optInt("printLayer", 0), was = prefs.getInt("runLayer", -1);
        SharedPreferences.Editor ed = prefs.edit();
        boolean sameFile = d.optString("printFileName", "").equals(prefs.getString("runFile", ""));
        if (layer != was || !sameFile) {                                  // новый слой: когда он начался (если переход видели вживую)
            boolean seen = sameFile && layer == was + 1 && now - prefs.getLong("runAt", 0) < 30000;
            long prevAt = prefs.getLong("runLayerAt", 0);
            if (seen && prefs.getBoolean("runLayerAtSure", false) && prevAt > 0) ed.putInt("runPrevLayer", was).putLong("runPrevDur", now - prevAt);
            else if (!seen) ed.remove("runPrevDur");
            ed.putLong("runLayerAt", now).putBoolean("runLayerAtSure", seen);
        }
        ed.apply();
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
            Resume.Point p = null;
            int layer = prefs.getInt("runLayer", 0);
            if (prefs.getBoolean("runLayerAtSure", false) && prefs.getLong("runPrevDur", 0) > 0) {   // по времени внутри слоя
                double inLayer = (prefs.getLong("runAt", 0) - prefs.getLong("runLayerAt", 0)) / 1000.0;
                p = Resume.locateByTime(f, layer, inLayer, prefs.getLong("runPrevDur", 0) / 1000.0);
            }
            if (p == null) p = Resume.locate(f, (long) (prog * f.length()), layer);
            prefs.edit().putString("runPt", String.format(Locale.ROOT, "%.2f %.2f %.2f %d %d %s", p.x, p.y, p.z, p.tool, p.layer,
                    p.note.startsWith("начала") || p.note.startsWith("с начала") ? "layer" : "exact")).apply();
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
        String live = liveLine(prefs);
        String pt = prefs.getString("runPt", "");
        if (!live.isEmpty()) s.append("\n").append(live);
        else if (!pt.isEmpty()) {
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

    // ---------- место сопла «вживую»: ходы текущего слоя из файла + время с начала слоя
    private static volatile Resume.Index ix;
    private static volatile String ixKey = "";
    private static volatile Resume.Timeline tl;
    private static volatile boolean building;

    /** Подготовить в фоне: разметку файла (один раз) и ходы текущего слоя (раз на слой). */
    static void ensure(Context c, SharedPreferences prefs) {
        if (building) return;
        String fn = prefs.getString("runFile", "");
        File f = localFile(c, prefs, fn);
        if (f == null) return;
        int layer = prefs.getInt("runLayer", 0);
        String key = f.getPath() + ":" + f.length() + ":" + fn;
        boolean needIx = ix == null || !key.equals(ixKey);
        if (!needIx && tl != null && tl.layer == layer) return;
        building = true;
        new Thread(() -> {
            try {
                if (needIx) { ix = Resume.index(f); ixKey = key; tl = null; }
                tl = Resume.timeline(f, ix, layer);
            } catch (Throwable ignored) { }
            finally { building = false; }
        }).start();
    }

    /** Где сопло в момент at (мс): {x, y, z, головка} или null. Масштаб времени — по прошлому слою (или по скорости печати). */
    static float[] where(SharedPreferences prefs, long at) {
        Resume.Timeline t = tl;
        Resume.Index i = ix;
        int layer = prefs.getInt("runLayer", 0);
        if (t == null || i == null || t.layer != layer || t.t.length == 0) return null;
        double k;
        long prevDur = prefs.getLong("runPrevDur", 0);
        if (prevDur > 0 && layer >= 2 && i.est[layer - 2] > 0) k = Math.max(0.5, Math.min(4, prevDur / 1000.0 / i.est[layer - 2]));
        else {
            double sp = 100;
            try { sp = new JSONObject(prefs.getString("runTemps", "{}")).optDouble("sp", 100); } catch (Exception ignored) { }
            k = 100.0 / Math.max(10, sp);
        }
        double in = (at - prefs.getLong("runLayerAt", at)) / 1000.0 / k;
        int a = java.util.Arrays.binarySearch(t.t, in);
        if (a < 0) a = -a - 1;
        if (a >= t.t.length) a = t.t.length - 1;
        float px, py, pz;
        if (a == 0) { px = t.x[0]; py = t.y[0]; pz = t.z[0]; }
        else {                                                                       // между концами ходов — плавно
            double f0 = t.t[a - 1], f1 = t.t[a], u = f1 > f0 ? Math.max(0, Math.min(1, (in - f0) / (f1 - f0))) : 1;
            px = (float) (t.x[a - 1] + (t.x[a] - t.x[a - 1]) * u); py = (float) (t.y[a - 1] + (t.y[a] - t.y[a - 1]) * u); pz = (float) (t.z[a - 1] + (t.z[a] - t.z[a - 1]) * u);
        }
        return new float[]{px, py, pz, t.tool[a]};
    }

    /** Запомнить место на момент последней записи (для продолжения после обрыва). */
    static void savePoint(SharedPreferences prefs) {
        float[] w = where(prefs, prefs.getLong("runAt", 0));
        if (w != null) prefs.edit().putString("runPt", String.format(Locale.ROOT, "%.2f %.2f %.2f %d %d %s", w[0], w[1], w[2], (int) w[3], prefs.getInt("runLayer", 0),
                prefs.getBoolean("runLayerAtSure", false) ? "exact" : "layer")).apply();
    }

    /** Строка «сопло сейчас» — пересчитывается каждую секунду. */
    static String liveLine(SharedPreferences prefs) {
        float[] w = where(prefs, System.currentTimeMillis());
        if (w == null) return building ? "Сопло: размечаю файл печати…" : "";
        return String.format(Locale.ROOT, "Сопло T%d сейчас ≈ X %.1f · Y %.1f · Z %.2f мм%s", (int) w[3] + 1, w[0], w[1], w[2],
                prefs.getBoolean("runLayerAtSure", false) ? "" : " (начало слоя не застал — грубо)");
    }
}
