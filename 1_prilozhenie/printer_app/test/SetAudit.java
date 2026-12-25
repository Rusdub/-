import app.c5print.*; import org.json.*; import java.io.*; import java.nio.file.*; import java.util.*;
/** Аудит кнопок: каждая настройка, которую меняет кнопка, должна (1) быть известна движку, (2) не перекрываться профилем головки. */
public class SetAudit {
    interface Set_ { void on(SliceJob.Options o); }
    static Map<String,Object> diff(JSONObject a, JSONObject b) throws Exception { Map<String,Object> r=new TreeMap<>(); for(String k:b.keySet()) if(!a.has(k)||!String.valueOf(a.get(k)).equals(String.valueOf(b.get(k)))) r.put(k,b.get(k)); return r; }
    public static void main(String[] a) throws Exception {
        JSONObject pack=new JSONObject(new String(Files.readAllBytes(new File("../assets/slicer/pack.json").toPath()),"UTF-8"));
        Set<String> keys=new HashSet<>(Files.readAllLines(new File(a[0]).toPath()));
        Map<String,Set_> T=new LinkedHashMap<>();
        T.put("clear",o->o.clear=true); T.put("clear+multi",o->{o.clear=true;}); T.put("tpu1",o->{o.tpuCase=1;o.mats[0]="TPU";}); T.put("tpu2",o->{o.tpuCase=2;o.mats[0]="TPU";}); T.put("tpu3",o->{o.tpuCase=3;o.mats[0]="TPU";});
        T.put("light1",o->o.light=1); T.put("light2",o->o.light=2); T.put("fabric",o->o.fabric=0.5);
        for(String s:new String[]{"outer","strong","thin","solid"}) T.put("shell-"+s,o->o.shell=s);
        T.put("topBottom8",o->o.topBottom=8); T.put("walls4",o->o.walls=4); T.put("infill50",o->o.infill=50); T.put("gyroid",o->o.pattern="gyroid"); T.put("infill100",o->o.infill=100); T.put("infill0",o->o.infill=0);
        T.put("supparts",o->o.supportParts=true); T.put("supbridge2",o->{o.supportParts=true;o.supBridge=2;}); T.put("supother",o->{o.supportParts=true;o.supOther=true;o.supExt=1;});
        T.put("slow",o->o.slowSmall=true); T.put("fast",o->o.fast=true); T.put("fast+infill50",o->{o.infill=50;o.fast=true;}); T.put("spiral",o->o.spiral=true);
        T.put("tex-beads",o->o.tex="beads"); T.put("seam",o->o.seam="random"); T.put("multi",o->{}); T.put("lock+multi",o->o.lock=true);
        for(String s:new String[]{"normal","tree","buildplate","everywhere"}) T.put("support-"+s,o->o.support=s);
        for(String s:new String[]{"brim","raft","none"}) T.put("adh-"+s,o->o.adhesion=s);
        for(Map.Entry<String,Set_> t:T.entrySet()) {
            String n=t.getKey(); int[] u=n.contains("multi")||n.startsWith("tpu2")||n.startsWith("tpu3")||n.equals("supother")?new int[]{0,1}:new int[]{0};
            SliceJob.Options b=new SliceJob.Options(), o=new SliceJob.Options(); t.getValue().on(o); if(n.startsWith("tpu")) b.mats[0]="TPU";
            boolean cb=n.equals("multi")?false:u.length>1; int[] ub=n.equals("multi")?new int[]{0}:u;
            JSONObject g0=SliceJob.compose(pack,b,ub), g=SliceJob.compose(pack,o,u), x0=SliceJob.extruder(pack,b,0,cb), x=SliceJob.extruder(pack,o,0,u.length>1||o.slowSmall);
            SliceJob.toHead(pack,b,ub,g0,x0,0); SliceJob.toHead(pack,o,u,g,x,0);
            Map<String,Object> dg=diff(g0,g), dx=diff(x0,x); System.out.println("== "+n+" ("+dg.size()+"+"+dx.size()+")"+(dg.isEmpty()&&dx.isEmpty()?"  НИЧЕГО НЕ МЕНЯЕТ":""));
            for(Map.Entry<String,Object> e:dg.entrySet()) { String k=e.getKey(); if(k.startsWith("machine_")) continue;
                if(!keys.contains(k)) System.out.println("   движок не знает: "+k+"="+e.getValue());
                else if(x.has(k)&&!(x.get(k) instanceof Number&&e.getValue() instanceof Number?((Number)x.get(k)).doubleValue()==((Number)e.getValue()).doubleValue():String.valueOf(x.get(k)).equals(String.valueOf(e.getValue())))&&!(o.supportParts&&k.startsWith("support_"))) System.out.println("   ПЕРЕКРЫТО: "+k+" кнопка "+e.getValue()+" / головка "+x.get(k)); }
            for(String k:dx.keySet()) if(!keys.contains(k)&&!k.startsWith("machine_")) System.out.println("   движок не знает (головка): "+k+"="+dx.get(k));
        }
    }
}
