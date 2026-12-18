import app.c5print.*; import org.json.*; import java.io.*; import java.nio.file.*; import java.util.*;
/** Опора-мостики: Т-деталь (полка 40×12 на стойке), опора обычная / редко / средне / часто. */
public class BridgeSupTest {
    public static void main(String[] a) throws Exception {
        JSONObject pack=new JSONObject(new String(Files.readAllBytes(new File("../assets/slicer/pack.json").toPath()),"UTF-8"));
        File eng=new File(a[0]);
        MeshIO.Mesh t=SupportTest.join(SupportTest.box(117,122,0,123,128,20), SupportTest.box(98,112,20,158,138,24));
        List<Supports.Region> rs=Supports.find(Collections.singletonList(t),50);
        String[] nm={"обычная","редко","средне","часто"};
        for(int b=0;b<4;b++){
            SliceJob.Options o=new SliceJob.Options(); o.supBridge=b; if(a.length>2) o.mats=new String[]{a[2],a[2],a[2],a[2]};
            List<SliceJob.Part> ps=new ArrayList<>(); ps.add(new SliceJob.Part(t,0));
            SliceJob.Part sp=new SliceJob.Part(Supports.mesh(rs),0); sp.support=true; ps.add(sp);
            SliceJob.Result r=SliceJob.run(eng,pack,o,ps,new File(a[1]+"/b"+b),"b"+b+".gcode",null);
            System.out.printf("%s: всего %.2f г, опора %.2f г, %d мин%n",nm[b],r.totalGrams,r.supportGrams,r.seconds/60);
        }
    }
}
