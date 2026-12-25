"""Мои виды рядом с картинкой владельца в тех же ракурсах: python3 ryadom.py выход.png перёд.png бок.png зад.png открытая.png"""
import sys
from PIL import Image, ImageDraw, ImageFont
R = Image.open('/root/.claude/uploads/ad066143-3e20-5ec4-8667-cc54b6dff996/d9138e1f-image.jpg').convert('RGB'); H, W = 860, 1036
REF = [(127, 104, 463, 398), (795, 104, 985, 404), (127, 536, 463, 830), (700, 452, 1040, 822)]; KR = [1., 1., 1., 1.]; ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 32)
def nad(i, t): d = ImageDraw.Draw(i); b = d.textbbox((22, H - 58), t, font=ft); d.rounded_rectangle((b[0] - 10, b[1] - 8, b[2] + 10, b[3] + 8), 9, fill='white'); d.text((22, H - 58), t, font=ft, fill=(25, 25, 28)); return i
def vpis(i, k=1.):                                             # кадр во всю клетку, по середине
    q = max(W / i.width, H / i.height) / (k if k else 1); i = i.resize((round(i.width * q), round(i.height * q)), Image.LANCZOS); x, y = (i.width - W) // 2, (i.height - H) // 2; return i.crop((x, y, x + W, y + H))
def shire(b):                                                  # вырез картинки раздвинуть до пропорций клетки
    x0, y0, x1, y1 = b; w = (y1 - y0) * W / H; c = (x0 + x1) / 2; x0, x1 = (c - w / 2, c + w / 2) if w > x1 - x0 else (x0, x1); return tuple(round(q) for q in (max(0, x0), y0, min(R.width, x1), y1))
L = [(nad(vpis(Image.open(f).convert('RGB'), KR[n]), 'Моя, по нитям из файла'), nad(vpis(R.crop(shire(REF[n]))), 'Твоя картинка')) for n, f in enumerate(sys.argv[2:])]
o = Image.new('RGB', (2 * W + 10, len(L) * (H + 10) - 10), 'white')
for i, p in enumerate(L):
    for j, a in enumerate(p): o.paste(a, (j * (W + 10), i * (H + 10)))
o.save(sys.argv[1]); print(o.size)
