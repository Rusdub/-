package app.c5print;

import java.io.BufferedInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;

/**
 * Камера принтера — поток MJPEG, который принтер отдаёт только одному зрителю.
 * Поэтому соединение одно на всё приложение: экран смотрит поток, а слежение и таймлапс
 * берут из него последний кадр (или, если экран не смотрит, коротко подключаются сами).
 * Без зависимостей от Android.
 */
public final class CameraHub {
    public interface Listener { void onFrame(byte[] jpeg); void onError(Throwable e); }

    private static Thread thread;
    private static volatile Listener listener;
    private static volatile byte[] latest;
    private static volatile long latestAt;
    private static final Object LOCK = new Object();

    private CameraHub() { }

    private static volatile Sink tap;          // гиперлапс: берёт кадры из того же подключения, что и экран
    private static String url;

    public static boolean streaming() { synchronized (LOCK) { return thread != null; } }

    /** Начать показ потока. */
    public static void watch(final String u, Listener l) {
        synchronized (LOCK) { listener = l; if (thread != null && !u.equals(url)) stopLocked(); url = u; ensure(); }
    }

    /** Гиперлапс подключается к тому же потоку — у камеры принтера одно подключение, второе её роняет. */
    public static boolean tap(String u, Sink s) {
        synchronized (LOCK) {
            if (thread != null && !u.equals(url)) return false;          // экран смотрит другую камеру — гиперлапс подключится сам
            tap = s; url = u; ensure(); return true;
        }
    }
    public static void untap() { synchronized (LOCK) { tap = null; if (listener == null) stopLocked(); } }

    private static void ensure() {
        if (thread != null) return;
        final String u = url;
        final Thread t = new Thread(() -> {
            while (true) {
                try {
                    read(u, 15000, jpeg -> {
                        latest = jpeg; latestAt = System.currentTimeMillis();
                        Listener x = listener;
                        if (x != null) x.onFrame(jpeg);
                        Sink k = tap;
                        if (k != null && !k.frame(jpeg)) tap = null;
                        synchronized (LOCK) { return thread == Thread.currentThread() && (listener != null || tap != null); }
                    });
                } catch (Throwable e) {
                    Listener x = listener;
                    if (x != null && isMine()) x.onError(e);
                }
                synchronized (LOCK) {
                    if (thread != Thread.currentThread()) return;
                    if (tap == null) { thread = null; return; }        // экран сам перезапустит; гиперлапс — переподключаемся сами
                }
                try { Thread.sleep(2000); } catch (InterruptedException ie) { synchronized (LOCK) { if (thread == Thread.currentThread()) thread = null; } return; }
            }
        }, "camera");
        thread = t;
        t.start();
    }

    private static boolean isMine() { synchronized (LOCK) { return thread == Thread.currentThread(); } }

    private static void stopLocked() { Thread t = thread; thread = null; if (t != null) { t.interrupt(); hangUp(); } }

    public static void unwatch() {
        synchronized (LOCK) {
            listener = null;
            if (tap == null) stopLocked();
        }
    }

    /** Один свежий кадр: из идущего показа либо отдельным коротким подключением. null — камера недоступна. */
    public static byte[] grab(String url, int timeoutMs) {
        boolean same; synchronized (LOCK) { same = thread != null && url.equals(CameraHub.url); }
        if (same) {
            long until = System.currentTimeMillis() + timeoutMs;
            while (System.currentTimeMillis() < until) {
                if (latest != null && System.currentTimeMillis() - latestAt < 3000) return latest;
                try { Thread.sleep(200); } catch (InterruptedException e) { return null; }
            }
            return null;
        }
        long now = System.currentTimeMillis();
        if (!Relay.via(url) && printerCam(url) && (now - failAt < failPause || now - lastGrab < 20000)) return null;
        lastGrab = now;
        final byte[][] out = {null};
        final int[] n = {0};
        try {
            read(url, timeoutMs, jpeg -> { out[0] = jpeg; return ++n[0] < 2; });   // второй кадр — точно свежий
        } catch (Throwable ignored) { }
        return out[0];
    }

    public interface Sink { boolean frame(byte[] jpeg); }   // false — хватит

    static void read(String url, int readTimeoutMs, Sink sink) throws IOException {
        if (Relay.via(url)) { Relay.link.stream(url, sink); return; }
        try { direct(url, readTimeoutMs, sink); }
        catch (IOException e) {
            // ушли из дома: Wi-Fi пропал посреди потока (обрыв, а не «нет подключения») — продолжаем через мост
            if ((Relay.away || (Relay.connectFail(e) && !printerCam(url))) && Relay.fallback(url)) { Relay.link.stream(url, sink); return; }
            throw e;
        }
    }

