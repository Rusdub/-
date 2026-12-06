package app.c5print;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.graphics.ImageFormat;
import android.graphics.Rect;
import android.graphics.SurfaceTexture;
import android.graphics.YuvImage;
import android.hardware.Camera;
import android.media.AudioFormat;
import android.media.AudioRecord;
import android.media.MediaRecorder;
import android.os.BatteryManager;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.IBinder;
import android.os.PowerManager;
import android.speech.tts.TextToSpeech;
import java.io.BufferedReader;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.NetworkInterface;
import java.net.ServerSocket;
import java.net.Socket;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * Режим «Телефон-мост»: этот телефон стоит у принтера и отдаёт по Wi-Fi камеру, фонарик, микрофон и голос.
 * Адреса те же, что у «КВ Мост»: /stream.mjpg /snapshot.jpg /torch?on=1 /speak?text= /status /events /clip.wav — все с ?k=КЛЮЧ.
 */
public class PhoneBridgeService extends Service {
    public static final int PORT = 8080;
    static volatile boolean running;
    static volatile byte[] jpeg; static volatile long jpegAt; static volatile int frameNo;
    static volatile boolean torch;
    static volatile double motion, luma = -1, soundDb = -90, baseDb = -90, highDb = -90, baseHigh = -90;
    static volatile String sound = "учусь";
    static volatile int battery = -1; static volatile boolean charging = true; static volatile double batTemp;
    static final List<String[]> events = Collections.synchronizedList(new ArrayList<>());   // {time, kind, level, clip}
    static String lastError = "";
    static final Object FRAME = new Object();
    static volatile long printingUntil;                 // печать идёт (сообщает основной телефон или слежение на этом)
    static volatile String eyeState = "жду печать";
    static volatile double eyeScore;
    static volatile int[] eyeGray;
    private final LocalEye eye = new LocalEye();
    private HandlerThread encThread; private Handler encH; private volatile boolean encBusy;

    private Camera cam; private SurfaceTexture tex; private HandlerThread camThread; private Handler camH;
    private ServerSocket ss; private AudioRecord rec; private TextToSpeech tts;
    private PowerManager.WakeLock wl; private android.net.wifi.WifiManager.WifiLock wifiLock;
    private final short[] ring = new short[16000 * 15]; private int ringPos;
    private long startAt, lastEvent, quietSince;
    private byte[] prevLuma;

    public static String key(Context c) {
        SharedPreferences p = c.getSharedPreferences("printer", MODE_PRIVATE);
        String k = p.getString("bridgeServeKey", "");
        if (k.isEmpty()) { k = String.valueOf(100000 + new SecureRandom().nextInt(900000)); p.edit().putString("bridgeServeKey", k).apply(); }
        return k;
    }

    public static String ip() {
        try {
            for (NetworkInterface ni : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                if (!ni.isUp() || ni.isLoopback()) continue;
                for (InetAddress a : Collections.list(ni.getInetAddresses()))
                    if (a instanceof Inet4Address && a.isSiteLocalAddress()) return a.getHostAddress();
            }
        } catch (Exception ignored) { }
        return "";
    }

    public static String address(Context c) { String ip = ip(); return ip.isEmpty() ? "" : "http://" + ip + ":" + PORT + "/?k=" + key(c); }

    @Override public IBinder onBind(Intent i) { return null; }

