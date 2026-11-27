package app.c5print;
import java.io.File;
import java.util.*;
public class ToolTimelineTest {
  static int fails = 0;
  static void check(boolean ok, String w) { System.out.println((ok ? "  ✓ " : "  ✗ ") + w); if (!ok) fails++; }
  public static void main(String[] a) throws Exception {
    File g = new File(a[0]);
    long t0 = System.currentTimeMillis();
    ToolTimeline t = ToolTimeline.build(g);
    System.out.printf(Locale.ROOT, "    включений сопел: %d, время файла %.0f мин, разбор %d мс%n", t.off.length, t.total / 60, System.currentTimeMillis() - t0);
    check(t.off.length > 2, "смены сопел найдены");
    boolean mono = true; for (int i = 1; i < t.time.length; i++) if (t.time[i] < t.time[i - 1] - 0.01) mono = false;
    check(mono && t.time[t.time.length - 1] <= t.total + 1, "время включений идёт по порядку");
    ToolTimeline.Info[] mid = t.at(0.5, t.total * 0.5 * 1.3);   // печать идёт на 30% медленнее расчёта
    int sumDone = 0, sumLeft = 0, active = 0;
    for (int i = 0; i < 4; i++) { ToolTimeline.Info x = mid[i]; if (!x.used) continue; sumDone += x.done; sumLeft += x.left; if (x.active) active++;
      System.out.printf(Locale.ROOT, "    сопло %d: включалось %d, осталось %d, %s%n", i + 1, x.done, x.left, x.active ? "печатает сейчас" : x.nextMin < 0 ? "больше не нужно" : "через " + ToolTimeline.inText(x.nextMin)); }
    check(sumDone + sumLeft == t.off.length && active == 1, "на середине: сумма = все включения, печатает одно сопло");
    ToolTimeline.Info[] end = t.at(1.0, t.total);
    int left = 0; for (ToolTimeline.Info x : end) left += x.left;
    check(left == 0, "в конце осталось 0 включений");
    // через сколько минут: следующее включение после середины, с подгонкой под реальную скорость
    double minNext = 1e9; for (ToolTimeline.Info x : mid) if (x.used && !x.active && x.nextMin >= 0) minNext = Math.min(minNext, x.nextMin);
    check(minNext < 1e9 && minNext >= 0, "время до следующего включения посчитано");
    System.out.println(fails == 0 ? "ВСЁ ХОРОШО" : "ОШИБОК: " + fails);
  }
}
