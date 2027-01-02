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
            ACT_STOP = "app.c5print.STOP", ACT_QUIT = "app.c5print.QUIT",
            ACT_AGENT_FIX = "app.c5print.AGENT_FIX", ACT_AGENT_KEEP = "app.c5print.AGENT_KEEP", ACT_AUDIO = "app.c5print.AUDIO";
    static volatile boolean fixing;                  // агент собирает продолжение — не выключаться, когда печать «закончилась»
    private static final String CH_WATCH = "watch", CH_ALERT = "alert";
    private static final int ID_WATCH = 1, ID_ALERT = 2, ID_LAPSE = 3, ID_AI = 4, ID_AGENT = 5, ID_AUDIO = 6, ID_INSERT = 7;
    static volatile boolean running;
    static volatile boolean printingNow, activeNow;   // activeNow — печать идёт или на паузе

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
                else if (ACT_STOP.equals(act)) { c.job("cancel"); nm.cancel(ID_ALERT); nm.cancel(ID_AI); nm.cancel(ID_AGENT); prefs.edit().putLong("agentWaitUntil", 0).apply(); }
                else if (ACT_AGENT_KEEP.equals(act)) {                     // «продолжить как есть»: агент больше не трогает этот файл
                    boolean crit = "failure".equals(prefs.getString("agentIssue", ""));
                    prefs.edit().putLong("agentWaitUntil", 0).putString("agentMutedFile", c.detail().optString("printFileName", "")).apply();
                    nm.cancel(ID_AGENT);
                    if (crit) c.job("continue");
                    Bridge.say(this, "▶️ Продолжаю как есть. Цвет на этой печати больше не проверяю.", null);
                }
                else if (ACT_AGENT_FIX.equals(act)) { prefs.edit().putLong("agentWaitUntil", 0).apply(); nm.cancel(ID_AGENT); agentFix(false); }
                else if (ACT_AUDIO.equals(act)) recordAudio();
            } catch (Throwable e) { alert("Команда не дошла до принтера", FfClient.explain(e), false); }
        }).start();
    }

    /** Есть ли следующий стол в очереди — подсказка в уведомлении. */
    private String queueNote() {
        try {
            org.json.JSONArray q = new org.json.JSONArray(prefs.getString("queue", "[]"));
            int i = prefs.getInt("queueIdx", 0);
            return i < q.length() ? " Дальше — стол " + (i + 1) + " из " + q.length() + ": откройте приложение и нажмите «Печатать»." : "";
        } catch (Exception e) { return ""; }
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

    /** Слежение работает всё время, пока включено: ждёт печать, следит за ней, после конца — снова ждёт. */
    private void run() {
        while (loop == Thread.currentThread()) {
            cycle();
            try { Thread.sleep(2000); } catch (InterruptedException e) { return; }
        }
    }

    /** Одна печать: от ожидания до её конца (выход — печать закончилась). */
    private void cycle() {
        boolean wasPrinting = false, alertedPause = false, alertedLost = false;
        String alertedCut = "";
        String alertedError = "", file = "";
        long lastOk = System.currentTimeMillis(), idleSince = System.currentTimeMillis();
        int lastLayer = -1;
        long lastLayerAt = 0;
        double layerSec = 0;          // сглаженное время слоя, приведённое к скорости 100 %
        java.io.File tlDir = null;    // кадры таймлапса этой печати
        int tlCount = 0, tlLayer = -1000;
        long tlAt = 0, aiAt = 0, aiRecheckAt = 0, aiMutedUntil = 0;
        boolean aiErrShown = false;
        long agAt = 0, agRecheckAt = 0;
        agErr = false;
        String camUrl = "";
        while (loop == Thread.currentThread()) {
            long sleep = 5000;
            try {
                PhoneBridge.link(this);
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
                printingNow = act && !paused; activeNow = act;
                bridgeSound(act && !paused, now, file);
                boolean sane = p >= 0 && p <= 1 && !(p != 0 && Math.abs(p) < 1e-12);
                int speed = (int) Math.round(d.optDouble("printSpeedAdjust", 100));
                int back = LivePrint.critDone(prefs, d, act);                    // критичное место пройдено — прежняя скорость
                if (back > 0) { try { client().speed(back); } catch (Throwable ignored) { } }
                boolean critHold = prefs.getInt("critEnd", -1) >= 0;             // на критичном месте «Авто» скорость не трогает

                if (act) { wasPrinting = true; idleSince = now; int du = (int) d.optDouble("printDuration", 0); if (du > prefs.getInt("costDur", 0)) prefs.edit().putInt("costDur", du).apply(); }
                TempHold.enforce(prefs, d, act, client());                       // ручные температуры — до конца печати
                Stock.enforce(prefs, d, act && !paused, client());               // температура по катушке со склада
                SmartPrint.step(this, prefs, d, act, client());                  // «Умный»: подогрев заранее, спячка, скорость по сменам
                String cw = CopyWatch.step(this, prefs, d);                      // на принтере бывает обрезанная копия файла
                if (cw.isEmpty()) alertedCut = "";
                if (act && !cw.equals(alertedCut)) {                             // сначала «похоже», потом точный размер — сказать и то, и другое
                    alertedCut = cw; String t = CopyWatch.brief().split(":")[0]; alert(t, "«" + file + "»: " + cw, true);
                    Bridge.say(this, "⚠️ <b>" + Telegram.esc(t) + "</b>\n" + Telegram.esc("«" + file + "»: " + cw), Telegram.keyboard(new String[][][]{{{"📷 Фото", "photo"}, {"⏹ Стоп", "stop"}}}));
                }
                String cu = d.optString("cameraStreamUrl", "");
                camUrl = cu.isEmpty() ? "http://" + prefs.getString("ip", Defaults.IP).trim() + ":8080/?action=stream" : cu;
                String err = d.optString("errorCode", "");
                if ((!err.isEmpty() || s.equals("error")) && !err.equals(alertedError)) {
                    alertedError = err.isEmpty() ? "error" : err;
                    alert("Ошибка принтера " + err, "Печать «" + file + "» требует внимания. " + (CopyCheck.code(err).isEmpty() ? "Посмотрите на экран принтера." : err + ": " + CopyCheck.code(err)), act);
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
                    insertNote(d.optString("printFileName", ""), layer);
                    if (lastLayer >= 0 && layer > lastLayer && layer - lastLayer <= 20) {
                        double per = (now - lastLayerAt) / 1000.0 / (layer - lastLayer) * Math.max(speed, 10) / 100.0;
                        layerSec = layerSec == 0 ? per : layerSec * 0.6 + per * 0.4;
                    }
                    if (layer != lastLayer) { lastLayer = layer; lastLayerAt = now; }
                    boolean aiSpeed = prefs.getBoolean("aiOn", true) && !prefs.getString("aiKey", "").isEmpty();
                    if ("auto".equals(prefs.getString("speedMode", "normal")) && !aiSpeed && layerSec > 0 && layer > 3 && !critHold) {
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
                    if (prefs.getBoolean("aiOn", true) && !key.isEmpty() && layer > 5 && now > aiMutedUntil) {
                        long every = Math.max(20, prefs.getInt("aiSec", AiWatch.isGoogle(key) ? 120 : 60)) * 1000L;
                        boolean recheck = aiRecheckAt > 0 && now >= aiRecheckAt;
                        if (recheck || (aiRecheckAt == 0 && now - aiAt >= every)) {
                            aiAt = now;
                            byte[] jpg = CameraHub.grab(camUrl, 6000);
                            if (jpg != null) try {
                                AiWatch.Quality r = AiWatch.quality(key, AiWatch.model(prefs.getString("aiModel", ""), key), jpg,
                                        String.format(Locale.ROOT, "%.0f%%, слой %d из %d, скорость %d%%, файл %s", p * 100, layer, totalLayers, speed, file));
                                aiErrShown = false; busyRun[0] = 0;
                                // «Авто» по камере: совет нейросети шагом 10 %, в пределах 60–130 %
                                if ("auto".equals(prefs.getString("speedMode", "normal")) && !r.problem && !critHold) {
                                    int want = speed + ("slower".equals(r.speed) ? -10 : "faster".equals(r.speed) ? 10 : 0);
                                    want = Math.max(60, Math.min(130, want));
                                    if (want != speed) { try { client().speed(want); } catch (Throwable ignored) { } }
                                    prefs.edit().putString("aiLast", r.speed + ": " + r.reason).apply();
                                }
                                boolean bad = r.problem && r.confidence >= 0.6;
                                if (bad && !recheck) aiRecheckAt = now + 20000;             // перепроверим свежим кадром
                                else if (bad) {
                                    aiRecheckAt = 0; aiMutedUntil = now + 15 * 60000L;
                                    if (prefs.getBoolean("aiPause", true)) {
                                        prefs.edit().putLong("pauseAsked", now).apply();
                                        try { client().job("pause"); } catch (Throwable ignored) { }
                                    }
                                    note(ID_AI, "Похоже на брак печати", r.reason + (prefs.getBoolean("aiPause", true) ? " Печать поставлена на паузу." : " Посмотрите камеру."), true);
                                } else aiRecheckAt = 0;
                            } catch (Throwable e) {
                                aiRecheckAt = 0;
                                if (String.valueOf(e.getMessage()).contains("лимит")) aiMutedUntil = now + 30 * 60000L;   // лимит запросов — не долбим, ждём 30 мин
                                if (e instanceof AiWatch.Busy) aiMutedUntil = now + 5 * 60000L;              // перегрузка — молча повторим через 5 мин
                                if (quiet(e, 0) && !aiErrShown) { aiErrShown = true; note(ID_AI, "Слежение камерой не работает", String.valueOf(e.getMessage()), false); }
                            }
                        }
                    }
                    // ИИ-агент: брак, цвет и рисунок против задуманного; температуры против файла
                    if (!prefs.getString("deskIp", "").isEmpty() && now - deskCheckAt > 300000) {   // ноутбук-мост на связи — агент там, не дублируем
                        deskCheckAt = now;
                        deskUp = Desk.alive(prefs.getString("deskIp", ""));
                    }
                    if (prefs.getBoolean("agentOn", false) && !key.isEmpty() && layer > 3 && prefs.getLong("agentWaitUntil", 0) == 0 && !(deskUp && !prefs.getString("deskIp", "").isEmpty())
                            && !file.equals(prefs.getString("agentMutedFile", ""))) {
                        java.io.File sceneDir = new java.io.File(getFilesDir(), "scene");
                        boolean ours = SliceInfo.safeName(Scene.output(sceneDir)).equals(file);
                        if (prefs.getBoolean("agentGuard", true) && ours) guardTemps(d, file);
                        long every = Math.max(60, prefs.getInt("agentSec", 120)) * 1000L;
                        boolean recheck = agRecheckAt > 0 && now >= agRecheckAt;
                        if (recheck || (agRecheckAt == 0 && now - agAt >= every)) {
                            agAt = now;
                            byte[] c1 = CameraHub.grab(camUrl, 6000), c2 = PhoneBridge.on(this) && Cam2.url(this).contains("k=" + PhoneBridge.key(this)) ? PhoneBridge.snapshotLit(this) : Cam2.grab(this, Cam2.url(this), 8000);
                            if (c1 != null || c2 != null) try {
                                String colors = ours ? new String(Scene.file(sceneDir, "colors.txt") == null ? new byte[0] : Scene.file(sceneDir, "colors.txt"), java.nio.charset.StandardCharsets.UTF_8) : "";
                                String info = String.format(Locale.ROOT, "файл %s, %.0f%%, слой %d из %d. %s", file, p * 100, layer, totalLayers,
                                        ours ? "Задумано: " + colors : "Нарезано не в приложении — цвета сверять не с чем, ищи только брак.")
                                        + (bridgeLine.isEmpty() ? "" : " Микрофон у принтера: " + bridgeLine + ".");
                                Agent.Verdict v = Agent.check(key, AiWatch.model(prefs.getString("aiModel", ""), key), c1, c2,
                                        ours ? Scene.file(sceneDir, "expected.jpg") : null, ours ? Scene.file(sceneDir, "photo.jpg") : null, info);
                                busyRun[1] = 0;
                                prefs.edit().putString("agentLast", (v.failure ? "брак: " : v.mismatch ? "цвет: " : "норма: ") + v.reason).apply();
                                boolean bad = (v.failure || (v.mismatch && ours)) && v.confidence >= 0.65;
                                if (bad && !recheck) agRecheckAt = now + 25000;          // перепроверим свежим кадром
                                else if (bad) { agRecheckAt = 0; agentAlarm(v, c1 != null ? c1 : c2, file); }
                                else agRecheckAt = 0;
                            } catch (Throwable e) {
                                agRecheckAt = 0;
                                if (e instanceof AiWatch.Busy) agAt = now - every + 5 * 60000L;              // перегрузка — повтор через 5 мин
                                if (quiet(e, 1) && !agErr) { agErr = true; note(ID_AGENT, "ИИ-агент не может проверить", String.valueOf(e.getMessage()), false); }
                            }
                        }
                    }
                } else if (!act) { lastLayer = -1; layerSec = 0; }

                if (fixing) { try { Thread.sleep(5000); } catch (InterruptedException e) { return; } continue; }
                // ответа нет — агент решает сам (только если разрешено и продолжение уже проверено вручную)
                long waitUntil = prefs.getLong("agentWaitUntil", 0);
                if (waitUntil > 0 && now >= waitUntil) {
                    prefs.edit().putLong("agentWaitUntil", 0).apply();
                    boolean mism = "mismatch".equals(prefs.getString("agentIssue", ""));
                    if (mism) { if (act) colorTimeout(file); }
                    else note(ID_AGENT, "Печать ждёт вас", "Похоже на брак — продолжать сам не буду. Посмотрите камеру.", true);
                }
                if (!act && wasPrinting) {
                    boolean early = !cw.isEmpty();                                   // «завершено», а по файлу ещё печатать и печатать
                    boolean ok = !early && (s.equals("completed") || s.equals("ready"));
                    if (ok && file.contains("_prodolzhenie") && !prefs.getBoolean("superVerified", false)) {
                        prefs.edit().putBoolean("superVerified", true).apply();            // продолжение допечаталось — можно доверять автоисправлению
                        alert("Супер-старт проверен", "Продолжение допечаталось. В настройках ИИ-агента теперь можно разрешить исправлять самому.", false);
                    }
                    ArtLog.finished(prefs, file, ok);
                    String cst = ok ? Cost.finish(prefs, file, Math.max(prefs.getInt("costDur", 0), (int) d.optDouble("printDuration", 0))) : null;
                    if (cst != null) cst = cst.substring(cst.indexOf("Себестоимость")).split("\n")[0];
                    if (early) alert("Печать кончилась раньше времени", (file.isEmpty() ? "" : "«" + file + "»: ") + cw, false);
                    else alert(ok ? "Печать завершена" : s.startsWith("cancel") ? "Печать отменена" : "Печать остановлена",
                            (file.isEmpty() ? "" : "«" + file + "». ") + (cst != null ? cst + ". " : "") + (ok ? "Снимите деталь и подтвердите завершение на экране принтера." : "") + queueNote(), false);
                    if (tlDir != null && tlCount >= 12) {
                        nm.notify(ID_WATCH, watchNote("Собираю таймлапс…", tlCount + " кадров", 0, false, false));
                        try {
                            android.net.Uri u = Timelapse.build(this, tlDir, file.replaceAll("\\.gcode(\\.3mf)?$", ""));
                            if (u != null) lapseNote(u, tlCount);
                        } catch (Throwable e) { note(ID_LAPSE, "Таймлапс не собрался", String.valueOf(e.getMessage()), false); }
                    }
                    return;                                                          // печать закончилась — ждём следующую
                }

                String title = !act ? "Слежение · жду печать" : MainActivity.stateRu(d) + (sane && extruding ? String.format(Locale.ROOT, " · %.0f%%", p * 100) : "");
                int dur = (int) d.optDouble("printDuration", 0);
                String text = act && sane && extruding ? "Слой " + d.optInt("printLayer", 0) + " из " + d.optInt("targetPrintLayer", 0)
                        + (!CopyWatch.at().isEmpty() ? " · оборвётся ≈ " + CopyWatch.at() : p >= 0.02 && dur > 0 ? " · осталось ≈ " + SliceInfo.hms((int) (dur * (1 - p) / p)) : "") : !act ? "Принтер: " + MainActivity.stateRu(d) : file;
                nm.notify(ID_WATCH, watchNote(title, text, act && sane ? (int) Math.round(p * 1000) : 0, paused, extruding || paused));
                if (act) sleep = TempHold.any(prefs) || "smart".equals(prefs.getString("speedMode", "")) ? 1500 : 4000;                   // держим ваши температуры — проверяем чаще
                else sleep = 20000;                                                    // ждём печать — реже, бережём батарею
                prefs.edit().putLong("watchOk", now).putString("watchErr", "").apply();
            } catch (Throwable e) {
                if (e instanceof FfClient.ApiException && ((FfClient.ApiException) e).code == -2) {   // режим LAN выключен: камера есть, управления нет
                    prefs.edit().putString("watchErr", FfClient.explain(e)).putLong("watchErrAt", System.currentTimeMillis()).apply();
                    sleep = camOnly();
                    try { Thread.sleep(sleep); } catch (InterruptedException x) { return; }
                    continue;
                }
                long gone = System.currentTimeMillis() - lastOk;
                nm.notify(ID_WATCH, watchNote("Нет связи с принтером", "Последний ответ " + (gone / 60000) + " мин назад · жду", 0, false, false));
                prefs.edit().putString("watchErr", FfClient.explain(e)).putLong("watchErrAt", System.currentTimeMillis()).apply();
                if (wasPrinting && gone > 3 * 60 * 1000L && !alertedLost) {
                    alertedLost = true;
                    String w = NetCheck.now(this, prefs.getString("ip", Defaults.IP).trim());
                    alert("Нет связи с принтером", "Печать, скорее всего, продолжается, но телефон её не видит." + (w.isEmpty() ? " Проверьте Wi-Fi." : "\n" + w.replaceFirst("\n", ". ")), false);
                }
                sleep = gone > 10 * 60 * 1000L ? 60000 : 10000;                         // долго нет связи — проверяем реже, но не бросаем
            }
            try { Thread.sleep(sleep); } catch (InterruptedException e) { return; }
        }
    }

    // ------------------------------------------------------------------ только камера (режим LAN выключен)
    private byte[] coPrev;
    private long coMoveAt, coAiAt, coRecheckAt, coMutedUntil;
    private boolean coErrShown;

    /** Уменьшенный серый кадр 32×24 — сравнить два снимка и понять, двигается ли голова (идёт ли печать). */
    private static int[] thumb(byte[] jpg) {
        if (jpg == null) return null;
        android.graphics.BitmapFactory.Options o = new android.graphics.BitmapFactory.Options(); o.inSampleSize = 8;
        android.graphics.Bitmap b = android.graphics.BitmapFactory.decodeByteArray(jpg, 0, jpg.length, o);
        if (b == null) return null;
        android.graphics.Bitmap t = android.graphics.Bitmap.createScaledBitmap(b, 32, 24, true);
        int[] px = new int[32 * 24]; t.getPixels(px, 0, 32, 0, 0, 32, 24);
        for (int i = 0; i < px.length; i++) { int c = px[i]; px[i] = (((c >> 16) & 255) * 3 + ((c >> 8) & 255) * 6 + (c & 255)) / 10; }
        return px;
    }

    /** Доля заметно изменившихся точек между двумя снимками (0…1). */
    static double moved(int[] a, int[] b) {
        if (a == null || b == null || a.length != b.length) return 0;
        int n = 0; for (int i = 0; i < a.length; i++) if (Math.abs(a[i] - b[i]) > 18) n++;
        return n / (double) a.length;
    }

    /**
     * Принтер не пускает в управление (режим LAN выключен), но камера отдаёт видео. Движение в кадре = идёт печать:
     * тогда нейросеть смотрит кадр, и на брак (два раза подряд) приходит уведомление. Паузу поставить нельзя — только сказать.
     * Возвращает паузу до следующей проверки, мс.
     */
    private long camOnly() {
        String url = "http://" + prefs.getString("ip", Defaults.IP).trim() + ":8080/?action=stream";
        long now = System.currentTimeMillis();
        byte[] a = CameraHub.grab(url, 6000);
        if (a == null) {
            nm.notify(ID_WATCH, watchNote("Режим LAN выключен", "Камера тоже не отвечает · жду", 0, false, false));
            return 60000;
        }
        try { Thread.sleep(3000); } catch (InterruptedException e) { return 60000; }
        byte[] b = CameraHub.grab(url, 6000);
        double m = moved(thumb(a), thumb(b != null ? b : a));
        if (m > 0.01) coMoveAt = now;
        boolean printing = now - coMoveAt < 3 * 60000L;
        String key = prefs.getString("aiKey", "");
        boolean ai = prefs.getBoolean("aiOn", true) && !key.isEmpty();
        nm.notify(ID_WATCH, watchNote(printing ? "Только камера · идёт печать" : "Только камера · жду печать",
                "Режим LAN выключен: статуса и паузы нет" + (ai ? ", ИИ смотрит камеру и предупредит о браке" : ", включите ИИ для слежения"), 0, false, false));
        if (!printing || !ai || now < coMutedUntil) return printing ? 30000 : 60000;
        long every = Math.max(60, prefs.getInt("aiSec", AiWatch.isGoogle(key) ? 120 : 60)) * 1000L;
        boolean recheck = coRecheckAt > 0 && now >= coRecheckAt;
        if (!recheck && (coRecheckAt > 0 || now - coAiAt < every)) return 20000;
        coAiAt = now;
        byte[] jpg = b != null ? b : a;
        try {
            AiWatch.Quality r = AiWatch.quality(key, AiWatch.model(prefs.getString("aiModel", ""), key), jpg,
                    "Режим LAN выключен — слой, процент и файл неизвестны. Если на столе ничего не печатается, это не брак.");
            coErrShown = false; busyRun[2] = 0;
            boolean bad = r.problem && r.confidence >= 0.6;
            if (bad && !recheck) { coRecheckAt = now + 20000; return 20000; }
            coRecheckAt = 0;
            if (bad) {
                coMutedUntil = now + 15 * 60000L;
                note(ID_AI, "Похоже на брак печати", r.reason + " Режим LAN выключен — поставить паузу я не могу, остановите на экране принтера.", false);
            }
        } catch (Throwable e) {
            coRecheckAt = 0;
            if (String.valueOf(e.getMessage()).contains("лимит")) coMutedUntil = now + 30 * 60000L;
            if (e instanceof AiWatch.Busy) coMutedUntil = now + 5 * 60000L;
            if (quiet(e, 2) && !coErrShown) { coErrShown = true; note(ID_AI, "Слежение камерой не работает", String.valueOf(e.getMessage()), false); }
        }
        return 20000;
    }

    // ------------------------------------------------------------------ ИИ-агент
    private boolean agErr, deskUp;
    private long brAt, brSeen = -1;
    static volatile String bridgeLine = "";

    /** Телефон-мост: новые звуковые события (стук, скрежет, тишина) — уведомление во время печати; строка звука — агенту. */
    private void bridgeSound(boolean printing, long now, String file) {
        if (!PhoneBridge.on(this) || now - brAt < 15000) return;
        brAt = now;
        try {
            org.json.JSONObject st = PhoneBridge.status(this, printing);
            bridgeLine = PhoneBridge.line(st);
            org.json.JSONArray ev = PhoneBridge.events(this);
            long newest = brSeen;
            for (int i = 0; i < ev.length(); i++) {
                org.json.JSONObject e = ev.getJSONObject(i);
                long t = e.optLong("time");
                if (t <= brSeen) continue;
                newest = Math.max(newest, t);
                if (brSeen < 0) continue;                                    // при первом опросе — только запомнить, старое не показываем
                String k = e.optString("kind");
                boolean always = k.equals("overheat") || k.equals("перегрев");
                if (printing || always)
                    note(ID_AUDIO, (PhoneBridge.isEye(k) ? "Камера моста: " : "Звук у принтера: ") + PhoneBridge.kindRu(k), (file.isEmpty() ? "" : file + " · ") + (PhoneBridge.isEye(k) ? "свой анализ кадра на мосте (без интернета) — посмотрите камеру." : "посмотрите камеру. Запись звука — на телефоне-мосте (события)."), false);
            }
            brSeen = Math.max(newest, brSeen < 0 ? 0 : brSeen);
        } catch (Throwable ignored) { bridgeLine = ""; }
    }
    private final int[] busyRun = new int[3];

    /** true — показать ошибку. Перегрузка сервиса ИИ (Busy) — только если не проходит час подряд (12 попыток); удачный ответ сбрасывает счёт. */
    private boolean quiet(Throwable e, int k) {
        if (!(e instanceof AiWatch.Busy)) { busyRun[k] = 0; return true; }
        return ++busyRun[k] >= 12;
    }
    private long deskCheckAt;
    private String guardFile = "";
    private int[] guardExp;
    private int guardBad;

    /** Брак (критично) — пауза + уведомление. Цвет не тот (не критично) — только уведомление, печать идёт;
     *  нет ответа 5 мин — сам: нужный пластик заправлен → супер-пауза, переразложить цвета, продолжить; не заправлен — только уведомить. */
    static final int COLOR_WAIT_MIN = 5;
    private void agentAlarm(Agent.Verdict v, byte[] jpg, String file) {
        boolean crit = v.failure;
        prefs.edit().putString("agentIssue", crit ? "failure" : "mismatch")
                .putLong("agentWaitUntil", System.currentTimeMillis() + (crit ? prefs.getInt("agentWait", 10) : COLOR_WAIT_MIN) * 60000L).apply();
        if (crit) {
            prefs.edit().putLong("pauseAsked", System.currentTimeMillis()).apply();
            try { client().job("pause"); } catch (Throwable ignored) { }
        }
        String title = crit ? "ИИ-агент: брак — печать на паузе" : "ИИ-агент: цвет не тот (печать идёт)";
        String text = v.reason + (crit ? " Печать на паузе." : " Печать НЕ останавливаю. Если не ответите за " + COLOR_WAIT_MIN
                + " мин: нужный пластик есть в соплах — сам поставлю на паузу, переложу цвета и продолжу; нет — просто печатаю дальше.");
        Notification.Builder b = builder(CH_ALERT).setSmallIcon(android.R.drawable.stat_sys_warning).setContentTitle(title).setContentText(text)
                .setStyle(new Notification.BigTextStyle().bigText(text)).setAutoCancel(true).setContentIntent(app(false, 14));
        if (Build.VERSION.SDK_INT < 26) b.setPriority(Notification.PRIORITY_HIGH).setDefaults(Notification.DEFAULT_ALL);
        if (!crit) b.addAction(new Notification.Action.Builder(null, "Исправить сейчас", svc(ACT_AGENT_FIX, 24)).build());
        b.addAction(new Notification.Action.Builder(null, crit ? "Продолжить" : "Оставить так", svc(ACT_AGENT_KEEP, 25)).build());
        if (!Cam2.url(this).isEmpty()) b.addAction(new Notification.Action.Builder(null, "🎙 Звук 30 с", svc(ACT_AUDIO, 26)).build());
        nm.notify(ID_AGENT, b.build());
        if (jpg != null) Bridge.photo(this, jpg, "⚠️ " + title);
        String[][] row1 = crit ? new String[][]{{"▶️ Продолжить", "agent_keep"}, {"⏹ Стоп", "stop"}}
                : new String[][]{{"🛠 Исправить сейчас", "agent_fix"}, {"▶️ Оставить так", "agent_keep"}, {"⏹ Стоп", "stop"}};
        Bridge.say(this, "⚠️ <b>" + Telegram.esc(title) + "</b>\n" + Telegram.esc(text),
                Telegram.keyboard(new String[][][]{row1, {{"📷 Фото", "photo"}, {"🎙 Звук 30 с", "audio"}}}));
    }

    /** Цвет не тот, ответа нет: проверить, заправлен ли нужный пластик; есть — исправить, нет — уведомить и не трогать печать. */
    private void colorTimeout(String file) {
        new Thread(() -> {
            try {
                java.io.File sceneDir = new java.io.File(getFilesDir(), "scene");
                if (!SliceInfo.safeName(Scene.output(sceneDir)).equals(file)) throw new java.io.IOException("файл нарезан не в приложении — с чем сверять цвета, неизвестно");
                Agent.ColorCheck cc = Agent.colorCheck(sceneDir, Agent.slots(client().detail(), null));
                if (cc.missing.isEmpty() && cc.changes) { agentFix(true); return; }
                prefs.edit().putString("agentMutedFile", file).apply();            // больше не дёргаем по цвету на этой печати
                String msg = !cc.missing.isEmpty() ? "Нужного пластика нет в соплах (" + String.join(", ", cc.missing) + "). Печать не трогаю, цвет на этой печати больше не проверяю."
                        : "Цвета уже разложены по самым похожим соплам — исправлять нечем. Печать не трогаю.";
                note(ID_AGENT, "ИИ-агент: цвет не исправить", msg, false);
                Bridge.say(this, "ℹ️ " + Telegram.esc(msg), null);
            } catch (Throwable e) {
                prefs.edit().putString("agentMutedFile", file).apply();
                note(ID_AGENT, "ИИ-агент: цвет не исправить", FfClient.explain(e) + ". Печать не трогаю.", false);
            }
        }, "agent-color").start();
    }

    /** Температуры против файла: стол ушёл больше чем на 8° или все сопла выключены во время печати — вернуть и сообщить. */
    private void guardTemps(JSONObject d, String file) {
        try {
            if (!file.equals(guardFile)) {
                java.io.File g = new java.io.File(getFilesDir(), "lastprint.gcode");
                if (!g.exists() || !file.equals(prefs.getString("lastPrintName", ""))) g = new java.io.File(new java.io.File(getFilesDir(), "sliced"), file);
                guardExp = g.exists() ? Agent.expectedTemps(g) : null;
                guardFile = file;
                guardBad = 0;
            }
            if (guardExp == null) return;
            double bed = d.optDouble("platTargetTemp", -1);
            org.json.JSONArray nt = d.optJSONArray("nozzleTargetTemps");
            boolean nozOff = nt != null;
            int used = 0;
            for (int k = 0; k < 4 && nt != null; k++) if (guardExp[k + 1] > 0) { used++; if (nt.optDouble(k, 0) > 0) nozOff = false; }
            boolean bedBad = guardExp[0] > 0 && bed >= 0 && Math.abs(bed - guardExp[0]) > 8;
            if (!(bedBad || (nozOff && used > 0))) { guardBad = 0; return; }
            if (++guardBad < 3) return;                                   // три опроса подряд (~12 с)
            guardBad = 0;
            int[] n = {-200, -200, -200, -200};
            if (nozOff) for (int k = 0; k < 4; k++) if (guardExp[k + 1] > 0) n[k] = guardExp[k + 1];
            client().temperature(n, bedBad ? guardExp[0] : -200, -200);
            String msg = (bedBad ? String.format(Locale.ROOT, "Стол: было %.0f°, вернул %d° как в файле. ", bed, guardExp[0]) : "")
                    + (nozOff ? "Сопла оказались выключены — включил обратно по файлу." : "");
            note(ID_AGENT, "ИИ-агент поправил температуру", msg, false);
            Bridge.say(this, "🌡 " + Telegram.esc(msg), null);
        } catch (Throwable ignored) { }
    }

    /** Супер-пауза → цвета по заправленному пластику → нарезка → продолжение с того же слоя. */
    private void agentFix(boolean auto) {
        if (fixing) return;
        fixing = true;
        new Thread(() -> {
            String step = "проверка";
            try {
                FfClient c = client();
                JSONObject d = c.detail();
                String file = d.optString("printFileName", "");
                java.io.File sceneDir = new java.io.File(getFilesDir(), "scene");
                if (!SliceInfo.safeName(Scene.output(sceneDir)).equals(file)) throw new java.io.IOException("этот файл нарезан не в приложении (или до версии 4.4) — стол не сохранён");
                java.io.File lp = new java.io.File(getFilesDir(), "lastprint.gcode");
                if (!lp.exists() || !file.equals(prefs.getString("lastPrintName", ""))) lp = new java.io.File(new java.io.File(getFilesDir(), "sliced"), file);
                java.util.List<Double> zs = Resume.layerZ(lp);
                int layer = d.optInt("printLayer", 0);
                if (layer < 1) layer = Resume.layerAt(lp, d.optDouble("printProgress", 0)) + 1;
                double z = zs.get(Math.min(layer, zs.size()) - 1);
                boolean tower = Resume.towerBelow(lp, z);
                prefs.edit().putFloat("superZ", (float) z).putInt("superLayer", layer).putString("superName", file).putBoolean("superTower", tower).apply();
                Bridge.say(this, String.format(Locale.ROOT, "🛠 %sИсправляю: супер-пауза на слое %d (%.2f мм)…", auto ? "Ответа нет. " : "", layer, z), null);
                step = "остановка";
                c.job("cancel");
                long t0 = System.currentTimeMillis();
                boolean told = false;
                while (true) {                                                  // ждём, пока принтер освободится
                    Thread.sleep(5000);
                    String st = c.detail().optString("status", "").toLowerCase(Locale.ROOT);
                    if (st.equals("ready")) break;
                    if (!told && System.currentTimeMillis() - t0 > 120000) {
                        told = true;
                        note(ID_AGENT, "Подтвердите на экране принтера", "Печать остановлена, но принтер ждёт подтверждения. Нажмите «ОК» на экране — сразу продолжу.", false);
                        Bridge.say(this, "👆 Принтер ждёт подтверждения на экране после остановки. Нажмите там «ОК» — сразу продолжу.", null);
                    }
                    if (System.currentTimeMillis() - t0 > 30 * 60000L) throw new java.io.IOException("принтер не освободился за 30 минут");
                }
                step = "нарезка";
                String[] mats = new String[4];
                int[] slot = Agent.slots(c.detail(), mats);
                org.json.JSONObject pack;
                try (java.io.InputStream in = getAssets().open("slicer/pack.json")) {
                    java.io.ByteArrayOutputStream bo = new java.io.ByteArrayOutputStream();
                    byte[] b = new byte[65536]; int n;
                    while ((n = in.read(b)) > 0) bo.write(b, 0, n);
                    pack = new org.json.JSONObject(new String(bo.toByteArray(), java.nio.charset.StandardCharsets.UTF_8));
                }
                java.io.File outDir = new java.io.File(getFilesDir(), "sliced");
                outDir.mkdirs();
                Agent.Fix f = Agent.reslice(sceneDir, new java.io.File(getApplicationInfo().nativeLibraryDir, "libcuraengine.so"), pack, slot, mats, z, !tower, outDir);
                step = "запуск";
                java.nio.file.Files.copy(f.file.toPath(), new java.io.File(getFilesDir(), "lastprint.gcode").toPath(), java.nio.file.StandardCopyOption.REPLACE_EXISTING);
                prefs.edit().putString("lastPrintName", f.name).apply();
                org.json.JSONArray maps = new org.json.JSONArray();
                SliceInfo si = SliceInfo.read(f.file, f.name);
                for (SliceInfo.Filament fl : si.filaments) {
                    int t = fl.id - 1;
                    maps.put(new JSONObject().put("toolId", t).put("slotId", t + 1).put("materialName", mats[t] == null ? fl.type : mats[t])
                            .put("toolMaterialColor", fl.color.isEmpty() ? "#FFFFFF" : fl.color)
                            .put("slotMaterialColor", slot[t] == 0 ? "#FFFFFF" : String.format("#%06X", slot[t] & 0xFFFFFF)));
                }
                PrintJob.run(c, f.file, f.name, false, false, false, maps, (a, b) -> { }, st -> { });
                prefs.edit().remove("superZ").putString("agentMutedFile", "").apply();
                String msg = String.format(Locale.ROOT, "Продолжаю с %.2f мм. Цвета: %s.", z, f.report);
                note(ID_AGENT, "ИИ-агент исправил и продолжил", msg, false);
                Bridge.say(this, "✅ " + Telegram.esc(msg), null);
            } catch (Throwable e) {
                String msg = "Не получилось на шаге «" + step + "»: " + FfClient.explain(e);
                note(ID_AGENT, "ИИ-агент не смог исправить", msg + (step.equals("проверка") ? " Печать на паузе." : " Супер-пауза сохранена — можно продолжить вручную «▶▶ Супер-старт»."), false);
                Bridge.say(this, "❌ " + Telegram.esc(msg), null);
            } finally { fixing = false; }
        }, "agent-fix").start();
    }

    /** Звук с доп. камеры 30 с — только по вашей команде (кнопка в тревоге или в Telegram). */
    private void recordAudio() {
        String u = Cam2.url(this);
        if (!u.startsWith("rtsp://")) { note(ID_AUDIO, "Звук не записать", "Доп. камера не подключена (нужна RTSP-камера со звуком).", false); return; }
        new Thread(() -> {
            try (Rtsp r = new Rtsp(u)) {
                java.io.File dir = getExternalFilesDir(null);
                java.io.File f = r.recordAudio(dir == null ? getFilesDir() : dir, "zvuk_" + System.currentTimeMillis() / 1000, 30);
                if (f == null) { note(ID_AUDIO, "У камеры нет звука", "Камера не отдаёт звук по RTSP.", false); return; }
                note(ID_AUDIO, "Звук записан (30 с)", "Файл: " + f.getName() + " (Android/data/" + getPackageName() + "/files).", false);
                Bridge.file(this, f, "🎙 Звук у принтера, 30 с");
            } catch (Throwable e) { note(ID_AUDIO, "Звук не записался", FfClient.explain(e), false); }
        }, "audio").start();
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

    /** Закладные: за слой до остановки — «приготовьте магниты», на остановке — «кладите, есть N мин». */
    private void insertNote(String file, int layer) {
        String spec = prefs.getString("insPause_" + file, "");
        if (spec.isEmpty() || layer <= 0) return;
        for (String e : spec.split(";")) {
            String[] kv = e.split("\\|", 3);
            if (kv.length < 3) continue;
            int pl, sec;
            try { pl = Integer.parseInt(kv[0]); sec = Integer.parseInt(kv[1]); } catch (NumberFormatException x) { continue; }
            String key = "insTold_" + file + "#" + pl;
            int told = prefs.getInt(key, 0);
            String mins = sec % 60 == 0 ? sec / 60 + " мин" : sec + " с";
            if (told < 1 && layer >= pl - 3 && layer < pl - 1) {
                prefs.edit().putInt(key, 1).apply();
                note(ID_INSERT, "Скоро закладная: " + kv[2], "Через пару слоёв (перед слоем " + pl + ") принтер остановится на " + mins + ". Приготовьте: " + kv[2] + ".", false);
            } else if (told < 2 && layer >= pl - 1 && layer <= pl) {
                prefs.edit().putInt(key, 2).apply();
                note(ID_INSERT, "Положите: " + kv[2], "Принтер остановился перед слоем " + pl + " и ждёт " + mins + ". Голова сзади, стол опущен — положите закладные в гнёзда, дальше печать пойдёт сама.", false);
                Bridge.say(this, "🧲 Положите: " + Telegram.esc(kv[2]) + " — принтер ждёт " + mins + " перед слоем " + pl, null);
            }
        }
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
