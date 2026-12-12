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
        String printer = "http://" + getSharedPreferences("printer", MODE_PRIVATE).getString("ip", Defaults.IP).trim() + ":8080/?action=stream";
        String c2 = Cam2.url(this);
        String other = url.equals(printer) ? c2 : printer;                  // вторая камера — снизу в том же видео
        final File dir2 = new File(dir.getParentFile(), dir.getName() + "_2");
        final ArrayList<Long> t2 = new ArrayList<>();
        Thread th2 = null;
        if (other != null && !other.isEmpty() && !other.equals(url)) {
            for (File f : dir2.listFiles() == null ? new File[0] : dir2.listFiles()) f.delete();
            dir2.mkdirs();
            th2 = new Thread(() -> grabLoop(other, every, dir2, t2), "hyper2");
            th2.start();
        }
        long noteAt = 0;
        String why = "остановлено";
        grabLoopUntilEnd(url, every, dir, t, hyper);
        stop = true;
        if (th2 != null) try { th2.join(20000); } catch (InterruptedException ignored) { }
        if (endWhy != null) why = endWhy;
        if (t2.size() >= 2) try { stack(dir, t, dir2, t2); } catch (Throwable ignored) { }
        for (File f : dir2.listFiles() == null ? new File[0] : dir2.listFiles()) f.delete();
        finish(dir, t, hyper, why);
    }

    private void grabLoopUntilEnd(String url, long every, File dir, ArrayList<Long> t, int hyper) {
        long noteAt = 0;
        Cam2.Live live = url.startsWith("http") ? null : new Cam2.Live(url, every);
        final long[] last = {0};
        boolean tapped = live == null && CameraHub.tap(url, jpg -> {                // кадры из общего подключения (экран и запись вместе)
            long now = SystemClock.uptimeMillis();
            if (now - last[0] < every) return !stop;
            last[0] = now;
            try { Timelapse.save(dir, t.size(), jpg); synchronized (t) { t.add(now); } } catch (Exception ignored) { }
            return !stop;
        });
        try {
            long linkAt = 0;
            while (!stop) {
                long n0 = SystemClock.uptimeMillis();
                if (n0 - linkAt > 10000) { linkAt = n0; try { PhoneBridge.link(getApplicationContext()); } catch (Throwable ignored) { } }   // ушли из дома — сразу поднимаем мост, даже если слежение выключено
                if (live != null) shot(live, every, dir, t);
                else if (!tapped) grabOnce(url, every, dir, t, true);
                else try { Thread.sleep(1000); } catch (InterruptedException e) { return; }
                if (checkEnd()) return;
                long now = SystemClock.uptimeMillis();
                if (now - noteAt > 30000) { noteAt = now; upd(t.size(), hyper); }
            }
        } finally { if (live != null) live.close(); else if (tapped) CameraHub.untap(); }
    }

    private void grabLoop(String url, long every, File dir, ArrayList<Long> t) {
        if (url.startsWith("http")) { while (!stop) grabOnce(url, every, dir, t, false); return; }
        try (Cam2.Live live = new Cam2.Live(url, every)) { while (!stop) shot(live, every, dir, t); }
    }

    private void shot(Cam2.Live live, long every, File dir, ArrayList<Long> t) {
        long st = SystemClock.uptimeMillis();
        byte[] jpg = live.get();
        if (jpg != null) try { Timelapse.save(dir, t.size(), jpg); synchronized (t) { t.add(st); } } catch (Exception ignored) { }
        long w = every - (SystemClock.uptimeMillis() - st);
        if (w > 0) try { Thread.sleep(w); } catch (InterruptedException e) { stop = true; }
    }

    /** Поток MJPEG (http) или кадры по одному (RTSP-камера); кадр — не чаще every. */
    private void grabOnce(String url, long every, File dir, ArrayList<Long> t, boolean main) {
        final long[] last = {0};
        try {
            if (url.startsWith("http")) {
                CameraHub.read(url, 15000, jpg -> {
                    long now = SystemClock.uptimeMillis();
                    if (now - last[0] < every) return !stop;
                    last[0] = now;
                    try { Timelapse.save(dir, t.size(), jpg); synchronized (t) { t.add(now); } } catch (Exception ignored) { }
                    return !stop && !(main && checkEnd());
                });
            } else {
                long st = SystemClock.uptimeMillis();
                byte[] jpg = Cam2.grab(this, url, 8000);
                long now = SystemClock.uptimeMillis();
                if (jpg != null) { Timelapse.save(dir, t.size(), jpg); synchronized (t) { t.add(now); } }
                long w = every - (SystemClock.uptimeMillis() - st);
                if (w > 0) Thread.sleep(w);
            }
        } catch (Throwable e) { try { Thread.sleep(3000); } catch (InterruptedException ie) { stop = true; } }
    }

    /** Два видео в одно: кадр основной камеры сверху, ближайший по времени кадр второй — снизу. */
    private static int[] dims(File[] f, int n) {
        android.graphics.BitmapFactory.Options o = new android.graphics.BitmapFactory.Options();
        o.inJustDecodeBounds = true;
        for (int i = 0; i < n; i++) { o.outWidth = 0; android.graphics.BitmapFactory.decodeFile(f[i].getPath(), o); if (o.outWidth > 0) return new int[]{o.outWidth, o.outHeight}; }
        return null;
    }

    private void stack(File dir, ArrayList<Long> t, File dir2, ArrayList<Long> t2) throws Exception {
        File[] a = dir.listFiles((d, n) -> n.endsWith(".jpg")), b = dir2.listFiles((d, n) -> n.endsWith(".jpg"));
        java.util.Arrays.sort(a); java.util.Arrays.sort(b);
        int na = Math.min(a.length, t.size()), nb = Math.min(b.length, t2.size());
        int j = 0, W = 0, h1 = 0, h2 = 0;
        int[] da = dims(a, na), db = dims(b, nb);                  // размер кадра — один на всё видео, иначе кодер пишет битое видео
        if (da == null) return;
        W = Math.min(1280, da[0]) & ~15; h1 = (da[1] * W / da[0]) & ~7;
        h2 = db == null ? h1 : (db[1] * W / db[0]) & ~7;
        if (((h1 + h2) & 15) != 0) h2 -= (h1 + h2) & 15;
        android.graphics.Bitmap lastBot = null, lastTop = null;
        android.graphics.Paint pt = new android.graphics.Paint(android.graphics.Paint.FILTER_BITMAP_FLAG);
        for (int i = 0; i < na; i++) {
            while (j + 1 < nb && Math.abs(t2.get(j + 1) - t.get(i)) <= Math.abs(t2.get(j) - t.get(i))) j++;
            android.graphics.Bitmap top = android.graphics.BitmapFactory.decodeFile(a[i].getPath()), bot = android.graphics.BitmapFactory.decodeFile(b[j].getPath());
            if (top == null) top = lastTop == null ? null : lastTop.copy(lastTop.getConfig(), false);
            if (bot == null) bot = lastBot == null ? null : lastBot.copy(lastBot.getConfig(), false);
            android.graphics.Bitmap out = android.graphics.Bitmap.createBitmap(W, h1 + h2, android.graphics.Bitmap.Config.ARGB_8888);
            android.graphics.Canvas c = new android.graphics.Canvas(out);
            c.drawColor(0xFF000000);
            if (top != null) c.drawBitmap(top, null, new android.graphics.Rect(0, 0, W, h1), pt);
            if (bot != null) c.drawBitmap(bot, null, new android.graphics.Rect(0, h1, W, h1 + h2), pt);
            try (java.io.FileOutputStream fo = new java.io.FileOutputStream(a[i])) { out.compress(android.graphics.Bitmap.CompressFormat.JPEG, 88, fo); }
            if (top != null) { if (lastTop != null) lastTop.recycle(); lastTop = top; }
            if (bot != null) { if (lastBot != null && lastBot != bot) lastBot.recycle(); lastBot = bot; }
            out.recycle();
        }
        if (lastTop != null) lastTop.recycle(); if (lastBot != null) lastBot.recycle();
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
            android.net.Uri u;
            try { u = n < 2 ? null : Timelapse.encode(getApplicationContext(), java.util.Arrays.copyOf(fr, n), pts, 30, "гиперлапс " + hyper + "x"); }
            catch (Throwable e) {
                File kept = Timelapse.keepFailed(getApplicationContext(), dir, pts, "гиперлапс " + hyper + "x");
                throw new java.io.IOException(e.getMessage() + (kept != null ? ". Кадры сохранены — Камера → «🎬 Видео» → «Собрать снова»" : ""));
            }
            msg = u == null ? "Видео не собралось: мало кадров" : "Сохранено: Камера → «🎬 Видео» (" + why + ")";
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
