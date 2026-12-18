import app.c5print.*; import org.json.*; import java.io.*; import java.nio.file.*; import java.util.*;
/** Прозрачный PETG: плитка 40×40×3 с кнопкой «прозрачный». */
public class ClearTest {
    public static void main(String[] a) throws Exception {
        JSONObject pack=new JSONObject(new String(Files.readAllBytes(new File("../assets/slicer/pack.json").toPath()),"UTF-8"));
        MeshIO.Mesh t=SupportTest.box(108,108,0,148,148,3);
        SliceJob.Options o=new SliceJob.Options(); o.clear=true;
        List<SliceJob.Part> ps=new ArrayList<>(); ps.add(new SliceJob.Part(t,0));
        SliceJob.Result r=SliceJob.run(new File(a[0]),pack,o,ps,new File(a[1]),"clear.gcode",null);
        System.out.printf("%d мин, %.2f г, файл %s%n",r.seconds/60,r.totalGrams,r.gcode);
    }
}
