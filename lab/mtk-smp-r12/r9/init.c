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
static int topology(const U *sys){
 const U *tab=(void*)addr(sys+112),*r=0;
 Q n=addr(sys+104);if(!tab||n>256)return 0;
 for(Q i=0;i<n;i++,tab+=24)
  if(addr(tab)==0x11d3e4f18868e871ULL&&addr(tab+8)==0x81883cc7800022bcULL){r=(void*)addr(tab+16);break;}
 if(!r||addr(r)!=0x2052545020445352ULL||r[15]<2||word(r+20)!=36||!valid(r,20)||!valid(r,36))return 0;
 const U *x=(void*)addr(r+24);if(!x||word(x)!=0x54445358)return 0;
 W l=word(x+4);if(l<36||l>2084||(l-36)%8||!valid(x,l))return 0;
 W f=0,m=0,mask=0;
 for(W i=36;i<l;i+=8){
  const U *p=(void*)addr(x+i);if(!p)return 0;
  W sig=word(p),sz=word(p+4);
  if(sig==0x50434146){if(++f>1||sz<131||sz>4096||p[129]!=3||!valid(p,sz))return 0;}
  if(sig!=0x43495041)continue;
  if(++m>1||sz<44||sz>131072||!valid(p,sz))return 0;
  for(W j=44;j<sz;){
   const U *q=p+j;if(sz-j<2||q[1]<2||q[1]>sz-j)return 0;
   if(*q==11){
    if(q[1]<76||!(word(q+12)&1))return 0;
    Q id=addr(q+68)&0xff00ffffffULL;
    if(id>7||(mask&(1u<<id)))return 0;
    mask|=1u<<id;
   }
   j+=q[1];
  }
 }
 return m&&f&&mask==255;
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
 static const W call[]={0xd63f01e0,0x2a0003f3};
 static const W dispatch[]={0xd10043ff,0xf90003e7,0xd4000002,0xf94003e7};
 W SITE=0,hvc=FIND(dispatch);
 if(!hvc)return 4;
 for(W i=lo+36;i<hi-88;i+=4){
  if(word(p+i)!=call[0]||word(p+i+4)!=call[1])continue;
  if(word(p+i-36)!=0x180003c0||word(p+i-16)!=0xf9402688||
     word(p+i+44)!=0x18000141||word(p+i+48)!=0xd2900060||
     word(p+i+84)!=0xc4000003)continue;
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
 static const W guard0[]={ 0x7100117f,0x54000400 };

 static const W guard1[]={ 0xb940f509,0x362800c9,0x90003c89,0x39557529,0x35000069,0x52800049,0x17ffffed,0x9102e3e8,0xf9005bf6,0x4f00e410,0x91040109,0xac814110,0xeb09011f,0x54ffffc1,0x794167e1,0xd0004c48,0x91028102,0x9102c3e0,0x97f7aa26,0xb949a641,0x9102c3e0,0x97f7ad71,0x1400004f };

 static const W guard2[]={ 0xf86a7808,0x8a290108,0xf82a7808,0xd65f03c0 };

 static const W guard3[]={ 0x92400c08,0xb2700108,0xd3689d0a,0xd518cbaa,0xd5033f9f };


 W ipi=0,remove=FIND(guard2);
 for(W a=lo+132;a<=hi-sizeof(guard1);a+=4){
  if(word(p+a)!=guard1[0])continue;
  W j=1;
  for(;j<sizeof(guard1)/4;j++){
   W mask=(j==18||j==21)?0xfc000000u:0xffffffffu;
   if((word(p+a+j*4)^guard1[j])&mask)break;
  }
  if(j==sizeof(guard1)/4){if(ipi)return 8;ipi=a;}
 }
 static const W copy_set[]={0x79400048,0x53003c2a,0xb900041f,0x7900040a};
 W copy=FIND(copy_set);

 if(ipi<lo+132||!copy||target(ipi+72,word(p+ipi+72))!=copy||!remove||!FIND(guard3)||
    word(p+ipi-0x84)!=guard0[0]||word(p+ipi-0x80)!=guard0[1]||
    target(ipi+84,word(p+ipi+84))+40!=remove)return 8;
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
 if(!covered(p,SITE-36,SITE+7)||!covered(p,ipi-132,ipi+91)||
    !covered(p,site<resume?site:resume,site>resume?site+7:resume+3))return 10;
 for(W i=0;i<sizeof(relay);i++)if(p[CODE+i])return 5;
 for(W i=0;i<7*128;i++)if(p[BOX+i])return 6;
 for(W i=0;i<sizeof(relay);i++)p[CODE+i]=relay[i];
 *(W*)(p+CODE+DELTA)=BOX-CODE;
 *(Q*)(p+CODE+LIT)=(Q)p+CODE+AP;
 *(W*)(p+CODE+TIMER+24)=branch(CODE+TIMER+24,t+16);
 sync9(p+CODE,sizeof(relay));
 *(volatile W*)(p+t+8)=branch(t+8,CODE+TIMER);
 sync9(p+t+8,4);
 *(volatile W*)(p+SITE)=0x94000000u|((CODE-SITE)/4);
 sync9(p+SITE,4);
 // Take the original TBZ fallback unconditionally. Only target mode 4 changes.
 *(volatile W*)(p+ipi+4)=0x14000006u;
 sync9(p+ipi+4,4);
 return 1;
}
#ifndef TEST
static Q finish(Q a,Q b,Q c,Q d,Q e,Q f){
 Q ret=fwexit(a,b,c,d,e,f);
 if(!ret&&M[14]==0x5234){
  W status=M[13]==1&&M[12]==0?install((U*)M[7]):7;
  if(status==1)M[19]=((Q)BOX<<32)|CODE;
  M[14]=0x5212ull|((Q)status<<16)|((Q)variant9<<24);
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
