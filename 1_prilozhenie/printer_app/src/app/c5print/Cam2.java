package app.c5print;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.PixelFormat;
import android.graphics.SurfaceTexture;
import android.media.Image;
import android.media.ImageReader;
import android.media.MediaPlayer;
import android.os.Handler;
import android.os.HandlerThread;
import android.view.Surface;
import android.view.TextureView;

import java.io.ByteArrayOutputStream;
import java.nio.ByteBuffer;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicReference;

/**
 * Дополнительная IP-камера: кадр для нейросети (RTSP через встроенный в Android плеер, без звука; http — как MJPEG/снимок),
 * живое видео на экране со звуком по кнопке. QR-код камеры читается библиотекой ZXing.
 */
public final class Cam2 {
    private Cam2() { }

    public static String url(Context c) { return c.getSharedPreferences("printer", Context.MODE_PRIVATE).getString("cam2Url", ""); }

    /** Один кадр JPEG; null — не получилось. Звук не воспроизводится. */
    public static byte[] grab(Context ctx, String url, int timeoutMs) {
        if (url == null || url.isEmpty()) return null;
        if (url.startsWith("http")) return CameraHub.grab(url, timeoutMs);
        HandlerThread ht = new HandlerThread("cam2grab");
        ht.start();
        Handler h = new Handler(ht.getLooper());
        CountDownLatch done = new CountDownLatch(1);
        AtomicReference<byte[]> out = new AtomicReference<>();
        ImageReader reader = ImageReader.newInstance(1280, 720, PixelFormat.RGBA_8888, 2);
        MediaPlayer mp = new MediaPlayer();
        try {
            reader.setOnImageAvailableListener(r -> {
                try (Image img = r.acquireLatestImage()) {
                    if (img == null || out.get() != null) return;
                    Image.Plane p = img.getPlanes()[0];
                    ByteBuffer buf = p.getBuffer();
                    int w = img.getWidth(), hh = img.getHeight(), rs = p.getRowStride(), ps = p.getPixelStride();
                    Bitmap bm = Bitmap.createBitmap(rs / ps, hh, Bitmap.Config.ARGB_8888);
                    bm.copyPixelsFromBuffer(buf);
                    Bitmap crop = Bitmap.createBitmap(bm, 0, 0, w, hh);
                    ByteArrayOutputStream bo = new ByteArrayOutputStream();
                    crop.compress(Bitmap.CompressFormat.JPEG, 85, bo);
                    out.set(bo.toByteArray());
                    done.countDown();
                } catch (Throwable ignored) { }
            }, h);
            mp.setSurface(reader.getSurface());
            mp.setVolume(0f, 0f);
            mp.setDataSource(url);
            mp.setOnPreparedListener(MediaPlayer::start);
            mp.setOnErrorListener((m, a, b) -> { done.countDown(); return true; });
            h.post(mp::prepareAsync);
            done.await(timeoutMs, TimeUnit.MILLISECONDS);
        } catch (Throwable ignored) {
        } finally {
            try { mp.release(); } catch (Throwable ignored) { }
            try { reader.close(); } catch (Throwable ignored) { }
            ht.quitSafely();
        }
        return out.get();
    }

    /** Постоянное подключение к RTSP-камере для гиперлапса: последний кадр всегда под рукой, без переподключения на каждый кадр. */
    public static final class Live implements AutoCloseable {
        private final String url; private final long every;
        private volatile byte[] latest; private volatile long at, conv, started;
        private HandlerThread ht; private MediaPlayer mp; private ImageReader reader;
        public Live(String url, long every) { this.url = url; this.every = every; start(); }

        private synchronized void start() {
            stopIt();
            started = System.currentTimeMillis();
            ht = new HandlerThread("cam2live"); ht.start();
            Handler h = new Handler(ht.getLooper());
            reader = ImageReader.newInstance(1280, 720, PixelFormat.RGBA_8888, 2);
            mp = new MediaPlayer();
            try {
                reader.setOnImageAvailableListener(r -> {
                    try (Image img = r.acquireLatestImage()) {
                        long now = System.currentTimeMillis();
                        if (img == null || now - conv < every - 60) { if (img != null) at = now; return; }
                        conv = now;
                        Image.Plane p = img.getPlanes()[0];
                        int w = img.getWidth(), hh = img.getHeight(), rs = p.getRowStride(), ps = p.getPixelStride();
                        Bitmap bm = Bitmap.createBitmap(rs / ps, hh, Bitmap.Config.ARGB_8888);
                        bm.copyPixelsFromBuffer(p.getBuffer());
                        Bitmap crop = Bitmap.createBitmap(bm, 0, 0, w, hh);
                        ByteArrayOutputStream bo = new ByteArrayOutputStream();
                        crop.compress(Bitmap.CompressFormat.JPEG, 85, bo);
                        bm.recycle(); if (crop != bm) crop.recycle();
                        latest = bo.toByteArray(); at = now;
                    } catch (Throwable ignored) { }
                }, h);
                mp.setSurface(reader.getSurface());
                mp.setVolume(0f, 0f);
                mp.setDataSource(url);
                mp.setOnPreparedListener(MediaPlayer::start);
                mp.setOnErrorListener((m, a, b) -> { at = 0; return true; });
                MediaPlayer m0 = mp;
                h.post(m0::prepareAsync);
            } catch (Throwable ignored) { }
        }

