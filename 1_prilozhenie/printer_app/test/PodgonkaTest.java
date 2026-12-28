import app.c5print.*;
import java.io.File;
import java.util.*;
/** java PodgonkaTest вход выход 3142 PETG [PETG PETG PETG] — цифры: куда переехали слоты 1–4 (0 — не занят). */
public class PodgonkaTest {
    public static void main(String[] x) throws Exception {
        File in = new File(x[0]), out = new File(x[1]); SliceInfo s = SliceInfo.read(in, in.getName()); int[] m = new int[4]; String[] t = new String[4];
        for (int i = 0; i < 4; i++) { m[i] = x[2].charAt(i) - '1'; t[i] = x.length > 4 ? x[3 + i] : x[3]; }
        Podgonka.sdelat(in, out, s, m, t); SliceInfo q = SliceInfo.read(out, out.getName()); StringBuilder b = new StringBuilder();
        for (SliceInfo.Filament f : q.filaments) b.append(f.id).append(' ').append(f.type).append(' ').append(f.grams).append(" | "); System.out.println(b + "итого " + q.grams + " сек " + q.seconds);
    }
}
