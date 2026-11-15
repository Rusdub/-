package app.c5print;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.wifi.WifiManager;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;

import org.json.JSONObject;

import java.util.Locale;

/**
 * Фоновое слежение за печатью: постоянное уведомление с прогрессом и кнопками,
 * громкие уведомления при ошибке принтера, неожиданной паузе, потере связи и по окончании.
 * В режиме скорости «Авто» подстраивает скорость по времени слоя.
 * Работает, пока идёт печать, и сам выключается после её конца.
 */
public class WatchService extends Service {
    static final String ACT_PAUSE = "app.c5print.PAUSE", ACT_RESUME = "app.c5print.RESUME",
            ACT_STOP = "app.c5print.STOP", ACT_QUIT = "app.c5print.QUIT";
    private static final String CH_WATCH = "watch", CH_ALERT = "alert";
    private static final int ID_WATCH = 1, ID_ALERT = 2, ID_LAPSE = 3, ID_AI = 4;
    static volatile boolean running;

    private volatile Thread loop;
    private PowerManager.WakeLock wake;
    private WifiManager.WifiLock wifi;
    private NotificationManager nm;
    private SharedPreferences prefs;

    static void start(Context c) {
        Intent i = new Intent(c, WatchService.class);
        if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(i); else c.startService(i);
    }

    @Override public IBinder onBind(Intent i) { return null; }

