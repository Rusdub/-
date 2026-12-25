# вид модели рядом с фото: sh ryadom.sh номер "x0,y0,x1,y1" шаг путей
S=/tmp/claude-0/s/129253375569/scratchpad/nab; SUMKA=sumka$1 timeout 114 python3 vid.py $S/s$1.gcode $S/v$1.png g $3 $4 104 2>&1 | tail -2; python3 -I - <<E
from PIL import Image
p=Image.open('/root/.claude/uploads/ad066143-3e20-5ec4-8667-cc54b6dff996/19183068-image.jpg').convert('RGB').crop(($2)); p=p.resize((int(p.width*1100/p.height),1100),3); b=Image.open('$S/v$1.png').convert('RGB')
o=Image.new('RGB',(p.width+1210,1100),'white'); o.paste(p,(0,0)); o.paste(b,(p.width+10,0)); o.save('$S/sr$1.png')
E
