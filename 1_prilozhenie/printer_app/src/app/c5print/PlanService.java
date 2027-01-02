package app.c5print;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.util.Locale;

/**
 * Выполнение плана: уведомление «через 5 минут печать» с кнопками «Отменить» и «Сейчас» (и то же в Telegram),
 * затем проверка принтера и стола камерой, и только потом запуск. Если стол занят — печать рядом с предметом
 * (если разрешено в плане, есть ключ нейросети и деталь помещается), иначе — отказ с фото.
 */
public class PlanService extends Service {
    static final String ACT_CANCEL = "app.c5print.PLAN_CANCEL", ACT_NOW = "app.c5print.PLAN_NOW";
    private static final String CH = "plan";
    private static final int ID = 40;
    private NotificationManager nm;
    private SharedPreferences prefs;

    @Override public IBinder onBind(Intent i) { return null; }

    @Override
    public void onCreate() {
        super.onCreate();
        nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        prefs = getSharedPreferences("printer", MODE_PRIVATE);
        if (Build.VERSION.SDK_INT >= 26)
            nm.createNotificationChannel(new NotificationChannel(CH, "Запланированная печать", NotificationManager.IMPORTANCE_HIGH));
    }

    static void cancel(Context c, String id) { Plans.prefs(c).edit().putString("planCmd_" + id, "cancel").apply(); }

