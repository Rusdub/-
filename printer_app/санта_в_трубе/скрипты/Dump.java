import app.c5print.*;
import java.io.*;
import java.nio.*;
import java.util.*;
public class Dump {
  public static void main(String[] a) throws Exception {
    List<MeshIO.Mesh> ms = MeshIO.read(new File(a[0]), "x.glb");
    try (DataOutputStream o = new DataOutputStream(new BufferedOutputStream(new FileOutputStream(a[1]), 1 << 20))) {
      o.writeInt(ms.size());
      for (MeshIO.Mesh m : ms) {
        o.writeInt(m.v.length / 3); o.writeInt(m.tris());
        ByteBuffer b = ByteBuffer.allocate(m.v.length * 4).order(ByteOrder.LITTLE_ENDIAN); for (float f : m.v) b.putFloat(f); o.write(b.array());
        b = ByteBuffer.allocate(m.t.length * 4).order(ByteOrder.LITTLE_ENDIAN); for (int i : m.t) b.putInt(i); o.write(b.array());
        b = ByteBuffer.allocate(m.tris() * 4).order(ByteOrder.LITTLE_ENDIAN); for (int i = 0; i < m.tris(); i++) b.putInt(m.tc == null ? 0 : m.tc[i]); o.write(b.array());
        System.out.println(m.name + " v=" + m.v.length / 3 + " t=" + m.tris() + " bounds=" + Arrays.toString(m.bounds()));
      }
    }
  }
}
