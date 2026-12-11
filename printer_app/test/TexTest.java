import app.c5print.*;
import org.json.JSONObject;
import java.io.File;
import java.nio.file.Files;
import java.util.*;
public class TexTest {
    public static void main(String[] a) throws Exception {
        JSONObject pack = new JSONObject(new String(Files.readAllBytes(new File("../assets/slicer/pack.json").toPath()), "UTF-8"));
        File work = Files.createTempDirectory("ram").toFile();
        List<MeshIO.Mesh> ms = MeshIO.read(new File(a[1]), new File(a[1]).getName());
        System.out.println("частей " + ms.size());
        SliceJob.arrange(ms, 5);
        ColorPlan p = ColorPlan.build(ms);
        for (ColorPlan.Group g : p.groups) System.out.printf("головка %d #%06X %.0f%%%n", g.ext + 1, g.rgb & 0xFFFFFF, g.amount / p.total * 100);
        List<SliceJob.Part> parts = p.sliceParts(ms);
        for (SliceJob.Part q : parts) System.out.println(" часть ext " + q.extruder + " cutting " + q.cutting + " тр " + q.mesh.tris());
        SliceJob.Options o = new SliceJob.Options(); o.texSize = Integer.parseInt(a[3]); for (ColorPlan.Group g : p.groups) { int c = g.rgb & 0xFFFFFF; int R = c >> 16, G = (c >> 8) & 255, Bl = c & 255; o.texSlot[g.ext] = System.getProperty("tex") != null ? System.getProperty("tex") : (R > 200 && G > 200 && Bl > 200 ? "beads" : (R > 200 && G > 150) ? null : "knit"); System.out.println("узор головка " + (g.ext + 1) + " " + o.texSlot[g.ext]); }
        SliceJob.Result r = SliceJob.run(new File(a[0]), pack, o, parts, work, "ram.gcode", null);
        System.out.printf("печать %d мин, %.1f г%n", r.seconds / 60, r.totalGrams);
        Files.copy(r.gcode.toPath(), new File(a[2]).toPath(), java.nio.file.StandardCopyOption.REPLACE_EXISTING);
    }
}
