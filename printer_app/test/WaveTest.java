import app.c5print.*;
import org.json.JSONObject;
import java.io.File;
import java.nio.file.Files;
public class WaveTest {
    public static void main(String[] a) throws Exception {
        JSONObject pack = new JSONObject(new String(Files.readAllBytes(new File("../assets/slicer/pack.json").toPath()), "UTF-8"));
        Woven.Params p = new Woven.Params();
        p.mode = 5; p.shape = Integer.parseInt(a[1]); p.height = Double.parseDouble(a[2]); p.diameter = Double.parseDouble(a[3]);
        p.slots = new int[]{0, 1, 2, 3};
        Woven.Result r = Woven.make(pack, p, new File(a[0]));
        System.out.printf("витков %d, смен %d, %d мин, %.0f г, K %.2f %s%n", r.turns, r.changes, r.seconds / 60, r.grams, r.kUsed, r.warn);
    }
}
