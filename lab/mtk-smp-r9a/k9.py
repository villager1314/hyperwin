import pefile,capstone as c,zipfile,struct,sys
z=zipfile.ZipFile("input/kernel.zip")
p=pefile.PE(data=z.read("ntoskrnl.exe"),fast_load=True)
d=p.get_memory_mapped_image()
md=c.Cs(c.CS_ARCH_ARM64,c.CS_MODE_ARM)
def dis(a,n):
 for i in md.disasm(d[a:a+n*4],a):print('%x'%i.address,i.mnemonic,i.op_str)
