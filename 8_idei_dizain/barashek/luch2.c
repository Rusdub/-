/* Вид набора лучами из настоящих путей сопла. Несколько предметов, у каждого свой поворот и место.
   gcc -O3 -march=native -fopenmp -o luch2 luch2.c -lm
   luch2 список.txt вид.ppm W H лучей  глаз(3) цель(3) угол_зрения  пол_y(или -9999)
   строка списка: файл.bin r00 r01 r02 r10 r11 r12 r20 r21 r22 tx ty tz ; запись bin: 11 float: вид, цвет, 9 чисел
   вид 1 треугольник (3 точки); 2 нить в плоскости слоя (x0,y0,x1,y1,z,полуширина,полувысота); 3 нить в пространстве (x0,y0,z0,x1,y1,z1,радиус) */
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
static inline V norm(V a){float l=sqrtf(dot(a,a));return mul(a,1/(l>1e-12f?l:1e-12f));}
typedef struct { float t, c, p[9]; } P;
typedef struct { float lo[3], hi[3]; int l, r, a, n; } N;
typedef struct { P*pr; int np; N*nd; int nn; int*id; float (*bb)[6]; float R[9], T[3]; float lo[3],hi[3]; } O;
static O ob[64]; static int no=0; static float FL=-9999; static O*cur; static int ax_;
static int cmp(const void*a,const void*b){float p=cur->bb[*(int*)a][ax_]+cur->bb[*(int*)a][ax_+3],q=cur->bb[*(int*)b][ax_]+cur->bb[*(int*)b][ax_+3];return p<q?-1:p>q;}
static int build(int a,int n){O*o=cur;int k=o->nn++;N*q=&o->nd[k];for(int i=0;i<3;i++){q->lo[i]=1e9;q->hi[i]=-1e9;}
  for(int j=a;j<a+n;j++)for(int i=0;i<3;i++){float*b=o->bb[o->id[j]];if(b[i]<q->lo[i])q->lo[i]=b[i];if(b[i+3]>q->hi[i])q->hi[i]=b[i+3];}
  if(n<=4){q->a=a;q->n=n;q->l=q->r=-1;return k;}
  int ax=0;float m=0;for(int i=0;i<3;i++)if(q->hi[i]-q->lo[i]>m){m=q->hi[i]-q->lo[i];ax=i;} ax_=ax;qsort(o->id+a,n,sizeof(int),cmp);
  int h=n/2;q->n=0;int l=build(a,h);int r=build(a+h,n-h);o->nd[k].l=l;o->nd[k].r=r;return k;}
/* капсула: отрезок A..A+B радиусом r */
static inline double caps(double Ox,double Oy,double Oz,double Dx,double Dy,double Dz,double bx,double by,double bz,double r,double*nx,double*ny,double*nz){
  double t0=-(Ox*Dx+Oy*Dy+Oz*Dz);Ox+=Dx*t0;Oy+=Dy*t0;Oz+=Dz*t0;double baba=bx*bx+by*by+bz*bz,bard=bx*Dx+by*Dy+bz*Dz,baoa=bx*Ox+by*Oy+bz*Oz,rdoa=Ox*Dx+Oy*Dy+Oz*Dz,oaoa=Ox*Ox+Oy*Oy+Oz*Oz;
  double a=baba-bard*bard,b=baba*rdoa-baoa*bard,c=baba*oaoa-baoa*baoa-r*r*baba,h=b*b-a*c,t,y=0;int ok=0;
  if(baba>1e-9&&a>1e-9){if(h<0)return -1;t=(-b-sqrt(h))/a;y=baoa+t*bard;ok=y>0&&y<baba;}
  if(!ok){double cx=y<=0?Ox:Ox-bx,cy=y<=0?Oy:Oy-by,cz=y<=0?Oz:Oz-bz;double b2=cx*Dx+cy*Dy+cz*Dz,c2=cx*cx+cy*cy+cz*cz-r*r,h2=b2*b2-c2;if(h2<=0)return -1;t=-b2-sqrt(h2);y=y<=0?0:baba;}
  double q=baba>1e-9?y/baba:0;*nx=Ox+Dx*t-bx*q;*ny=Oy+Dy*t-by*q;*nz=Oz+Dz*t-bz*q;return t+t0;}
