#!/bin/sh
# оба листа сравнения с картинкой владельца: sh kadry.sh
cd "$(dirname "$0")"; S=/tmp/claude-0/s/129253375569/scratchpad/klog; V="134 32 560 1700 152 150 38"; W="132 34 560 3000 85 262 36"; export ZEL=".80 .975 .80 .5"
rm -f $S/e1.png; timeout 85 python3 vid.py $S/e1.png .55 стекло 10 1600 1200 $V | tail -3
timeout 30 python3 vid.py $S/e2.png .55 быстро 1 1600 1200 $V старый; timeout 30 python3 vid.py $S/f1.png .55 стекло 10 986 800 $W старый; timeout 30 python3 vid.py $S/f2.png .55 быстро 1 986 800 $W старый
python3 -I - <<'EOP'
from PIL import Image, ImageFilter, ImageDraw, ImageFont
S='/tmp/claude-0/s/129253375569/scratchpad/klog/'
bl=lambda a,b: Image.blend(Image.open(S+a).convert('RGB'),Image.open(S+b).convert('RGB').filter(ImageFilter.GaussianBlur(.6)),.55)
bl('e1.png','e2.png').save(S+'e.png'); t=bl('f1.png','f2.png')
r=Image.open('/root/.claude/uploads/ad066143-3e20-5ec4-8667-cc54b6dff996/adf231bb-image.jpg').convert('RGB').crop((350,480,720,780)).resize((986,800),Image.LANCZOS)
o=Image.new('RGB',(986*2+10,856),'white'); d=ImageDraw.Draw(o); f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',34); d.text((14,7),'Твоя картинка: пальцы',font=f,fill=(25,25,28)); d.text((1010,7),'Моя модель: пальцы',font=f,fill=(25,25,28)); o.paste(r,(0,56)); o.paste(t,(996,56)); o.save('vid_palcy.jpg',quality=93)
EOP
python3 -I list_k.py $S/e.png vid_klog.jpg; rm -rf __pycache__
