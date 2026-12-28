// Small 3-D combustion solver. Renders ray-marched flipbooks for the game:
//   channels: R = flame heat, G = smoke density (as opacity), B = smoke light from the upper right.
// usage: sim <mode: 0 flame loop | 1 fireball | 2 smoke puff> <out.raw> <size> <frames>
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#define NX 80
#define NY 128
#define NZ 80
#define N (NX*NY*NZ)
#define I(x,y,z) ((x)+NX*((y)+NY*(z)))
typedef float F; 
static F *u,*v,*w,*u0,*T,*T0,*S,*S0,*p,*dv,*cx,*cy,*cz,*fu,*fu0;
static F *A(){return calloc(N,4);}
static inline F smp(F*a,F x,F y,F z){ if(x<0)x=0;if(y<0)y=0;if(z<0)z=0;if(x>NX-1.001f)x=NX-1.001f;if(y>NY-1.001f)y=NY-1.001f;if(z>NZ-1.001f)z=NZ-1.001f;
 int i=x,j=y,k=z;F a1=x-i,b=y-j,c=z-k;F*q=a+I(i,j,k);
 #define L(a,b,t) ((a)+((b)-(a))*(t))
 return L(L(L(q[0],q[1],a1),L(q[NX],q[NX+1],a1),b),L(L(q[NX*NY],q[NX*NY+1],a1),L(q[NX*NY+NX],q[NX*NY+NX+1],a1),b),c);}
static void adv(F*d,F*s,F dt){
 #pragma omp parallel for
 for(int k=0;k<NZ;k++)for(int j=0;j<NY;j++)for(int i=0;i<NX;i++){int q=I(i,j,k);
  F mx=i-.5f*dt*u[q],my=j-.5f*dt*v[q],mz=k-.5f*dt*w[q];
  d[q]=smp(s,i-dt*smp(u,mx,my,mz),j-dt*smp(v,mx,my,mz),k-dt*smp(w,mx,my,mz));}}
static F rnd(){return rand()/(F)RAND_MAX*2-1;}
static unsigned hs(int a,int b,int c,int d){unsigned h=a*374761393u+b*668265263u+c*2147483647u+d*1274126177u;h=(h^(h>>13))*1274126177u;return h^(h>>16);}
static F ns(F x,F y,F z,int s){int i=floorf(x),j=floorf(y),k=floorf(z);F a=x-i,b=y-j,c=z-k;a=a*a*(3-2*a);b=b*b*(3-2*b);c=c*c*(3-2*c);F r=0;
 for(int q=0;q<8;q++){F wgt=((q&1)?a:1-a)*((q&2)?b:1-b)*((q&4)?c:1-c);r+=wgt*((hs(i+(q&1),j+((q>>1)&1),k+(q>>2),s)&0xffff)/32767.5f-1);}return r;}
