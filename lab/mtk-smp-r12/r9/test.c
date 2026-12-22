#define TEST
#include "init.c"
#include <stdio.h>
#include <assert.h>
#include <stdlib.h>
int main(){
 U *p=aligned_alloc(4096,0x124a000);assert(p);assert(fread(p,1,0x124a000,stdin)==0x124a000);
 assert(layout(p)==0);
 W t=M[16]=0x355498,s=M[15]=0x214994;
 W stub[]={0xa9bf47f0,word(p+s),0xd2800030,0xd51be330,0xa8c147f0,branch(t+20,0x214940)};
 __builtin_memcpy(p+t,stub,24);*(W*)(p+s)=branch(s,t);
 *(W*)(p+t+20)=branch(t+20,s+4);
 assert(install(p)==9&&word(p+CODE)==0);
 *(W*)(p+t+20)=stub[5];
 for(unsigned i=0;i<7;i++){
 W off=((W[]){0,0x4a6df4,CODE,BOX,0x4809ec,t+12,0x62d808})[i];p[off]^=1;
 W result=install(p);printf("%u=%u\n",i,result);
 assert(result==((W[]){2,4,5,6,8,9,4})[i]);p[off]^=1;}
 // Bad exception directory and insufficient space must fail before writing.
 U *h=p+word(p+60);
 W *dir=(W*)(h+160),saved=*dir;
 *dir=0xfffffffc;assert(install(p)==10);*dir=saved;
 U *first=h+24+(word(h+20)&65535);
 for(W i=0;i<(word(h+4)>>16);i++){
  U *sec=first+40*i;
  if(addr(sec)==0x747865742eULL){
   W oldsize=word(sec+8);
   *(W*)(sec+8)=0x475ffc;
   assert(install(p)==5);
   *(W*)(sec+8)=oldsize;
  }
 }
 assert(layout(p)==0&&word(p+CODE)==0);
 // Synthetic relocation and duplicate rejection.
 W old=0x4a6df4,newsite=0x400100;
 __builtin_memcpy(p+newsite-36,p+old-36,124);
 *(W*)(p+newsite-4)=branch(newsite-4,0x62e120)|0x80000000u;
 assert(install(p)==4&&word(p+CODE)==0);
 *(W*)(p+old)=0;
 W ip=0x4809e8,newip=0x410100;
 __builtin_memcpy(p+newip-0x84,p+ip-0x84,0x84+92);
 *(W*)(p+newip+72)=branch(newip+72,0x26b2c8)|0x80000000u;
 *(W*)(p+newip+84)=branch(newip+84,0x26c000)|0x80000000u;
 assert(install(p)==8&&word(p+CODE)==0);
 *(W*)(p+ip)=0;
 assert(install(p)==10);
 __builtin_memcpy(p+old-36,p+newsite-36,124);
 *(W*)(p+old-4)=branch(old-4,0x62e120)|0x80000000u;
 *(W*)(p+newsite)=0;
 *(W*)(p+ip)=0xb940f509;*(W*)(p+newip)=0;
 p[0x128]^=1;assert(install(p)==1);assert(install(p)!=1);
 assert(target(old,word(p+old))==CODE&&word(p+ip+4)==0x14000006);
 puts("relocation and duplicate checks PASS");free(p);
}