    @Override
    public void onCreate() {
        super.onCreate();
        nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        prefs = getSharedPreferences("printer", MODE_PRIVATE);
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationChannel w = new NotificationChannel(CH_WATCH, "Ход печати", NotificationManager.IMPORTANCE_LOW);
            NotificationChannel a = new NotificationChannel(CH_ALERT, "Проблемы и окончание печати", NotificationManager.IMPORTANCE_HIGH);
            a.enableVibration(true);
            nm.createNotificationChannel(w);
            nm.createNotificationChannel(a);
        }
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        startForeground(ID_WATCH, watchNote("Слежу за печатью…", "", 0, false, false));
        String act = intent == null ? null : intent.getAction();
        if (ACT_QUIT.equals(act)) { prefs.edit().putBoolean("watch", false).apply(); shutdown(); return START_NOT_STICKY; }
        if (act != null) command(act);
        if (loop == null) {
            running = true;
            try {
                wake = ((PowerManager) getSystemService(POWER_SERVICE)).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "c5print:watch");
                wake.acquire(36 * 3600 * 1000L);
                wifi = ((WifiManager) getApplicationContext().getSystemService(WIFI_SERVICE)).createWifiLock(WifiManager.WIFI_MODE_FULL, "c5print:watch");
                wifi.acquire();
            } catch (Throwable ignored) { }
            Thread t = new Thread(this::run, "watch");
            loop = t;
            t.start();
        }
        return START_STICKY;
    }

    private FfClient client() {
        return new FfClient(prefs.getString("ip", Defaults.IP), prefs.getString("sn", Defaults.SERIAL), prefs.getString("code", ""));
    }

    private void command(String act) {
        final FfClient c = client();
        new Thread(() -> {
            try {
                if (ACT_PAUSE.equals(act)) { prefs.edit().putLong("pauseAsked", System.currentTimeMillis()).apply(); c.job("pause"); }
                else if (ACT_RESUME.equals(act)) c.job("continue");
                else if (ACT_STOP.equals(act)) { c.job("cancel"); nm.cancel(ID_ALERT); nm.cancel(ID_AI); }
            } catch (Throwable e) { alert("Команда не дошла до принтера", FfClient.explain(e), false); }
        }).start();
    }

    private void shutdown() {
        running = false;
        Thread t = loop;
        loop = null;
        if (t != null) t.interrupt();
        try { if (wake != null && wake.isHeld()) wake.release(); } catch (Throwable ignored) { }
        try { if (wifi != null && wifi.isHeld()) wifi.release(); } catch (Throwable ignored) { }
        if (Build.VERSION.SDK_INT >= 24) stopForeground(STOP_FOREGROUND_REMOVE); else stopForeground(true);
        stopSelf();
    }

    @Override public void onDestroy() { running = false; Thread t = loop; loop = null; if (t != null) t.interrupt(); super.onDestroy(); }

    // ------------------------------------------------------------------ цикл слежения
    private static String st(JSONObject d) { return d.optString("status", "").toLowerCase(Locale.ROOT); }

    static boolean active(String s) {
        return !(s.isEmpty() || s.equals("ready") || s.equals("completed") || s.equals("cancel") || s.equals("cancelled") || s.equals("error"));
    }

    private void run() {
        boolean wasPrinting = false, alertedPause = false, alertedLost = false;
        String alertedError = "", file = "";
        long lastOk = System.currentTimeMillis(), idleSince = System.currentTimeMillis();
        int lastLayer = -1;
        long lastLayerAt = 0;
        double layerSec = 0;          // сглаженное время слоя, приведённое к скорости 100 %
        java.io.File tlDir = null;    // кадры таймлапса этой печати
        int tlCount = 0, tlLayer = -1000;
        long tlAt = 0, aiAt = 0, aiRecheckAt = 0, aiMutedUntil = 0;
        boolean aiErrShown = false;
        String camUrl = "";
        while (loop == Thread.currentThread()) {
            long sleep = 5000;
            try {
                JSONObject d = client().detail();
                long now = System.currentTimeMillis();
                lastOk = now;
                if (alertedLost) { alertedLost = false; nm.cancel(ID_ALERT); }
                String s = st(d);
                boolean act = active(s);
                boolean paused = s.equals("pause") || s.equals("paused");
                boolean extruding = s.equals("printing") && d.optDouble("printDuration", 0) > 0;
                String f = d.optString("printFileName", "");
                if (!f.isEmpty()) file = f;
                double p = d.optDouble("printProgress", 0);
                boolean sane = p >= 0 && p <= 1 && !(p != 0 && Math.abs(p) < 1e-12);
                int speed = (int) Math.round(d.optDouble("printSpeedAdjust", 100));

                if (act) { wasPrinting = true; idleSince = now; }
                String cu = d.optString("cameraStreamUrl", "");
                camUrl = cu.isEmpty() ? "http://" + prefs.getString("ip", Defaults.IP).trim() + ":8080/?action=stream" : cu;
                String err = d.optString("errorCode", "");
                if ((!err.isEmpty() || s.equals("error")) && !err.equals(alertedError)) {
                    alertedError = err.isEmpty() ? "error" : err;
                    alert("Ошибка принтера " + err, "Печать «" + file + "» требует внимания. Посмотрите на экран принтера.", act);
                }
                if (err.isEmpty() && !s.equals("error")) alertedError = "";
                if (paused && !alertedPause) {
                    alertedPause = true;                                      // паузу, которую поставили вы сами, не считаем проблемой
                    if (now - prefs.getLong("pauseAsked", 0) > 3 * 60 * 1000L)
                        alert("Печать на паузе", "Принтер остановился сам: возможно, кончился пластик или открыта дверца.", true);
                }
                if (!paused) alertedPause = false;

                // режим «Авто»: мелкие быстрые слои — медленнее (успевают остыть), длинные — быстрее
                if (extruding && sane) {
                    int layer = d.optInt("printLayer", 0);
                    if (lastLayer >= 0 && layer > lastLayer && layer - lastLayer <= 20) {
                        double per = (now - lastLayerAt) / 1000.0 / (layer - lastLayer) * Math.max(speed, 10) / 100.0;
                        layerSec = layerSec == 0 ? per : layerSec * 0.6 + per * 0.4;
                    }
                    if (layer != lastLayer) { lastLayer = layer; lastLayerAt = now; }
                    boolean aiSpeed = prefs.getBoolean("aiOn", false) && !prefs.getString("aiKey", "").isEmpty();
                    if ("auto".equals(prefs.getString("speedMode", "normal")) && !aiSpeed && layerSec > 0 && layer > 3) {
                        int want = layerSec < 15 ? 80 : layerSec > 45 ? 120 : 100;
                        if (speed == 80 && layerSec < 18) want = 80;          // без дёрганья на границе
                        if (speed == 120 && layerSec > 40) want = 120;
                        if (want != speed) { try { client().speed(want); } catch (Throwable ignored) { } }
                    }

                    // свой таймлапс: кадр раз в несколько слоёв, не чаще раза в 8 секунд, всего около 400 кадров
                    int totalLayers = Math.max(1, d.optInt("targetPrintLayer", 1));
                    if (prefs.getBoolean("lapse2", true)) {
                        int step = Math.max(1, (int) Math.ceil(totalLayers / 400.0));
                        if (layer - tlLayer >= step && now - tlAt >= 8000) {
                            byte[] jpg = CameraHub.grab(camUrl, 6000);
                            if (jpg != null) {
                                if (tlDir == null) { tlDir = Timelapse.newDir(this); tlCount = 0; }
                                try { Timelapse.save(tlDir, tlCount++, jpg); tlLayer = layer; tlAt = now; } catch (Throwable ignored) { }
                            } else tlAt = now - 4000;
                        }
                    }

                    // слежение камерой: кадр на проверку нейросети; тревога только после двух подряд «брак»
                    String key = prefs.getString("aiKey", "");
                    if (prefs.getBoolean("aiOn", false) && !key.isEmpty() && layer > 5 && now > aiMutedUntil) {
                        long every = Math.max(20, prefs.getInt("aiSec", 60)) * 1000L;
                        boolean recheck = aiRecheckAt > 0 && now >= aiRecheckAt;
                        if (recheck || (aiRecheckAt == 0 && now - aiAt >= every)) {
                            aiAt = now;
                            byte[] jpg = CameraHub.grab(camUrl, 6000);
                            if (jpg != null) try {
                                AiWatch.Quality r = AiWatch.quality(key, prefs.getString("aiModel", AiWatch.OPUS), jpg,
                                        String.format(Locale.ROOT, "%.0f%%, слой %d из %d, скорость %d%%, файл %s", p * 100, layer, totalLayers, speed, file));
                                aiErrShown = false;
                                // «Авто» по камере: совет нейросети шагом 10 %, в пределах 60–130 %
                                if ("auto".equals(prefs.getString("speedMode", "normal")) && !r.problem) {
                                    int want = speed + ("slower".equals(r.speed) ? -10 : "faster".equals(r.speed) ? 10 : 0);
                                    want = Math.max(60, Math.min(130, want));
                                    if (want != speed) { try { client().speed(want); } catch (Throwable ignored) { } }
                                    prefs.edit().putString("aiLast", r.speed + ": " + r.reason).apply();
                                }
                                boolean bad = r.problem && r.confidence >= 0.6;
                                if (bad && !recheck) aiRecheckAt = now + 20000;             // перепроверим свежим кадром
                                else if (bad) {
                                    aiRecheckAt = 0; aiMutedUntil = now + 15 * 60000L;
                                    if (prefs.getBoolean("aiPause", false)) {
                                        prefs.edit().putLong("pauseAsked", now).apply();
                                        try { client().job("pause"); } catch (Throwable ignored) { }
                                    }
                                    note(ID_AI, "Похоже на брак печати", r.reason + (prefs.getBoolean("aiPause", false) ? " Печать поставлена на паузу." : " Посмотрите камеру."), true);
                                } else aiRecheckAt = 0;
                            } catch (Throwable e) {
                                aiRecheckAt = 0;
                                if (!aiErrShown) { aiErrShown = true; note(ID_AI, "Слежение камерой не работает", String.valueOf(e.getMessage()), false); }
                            }
                        }
                    }
                } else if (!act) { lastLayer = -1; layerSec = 0; }

                if (!act && wasPrinting) {
                    boolean ok = s.equals("completed") || s.equals("ready");
                    alert(ok ? "Печать завершена" : s.startsWith("cancel") ? "Печать отменена" : "Печать остановлена",
                            (file.isEmpty() ? "" : "«" + file + "». ") + (ok ? "Снимите деталь и подтвердите завершение на экране принтера." : ""), false);
                    if (tlDir != null && tlCount >= 12) {
                        nm.notify(ID_WATCH, watchNote("Собираю таймлапс…", tlCount + " кадров", 0, false, false));
                        try {
                            android.net.Uri u = Timelapse.build(this, tlDir, file.replaceAll("\\.gcode(\\.3mf)?$", ""));
                            if (u != null) lapseNote(u, tlCount);
                        } catch (Throwable e) { note(ID_LAPSE, "Таймлапс не собрался", String.valueOf(e.getMessage()), false); }
                    }
                    shutdown();
                    return;
                }
                if (!act && now - idleSince > 3 * 60 * 1000L) { shutdown(); return; }

                String title = MainActivity.stateRu(d) + (act && sane && extruding ? String.format(Locale.ROOT, " · %.0f%%", p * 100) : "");
                int dur = (int) d.optDouble("printDuration", 0);
                String text = act && sane && extruding ? "Слой " + d.optInt("printLayer", 0) + " из " + d.optInt("targetPrintLayer", 0)
                        + (p >= 0.02 && dur > 0 ? " · осталось ≈ " + SliceInfo.hms((int) (dur * (1 - p) / p)) : "") : file;
                nm.notify(ID_WATCH, watchNote(title, text, act && sane ? (int) Math.round(p * 1000) : 0, paused, extruding || paused));
                if (act) sleep = 4000;
            } catch (Throwable e) {
                long gone = System.currentTimeMillis() - lastOk;
                nm.notify(ID_WATCH, watchNote("Нет связи с принтером", "Последний ответ " + (gone / 60000) + " мин назад", 0, false, false));
                if (wasPrinting && gone > 3 * 60 * 1000L && !alertedLost) {
                    alertedLost = true;
                    alert("Нет связи с принтером", "Печать, скорее всего, продолжается, но телефон её не видит. Проверьте Wi-Fi.", false);
                }
                if (gone > 60 * 60 * 1000L) { shutdown(); return; }
                sleep = 10000;
            }
            try { Thread.sleep(sleep); } catch (InterruptedException e) { return; }
        }
    }

    // ------------------------------------------------------------------ уведомления
    private PendingIntent svc(String action, int rc) {
        Intent i = new Intent(this, WatchService.class).setAction(action);
        int fl = PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 23 ? PendingIntent.FLAG_IMMUTABLE : 0);
        return Build.VERSION.SDK_INT >= 26 ? PendingIntent.getForegroundService(this, rc, i, fl) : PendingIntent.getService(this, rc, i, fl);
    }

    private PendingIntent app(boolean askStop, int rc) {
        Intent i = new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        if (askStop) i.putExtra("askStop", true);
        return PendingIntent.getActivity(this, rc, i, PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 23 ? PendingIntent.FLAG_IMMUTABLE : 0));
    }

    private Notification.Builder builder(String ch) {
        return Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, ch) : new Notification.Builder(this);
    }

    private Notification watchNote(String title, String text, int progress, boolean paused, boolean controls) {
        Notification.Builder b = builder(CH_WATCH).setSmallIcon(android.R.drawable.stat_notify_sync_noanim)
                .setContentTitle(title).setContentText(text).setOngoing(true).setOnlyAlertOnce(true)
                .setContentIntent(app(false, 10));
        if (progress > 0) b.setProgress(1000, progress, false);
        if (controls) {
            b.addAction(new Notification.Action.Builder(null, paused ? "Продолжить" : "Пауза", svc(paused ? ACT_RESUME : ACT_PAUSE, paused ? 21 : 20)).build());
            b.addAction(new Notification.Action.Builder(null, "Стоп…", app(true, 11)).build());       // с подтверждением в приложении
        }
        b.addAction(new Notification.Action.Builder(null, "Не следить", svc(ACT_QUIT, 22)).build());
        return b.build();
    }

    private void alert(String title, String text, boolean withStop) { note(ID_ALERT, title, text, withStop); }

    private void lapseNote(android.net.Uri video, int frames) {
        Intent v = new Intent(Intent.ACTION_VIEW).setDataAndType(video, "video/mp4").addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
        PendingIntent pi = PendingIntent.getActivity(this, 30, v, PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 23 ? PendingIntent.FLAG_IMMUTABLE : 0));
        nm.notify(ID_LAPSE, builder(CH_ALERT).setSmallIcon(android.R.drawable.ic_menu_slideshow).setContentTitle("Таймлапс готов")
                .setContentText(frames + " кадров · лежит в галерее, папка PechatC5. Нажмите, чтобы посмотреть.").setAutoCancel(true).setContentIntent(pi).build());
    }

    /** Громкое уведомление; при идущей печати — с кнопками «Пауза» и «Остановить печать». */
    private void note(int id, String title, String text, boolean withStop) {
        Notification.Builder b = builder(CH_ALERT).setSmallIcon(android.R.drawable.stat_sys_warning)
                .setContentTitle(title).setContentText(text).setStyle(new Notification.BigTextStyle().bigText(text))
                .setAutoCancel(true).setContentIntent(app(false, 12));
        if (Build.VERSION.SDK_INT < 26) b.setPriority(Notification.PRIORITY_HIGH).setDefaults(Notification.DEFAULT_ALL);
        if (withStop) {
            b.addAction(new Notification.Action.Builder(null, "Остановить печать", svc(ACT_STOP, 23)).build());
            b.addAction(new Notification.Action.Builder(null, "Открыть", app(false, 13)).build());
        }
        nm.notify(id, b.build());
        if (id == ID_AI)                                                                   // брак — ещё и в Telegram (паузу и конец шлёт мост)
            Bridge.say(this, "⚠️ <b>" + Telegram.esc(title) + "</b>\n" + Telegram.esc(text),
                    Telegram.keyboard(new String[][][]{{{"📷 Фото", "photo"}, {"⏸ Пауза", "pause"}, {"⏹ Стоп", "stop"}}}));
    }
}
