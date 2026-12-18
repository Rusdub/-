import app.c5print.*;
import java.io.File;
public class RimTest {
    public static void main(String[] a) throws Exception {
        java.util.List<Double> zs = Resume.layerZ(new File(a[0]));
        int L = Integer.parseInt(a[2]);
        double z = zs.get(L - 1);
        double sec = Resume.rim(new File(a[0]), new File(a[1]), z, 4);
        System.out.printf("layers %d, z %.2f, rim %.0f s%n", zs.size(), z, sec);
    }
}
