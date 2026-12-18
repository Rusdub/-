package app.c5print;

import android.content.ContentValues;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.media.Image;
import android.media.MediaCodec;
import android.media.MediaCodecInfo;
import android.media.MediaFormat;
import android.media.MediaMuxer;
import android.net.Uri;
import android.os.Build;
import android.provider.MediaStore;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.ByteBuffer;
import java.util.Arrays;

/** Свой таймлапс: кадры с камеры по слоям → ролик MP4 в галерее (Видео/PechatC5). */
final class Timelapse {
    static final int FPS = 24;

    private Timelapse() { }

    static File newDir(Context c) {
        File root = new File(c.getFilesDir(), "timelapse");
        File[] old = root.listFiles();
        if (old != null) for (File d : old) { File[] fs = d.listFiles(); if (fs != null) for (File f : fs) f.delete(); d.delete(); }
        File d = new File(root, Long.toString(System.currentTimeMillis()));
        d.mkdirs();
        return d;
    }

    static void save(File dir, int index, byte[] jpeg) throws java.io.IOException {
        try (OutputStream os = new FileOutputStream(new File(dir, String.format(java.util.Locale.ROOT, "%05d.jpg", index)))) { os.write(jpeg); }
    }

    /** Собрать ролик. Возвращает адрес видео в галерее или null, если кадров мало. */
    static Uri build(Context ctx, File dir, String title) throws Exception {
        File[] frames = dir.listFiles((d, n) -> n.endsWith(".jpg"));
        if (frames == null || frames.length < 12) return null;
        Arrays.sort(frames);
        Bitmap first = BitmapFactory.decodeFile(frames[0].getPath());
        if (first == null) return null;
        int w = first.getWidth() / 16 * 16, h = first.getHeight() / 16 * 16;      // кодеру нужны «ровные» размеры
        first.recycle();
        if (w < 160 || h < 120) return null;

        MediaFormat fmt = MediaFormat.createVideoFormat(MediaFormat.MIMETYPE_VIDEO_AVC, w, h);
        fmt.setInteger(MediaFormat.KEY_COLOR_FORMAT, MediaCodecInfo.CodecCapabilities.COLOR_FormatYUV420Flexible);
        fmt.setInteger(MediaFormat.KEY_BIT_RATE, Math.max(3_000_000, w * h * 8));
        fmt.setInteger(MediaFormat.KEY_FRAME_RATE, FPS);
        fmt.setInteger(MediaFormat.KEY_I_FRAME_INTERVAL, 1);
        MediaCodec enc = MediaCodec.createEncoderByType(MediaFormat.MIMETYPE_VIDEO_AVC);
        File out = new File(ctx.getCacheDir(), "timelapse.mp4");
        MediaMuxer mux = null;
        try {
            enc.configure(fmt, null, null, MediaCodec.CONFIGURE_FLAG_ENCODE);
            enc.start();
            mux = new MediaMuxer(out.getPath(), MediaMuxer.OutputFormat.MUXER_OUTPUT_MPEG_4);
            MediaCodec.BufferInfo info = new MediaCodec.BufferInfo();
            int[] px = new int[w * h];
            int[] state = {-1, 0};                         // дорожка, запущен ли муксер
            int total = frames.length + FPS * 2;           // последний кадр держим 2 секунды
            Bitmap bm = null;
            for (int i = 0; i <= total; i++) {
                boolean eos = i == total;
                if (!eos && i < frames.length) {
                    Bitmap b = BitmapFactory.decodeFile(frames[i].getPath());
                    if (b != null && b.getWidth() >= w && b.getHeight() >= h) { if (bm != null) bm.recycle(); bm = b; }
                    else if (b != null) b.recycle();
                    if (bm != null) bm.getPixels(px, 0, w, (bm.getWidth() - w) / 2, (bm.getHeight() - h) / 2, w, h);
                }
                int in;
                long guard = System.currentTimeMillis();
                while ((in = enc.dequeueInputBuffer(10000)) < 0) {
                    drain(enc, mux, info, state, false);
                    if (System.currentTimeMillis() - guard > 20000) throw new java.io.IOException("кодер видео не отвечает");
                }
                long pts = i * 1_000_000L / FPS;
                if (eos) enc.queueInputBuffer(in, 0, 0, pts, MediaCodec.BUFFER_FLAG_END_OF_STREAM);
                else {
                    Image img = enc.getInputImage(in);
                    if (img == null) throw new java.io.IOException("кодер видео не даёт кадр");
                    fill(img, px, w, h);
                    enc.queueInputBuffer(in, 0, w * h * 3 / 2, pts, 0);
                }
                drain(enc, mux, info, state, false);
            }
            if (bm != null) bm.recycle();
            drain(enc, mux, info, state, true);
            if (state[1] == 0) throw new java.io.IOException("видео не записалось");
        } finally {
            try { enc.stop(); } catch (Throwable ignored) { }
            enc.release();
            if (mux != null) { try { mux.stop(); } catch (Throwable ignored) { } mux.release(); }
        }
        return publish(ctx, out, title);
    }

