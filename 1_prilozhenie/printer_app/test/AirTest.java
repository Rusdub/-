import app.c5print.*; import org.json.*; import java.io.*; import java.nio.file.*; import java.util.*;
/** Печать по воздуху: мост 30 мм между столбиками, мост 60 мм, балкон одним краем, деталь в воздухе. */
public class AirTest {
    public static void main(String[] a) throws Exception {
        JSONObject pack=new JSONObject(new String(Files.readAllBytes(new File("../assets/slicer/pack.json").toPath()),"UTF-8"));
        String[] names={"мост 30 мм","мост 60 мм","балкон","в воздухе"};
        MeshIO.Mesh[] ms={
            SupportTest.join(SupportTest.join(SupportTest.box(100,120,0,106,130,20),SupportTest.box(136,120,0,142,130,20)),SupportTest.box(100,120,20,142,130,23)),
            SupportTest.join(SupportTest.join(SupportTest.box(90,120,0,96,130,20),SupportTest.box(156,120,0,162,130,20)),SupportTest.box(90,120,20,162,130,23)),
            SupportTest.join(SupportTest.box(100,120,0,106,130,20),SupportTest.box(100,120,20,130,130,23)),
            SupportTest.join(SupportTest.box(100,120,0,110,130,5),SupportTest.box(120,120,15,130,130,20))};
        for(int i=0;i<ms.length;i++){ System.out.println("== "+names[i]);
            for(Supports.Region r: Supports.find(Collections.singletonList(ms[i]),50)) System.out.println("  "+r.label()+" air="+r.air+" keep="+r.keep); }
        SliceJob.Options o=new SliceJob.Options();
        List<SliceJob.Part> ps=new ArrayList<>(); ps.add(new SliceJob.Part(ms[0],0));
        SliceJob.Result r0=SliceJob.run(new File(a[0]),pack,o,ps,new File(a[1]),"air.gcode",null);
        System.out.printf("нарезка моста 30 мм: %d мин, %.2f г, файл %s%n",r0.seconds/60,r0.totalGrams,r0.gcode);
    }
}
