"""Вид рядом с картинкой владельца: python3 ryadom.py рельеф.npz выход.png"""
import sys, numpy as np, vid_bystro as v
from PIL import Image
S = '/tmp/claude-0/s/129253375569/scratchpad/zem/'; D = dict(np.load(sys.argv[1])); A = [v.vid(D, q, 8, 5.2, 1100, 900) for q in (-90, 90)] + [v.vid(D, 0, 8, 5.2, 560, 900)]
f1 = Image.open(S + 'f1.png').crop((20, 600, 1340, 1520)).resize((1100, 767)); f2 = Image.open(S + 'f2.png').crop((20, 580, 1340, 1500)).resize((1100, 767))
o = Image.new('RGB', (2220 + 570, 900 + 777), 'white'); o.paste(A[0], (0, 0)); o.paste(A[1], (1110, 0)); o.paste(A[2], (2220, 0)); o.paste(f1, (0, 910)); o.paste(f2, (1110, 910)); o.save(sys.argv[2])
