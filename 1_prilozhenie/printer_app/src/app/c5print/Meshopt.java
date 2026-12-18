package app.c5print;

/**
 * Распаковка EXT_meshopt_compression (так сжимают GLB Tripo, gltfpack и др.): вершины (кодек версии 0), треугольники
 * (версии 0 и 1), последовательности индексов, фильтры EXPONENTIAL и OCTAHEDRAL. По открытой спецификации meshoptimizer. Без Android.
 */
public final class Meshopt {
    private Meshopt() { }

    /** mode: ATTRIBUTES | TRIANGLES | INDICES; результат — count × stride байт. */
    public static byte[] decode(byte[] src, int off, int len, int count, int stride, String mode, String filter) throws java.io.IOException {
        byte[] out = new byte[count * stride];
        int r;
        switch (mode) {
            case "ATTRIBUTES": r = vertices(out, count, stride, src, off, len); break;
            case "TRIANGLES": r = triangles(out, count, stride, src, off, len); break;
            case "INDICES": r = sequence(out, count, stride, src, off, len); break;
            default: throw new java.io.IOException("неизвестный вид сжатия " + mode);
        }
        if (r != 0) throw new java.io.IOException("сжатые данные модели повреждены (" + mode + ", " + r + ")");
        if ("EXPONENTIAL".equals(filter)) exponential(out, count, stride);
        else if ("OCTAHEDRAL".equals(filter)) octahedral(out, count, stride);
        else if ("QUATERNION".equals(filter)) { /* повороты нам не нужны */ }
        return out;
    }

    // ------------------------------------------------------------------ вершины
    static int blockSize(int vs) { int r = 8192 / vs; r &= ~15; return Math.min(r, 256); }

    static int vertices(byte[] dst, int count, int vs, byte[] d, int off, int len) {
        int end = off + len;
        if (len < 1 + vs) return -2;
        int header = d[off] & 0xFF;
        if ((header & 0xF0) != 0xA0 || (header & 0x0F) > 0) return -1;
        int p = off + 1;
        byte[] last = new byte[vs];
        System.arraycopy(d, end - vs, last, 0, vs);
        int bs = blockSize(vs);
        byte[] buf = new byte[256];
        byte[] tr = new byte[8192];
        for (int vo = 0; vo < count; vo += bs) {
            int n = Math.min(bs, count - vo), aligned = (n + 15) & ~15;
            for (int k = 0; k < vs; k++) {
                int hs = ((n + 15) / 16 + 3) / 4;
                int hdr = p;
                p += hs;
                if (p > end) return -2;
                for (int i = 0; i < aligned; i += 16) {
                    int bits = ((d[hdr + i / 16 / 4] & 0xFF) >> ((i / 16) % 4 * 2)) & 3;
                    p = group(d, p, buf, i, bits);
                    if (p < 0 || p > end) return -2;
                }
                int prev = last[k] & 0xFF;
                for (int i = 0; i < n; i++) {
                    int v = buf[i] & 0xFF;
                    v = ((-(v & 1)) ^ (v >> 1)) & 0xFF;            // unzigzag8
                    v = (v + prev) & 0xFF;
                    tr[i * vs + k] = (byte) v;
                    prev = v;
                }
            }
            System.arraycopy(tr, 0, dst, vo * vs, n * vs);
            System.arraycopy(tr, (n - 1) * vs, last, 0, vs);
        }
        int tail = Math.max(vs, 32);
        return end - p == tail ? 0 : -3;
    }

    /** 16 байт группы: 0 — нули, 1 — по 2 бита, 2 — по 4 бита (максимум = «байт отдельно»), 3 — как есть. */
    static int group(byte[] d, int p, byte[] buf, int at, int bits) {
        switch (bits) {
            case 0: for (int i = 0; i < 16; i++) buf[at + i] = 0; return p;
            case 1: {
                int ext = p + 4;
                for (int b = 0; b < 4; b++) {
                    int by = d[p + b] & 0xFF;
                    for (int s = 0; s < 4; s++) {
                        int e = (by >> (6 - s * 2)) & 3;
                        if (e == 3) buf[at + b * 4 + s] = d[ext++]; else buf[at + b * 4 + s] = (byte) e;
                    }
                }
                return ext;
            }
            case 2: {
                int ext = p + 8;
                for (int b = 0; b < 8; b++) {
                    int by = d[p + b] & 0xFF;
                    for (int s = 0; s < 2; s++) {
                        int e = (by >> (4 - s * 4)) & 15;
                        if (e == 15) buf[at + b * 2 + s] = d[ext++]; else buf[at + b * 2 + s] = (byte) e;
                    }
                }
                return ext;
            }
            default: System.arraycopy(d, p, buf, at, 16); return p + 16;
        }
    }