    static void now(Context c, String id) { Plans.prefs(c).edit().putString("planCmd_" + id, "now").apply(); }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        String id = intent == null ? null : intent.getStringExtra("id");
        String act = intent == null ? null : intent.getAction();
        if (id != null && ACT_CANCEL.equals(act)) { cancel(this, id); return START_NOT_STICKY; }
        if (id != null && ACT_NOW.equals(act)) { now(this, id); return START_NOT_STICKY; }
        JSONObject p = id == null ? null : Plans.get(this, id);
        if (p == null) { stopSelf(); return START_NOT_STICKY; }
        startForeground(ID + Math.abs(id.hashCode() % 1000), note(p, "Печать через 5 минут", p.optString("name"), true));
        new Thread(() -> run(p), "plan").start();
        return START_NOT_STICKY;
    }

    private PendingIntent act(String action, String id, int rc) {
        Intent i = new Intent(this, PlanService.class).setAction(action).putExtra("id", id);
        return PendingIntent.getService(this, rc, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    private Notification note(JSONObject p, String title, String text, boolean buttons) {
        String id = p.optString("id");
        Notification.Builder b = (Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, CH) : new Notification.Builder(this))
                .setSmallIcon(android.R.drawable.ic_lock_idle_alarm).setContentTitle(title).setContentText(text)
                .setStyle(new Notification.BigTextStyle().bigText(text)).setOnlyAlertOnce(false);
        if (buttons) {
            b.setUsesChronometer(true).setChronometerCountDown(true).setWhen(System.currentTimeMillis() + Plans.WAIT_MS);
            b.addAction(new Notification.Action.Builder(null, "Отменить", act(ACT_CANCEL, id, id.hashCode())).build());
            b.addAction(new Notification.Action.Builder(null, "Начать сейчас", act(ACT_NOW, id, id.hashCode() + 1)).build());
        }
        return b.build();
    }

    private void tell(JSONObject p, String title, String text) {
        nm.notify(ID + 500 + Math.abs(p.optString("id").hashCode() % 1000), note(p, title, text, false));
        Bridge.say(this, "<b>" + Telegram.esc(title) + "</b>\n" + Telegram.esc(text), null);
    }

    private FfClient client() {
        return new FfClient(prefs.getString("ip", Defaults.IP), prefs.getString("sn", Defaults.SERIAL), prefs.getString("code", ""));
    }

    private void run(JSONObject p) {
        String id = p.optString("id");
        PowerManager.WakeLock wl = ((PowerManager) getSystemService(POWER_SERVICE)).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "c5print:plan");
        wl.acquire(20 * 60 * 1000L);
        try {
            Bridge.say(this, "⏰ <b>Через 5 минут печать</b>\n" + Telegram.esc(p.optString("name")) + "\nЕсли не отменить, проверю стол камерой и начну.",
                    Telegram.keyboard(new String[][][]{{{"Отменить", "plan_cancel:" + id}, {"Начать сейчас", "plan_now:" + id}}}));
            long until = System.currentTimeMillis() + Plans.WAIT_MS;
            String cmd = "";
            while (System.currentTimeMillis() < until) {
                cmd = prefs.getString("planCmd_" + id, "");
                if (!cmd.isEmpty()) break;
                Thread.sleep(1000);
            }
            prefs.edit().remove("planCmd_" + id).apply();
            Plans.remove(this, id);
            if (cmd.equals("cancel")) { tell(p, "Печать отменена", p.optString("name")); return; }
            go(p);
        } catch (Throwable e) {
            tell(p, "Запланированная печать не началась", FfClient.explain(e));
        } finally {
            if (wl.isHeld()) wl.release();
            stopForeground(true);
            stopSelf();
        }
    }

    private void go(JSONObject p) throws Exception {
        FfClient c = client();
        JSONObject d = c.detail();
        String st = d.optString("status", "").toLowerCase(Locale.ROOT);
        if (!st.equals("ready")) {
            tell(p, "Печать не начата", st.equals("completed") ? "Принтер ждёт, когда снимут прошлую деталь и подтвердят на его экране."
                    : "Принтер занят: " + MainActivity.stateRu(d) + ".");
            return;
        }
        String camUrl = d.optString("cameraStreamUrl", "");
        if (camUrl.isEmpty()) camUrl = "http://" + prefs.getString("ip", Defaults.IP).trim() + ":8080/?action=stream";
        byte[] jpg = CameraHub.grab(camUrl, 8000);
        if (jpg == null) { tell(p, "Печать не начата", "Камера не дала кадр — не могу проверить стол."); return; }

        String key = prefs.getString("aiKey", "");
        BedCheck.Result bed = !key.isEmpty() ? BedCheck.ai(key, AiWatch.model(prefs.getString("aiModel", ""), key), jpg)
                : BedCheck.reference(refFromPrefs(), gray(jpg));
        File file = p.optString("file").isEmpty() ? null : new File(p.optString("file"));
        String name = p.optString("stored").isEmpty() ? SliceInfo.safeName(p.optString("name")) : p.optString("stored");
        boolean lev = p.optBoolean("leveling");
        if (!bed.empty) {
            double[] shift = null;
            if (p.optBoolean("beside") && bed.sure && bed.occupied.length > 0 && file != null) {
                double[] fp = Gcode.footprint(file);
                if (fp != null) shift = Gcode.findSpot(fp, bed.occupied, 25);
            }
            if (shift == null) {
                Bridge.photo(this, jpg, "🛑 <b>Стол занят — печать не начата</b>\n" + Telegram.esc(bed.reason));
                tell(p, "Стол занят — печать не начата", bed.reason);
                return;
            }
            File moved = new File(getCacheDir(), "moved.gcode");
            Gcode.shift(file, moved, shift[0], shift[1]);
            file = moved;
            name = name.replace(".gcode", "") + "_rjadom.gcode";
            lev = false;                                            // выравнивание прощупывает весь стол — заденет деталь
            Bridge.say(this, String.format(Locale.ROOT, "↔️ Стол занят (%s). Печатаю рядом: сдвиг %.0f мм вправо, %.0f мм назад, без выравнивания стола.",
                    Telegram.esc(bed.reason), shift[0], shift[1]), null);
        }
        if (file != null) { PrintJob.fixEnd(file); CopyWatch.keep(this, prefs, file, name, "[]"); }      // по своей копии видно, целый ли файл на принтере
        PrintJob.run(c, file, name, lev, false, false, new JSONArray(), null, s -> { });
        prefs.edit().putString("speedMode", "normal").apply();
        tell(p, "Запланированная печать началась", p.optString("name") + " · " + bed.reason);
        if (prefs.getBoolean("watch", true)) WatchService.start(this);
    }

    private int[] refFromPrefs() {
        String s = prefs.getString("bedRef", "");
        if (s.isEmpty()) return null;
        String[] a = s.split(",");
        int[] r = new int[a.length];
        for (int i = 0; i < a.length; i++) r[i] = Integer.parseInt(a[i]);
        return r;
    }

    /** Кадр → яркости 64×48 для сравнения со снимком пустого стола. */
    static int[] gray(byte[] jpg) {
        Bitmap b = BitmapFactory.decodeByteArray(jpg, 0, jpg.length);
        if (b == null) return null;
        Bitmap s = Bitmap.createScaledBitmap(b, 64, 48, true);
        int[] px = new int[64 * 48];
        s.getPixels(px, 0, 64, 0, 0, 64, 48);
        for (int i = 0; i < px.length; i++) {
            int c = px[i];
            px[i] = (((c >> 16) & 255) * 30 + ((c >> 8) & 255) * 59 + (c & 255) * 11) / 100;
        }
        return px;
    }
}
