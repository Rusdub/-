import app.c5print.*;
import org.json.JSONObject;
import java.io.File;
import java.nio.file.Files;
/** Шар художественной печатью: режим, порядок слотов (первый — фон), диаметр. */
public class VaseGen {
    public static void main(String[] a) throws Exception {
        JSONObject pack = new JSONObject(new String(Files.readAllBytes(new File("../assets/slicer/pack.json").toPath()), "UTF-8"));
        Woven.Params p = new Woven.Params();
        p.mode = Integer.parseInt(a[1]); p.shape = Integer.parseInt(a[4]); p.diameter = Double.parseDouble(a[3]); p.height = Double.parseDouble(a[5]); if (a.length > 6) p.starBeads = Integer.parseInt(a[6]); if (a.length > 7) p.smoothIn = a[7].equals("1");
        String[] s = a[2].split(","); p.slots = new int[s.length]; for (int i = 0; i < s.length; i++) p.slots[i] = Integer.parseInt(s[i]);
        p.slot = p.slots[0];
        p.cols = new String[]{"#F5C81E", "#D21E28", "#1E963C", "#7832AA"}; p.color = p.cols[p.slot];
        Woven.Result r = Woven.make(pack, p, new File(a[0]));
        System.out.printf("%d мин %.1f г смен %d%n", r.seconds / 60, r.grams, r.changes);
    }
}
