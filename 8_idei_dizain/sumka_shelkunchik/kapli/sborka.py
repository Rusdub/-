from PIL import Image, ImageDraw, ImageFont
import sys
B='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; f1=ImageFont.truetype(B,30); f2=ImageFont.truetype(B,24)
W=760; HP,HG=1120,470; TOP=92; HF=520; o=Image.new('RGB',(W*3+20,TOP+HP+2*HG+20+HF),(34,36,42)); d=ImageDraw.Draw(o)
T=[('1. СЕЙЧАС ПЕЧАТАЕТСЯ: слоями','по самому G-code, видны полоски слоёв'),('2. КАПЛЯМИ, золото','расчёт; золото каплей мнётся, как фольга'),('3. КАПЛЯМИ, жёлтый вместо золота','расчёт; жёлтый каплей ещё не пробовали')]
for i,n in enumerate(('sloi','kapli_3','kapli_4')):
    x=i*(W+10); d.text((x+14,10),T[i][0],font=f1,fill='white'); d.text((x+14,52),T[i][1],font=f2,fill=(255,205,90))
    y=TOP
    for k,h in (('p',HP),('g',HG),('b',HG)): o.paste(Image.open('f_%s_%s.ppm'%(n,k)),(x,y)); y+=h+10
y=TOP+HP+2*HG+20; ph=Image.open('/home/user/-/8_idei_dizain/sumka_shelkunchik/kapli/foto_proba_1612.jpg').convert('RGB'); ph=ph.crop((0,30,1500,1040)); k=(HF-20)/ph.height; ph=ph.resize((round(ph.width*k),HF-20)); o.paste(ph,(0,y+10))
x=ph.width+40
for j,(t,c) in enumerate([('ФОТО С ТВОЕГО ПРИНТЕРА, проба 16.12','white'),('Капли из PETG, размер 4–6 мм:','white'),('• белый вышел гладким и блестящим','white'),('• золотой вышел мятым','white'),('• часть шариков потянуло вбок за соплом:','white'),('   в новой сумке сопло будет уходить вверх','white')]): d.text((x,y+60+j*58),t,font=f1,fill=c)
o.save(sys.argv[1]); print(o.size)
