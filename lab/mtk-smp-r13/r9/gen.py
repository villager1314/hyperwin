import struct
b=open('r9/relay.o','rb').read()
t=struct.unpack_from('<Q',b,40)[0];s=struct.unpack_from('<H',b,58)[0];num=struct.unpack_from('<H',b,60)[0]
for i in range(1,num):
 a=t+s*i;typ,fl=struct.unpack_from('<IQ',b,a+4)
 assert typ not in (4,9)
 if fl&4:
  x,n=struct.unpack_from('<QQ',b,a+24);code=b[x:x+n]
off=code.index(struct.pack('<Q',0x52390000f00dcafe))
ap=code.index(bytes.fromhex('a90038d5'))
print(off,ap,len(code))
open('r9/relay.h','w').write('#define LIT %d\n#define AP %d\nstatic const unsigned char relay[]={%s};\n'%(off,ap,','.join(map(str,code))))
assert code[-4:]==bytes.fromhex('00000014')
with open('r9/relay.h','a') as f:f.write('#define TIMER %d\n'%(len(code)-40))
with open('r9/relay.h','a') as f:f.write('#define DELTA %d\n'%code.index(struct.pack('<I',0xabba1234)))

send=code.index(bytes.fromhex('e92bbda9'))
assert code[send+8:send+12]==bytes.fromhex('e90300aa')
assert not any(code[send-640:send])
open('r9/relay.h','a').write(f'#define SEND {send}\n#define ROWS {send-640}\n')
