import app.c5print.*; import org.json.*; import java.io.*; import java.nio.file.*; import java.util.*;
/** Аудит кнопок настоящей нарезкой: кубик 40×40×12 (или стол на ножке для опор). args: движок папка имя */
public class SliceAudit {
    public static void main(String[] a) throws Exception {
        JSONObject pack=new JSONObject(new String(Files.readAllBytes(new File("../assets/slicer/pack.json").toPath()),"UTF-8"));
        String n=a[2]; SliceJob.Options o=new SliceJob.Options(); int two=-1; boolean table=false;
        for(String w:n.split("\\+")) switch(w) {
            case "base": break; case "clear": o.clear=true; break; case "two": two=1; break; case "touch": two=2; break; case "lock": o.lock=true; break; case "mix": o.mats[1]="PLA"; break;
            case "tpu1": case "tpu2": case "tpu3": o.tpuCase=w.charAt(3)-'0'; o.mats[0]="TPU"; break;
            case "light1": case "light2": o.light=w.charAt(5)-'0'; break; case "fabric": o.fabric=0.5; break;
            case "outer": case "strong": case "thin": case "solid": o.shell=w; break;
            case "slow": o.slowSmall=true; break; case "fast": o.fast=true; break; case "tb8": o.topBottom=8; break;
            case "w4": o.walls=4; break; case "i50": o.infill=50; break; case "i100": o.infill=100; break; case "i0": o.infill=0; break;
            case "gyroid": o.pattern=w; break; case "lightning": o.pattern=w; break; case "spiral": o.spiral=true; break;
            case "tree": case "normal": o.support=w; table=true; break; case "table": table=true; break; case "pla": Arrays.fill(o.mats,"PLA"); break;
            case "brim": o.adhesion=w; break; case "beads": case "knit": o.tex=w; break; case "random": o.seam=w; break;
            default: throw new Exception(w); }
        List<SliceJob.Part> ps=new ArrayList<>();
        if(table){ ps.add(new SliceJob.Part(SupportTest.box(123,123,0,133,133,15.1),0)); ps.add(new SliceJob.Part(SupportTest.box(108,108,15,148,148,18),0)); }
        else ps.add(new SliceJob.Part(SupportTest.box(108,108,0,148,148,12),0));
        if(two==2) ps.add(new SliceJob.Part(SupportTest.box(68,108,0,108,148,12),1)); else if(two>=0) ps.add(new SliceJob.Part(SupportTest.box(60,108,0,80,128,12),two));
        SliceJob.Result r=SliceJob.run(new File(a[0]),pack,o,ps,new File(a[1]),"o.gcode",null);
        System.out.printf("%s\t%d\t%.2f\t%s%n",n,r.seconds,r.totalGrams,r.note);
    }
}
