import app.c5print.*; import org.json.*; import java.io.*; import java.nio.file.*; import java.util.*;
/** Опоры по выбору и башня по размеру: Т-образная деталь (полка 30×10 на стойке) и мелкая двухцветная фигурка. */
public class SupportTest {
    static MeshIO.Mesh box(double x0,double y0,double z0,double x1,double y1,double z1){
        MeshIO.Mesh m=new MeshIO.Mesh(); m.v=new float[]{(float)x0,(float)y0,(float)z0,(float)x1,(float)y0,(float)z0,(float)x1,(float)y1,(float)z0,(float)x0,(float)y1,(float)z0,(float)x0,(float)y0,(float)z1,(float)x1,(float)y0,(float)z1,(float)x1,(float)y1,(float)z1,(float)x0,(float)y1,(float)z1};
        m.t=new int[]{0,2,1,0,3,2,4,5,6,4,6,7,0,1,5,0,5,4,1,2,6,1,6,5,2,3,7,2,7,6,3,0,4,3,4,7}; return m; }
    static MeshIO.Mesh join(MeshIO.Mesh a, MeshIO.Mesh b){ MeshIO.Mesh m=new MeshIO.Mesh(); m.v=Arrays.copyOf(a.v,a.v.length+b.v.length); System.arraycopy(b.v,0,m.v,a.v.length,b.v.length);
        m.t=Arrays.copyOf(a.t,a.t.length+b.t.length); int o=a.v.length/3; for(int i=0;i<b.t.length;i++) m.t[a.t.length+i]=b.t[i]+o; return m; }
    public static void main(String[] a) throws Exception {
        JSONObject pack=new JSONObject(new String(Files.readAllBytes(new File("../assets/slicer/pack.json").toPath()),"UTF-8"));
        File eng=new File(a[0]);
        // Т: стойка 6×6×20, полка 40×12×4 на высоте 20
        MeshIO.Mesh t=join(box(117,122,0,123,128,20), box(108,119,20,148,131,24));
        List<Supports.Region> rs=Supports.find(Collections.singletonList(t),50);
        for(Supports.Region r: rs) System.out.println(r.label()+" keep="+r.keep);
        SliceJob.Options o=new SliceJob.Options();
        List<SliceJob.Part> ps=new ArrayList<>(); ps.add(new SliceJob.Part(t,0));
        SliceJob.Result r0=SliceJob.run(eng,pack,o,ps,new File(a[1]+"/s0"),"s0.gcode",null);
        System.out.printf("без опор: %.2f г, опоры %.2f г%n",r0.totalGrams,r0.supportGrams);
        SliceJob.Part sp=new SliceJob.Part(Supports.mesh(rs),0); sp.support=true; ps.add(sp);
        SliceJob.Result r1=SliceJob.run(eng,pack,o,ps,new File(a[1]+"/s1"),"s1.gcode",null);
        System.out.printf("с опорами: %.2f г, опоры %.2f г (оценка %.2f г), %d мин%n",r1.totalGrams,r1.supportGrams,Supports.grams(rs),r1.seconds/60);
        // мелкая двухцветная фигурка 20×20×15
        List<SliceJob.Part> p2=new ArrayList<>(); p2.add(new SliceJob.Part(box(110,110,0,130,130,15),0)); p2.add(new SliceJob.Part(box(112,112,15,128,128,25),1));
        SliceJob.Result r2=SliceJob.run(eng,pack,o,p2,new File(a[1]+"/s2"),"s2.gcode",null);
        System.out.printf("мелкая: башня %.0f мм, %.2f г из %.2f г, %d мин%n",o.towerSize,r2.towerGrams,r2.totalGrams,r2.seconds/60);
    }
}
