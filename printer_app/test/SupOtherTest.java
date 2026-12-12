import app.c5print.*; import org.json.*; import java.io.*; import java.nio.file.*; import java.util.*;
/** Опора другим пластиком: Т-деталь PETG (головка 1), опора PLA (головка 3). */
public class SupOtherTest {
    public static void main(String[] a) throws Exception {
        JSONObject pack=new JSONObject(new String(Files.readAllBytes(new File("../assets/slicer/pack.json").toPath()),"UTF-8"));
        MeshIO.Mesh t=SupportTest.join(SupportTest.box(117,122,0,123,128,20), SupportTest.box(108,119,20,148,131,24));
        List<Supports.Region> rs=Supports.find(Collections.singletonList(t),50);
        SliceJob.Options o=new SliceJob.Options(); o.mats=new String[]{"PETG","PETG","PLA","PETG"}; o.supOther=true; o.supExt=2;
        List<SliceJob.Part> ps=new ArrayList<>(); ps.add(new SliceJob.Part(t,0));
        SliceJob.Part sp=new SliceJob.Part(Supports.mesh(rs),2); sp.support=true; ps.add(sp);
        SliceJob.Result r=SliceJob.run(new File(a[0]),pack,o,ps,new File(a[1]),"so.gcode",null);
        System.out.printf("%d мин, всего %.2f г, опоры %.2f г, файл %s%n",r.seconds/60,r.totalGrams,r.supportGrams,r.gcode);
    }
}