    // ------------------------------------------------------------------ треугольники
    static void put(byte[] dst, int i, int size, int v) {
        if (size == 2) { dst[i * 2] = (byte) v; dst[i * 2 + 1] = (byte) (v >> 8); }
        else { dst[i * 4] = (byte) v; dst[i * 4 + 1] = (byte) (v >> 8); dst[i * 4 + 2] = (byte) (v >> 16); dst[i * 4 + 3] = (byte) (v >> 24); }
    }

    static int[] pos = new int[1];

    static int vbyte(byte[] d, int[] p) {
        int lead = d[p[0]++] & 0xFF;
        if (lead < 128) return lead;
        int r = lead & 127, sh = 7;
        for (int i = 0; i < 4; i++) {
            int g = d[p[0]++] & 0xFF;
            r |= (g & 127) << sh;
            sh += 7;
            if (g < 128) break;
        }
        return r;
    }

    static int index(byte[] d, int[] p, int last) { int v = vbyte(d, p); return last + ((v >>> 1) ^ -(v & 1)); }

    static int triangles(byte[] dst, int count, int size, byte[] d, int off, int len) {
        if (len < 1 + count / 3 + 16) return -2;
        int h = d[off] & 0xFF;
        if ((h & 0xF0) != 0xE0) return -1;
        int version = h & 0x0F;
        if (version > 1) return -1;
        int[][] ef = new int[16][2];
        int[] vf = new int[16];
        for (int[] e : ef) { e[0] = -1; e[1] = -1; }
        java.util.Arrays.fill(vf, -1);
        int efo = 0, vfo = 0, next = 0, last = 0, fecmax = version >= 1 ? 13 : 15;
        int code = off + 1;
        int[] dp = {code + count / 3};
        int safeEnd = off + len - 16, aux = safeEnd;
        for (int i = 0; i < count; i += 3) {
            if (dp[0] > safeEnd) return -2;
            int ct = d[code++] & 0xFF;
            if (ct < 0xF0) {
                int fe = ct >> 4;
                int a = ef[(efo - 1 - fe) & 15][0], b = ef[(efo - 1 - fe) & 15][1];
                int fec = ct & 15;
                if (fec < fecmax) {
                    int cf = vf[(vfo - 1 - fec) & 15];
                    int c = fec == 0 ? next : cf;
                    int fec0 = fec == 0 ? 1 : 0;
                    next += fec0;
                    put(dst, i, size, a); put(dst, i + 1, size, b); put(dst, i + 2, size, c);
                    vf[vfo] = c; vfo = (vfo + fec0) & 15;
                    ef[efo][0] = c; ef[efo][1] = b; efo = (efo + 1) & 15;
                    ef[efo][0] = a; ef[efo][1] = c; efo = (efo + 1) & 15;
                } else {
                    int c;
                    last = c = fec != 15 ? last + (fec - (fec ^ 3)) : index(d, dp, last);
                    put(dst, i, size, a); put(dst, i + 1, size, b); put(dst, i + 2, size, c);
                    vf[vfo] = c; vfo = (vfo + 1) & 15;
                    ef[efo][0] = c; ef[efo][1] = b; efo = (efo + 1) & 15;
                    ef[efo][0] = a; ef[efo][1] = c; efo = (efo + 1) & 15;
                }
            } else if (ct < 0xFE) {
                int ca = d[aux + (ct & 15)] & 0xFF;
                int feb = ca >> 4, fec = ca & 15;
                int a = next++;
                int bf = vf[(vfo - feb) & 15];
                int b = feb == 0 ? next : bf;
                int feb0 = feb == 0 ? 1 : 0;
                next += feb0;
                int cf = vf[(vfo - fec) & 15];
                int c = fec == 0 ? next : cf;
                int fec0 = fec == 0 ? 1 : 0;
                next += fec0;
                put(dst, i, size, a); put(dst, i + 1, size, b); put(dst, i + 2, size, c);
                vf[vfo] = a; vfo = (vfo + 1) & 15;
                vf[vfo] = b; vfo = (vfo + feb0) & 15;
                vf[vfo] = c; vfo = (vfo + fec0) & 15;
                ef[efo][0] = b; ef[efo][1] = a; efo = (efo + 1) & 15;
                ef[efo][0] = c; ef[efo][1] = b; efo = (efo + 1) & 15;
                ef[efo][0] = a; ef[efo][1] = c; efo = (efo + 1) & 15;
            } else {
                int ca = d[dp[0]++] & 0xFF;
                int fea = ct == 0xFE ? 0 : 15, feb = ca >> 4, fec = ca & 15;
                if (ca == 0) next = 0;
                int a = fea == 0 ? next++ : 0;
                int b = feb == 0 ? next++ : vf[(vfo - feb) & 15];
                int c = fec == 0 ? next++ : vf[(vfo - fec) & 15];
                if (fea == 15) last = a = index(d, dp, last);
                if (feb == 15) last = b = index(d, dp, last);
                if (fec == 15) last = c = index(d, dp, last);
                put(dst, i, size, a); put(dst, i + 1, size, b); put(dst, i + 2, size, c);
                vf[vfo] = a; vfo = (vfo + 1) & 15;
                vf[vfo] = b; vfo = (vfo + ((feb == 0 || feb == 15) ? 1 : 0)) & 15;
                vf[vfo] = c; vfo = (vfo + ((fec == 0 || fec == 15) ? 1 : 0)) & 15;
                ef[efo][0] = b; ef[efo][1] = a; efo = (efo + 1) & 15;
                ef[efo][0] = c; ef[efo][1] = b; efo = (efo + 1) & 15;
                ef[efo][0] = a; ef[efo][1] = c; efo = (efo + 1) & 15;
            }
        }
        return dp[0] == safeEnd ? 0 : -3;
    }

