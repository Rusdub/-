package app.c5print;

import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.Locale;

/** Себестоимость печати: пластик по цене за кг, электричество, износ, прочее. Цены — в настройках (prefs). */
final class Cost {
    static final String[] MATS = {"PLA", "PETG", "ABS", "ASA", "TPU", "Другой"};
    static final float[] DEF = {1400, 1500, 1500, 2200, 2600, 1700};

    static float price(SharedPreferences p, String mat) {
        String m = mat == null ? "" : mat.toUpperCase(Locale.ROOT);
        for (int i = 0; i < MATS.length - 1; i++) if (m.contains(MATS[i])) return p.getFloat("price_" + MATS[i], DEF[i]);
        return p.getFloat("price_Другой", DEF[MATS.length - 1]);
    }
    static float tariff(SharedPreferences p) { return p.getFloat("costKwh", 6.5f); }
    static float watts(SharedPreferences p) { return p.getFloat("costWatt", 300); }
    static float wear(SharedPreferences p) { return p.getFloat("costWear", 5); }
    static float extra(SharedPreferences p) { return p.getFloat("costExtra", 0); }

    /** {пластик, электричество, износ, прочее, итого} в рублях. mats/grams — по каждому пластику. */
    static double[] calc(SharedPreferences p, String[] mats, double[] grams, int seconds) {
        double pl = 0;
        for (int i = 0; i < mats.length; i++) pl += grams[i] * price(p, mats[i]) / 1000.0;
        double h = seconds / 3600.0 + 0.15;                           // + нагрев и калибровка
        double el = h * watts(p) / 1000.0 * tariff(p), wr = h * wear(p), ex = extra(p);
        return new double[]{pl, el, wr, ex, pl + el + wr + ex};
    }

    static String text(double[] c, double gramsTotal, int seconds) {
        return String.format(Locale.ROOT, "Себестоимость ≈ %.0f ₽\n  пластик %.0f г — %.0f ₽\n  электричество — %.1f ₽\n  износ (сопла, ремни, стол) — %.1f ₽%s\n  время %s",
                c[4], gramsTotal, c[0], c[1], c[2], c[3] > 0.05 ? String.format(Locale.ROOT, "\n  прочее — %.0f ₽", c[3]) : "", SliceInfo.hms(seconds));
    }

    /** Запомнить задание при отправке — чтобы в конце посчитать по факту. */
    static void remember(SharedPreferences p, String file, String[] mats, double[] grams, int seconds) {
        try {
            JSONObject o = new JSONObject().put("file", file).put("est", seconds).put("t0", System.currentTimeMillis());
            JSONArray m = new JSONArray(), g = new JSONArray();
            for (int i = 0; i < mats.length; i++) { m.put(mats[i]); g.put(grams[i]); }
            o.put("mats", m).put("grams", g);
            p.edit().putString("costJob", o.toString()).putInt("costDur", 0).apply();
        } catch (Exception ignored) { }
    }

    /** Итог завершённой печати (по фактическому времени) или null, если это не то задание. Пишет в историю. */
    static String finish(SharedPreferences p, String file, int durSec) {
        try {
            JSONObject o = new JSONObject(p.getString("costJob", "{}"));
            if (!o.has("file") || o.optBoolean("done")) return null;
            String f = o.optString("file");
            if (!file.isEmpty() && !sameName(f, file)) return null;
            JSONArray m = o.getJSONArray("mats"), g = o.getJSONArray("grams");
            String[] mats = new String[m.length()]; double[] gr = new double[m.length()]; double tot = 0;
            for (int i = 0; i < mats.length; i++) { mats[i] = m.optString(i); gr[i] = g.optDouble(i, 0); tot += gr[i]; }
            int sec = durSec > 60 ? durSec : o.optInt("est");
            double[] c = calc(p, mats, gr, sec);
            String t = "«" + f + "»\n" + text(c, tot, sec);
            o.put("done", true).put("sec", sec).put("rub", Math.round(c[4]));
            JSONArray h = new JSONArray(p.getString("costHist", "[]"));
            h.put(new JSONObject().put("file", f).put("rub", Math.round(c[4])).put("g", Math.round(tot)).put("sec", sec).put("at", System.currentTimeMillis()));
            while (h.length() > 50) h.remove(0);
            p.edit().putString("costJob", o.toString()).putString("costHist", h.toString()).putString("costLast", t).putBoolean("costShow", true).apply();
            return t;
        } catch (Exception e) { return null; }
    }

