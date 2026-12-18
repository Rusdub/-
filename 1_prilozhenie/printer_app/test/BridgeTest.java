import app.c5print.*; import org.json.*; import java.io.*; import java.nio.file.*; import java.util.*;
/** Тест «печать по воздуху»: мосты 10, 20, 30, 40 мм на общей плите, одна деталь. */
public class BridgeTest {
    public static void main(String[] a) throws Exception {
        JSONObject pack=new JSONObject(new String(Files.readAllBytes(new File("../assets/slicer/pack.json").toPath()),"UTF-8"));
        int[] spans={10,20,30,40};
        double X0=104, Y0=101, H=10, T=1.2;
        MeshIO.Mesh m=SupportTest.box(X0-2,Y0-2,0,X0+6+40+6+2,Y0+4*12-6+2,1);           // плита 1 мм
        for(int i=0;i<4;i++){ double y=Y0+i*12, xr=X0+6+spans[i];
            m=SupportTest.join(m,SupportTest.box(X0,y,0,X0+6,y+6,1+H));                   // левый столбик
            m=SupportTest.join(m,SupportTest.box(xr,y,0,xr+6,y+6,1+H));                   // правый столбик
            m=SupportTest.join(m,SupportTest.box(X0+6,y,1+H,xr,y+6,1+H+T)); m=SupportTest.join(m,SupportTest.box(X0,y,1+H,X0+6,y+6,1+H+T)); m=SupportTest.join(m,SupportTest.box(xr,y,1+H,xr+6,y+6,1+H+T)); }             // мост
        MeshIO.writeStl(m,new File(a[2]));
        for(Supports.Region r: Supports.find(Collections.singletonList(m),50)) System.out.println("  "+r.label()+" air="+r.air);
        SliceJob.Options o=new SliceJob.Options();
        List<SliceJob.Part> ps=new ArrayList<>(); ps.add(new SliceJob.Part(m,0));
        SliceJob.Result r0=SliceJob.run(new File(a[0]),pack,o,ps,new File(a[1]),"test_most.gcode",null);
        System.out.printf("нарезка: %d мин, %.2f г, файл %s%n",r0.seconds/60,r0.totalGrams,r0.gcode);
    }
}