    static int sequence(byte[] dst, int count, int size, byte[] d, int off, int len) {
        if (len < 1 + count + 4) return -2;
        int h = d[off] & 0xFF;
        if ((h & 0xF0) != 0xD0 || (h & 0x0F) > 1) return -1;
        int[] dp = {off + 1};
        int safeEnd = off + len - 4;
        int[] last = new int[2];
        for (int i = 0; i < count; i++) {
            if (dp[0] >= safeEnd) return -2;
            int v = vbyte(d, dp);
            int cur = v & 1;
            v >>>= 1;
            int idx = last[cur] + ((v >>> 1) ^ -(v & 1));
            last[cur] = idx;
            put(dst, i, size, idx);
        }
        return dp[0] == safeEnd ? 0 : -3;
    }

    // ------------------------------------------------------------------ фильтры
    static void exponential(byte[] b, int count, int stride) {
        java.nio.ByteBuffer bb = java.nio.ByteBuffer.wrap(b).order(java.nio.ByteOrder.LITTLE_ENDIAN);
        for (int i = 0; i < count * stride / 4; i++) {
            int v = bb.getInt(i * 4);
            int e = v >> 24, m = (v << 8) >> 8;
            bb.putFloat(i * 4, (float) (m * Math.pow(2, e)));
        }
    }

    static void octahedral(byte[] b, int count, int stride) {
        java.nio.ByteBuffer bb = java.nio.ByteBuffer.wrap(b).order(java.nio.ByteOrder.LITTLE_ENDIAN);
        boolean sixteen = stride == 8;
        for (int i = 0; i < count; i++) {
            int o = i * stride;
            double x, y, one;
            if (sixteen) { x = bb.getShort(o); y = bb.getShort(o + 2); one = bb.getShort(o + 4); }
            else { x = b[o]; y = b[o + 1]; one = b[o + 2]; }
            x /= one; y /= one;
            double z = 1 - Math.abs(x) - Math.abs(y), t = Math.max(-z, 0);
            x -= x >= 0 ? t : -t; y -= y >= 0 ? t : -t;
            double l = Math.sqrt(x * x + y * y + z * z), s = (sixteen ? 32767 : 127) / l;
            if (sixteen) { bb.putShort(o, (short) Math.round(x * s)); bb.putShort(o + 2, (short) Math.round(y * s)); bb.putShort(o + 4, (short) Math.round(z * s)); }
            else { b[o] = (byte) Math.round(x * s); b[o + 1] = (byte) Math.round(y * s); b[o + 2] = (byte) Math.round(z * s); }
        }
    }
}
