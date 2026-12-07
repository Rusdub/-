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
import android.os.SystemClock;

import java.io.File;
import java.util.ArrayList;
import java.util.Locale;

/** Гиперлапс в фоне: приложение свернули — запись идёт дальше и сама заканчивается с концом печати (обе камеры). */
public class HyperService extends Service {
    static final String ACT_STOP = "app.c5print.HYPER_STOP";
    private static final String CH = "hyper";
    private static final int ID = 41;

    static volatile boolean running;
    static volatile int hyperNow;
    static volatile long startedAt;                 // uptime начала записи (для счётчика на экране камеры)
    static volatile String urlNow = "";

    private volatile boolean stop;
    private Thread loop;
    private PowerManager.WakeLock wake;
    private android.net.wifi.WifiManager.WifiLock wifi;

    /** Продолжить запись: кадры уже лежат в dir (0..next-1), их времена — t. */
    static void start(Context c, String url, int hyper, File dir, long[] t, long recStart) {
        Intent i = new Intent(c, HyperService.class)
                .putExtra("url", url).putExtra("hyper", hyper).putExtra("dir", dir.getPath())
                .putExtra("t", t).putExtra("start", recStart);
        if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(i); else c.startService(i);
    }

    static void stop(Context c) {
        c.startService(new Intent(c, HyperService.class).setAction(ACT_STOP));
    }

    @Override public IBinder onBind(Intent i) { return null; }

