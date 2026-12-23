from PIL import Image, ImageDraw, ImageFont
B='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; f1=ImageFont.truetype(B,25); f2=ImageFont.truetype(B,20)
W,H,TOP=620,900,96; o=Image.new('RGB',(W*3+20,TOP+H),(34,36,42)); d=ImageDraw.Draw(o)
T=[('ЧЕРЕЗ ЧАС ПЕЧАТИ, высота 12 мм','голубое — опора (в жизни она чёрная)'),('ПЕРЕД ЛИЦОМ, высота 32 мм','опора разошлась ветками, лицо ляжет сверху'),('ГОТОВО, вид сзади','опору вынул через спину — внутри пусто')]
for i in range(3):
    x=i*(W+10); d.text((x+12,12),T[i][0],font=f1,fill='white'); d.text((x+12,52),T[i][1],font=f2,fill=(120,200,255) if i<2 else (150,235,150)); o.paste(Image.open('o%d.ppm'%(i+1)),(x,TOP))
o.save('opora.png'); o.save('/home/user/-/8_idei_dizain/sumka_shelkunchik/kapli/opora_vnutri.jpg',quality=90); print(o.size)
