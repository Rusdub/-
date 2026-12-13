import app.c5print.*; import org.json.*; import java.io.*; import java.nio.file.*; import java.util.*;
public class BumpTest {
    public static void main(String[] a) throws Exception {
        JSONObject pack=new JSONObject(new String(Files.readAllBytes(new File("../assets/slicer/pack.json").toPath()),"UTF-8"));
        List<MeshIO.Mesh> ms=MeshIO.read3mf(new File(a[1]));
        MeshIO.Mesh m=ms.get(0); for(int i=1;i<ms.size();i++) m=SupportTest.join(m,ms.get(i));
        double[] mn={1e9,1e9,1e9},mx={-1e9,-1e9,-1e9};
        for(int i=0;i<m.v.length;i++){mn[i%3]=Math.min(mn[i%3],m.v[i]);mx[i%3]=Math.max(mx[i%3],m.v[i]);}
        System.out.printf("размер %.1f x %.1f x %.1f%n",mx[0]-mn[0],mx[1]-mn[1],mx[2]-mn[2]);
        for(int i=0;i<m.v.length;i+=3){m.v[i]+=128-(mn[0]+mx[0])/2;m.v[i+1]+=128-(mn[1]+mx[1])/2;m.v[i+2]-=mn[2];}
        SliceJob.Options o=new SliceJob.Options(); o.mats=new String[]{"PETG","TPU","PETG","PETG"}; o.tpuCase=2;
        List<SliceJob.Part> ps=new ArrayList<>(); ps.add(new SliceJob.Part(m,1));
        SliceJob.Result r=SliceJob.run(new File(a[0]),pack,o,ps,new File(a[2]),"bump.gcode",null);
        System.out.printf("%.2f г, %d мин%n",r.totalGrams,r.seconds/60);
    }
}