static float hit1(O*o_,V o,V d,V*nm,int*col,float tmax,int any){
  float inv[3]={1/d.x,1/d.y,1/d.z},oo[3]={o.x,o.y,o.z};int st[64],sp=0;st[sp++]=0;float best=tmax;int bi=-1;V bn={0,0,1};
  while(sp){N*q=&o_->nd[st[--sp]];float t0=1e-4f,t1=best;for(int i=0;i<3;i++){float a=(q->lo[i]-oo[i])*inv[i],b=(q->hi[i]-oo[i])*inv[i];if(a>b){float c=a;a=b;b=c;}if(a>t0)t0=a;if(b<t1)t1=b;}if(!(t0<=t1))continue;
    if(q->n==0){st[sp++]=q->l;st[sp++]=q->r;continue;}
    for(int j=q->a;j<q->a+q->n;j++){P*p=&o_->pr[o_->id[j]];float*f=p->p;double nx,ny,nz;
      if(p->t>2.5){double t=caps((double)o.x-f[0],(double)o.y-f[1],(double)o.z-f[2],d.x,d.y,d.z,(double)f[3]-f[0],(double)f[4]-f[1],(double)f[5]-f[2],f[6],&nx,&ny,&nz);if(t<1e-4||t>=best)continue;best=t;bi=o_->id[j];bn=norm(v(nx,ny,nz));}
      else if(p->t>1.5){double k=f[5]/f[6];double Dx=d.x,Dy=d.y,Dz=d.z*k,dl=sqrt(Dx*Dx+Dy*Dy+Dz*Dz);double t=caps((double)o.x-f[0],(double)o.y-f[1],((double)o.z-f[4])*k,Dx/dl,Dy/dl,Dz/dl,(double)f[2]-f[0],(double)f[3]-f[1],0,f[5],&nx,&ny,&nz);if(t<0)continue;float tw=t/dl;if(tw<1e-4||tw>=best)continue;best=tw;bi=o_->id[j];bn=norm(v(nx,ny,nz*k));}
      else{V a=v(f[0],f[1],f[2]),e1=sub(v(f[3],f[4],f[5]),a),e2=sub(v(f[6],f[7],f[8]),a),pv=cross(d,e2);float de=dot(e1,pv);if(fabsf(de)<1e-9)continue;float iv=1/de;V tv=sub(o,a);float u=dot(tv,pv)*iv;if(u<0||u>1)continue;V qv=cross(tv,e1);float w=dot(d,qv)*iv;if(w<0||u+w>1)continue;float t=dot(e2,qv)*iv;if(t<1e-4||t>=best)continue;best=t;bi=o_->id[j];bn=norm(cross(e1,e2));if(dot(bn,d)>0)bn=mul(bn,-1);}
      if(any&&bi>=0)return best;}}
  if(bi<0)return -1;*nm=bn;*col=(int)o_->pr[bi].c;return best;}
static float hit(V o,V d,V*nm,int*col,float tmax,int any){float best=tmax;int got=0;
  for(int i=0;i<no;i++){O*q=&ob[i];float*R=q->R;V p=v(o.x-q->T[0],o.y-q->T[1],o.z-q->T[2]);V lo=v(R[0]*p.x+R[3]*p.y+R[6]*p.z,R[1]*p.x+R[4]*p.y+R[7]*p.z,R[2]*p.x+R[5]*p.y+R[8]*p.z),ld=v(R[0]*d.x+R[3]*d.y+R[6]*d.z,R[1]*d.x+R[4]*d.y+R[7]*d.z,R[2]*d.x+R[5]*d.y+R[8]*d.z);
    V n;int c;float t=hit1(q,lo,ld,&n,&c,best,any);if(t>0){best=t;got=1;*col=c;*nm=v(R[0]*n.x+R[1]*n.y+R[2]*n.z,R[3]*n.x+R[4]*n.y+R[5]*n.z,R[6]*n.x+R[7]*n.y+R[8]*n.z);if(any)return best;}}
  if(FL>-9000&&d.y<-1e-6f){float t=(FL-o.y)/d.y;if(t>1e-3f&&t<best){best=t;got=1;*col=5;*nm=v(0,1,0);if(any)return best;}}
  return got?best:-1;}
