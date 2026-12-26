"""Лист из 10 видов с номерами: python3 list10.py папка_видов имя выход.jpg"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont
D, nm, out = sys.argv[1:4]; T = [("Витая, как ёлка", "натянутые нити, медный шёлк PLA"), ("Корзина", "плетение, коричневый PETG"), ("Решётка юрты", "красный и золотой PETG"), ("Орнамент «рога»", "вязка, чёрный, золотой, красный PETG"), ("Алмазные грани", "звёздная нить, серый шёлк PLA"), ("Шишка", "чешуя, медный шёлк PLA"), ("Красные бусины", "бисер каплей, красный и золотой PETG"), ("Подарок с бантом", "плетение, красный и золотой PETG"), ("Пенёк с корнями", "волнистая нить, коричневый PETG"), ("Арки и витые колонны", "вязка, золотой PETG")]
f = lambda s, b=True: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if b else ''), s); I = [Image.open('%s/v%d_%s' % (D, i + 1, nm)).convert('RGB') for i in range(10)]; w, h = I[0].size; P = 112; g = 14; o = Image.new('RGB', (2 * w + 3 * g, 5 * (h + P) + 6 * g), 'white'); d = ImageDraw.Draw(o)
for k, im in enumerate(I):
    x, y = g + k % 2 * (w + g), g + k // 2 * (h + P + g); o.paste(im, (x, y)); d.ellipse((x + 18, y + 18, x + 118, y + 118), fill=(200, 24, 36)); t = str(k + 1); b = d.textbbox((0, 0), t, font=f(60)); d.text((x + 68 - (b[0] + b[2]) / 2, y + 68 - (b[1] + b[3]) / 2), t, font=f(60), fill='white'); d.text((x + 6, y + h + 8), T[k][0], font=f(42), fill=(25, 25, 25)); d.text((x + 6, y + h + 62), T[k][1], font=f(30, False), fill=(85, 85, 85))
o.save(out, quality=90); print(o.size)
