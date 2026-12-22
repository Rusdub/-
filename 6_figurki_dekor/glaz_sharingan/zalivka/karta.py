import re
from PIL import Image,ImageDraw
s=open('Proba_zalivki_1kr_3prozr_4chern.gcode').read()
E=[float(m) for m in re.findall(r'^G1 E([\d.]+) F1\d\d$',s,re.M)]; print('порция E макс',max(E),'сумма',round(sum(E)),'мм нити')
i=s.index('M109 S270'); print(s[i-120:i+700]); print('...', s[-1300:-500])
x=y=0;t=2;L=-1;im=Image.new('RGB',(1100,1000),(60,60,60));d=ImageDraw.Draw(im);S=20
for l in s.split('\n'):
    if l.startswith(';LAYER:'):L+=1
    if re.match(r'T\d$',l):t=int(l[1])
    m=re.match(r'G[01] X([\d.]+) Y([\d.]+)',l)
    if m:
        nx,ny=float(m[1]),float(m[2])
        if ' E' in l and 4<=L<15 and ny>105:d.line([((x-95)*S,(152-y)*S),((nx-95)*S,(152-ny)*S)],fill={0:(205,20,30),3:(20,20,24)}.get(t,(200,200,255)),width=9)
        x,y=nx,ny
im.resize((825,750)).save('vid.png')
