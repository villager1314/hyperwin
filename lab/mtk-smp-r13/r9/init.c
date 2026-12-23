#include <stdint.h>
#include "relay.h"
typedef uint8_t U;
typedef uint32_t W;
typedef uint64_t Q;
typedef Q (*Fn)(Q,Q,Q,Q,Q,Q);
#ifndef TEST
#define M ((volatile Q*)0x13ef00100ULL)
#else
Q M[20];
#endif
static Fn fwexit;
static W word(const U *p){return (W)p[0]|(W)p[1]<<8|(W)p[2]<<16|(W)p[3]<<24;}
static Q addr(const U *p){return word(p)|((Q)word(p+4)<<32);}
static int valid(const U *p,W l){
 W sum=0;for(W i=0;i<l;i++)sum+=p[i];return !(sum&255);
}
static Q ids[8];
static W cores;
// Build each sender's target lists once. Use only RSS-independent Aff0 values.
static void make_rows(U *base){
 for(W a=0;a<8;a++){
  Q *row=(Q*)(base+80*a);
  row[0]=a<cores?ids[a]:~0ull;
  if(a>=cores)continue;
  W used=0;
  for(W b=0;b<cores;b++){
   if(a==b)continue;
   Q x=ids[b],key=((x&0xff00)<<8)|((x&0xff0000)<<16)|((x&0xff00000000ull)<<16);
   W k=1;
   while(k<=used&&(row[k]&~65535ull)!=key)++k;
   if(k>used)row[++used]=key;
   row[k]|=1ull<<(x&15);
  }
 }
}
static int topology(const U *sys){
 const U *tab=(void*)addr(sys+112),*r=0;
 Q n=addr(sys+104);if(!tab||n>256)return 0;
 for(Q i=0;i<n;i++,tab+=24)
  if(addr(tab)==0x11d3e4f18868e871ULL&&addr(tab+8)==0x81883cc7800022bcULL){r=(void*)addr(tab+16);break;}
 if(!r||addr(r)!=0x2052545020445352ULL||r[15]<2||word(r+20)!=36||!valid(r,20)||!valid(r,36))return 0;
 const U *x=(void*)addr(r+24);if(!x||word(x)!=0x54445358)return 0;
 W l=word(x+4);if(l<36||l>2084||(l-36)%8||!valid(x,l))return 0;
 W f=0,m=0;cores=0;
 for(W i=36;i<l;i+=8){
  const U *p=(void*)addr(x+i);if(!p)return 0;
  W sig=word(p),sz=word(p+4);
  if(sig==0x50434146){if(++f>1||sz<131||sz>4096||p[129]!=3||!valid(p,sz))return 0;}
  if(sig!=0x43495041)continue;
  if(++m>1||sz<44||sz>131072||!valid(p,sz))return 0;
  for(W j=44;j<sz;){
   const U *q=p+j;if(sz-j<2||q[1]<2||q[1]>sz-j)return 0;
   if(*q==11){
    if(q[1]<76)return 0;
    if(!(word(q+12)&1)){j+=q[1];continue;}
    Q id=addr(q+68)&0xff00ffffffULL;
    if(cores>=8||(id&0xf0))return 0;
    W k=cores;
    while(k&&ids[k-1]>id){ids[k]=ids[k-1];k--;}
    if(k&&ids[k-1]==id)return 0;
    ids[k]=id;cores++;
   }
   j+=q[1];
  }
 }
 return m&&f&&cores>=2&&ids[0]==0;
}
static void sync9(U *p,W len){
#ifndef TEST
 Q start=(Q)p&~31ULL;
 for(Q a=start;a<(Q)p+len;a+=32)__asm__ volatile("dc cvac,%0"::"r"(a):"memory");
 __asm__ volatile("dsb sy":::"memory");
 for(Q a=start;a<(Q)p+len;a+=32)__asm__ volatile("ic ivau,%0"::"r"(a):"memory");
 __asm__ volatile("dsb sy; isb":::"memory");
#endif
}
#include "layout.h"
static W branch(W from,W to){return 0x14000000u|(((to-from)>>2)&0x3ffffff);}
static W target(W at,W ins){
 W off=(ins&0x3ffffff)<<2;
 if(off&0x8000000)off|=0xf0000000;
 return at+off;
}
static W unique(U *p,const W *pattern,W count){
 W found=0;
 for(W i=lo;i<=hi-count*4;i+=4){
  if(word(p+i)!=pattern[0])continue;
  W j=1;while(j<count&&word(p+i+4*j)==pattern[j])++j;
  if(j==count){if(found)return 0;found=i;}
 }
 return found;
}
#define FIND(pattern) unique(p,pattern,sizeof(pattern)/4)
static W variant9;
static W install(U *p){
 variant9=0;
 W error=layout(p);if(error)return error;

 static const W dispatch[]={0xd10043ff,0xf90003e7,0xd4000002,0xf94003e7};
 W SITE=0,hvc=FIND(dispatch);
 if(!hvc)return 4;
 // Resolve literal references instead of relying on a fixed pool displacement.
 for(W i=lo+12;i<hi-12;i+=4){
  if(word(p+i)!=0xd63f01e0)continue;
  W result=word(p+i+4)&31;
  if(result<19||result>28||(word(p+i+4)&~31u)!=0x2a0003e0||
     (word(p+i+8)&0xff00001fu)!=(0x34000000u|result))continue;
  W matches=0,first=0;
  for(W back=12;back<=64&&back<=i-lo;back+=4){
   W at=i-back,ins=word(p+at);
   if((ins&0xff00001fu)!=0x18000000u)continue;
   W delta=(ins>>3)&0x1ffffc;
   if(delta&0x100000)delta|=0xffe00000u;
   W lit=at+delta;
   if(lit<lo||lit>hi-4||word(p+lit)!=0xc4000003)continue;
   if(!covered(p,at,i+11))continue;
   matches++;first=at;
  }
  if(matches!=1||first>i-12||word(p+i-8)!=0xaa0803ef)continue;
  W bl=word(p+i-4);
  if((bl>>26)!=37)continue;
  W dest=target(i-4,bl);
  int alt=ks&&dest==ks+64&&dest+24<=ksend;
  if(!alt&&(dest<lo||dest>hi-24||
      (word(p+dest)&0x9f00001f)!=0x90000010||
      (word(p+dest+4)&0xffc003ff)!=0xf9400210||
      word(p+dest+12)!=0xd346fdf1||word(p+dest+16)!=0xf2400dff))continue;
  if(SITE)return 4;
  SITE=i;variant9=alt;
 }
 W workers=0;
 for(W i=lo+16;i<hi-4;i+=4){
  if(word(p+i)!=(branch(i,hvc)|0x80000000u))continue;
  if(word(p+i-16)==0xd2800006&&word(p+i-12)==0xd2800005&&
     word(p+i-8)==0xd2800004&&word(p+i-4)==0xd3407c00)workers++;
 }
 if(!SITE||workers!=1)return 4;
 // The broadcast instruction must be unique and be bracketed by the
 // IRM construction and completion barrier within the same unwind record.
 W irq=0,reg=0;
 for(W i=lo;i<hi;i+=4){
  W op=word(p+i);
  if((op&~31u)!=0xd518cba0u)continue;
  if(irq||i<lo+12||i>hi-12)return 8;
  irq=i;reg=op&31;
 }
 if(!irq||reg==31||word(p+irq+4)!=0xd5033f9f||
    (word(p+irq+8)>>26)!=5)return 8;
 W tmp=(word(p+irq-4)>>5)&31;
 if(tmp==31||word(p+irq-4)!=(0xd3689c00u|(tmp<<5)|reg)||
    word(p+irq-8)!=(0xb2700000u|(tmp<<5)|tmp)||
    word(p+irq-12)!=(0x92400c00u|tmp))return 8;
 W exit=target(irq+8,word(p+irq+8));
 if(exit<lo||exit>=irq||!covered(p,exit,irq+11))return 10;
 // Verify both ends of the R4 timer redirect before touching the kernel.
 W t=(W)M[16],site=(W)M[15];
 if(t<lo||t>hi-24||site<lo||site>hi-8||
    ((t|site)&3)||word(p+site)!=branch(site,t)||word(p+t)!=0xa9bf47f0||
    (word(p+t+4)&~31u)!=0xd51be340||word(p+t+8)!=0xd2800030||
    word(p+t+12)!=0xd51be330||word(p+t+16)!=0xa8c147f0||
    (word(p+site+4)>>26)!=5)return 9;
 // R4 folds the original B into the thunk. Check its destination, not its PC.
 W resume=target(site+4,word(p+site+4));
 if(resume<lo||resume>=hi||(resume>=t&&resume<t+24)||
    resume==site||resume==site+4||word(p+t+20)!=branch(t+20,resume))return 9;
 if(!covered(p,SITE-8,SITE+11)||
    !covered(p,site<resume?site:resume,site>resume?site+7:resume+3))return 10;
 for(W i=0;i<sizeof(relay);i++)if(p[CODE+i])return 5;
 for(W i=0;i<7*128;i++)if(p[BOX+i])return 6;
 for(W i=0;i<sizeof(relay);i++)p[CODE+i]=relay[i];
 *(W*)(p+CODE+DELTA)=BOX-CODE;
 *(Q*)(p+CODE+LIT)=(Q)p+CODE+AP;
 make_rows(p+CODE+ROWS);
 *(W*)(p+CODE+SEND+8)=0xaa0003e9u|(reg<<16);
 *(W*)(p+CODE+TIMER-4)=branch(CODE+TIMER-4,irq+4);
 *(W*)(p+CODE+TIMER+4)=word(p+t+4);
 *(W*)(p+CODE+TIMER+36)=branch(CODE+TIMER+36,resume);
 sync9(p+CODE,sizeof(relay));
 *(volatile W*)(p+site)=branch(site,CODE+TIMER);
 sync9(p+site,4);
 *(volatile W*)(p+SITE)=0x94000000u|((CODE-SITE)/4);
 sync9(p+SITE,4);
 *(volatile W*)(p+irq)=branch(irq,CODE+SEND);
 sync9(p+irq,4);
 M[16]=CODE+TIMER;
 M[17]=irq;
 M[18]=((Q)SITE<<32)|cores;
 return 1;
}
#ifndef TEST
static Q finish(Q a,Q b,Q c,Q d,Q e,Q f){
 Q ret=fwexit(a,b,c,d,e,f);
 if(!ret&&M[14]==0x5234){
  W status=M[13]==1&&M[12]==0?install((U*)M[7]):7;
  if(status==1)M[19]=((Q)BOX<<32)|CODE;
  M[14]=0x5213ull|((Q)status<<16)|((Q)variant9<<24);
 }
 return ret;
}
extern Q baseline(Q,Q);
Q entry(Q image,Q system){
 if(topology((U*)system)){
  Fn *slot=(Fn*)(addr((U*)system+96)+24+26*8);
  fwexit=*slot;*slot=finish;
 }
 return baseline(image,system);
}
#endif
