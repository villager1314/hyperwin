from merge9 import *
import os
alt=int(os.getenv("ALTERNATE","0"))
if alt:d=d[:0x4a6df0]+struct.pack("<I",0x94196494)+d[0x4a6df4:]
import unicorn as u
from unicorn.arm64_const import *
P=0x100000000;V=0xffff800001000000;F=0x1ea770000;S=0x84000000;M=0x13ef00100
def q(n):return struct.pack('<Q',n)
def w32(n):return struct.pack('<I',n)
def tab(sig,n):
 t=bytearray(n);t[0:4]=sig;t[4:8]=w32(n);return t
def fix(t):t[9]=(-sum(t))%256;return bytes(t)
def emulator(n):
 e=u.Uc(u.UC_ARCH_ARM64,u.UC_MODE_ARM)
 e.mem_map(F,0x20000);e.mem_write(F,pefile.PE('r9/COMPAT.EFI').get_memory_mapped_image())
 e.mem_map(S,0x100000);e.mem_map(M-0x100,4096)
 st=S+4096;bs=S+8192;cfg=S+12288;rs=S+16384;xs=S+20480;fa=S+24576;ma=S+28672
 e.mem_write(st+96,q(bs)+q(1)+q(cfg))
 e.mem_write(cfg,bytes.fromhex('71e86888f1e4d311bc220080c73c8881')+q(rs))
 t=bytearray(36);t[:8]=b'RSD PTR ';t[15]=2;t[8]=(-sum(t))%256;t[20]=36;t[24:32]=q(xs);t[32]=(-sum(t))%256;e.mem_write(rs,bytes(t))
 t=tab(b'XSDT',52);t[36:]=q(fa)+q(ma);e.mem_write(xs,fix(t))
 t=tab(b'FACP',148);t[129]=3;e.mem_write(fa,fix(t))
 t=tab(b'APIC',44+80*n)
 for i in range(n):
  j=44+i*80;t[j]=11;t[j+1]=80;t[j+12]=1;t[j+68]=i
 e.mem_write(ma,fix(t));exitptr=bs+24+26*8;e.mem_write(exitptr,q(S))
 e.reg_write(UC_ARM64_REG_SP,S+0xf0000);e.reg_write(UC_ARM64_REG_X1,st);e.reg_write(UC_ARM64_REG_LR,S+16)
 e.emu_start(F+sy('entry'),F+0x3be4,count=50000)
 assert e.reg_read(UC_ARM64_REG_PC)==F+0x3be4
 assert e.mem_read(exitptr,8)==q(F+sy('finish') if n==8 else S)
 return e
for n in [1,2,4,7,8]:e=emulator(n)
e.mem_map(P,0x1300000);e.mem_write(P,d);e.mem_write(M+56,q(P));e.mem_write(M+104,q(1)+q(0x5234))
shift=int(os.getenv('SHIFT','0'))
if shift:
 # Synthetic layout only, not a second kernel. Move both storage locations.
 e.mem_write(P+p.OPTIONAL_HEADER.get_field_absolute_offset('SizeOfImage'),w32(0x124c000))
 for section in p.sections:
  if section.Name.startswith(b'.text'):
   e.mem_write(P+section.get_file_offset()+8,w32(0x475af0))
  if section.Name.startswith(b'.data'):
   e.mem_write(P+section.get_file_offset()+8,w32(0x207b88))
