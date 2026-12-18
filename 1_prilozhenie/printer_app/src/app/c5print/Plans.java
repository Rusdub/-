package app.c5print;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Build;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;

/**
 * Запланированные печати («будильник»). В назначенное время приходит уведомление; если за 5 минут его не отменить,
 * камера проверяет стол, и печать стартует. План выполняет то устройство, которое в это время дома в одной сети с принтером.
 */
public final class Plans {
    public static final long WAIT_MS = 5 * 60 * 1000L;

    private Plans() { }

    static SharedPreferences prefs(Context c) { return c.getSharedPreferences("printer", Context.MODE_PRIVATE); }

    public static List<JSONObject> list(Context c) {
        List<JSONObject> out = new ArrayList<>();
        try {
            JSONArray a = new JSONArray(prefs(c).getString("plans", "[]"));
            for (int i = 0; i < a.length(); i++) out.add(a.getJSONObject(i));
        } catch (Exception ignored) { }
        out.sort((x, y) -> Long.compare(x.optLong("at"), y.optLong("at")));
        return out;
    }

    static synchronized void save(Context c, List<JSONObject> l) {
        JSONArray a = new JSONArray();
        for (JSONObject o : l) a.put(o);
        prefs(c).edit().putString("plans", a.toString()).apply();
    }

    public static JSONObject get(Context c, String id) {
        for (JSONObject o : list(c)) if (o.optString("id").equals(id)) return o;
        return null;
    }

    /** file — путь на телефоне (или пусто), stored — имя файла на принтере (или пусто). */
    public static JSONObject add(Context c, long at, String name, String file, String stored, boolean leveling, boolean beside) {
        try {
            JSONObject p = new JSONObject().put("id", Long.toString(System.currentTimeMillis(), 36)).put("at", at).put("name", name)
                    .put("file", file == null ? "" : file).put("stored", stored == null ? "" : stored)
                    .put("leveling", leveling).put("beside", beside);
            List<JSONObject> l = list(c);
            l.add(p);
            save(c, l);
            arm(c, p);
            return p;
        } catch (org.json.JSONException e) { throw new RuntimeException(e); }
    }

    public static void remove(Context c, String id) {
        List<JSONObject> l = list(c);
        l.removeIf(o -> o.optString("id").equals(id));
        save(c, l);
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        am.cancel(pi(c, id));
    }

    private static PendingIntent pi(Context c, String id) {
        Intent i = new Intent(c, Receiver.class).setAction("app.c5print.PLAN").putExtra("id", id);
        return PendingIntent.getBroadcast(c, id.hashCode(), i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    static void arm(Context c, JSONObject p) {
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        long at = Math.max(p.optLong("at"), System.currentTimeMillis() + 2000);
        PendingIntent pi = pi(c, p.optString("id"));
        boolean exact = Build.VERSION.SDK_INT < 31 || am.canScheduleExactAlarms();
        if (exact) am.setAlarmClock(new AlarmManager.AlarmClockInfo(at, null), pi);     // как будильник: срабатывает и в спящем режиме
        else am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, pi);                    // без разрешения — с опозданием до ~10 мин
    }

    /** После перезагрузки телефона будильники надо поставить заново. */
    public static void rearm(Context c) { for (JSONObject p : list(c)) arm(c, p); }

    public static class Receiver extends BroadcastReceiver {
        @Override public void onReceive(Context c, Intent i) {
            if (Intent.ACTION_BOOT_COMPLETED.equals(i.getAction())) {
                rearm(c);
                if (prefs(c).getBoolean("bridge", false)) BridgeService.start(c);
                return;
            }
            String id = i.getStringExtra("id");
            if (id == null || get(c, id) == null) return;
            Intent s = new Intent(c, PlanService.class).putExtra("id", id);
            if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(s); else c.startService(s);
        }
    }
}