    private static boolean sameName(String a, String b) {
        a = a.toLowerCase(Locale.ROOT); b = b.toLowerCase(Locale.ROOT);
        return a.equals(b) || a.startsWith(b) || b.startsWith(a) || a.replace(".3mf", "").equals(b.replace(".3mf", ""));
    }

    /** История: последние модели и их себестоимость. */
    static String history(SharedPreferences p) {
        try {
            JSONArray h = new JSONArray(p.getString("costHist", "[]"));
            if (h.length() == 0) return "Пока нет завершённых печатей.";
            StringBuilder sb = new StringBuilder();
            java.text.SimpleDateFormat df = new java.text.SimpleDateFormat("d MMM", new Locale("ru"));
            double sum = 0;
            for (int i = h.length() - 1; i >= 0 && i >= h.length() - 20; i--) {
                JSONObject o = h.getJSONObject(i);
                sum += o.optDouble("rub");
                sb.append(df.format(new java.util.Date(o.optLong("at")))).append(" · ").append(o.optString("file"))
                        .append(String.format(Locale.ROOT, "\n   %d ₽ · %d г · %s\n", o.optLong("rub"), o.optLong("g"), SliceInfo.hms(o.optInt("sec"))));
            }
            return sb.append(String.format(Locale.ROOT, "\nВсего за список: %.0f ₽", sum)).toString();
        } catch (Exception e) { return ""; }
    }

    /** Окно настройки цен. */
    static void edit(android.app.Activity a, SharedPreferences p, Runnable after) {
        android.widget.LinearLayout l = new android.widget.LinearLayout(a);
        l.setOrientation(android.widget.LinearLayout.VERTICAL);
        int pad = (int) (20 * a.getResources().getDisplayMetrics().density);
        l.setPadding(pad, pad / 2, pad, 0);
        String[] keys = new String[MATS.length + 4]; String[] labels = new String[keys.length]; float[] vals = new float[keys.length];
        for (int i = 0; i < MATS.length; i++) { keys[i] = "price_" + MATS[i]; labels[i] = MATS[i] + ", ₽ за 1 кг"; vals[i] = p.getFloat(keys[i], DEF[i]); }
        int k = MATS.length;
        keys[k] = "costKwh"; labels[k] = "Электричество, ₽ за кВт·ч"; vals[k] = tariff(p);
        keys[k + 1] = "costWatt"; labels[k + 1] = "Принтер в среднем, Вт (с горячим столом ≈300)"; vals[k + 1] = watts(p);
        keys[k + 2] = "costWear"; labels[k + 2] = "Износ, ₽ за час (сопла, ремни, лист)"; vals[k + 2] = wear(p);
        keys[k + 3] = "costExtra"; labels[k + 3] = "Прочее на каждую печать, ₽ (клей, упаковка)"; vals[k + 3] = extra(p);
        android.widget.EditText[] ed = new android.widget.EditText[keys.length];
        for (int i = 0; i < keys.length; i++) {
            android.widget.TextView t = new android.widget.TextView(a); t.setText(labels[i]); t.setPadding(0, pad / 3, 0, 0);
            ed[i] = new android.widget.EditText(a);
            ed[i].setInputType(android.text.InputType.TYPE_CLASS_NUMBER | android.text.InputType.TYPE_NUMBER_FLAG_DECIMAL);
            ed[i].setText(vals[i] == Math.round(vals[i]) ? String.valueOf(Math.round(vals[i])) : String.valueOf(vals[i]));
            l.addView(t); l.addView(ed[i]);
        }
        android.widget.ScrollView sv = new android.widget.ScrollView(a); sv.addView(l);
        new android.app.AlertDialog.Builder(a).setTitle("Цены для себестоимости").setView(sv)
                .setPositiveButton("Сохранить", (d, w) -> {
                    SharedPreferences.Editor e = p.edit();
                    for (int i = 0; i < keys.length; i++) try { e.putFloat(keys[i], Float.parseFloat(ed[i].getText().toString().replace(',', '.'))); } catch (Exception ignored) { }
                    e.apply();
                    if (after != null) after.run();
                })
                .setNeutralButton("История", (d, w) -> new android.app.AlertDialog.Builder(a).setTitle("Себестоимость моделей").setMessage(history(p)).setPositiveButton("OK", null).show())
                .setNegativeButton("Отмена", null).show();
    }
}