static inline float rnd(uint32_t*s){*s^=*s<<13;*s^=*s>>17;*s^=*s<<5;return (*s&0xffffff)/16777216.f;}
/* 0 чёрный 1 красный 2 белый PETG 3 золото 4 розовый 5 пол 6 белый TPU 7 телесный (голова-болванка) */
static V ALB[]={{.022f,.022f,.026f},{.55f,.018f,.022f},{.82f,.81f,.78f},{.80f,.47f,.10f},{.84f,.40f,.44f},{.56f,.57f,.59f},{.84f,.82f,.77f},{.33f,.34f,.36f},{.86f,.56f,.012f}};          /* 8 — жёлтый */
static const float LX=-.42f,LY=.80f,LZ=.62f;
static V env(V d){float g=.5f+.5f*d.y;V c=add(mul(v(.30f,.30f,.32f),1-g),mul(v(.86f,.89f,.95f),g));V l=norm(v(LX,LY,LZ));float a=dot(d,l);if(a>.93f)c=v(4.6f,4.5f,4.3f);V l2=norm(v(.85f,.25f,.55f));float b=dot(d,l2);if(b>.96f)c=add(c,v(2.2f,2.2f,2.3f));float s=fabsf(d.x);if(d.z<-.2f)c=mul(c,.8f);(void)s;return c;}
static V back(V d){float g=.5f+.5f*d.y;return add(mul(v(.50f,.51f,.53f),1-g),mul(v(.74f,.75f,.77f),g));}
static V shade(V o,V d,int dep,uint32_t*s){V n;int c;float t=hit(o,d,&n,&c,1e8f,0);if(t<0)return dep?env(d):back(d);
  V p=add(o,mul(d,t));V L=norm(add(v(LX,LY,LZ),mul(v(rnd(s)-.5f,rnd(s)-.5f,rnd(s)-.5f),.55f)));V po=add(p,mul(n,3e-3f));V m;int q;V al=ALB[c];V out={0,0,0};
  if(c==5){float r=sqrtf((p.x)*(p.x)+(p.z)*(p.z));float k=fminf(1.f,fmaxf(0.f,(r-260)/700));al=add(mul(al,1-k),mul(v(.60f,.61f,.63f),k));}
  float nl=dot(n,L);if(nl>0&&hit(po,L,&m,&q,1e8f,1)<0)out=add(out,mul(al,nl*1.35f));
  for(int k=0;k<2;k++){float r1=6.2831853f*rnd(s),r2=rnd(s),rr=sqrtf(r2);V u=norm(fabsf(n.x)>.5f?cross(n,v(0,1,0)):cross(n,v(1,0,0))),vv=cross(n,u);V hd=norm(add(add(mul(u,rr*cosf(r1)),mul(vv,rr*sinf(r1))),mul(n,sqrtf(1-r2))));
    V am;float th=hit(po,hd,&m,&q,1e8f,0);if(th<0){float g=.5f+.5f*hd.y;am=add(mul(v(.34f,.34f,.36f),1-g),mul(v(.84f,.87f,.92f),g));}else am=mul(ALB[q],c==5?.42f:.55f);out=add(out,mul(had(al,am),.46f));}
  if(c!=5&&dep<2){float co=-dot(n,d);if(co<0)co=0;float f=.045f+.955f*powf(1-co,5);float ro=c==3?.10f:c==6?.5f:.10f;V rd=sub(d,mul(n,2*dot(n,d)));rd=norm(add(rd,mul(v(rnd(s)-.5f,rnd(s)-.5f,rnd(s)-.5f),ro)));if(dot(rd,n)>0){V rc=shade(po,rd,dep+1,s);if(c==3)out=add(mul(out,.42f),had(rc,mul(v(1.f,.68f,.25f),.55f+.45f*f)));else out=add(out,mul(rc,f*(c==6?.5f:.9f)));}}
  return out;}
