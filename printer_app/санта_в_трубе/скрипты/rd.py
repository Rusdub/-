import struct, numpy as np
def read(p):
    b = open(p, 'rb').read(); n, = struct.unpack('>i', b[:4]); o = 4; out = []
    for _ in range(n):
        nv, nt = struct.unpack('>ii', b[o:o + 8]); o += 8
        v = np.frombuffer(b, '<f4', nv * 3, o).reshape(-1, 3).astype(float); o += nv * 12
        t = np.frombuffer(b, '<i4', nt * 3, o).reshape(-1, 3).astype(np.int64); o += nt * 12
        c = np.frombuffer(b, '<i4', nt, o).astype(np.int64) & 0xFFFFFF; o += nt * 4
        out.append((v, t, c))
    return out
