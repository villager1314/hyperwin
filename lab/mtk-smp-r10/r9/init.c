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
#define SITE 0x4a6df4
#define CODE 0x675a00
#define BOX 0xe07c80
static W differences,observed9,variant9;
static W install(U *p){
 differences=observed9=variant9=0;
 if(!p||((Q)p&4095)||p[0]!='M'||p[1]!='Z')return 2;
 W pe=word(p+60);if(pe<64||pe>1024)return 2;
 U *h=p+pe;
 if(word(h)!=0x4550||h[4]!=0x64||h[5]!=0xaa||word(h+8)!=0x409ce488||word(h+80)!=0x124a000)return 2;
 W n=h[6]+256u*h[7],off=24+h[20]+256u*h[21],bits=0;
 if(n>96||pe+off+40*n>4096)return 3;
 for(W i=0;i<n;i++){
  U *s=h+off+40*i;W va=word(s+12),l=word(s+8),fl=word(s+36);
  if(va==0x200000&&l==0x475974&&fl==0x68000020&&word(s+16)==0x475a00)bits|=1;
  if(va==0xc00000&&l==0x207c08&&fl==0xc8000040)bits|=2;
 }
 if(bits!=3)return 3;
 static const W checks[][2]={{0x4a6dd0,0x180003c0},{0x4a6de4,0xf9402688},{0x4a6df0,0x94061ccc},{SITE,0xd63f01e0},{SITE+4,0x2a0003f3},{0x4a6e20,0x18000141},{0x4a6e24,0xd2900060},{0x4a6e48,0xc4000003},{0x4969d0,0x94065b8c},{0x62d808,0xd4000002}};
 /* The supplied kernel's dynamic function override records a second
    legitimate BL destination for this exact caller. Never rewrite it. */
 for(W i=0;i<sizeof(checks)/sizeof(*checks);i++){
  W value=word(p+checks[i][0]);
  if(value==checks[i][1])continue;
  if(checks[i][0]==0x4a6df0 && value==0x94196494u){variant9=1;continue;}
  if(!differences)observed9=value;
  differences|=1u<<i;
 }
 if(differences)return 4;
 // Check all-other dispatch, mask construction, self removal and SGI writer.
 static const W guard0[]={ 0x7100117f,0x54000400 };
 for(W i=0;i<sizeof(guard0)/4;i++)if(word(p+0x480964+4*i)!=guard0[i])return 8;
 static const W guard1[]={ 0xb940f509,0x362800c9,0x90003c89,0x39557529,0x35000069,0x52800049,0x17ffffed,0x9102e3e8,0xf9005bf6,0x4f00e410,0x91040109,0xac814110,0xeb09011f,0x54ffffc1,0x794167e1,0xd0004c48,0x91028102,0x9102c3e0,0x97f7aa26,0xb949a641,0x9102c3e0,0x97f7ad71,0x1400004f };
 for(W i=0;i<sizeof(guard1)/4;i++)if(word(p+0x4809e8+4*i)!=guard1[i])return 8;
 static const W guard2[]={ 0xf86a7808,0x8a290108,0xf82a7808,0xd65f03c0 };
 for(W i=0;i<sizeof(guard2)/4;i++)if(word(p+0x26c028+4*i)!=guard2[i])return 8;
 static const W guard3[]={ 0x92400c08,0xb2700108,0xd3689d0a,0xd518cbaa,0xd5033f9f };
 for(W i=0;i<sizeof(guard3)/4;i++)if(word(p+0x4aaffc+4*i)!=guard3[i])return 8;

 for(W i=0;i<sizeof(relay);i++)if(p[CODE+i])return 5;
 for(W i=0;i<7*128;i++)if(p[BOX+i])return 6;
 for(W i=0;i<sizeof(relay);i++)p[CODE+i]=relay[i];
 *(Q*)(p+CODE+LIT)=(Q)p+CODE+AP;
 sync9(p+CODE,sizeof(relay));
 *(volatile W*)(p+SITE)=0x94000000u|((CODE-SITE)/4);
 sync9(p+SITE,4);
 // Take the original TBZ fallback unconditionally. Only target mode 4 changes.
 *(volatile W*)(p+0x4809ec)=0x14000006u;
 sync9(p+0x4809ec,4);
 return 1;
}
#ifndef TEST
static Q finish(Q a,Q b,Q c,Q d,Q e,Q f){
 Q ret=fwexit(a,b,c,d,e,f);
 if(!ret&&M[14]==0x5234){
  W status=M[13]==1&&M[12]==0?install((U*)M[7]):7;
  if(status==4)M[19]=(M[19]&0xffffffffull)|((Q)observed9<<32);
  M[14]=0x5210ull|((Q)status<<16)|((Q)variant9<<24)|((Q)differences<<32);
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
