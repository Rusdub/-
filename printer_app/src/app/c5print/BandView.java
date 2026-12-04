package app.c5print;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.Rect;
import android.graphics.RectF;
import android.view.MotionEvent;
import android.view.View;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * «Цвета по высоте»: силуэт модели сбоку, раскрашенный полосами головок. Касание — выбрать полосу,
 * палец на границе — двигать её (по слоям). Полоса = {с высоты z, головка 0…3}, первая всегда с 0.
 */
public class BandView extends View {
    public interface OnChange { void on(); }

    final List<double[]> stripes = new ArrayList<>();
    int sel = 0;
    double maxZ = 10, layer = 0.2;
    int[] headCol = {0xFF3E7CB1, 0xFFE0E0E0, 0xFFC0392B, 0xFF2E2E2E};
    Bitmap mask;                       // силуэт (ALPHA_8), сверху — верх модели
    OnChange onChange;
    boolean thumb;                     // маленькая картинка варианта: только силуэт в полосах
    private int drag = -1;
    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
    private final float dp;

    public BandView(Context c) {
        super(c);
        dp = c.getResources().getDisplayMetrics().density;
    }

    /** Силуэт сбоку по вершинам/треугольникам (x — вдоль стола, z — высота), уже в мм. */
    static Bitmap silhouette(List<float[]> verts, List<int[]> tris, double maxZ) {
        double x0 = 1e18, x1 = -1e18;
        for (float[] v : verts) for (int i = 0; i < v.length; i += 3) { x0 = Math.min(x0, v[i]); x1 = Math.max(x1, v[i]); }
        if (x1 <= x0) x1 = x0 + 1;
        int H = 360, W = (int) Math.max(40, Math.min(360, H * (x1 - x0) / Math.max(maxZ, 1e-3)));
        Bitmap b = Bitmap.createBitmap(W, H, Bitmap.Config.ALPHA_8);
        Canvas c = new Canvas(b);
        Paint pp = new Paint(Paint.ANTI_ALIAS_FLAG);
        pp.setStyle(Paint.Style.FILL_AND_STROKE);
        pp.setStrokeWidth(1.2f);
        pp.setColor(Color.BLACK);
        double sx = (W - 1) / (x1 - x0), sz = (H - 1) / Math.max(maxZ, 1e-3);
        Path path = new Path();
        for (int k = 0; k < verts.size(); k++) {
            float[] v = verts.get(k);
            int[] t = tris.get(k);
            int step = Math.max(1, t.length / 3 / 150000) * 3;                // огромные сетки — через треугольник
            for (int i = 0; i + 2 < t.length; i += step) {
                int a = t[i] * 3, bb = t[i + 1] * 3, cc = t[i + 2] * 3;
                path.reset();
                path.moveTo((float) ((v[a] - x0) * sx), (float) (H - 1 - v[a + 2] * sz));
                path.lineTo((float) ((v[bb] - x0) * sx), (float) (H - 1 - v[bb + 2] * sz));
                path.lineTo((float) ((v[cc] - x0) * sx), (float) (H - 1 - v[cc + 2] * sz));
                path.close();
                c.drawPath(path, pp);
            }
        }
        return b;
    }

    private float yOf(double z, float top, float bot) { return (float) (bot - (bot - top) * z / maxZ); }
    private double zOf(float y, float top, float bot) { return (bot - y) / (bot - top) * maxZ; }
    private double end(int i) { return i + 1 < stripes.size() ? stripes.get(i + 1)[0] : maxZ; }