    /**
     * Видео из кадров с метками времени (мкс): выход — ровные outFps, промежуточные кадры — плавный переход между соседними
     * (для слоумо, где метки растянуты). Возвращает адрес в галерее или null, если кадров мало.
     */
    static Uri encode(Context ctx, File[] frames, long[] ptsUs, int outFps, String title) throws Exception {
        if (frames == null || frames.length < 2) return null;
        Bitmap first = null;
        for (int q = 0; q < Math.min(frames.length, 50) && first == null; q++) first = BitmapFactory.decodeFile(frames[q].getPath());   // первый целый кадр
        if (first == null) return null;
        int fw = first.getWidth(), fh = first.getHeight();
        first.recycle();
        if (fw < 160 || fh < 120) return null;
        int[] wh = fitSize(fw, fh);                                   // размер, который кодер телефона точно примет (склейка двух камер бывает 1280×1440)
        int w = wh[0], h = wh[1];
        long total = ptsUs[frames.length - 1] + 1_000_000L / outFps;
        int nOut = (int) Math.max(2, total * outFps / 1_000_000L);
        MediaFormat fmt = MediaFormat.createVideoFormat(MediaFormat.MIMETYPE_VIDEO_AVC, w, h);
        fmt.setInteger(MediaFormat.KEY_COLOR_FORMAT, MediaCodecInfo.CodecCapabilities.COLOR_FormatYUV420Flexible);
        fmt.setInteger(MediaFormat.KEY_BIT_RATE, Math.max(3_000_000, w * h * 6));
        fmt.setInteger(MediaFormat.KEY_FRAME_RATE, outFps);
        fmt.setInteger(MediaFormat.KEY_I_FRAME_INTERVAL, 1);
        MediaCodec enc = MediaCodec.createEncoderByType(MediaFormat.MIMETYPE_VIDEO_AVC);
        File out = new File(ctx.getCacheDir(), "camclip.mp4");
        MediaMuxer mux = null;
        try {
            enc.configure(fmt, null, null, MediaCodec.CONFIGURE_FLAG_ENCODE);
            enc.start();
            mux = new MediaMuxer(out.getPath(), MediaMuxer.OutputFormat.MUXER_OUTPUT_MPEG_4);
            MediaCodec.BufferInfo info = new MediaCodec.BufferInfo();
            int[] a = new int[w * h], b = new int[w * h], px = new int[w * h];
            int ia = -1, ib = -1;
            int[] state = {-1, 0};
            for (int i = 0; i <= nOut; i++) {
                boolean eos = i == nOut;
                long pts = i * 1_000_000L / outFps;
                if (!eos) {
                    int k = 0;
                    while (k + 1 < frames.length && ptsUs[k + 1] <= pts) k++;
                    int k2 = Math.min(frames.length - 1, k + 1);
                    if (ia != k) { if (ib == k) { int[] t = a; a = b; b = t; ib = -1; } else load(frames[k], a, w, h); ia = k; }
                    if (k2 != k && ib != k2) { load(frames[k2], b, w, h); ib = k2; }
                    float f = k2 == k ? 0 : (float) (pts - ptsUs[k]) / Math.max(1, ptsUs[k2] - ptsUs[k]);
                    f = Math.max(0, Math.min(1, f));
                    if (f < 0.02f) System.arraycopy(a, 0, px, 0, px.length);
                    else {
                        int fi = Math.round(f * 256), fa = 256 - fi;
                        for (int q = 0; q < px.length; q++) {
                            int ca = a[q], cb = b[q];
                            px[q] = ((((ca >> 16) & 255) * fa + ((cb >> 16) & 255) * fi) >> 8) << 16 | ((((ca >> 8) & 255) * fa + ((cb >> 8) & 255) * fi) >> 8) << 8 | (((ca & 255) * fa + (cb & 255) * fi) >> 8);
                        }
                    }
                }
                int in;
                long guard = System.currentTimeMillis();
                while ((in = enc.dequeueInputBuffer(10000)) < 0) {
                    drain(enc, mux, info, state, false);
                    if (System.currentTimeMillis() - guard > 20000) throw new java.io.IOException("кодер видео не отвечает");
                }
                if (eos) enc.queueInputBuffer(in, 0, 0, pts, MediaCodec.BUFFER_FLAG_END_OF_STREAM);
                else {
                    Image img = enc.getInputImage(in);
                    if (img == null) throw new java.io.IOException("кодер видео не даёт кадр");
                    fill(img, px, w, h);
                    enc.queueInputBuffer(in, 0, w * h * 3 / 2, pts, 0);
                }
                drain(enc, mux, info, state, false);
            }
            drain(enc, mux, info, state, true);
            if (state[1] == 0) throw new java.io.IOException("видео не записалось");
        } finally {
            try { enc.stop(); } catch (Throwable ignored) { }
            enc.release();
            if (mux != null) { try { mux.stop(); } catch (Throwable ignored) { } mux.release(); }
        }
        return publish(ctx, out, title);
    }

