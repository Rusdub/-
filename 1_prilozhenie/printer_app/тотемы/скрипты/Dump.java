import app.c5print.*; import java.io.*; import java.nio.*; import java.util.*;
public class Dump { public static void main(String[] a) throws Exception {
  File f = new File(a[0]); List<MeshIO.Mesh> ms = MeshIO.read(f, f.getName());
  try (DataOutputStream o = new DataOutputStream(new BufferedOutputStream(new FileOutputStream(a[1])))) {
    o.writeInt(ms.size());
    for (MeshIO.Mesh m : ms) {
      o.writeInt(m.v.length); for (float x : m.v) o.writeFloat(x);
      o.writeInt(m.t.length); for (int x : m.t) o.writeInt(x);
      int n = m.tc == null ? 0 : m.tc.length; o.writeInt(n); for (int i = 0; i < n; i++) o.writeInt(m.tc[i]);
      o.writeInt(m.color);
      System.out.println("mesh v=" + m.v.length / 3 + " t=" + m.t.length / 3 + " tc=" + n);
    }
  }
}}