    @Override protected void onDraw(Canvas c) {
        float top = 14 * dp, bot = getHeight() - 14 * dp;
        if (thumb) { top = 4 * dp; bot = getHeight() - 4 * dp; }
        float silW = thumb ? getWidth() - 20 * dp : getWidth() * 0.46f;
        float scale = mask == null ? 1 : Math.min(silW / mask.getWidth(), (bot - top) / mask.getHeight());
        float mw = mask == null ? silW : mask.getWidth() * scale;
        float left = 10 * dp + (silW - mw) / 2;
        RectF dst = new RectF(left, top, left + mw, bot);
        for (int i = 0; i < stripes.size(); i++) {
            float y0 = yOf(end(i), top, bot), y1 = yOf(stripes.get(i)[0], top, bot);
            int col = headCol[(int) stripes.get(i)[1]] | 0xFF000000;
            c.save();
            c.clipRect(0, y0, silW + 20 * dp, y1);
            p.setColor(col);
            if (mask != null) c.drawBitmap(mask, null, dst, p); else c.drawRect(dst, p);
            c.restore();
            if (thumb) continue;
            if (i == sel) {                                                    // выбранная полоса — рамка на всю ширину
                p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(3 * dp); p.setColor(0xFF00B8D4);
                c.drawRoundRect(new RectF(4 * dp, y0 + 2 * dp, getWidth() - 4 * dp, y1 - 2 * dp), 8 * dp, 8 * dp, p);
                p.setStyle(Paint.Style.FILL);
            }
            float ym = (y0 + y1) / 2;                                          // подпись справа
            p.setColor(col);
            c.drawCircle(silW + 28 * dp, ym, 9 * dp, p);
            p.setColor(0xFF9AA0A6); p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(dp);
            c.drawCircle(silW + 28 * dp, ym, 9 * dp, p); p.setStyle(Paint.Style.FILL);
            p.setColor(0xFFE8EAED); p.setTextSize(14 * dp);
            c.drawText("головка " + ((int) stripes.get(i)[1] + 1), silW + 44 * dp, ym - 2 * dp, p);
            p.setColor(0xFF9AA0A6); p.setTextSize(12 * dp);
            c.drawText(String.format(Locale.ROOT, "%.1f – %.1f мм", stripes.get(i)[0], end(i)), silW + 44 * dp, ym + 14 * dp, p);
        }
        if (thumb) return;
        for (int i = 1; i < stripes.size(); i++) {                             // границы с ручками
            float y = yOf(stripes.get(i)[0], top, bot);
            p.setColor(0xFFFFFFFF); p.setStrokeWidth(2 * dp);
            c.drawLine(6 * dp, y, silW + 14 * dp, y, p);
            p.setColor(i == drag ? 0xFF00B8D4 : 0xFFFFFFFF);
            c.drawCircle(silW + 14 * dp, y, 7 * dp, p);
        }
    }

    @Override public boolean onTouchEvent(MotionEvent e) {
        if (thumb) return super.onTouchEvent(e);
        float top = 14 * dp, bot = getHeight() - 14 * dp;
        float y = e.getY();
        switch (e.getActionMasked()) {
            case MotionEvent.ACTION_DOWN:
                drag = -1;
                float best = 22 * dp;
                for (int i = 1; i < stripes.size(); i++) {
                    float d = Math.abs(yOf(stripes.get(i)[0], top, bot) - y);
                    if (d < best) { best = d; drag = i; }
                }
                if (drag < 0) {
                    double z = zOf(y, top, bot);
                    for (int i = 0; i < stripes.size(); i++) if (z >= stripes.get(i)[0] && z <= end(i)) sel = i;
                }
                getParent().requestDisallowInterceptTouchEvent(true);
                invalidate();
                return true;
            case MotionEvent.ACTION_MOVE:
                if (drag > 0) {
                    double lo = stripes.get(drag - 1)[0] + layer, hi = end(drag) - layer;
                    double z = SliceJob.snap(Math.max(lo, Math.min(hi, zOf(y, top, bot))), layer);
                    stripes.get(drag)[0] = Math.max(lo, Math.min(hi, z));
                    invalidate();
                }
                return true;
            case MotionEvent.ACTION_UP:
            case MotionEvent.ACTION_CANCEL:
                if (drag > 0) sel = drag;
                drag = -1;
                invalidate();
                if (onChange != null) onChange.on();
                return true;
        }
        return super.onTouchEvent(e);
    }

    /** Разделить выбранную полосу пополам; верхняя половина — следующей головкой. */
    void split() {
        double a = stripes.get(sel)[0], b = end(sel);
        if (b - a < 2 * layer) return;
        double z = SliceJob.snap((a + b) / 2, layer);
        if (z <= a || z >= b) return;
        int t = ((int) stripes.get(sel)[1] + 1) % 4;
        stripes.add(sel + 1, new double[]{z, t});
        sel = sel + 1;
        invalidate();
    }

    /** Убрать выбранную полосу: её место занимает соседняя снизу (у первой — сверху). */
    void remove() {
        if (stripes.size() < 2) return;
        if (sel == 0) { stripes.get(1)[0] = 0; stripes.remove(0); }
        else { stripes.remove(sel); sel--; }
        invalidate();
    }

    /** Поровну на n полос головками по очереди. */
    void even(int n, int[] heads) {
        stripes.clear();
        for (int i = 0; i < n; i++) stripes.add(new double[]{i == 0 ? 0 : SliceJob.snap(maxZ * i / n, layer), heads[i % heads.length]});
        sel = 0;
        invalidate();
    }
}
