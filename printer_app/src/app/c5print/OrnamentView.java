package app.c5print;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.view.View;

/** Бордюр из қошқар мүйіз (рога вверх и вниз по очереди) между двумя линиями — для стиля «Ою». */
public class OrnamentView extends View {
    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);

    public OrnamentView(Context c, int color) {
        super(c);
        p.setColor(color);
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeCap(Paint.Cap.ROUND);
        p.setStrokeWidth(1.6f * getResources().getDisplayMetrics().density);
    }

    @Override protected void onDraw(Canvas c) {
        float w = getWidth(), h = getHeight(), d = getResources().getDisplayMetrics().density;
        c.drawLine(0, d, w, d, p);
        c.drawLine(0, h - d, w, h - d, p);
        float step = 26 * d;
        int n = (int) (w / step) + 1;
        for (int i = 0; i < n; i++) {
            float x = step / 2 + i * step;
            boolean up = i % 2 == 0;
            float y0 = up ? h - 4 * d : 4 * d, s = up ? -d : d;
            Path q = new Path();
            q.moveTo(x, y0);
            q.lineTo(x, y0 + 6 * s);
            q.cubicTo(x, y0 + 12 * s, x + 7 * d, y0 + 14 * s, x + 9 * d, y0 + 9 * s);
            q.cubicTo(x + 11 * d, y0 + 4 * s, x + 6 * d, y0 + 2 * s, x + 5 * d, y0 + 5 * s);
            q.moveTo(x, y0 + 6 * s);
            q.cubicTo(x, y0 + 12 * s, x - 7 * d, y0 + 14 * s, x - 9 * d, y0 + 9 * s);
            q.cubicTo(x - 11 * d, y0 + 4 * s, x - 6 * d, y0 + 2 * s, x - 5 * d, y0 + 5 * s);
            c.drawPath(q, p);
        }
    }
}
