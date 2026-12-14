import app.c5print.*; import org.json.*; import java.io.*; import java.nio.file.*; import java.util.*;
/** «Облегчить»: та же модель без и с рёбрами. */
public class LightTest {
    public static void main(String[] a) throws Exception {
        JSONObject pack=new JSONObject(new String(Files.readAllBytes(new File("../assets/slicer/pack.json").toPath()),"UTF-8"));
        File eng=new File(a[0]);
        List<MeshIO.Mesh> ms=MeshIO.read3mf(new File(a[1]));
        for(int L: new int[]{0,1}){
            SliceJob.Options o=new SliceJob.Options(); o.mats=new String[]{"PETG","PETG","PETG","PETG"}; o.light=L;
            List<SliceJob.Part> ps=new ArrayList<>();
            for(MeshIO.Mesh m: ms){ MeshIO.Mesh c=new MeshIO.Mesh(); c.v=m.v.clone(); c.t=m.t;
                for(int i=0;i<c.v.length;i+=3){ c.v[i]+=128; c.v[i+1]+=128; }
                Integer e=m.extOf==null?null:m.extOf.get(m.tc!=null&&m.tc.length>0?m.tc[0]:m.color); ps.add(new SliceJob.Part(c,e==null?0:e-1)); }
            SliceJob.Result r=SliceJob.run(eng,pack,o,ps,new File(a[2]+"/l"+L),"l"+L+".gcode",null);
            System.out.printf("облегчить=%d: %.1f г (%.1f/%.1f/%.1f/%.1f), %d ч %d мин%n",L,r.totalGrams,r.grams[0],r.grams[1],r.grams[2],r.grams[3],r.seconds/3600,r.seconds%3600/60);
        }
    }
}