int main(int c,char**a){int mode=atoi(a[1]),SZ=atoi(a[3]),FR=atoi(a[4]);
 u=A();v=A();w=A();u0=A();T=A();T0=A();S=A();S0=A();p=A();dv=A();cx=A();cy=A();cz=A();fu=A();fu0=A();
 int warm=mode==0?90:0, per=mode==0?2:(mode==1?2:3), steps=warm+(mode==0?FR+FR/4:FR)*per; F dt=mode==1?.9f:1.f; FILE*o=fopen(a[2],"wb"); unsigned char*img=malloc(SZ*SZ*3);
 F gx=NX/2.f,gz=NZ/2.f;
 for(int st=0;st<steps;st++){
  // sources
  if(mode==0){
   #pragma omp parallel for
   for(int k=0;k<NZ;k++)for(int j=2;j<9;j++)for(int i=0;i<NX;i++){F x=i-gx,z=k-gz,r=sqrtf(x*x+z*z);F n=ns(i*.13f,j*.13f+st*.05f,k*.13f+st*.03f,1)+.5f*ns(i*.3f,st*.12f,k*.3f,2);
    if(r<17+6*n&&n>-.35f){int q=I(i,j,k);fu[q]=fmaxf(fu[q],.95f+.4f*n);T[q]=fmaxf(T[q],1.f);v[q]+=.10f;}}
  }else if(mode==1&&st<7){
   for(int k=0;k<NZ;k++)for(int j=0;j<NY;j++)for(int i=0;i<NX;i++){F x=i-gx,y=j-44,z=k-gz,r=sqrtf(x*x+y*y+z*z);F n=ns(i*.16f,j*.16f,k*.16f,5)+.6f*ns(i*.35f,j*.35f,k*.35f,6);
    if(r<11+5*n){int q=I(i,j,k);fu[q]=.62f+.5f*n;T[q]=1.5f;F m=(1.5f+1.6f*n)/(r+1);u[q]+=x*m*.8f;v[q]+=y*m*.8f;w[q]+=z*m*.8f;}}
  }else if(mode==2&&st<10){
   for(int k=0;k<NZ;k++)for(int j=0;j<NY;j++)for(int i=0;i<NX;i++){F x=i-gx,y=j-34,z=k-gz,r=sqrtf(x*x+y*y+z*z);F n=ns(i*.15f,j*.15f,k*.15f,8)+.6f*ns(i*.33f,j*.33f,k*.33f,9);
    if(r<11+6*n){int q=I(i,j,k);S[q]=1.5f;T[q]=.5f;F m=(.9f+.9f*n)/(r+1);u[q]+=x*m*.5f;v[q]+=y*m*.4f;w[q]+=z*m*.5f;}}
  }
  // combustion, cooling, buoyancy
  F cool=mode==0?.030f:(mode==1?.030f:.012f), buoy=mode==0?.36f:(mode==1?.16f:.07f);
  #pragma omp parallel for
  for(int q=0;q<N;q++){F b=fminf(fu[q],mode==1?.055f:.05f);if(T[q]>.12f){fu[q]-=b;T[q]+=b*(mode==0?1.5f:1.35f);S[q]+=b*(mode==0?.55f:.9f);} T[q]-=cool*(.35f+T[q]*T[q]*.9f);if(T[q]<0)T[q]=0;if(T[q]>2.2f)T[q]=2.2f;
   S[q]*=mode==0?.985f:(mode==1?.985f:.9945f); v[q]+=buoy*T[q]-(mode==2?0:.012f)*S[q];}
  // vorticity confinement
  F eps=mode==0?.36f:(mode==1?.55f:.4f);
  #pragma omp parallel for
  for(int k=1;k<NZ-1;k++)for(int j=1;j<NY-1;j++)for(int i=1;i<NX-1;i++){int q=I(i,j,k);cx[q]=.5f*(w[q+NX]-w[q-NX]-v[q+NX*NY]+v[q-NX*NY]);cy[q]=.5f*(u[q+NX*NY]-u[q-NX*NY]-w[q+1]+w[q-1]);cz[q]=.5f*(v[q+1]-v[q-1]-u[q+NX]+u[q-NX]);dv[q]=sqrtf(cx[q]*cx[q]+cy[q]*cy[q]+cz[q]*cz[q]);}
  #pragma omp parallel for
  for(int k=2;k<NZ-2;k++)for(int j=2;j<NY-2;j++)for(int i=2;i<NX-2;i++){int q=I(i,j,k);F x=dv[q+1]-dv[q-1],y=dv[q+NX]-dv[q-NX],z=dv[q+NX*NY]-dv[q-NX*NY],l=eps/(sqrtf(x*x+y*y+z*z)+1e-4f);x*=l;y*=l;z*=l;u[q]+=y*cz[q]-z*cy[q];v[q]+=z*cx[q]-x*cz[q];w[q]+=x*cy[q]-y*cx[q];}
  // projection with thermal expansion
  #pragma omp parallel for
  for(int k=1;k<NZ-1;k++)for(int j=1;j<NY-1;j++)for(int i=1;i<NX-1;i++){int q=I(i,j,k);F e=fu[q]>.05f&&T[q]>.3f?(mode==1?.075f:.02f):0;dv[q]=.5f*(u[q+1]-u[q-1]+v[q+NX]-v[q-NX]+w[q+NX*NY]-w[q-NX*NY])-e;}
  for(int it=0;it<26;it++)for(int c2=0;c2<2;c2++){
   #pragma omp parallel for
   for(int k=1;k<NZ-1;k++)for(int j=1;j<NY-1;j++)for(int i=1+((j+k+c2)&1);i<NX-1;i+=2){int q=I(i,j,k);F g=(p[q+1]+p[q-1]+(j<NY-2?p[q+NX]:0)+(j>1?p[q-NX]:p[q])+p[q+NX*NY]+p[q-NX*NY]-dv[q])/6;p[q]+=1.6f*(g-p[q]);}}
  #pragma omp parallel for
  for(int k=1;k<NZ-1;k++)for(int j=1;j<NY-1;j++)for(int i=1;i<NX-1;i++){int q=I(i,j,k);u[q]-=.5f*(p[q+1]-p[q-1]);v[q]-=.5f*(p[q+NX]-p[q-NX]);w[q]-=.5f*(p[q+NX*NY]-p[q-NX*NY]);u[q]*=.995f;w[q]*=.995f;}
  for(int k=0;k<NZ;k++)for(int i=0;i<NX;i++){v[I(i,0,k)]=v[I(i,1,k)]=mode?v[I(i,1,k)]:0;}
  adv(T0,T,dt);adv(S0,S,dt);adv(fu0,fu,dt);F*t=T;T=T0;T0=t;t=S;S=S0;S0=t;t=fu;fu=fu0;fu0=t;
  adv(cx,u,dt);adv(cy,v,dt);adv(cz,w,dt);t=u;u=cx;cx=t;t=v;v=cy;cy=t;t=w;w=cz;cz=t;
  // render
  if(st>=warm&&(st-warm)%per==per-1){
   F L0=mode==2?84.f:(mode==1?92.f:0), ox,oy,sc;
   if(mode==0){sc=124.f/SZ;ox=gx-62;oy=0;}else{sc=L0/SZ;ox=gx-L0/2;oy=mode==1?6:2;}
   #pragma omp parallel for schedule(dynamic,4)
   for(int y=0;y<SZ;y++)for(int x=0;x<SZ;x++){F H=0,tr=1,tr2=1,ft=1,li=0;F X=ox+(x+.5f)*sc,Y=oy+(SZ-1-y+.5f)*sc;
    if(X>0&&X<NX-1&&Y<NY-1)for(F z=NZ-2;z>1;z-=.7f){F s=smp(S,X,Y,z),t2=smp(T,X,Y,z);F al=1-expf(-s*(mode==0?.055f:.12f)*.7f);
     if(s>.02f){F sh=0;for(int k=1;k<7;k++)sh+=smp(S,X+k*2.6f*.6f,Y+k*2.6f*.62f,z+k*2.6f*.5f);li+=tr*al*expf(-sh*.32f);}
     F hh=t2-.22f;if(hh>0){F q2=hh*(mode==0?.16f:.17f);H+=tr*tr2*(1-expf(-q2))*(mode==0?powf(hh/1.15f,1.5f):powf(hh/1.0f,1.6f));ft*=1;tr2*=expf(-q2);} tr*=1-al;}
    F e=1; if(mode){F dx=(x+.5f)/SZ*2-1,dy=(y+.5f)/SZ*2-1,r=sqrtf(dx*dx+dy*dy);e=r<.8f?1:fmaxf(0,1-(r-.8f)/.2f);} else {F dy=(y+.5f)/SZ;e=fminf(1,dy*8)*fminf(1,(1-dy)*30+.0f);}
    F op=1-tr; int R=255*fminf(1,powf(H*.72f*e,.9f)),G=255*fminf(1,op*e*1.05f),B=255*fminf(1,op>.004f?li/op:0);
    img[(y*SZ+x)*3]=R;img[(y*SZ+x)*3+1]=G;img[(y*SZ+x)*3+2]=B;}
   fwrite(img,1,SZ*SZ*3,o);}
 }
 fclose(o);return 0;}