    /** Кадр любого размера → ровно w×h (кадры с разных камер/моста бывают разного размера). Битый кадр — остаётся прошлый. */
    private static void load(File f, int[] dst, int w, int h) {
        Bitmap bm;
        try { bm = BitmapFactory.decodeFile(f.getPath()); } catch (Throwable e) { return; }
        if (bm == null) return;
        if (bm.getWidth() != w || bm.getHeight() != h) { Bitmap s = Bitmap.createScaledBitmap(bm, w, h, true); if (s != bm) bm.recycle(); bm = s; }
        bm.getPixels(dst, 0, w, 0, 0, w, h);
        bm.recycle();
    }

    /** Подбор размера под возможности кодера H.264 этого телефона: уменьшаем с сохранением пропорций, кратно 16. */
    static int[] fitSize(int fw, int fh) {
        MediaCodecInfo.VideoCapabilities vc = null;
        try {
            for (MediaCodecInfo ci : new android.media.MediaCodecList(android.media.MediaCodecList.REGULAR_CODECS).getCodecInfos()) {
                if (!ci.isEncoder()) continue;
                for (String t : ci.getSupportedTypes()) if (t.equalsIgnoreCase(MediaFormat.MIMETYPE_VIDEO_AVC)) { vc = ci.getCapabilitiesForType(t).getVideoCapabilities(); break; }
                if (vc != null) break;
            }
        } catch (Throwable ignored) { }
        for (double k = 1.0; k > 0.15; k -= 0.05) {
            int w = (int) (fw * k) / 16 * 16, h = (int) (fh * k) / 16 * 16;
            if (w < 160 || h < 112) break;
            boolean ok = vc == null ? (Math.max(w, h) <= 1920 && Math.min(w, h) <= 1088) : vc.isSizeSupported(w, h);
            if (ok) return new int[]{w, h};
        }
        return new int[]{Math.min(fw, 640) / 16 * 16, Math.min(fh, 480) / 16 * 16};
    }

