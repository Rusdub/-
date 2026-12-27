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
import java.io.BufferedOutputStream;
import java.io.BufferedReader;
import java.io.ByteArrayOutputStream;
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
 * «C5 Мост» — лёгкое приложение для старого телефона у принтера.
 * Само ничего не анализирует: отдаёт основному телефону камеру, микрофон, фонарик и голос,
 * а вне дома пересылает запросы основного телефона к принтеру (через интернет, зашифровано).
 * Батарею бережёт: камера включается только пока её смотрят (и гаснет через 15 с), микрофон — по запросу
 * или если включено «слушать принтер».
 * Адреса как у «КВ Мост»: /stream.mjpg /snapshot.jpg /torch?on=1 /speak?text= /status /events /clip.wav — с ?k=КЛЮЧ.
 */
public class MostService extends Service {
    public static final int PORT = 8080;
    static volatile boolean running, camOn;
    static volatile byte[] jpeg; static volatile long jpegAt, wantUntil; static volatile int frameNo;
    static volatile boolean torch;
    static volatile double motion, luma = -1, soundDb = -90, baseDb = -90, baseHigh = -90;
    static volatile String sound = "выкл", lastError = "";
    static volatile int battery = -1; static volatile boolean charging = true; static volatile double batTemp;
    static final java.util.concurrent.atomic.AtomicInteger viewersN = new java.util.concurrent.atomic.AtomicInteger();
    static final List<String[]> events = Collections.synchronizedList(new ArrayList<>());
    static final Object FRAME = new Object();
    static volatile Relay relay;
    static volatile MostService inst;

    private Camera cam; private HandlerThread camThread; private Handler camH;
    private HandlerThread encThread; private Handler encH; private volatile boolean encBusy;
    private ServerSocket ss; private TextToSpeech tts;
    private PowerManager.WakeLock wl; private android.net.wifi.WifiManager.WifiLock wifiLock;
    private volatile AudioRecord rec; private volatile boolean listening;
    private final short[] ring = new short[16000 * 15]; private int ringPos;
    private long lastEvent, quietSince;
    private byte[] prevLuma;

    static SharedPreferences prefs(Context c) { return c.getSharedPreferences("most", MODE_PRIVATE); }

    public static String key(Context c) {
        String k = prefs(c).getString("key", "");
        if (k.isEmpty()) { k = String.valueOf(100000 + new SecureRandom().nextInt(900000)); prefs(c).edit().putString("key", k).apply(); }
        return k;
    }

