package app.c5print;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Build;
import android.os.IBinder;
import org.json.JSONObject;
import java.util.Locale;

/**
 * Сушка пластика в самом принтере: катушки на столе, стол и камера греются, приложение каждые 2 мин повторяет нагрев
 * (принтер без печати может сам гасить нагрев), показывает температуры и выключает всё по таймеру. Если началась
 * печать — нагрев не трогает (у печати свои температуры). Работает в фоне, телефон можно убрать.
 */
public class DryService extends Service {
    static final String CH = "dry";
    static final int ID = 7301;
    /** Пластик: {название, стол, камера, часов, подсказка}. */
    static final Object[][] MODES = {
            {"PETG", 85, 60, 6, "65° для PETG; катушку — на картон, через 3 ч перевернуть"},
            {"PLA", 50, 45, 5, "PLA мягкий: стол не выше 50°, иначе поведёт катушку"},
            {"ABS / ASA", 90, 60, 4, "ABS и ASA сохнут быстрее"},
            {"TPU", 70, 55, 7, "TPU тянет влагу сильнее всех — сушить дольше"},
    };
    static volatile boolean on;
    static volatile long endAt;
    static volatile String line = "";
    private volatile Thread th;
    private SharedPreferences prefs;

    static void start(Context c, int mode, int hours) {
        Intent i = new Intent(c, DryService.class).putExtra("mode", mode).putExtra("hours", hours);
        if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(i); else c.startService(i);
    }

    static void stop(Context c) { c.startService(new Intent(c, DryService.class).setAction("stop")); }

    @Override public IBinder onBind(Intent i) { return null; }

    @Override public int onStartCommand(Intent in, int flags, int id) {
        prefs = getSharedPreferences("printer", MODE_PRIVATE);
        if (Build.VERSION.SDK_INT >= 26)
            getSystemService(NotificationManager.class).createNotificationChannel(new NotificationChannel(CH, "Сушка пластика", NotificationManager.IMPORTANCE_LOW));
        startForeground(ID, note("Сушка пластика", "Запускаю…", true));
        if (in != null && "stop".equals(in.getAction())) { finish("Сушка остановлена", false); return START_NOT_STICKY; }
        int mode = in != null ? in.getIntExtra("mode", prefs.getInt("dryMode", 0)) : prefs.getInt("dryMode", 0);
        long end = in != null && in.hasExtra("hours") ? System.currentTimeMillis() + in.getIntExtra("hours", 6) * 3600_000L : prefs.getLong("dryEnd", 0);
        if (end <= System.currentTimeMillis()) { finish("", false); return START_NOT_STICKY; }
        prefs.edit().putInt("dryMode", mode).putLong("dryEnd", end).apply();
        endAt = end; on = true;
        Thread old = th;
        if (old != null) old.interrupt();
        final int m = Math.max(0, Math.min(MODES.length - 1, mode));
        Thread t = new Thread(() -> loop(m), "dry");
        th = t; t.start();
        return START_STICKY;                                   // система убила — поднимется и досушит по сохранённому времени
    }

    private FfClient client() { return new FfClient(prefs.getString("ip", Defaults.IP), prefs.getString("sn", Defaults.SERIAL), prefs.getString("code", "")); }

    private void loop(int m) {
        Thread me = Thread.currentThread();
        String name = (String) MODES[m][0];
        int bed = (Integer) MODES[m][1], ch = (Integer) MODES[m][2];
        long lastSend = 0;
        int fails = 0;
        while (th == me) {
            long left = endAt - System.currentTimeMillis();
            if (left <= 0) { finish("✓ Сушка " + name + " готова — уберите катушки в пакет с силикагелем", true); return; }
            String temps = "";
            try {
                FfClient c = client();
                JSONObject d = c.detail();
                String st = d.optString("status", "").toLowerCase(Locale.ROOT);
                boolean printing = st.contains("print") || st.contains("busy") || st.contains("paus") || st.contains("heat") && d.optDouble("printProgress", 0) > 0;
                if (printing) temps = "идёт печать — нагрев не трогаю";
                else if (System.currentTimeMillis() - lastSend > 120_000 || Math.abs(d.optDouble("platTargetTemp", 0) - bed) > 1) {
                    c.temperature(null, bed, ch);                     // сопла не трогаем (−200)
                    lastSend = System.currentTimeMillis();
                }
                if (!printing) temps = String.format(Locale.ROOT, "стол %.0f°/%d°, воздух %.0f°", d.optDouble("platTemp", 0), bed, d.optDouble("chamberTemp", 0));
                fails = 0;
            } catch (Throwable e) {
                temps = ++fails > 3 ? "нет связи с принтером — повторяю" : "связываюсь…";
            }
            long h = left / 3600_000L, mi = left / 60_000L % 60;
            line = String.format(Locale.ROOT, "%s · %s · осталось %d ч %02d мин", name, temps, h, mi);
            getSystemService(NotificationManager.class).notify(ID, note("🔥 Сушка " + name, line, true));
            try { Thread.sleep(30_000); } catch (InterruptedException e) { return; }
        }
    }

    private void finish(String msg, boolean done) {
        on = false; line = msg;
        Thread t = th; th = null;
        if (t != null) t.interrupt();
        prefs.edit().remove("dryEnd").apply();
        new Thread(() -> { try { client().temperature(null, 0, 0); } catch (Throwable ignored) { } }).start();   // стол и камеру — выключить
        stopForeground(true);
        if (done && !msg.isEmpty()) getSystemService(NotificationManager.class).notify(ID + 1, note("Сушка пластика", msg, false));
        stopSelf();
    }

    private Notification note(String title, String text, boolean ongoing) {
        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, CH) : new Notification.Builder(this);
        Intent open = new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP);
        b.setSmallIcon(android.R.drawable.ic_menu_recent_history).setContentTitle(title).setContentText(text).setOngoing(ongoing)
                .setStyle(new Notification.BigTextStyle().bigText(text))
                .setContentIntent(PendingIntent.getActivity(this, 0, open, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT));
        if (ongoing) {
            PendingIntent stop = PendingIntent.getService(this, 1, new Intent(this, DryService.class).setAction("stop"), PendingIntent.FLAG_IMMUTABLE);
            b.addAction(new Notification.Action.Builder(null, "Остановить", stop).build());
        }
        return b.build();
    }
}
