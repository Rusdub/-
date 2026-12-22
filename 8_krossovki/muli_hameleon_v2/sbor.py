from PIL import Image, ImageDraw, ImageFont
S='/tmp/claude-0/s/129253375569/scratchpad/mul/h_'; a={k:Image.open(S+k+'.png').convert('RGB') for k in 'lrfs'}; w,h=a['l'].size
o=Image.new('RGB',(2*w+8,2*h+8),(120,130,140)); f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',38)
for i,(k,t) in enumerate((('l','Вид слева: Железный человек'),('r','Вид справа: Доктор Дум'),('f','Прямо'),('s','Сбоку'))):
    x,y=(i%2)*(w+8),(i//2)*(h+8); o.paste(a[k],(x,y)); ImageDraw.Draw(o).text((x+40,y+36),t,font=f,fill='white')
o.save('vid_dizain_cherny.png'); o.resize((1500,int(1500*o.size[1]/o.size[0]))).save(S+'p.png')