t=0x355498;ts=0x214994
def jump(x,y):return w32(0x14000000|(((y-x)//4)&0x3ffffff))
e.mem_write(M+120,q(ts)+q(t))
# Run the R4 stub generator in the linked firmware. Skip cache maintenance only.
resume=0x214940
for reg,val in [(0,P+t),(13,P+ts),(14,P+resume),(25,P),(10,0xd51be330)]:
 e.reg_write(UC_ARM64_REG_X0+reg,val)
for start,end in [(0x3a20,0x3afc),(0x3b00,0x3b10)]:
 e.emu_start(F+start,F+end,count=160)
 assert e.reg_read(UC_ARM64_REG_PC)==F+end
print('R4 thunk',e.mem_read(P+t,24).hex(),flush=True)
assert e.mem_read(P+ts,4)==jump(ts,t)
assert e.mem_read(P+t+20,4)==jump(t+20,resume)
e.mem_write(S,bytes.fromhex("000080d2c0035fd6"))
e.reg_write(UC_ARM64_REG_LR,S+16);e.emu_start(F+sy('finish'),S+16,count=160000000)
assert e.mem_read(M+112,8)==q(0x15212+(alt<<24)),e.mem_read(M+112,8)
assert e.mem_read(P+0x4a6df0,4)==d[0x4a6df0:0x4a6df4]
print('linked EFI: topology guard and real memory image passed')
V=0x300000000
e.mem_map(V,0x1300000);e.mem_write(V,bytes(e.mem_read(P,len(d))))
site=0x4a6df4;code=0x675a00+shift*256;box=0xe07c80-shift*128
assert e.mem_read(M+152,8)==q((box<<32)|code)
print('slots',hex(code),hex(box))
entry=P+code+192
calls=[];results=[]
def hook(e,pc,size,user):
 if pc==S+64:
  calls.append([e.reg_read(UC_ARM64_REG_X0+i) for i in range(4)])
  for i in range(1,18):e.reg_write(UC_ARM64_REG_X0+i,0)
  e.reg_write(UC_ARM64_REG_X0,results.pop(0)&((1<<64)-1));e.reg_write(UC_ARM64_REG_PC,e.reg_read(UC_ARM64_REG_LR))
 if pc==entry:
  e.reg_write(UC_ARM64_REG_X9,0x80000000+core);e.reg_write(UC_ARM64_REG_PC,pc+4)
e.hook_add(u.UC_HOOK_CODE,hook)
def launch(core,rc,second=None):
 args=[0xc4000003,core,0x81000000+4096*core,0xabcde00000000000+core]
 results[:]=[rc]+([] if second is None else [second]);calls.clear()
 for i,a in enumerate(args):e.reg_write(UC_ARM64_REG_X0+i,a)
 e.reg_write(UC_ARM64_REG_X15,S+64)
 e.emu_start(V+site,V+site+4,count=150)
 assert not results and calls[0]==args and e.reg_read(UC_ARM64_REG_SP)==S+0xf0000
 assert e.reg_read(UC_ARM64_REG_X0)==((rc if second is None else second)&((1<<64)-1))
 if second is not None:assert calls[1]==[0xc4000003,core,entry,0]
 return args
for rc in [0,-1,-4,-5,-6]:launch(1,rc)
for core in [0,8]:launch(core,-2)
e.mem_map(0x81000000,0x10000)
for core in range(1,8): launch(core,-2,0)
e.mem_write(P+box,bytes(e.mem_read(V+box,896)))
for core in [5,1,4,3,7,6,2]:
 e.reg_write(UC_ARM64_REG_X0,0);dest=0x81000000+4096*core
 e.emu_start(entry,dest,count=50)
 assert e.reg_read(UC_ARM64_REG_PC)==dest and e.reg_read(UC_ARM64_REG_X0)==0xabcde00000000000+core
assert bytes(e.mem_read(M+96,8))==bytes.fromhex('a1a2a3a4a5a6a700')
launch(1,-2)
print('7 per-CPU slots, zero context retry, out-of-order APs, original results and repeat guard passed')
# Exercise the exported kernel's CPU_ON worker with simulated platform responses.
def platform(cpu,pc,size,user):
 if pc==V+0x62e120:cpu.reg_write(UC_ARM64_REG_PC,cpu.reg_read(UC_ARM64_REG_LR))
 if pc==V+0x62d808:
  calls.append([cpu.reg_read(UC_ARM64_REG_X0+i) for i in range(4)])
  cpu.reg_write(UC_ARM64_REG_X0,results.pop(0)&((1<<64)-1))
  cpu.reg_write(UC_ARM64_REG_PC,pc+4)
e.hook_add(u.UC_HOOK_CODE,platform)
e.mem_write(S+0x30048,q(V+0x496990));e.mem_write(S+0x30068,w32(1))
for scenario in [[0],[-2,0]]:
 e.mem_write(V+box,bytes(896));results[:]=scenario;calls.clear()
 for i,a in enumerate([S+0x30000,1,0x81001000,0x12345678]):e.reg_write(UC_ARM64_REG_X0+i,a)
 e.reg_write(UC_ARM64_REG_LR,S+16)
 e.emu_start(V+0x4a6da0,S+16,count=500)
 assert e.reg_read(UC_ARM64_REG_PC)==S+16 and not results and e.reg_read(UC_ARM64_REG_X0)==0
 print('guest path',calls)
 assert calls[0]==[0xc4000003,1,0x81001000,0x12345678] and len(calls)==len(scenario)
 if len(scenario)==2:assert calls[1]==[0xc4000003,1,entry,0]
assert e.mem_read(V+0x4809ec,4)==w32(0x14000006)
e.mem_write(V+0xd97e60,q(S+0x50000))
e.mem_write(S+0x50000,b''.join(w32(i) for i in range(8)))
for mask in [3,0x55,0xff]:
 for core in range(8):
  e.mem_write(V+0xe0a0a0,q(0x10001)+q(mask))
  e.mem_write(S+0x609a4,w32(core))
  e.reg_write(UC_ARM64_REG_X18,S+0x60000)
  e.reg_write(UC_ARM64_REG_SP,S+0x80000)
  e.reg_write(UC_ARM64_REG_X22,0x10000)
  e.reg_write(UC_ARM64_REG_X8,S+0x70000)
  e.mem_write(S+0x700f4,w32(0x82b))
  e.emu_start(V+0x4809e8,V+0x480b7c,count=400)
  assert e.reg_read(UC_ARM64_REG_PC)==V+0x480b7c
  assert e.mem_read(S+0x800b8,8)==q(mask&~(1<<core))
print('24 native affinity tests PASS')
# Exercise the real linked guest path with modeled timer register access.
for ctl in range(8):
 cpu=u.Uc(u.UC_ARCH_ARM64,u.UC_MODE_ARM)
 for base in [ts,t,code]:
  page=base&~4095
  cpu.mem_map(page,4096);cpu.mem_write(page,bytes(e.mem_read(P+page,4096)))
 cpu.mem_map(S,4096);cpu.reg_write(UC_ARM64_REG_SP,S+256)
 cpu.reg_write(UC_ARM64_REG_X16,0x1234);cpu.reg_write(UC_ARM64_REG_X17,0xabcd)
 writes=[]
 def timer_access(c,pc,size,user):
  ins=int.from_bytes(c.mem_read(pc,4),'little')
  if ins==0xd53be330:c.reg_write(UC_ARM64_REG_X16,ctl)
  elif ins==0xd51be330:writes.append(c.reg_read(UC_ARM64_REG_X16))
  elif ins!=0xd51be34a:return
  c.reg_write(UC_ARM64_REG_PC,pc+4)
 cpu.hook_add(u.UC_HOOK_CODE,timer_access)
 cpu.emu_start(ts,resume,count=24)
 assert cpu.reg_read(UC_ARM64_REG_PC)==resume
 assert writes==([ctl&~2] if ctl&3==3 else []),(ctl,writes)
 assert cpu.reg_read(UC_ARM64_REG_X16)==0x1234 and cpu.reg_read(UC_ARM64_REG_X17)==0xabcd and cpu.reg_read(UC_ARM64_REG_SP)==S+256
print('timer states 0..7, return and register preservation PASS')
