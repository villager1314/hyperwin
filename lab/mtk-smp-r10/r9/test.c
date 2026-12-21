#define TEST
#include "init.c"
#include <stdio.h>
#include <assert.h>
#include <stdlib.h>
int main(){
 U *p=aligned_alloc(4096,0x124a000);assert(p);assert(fread(p,1,0x124a000,stdin)==0x124a000);
 for(unsigned i=0;i<4;i++){
 W off=((W[]){0x128,SITE,CODE,BOX})[i];p[off]^=1;
 assert(install(p)==((W[]){2,4,5,6})[i]);p[off]^=1;}
 p[0x4809ec]^=1;assert(install(p)==8 && word(p+SITE)==0xd63f01e0 && word(p+CODE)==0);p[0x4809ec]^=1;
 W *branch=(W*)(p+SITE-4);
 *branch=0x94196495;assert(install(p)==4&&differences==4&&observed9==*branch);
 *branch=0x94196494; p[SITE]^=1;assert(install(p)==4&&differences==8&&variant9==1);p[SITE]^=1;
 p[0x4a6dd0]^=1;p[0x62d808]^=1;assert(install(p)==4&&differences==513);p[0x4a6dd0]^=1;p[0x62d808]^=1;
 assert(install(p)==1 && *branch==0x94196494 && variant9==1);assert(install(p)==4);
 printf("kernel checks passed\n");free(p);
}