        /** Свежий кадр или null; если кадров давно нет — переподключиться. */
        public byte[] get() {
            long now = System.currentTimeMillis();
            if (now - Math.max(at, started) > 15000) { start(); return null; }
            return now - at < 5000 ? latest : null;
        }

        private void stopIt() {
            try { if (mp != null) mp.release(); } catch (Throwable ignored) { }
            try { if (reader != null) reader.close(); } catch (Throwable ignored) { }
            if (ht != null) ht.quitSafely();
            mp = null; reader = null; ht = null;
        }

        @Override public synchronized void close() { stopIt(); }
    }

    /** Живое видео с доп. камеры. Звук выключен, пока его не включат кнопкой. */
    public static final class View extends TextureView implements TextureView.SurfaceTextureListener {
        private MediaPlayer mp;
        private String url = "";
        private boolean sound, want;
        public Runnable onState;
        public String state = "";

        public View(Context c) { super(c); setSurfaceTextureListener(this); }

        public void play(String u) { url = u; want = true; if (isAvailable()) open(); }

        public void stop() { want = false; release(); state = ""; fire(); }

        public boolean playing() { return mp != null; }

        public boolean sound() { return sound; }

        public void setSound(boolean on) { sound = on; if (mp != null) try { mp.setVolume(on ? 1f : 0f, on ? 1f : 0f); } catch (Throwable ignored) { } }

        private void fire() { if (onState != null) post(onState); }

        private void open() {
            release();
            if (url.isEmpty() || url.startsWith("http")) { state = url.isEmpty() ? "" : "http-камера: смотрите в браузере"; fire(); return; }
            try {
                mp = new MediaPlayer();
                mp.setSurface(new Surface(getSurfaceTexture()));
                mp.setDataSource(url);
                mp.setVolume(sound ? 1f : 0f, sound ? 1f : 0f);
                mp.setOnPreparedListener(m -> { m.start(); state = "идёт"; fire(); });
                mp.setOnCompletionListener(m -> { state = "видео прервалось"; release(); fire(); });
                mp.setOnErrorListener((m, a, b) -> { state = "нет связи с камерой (" + a + "/" + b + ")"; release(); fire(); return true; });
                state = "подключаюсь…";
                fire();
                mp.prepareAsync();
            } catch (Throwable e) { state = "ошибка: " + e.getMessage(); release(); fire(); }
        }

        private void release() { if (mp != null) { try { mp.release(); } catch (Throwable ignored) { } mp = null; } }

        @Override public void onSurfaceTextureAvailable(SurfaceTexture s, int w, int h) { if (want) open(); }
        @Override public void onSurfaceTextureSizeChanged(SurfaceTexture s, int w, int h) { }
        @Override public boolean onSurfaceTextureDestroyed(SurfaceTexture s) { release(); return true; }
        @Override public void onSurfaceTextureUpdated(SurfaceTexture s) { }
    }

    /** Текст QR-кода на картинке; null — не нашёлся. */
    public static String qr(Bitmap bm) {
        if (bm == null) return null;
        int w = bm.getWidth(), h = bm.getHeight();
        int[] px = new int[w * h];
        bm.getPixels(px, 0, w, 0, 0, w, h);
        return qr(px, w, h);
    }

    public static String qr(int[] px, int w, int h) {
        java.util.Map<com.google.zxing.DecodeHintType, Object> hints = new java.util.EnumMap<>(com.google.zxing.DecodeHintType.class);
        hints.put(com.google.zxing.DecodeHintType.TRY_HARDER, Boolean.TRUE);
        hints.put(com.google.zxing.DecodeHintType.POSSIBLE_FORMATS, java.util.Collections.singletonList(com.google.zxing.BarcodeFormat.QR_CODE));
        com.google.zxing.LuminanceSource src = new com.google.zxing.RGBLuminanceSource(w, h, px);
        for (com.google.zxing.Binarizer b : new com.google.zxing.Binarizer[]{new com.google.zxing.common.HybridBinarizer(src), new com.google.zxing.common.GlobalHistogramBinarizer(src)}) {
            try { return new com.google.zxing.MultiFormatReader().decode(new com.google.zxing.BinaryBitmap(b), hints).getText(); }
            catch (Throwable ignored) { }
        }
        return null;
    }
}
