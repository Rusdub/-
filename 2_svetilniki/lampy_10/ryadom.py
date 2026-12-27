"""Картинка владельца и вид по нитям рядом: python3 ryadom.py папка_с_видами выход.png номера..."""
import sys, os
from PIL import Image
import figury
N = [int(q) for q in sys.argv[3:]]; L = Image.open(os.path.dirname(os.path.abspath(__file__)) + '/list_vladelca.jpg').convert('RGB'); o = Image.new('RGB', (len(N) * 610, 1260), 'white')
for i, n in enumerate(N): c = L.crop(figury.FIG[n]()['kus']).resize((500, 600), 3); o.paste(c, (i * 610 + 50, 0)); o.paste(Image.open('%s/v%d.png' % (sys.argv[1], n)).resize((520, 650), 1), (i * 610 + 40, 605))
o.save(sys.argv[2])
