"""Лист: картинка владельца, моя сумка в том же ракурсе и вполоборота. python3 list_zv.py картинка.png папка_кадров выход.jpg"""
import sys
from PIL import Image, ImageDraw, ImageFont
a = sys.argv; H = 1280; Q = [(a[1], 'Твоя картинка'), (a[2] + '/v_p.png', 'Моя: спереди и сзади одинаково'), (a[2] + '/v_o.png', 'Моя: сбоку')]; ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 40); I = []
for f, t in Q:
    m = Image.open(f).convert('RGB'); m = m.resize((round(m.width * H / m.height), H), Image.LANCZOS); d = ImageDraw.Draw(m); b = d.textbbox((24, 22), t, font=ft); d.rounded_rectangle((b[0] - 14, b[1] - 10, b[2] + 14, b[3] + 12), 10, fill='white'); d.text((24, 22), t, font=ft, fill=(25, 25, 28)); I.append(m)
o = Image.new('RGB', (sum(m.width for m in I) + 24, H), 'white'); x = 0
for m in I: o.paste(m, (x, 0)); x += m.width + 12
o.save(a[3], quality=92); print(o.size)
