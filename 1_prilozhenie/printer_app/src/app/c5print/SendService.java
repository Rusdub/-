package app.c5print;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;

/** Пока файл идёт на принтер: не даёт телефону уснуть и показывает ход в уведомлении. Сам ничего не отправляет. */
public class SendService extends Service {
    private static final int ID = 88;
    private static volatile SendService inst; private static volatile boolean want; private static volatile String name = "", line = ""; private static volatile int pc;
    private PowerManager.WakeLock wake; private android.net.wifi.WifiManager.WifiLock wifi;

    static void on(Context c, String n) {
        want = true; name = n; line = "Отправляю файл…"; pc = 0;
        try { Intent i = new Intent(c, SendService.class); if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(i); else c.startService(i); } catch (Throwable ignored) { }
    }
    static void say(int p, String l) { pc = p; line = l; SendService s = inst; if (s != null) try { s.getSystemService(NotificationManager.class).notify(ID, s.note()); } catch (Throwable ignored) { } }
    static void off(Context c) { want = false; SendService s = inst; if (s != null) s.stopSelf(); }

    private Notification note() {
        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, "send") : new Notification.Builder(this);
        return b.setSmallIcon(android.R.drawable.stat_sys_upload).setContentTitle(name).setContentText(line).setProgress(100, pc, pc == 0).setOngoing(true).setOnlyAlertOnce(true)
                .setContentIntent(PendingIntent.getActivity(this, 8, new Intent(this, MainActivity.class), PendingIntent.FLAG_IMMUTABLE)).build();
    }
    @Override public IBinder onBind(Intent i) { return null; }
    @Override public int onStartCommand(Intent in, int flags, int id) {
        if (Build.VERSION.SDK_INT >= 26) getSystemService(NotificationManager.class).createNotificationChannel(new NotificationChannel("send", "Отправка файла", NotificationManager.IMPORTANCE_LOW));
        startForeground(ID, note()); inst = this;
        if (!want) { stopSelf(); return START_NOT_STICKY; }
        if (wake == null) try {
            wake = getSystemService(PowerManager.class).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "c5:send"); wake.acquire(3L * 3600 * 1000);
            wifi = ((android.net.wifi.WifiManager) getApplicationContext().getSystemService(WIFI_SERVICE)).createWifiLock(android.net.wifi.WifiManager.WIFI_MODE_FULL_HIGH_PERF, "c5:send"); wifi.acquire();
        } catch (Throwable ignored) { }
        return START_NOT_STICKY;
    }
    @Override public void onDestroy() {
        inst = null;
        try { if (wake != null && wake.isHeld()) wake.release(); } catch (Throwable ignored) { }
        try { if (wifi != null && wifi.isHeld()) wifi.release(); } catch (Throwable ignored) { }
        super.onDestroy();
    }
}
