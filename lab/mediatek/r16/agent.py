from pathlib import Path
s=Path('hwagent.c').read_text()
def swap(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
swap('static HANDLE touch_pipe, touch_proc;', 'static HANDLE touch_pipe, touch_proc;\n#include "bridge.h"')
swap('        send_frame(HW_AGENT_KEYBOARD, b + 1, 8, NULL, 0);','''        if(b[0]==44){
            DWORD size; BYTE data[LIMIT16];memcpy(&size,b+3,4);
            if(size>LIMIT16 || !read16(rd,data,size))break;
            if(unlocked16())send_frame(44,b+1,2,data,size);
            continue;
        }
        send_frame(HW_AGENT_KEYBOARD, b + 1, 8, NULL, 0);''')
swap('        c->n = rec[0]', '''        if(rec[0]>=40 && rec[0]<=42){
            DWORD size; WCHAR text[LIMIT16/2+1]; memcpy(&size,rec+1,4);
            if(size>LIMIT16 || (size&1) || !read16(in,(BYTE*)text,size))ExitProcess(0);
            text[size/2]=0;
            use16(rec[0],text,size);
            SecureZeroMemory(text,sizeof text);
            continue;
        }
        c->n = rec[0]''')
swap('static void on_frame(BYTE type, BYTE *p, DWORD len)\n{','''static void on_frame(BYTE type, BYTE *p, DWORD len)
{
    if(type>=40 && type<=43){handle16(type,p,len);return;}''')
swap('#include "hw_abi.h"', '#include "hw_abi.h"\n#undef HW_AGENT_VERSION\n#define HW_AGENT_VERSION 9')
Path('agent16.c').write_text(s)
