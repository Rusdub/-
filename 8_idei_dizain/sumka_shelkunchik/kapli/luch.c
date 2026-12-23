/* Вид сцены лучами: эллипсоиды (капли) и треугольники. gcc -O3 -march=native -fopenmp -o luch luch.c -lm
   luch сцена.bin вид.ppm W H spp  ex ey ez  tx ty tz  ширина_мм(орто) */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#include <stdint.h>
typedef struct { float x,y,z; } V;
static inline V v(float a,float b,float c){V r={a,b,c};return r;}
static inline V add(V a,V b){return v(a.x+b.x,a.y+b.y,a.z+b.z);} static inline V sub(V a,V b){return v(a.x-b.x,a.y-b.y,a.z-b.z);}
static inline V mul(V a,float s){return v(a.x*s,a.y*s,a.z*s);} static inline V had(V a,V b){return v(a.x*b.x,a.y*b.y,a.z*b.z);}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} static inline V cross(V a,V b){return v(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
static inline V norm(V a){float l=sqrtf(dot(a,a));return mul(a,1/l);}
typedef struct { float t, c, p[9]; } P;            /* тип, цвет, данные: эллипсоид — центр, радиусы, срез снизу; треугольник — 3 точки */
typedef struct { float lo[3], hi[3]; int l, r, a, n; } N;
static P *pr; static int np; static N *nd; static int nn=0; static int *id; static float (*bb)[6];
static int ax_; static int cmp(const void*a,const void*b){float p=bb[*(int*)a][ax_]+bb[*(int*)a][ax_+3],q=bb[*(int*)b][ax_]+bb[*(int*)b][ax_+3];return p<q?-1:p>q;}
static int build(int a,int n){int k=nn++;N*q=&nd[k];for(int i=0;i<3;i++){q->lo[i]=1e9;q->hi[i]=-1e9;}
  for(int j=a;j<a+n;j++)for(int i=0;i<3;i++){if(bb[id[j]][i]<q->lo[i])q->lo[i]=bb[id[j]][i];if(bb[id[j]][i+3]>q->hi[i])q->hi[i]=bb[id[j]][i+3];}
  if(n<=4){q->a=a;q->n=n;q->l=q->r=-1;return k;}
  int ax=0;float m=0;for(int i=0;i<3;i++)if(q->hi[i]-q->lo[i]>m){m=q->hi[i]-q->lo[i];ax=i;} ax_=ax;qsort(id+a,n,sizeof(int),cmp);
  int h=n/2;q->n=0;int l=build(a,h);int r=build(a+h,n-h);nd[k].l=l;nd[k].r=r;return k;}
static float hit(V o,V d,V*nm,int*col,int*ty,float tmax,int any){
  float inv[3]={1/d.x,1/d.y,1/d.z},oo[3]={o.x,o.y,o.z};int st[64],sp=0;st[sp++]=0;float best=tmax;int bi=-1;V bn={0,0,1};
  while(sp){N*q=&nd[st[--sp]];float t0=1e-4,t1=best;for(int i=0;i<3;i++){float a=(q->lo[i]-oo[i])*inv[i],b=(q->hi[i]-oo[i])*inv[i];if(a>b){float c=a;a=b;b=c;}if(a>t0)t0=a;if(b<t1)t1=b;}if(t0>t1)continue;
    if(q->n==0){st[sp++]=q->l;st[sp++]=q->r;continue;}
    for(int j=q->a;j<q->a+q->n;j++){P*p=&pr[id[j]];float*f=p->p;
      if(p->t<.5){V oc=v((o.x-f[0])/f[3],(o.y-f[1])/f[4],(o.z-f[2])/f[5]),dd=v(d.x/f[3],d.y/f[4],d.z/f[5]);float A=dot(dd,dd),B=dot(oc,dd),C=dot(oc,oc)-1,D=B*B-A*C;if(D<=0)continue;D=sqrtf(D);
        for(int s=0;s<2;s++){float t=(-B+(s?D:-D))/A;if(t<1e-4||t>=best)continue;float z=o.z+t*d.z;if(z<f[6])continue;best=t;bi=id[j];V h=add(oc,mul(dd,t));bn=norm(v(h.x/f[3],h.y/f[4],h.z/f[5]));break;}}
      else if(p->t>1.5){double k=f[5]/f[6],r=f[5];double Dx=d.x,Dy=d.y,Dz=d.z*k,dl=sqrt(Dx*Dx+Dy*Dy+Dz*Dz);Dx/=dl;Dy/=dl;Dz/=dl;
          double Ox=o.x-f[0],Oy=o.y-f[1],Oz=(o.z-f[4])*k,bx=f[2]-f[0],by=f[3]-f[1];double t0=-(Ox*Dx+Oy*Dy+Oz*Dz);Ox+=Dx*t0;Oy+=Dy*t0;Oz+=Dz*t0;
          double baba=bx*bx+by*by,bard=bx*Dx+by*Dy,baoa=bx*Ox+by*Oy,rdoa=Ox*Dx+Oy*Dy+Oz*Dz,oaoa=Ox*Ox+Oy*Oy+Oz*Oz;double a=baba-bard*bard,b=baba*rdoa-baoa*bard,c=baba*oaoa-baoa*baoa-r*r*baba,h=b*b-a*c,t,y=0;int okk=0;
          if(baba>1e-9&&a>1e-9){if(h<0)continue;t=(-b-sqrt(h))/a;y=baoa+t*bard;okk=y>0&&y<baba;}
          if(!okk){double cx=y<=0?Ox:Ox-bx,cy=y<=0?Oy:Oy-by;double b2=cx*Dx+cy*Dy+Oz*Dz,c2=cx*cx+cy*cy+Oz*Oz-r*r,h2=b2*b2-c2;if(h2<=0)continue;t=-b2-sqrt(h2);y=y<=0?0:baba;}
          float tw=(t+t0)/dl;if(tw<1e-4||tw>=best)continue;double q=baba>1e-9?y/baba:0;double nx=Ox+Dx*t-bx*q,ny=Oy+Dy*t-by*q,nz=Oz+Dz*t;best=tw;bi=id[j];bn=norm(v(nx,ny,nz*k));}
      else{V a=v(f[0],f[1],f[2]),e1=sub(v(f[3],f[4],f[5]),a),e2=sub(v(f[6],f[7],f[8]),a),pv=cross(d,e2);float de=dot(e1,pv);if(fabsf(de)<1e-9)continue;float iv=1/de;V tv=sub(o,a);float u=dot(tv,pv)*iv;if(u<0||u>1)continue;V qv=cross(tv,e1);float w=dot(d,qv)*iv;if(w<0||u+w>1)continue;float t=dot(e2,qv)*iv;if(t<1e-4||t>=best)continue;best=t;bi=id[j];bn=norm(cross(e1,e2));if(dot(bn,d)>0)bn=mul(bn,-1);}
      if(any&&bi>=0)return best;}}
  if(bi<0)return -1;*nm=bn;*col=(int)pr[bi].c;*ty=(int)pr[bi].t;return best;}
static inline float rnd(uint32_t*s){*s^=*s<<13;*s^=*s>>17;*s^=*s<<5;return (*s&0xffffff)/16777216.f;}
/* цвета: 0 чёрный 1 красный 2 белый 3 золото(мятое) 4 жёлтый 5 стол/фон 6 золото гладкое */
static V ALB[]={{.022f,.022f,.026f},{.55f,.018f,.022f},{.80f,.80f,.77f},{.40f,.23f,.035f},{.80f,.50f,.03f},{.42f,.45f,.50f},{.62f,.36f,.06f},{.03f,.42f,.80f}};
static V env(V d){float g=.5f+.5f*d.z;V c=add(mul(v(.34f,.36f,.40f),1-g),mul(v(.80f,.84f,.92f),g));
  V l=norm(v(-.45f,.55f,.95f));float a=dot(d,l);if(a>.955f)c=v(7.f,6.8f,6.4f); V l2=norm(v(.8f,-.35f,.6f));float b=dot(d,l2);if(b>.972f)c=add(c,v(2.6f,2.7f,3.f));return c;}
static float hs(int x,int y,int z){uint32_t h=x*374761393u+y*668265263u+z*2147483647u;h=(h^(h>>13))*1274126177u;return ((h^(h>>16))&0xffff)/65535.f;}
static float ns(V p){int x=floorf(p.x),y=floorf(p.y),z=floorf(p.z);float a=p.x-x,b=p.y-y,c=p.z-z;a=a*a*(3-2*a);b=b*b*(3-2*b);c=c*c*(3-2*c);float r=0;for(int i=0;i<8;i++){int X=i&1,Y=i>>1&1,Z=i>>2;r+=hs(x+X,y+Y,z+Z)*(X?a:1-a)*(Y?b:1-b)*(Z?c:1-c);}return r;}
static float folds(V p){V q=v(p.x*.75f,p.y*.75f,p.z*2.4f);float w=ns(mul(q,1.f));q=v(q.x*1.6f+2.f*w,q.y*1.6f,q.z*1.6f+1.5f*w);return fabsf(ns(q)-.5f)*1.6f+.5f*fabsf(ns(mul(q,2.3f))-.5f);}
static V shade(V o,V d,int dep,uint32_t*s,int*hitm){V n;int c,ty;float t=hit(o,d,&n,&c,&ty,1e8f,0);if(t<0){if(hitm)*hitm=0;return dep?env(d):v(.60f,.63f,.68f);} if(hitm)*hitm=1;
  V p=add(o,mul(d,t));
  if(c==3&&ty==0){float e=.06f;float f0=folds(p);V g=v(folds(add(p,v(e,0,0)))-f0,folds(add(p,v(0,e,0)))-f0,folds(add(p,v(0,0,e)))-f0);g=mul(g,.95f/e);n=norm(sub(n,sub(g,mul(n,dot(g,n)))));}
  V L=norm(add(v(-.45f,.55f,.95f),mul(v(rnd(s)-.5f,rnd(s)-.5f,rnd(s)-.5f),.42f)));V po=add(p,mul(n,2e-3f));V m;int q,w;V al=ALB[c];V out={0,0,0};
  float nl=dot(n,L);if(nl>0&&hit(po,L,&m,&q,&w,1e8f,1)<0)out=add(out,mul(al,nl*1.55f));
  float r1=6.2831853f*rnd(s),r2=rnd(s),rr=sqrtf(r2);V u=norm(fabsf(n.x)>.5f?cross(n,v(0,1,0)):cross(n,v(1,0,0))),vv=cross(n,u);V hd=norm(add(add(mul(u,rr*cosf(r1)),mul(vv,rr*sinf(r1))),mul(n,sqrtf(1-r2))));
  V am;float th=hit(po,hd,&m,&q,&w,1e8f,0);if(th<0){float g=.5f+.5f*hd.z;am=add(mul(v(.34f,.36f,.40f),1-g),mul(v(.80f,.84f,.92f),g));}else am=mul(ALB[q],.42f);out=add(out,mul(had(al,am),.95f));
  if(c!=5&&dep<2){float co=-dot(n,d);if(co<0)co=0;float f=.045f+.955f*powf(1-co,5);float rough=(c==3)?.16f:.035f;V rd=sub(d,mul(n,2*dot(n,d)));rd=norm(add(rd,mul(v(rnd(s)-.5f,rnd(s)-.5f,rnd(s)-.5f),rough)));if(dot(rd,n)>0){V rc=shade(po,rd,dep+1,s,0);if(c==3||c==6)out=add(mul(out,.45f),had(rc,mul(v(1.f,.70f,.24f),(c==3?.38f:.55f)+.45f*f)));else out=add(out,mul(rc,f));}}
  return out;}
int main(int ac,char**av){FILE*f=fopen(av[1],"rb");fseek(f,0,SEEK_END);np=ftell(f)/sizeof(P);rewind(f);pr=malloc(np*sizeof(P));if(fread(pr,sizeof(P),np,f)!=(size_t)np)return 1;fclose(f);
  bb=malloc(np*24);id=malloc(np*4);nd=malloc(sizeof(N)*(2*np+4));for(int i=0;i<np;i++){id[i]=i;float*g=pr[i].p;if(pr[i].t>1.5){bb[i][0]=fminf(g[0],g[2])-g[5];bb[i][3]=fmaxf(g[0],g[2])+g[5];bb[i][1]=fminf(g[1],g[3])-g[5];bb[i][4]=fmaxf(g[1],g[3])+g[5];bb[i][2]=g[4]-g[6];bb[i][5]=g[4]+g[6];continue;}for(int k=0;k<3;k++){if(pr[i].t<.5){bb[i][k]=g[k]-g[k+3];bb[i][k+3]=g[k]+g[k+3];if(k==2&&g[6]>bb[i][2])bb[i][2]=g[6];}else{float a=g[k],b=g[k+3],c=g[k+6];bb[i][k]=fminf(a,fminf(b,c))-1e-4f;bb[i][k+3]=fmaxf(a,fmaxf(b,c))+1e-4f;}}}
  build(0,np);int W=atoi(av[3]),H=atoi(av[4]),sp=atoi(av[5]);int per=ac>6&&av[6][0]=='P';float M[18]={0};if(per)for(int i=0;i<18;i++)M[i]=atof(av[7+i]); /* P: камера(3) поворот(9) фокус cx cy x0 y0 масштаб */ V e=per?v(M[0],M[1],M[2]):v(atof(av[6]),atof(av[7]),atof(av[8])),t=per?add(e,v(M[9],M[10],M[11])):v(atof(av[9]),atof(av[10]),atof(av[11]));float ww=per?1:atof(av[12]);V d=norm(sub(t,e)),up=fabsf(d.z)>.999f?v(0,1,0):v(0,0,1);if(!per&&ac>13&&av[13][0]=='y')up=v(0,1,0);V rt=norm(cross(d,up)),u2=cross(rt,d);float px=ww/W;
  unsigned char*im=malloc(W*H*3);
  #pragma omp parallel for schedule(dynamic,4)
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){uint32_t s=(y*9781u+x*6271u+1)*2654435761u|1;for(int k=0;k<5;k++)rnd(&s);V c={0,0,0};if(per&&!sp){float a=(M[15]+(x+.5f)/M[17]-M[13])/M[12],b=(M[16]+(y+.5f)/M[17]-M[14])/M[12];V q=norm(v(M[3]*a+M[6]*b+M[9],M[4]*a+M[7]*b+M[10],M[5]*a+M[8]*b+M[11])),n;int cc,ty;float t=hit(e,q,&n,&cc,&ty,1e8f,0);im[(y*W+x)*3]=im[(y*W+x)*3+1]=im[(y*W+x)*3+2]=t<0?255:cc;continue;}for(int k=0;k<sp;k++){float a=(x+rnd(&s)-W*.5f)*px,b=(H*.5f-y-rnd(&s))*px;V o=add(e,add(mul(rt,a),mul(u2,b)));V dd=d;if(per){float A=(M[15]+(x+rnd(&s))/M[17]-M[13])/M[12],B=(M[16]+(y+rnd(&s))/M[17]-M[14])/M[12];o=e;dd=norm(v(M[3]*A+M[6]*B+M[9],M[4]*A+M[7]*B+M[10],M[5]*A+M[8]*B+M[11]));}V q=shade(o,dd,0,&s,0);q.x=fminf(q.x,6);q.y=fminf(q.y,6);q.z=fminf(q.z,6);c=add(c,q);}c=mul(c,1.f/sp);float g[3]={c.x,c.y,c.z};for(int k=0;k<3;k++){float h=g[k]*.92f;h=h*(2.51f*h+.03f)/(h*(2.43f*h+.59f)+.14f);h=h<0?0:h>1?1:h;im[(y*W+x)*3+k]=(unsigned char)(255*powf(h,1/2.2f)+.5f);}}
  f=fopen(av[2],"wb");fprintf(f,"P6\n%d %d\n255\n",W,H);fwrite(im,1,W*H*3,f);fclose(f);return 0;}
