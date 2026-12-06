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

    public static boolean streaming() { synchronized (LOCK) { return thread != null; } }

    /** Начать показ потока. */
    public static void watch(final String url, Listener l) {
        synchronized (LOCK) {
            listener = l;
            if (thread != null) return;
            final Thread t = new Thread(() -> {
                try {
                    read(url, 15000, jpeg -> {
                        latest = jpeg; latestAt = System.currentTimeMillis();
                        Listener x = listener;
                        if (x != null) x.onFrame(jpeg);
                        synchronized (LOCK) { return thread == Thread.currentThread(); }
                    });
                } catch (Throwable e) {
                    Listener x = listener;
                    boolean mine;
                    synchronized (LOCK) { mine = thread == Thread.currentThread(); if (mine) thread = null; }
                    if (mine && x != null) x.onError(e);
                }
            }, "camera");
            thread = t;
            t.start();
        }
    }

    public static void unwatch() {
        synchronized (LOCK) {
            listener = null;
            Thread t = thread;
            thread = null;
            if (t != null) t.interrupt();
        }
    }

    /** Один свежий кадр: из идущего показа либо отдельным коротким подключением. null — камера недоступна. */
    public static byte[] grab(String url, int timeoutMs) {
        if (streaming()) {
            long until = System.currentTimeMillis() + timeoutMs;
            while (System.currentTimeMillis() < until) {
                if (latest != null && System.currentTimeMillis() - latestAt < 3000) return latest;
                try { Thread.sleep(200); } catch (InterruptedException e) { return null; }
            }
            return null;
        }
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
            if (Relay.connectFail(e) && Relay.fallback(url)) { Relay.link.stream(url, sink); return; }
            throw e;
        }
    }

    private static void direct(String url, int readTimeoutMs, Sink sink) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        try {
            c.setConnectTimeout(6000);
            c.setReadTimeout(readTimeoutMs);
            parse(new BufferedInputStream(c.getInputStream(), 1 << 16), sink);
        } finally { c.disconnect(); }
    }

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
