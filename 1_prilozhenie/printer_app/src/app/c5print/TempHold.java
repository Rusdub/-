package app.c5print;

import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Температура, поставленная вручную во время печати, держится до конца печати: файл после каждой смены сопла
 * снова ставит свою — приложение тут же возвращает вашу. Дежурный нагрев (сопло ждёт, ниже 220°) не трогается — ждущие сопла не текут.
 * 0–3 — сопла, 4 — стол, 5 — камера.
 */
final class TempHold {
    private TempHold() { }

    private static final long[] sentAt = new long[6];

    static void set(SharedPreferences p, String file, int idx, int v) {
        SharedPreferences.Editor e = p.edit();
        if (!file.equals(p.getString("holdFile", ""))) for (int i = 0; i < 6; i++) e.remove("hold" + i);
        e.putString("holdFile", file);
        if (v > 0) e.putInt("hold" + idx, v); else e.remove("hold" + idx);
        e.apply();
    }

    static int get(SharedPreferences p, int idx) { return p.getInt("hold" + idx, 0); }

    static boolean any(SharedPreferences p) { for (int i = 0; i < 6; i++) if (get(p, i) > 0) return true; return false; }

    static void clear(SharedPreferences p) {
        SharedPreferences.Editor e = p.edit();
        for (int i = 0; i < 6; i++) e.remove("hold" + i);
        e.remove("holdFile").apply();
    }

    /** Сверить с принтером и вернуть свои температуры. Вызывать в фоне (сеть). active — печать идёт или на паузе. */
    static void enforce(SharedPreferences p, JSONObject d, boolean active, FfClient c) {
        if (!any(p)) return;
        String file = d.optString("printFileName", "");
        if (!active || file.isEmpty() || !file.equals(p.getString("holdFile", ""))) {
            if (!active || !file.isEmpty()) clear(p);                              // печать кончилась или другой файл
            return;
        }
        long now = System.currentTimeMillis();
        int[] n = {-200, -200, -200, -200};
        int bed = -200, ch = -200;
        boolean send = false;
        JSONArray ntt = d.optJSONArray("nozzleTargetTemps");
        for (int i = 0; i < 4; i++) {
            int h = get(p, i);
            if (h <= 0 || ntt == null) continue;
            int tgt = (int) Math.round(ntt.optDouble(i, 0));
            if (tgt >= 220 && Math.abs(tgt - h) >= 1 && now - sentAt[i] > 3000) { n[i] = h; sentAt[i] = now; send = true; }
        }
        int hb = get(p, 4), tb = (int) Math.round(d.optDouble("platTargetTemp", 0));
        if (hb > 0 && tb > 0 && tb != hb && now - sentAt[4] > 3000) { bed = hb; sentAt[4] = now; send = true; }
        int hc = get(p, 5), tc = (int) Math.round(d.optDouble("chamberTargetTemp", 0));
        if (hc > 0 && tc != hc && now - sentAt[5] > 3000) { ch = hc; sentAt[5] = now; send = true; }
        if (send) try { c.temperature(n, bed, ch); } catch (Throwable ignored) { }
    }
}