static int zagruz(const char*spisok){FILE*L=fopen(spisok,"r");char fn[512];float q[12];if(!L)return 1;
  while(fscanf(L,"%500s %f %f %f %f %f %f %f %f %f %f %f %f",fn,q,q+1,q+2,q+3,q+4,q+5,q+6,q+7,q+8,q+9,q+10,q+11)==13){O*o=&ob[no++];cur=o;memcpy(o->R,q,36);memcpy(o->T,q+9,12);FILE*f=fopen(fn,"rb");if(!f){fprintf(stderr,"нет %s\n",fn);return 1;}fseek(f,0,SEEK_END);o->np=ftell(f)/sizeof(P);rewind(f);o->pr=malloc(o->np*sizeof(P));if(fread(o->pr,sizeof(P),o->np,f)!=(size_t)o->np)return 1;fclose(f);
    o->bb=malloc(o->np*24L);o->id=malloc(o->np*4L);o->nd=malloc(sizeof(N)*(2L*o->np+4));o->nn=0;
    for(int i=0;i<o->np;i++){o->id[i]=i;float*g=o->pr[i].p,*b=o->bb[i];float t=o->pr[i].t;if(t>2.5f){for(int k=0;k<3;k++){b[k]=fminf(g[k],g[k+3])-g[6];b[k+3]=fmaxf(g[k],g[k+3])+g[6];}}
      else if(t>1.5f){b[0]=fminf(g[0],g[2])-g[5];b[3]=fmaxf(g[0],g[2])+g[5];b[1]=fminf(g[1],g[3])-g[5];b[4]=fmaxf(g[1],g[3])+g[5];b[2]=g[4]-g[6];b[5]=g[4]+g[6];}
      else for(int k=0;k<3;k++){b[k]=fminf(g[k],fminf(g[k+3],g[k+6]))-1e-4f;b[k+3]=fmaxf(g[k],fmaxf(g[k+3],g[k+6]))+1e-4f;}}
    build(0,o->np);}
  fclose(L);return 0;}
#ifndef BEZ_MAIN
int main(int ac,char**av){if(ac>13)FL=atof(av[13]);if(zagruz(av[1]))return 1;
  int W=atoi(av[3]),H=atoi(av[4]),sp=atoi(av[5]);V e=v(atof(av[6]),atof(av[7]),atof(av[8])),t=v(atof(av[9]),atof(av[10]),atof(av[11]));float fov=atof(av[12]);V d=norm(sub(t,e)),rt=norm(cross(d,v(0,1,0))),u2=cross(rt,d);float px=2*tanf(fov*.00872665f)/W;
  unsigned char*im=malloc(W*H*3);
  #pragma omp parallel for schedule(dynamic,4)
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){uint32_t s=(y*9781u+x*6271u+1)*2654435761u|1;for(int k=0;k<5;k++)rnd(&s);V c={0,0,0};for(int k=0;k<sp;k++){float a=(x+rnd(&s)-W*.5f)*px,b=(H*.5f-y-rnd(&s))*px;V r=norm(add(d,add(mul(rt,a),mul(u2,b))));V z=shade(e,r,0,&s);z.x=fminf(z.x,5);z.y=fminf(z.y,5);z.z=fminf(z.z,5);c=add(c,z);}c=mul(c,1.f/sp);
    float g[3]={c.x,c.y,c.z};for(int k=0;k<3;k++){float h=g[k]*.86f;h=h*(2.51f*h+.03f)/(h*(2.43f*h+.59f)+.14f);h=h<0?0:h>1?1:h;im[(y*W+x)*3+k]=(unsigned char)(255*powf(h,1/2.2f)+.5f);}}
  FILE*f=fopen(av[2],"wb");fprintf(f,"P6\n%d %d\n255\n",W,H);fwrite(im,1,W*H*3,f);fclose(f);return 0;}
#endif
