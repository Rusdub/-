import sys, numpy as np, karta as k
from multiprocessing import Pool
from PIL import Image
def z(i): return k.storona(0) if i == 0 else k.bok() if i == 1 else k.storona(1)
if __name__ == '__main__':
    with Pool(3) as p: r = p.map(z, range(3))
    Image.fromarray(np.hstack(r)).save(sys.argv[1])
