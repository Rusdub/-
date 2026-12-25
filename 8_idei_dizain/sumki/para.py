"""Фото и вид модели рядом: python3 para.py выход.png номер…"""
import sys; from PIL import Image
S='/tmp/claude-0/s/129253375569/scratchpad/nab/'; p=Image.open('/root/.claude/uploads/ad066143-3e20-5ec4-8667-cc54b6dff996/19183068-image.jpg').convert('RGB'); R=[]
B={'4':(655,130,864,290),'6':(225,480,425,710),'3':(445,60,640,330),'10':(225,840,425,1100),'5':(5,450,210,710),'9':(5,840,213,1090),'8':(655,480,860,710)}
for n in sys.argv[2:]:
    c=p.crop(B[n]); c=c.resize((690,int(c.height*690/c.width)),3); v=Image.open(S+f'v{n}.png').convert('RGB'); v=v.rotate(-90,expand=True) if n=='8' else v; v=v.resize((900,int(v.height*900/v.width))); q=Image.new('RGB',(1600,max(c.height,v.height)),'white'); q.paste(c,(0,(q.height-c.height)//2)); q.paste(v,(700,(q.height-v.height)//2)); R.append(q)
o=Image.new('RGB',(1600,sum(q.height+10 for q in R)-10),'red'); y=0
for q in R: o.paste(q,(0,y)); y+=q.height+10
o.save(sys.argv[1])
