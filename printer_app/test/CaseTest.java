import app.c5print.*; import org.json.*; import java.io.*; import java.nio.file.*; import java.util.*;
/** Чехол-«лоток» 74×154×11, стенка 1,8 мм, дно 1,2: TPU обычный / сплошной / с ядром PETG. */
public class CaseTest {
    public static void main(String[] a) throws Exception {
        JSONObject pack=new JSONObject(new String(Files.readAllBytes(new File("../assets/slicer/pack.json").toPath()),"UTF-8"));
        File eng=new File(a[0]);
        double x0=91,y0=51,x1=165,y1=205,t=1.8,h=11;
        MeshIO.Mesh m=SupportTest.box(x0,y0,0,x1,y1,1.2);
        m=SupportTest.join(m,SupportTest.box(x0,y0,0,x0+t,y1,h)); m=SupportTest.join(m,SupportTest.box(x1-t,y0,0,x1,y1,h));
        m=SupportTest.join(m,SupportTest.box(x0,y0,0,x1,y0+t,h)); m=SupportTest.join(m,SupportTest.box(x0,y1-t,0,x1,y1,h));
        String[] nm={"обычно","TPU сплошной","TPU + ядро PETG","Гибрид"};
        for(int c=3;c<4;c++){
            SliceJob.Options o=new SliceJob.Options(); o.mats=new String[]{"PETG","TPU","PETG","PETG"}; o.tpuCase=c;
            List<SliceJob.Part> ps=new ArrayList<>(); ps.add(new SliceJob.Part(m,1));
            SliceJob.Result r=SliceJob.run(eng,pack,o,ps,new File(a[1]+"/c"+c),"c"+c+".gcode",null);
            System.out.printf("%s: %.2f г, %d мин, спинка до z=%.2f%n",nm[c],r.totalGrams,r.seconds/60,SliceJob.hybridZ);
        }
    }
}
