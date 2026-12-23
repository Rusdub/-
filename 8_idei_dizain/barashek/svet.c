/* Свет для просмотра в 3D: для каждой нити — куда она открыта и насколько.
   gcc -O3 -march=native -fopenmp svet.c -o ПАПКА/svet -lm ; svet список.txt имя лучей → имя_0.bin, имя_1.bin … (по предмету)
   на нить 5 байт: направление «наружу» x y z (int8), открытость 0…255, видно ли снаружи (0/1; голова-болванка вид не закрывает) */
#define BEZ_MAIN
#include "luch2.c"
int main(int ac,char**av){if(ac<4||zagruz(av[1]))return 1;int M=atoi(av[3]);
  for(int k=0;k<no;k++){O*o=&ob[k];float*R=o->R;uint8_t*w=calloc(o->np,5);
    #pragma omp parallel for schedule(dynamic,256)
    for(int i=0;i<o->np;i++){P*p=&o->pr[i];if(p->t<1.5f)continue;float*f=p->p;uint32_t s=(i*9781u+k*6271u+1)*2654435761u|1;for(int j=0;j<5;j++)rnd(&s);
      V a,b;float hw,hh;if(p->t>2.5f){a=v(f[0],f[1],f[2]);b=v(f[3],f[4],f[5]);hw=hh=f[6];}else{a=v(f[0],f[1],f[4]);b=v(f[2],f[3],f[4]);hw=f[5];hh=f[6];}
      V D=norm(sub(b,a)),U=fabsf(D.z)>.95f?v(0,1,0):v(0,0,1),X=norm(cross(U,D)),Y=cross(D,X);V sum={0,0,0};float op=0;int vid=0;float ph=rnd(&s),sh=rnd(&s);
      for(int j=0;j<M;j++){float z=1-2*(j+ph)/M,r=sqrtf(fmaxf(0,1-z*z)),g=2.3999632f*j+6.2831853f*sh;V d=v(r*cosf(g),r*sinf(g),z);      /* направление в мире */
        V l=v(R[0]*d.x+R[3]*d.y+R[6]*d.z,R[1]*d.x+R[4]*d.y+R[7]*d.z,R[2]*d.x+R[5]*d.y+R[8]*d.z);float x=dot(l,X)*hw,y=dot(l,Y)*hh,e=sqrtf(x*x+y*y)+1e-9f;
        V q=add(add(a,mul(sub(b,a),.05f+.9f*rnd(&s))),add(mul(X,hw*x/e),mul(Y,hh*y/e)));q=add(q,mul(l,.004f));
        V ow=v(R[0]*q.x+R[1]*q.y+R[2]*q.z+o->T[0],R[3]*q.x+R[4]*q.y+R[5]*q.z+o->T[1],R[6]*q.x+R[7]*q.y+R[8]*q.z+o->T[2]);V n;int c=0;float t=hit(ow,d,&n,&c,1e8f,0);
        float u=t<0?1:t/(t+12);if(t<0||c==7)vid=1;op+=u;sum=add(sum,mul(d,u));}
      V n=norm(sum);uint8_t*z=w+5*(size_t)i;z[0]=(int8_t)lrintf(n.x*127);z[1]=(int8_t)lrintf(n.y*127);z[2]=(int8_t)lrintf(n.z*127);z[3]=(uint8_t)fminf(255,2*op/M*255);z[4]=vid;}
    char fn[600];snprintf(fn,600,"%s_%d.bin",av[2],k);FILE*f=fopen(fn,"wb");fwrite(w,5,o->np,f);fclose(f);free(w);}
  return 0;}