    /** Камера принтера держит одного зрителя: прямое подключение у приложения всегда одно (показ, таймлапс, нейросеть — по очереди). */
    private static final java.util.concurrent.Semaphore CONN = new java.util.concurrent.Semaphore(1, true);
    private static volatile HttpURLConnection open;
    private static volatile long failAt, failPause, lastGrab;

    private static void direct(String url, int readTimeoutMs, Sink sink) throws IOException {
        if (!printerCam(url)) { plain(url, readTimeoutMs, sink); return; }
        boolean got;
        try { got = CONN.tryAcquire(readTimeoutMs, java.util.concurrent.TimeUnit.MILLISECONDS); }
        catch (InterruptedException e) { throw new IOException("остановлено"); }
        if (!got) throw new IOException("камера занята другим подключением приложения");
        HttpURLConnection c = null;
        try {
            c = FfClient.open(url);
            c.setConnectTimeout(6000);
            c.setReadTimeout(readTimeoutMs);
            c.setRequestProperty("Connection", "close");
            c.setUseCaches(false);
            open = c;
            parse(new BufferedInputStream(c.getInputStream(), 1 << 16), sink);
            failPause = 0;
        } catch (IOException e) {
            failAt = System.currentTimeMillis(); failPause = Math.min(120000, Math.max(15000, failPause * 2));
            throw e;
        } finally {
            if (open == c) open = null;
            if (c != null) try { c.disconnect(); } catch (Throwable ignored) { }
            CONN.release();
        }
    }
    /** Камера принтера (а не телефон-мост со своими адресами). */
    static volatile String second = "";                       // вторая камера: не делит с камерой принтера единственное соединение
    static boolean printerCam(String url) { return !url.equals(second) && !url.contains("/snapshot") && !url.contains("stream.mjpg") && !url.contains("k="); }
    private static void plain(String url, int readTimeoutMs, Sink sink) throws IOException {
        HttpURLConnection c = FfClient.open(url);
        try { c.setConnectTimeout(6000); c.setReadTimeout(readTimeoutMs); parse(new BufferedInputStream(c.getInputStream(), 1 << 16), sink); }
        finally { c.disconnect(); }
    }
    private static void hangUp() { HttpURLConnection c = open; if (c != null) new Thread(() -> { try { c.disconnect(); } catch (Throwable ignored) { } }).start(); }

    /** Разбор MJPEG: по Content-Length, а если его нет — по маркерам начала и конца JPEG. */
    public static void parse(InputStream in, Sink sink) throws IOException {
        byte[] buf = new byte[1 << 16];
        ByteArrayOutputStream acc = new ByteArrayOutputStream(1 << 18);
        byte[] data = new byte[0];
        int len = 0;
        while (true) {
            // ищем начало кадра в накопленных данных
            int soi = -1;
            for (int i = 0; i + 1 < len; i++) if ((data[i] & 0xFF) == 0xFF && (data[i + 1] & 0xFF) == 0xD8) { soi = i; break; }
            int eoi = -1;
            if (soi >= 0) {
                int cl = contentLength(data, soi);
                if (cl > 0) { if (soi + cl <= len) eoi = soi + cl; }
                else for (int i = soi + 2; i + 1 < len; i++) if ((data[i] & 0xFF) == 0xFF && (data[i + 1] & 0xFF) == 0xD9) { eoi = i + 2; break; }
            }
            if (soi >= 0 && eoi > 0) {
                byte[] jpeg = java.util.Arrays.copyOfRange(data, soi, eoi);
                byte[] rest = java.util.Arrays.copyOfRange(data, eoi, len);
                data = rest; len = rest.length;
                if (!sink.frame(jpeg)) return;
                continue;
            }
            if (Thread.currentThread().isInterrupted()) return;
            int n = in.read(buf);
            if (n < 0) throw new IOException("поток камеры закрыт");
            acc.reset();
            int keepFrom = soi >= 0 ? Math.max(0, soi - 300) : Math.max(0, len - 300);      // заголовок части — перед кадром
            acc.write(data, keepFrom, len - keepFrom);
            acc.write(buf, 0, n);
            if (acc.size() > 8_000_000) throw new IOException("слишком большой кадр камеры");
            data = acc.toByteArray(); len = data.length;
        }
    }

    private static int contentLength(byte[] d, int soi) {
        int from = Math.max(0, soi - 300);
        String h = new String(d, from, soi - from, java.nio.charset.StandardCharsets.ISO_8859_1).toLowerCase();
        int k = h.lastIndexOf("content-length:");
        if (k < 0) return -1;
        int e = h.indexOf('\r', k);
        if (e < 0) return -1;
        try { return Integer.parseInt(h.substring(k + 15, e).trim()); } catch (NumberFormatException x) { return -1; }
    }
}
