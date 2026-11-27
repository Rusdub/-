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
    ToolTimeline.Now n = t.now(0.5, t.total * 0.5 * 1.3);
    int act = -1; for (int i = 0; i < 4; i++) if (mid[i].active) act = i;
    double soonest = 1e9; for (int i = 0; i < 4; i++) if (n.toUse[i] >= 0) soonest = Math.min(soonest, n.toUse[i]);
    System.out.printf(Locale.ROOT, "    сейчас сопло %d, после смены %.0f с, до смены %.0f с, k=%.2f; рабочие температуры файла %s%n", n.active + 1, n.sinceChange, n.toChange, n.k, Arrays.toString(t.temp));
    check(n.active == act && Math.abs(n.toChange - soonest) < 1e-6 && Math.abs(n.k - 1.3) < 0.05, "умный режим: активное сопло, время до смены (с поправкой на реальную скорость)");
    check(t.temp[0] >= 170, "рабочая температура сопел прочитана из файла");
    System.out.println(fails == 0 ? "ВСЁ ХОРОШО" : "ОШИБОК: " + fails);
  }
}
