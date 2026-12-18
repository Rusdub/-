package app.c5print;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.SurfaceTexture;
import android.hardware.Camera;
import android.os.Bundle;
import android.os.Handler;
import android.os.HandlerThread;
import android.view.Gravity;
import android.view.TextureView;
import android.widget.FrameLayout;
import android.widget.TextView;

/** Свой сканер QR (без отдельного приложения камеры): живая камера, распознаёт сам и сразу возвращает текст. */
public class QrScanActivity extends Activity implements TextureView.SurfaceTextureListener {
    public static final String EXTRA_TEXT = "qr";
    private TextureView tv;
    private Camera cam;
    private HandlerThread th;
    private Handler h;
    private volatile boolean busy, done;
    private TextView hint;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        FrameLayout f = new FrameLayout(this);
        f.setBackgroundColor(Color.BLACK);
        tv = new TextureView(this);
        tv.setSurfaceTextureListener(this);
        f.addView(tv, new FrameLayout.LayoutParams(-1, -1));
        hint = new TextView(this);
        hint.setText("Наведите на QR-код на экране моста или камеры");
        hint.setTextColor(Color.WHITE); hint.setTextSize(16); hint.setGravity(Gravity.CENTER);
        hint.setBackgroundColor(0x99000000);
        int p = (int) (16 * getResources().getDisplayMetrics().density);
        hint.setPadding(p, p, p, p);
        f.addView(hint, new FrameLayout.LayoutParams(-1, -2, Gravity.BOTTOM));
        setContentView(f);
        th = new HandlerThread("qr"); th.start(); h = new Handler(th.getLooper());
        if (checkSelfPermission(android.Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED)
            requestPermissions(new String[]{android.Manifest.permission.CAMERA}, 3);
    }

    @Override public void onRequestPermissionsResult(int rc, String[] p, int[] g) {
        if (checkSelfPermission(android.Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) { if (tv.isAvailable()) open(tv.getSurfaceTexture()); }
        else hint.setText("Нужно разрешение на камеру — без него QR не снять. Можно ввести адрес вручную.");
    }

    private void open(SurfaceTexture st) {
        if (cam != null || checkSelfPermission(android.Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) return;
        h.post(() -> {
            try {
                cam = Camera.open();
                cam.setDisplayOrientation(90);
                Camera.Parameters p = cam.getParameters();
                Camera.Size best = null;
                for (Camera.Size s : p.getSupportedPreviewSizes())
                    if (best == null || Math.abs(s.width - 1280) < Math.abs(best.width - 1280)) best = s;
                if (best != null) p.setPreviewSize(best.width, best.height);
                if (p.getSupportedFocusModes() != null && p.getSupportedFocusModes().contains(Camera.Parameters.FOCUS_MODE_CONTINUOUS_PICTURE))
                    p.setFocusMode(Camera.Parameters.FOCUS_MODE_CONTINUOUS_PICTURE);
                cam.setParameters(p);
                cam.setPreviewTexture(st);
                final Camera.Size sz = cam.getParameters().getPreviewSize();
                cam.setPreviewCallback((data, c) -> {
                    if (busy || done) return;
                    busy = true;
                    final byte[] d = data.clone();
                    new Thread(() -> { try { decode(d, sz.width, sz.height); } finally { busy = false; } }).start();
                });
                cam.startPreview();
            } catch (Exception e) { runOnUiThread(() -> hint.setText("Камера не открылась: " + e.getMessage())); }
        });
    }

    private void decode(byte[] d, int w, int hh) {
        java.util.Map<com.google.zxing.DecodeHintType, Object> hints = new java.util.EnumMap<>(com.google.zxing.DecodeHintType.class);
        hints.put(com.google.zxing.DecodeHintType.POSSIBLE_FORMATS, java.util.Collections.singletonList(com.google.zxing.BarcodeFormat.QR_CODE));
        hints.put(com.google.zxing.DecodeHintType.TRY_HARDER, Boolean.TRUE);
        com.google.zxing.PlanarYUVLuminanceSource src = new com.google.zxing.PlanarYUVLuminanceSource(d, w, hh, 0, 0, w, hh, false);
        try {
            String t = new com.google.zxing.MultiFormatReader().decode(new com.google.zxing.BinaryBitmap(new com.google.zxing.common.HybridBinarizer(src)), hints).getText();
            if (t != null && !done) {
                done = true;
                runOnUiThread(() -> { setResult(RESULT_OK, new Intent().putExtra(EXTRA_TEXT, t)); finish(); });
            }
        } catch (Throwable ignored) { }
    }

    private void close() {
        if (h != null) h.post(() -> { if (cam != null) { try { cam.setPreviewCallback(null); cam.stopPreview(); cam.release(); } catch (Exception ignored) { } cam = null; } });
    }

    @Override protected void onPause() { super.onPause(); close(); }
    @Override protected void onResume() { super.onResume(); if (tv.isAvailable()) open(tv.getSurfaceTexture()); }
    @Override protected void onDestroy() { close(); if (th != null) th.quitSafely(); super.onDestroy(); }
    @Override public void onSurfaceTextureAvailable(SurfaceTexture s, int w, int hh) { open(s); }
    @Override public void onSurfaceTextureSizeChanged(SurfaceTexture s, int w, int hh) { }
    @Override public boolean onSurfaceTextureDestroyed(SurfaceTexture s) { close(); return true; }
    @Override public void onSurfaceTextureUpdated(SurfaceTexture s) { }
}
