import pefile,struct
import re
r=pefile.PE('r4.efi');a=pefile.PE('r9/add.efi')
out=bytearray(open('r4.efi','rb').read())
def w(fmt,at,v):struct.pack_into('<'+fmt,out,at,v)
delta=r.OPTIONAL_HEADER.SizeOfImage-4096
sy=lambda name:int(re.search(r'\b'+name+r'\s+([a-f0-9]+)',open('r9/map').read())[1],16)-a.OPTIONAL_HEADER.ImageBase+delta
assert not any(t.Size for t in a.OPTIONAL_HEADER.DATA_DIRECTORY)
for i,s in enumerate(a.sections):
 off=r.sections[-1].get_file_offset()+40*(i+1)
 assert not any(out[off:off+40]) and off+40<=1024
 out[off:off+40]=s.__pack__()
 w('8s',off,[b'.cpu9',b'.cfg9',b'.var9'][i])
 w('I',off+12,s.VirtualAddress+delta)
 w('I',off+20,len(out) if s.SizeOfRawData else 0)
 out+=s.get_data()
w('H',r.FILE_HEADER.get_field_absolute_offset('NumberOfSections'),6)
for name in ['SizeOfCode','SizeOfInitializedData','SizeOfUninitializedData']:
 w('I',r.OPTIONAL_HEADER.get_field_absolute_offset(name),getattr(r.OPTIONAL_HEADER,name)+getattr(a.OPTIONAL_HEADER,name))
w('I',r.OPTIONAL_HEADER.get_field_absolute_offset('SizeOfImage'),a.OPTIONAL_HEADER.SizeOfImage+delta)
w('I',r.OPTIONAL_HEADER.get_field_absolute_offset('AddressOfEntryPoint'),sy('entry'))
b=sy('baseline')
j=pefile.PE(data=bytes(out)).get_offset_from_rva(b)
assert out[j:j+4]==bytes.fromhex('00000014')
w('I',j,0x14000000|(((r.OPTIONAL_HEADER.AddressOfEntryPoint-b)//4)&0x3ffffff))
assert out[1024:18432]==open('r4.efi','rb').read()[1024:]
open('r9/COMPAT.EFI','wb').write(out)
print('efi size',len(out))
