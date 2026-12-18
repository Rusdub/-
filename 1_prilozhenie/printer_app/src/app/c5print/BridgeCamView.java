package app.c5print;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.view.Gravity;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.TextView;

/**
 * Живая камера телефона-моста (MJPEG). Читает поток в своём потоке; декодирует только самый свежий кадр —
 * если телефон не успевает, старые кадры выбрасываются (картинка не отстаёт и не копится).
 */
public final class BridgeCamView extends FrameLayout {
    public final ImageView img;
    public final TextView label, info;
    private volatile Thread th;
    private volatile byte[] pending;
    private Bitmap shown;
    private long frames, fpsAt; private int fps;
    public String url = "";

    public BridgeCamView(Context c) {
        super(c);
        setBackgroundColor(0xFF05060A);
        img = new ImageView(c);
        img.setScaleType(ImageView.ScaleType.FIT_CENTER);
        addView(img, new LayoutParams(-1, -1));
        float dp = c.getResources().getDisplayMetrics().density;
        label = new TextView(c);
        label.setTextColor(Color.WHITE); label.setTextSize(12); label.setTypeface(android.graphics.Typeface.MONOSPACE, android.graphics.Typeface.BOLD);
        label.setPadding((int) (10 * dp), (int) (4 * dp), (int) (10 * dp), (int) (4 * dp));
        label.setBackgroundColor(0x88000000);
        LayoutParams lp = new LayoutParams(-2, -2, Gravity.TOP | Gravity.START);
        lp.setMargins((int) (8 * dp), (int) (8 * dp), 0, 0);
        addView(label, lp);
        info = new TextView(c);
        info.setTextColor(0xFFCFD3DA); info.setTextSize(13); info.setGravity(Gravity.CENTER);
        addView(info, new LayoutParams(-1, -1));
        label.setText("● МОСТ");
    }

    public boolean playing() { return th != null; }

    public void play(String u) {
        url = u;
        if (th != null || u.isEmpty()) return;
        info.setText("Камера моста подключается…");
        Thread t = new Thread(() -> {
            Thread me = Thread.currentThread();
            while (th == me) {
                try {
                    CameraHub.read(url, 8000, j -> {
                        if (th != me) return false;
                        boolean idle = pending == null;
                        pending = j;                                   // только последний кадр
                        if (idle) post(this::show);
                        return true;
                    });
                } catch (Throwable e) {
                    if (th != me) return;
                    post(() -> { info.setText(PhoneBridge.onWifi(getContext()) ? "Нет связи с мостом — переподключаюсь…\n(оба телефона в одной Wi-Fi? мост включён?)" : "📵 Телефон не в Wi-Fi (мобильный интернет)\nВключите домашний Wi-Fi — камера моста подключится сама"); label.setText("○ МОСТ"); });
                    try { Thread.sleep(3000); } catch (InterruptedException ie) { return; }
                }
            }
        }, "bridge-view");
        th = t; t.start();
    }

    public void stop() { Thread t = th; th = null; if (t != null) t.interrupt(); pending = null; }

    private void show() {
        byte[] j = pending;
        if (j == null) return;
        BitmapFactory.Options o = new BitmapFactory.Options();
        o.inMutable = true;
        if (shown != null && !shown.isRecycled()) o.inBitmap = shown;           // без лишней памяти и пауз сборщика
        Bitmap b;
        try { b = BitmapFactory.decodeByteArray(j, 0, j.length, o); }
        catch (IllegalArgumentException e) { o.inBitmap = null; b = BitmapFactory.decodeByteArray(j, 0, j.length, o); }
        if (pending == j) pending = null; else post(this::show);
        if (b == null) return;
        if (b != shown) { img.setImageBitmap(b); shown = b; } else img.invalidate();
        info.setText("");
        frames++;
        long now = System.currentTimeMillis();
        if (now - fpsAt > 2000) { fps = (int) Math.round(frames * 1000.0 / Math.max(1, now - fpsAt)); frames = 0; fpsAt = now; }
        label.setText("● МОСТ · LIVE" + (fps > 0 ? " · " + fps + " к/с" : ""));
    }

    @Override protected void onDetachedFromWindow() { stop(); super.onDetachedFromWindow(); }
}