    private static void drain(MediaCodec enc, MediaMuxer mux, MediaCodec.BufferInfo info, int[] state, boolean toEnd) throws java.io.IOException {
        long guard = System.currentTimeMillis();
        while (true) {
            int o = enc.dequeueOutputBuffer(info, toEnd ? 10000 : 0);
            if (o == MediaCodec.INFO_TRY_AGAIN_LATER) {
                if (!toEnd) return;
                if (System.currentTimeMillis() - guard > 30000) throw new java.io.IOException("кодер видео завис");
            } else if (o == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                if (state[1] == 0) { state[0] = mux.addTrack(enc.getOutputFormat()); mux.start(); state[1] = 1; }
            } else if (o >= 0) {
                ByteBuffer buf = enc.getOutputBuffer(o);
                if ((info.flags & MediaCodec.BUFFER_FLAG_CODEC_CONFIG) != 0) info.size = 0;
                if (info.size > 0 && state[1] == 1 && buf != null) {
                    buf.position(info.offset); buf.limit(info.offset + info.size);
                    mux.writeSampleData(state[0], buf, info);
                }
                boolean end = (info.flags & MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0;
                enc.releaseOutputBuffer(o, false);
                if (end) return;
            }
        }
    }

    /** ARGB → YUV 4:2:0 в тот формат плоскостей, который дал кодер (шаги строк и пикселей у телефонов разные). */
    private static void fill(Image img, int[] px, int w, int h) {
        Image.Plane[] p = img.getPlanes();
        ByteBuffer yb = p[0].getBuffer(), ub = p[1].getBuffer(), vb = p[2].getBuffer();
        int ys = p[0].getRowStride(), us = p[1].getRowStride(), up = p[1].getPixelStride(), vs = p[2].getRowStride(), vp = p[2].getPixelStride();
        byte[] row = new byte[w];
        for (int y = 0; y < h; y++) {
            int o = y * w;
            for (int x = 0; x < w; x++) {
                int c = px[o + x], r = (c >> 16) & 255, g = (c >> 8) & 255, b = c & 255;
                row[x] = (byte) (((66 * r + 129 * g + 25 * b + 128) >> 8) + 16);
            }
            yb.position(y * ys);
            yb.put(row, 0, w);
        }
        for (int y = 0; y < h / 2; y++) {
            for (int x = 0; x < w / 2; x++) {
                int c = px[y * 2 * w + x * 2], r = (c >> 16) & 255, g = (c >> 8) & 255, b = c & 255;
                ub.put(y * us + x * up, (byte) (((-38 * r - 74 * g + 112 * b + 128) >> 8) + 128));
                vb.put(y * vs + x * vp, (byte) (((112 * r - 94 * g - 18 * b + 128) >> 8) + 128));
            }
        }
    }

    /** Своя папка записей приложения: сюда попадает каждое видео (галерея — копия). */
    static File recDir(Context ctx) {
        File base = ctx.getExternalFilesDir(null);
        File d = new File(base != null ? base : ctx.getFilesDir(), "Записи");
        d.mkdirs();
        return d;
    }

    /** Видео не собралось — кадры не теряем: переносим в папку записей, там их можно собрать снова. */
    static File keepFailed(Context ctx, File frames, long[] ptsUs, String title) {
        try {
            File d = new File(recDir(ctx), "_кадры " + new java.text.SimpleDateFormat("yyyy-MM-dd HH-mm-ss", java.util.Locale.ROOT).format(new java.util.Date()));
            d.mkdirs();
            File[] fr = frames.listFiles((x, n) -> n.endsWith(".jpg"));
            if (fr == null || fr.length < 2) return null;
            java.util.Arrays.sort(fr);
            int n = Math.min(fr.length, ptsUs.length);
            StringBuilder sb = new StringBuilder(title).append('\n');
            for (int i = 0; i < n; i++) {
                File to = new File(d, fr[i].getName());
                if (!fr[i].renameTo(to)) try (InputStream in = new FileInputStream(fr[i]); OutputStream os = new FileOutputStream(to)) {
                    byte[] b = new byte[65536]; int k; while ((k = in.read(b)) > 0) os.write(b, 0, k);
                }
                sb.append(ptsUs[i]).append('\n');
            }
            try (OutputStream os = new FileOutputStream(new File(d, "pts.txt"))) { os.write(sb.toString().getBytes("UTF-8")); }
            return d;
        } catch (Throwable e) { return null; }
    }

    /** Собрать снова кадры, сохранённые keepFailed. */
    static Uri retry(Context ctx, File d) throws Exception {
        java.util.List<String> lines = java.nio.file.Files.readAllLines(new File(d, "pts.txt").toPath(), java.nio.charset.StandardCharsets.UTF_8);
        File[] fr = d.listFiles((x, n) -> n.endsWith(".jpg"));
        java.util.Arrays.sort(fr);
        int n = Math.min(fr.length, lines.size() - 1);
        long[] pts = new long[n];
        for (int i = 0; i < n; i++) pts[i] = Long.parseLong(lines.get(i + 1).trim());
        Uri u = encode(ctx, java.util.Arrays.copyOf(fr, n), pts, 30, lines.get(0));
        if (u != null) { for (File f : d.listFiles()) f.delete(); d.delete(); }
        return u;
    }

    private static Uri publish(Context ctx, File mp4, String title) throws Exception {
        String name = "Печать " + new java.text.SimpleDateFormat("yyyy-MM-dd HH-mm-ss", java.util.Locale.ROOT).format(new java.util.Date())
                + (title.isEmpty() ? "" : " " + title.replaceAll("[^A-Za-z0-9А-Яа-я._ -]", "_")) + ".mp4";
        File own = new File(recDir(ctx), name);                       // сначала — в свою папку: она есть всегда
        try (InputStream in = new FileInputStream(mp4); OutputStream os = new FileOutputStream(own)) {
            byte[] b = new byte[65536]; int n; while ((n = in.read(b)) > 0) os.write(b, 0, n);
        }
        try { Uri g = gallery(ctx, mp4, name); if (g != null) { mp4.delete(); return g; } } catch (Throwable ignored) { }
        mp4.delete();
        return Uri.fromFile(own);
    }

    private static Uri gallery(Context ctx, File mp4, String name) throws Exception {
        if (Build.VERSION.SDK_INT >= 29) {
            ContentValues v = new ContentValues();
            v.put(MediaStore.Video.Media.DISPLAY_NAME, name);
            v.put(MediaStore.Video.Media.MIME_TYPE, "video/mp4");
            v.put(MediaStore.Video.Media.RELATIVE_PATH, "Movies/PechatC5");
            v.put(MediaStore.Video.Media.IS_PENDING, 1);
            Uri u = ctx.getContentResolver().insert(MediaStore.Video.Media.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY), v);
            if (u == null) throw new java.io.IOException("галерея не приняла видео");
            try (InputStream in = new FileInputStream(mp4); OutputStream os = ctx.getContentResolver().openOutputStream(u)) {
                byte[] b = new byte[65536];
                int n;
                while ((n = in.read(b)) > 0) os.write(b, 0, n);
            }
            v.clear();
            v.put(MediaStore.Video.Media.IS_PENDING, 0);
            ctx.getContentResolver().update(u, v, null, null);
            mp4.delete();
            return u;
        }
        return null;                                                   // старые Android: видео и так в своей папке
    }
}
