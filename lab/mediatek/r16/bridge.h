#include "zone.h"
/* 40=type UTF16LE, 41=put clipboard, 42=get, 43=time, 44=reply */
#define LIMIT16 32768u
static BOOL report(const BYTE *, DWORD);
static BOOL read16(HANDLE h, BYTE *p, DWORD n) {
    DWORD got;
    while(n) {
        if(!ReadFile(h,p,n,&got,NULL)||!got)return FALSE;
        p+=got;n-=got;
    }
    return TRUE;
}
static BOOL unlocked16(void) {
    return !InterlockedCompareExchange(&session_locked,0,0);
}
static BOOL desktop16(void) {
    HDESK h=OpenInputDesktop(0,FALSE,DESKTOP_READOBJECTS);
    WCHAR name[64]={0}; DWORD n;
    if(!h)return FALSE;
    BOOL ok=GetUserObjectInformationW(h,UOI_NAME,name,sizeof name,&n);
    CloseDesktop(h);
    return ok && !_wcsicmp(name,L"Default");
}
static void reply16(BYTE op,BYTE ok,const void *src,DWORD size) {
    BYTE *b=malloc(9+size);
    if(!b)return;
    memset(b,0,9); b[0]=44; b[1]=op;b[2]=ok;
    memcpy(b+3,&size,4);
    if(size)memcpy(b+9,src,size);
    report(b,9+size);
    free(b);
}
static void use16(BYTE op,WCHAR *text,DWORD size) {
    BOOL ok=FALSE;
    DWORD count=size/2;
    if(!desktop16()){reply16(op,0,NULL,0);return;}
    if(op==40){
        INPUT in[64];
        DWORD pos=0;
        while(pos<count){
            DWORD j=0;
            while(j<64 && pos<count){
                WCHAR c=text[pos++];
                INPUT k={0};
                k.type=INPUT_KEYBOARD;k.ki.wScan=c;k.ki.dwFlags=KEYEVENTF_UNICODE;
                in[j++]=k;k.ki.dwFlags|=KEYEVENTF_KEYUP;in[j++]=k;
            }
            if(SendInput(j,in,sizeof(INPUT))!=j){reply16(op,0,NULL,0);return;}
        }
        return;
    }
    HWND win=CreateWindowExW(0,L"STATIC",L"",0,0,0,0,0,HWND_MESSAGE,NULL,NULL,NULL);
    if(!win){reply16(op,0,NULL,0);return;}
    for(int i=0;i<5;i++){
        if(OpenClipboard(win)){
            if(op==41 && size){
                HGLOBAL mem=GlobalAlloc(GMEM_MOVEABLE|GMEM_ZEROINIT,size+2);
                void *p=mem?GlobalLock(mem):NULL;
                if(p){
                    memcpy(p,text,size); GlobalUnlock(mem);
                    ok=EmptyClipboard() && SetClipboardData(CF_UNICODETEXT,mem)!=NULL;
                }
                if(!ok && mem)GlobalFree(mem);
            }else if(op==42){
                HANDLE mem=GetClipboardData(CF_UNICODETEXT);
                WCHAR *p=mem?GlobalLock(mem):NULL;
                if(p){
                    SIZE_T cap=GlobalSize(mem)/2,n=0;
                    while(n<cap && n<=LIMIT16/2 && p[n])n++;
                    if(n && n<cap && n<=LIMIT16/2){size=(DWORD)n*2;memcpy(text,p,size);ok=TRUE;}
                    GlobalUnlock(mem);
                }
            }
            CloseClipboard();break;
        }
        Sleep(8);
    }
    DestroyWindow(win);
    reply16(op,ok,text,ok && op==42?size:0);
}
static void handle16(BYTE op,BYTE *p,DWORD len) {
    BYTE ans[2]={op,0};
    if(!unlocked16() || len>LIMIT16 || (len&1))goto done;
    if(op==43){
        ans[1]=clock16(p,len);
    }else if(op<=42 && (op==42?len==0:len>0)){
        BYTE header[TOUCH_RECORD]={0};DWORD n=0;
        header[0]=op;memcpy(header+1,&len,4);
        EnterCriticalSection(&touch_lock);
        BOOL ok=touch_pipe && WriteFile(touch_pipe,header,sizeof header,&n,NULL) && n==sizeof header &&
            (!len || (WriteFile(touch_pipe,p,len,&n,NULL)&& n==len));
        if(!ok && touch_pipe){CloseHandle(touch_pipe);touch_pipe=NULL;}
        LeaveCriticalSection(&touch_lock);
        if(ok)return;
    }
done:
    send_frame(44,ans,2,NULL,0);
}