    @Override public int onStartCommand(Intent intent, int flags, int id) {
        if (intent != null && "stop".equals(intent.getAction())) { stopSelf(); return START_NOT_STICKY; }
        if (running) return START_STICKY;
        running = true; startAt = System.currentTimeMillis();
        PhoneBridgeActivity.attach(this);
        NotificationManager nm = getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel("bridge", "Телефон-мост", NotificationManager.IMPORTANCE_LOW));
        PendingIntent pi = PendingIntent.getActivity(this, 7, new Intent(this, PhoneBridgeActivity.class), PendingIntent.FLAG_IMMUTABLE);
        Notification n = new Notification.Builder(this, "bridge").setSmallIcon(android.R.drawable.ic_menu_camera)
                .setContentTitle("Телефон-мост работает").setContentText("Камера, фонарик, звук — для приложения на другом телефоне")
                .setContentIntent(pi).setOngoing(true).build();
        if (android.os.Build.VERSION.SDK_INT >= 29) startForeground(77, n, android.content.pm.ServiceInfo.FOREGROUND_SERVICE_TYPE_CAMERA | android.content.pm.ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE);
        else startForeground(77, n);
        PowerManager pm = getSystemService(PowerManager.class);
        wl = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "c5:bridge"); wl.acquire();
        android.net.wifi.WifiManager wm = (android.net.wifi.WifiManager) getApplicationContext().getSystemService(WIFI_SERVICE);
        if (wm != null) { wifiLock = wm.createWifiLock(android.net.wifi.WifiManager.WIFI_MODE_FULL_HIGH_PERF, "c5:bridge"); wifiLock.acquire(); }
        tts = new TextToSpeech(this, s -> { if (s == TextToSpeech.SUCCESS) tts.setLanguage(new Locale("ru")); });
        startCamera();
        new Thread(this::audioLoop, "bridge-audio").start();
        new Thread(this::serve, "bridge-http").start();
        new Thread(this::misc, "bridge-eye").start();
        startWatch();
        return START_STICKY;
    }

    @Override public void onDestroy() {
        running = false;
        PhoneBridgeActivity.attach(null);
        try { if (ss != null) ss.close(); } catch (Exception ignored) { }
        if (camH != null) camH.post(() -> { try { cam.setPreviewCallbackWithBuffer(null); cam.stopPreview(); cam.release(); } catch (Exception ignored) { } cam = null; camThread.quitSafely(); });
        if (encThread != null) encThread.quitSafely();
        synchronized (FRAME) { FRAME.notifyAll(); }
        try { if (tts != null) tts.shutdown(); } catch (Exception ignored) { }
        if (wl != null && wl.isHeld()) wl.release();
        if (wifiLock != null && wifiLock.isHeld()) wifiLock.release();
        torch = false;
        super.onDestroy();
    }

    // ---------------------------------------------------------------- камера и фонарик
    /** Камера: ~640×480, до 12 кадров/с; сжатие в JPEG — в своём потоке, лишние кадры пропускаются (без очереди и подвисаний). */
    private void startCamera() {
        camThread = new HandlerThread("bridge-cam"); camThread.start(); camH = new Handler(camThread.getLooper());
        encThread = new HandlerThread("bridge-enc"); encThread.start(); encH = new Handler(encThread.getLooper());
        final SharedPreferences pr = getSharedPreferences("printer", MODE_PRIVATE);
        camH.post(() -> {
            try {
                cam = Camera.open();
                Camera.Parameters p = cam.getParameters();
                int want = pr.getInt("bridgeRes", 640), wantH = want * 3 / 4;
                Camera.Size best = null;
                for (Camera.Size s : p.getSupportedPreviewSizes())
                    if (best == null || Math.abs(s.width - want) + Math.abs(s.height - wantH) < Math.abs(best.width - want) + Math.abs(best.height - wantH)) best = s;
                if (best != null) p.setPreviewSize(best.width, best.height);
                p.setPreviewFormat(ImageFormat.NV21);
                int[] fr = null;
                for (int[] r : p.getSupportedPreviewFpsRange()) if (r[1] >= 15000 && (fr == null || r[0] > fr[0])) fr = r;
                if (fr != null) p.setPreviewFpsRange(fr[0], fr[1]);
                if (p.getSupportedFocusModes() != null && p.getSupportedFocusModes().contains(Camera.Parameters.FOCUS_MODE_CONTINUOUS_VIDEO))
                    p.setFocusMode(Camera.Parameters.FOCUS_MODE_CONTINUOUS_VIDEO);
                cam.setParameters(p);
                tex = new SurfaceTexture(10);
                cam.setPreviewTexture(tex);
                final Camera.Size sz = cam.getParameters().getPreviewSize();
                final int bytes = sz.width * sz.height * 3 / 2;
                for (int i = 0; i < 3; i++) cam.addCallbackBuffer(new byte[bytes]);
                final long[] last = {0};
                final int gap = 1000 / Math.max(2, Math.min(15, pr.getInt("bridgeFps", 12)));
                final int q = pr.getInt("bridgeQ", 70);
                final int rot = pr.getInt("bridgeRot", 0);
                cam.setPreviewCallbackWithBuffer((data, c) -> {
                    long now = System.currentTimeMillis();
                    if (encBusy || now - last[0] < gap) { c.addCallbackBuffer(data); return; }
                    last[0] = now; encBusy = true;
                    encH.post(() -> {
                        try {
                            YuvImage y = new YuvImage(data, ImageFormat.NV21, sz.width, sz.height, null);
                            ByteArrayOutputStream bo = new ByteArrayOutputStream(64 * 1024);
                            y.compressToJpeg(new Rect(0, 0, sz.width, sz.height), q, bo);
                            byte[] j = bo.toByteArray();
                            if (rot != 0) j = rotate(j, rot, q);
                            lumaAndMotion(data, sz.width, sz.height);
                            if (frameNo % 4 == 0) eyeGray = LocalEye.gray(data, sz.width, sz.height);
                            jpeg = j; jpegAt = now; frameNo++;
                            synchronized (FRAME) { FRAME.notifyAll(); }
                        } catch (Exception ignored) { }
                        finally { encBusy = false; try { c.addCallbackBuffer(data); } catch (Exception ignored) { } }
                    });
                });
                cam.startPreview();
            } catch (Exception e) { lastError = "камера: " + e.getMessage(); }
        });
    }

    private static byte[] rotate(byte[] j, int deg, int q) {
        android.graphics.Bitmap b = android.graphics.BitmapFactory.decodeByteArray(j, 0, j.length);
        android.graphics.Matrix m = new android.graphics.Matrix(); m.postRotate(deg);
        android.graphics.Bitmap r = android.graphics.Bitmap.createBitmap(b, 0, 0, b.getWidth(), b.getHeight(), m, true);
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        r.compress(android.graphics.Bitmap.CompressFormat.JPEG, q, bo);
        b.recycle(); r.recycle();
        return bo.toByteArray();
    }

    /** Раз в 3 с: свой анализ кадра (без интернета), раз в 10 с — батарея. */
    private void misc() {
        long batAt = 0;
        while (running) {
            long now = System.currentTimeMillis();
            if (now - batAt > 10000) { batAt = now; try { battery(); } catch (Exception ignored) { } }
            int[] g = eyeGray;
            if (g != null) {
                boolean printing = now < printingUntil || WatchService.printingNow;
                String ev = eye.feed(g, printing, now);
                eyeState = eye.state; eyeScore = eye.score;
                if (ev != null) event(ev, eye.score * 100);
            }
            try { Thread.sleep(3000); } catch (InterruptedException e) { return; }
        }
    }

    /** Принтер задан — этот телефон сам следит за печатью (уведомления, Telegram, ИИ если есть ключ). */
    private void startWatch() {
        SharedPreferences p = getSharedPreferences("printer", MODE_PRIVATE);
        if (!p.getString("ip", "").isEmpty() && !p.getString("sn", "").isEmpty() && !WatchService.running)
            try { WatchService.start(this); } catch (Throwable ignored) { }
    }

    private void lumaAndMotion(byte[] d, int w, int h) {
        int sx = Math.max(1, w / 64), sy = Math.max(1, h / 48);
        byte[] cur = new byte[64 * 48]; long sum = 0; long diff = 0; int n = 0;
        for (int y = 0; y < 48; y++) for (int x = 0; x < 64; x++) {
            int v = d[Math.min(d.length - 1, y * sy * w + x * sx)] & 255; cur[n] = (byte) v; sum += v;
            if (prevLuma != null) diff += Math.abs(v - (prevLuma[n] & 255)) > 18 ? 1 : 0;
            n++;
        }
        luma = sum / (double) n;
        if (prevLuma != null) motion = diff / (double) n;
        prevLuma = cur;
    }

    void setTorch(boolean on) {
        if (camH == null) return;
        camH.post(() -> {
            try {
                Camera.Parameters p = cam.getParameters();
                List<String> fm = p.getSupportedFlashModes();
                if (fm == null || !fm.contains(Camera.Parameters.FLASH_MODE_TORCH)) { lastError = "у камеры нет фонарика"; return; }
                p.setFlashMode(on ? Camera.Parameters.FLASH_MODE_TORCH : Camera.Parameters.FLASH_MODE_OFF);
                cam.setParameters(p); torch = on;
            } catch (Exception e) { lastError = "фонарик: " + e.getMessage(); }
        });
    }

    // ---------------------------------------------------------------- звук: учим норму принтера, отмечаем выбросы
    @SuppressWarnings("MissingPermission")
    private void audioLoop() {
        int sr = 16000, nb = 2048;
        try {
            rec = new AudioRecord(MediaRecorder.AudioSource.MIC, sr, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT,
                    Math.max(AudioRecord.getMinBufferSize(sr, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT), nb * 4));
            rec.startRecording();
        } catch (Exception e) { lastError = "микрофон: " + e.getMessage(); return; }
        short[] buf = new short[nb];
        int grindRun = 0;
        while (running) {
            int n = rec.read(buf, 0, nb);
            if (n <= 0) continue;
            double s = 0, hs = 0;
            for (int i = 0; i < n; i++) {
                s += buf[i] * (double) buf[i];
                if (i > 0) { double d = buf[i] - buf[i - 1]; hs += d * d; }              // разность ~ высокие частоты (скрежет, писк)
                ring[ringPos] = buf[i]; ringPos = (ringPos + 1) % ring.length;
            }
            double db = 10 * Math.log10(s / n / (32768.0 * 32768) + 1e-12), hdb = 10 * Math.log10(hs / n / (32768.0 * 32768) + 1e-12);
            soundDb = db; highDb = hdb;
            long now = System.currentTimeMillis();
            boolean learning = now - startAt < 20000;
            double a = learning ? 0.1 : 0.003;
            if (baseDb < -89) { baseDb = db; baseHigh = hdb; }
            if (learning || db < baseDb + 6) { baseDb += (db - baseDb) * a; baseHigh += (hdb - baseHigh) * a; }
            if (learning) { sound = "учусь"; continue; }
            String k = null; double lvl = 0;
            if (db > baseDb + 18) { k = "knock"; lvl = db - baseDb; }
            if (hdb > baseHigh + 12) { if (++grindRun >= 12) { k = "grind"; lvl = hdb - baseHigh; } } else grindRun = 0;   // ~1,5 с подряд
            if (baseDb > -60 && db < baseDb - 12) { if (quietSince == 0) quietSince = now; else if (now - quietSince > 120000) { k = "silence"; lvl = baseDb - db; quietSince = now + 3600000; } }
            else quietSince = 0;
            sound = k == null ? "норма" : PhoneBridge.kindRu(k);
            if (k != null && now - lastEvent > 20000) { lastEvent = now; event(k, lvl); grindRun = 0; }
        }
        try { rec.stop(); rec.release(); } catch (Exception ignored) { }
    }

    private void event(String kind, double lvl) {
        String clip = "";
        try {
            File d = new File(getFilesDir(), "bridge/clips"); d.mkdirs();
            File f = new File(d, kind + "_" + System.currentTimeMillis() + ".wav");
            try (FileOutputStream o = new FileOutputStream(f)) { o.write(wav(8)); }
            clip = "clips/" + f.getName();
            File[] all = d.listFiles();
            if (all != null && all.length > 40) { java.util.Arrays.sort(all, (x, y) -> Long.compare(x.lastModified(), y.lastModified())); for (int i = 0; i < all.length - 40; i++) all[i].delete(); }
        } catch (Exception ignored) { }
        events.add(new String[]{String.valueOf(System.currentTimeMillis()), kind, String.format(Locale.ROOT, "%.1f", lvl), clip});
        while (events.size() > 50) events.remove(0);
    }

    private byte[] wav(int sec) {
        int n = Math.min(ring.length, sec * 16000);
        short[] s = new short[n];
        synchronized (ring) { int st = (ringPos - n + ring.length) % ring.length; for (int i = 0; i < n; i++) s[i] = ring[(st + i) % ring.length]; }
        byte[] b = new byte[44 + n * 2];
        put(b, 0, "RIFF"); le(b, 4, 36 + n * 2, 4); put(b, 8, "WAVEfmt "); le(b, 16, 16, 4); le(b, 20, 1, 2); le(b, 22, 1, 2);
        le(b, 24, 16000, 4); le(b, 28, 32000, 4); le(b, 32, 2, 2); le(b, 34, 16, 2); put(b, 36, "data"); le(b, 40, n * 2, 4);
        for (int i = 0; i < n; i++) le(b, 44 + i * 2, s[i], 2);
        return b;
    }
    private static void put(byte[] b, int o, String s) { for (int i = 0; i < s.length(); i++) b[o + i] = (byte) s.charAt(i); }
    private static void le(byte[] b, int o, int v, int n) { for (int i = 0; i < n; i++) b[o + i] = (byte) (v >> (8 * i)); }

    // ---------------------------------------------------------------- HTTP
    private void serve() {
        try {
            ss = new ServerSocket(PORT);
            while (running) { Socket s = ss.accept(); new Thread(() -> handle(s), "bridge-c").start(); }
        } catch (Exception e) { if (running) lastError = "порт " + PORT + ": " + e.getMessage(); }
    }

    private void handle(Socket sock) {
        try (Socket s = sock) {
            s.setSoTimeout(15000);
            BufferedReader in = new BufferedReader(new InputStreamReader(s.getInputStream(), StandardCharsets.UTF_8));
            String line = in.readLine(); if (line == null) return;
            while (true) { String h = in.readLine(); if (h == null || h.isEmpty()) break; }
            String full = line.split(" ").length > 1 ? line.split(" ")[1] : "/", path = full;
            Map<String, String> q = new HashMap<>();
            int qi = full.indexOf('?');
            if (qi >= 0) { path = full.substring(0, qi); for (String kv : full.substring(qi + 1).split("&")) { int e = kv.indexOf('='); if (e > 0) q.put(kv.substring(0, e), URLDecoder.decode(kv.substring(e + 1), "UTF-8")); } }
            OutputStream out = s.getOutputStream();
            if (!key(this).equals(q.get("k"))) { send(out, 403, "text/plain; charset=utf-8", "Нужен ключ ?k=… (он на экране моста)".getBytes(StandardCharsets.UTF_8)); return; }
            switch (path) {
                case "/": send(out, 200, "text/html; charset=utf-8", page().getBytes(StandardCharsets.UTF_8)); break;
                case "/snapshot.jpg": { byte[] j = jpeg; if (j == null) send(out, 503, "text/plain", "no frame".getBytes()); else send(out, 200, "image/jpeg", j); break; }
                case "/stream.mjpg": stream(s, new java.io.BufferedOutputStream(out, 64 * 1024)); break;
                case "/torch": { boolean on = "1".equals(q.get("on")); setTorch(on); try { Thread.sleep(400); } catch (InterruptedException ignored) { } json(out, "{\"torch\":" + torch + "}"); break; }
                case "/speak": { String t = q.containsKey("text") ? q.get("text") : "Проверка связи"; if (tts != null) tts.speak(t, TextToSpeech.QUEUE_ADD, null, "b" + System.nanoTime()); json(out, "{\"ok\":true}"); break; }
                case "/status": if ("1".equals(q.get("p"))) printingUntil = System.currentTimeMillis() + 60000; json(out, status()); break;
                case "/config": {                                   // основной телефон передаёт принтер — мост подключается к нему сам
                    SharedPreferences.Editor e = getSharedPreferences("printer", MODE_PRIVATE).edit();
                    boolean ch = false;
                    for (String f : new String[]{"ip", "sn", "code"}) if (q.containsKey(f) && !q.get(f).isEmpty()) { e.putString(f, q.get(f)); ch = true; }
                    e.apply();
                    if (ch) new Handler(getMainLooper()).post(this::startWatch);
                    json(out, "{\"ok\":true,\"watch\":" + WatchService.running + "}"); break;
                }
                case "/events": json(out, eventsJson()); break;
                case "/clip.wav": { int sec = 10; try { sec = Math.max(1, Math.min(15, Integer.parseInt(q.get("sec")))); } catch (Exception ignored) { } send(out, 200, "audio/wav", wav(sec)); break; }
                case "/file": {
                    String nm = q.getOrDefault("name", "");
                    File f = new File(new File(getFilesDir(), "bridge"), nm);
                    if (nm.contains("..") || !f.isFile()) { send(out, 404, "text/plain", "no".getBytes()); break; }
                    byte[] b = new byte[(int) f.length()]; try (FileInputStream fi = new FileInputStream(f)) { int o = 0, r; while (o < b.length && (r = fi.read(b, o, b.length - o)) > 0) o += r; }
                    send(out, 200, "audio/wav", b); break;
                }
                default: send(out, 404, "text/plain", "not found".getBytes());
            }
        } catch (Exception ignored) { }
    }

    private String status() {
        battery();
        return String.format(Locale.US, "{\"time\":%d,\"uptime_s\":%d,\"frame\":%d,\"frame_age_ms\":%d,\"motion\":%.3f,\"luma\":%.1f,\"torch\":%b,"
                        + "\"sound_db\":%.1f,\"normal_db\":%.1f,\"anomaly_db\":%.1f,\"sound\":\"%s\",\"battery\":%d,\"charging\":%b,\"battery_temp\":%.1f,\"events\":%d,\"error\":\"%s\",\"eye\":\"%s\",\"eye_score\":%.2f,\"watch\":%b,\"app\":\"c5\"}",
                System.currentTimeMillis(), (System.currentTimeMillis() - startAt) / 1000, frameNo, System.currentTimeMillis() - jpegAt, motion, luma, torch,
                soundDb, baseDb, soundDb - baseDb, sound, battery, charging, batTemp, events.size(), lastError.replace("\"", "'"), eyeState, eyeScore, WatchService.running);
    }

    private void battery() {
        Intent b = registerReceiver(null, new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
        if (b == null) return;
        battery = b.getIntExtra(BatteryManager.EXTRA_LEVEL, -1) * 100 / Math.max(1, b.getIntExtra(BatteryManager.EXTRA_SCALE, 100));
        charging = b.getIntExtra(BatteryManager.EXTRA_PLUGGED, 0) != 0;
        batTemp = b.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, 0) / 10.0;
        if (batTemp > 45 && System.currentTimeMillis() - lastEvent > 600000) { lastEvent = System.currentTimeMillis(); event("overheat", batTemp); }
    }

    private static String eventsJson() {
        StringBuilder b = new StringBuilder("[");
        synchronized (events) {
            for (int i = 0; i < events.size(); i++) { String[] e = events.get(i);
                b.append(i > 0 ? "," : "").append("{\"time\":").append(e[0]).append(",\"kind\":\"").append(e[1]).append("\",\"level\":").append(e[2]).append(",\"clip\":\"").append(e[3]).append("\"}"); }
        }
        return b.append("]").toString();
    }

    private String page() {
        String k = key(this);
        return "<!doctype html><meta name=viewport content='width=device-width'><title>Телефон-мост</title><body style='background:#111;color:#eee;font-family:sans-serif;margin:12px'>"
                + "<h3>Телефон-мост · Печать C5</h3><img src='/stream.mjpg?k=" + k + "' style='width:100%;border-radius:12px'>"
                + "<p><button onclick=\"fetch('/torch?on=1&k=" + k + "')\">🔦 Фонарик вкл</button> <button onclick=\"fetch('/torch?on=0&k=" + k + "')\">выкл</button> "
                + "<button onclick=\"fetch('/speak?k=" + k + "&text='+encodeURIComponent(prompt('Что сказать?')||''))\">🗣 Сказать</button></p>"
                + "<pre id=s></pre><script>setInterval(()=>fetch('/status?k=" + k + "').then(r=>r.json()).then(j=>s.textContent=JSON.stringify(j,null,1)),2000)</script>";
    }

    private static void stream(Socket sock, OutputStream out) throws Exception {
        sock.setTcpNoDelay(true); sock.setSoTimeout(0);
        out.write(("HTTP/1.1 200 OK\r\nContent-Type: multipart/x-mixed-replace; boundary=kbframe\r\nCache-Control: no-cache\r\nAccess-Control-Allow-Origin: *\r\nConnection: close\r\n\r\n").getBytes());
        int last = -1;
        while (running) {
            byte[] j = jpeg; int n = frameNo;
            if (j != null && n != last) {
                last = n;
                out.write(("--kbframe\r\nContent-Type: image/jpeg\r\nContent-Length: " + j.length + "\r\n\r\n").getBytes());
                out.write(j); out.write("\r\n".getBytes()); out.flush();
            }
            synchronized (FRAME) { if (frameNo == last && running) FRAME.wait(1000); }   // ждём следующий кадр, без пауз сверх нужного
        }
    }

    private static void json(OutputStream out, String s) throws Exception { send(out, 200, "application/json; charset=utf-8", s.getBytes(StandardCharsets.UTF_8)); }

    private static void send(OutputStream out, int code, String type, byte[] body) throws Exception {
        out.write(("HTTP/1.1 " + code + " OK\r\nContent-Type: " + type + "\r\nContent-Length: " + body.length + "\r\nAccess-Control-Allow-Origin: *\r\nConnection: close\r\n\r\n").getBytes());
        out.write(body); out.flush();
    }
}