    @Override public int onStartCommand(Intent in, int flags, int id) {
        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        if (Build.VERSION.SDK_INT >= 26) nm.createNotificationChannel(new NotificationChannel(CH, "Гиперлапс в фоне", NotificationManager.IMPORTANCE_LOW));
        startForeground(ID, note("Гиперлапс пишется", "до конца печати"));
        if (in != null && ACT_STOP.equals(in.getAction())) { stop = true; if (loop == null) stopSelf(); return START_NOT_STICKY; }
        if (loop != null || in == null) return START_NOT_STICKY;
        final String url = in.getStringExtra("url");
        final int hyper = Math.max(2, in.getIntExtra("hyper", 30));
        final File dir = new File(in.getStringExtra("dir"));
        long[] t0 = in.getLongArrayExtra("t");
        final ArrayList<Long> t = new ArrayList<>();
        if (t0 != null) for (long v : t0) t.add(v);
        running = true; hyperNow = hyper; urlNow = url; startedAt = in.getLongExtra("start", SystemClock.uptimeMillis());
        try {
            wake = ((PowerManager) getSystemService(POWER_SERVICE)).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "c5:hyper");
            wake.acquire(30L * 3600 * 1000);
            wifi = ((android.net.wifi.WifiManager) getApplicationContext().getSystemService(WIFI_SERVICE)).createWifiLock(android.net.wifi.WifiManager.WIFI_MODE_FULL_HIGH_PERF, "c5:hyper");
            wifi.acquire();
        } catch (Throwable ignored) { }
        loop = new Thread(() -> run(url, hyper, dir, t), "hyper");
        loop.start();
        return START_NOT_STICKY;
    }

    private void run(String url, int hyper, File dir, ArrayList<Long> t) {
        final long every = Math.max(200, hyper * 1000L / 30 - 15);
        final long[] last = {0};
        boolean seenPrint = WatchService.printingNow;
        long idleSince = 0, noteAt = 0;
        String why = "остановлено";
        while (!stop) {
            try {
                CameraHub.read(url, 15000, jpg -> {
                    long now = SystemClock.uptimeMillis();
                    if (now - last[0] < every) return !stop;
                    last[0] = now;
                    try { Timelapse.save(dir, t.size(), jpg); t.add(now); } catch (Exception ignored) { }
                    return !stop && !checkEnd();
                });
            } catch (Throwable e) {
                try { Thread.sleep(3000); } catch (InterruptedException ie) { break; }
            }
            if (checkEnd()) { why = endWhy; break; }
            long now = SystemClock.uptimeMillis();
            if (now - noteAt > 30000) { noteAt = now; upd(t.size(), hyper); }
        }
        if (endWhy != null) why = endWhy;
        finish(dir, t, hyper, why);
    }

    private volatile String endWhy;
    private boolean seen;
    private long idleAt, updAt;

    /** Конец: печать закончилась (была и минуту как нет), мало места или кнопка «Стоп». */
    private boolean checkEnd() {
        long now = SystemClock.uptimeMillis();
        if (now - updAt > 30000) { updAt = now; }
        if (stop) { endWhy = "остановлено вручную"; return true; }
        if (WatchService.activeNow) { seen = true; idleAt = 0; }
        else if (seen) {
            if (idleAt == 0) idleAt = now;
            else if (now - idleAt > 60000) { endWhy = "печать закончилась"; return true; }
        }
        if (getCacheDir().getUsableSpace() < (300L << 20)) { endWhy = "мало места в телефоне"; return true; }
        return false;
    }

    private void upd(int frames, int hyper) {
        long el = SystemClock.uptimeMillis() - startedAt, vs = el / hyper / 1000;
        ((NotificationManager) getSystemService(NOTIFICATION_SERVICE)).notify(ID, note(
                String.format(Locale.ROOT, "Гиперлапс %d× · %d:%02d → видео %d:%02d", hyper, el / 3600000, el / 60000 % 60, vs / 60, vs % 60),
                frames + " кадров · до конца печати" + (WatchService.running ? "" : " (слежение выкл — остановите кнопкой)")));
    }

    private void finish(File dir, ArrayList<Long> t, int hyper, String why) {
        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        nm.notify(ID, note("Собираю гиперлапс…", t.size() + " кадров"));
        String msg;
        try {
            File[] fr = dir.listFiles((d, n) -> n.endsWith(".jpg"));
            java.util.Arrays.sort(fr);
            int n = Math.min(fr.length, t.size());
            long[] pts = new long[n];
            for (int i = 0; i < n; i++) pts[i] = Math.round((t.get(i) - t.get(0)) * 1000.0 / hyper);
            android.net.Uri u = n < 2 ? null : Timelapse.encode(getApplicationContext(), java.util.Arrays.copyOf(fr, n), pts, 30, "гиперлапс " + hyper + "x");
            msg = u == null ? "Видео не собралось: мало кадров" : "Сохранено: Галерея → Movies/PechatC5 (" + why + ")";
        } catch (Throwable e) { msg = "Видео не собралось: " + e.getMessage(); }
        File[] all = dir.listFiles();
        if (all != null) for (File f : all) f.delete();
        running = false;
        try { if (wake != null && wake.isHeld()) wake.release(); } catch (Throwable ignored) { }
        try { if (wifi != null && wifi.isHeld()) wifi.release(); } catch (Throwable ignored) { }
        stopForeground(true);
        if (Build.VERSION.SDK_INT >= 26) nm.createNotificationChannel(new NotificationChannel("hyperdone", "Гиперлапс готов", NotificationManager.IMPORTANCE_DEFAULT));
        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, "hyperdone") : new Notification.Builder(this);
        nm.notify(ID + 1, b.setSmallIcon(android.R.drawable.ic_menu_slideshow).setContentTitle("Гиперлапс").setContentText(msg).setAutoCancel(true).build());
        stopSelf();
    }

    private Notification note(String title, String text) {
        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, CH) : new Notification.Builder(this);
        PendingIntent stopPi = PendingIntent.getService(this, 41, new Intent(this, HyperService.class).setAction(ACT_STOP), PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        return b.setSmallIcon(android.R.drawable.ic_menu_camera).setContentTitle(title).setContentText(text).setOngoing(true)
                .addAction(new Notification.Action.Builder(null, "■ Стоп и сохранить", stopPi).build()).build();
    }

    @Override public void onDestroy() { stop = true; super.onDestroy(); }
}
