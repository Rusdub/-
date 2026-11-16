package app.c5print;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.SweepGradient;
import android.graphics.Typeface;
import android.view.View;

/** Кольцо прогресса: дорожка, дуга с градиентом, крупный процент и подпись в центре. */
public class RingView extends View {
    private float value = -1;                 // −1 — без прогресса (только подпись)
    private String big = "", small = "";
    private int c1 = 0xFF4C8DFF, c2 = 0xFF7B5CFF;
    private final Paint track = new Paint(Paint.ANTI_ALIAS_FLAG), arc = new Paint(Paint.ANTI_ALIAS_FLAG),
            tBig = new Paint(Paint.ANTI_ALIAS_FLAG), tSmall = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF box = new RectF();

    public RingView(Context c) {
        super(c);
        float dp = getResources().getDisplayMetrics().density;
        track.setStyle(Paint.Style.STROKE); track.setStrokeWidth(12 * dp); track.setColor(0xFF2A2F38);
        arc.setStyle(Paint.Style.STROKE); arc.setStrokeWidth(12 * dp); arc.setStrokeCap(Paint.Cap.ROUND);
        tBig.setColor(0xFFF1F3F5); tBig.setTextAlign(Paint.Align.CENTER); tBig.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        tSmall.setColor(0xFF9AA0A6); tSmall.setTextAlign(Paint.Align.CENTER);
    }

    /** Цвета дорожки и текста, шрифт цифр — под стиль оформления. */
    public void style(int trackColor, int fg, int dim, android.graphics.Typeface nums) {
        track.setColor(trackColor); tBig.setColor(fg); tSmall.setColor(dim); tBig.setTypeface(nums);
        invalidate();
    }

    public void set(float v, String big, String small, int from, int to) {
        this.value = v; this.big = big == null ? "" : big; this.small = small == null ? "" : small; this.c1 = from; this.c2 = to;
        invalidate();
    }

    @Override protected void onMeasure(int w, int h) {
        int s = MeasureSpec.getSize(w);
        int size = Math.min(s, (int) (210 * getResources().getDisplayMetrics().density));
        setMeasuredDimension(s, size);
    }

    @Override protected void onDraw(Canvas c) {
        float w = getWidth(), h = getHeight(), sw = track.getStrokeWidth();
        float r = Math.min(w, h) / 2 - sw;
        box.set(w / 2 - r, h / 2 - r, w / 2 + r, h / 2 + r);
        c.drawArc(box, 0, 360, false, track);
        if (value >= 0) {
            SweepGradient g = new SweepGradient(w / 2, h / 2, new int[]{c1, c2, c1}, null);
            android.graphics.Matrix m = new android.graphics.Matrix();
            m.setRotate(-90, w / 2, h / 2);
            g.setLocalMatrix(m);
            arc.setShader(g);
            c.drawArc(box, -90, Math.max(1.5f, 360 * Math.min(1, value)), false, arc);
        }
        tBig.setTextSize(r * 0.46f);
        tSmall.setTextSize(r * 0.14f);
        c.drawText(big, w / 2, h / 2 + r * 0.12f, tBig);
        c.drawText(small, w / 2, h / 2 + r * 0.42f, tSmall);
    }
}