    public static String secret(Context c) {
        String s = prefs(c).getString("secret", "");
        if (s.isEmpty()) { s = Relay.newSecret(); prefs(c).edit().putString("secret", s).apply(); }
        return s;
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

    public static String address(Context c) { String ip = ip(); return ip.isEmpty() ? "" : "http://" + ip + ":" + PORT + "/?k=" + key(c) + "&s=" + secret(c); }

    @Override public IBinder onBind(Intent i) { return null; }

    @Override public int onStartCommand(Intent intent, int flags, int id) {
        if (intent != null && "stop".equals(intent.getAction())) { stopSelf(); return START_NOT_STICKY; }
        if (intent != null && "listen".equals(intent.getAction())) { setListen(prefs(this).getBoolean("listen", false)); return START_STICKY; }
        if (running) return START_STICKY;
        running = true; inst = this;
        NotificationManager nm = getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel("most", "C5 Мост", NotificationManager.IMPORTANCE_LOW));
        PendingIntent pi = PendingIntent.getActivity(this, 7, new Intent(this, MostActivity.class), PendingIntent.FLAG_IMMUTABLE);
        Notification n = new Notification.Builder(this, "most").setSmallIcon(android.R.drawable.ic_menu_camera)
                .setContentTitle("C5 Мост работает").setContentText("Камера, микрофон и фонарик — для приложения «Печать C5»")
                .setContentIntent(pi).setOngoing(true).build();
        if (android.os.Build.VERSION.SDK_INT >= 29) {
            try { startForeground(77, n, android.content.pm.ServiceInfo.FOREGROUND_SERVICE_TYPE_CAMERA | android.content.pm.ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE); }
            catch (RuntimeException e) {                          // система не дала камеру из фона — связь с принтером всё равно должна работать
                lastError = "камера и микрофон — после того, как откроете «C5 Мост» на экране";
                startForeground(77, n, android.content.pm.ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC);
            }
        } else startForeground(77, n);
        wl = getSystemService(PowerManager.class).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "c5:most"); wl.acquire();
        android.net.wifi.WifiManager wm = (android.net.wifi.WifiManager) getApplicationContext().getSystemService(WIFI_SERVICE);
        if (wm != null) { wifiLock = wm.createWifiLock(android.net.wifi.WifiManager.WIFI_MODE_FULL_HIGH_PERF, "c5:most"); wifiLock.acquire(); }
        camThread = new HandlerThread("most-cam"); camThread.start(); camH = new Handler(camThread.getLooper());
        encThread = new HandlerThread("most-enc"); encThread.start(); encH = new Handler(encThread.getLooper());
        new Thread(this::serve, "most-http").start();
        new Thread(this::housekeeping, "most-misc").start();
        Relay.shrink = MostService::shrink;
        Relay.selfKey = key(this); Relay.selfPort = PORT;
        relay = new Relay(secret(this), true);
        netWatch(true);
        setListen(prefs(this).getBoolean("listen", false));
        return START_STICKY;
    }

    @Override public void onDestroy() {
        running = false; inst = null;
        netWatch(false);
        if (relay != null) { relay.close(); relay = null; }
        try { if (ss != null) ss.close(); } catch (Exception ignored) { }
        setListen(false);
        camH.post(this::camClose);
        camThread.quitSafely(); encThread.quitSafely();
        try { if (tts != null) tts.shutdown(); } catch (Exception ignored) { }
        if (wl != null && wl.isHeld()) wl.release();
        if (wifiLock != null && wifiLock.isHeld()) wifiLock.release();
        setTorch(false);
        synchronized (FRAME) { FRAME.notifyAll(); }
        super.onDestroy();
    }

    private android.net.ConnectivityManager.NetworkCallback netCb;
    /** Роутер перезагрузился или Wi-Fi переподключился — соединения поднять заново сразу. */
    private void netWatch(boolean on) {
        try {
            android.net.ConnectivityManager cm = getSystemService(android.net.ConnectivityManager.class);
            if (!on) { if (netCb != null) cm.unregisterNetworkCallback(netCb); netCb = null; return; }
            netCb = new android.net.ConnectivityManager.NetworkCallback() {
                private android.net.Network was;
                @Override public void onAvailable(android.net.Network n) { if (was != null && !was.equals(n)) { Relay r = relay; if (r != null) new Thread(r::kick, "kick").start(); } was = n; }
            };
            cm.registerDefaultNetworkCallback(netCb);
        } catch (Throwable e) { netCb = null; }
    }

    /** Раз в 5 с: батарея; камера гаснет, если её 15 с никто не смотрит. */
    private void housekeeping() {
        long batAt = 0;
        while (running) {
            long now = System.currentTimeMillis();
            if (now - batAt > 30000) { batAt = now; try { battery(); } catch (Exception ignored) { } }
            if (camOn && viewersN.get() == 0 && now > wantUntil) camH.post(this::camClose);
            else if (camOn && now - openedAt > 6000 && now - jpegAt > 4000) { lastError = "камера встала — перезапускаю"; camH.post(() -> { camClose(); camOpen(); }); }
            try { Thread.sleep(camOn ? 2000 : 5000); } catch (InterruptedException e) { return; }
        }
    }

    // ---------------------------------------------------------------- камера по требованию
    /** Нужен кадр: включить камеру (если спит) и держать ещё 15 с. */
    void want() {
        wantUntil = System.currentTimeMillis() + 15000;
        if (!camOn) camH.post(this::camOpen);
    }

    private void camOpen() {
        if (cam != null) return;
        try {
            if (torch) torchManager(false);
            int want0 = prefs(this).getBoolean("front", false) ? Camera.CameraInfo.CAMERA_FACING_FRONT : Camera.CameraInfo.CAMERA_FACING_BACK, id = 0;
            Camera.CameraInfo ci = new Camera.CameraInfo();
            for (int i = 0; i < Camera.getNumberOfCameras(); i++) { Camera.getCameraInfo(i, ci); if (ci.facing == want0) { id = i; break; } }
            cam = Camera.open(id);
            Camera.Parameters p = cam.getParameters();
            SharedPreferences pr = prefs(this);
            int want = pr.getInt("res", 640), wantH = want * 3 / 4;
            Camera.Size best = null;
            for (Camera.Size s : p.getSupportedPreviewSizes())
                if (best == null || Math.abs(s.width - want) + Math.abs(s.height - wantH) < Math.abs(best.width - want) + Math.abs(best.height - wantH)) best = s;
            if (best != null) p.setPreviewSize(best.width, best.height);
            p.setPreviewFormat(ImageFormat.NV21);
            try { cam.setParameters(p); } catch (Exception ignored) { }
            try {
                Camera.Parameters p2 = cam.getParameters();
                if (p2.getSupportedFocusModes() != null && p2.getSupportedFocusModes().contains(Camera.Parameters.FOCUS_MODE_CONTINUOUS_VIDEO))
                    p2.setFocusMode(Camera.Parameters.FOCUS_MODE_CONTINUOUS_VIDEO);
                if (torch && p2.getSupportedFlashModes() != null && p2.getSupportedFlashModes().contains(Camera.Parameters.FLASH_MODE_TORCH))
                    p2.setFlashMode(Camera.Parameters.FLASH_MODE_TORCH);
                cam.setParameters(p2);
            } catch (Exception ignored) { }
            cam.setPreviewTexture(texture());                  // текстура, которую мы сами опустошаем — иначе кадры встают через пару штук
            final Camera.Size sz = cam.getParameters().getPreviewSize();
            for (int i = 0; i < 3; i++) cam.addCallbackBuffer(new byte[sz.width * sz.height * 3 / 2]);
            final long[] last = {0};
            final int gap = 1000 / Math.max(2, Math.min(15, pr.getInt("fps", 10)));
            final int q = pr.getInt("q", 65), rot = pr.getInt("rot", 0);
            cam.setPreviewCallbackWithBuffer((data, c) -> {
                long now = System.currentTimeMillis();
                if (encBusy || now - last[0] < gap) { c.addCallbackBuffer(data); return; }
                last[0] = now; encBusy = true;
                encH.post(() -> {
                    try {
                        ByteArrayOutputStream bo = new ByteArrayOutputStream(64 * 1024);
                        new YuvImage(data, ImageFormat.NV21, sz.width, sz.height, null).compressToJpeg(new Rect(0, 0, sz.width, sz.height), q, bo);
                        byte[] j = bo.toByteArray();
                        if (rot != 0) j = rotate(j, rot, q);
                        lumaAndMotion(data, sz.width, sz.height);
                        jpeg = j; jpegAt = now; frameNo++;
                        synchronized (FRAME) { FRAME.notifyAll(); }
                    } catch (Exception ignored) { }
                    finally { encBusy = false; try { c.addCallbackBuffer(data); } catch (Exception ignored) { } }
                });
            });
            cam.startPreview();
            applyLive();
            if (torch) try { Camera.Parameters p3 = cam.getParameters(); p3.setFlashMode(Camera.Parameters.FLASH_MODE_TORCH); cam.setParameters(p3); } catch (Exception ignored) { }
            camOn = true; lastError = ""; openedAt = System.currentTimeMillis();
        } catch (Exception e) { lastError = "камера: " + e.getMessage(); camClose(); }
    }

    // ---- пустая GL-текстура для предпросмотра: камера отдаёт кадры, только если их кто-то забирает
    private android.opengl.EGLDisplay eglD; private android.opengl.EGLContext eglC; private android.opengl.EGLSurface eglS;
    private SurfaceTexture tex; private long openedAt;

    private SurfaceTexture texture() {
        if (tex != null) return tex;
        try {
            eglD = android.opengl.EGL14.eglGetDisplay(android.opengl.EGL14.EGL_DEFAULT_DISPLAY);
            int[] v = new int[2];
            android.opengl.EGL14.eglInitialize(eglD, v, 0, v, 1);
            android.opengl.EGLConfig[] cf = new android.opengl.EGLConfig[1]; int[] n = new int[1];
            android.opengl.EGL14.eglChooseConfig(eglD, new int[]{android.opengl.EGL14.EGL_RENDERABLE_TYPE, android.opengl.EGL14.EGL_OPENGL_ES2_BIT,
                    android.opengl.EGL14.EGL_SURFACE_TYPE, android.opengl.EGL14.EGL_PBUFFER_BIT, android.opengl.EGL14.EGL_NONE}, 0, cf, 0, 1, n, 0);
            eglC = android.opengl.EGL14.eglCreateContext(eglD, cf[0], android.opengl.EGL14.EGL_NO_CONTEXT, new int[]{android.opengl.EGL14.EGL_CONTEXT_CLIENT_VERSION, 2, android.opengl.EGL14.EGL_NONE}, 0);
            eglS = android.opengl.EGL14.eglCreatePbufferSurface(eglD, cf[0], new int[]{android.opengl.EGL14.EGL_WIDTH, 1, android.opengl.EGL14.EGL_HEIGHT, 1, android.opengl.EGL14.EGL_NONE}, 0);
            android.opengl.EGL14.eglMakeCurrent(eglD, eglS, eglS, eglC);
            int[] t = new int[1];
            android.opengl.GLES20.glGenTextures(1, t, 0);
            tex = new SurfaceTexture(t[0]);
            tex.setOnFrameAvailableListener(st -> { try { st.updateTexImage(); } catch (Exception ignored) { } }, camH);
        } catch (Throwable e) { tex = new SurfaceTexture(10); }
        return tex;
    }

    static volatile int zoom, zoomMax, exp, expMin, expMax;

    /** Зум и яркость — без перезапуска камеры. */
    private void applyLive() {
        if (cam == null) return;
        try {
            Camera.Parameters p = cam.getParameters();
            SharedPreferences pr = prefs(this);
            if (p.isZoomSupported()) { zoomMax = p.getMaxZoom(); zoom = Math.max(0, Math.min(zoomMax, pr.getInt("zoom", 0))); p.setZoom(zoom); } else zoomMax = 0;
            expMin = p.getMinExposureCompensation(); expMax = p.getMaxExposureCompensation();
            exp = Math.max(expMin, Math.min(expMax, pr.getInt("exp", 0))); p.setExposureCompensation(exp);
            cam.setParameters(p);
        } catch (Exception e) { lastError = "настройка камеры: " + e.getMessage(); }
    }

    /** Навести резкость (один раз), потом снова непрерывная фокусировка. */
    private void focusOnce() {
        if (cam == null) return;
        try { cam.cancelAutoFocus(); cam.autoFocus((ok, c) -> { }); } catch (Exception ignored) { }
    }

    private void camClose() {
        if (cam != null) { try { cam.setPreviewCallbackWithBuffer(null); cam.stopPreview(); cam.release(); } catch (Exception ignored) { } cam = null; }
        camOn = false; jpeg = null; luma = -1; motion = 0; prevLuma = null;
        if (torch) torchManager(true);                          // фонарик горит и без камеры
    }

    private void lumaAndMotion(byte[] d, int w, int h) {
        byte[] cur = new byte[64 * 48]; long sum = 0, diff = 0; int n = 0;
        int sx = Math.max(1, w / 64), sy = Math.max(1, h / 48);
        for (int y = 0; y < 48; y++) for (int x = 0; x < 64; x++) {
            int v = d[Math.min(d.length - 1, y * sy * w + x * sx)] & 255; cur[n] = (byte) v; sum += v;
            if (prevLuma != null && Math.abs(v - (prevLuma[n] & 255)) > 18) diff++;
            n++;
        }
        luma = sum / (double) n;
        if (prevLuma != null) motion = diff / (double) n;
        prevLuma = cur;
    }

    static byte[] shrink(byte[] j) {
        if (j.length < 25000) return j;
        try {
            android.graphics.BitmapFactory.Options o = new android.graphics.BitmapFactory.Options();
            o.inJustDecodeBounds = true; android.graphics.BitmapFactory.decodeByteArray(j, 0, j.length, o);
            o.inJustDecodeBounds = false; o.inSampleSize = o.outWidth > 1200 ? 3 : o.outWidth > 700 ? 2 : 1;
            android.graphics.Bitmap b = android.graphics.BitmapFactory.decodeByteArray(j, 0, j.length, o);
            ByteArrayOutputStream bo = new ByteArrayOutputStream();
            b.compress(android.graphics.Bitmap.CompressFormat.JPEG, 50, bo); b.recycle();
            return bo.toByteArray();
        } catch (Throwable e) { return j; }
    }

    private static byte[] rotate(byte[] j, int deg, int q) {
        android.graphics.Bitmap b = android.graphics.BitmapFactory.decodeByteArray(j, 0, j.length);
        android.graphics.Matrix m = new android.graphics.Matrix(); m.postRotate(deg);
        android.graphics.Bitmap r = android.graphics.Bitmap.createBitmap(b, 0, 0, b.getWidth(), b.getHeight(), m, true);
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        r.compress(android.graphics.Bitmap.CompressFormat.JPEG, q, bo); b.recycle(); r.recycle();
        return bo.toByteArray();
    }

    /** Фонарик: при включённой камере — через неё, без камеры — системным фонариком (камера не нужна). */
    void setTorch(boolean on) {
        torch = on;
        if (camH == null) return;
        camH.post(() -> {
            if (cam != null) {
                try {
                    Camera.Parameters p = cam.getParameters();
                    List<String> fm = p.getSupportedFlashModes();
                    if (fm == null || !fm.contains(Camera.Parameters.FLASH_MODE_TORCH)) { lastError = "у камеры нет фонарика"; return; }
                    p.setFlashMode(on ? Camera.Parameters.FLASH_MODE_TORCH : Camera.Parameters.FLASH_MODE_OFF);
                    cam.setParameters(p);
                    if (!(on ? Camera.Parameters.FLASH_MODE_TORCH : Camera.Parameters.FLASH_MODE_OFF).equals(cam.getParameters().getFlashMode())) throw new Exception("камера не приняла");
                } catch (Exception e) {                                // не вышло через камеру — перезапустить камеру с нужным светом
                    lastError = "";
                    camClose(); if (viewersN.get() > 0 || System.currentTimeMillis() < wantUntil) camOpen();
                }
            } else torchManager(on);
        });
    }

    private void torchManager(boolean on) {
        try {
            android.hardware.camera2.CameraManager cm = getSystemService(android.hardware.camera2.CameraManager.class);
            for (String id : cm.getCameraIdList()) {
                Boolean f = cm.getCameraCharacteristics(id).get(android.hardware.camera2.CameraCharacteristics.FLASH_INFO_AVAILABLE);
                if (f != null && f) { cm.setTorchMode(id, on); return; }
            }
        } catch (Exception e) { lastError = "фонарик: " + e.getMessage(); }
    }

    // ---------------------------------------------------------------- микрофон
    /** «Слушать принтер»: микрофон всё время, тревоги по стуку/скрежету/тишине. Выключено — микрофон только по запросу. */
    void setListen(boolean on) {
        if (on == listening) return;
        listening = on;
        if (on) new Thread(this::audioLoop, "most-audio").start();
        else sound = "выкл";
    }

    @SuppressWarnings("MissingPermission")
    private AudioRecord openMic() {
        int sr = 16000;
        AudioRecord r = new AudioRecord(MediaRecorder.AudioSource.MIC, sr, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT,
                Math.max(AudioRecord.getMinBufferSize(sr, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT), 8192));
        r.startRecording();
        return r;
    }

    private void audioLoop() {
        AudioRecord r;
        try { r = openMic(); rec = r; } catch (Exception e) { lastError = "микрофон: " + e.getMessage(); listening = false; return; }
        short[] buf = new short[2048];
        int grindRun = 0; long start = System.currentTimeMillis();
        baseDb = -90;
        while (listening && running) {
            int n = r.read(buf, 0, buf.length);
            if (n <= 0) continue;
            double s = 0, hs = 0;
            synchronized (ring) {
                for (int i = 0; i < n; i++) {
                    s += buf[i] * (double) buf[i];
                    if (i > 0) { double d = buf[i] - buf[i - 1]; hs += d * d; }
                    ring[ringPos] = buf[i]; ringPos = (ringPos + 1) % ring.length;
                }
            }
            double db = 10 * Math.log10(s / n / (32768.0 * 32768) + 1e-12), hdb = 10 * Math.log10(hs / n / (32768.0 * 32768) + 1e-12);
            soundDb = db;
            long now = System.currentTimeMillis();
            boolean learning = now - start < 20000;
            double a = learning ? 0.1 : 0.003;
            if (baseDb < -89) { baseDb = db; baseHigh = hdb; }
            if (learning || db < baseDb + 6) { baseDb += (db - baseDb) * a; baseHigh += (hdb - baseHigh) * a; }
            if (learning) { sound = "учусь"; continue; }
            String k = null; double lvl = 0;
            if (db > baseDb + 18) { k = "knock"; lvl = db - baseDb; }
            if (hdb > baseHigh + 12) { if (++grindRun >= 12) { k = "grind"; lvl = hdb - baseHigh; } } else grindRun = 0;
            if (baseDb > -60 && db < baseDb - 12) { if (quietSince == 0) quietSince = now; else if (now - quietSince > 120000) { k = "silence"; lvl = baseDb - db; quietSince = now + 3600000; } }
            else quietSince = 0;
            sound = k == null ? "норма" : k.equals("knock") ? "стук" : k.equals("grind") ? "скрежет" : "тишина";
            if (k != null && now - lastEvent > 20000) { lastEvent = now; event(k, lvl); grindRun = 0; }
        }
        try { r.stop(); r.release(); } catch (Exception ignored) { }
        rec = null;
    }

    private void event(String kind, double lvl) {
        events.add(new String[]{String.valueOf(System.currentTimeMillis()), kind, String.format(Locale.ROOT, "%.1f", lvl), ""});
        while (events.size() > 50) events.remove(0);
    }

    /** Звук: если слушаем — последние секунды из памяти; если нет — включить микрофон и записать сейчас. */
    private byte[] clip(int sec) {
        int n = sec * 16000;
        short[] s = new short[n];
        if (listening) {
            synchronized (ring) { int st = (ringPos - n + ring.length) % ring.length; for (int i = 0; i < n; i++) s[i] = ring[(st + i) % ring.length]; }
        } else {
            AudioRecord r = null;
            try {
                r = openMic(); int got = 0;
                while (got < n) { int k = r.read(s, got, Math.min(2048, n - got)); if (k <= 0) break; got += k; }
            } catch (Exception e) { lastError = "микрофон: " + e.getMessage(); }
            finally { if (r != null) try { r.stop(); r.release(); } catch (Exception ignored) { } }
        }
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
            while (running) { Socket s = ss.accept(); new Thread(() -> handle(s), "most-c").start(); }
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
                case "/snapshot.jpg": {
                    boolean cold = !camOn; want();
                    long until = System.currentTimeMillis() + 6000; int f0 = frameNo;
                    while (System.currentTimeMillis() < until && (jpeg == null || (cold && frameNo - f0 < 6))) Thread.sleep(100);   // после включения — дать выставить свет
                    byte[] j = jpeg;
                    if (j == null) send(out, 503, "text/plain", ("no frame " + lastError).getBytes(StandardCharsets.UTF_8)); else send(out, 200, "image/jpeg", j);
                    break;
                }
                case "/stream.mjpg": stream(s, new BufferedOutputStream(out, 64 * 1024)); break;
                case "/torch": { setTorch("1".equals(q.get("on"))); Thread.sleep(300); json(out, "{\"torch\":" + torch + "}"); break; }
                case "/speak": {
                    String t = q.containsKey("text") ? q.get("text") : "Проверка связи";
                    if (tts == null) { tts = new TextToSpeech(getApplicationContext(), st -> { if (st == TextToSpeech.SUCCESS) { tts.setLanguage(new Locale("ru")); tts.speak(t, TextToSpeech.QUEUE_ADD, null, "b"); } }); }
                    else tts.speak(t, TextToSpeech.QUEUE_ADD, null, "b" + System.nanoTime());
                    json(out, "{\"ok\":true}"); break;
                }
                case "/status": json(out, status()); break;
                case "/events": json(out, eventsJson()); break;
                case "/clip.wav": { int sec = 8; try { sec = Math.max(1, Math.min(15, Integer.parseInt(q.get("sec")))); } catch (Exception ignored) { } send(out, 200, "audio/wav", clip(sec)); break; }
                case "/cam": {                                   // управление камерой моста с основного телефона
                    SharedPreferences.Editor e = prefs(this).edit();
                    boolean reopen = false, live = false;
                    for (String f : new String[]{"res", "fps", "q", "rot"}) if (q.containsKey(f)) try { e.putInt(f, Integer.parseInt(q.get(f))); reopen = true; } catch (Exception ignored) { }
                    if (q.containsKey("front")) { e.putBoolean("front", "1".equals(q.get("front"))); reopen = true; }
                    if (q.containsKey("zoom")) try { e.putInt("zoom", Integer.parseInt(q.get("zoom"))); live = true; } catch (Exception ignored) { }
                    if (q.containsKey("dzoom")) try { e.putInt("zoom", Math.max(0, Math.min(Math.max(zoomMax, 0), zoom + Integer.parseInt(q.get("dzoom"))))); live = true; } catch (Exception ignored) { }
                    if (q.containsKey("dexp")) try { e.putInt("exp", Math.max(expMin, Math.min(expMax, exp + Integer.parseInt(q.get("dexp"))))); live = true; } catch (Exception ignored) { }
                    if (q.containsKey("reset")) { e.putInt("zoom", 0).putInt("exp", 0); live = true; }
                    e.apply();
                    final boolean ro = reopen, lv = live, fo = q.containsKey("focus");
                    camH.post(() -> {
                        if (ro && cam != null) { camClose(); camOpen(); }
                        else if (lv) applyLive();
                        if (fo) focusOnce();
                    });
                    Thread.sleep(350);
                    json(out, camJson()); break;
                }
                case "/listen": { boolean on = "1".equals(q.get("on")); prefs(this).edit().putBoolean("listen", on).apply(); setListen(on); json(out, "{\"listen\":" + on + "}"); break; }
                case "/pair": json(out, "{\"s\":\"" + secret(this) + "\"}"); break;
                case "/config": json(out, "{\"ok\":true,\"watch\":true}"); break;     // мост не следит сам — всё делает основной телефон
                default: send(out, 404, "text/plain", "not found".getBytes());
            }
        } catch (Exception ignored) { }
    }

    private String camJson() {
        SharedPreferences p = prefs(this);
        return String.format(Locale.US, "{\"zoom\":%d,\"zoom_max\":%d,\"exp\":%d,\"exp_min\":%d,\"exp_max\":%d,\"front\":%b,\"res\":%d,\"fps\":%d,\"q\":%d,\"rot\":%d,\"cameras\":%d}",
                zoom, zoomMax, exp, expMin, expMax, p.getBoolean("front", false), p.getInt("res", 640), p.getInt("fps", 10), p.getInt("q", 65), p.getInt("rot", 0), Camera.getNumberOfCameras());
    }

    private String status() {
        return String.format(Locale.US, "{\"time\":%d,\"frame\":%d,\"camera\":%b,\"motion\":%.3f,\"luma\":%.1f,\"torch\":%b,"
                        + "\"sound_db\":%.1f,\"normal_db\":%.1f,\"sound\":\"%s\",\"listen\":%b,\"battery\":%d,\"charging\":%b,\"battery_temp\":%.1f,\"events\":%d,"
                        + "\"error\":\"%s\",\"relay\":\"%s\",\"watch\":true,\"cam\":%s,\"app\":\"c5most\"}",
                System.currentTimeMillis(), frameNo, camOn, motion, luma, torch, soundDb, baseDb, sound, listening, battery, charging, batTemp, events.size(),
                lastError.replace("\"", "'"), relay == null ? "" : relay.state.replace("\"", "'"), camJson());
    }

    void battery() {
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
                b.append(i > 0 ? "," : "").append("{\"time\":").append(e[0]).append(",\"kind\":\"").append(e[1]).append("\",\"level\":").append(e[2]).append(",\"clip\":\"\"}"); }
        }
        return b.append("]").toString();
    }

    private String page() {
        String k = key(this);
        return "<!doctype html><meta name=viewport content='width=device-width'><title>C5 Мост</title><body style='background:#111;color:#eee;font-family:sans-serif;margin:12px'>"
                + "<h3>C5 Мост</h3><img src='/stream.mjpg?k=" + k + "' style='width:100%;border-radius:12px'>"
                + "<p><button onclick=\"fetch('/torch?on=1&k=" + k + "')\">🔦 вкл</button> <button onclick=\"fetch('/torch?on=0&k=" + k + "')\">выкл</button></p>"
                + "<pre id=s></pre><script>setInterval(()=>fetch('/status?k=" + k + "').then(r=>r.json()).then(j=>s.textContent=JSON.stringify(j,null,1)),3000)</script>";
    }

    private void stream(Socket sock, OutputStream out) throws Exception {
        sock.setTcpNoDelay(true); sock.setSoTimeout(0);
        out.write(("HTTP/1.1 200 OK\r\nContent-Type: multipart/x-mixed-replace; boundary=kbframe\r\nCache-Control: no-cache\r\nAccess-Control-Allow-Origin: *\r\nConnection: close\r\n\r\n").getBytes());
        out.flush();
        viewersN.incrementAndGet();
        try {
            want();
            int last = -1;
            while (running) {
                byte[] j = jpeg; int n = frameNo;
                if (j != null && n != last) {
                    last = n;
                    out.write(("--kbframe\r\nContent-Type: image/jpeg\r\nContent-Length: " + j.length + "\r\n\r\n").getBytes());
                    out.write(j); out.write("\r\n".getBytes()); out.flush();
                }
                wantUntil = System.currentTimeMillis() + 15000;
                if (!camOn) want();
                synchronized (FRAME) { if (frameNo == last && running) FRAME.wait(1000); }
            }
        } finally { viewersN.decrementAndGet(); }
    }

    private static void json(OutputStream out, String s) throws Exception { send(out, 200, "application/json; charset=utf-8", s.getBytes(StandardCharsets.UTF_8)); }

    private static void send(OutputStream out, int code, String type, byte[] body) throws Exception {
        out.write(("HTTP/1.1 " + code + " OK\r\nContent-Type: " + type + "\r\nContent-Length: " + body.length + "\r\nAccess-Control-Allow-Origin: *\r\nConnection: close\r\n\r\n").getBytes());
        out.write(body); out.flush();
    }
}
