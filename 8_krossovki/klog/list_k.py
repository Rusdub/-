"""Моя пара рядом с картинкой владельца: python3 list_k.py вид.png выход.jpg"""
import sys
from PIL import Image, ImageDraw, ImageFont
R = Image.open('/root/.claude/uploads/ad066143-3e20-5ec4-8667-cc54b6dff996/adf231bb-image.jpg').convert('RGB'); M = Image.open(sys.argv[1]).convert('RGB'); H = 1000; ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34)
L = [(R.crop((100, 60, 1052, 800)), 'Твоя картинка'), (M.crop(tuple(int(q * M.width / 1152) for q in (170, 85, 1000, 830))), 'Моя модель, цвета твоего TPU')]; L = [(i.resize((int(i.width * H / i.height), H), Image.LANCZOS), t) for i, t in L]
o = Image.new('RGB', (sum(i.width for i, _ in L) + 10, H + 56), 'white'); d = ImageDraw.Draw(o); x = 0
for i, t in L: d.text((x + 14, 7), t, font=ft, fill=(25, 25, 28)); o.paste(i, (x, 56)); x += i.width + 10
o.save(sys.argv[2], quality=93); print(o.size)
