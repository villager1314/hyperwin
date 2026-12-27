"""Package the ARM64 boot driver from this run. Preserve R14 Mesa and Test 13 firmware."""
from pathlib import Path
import struct
p=Path('driver/viostor.sys').read_bytes()
pe=struct.unpack_from('<I',p,60)[0]
assert p[pe:pe+6]==b'PE\0\0\x64\xaa'
off,size=struct.unpack_from('<II',p,pe+24+112+32)
assert size>0 and off+size<=len(p)
assert all(k in p for k in (b'PollIntervalUs',b'DisableCompletionPoll'))
# Reuse R14's pinned packaging recipe and integrity checks.
s=Path('r14.py').read_text()
for before,after in [
 ('HyperWin-Lab-R14-unsigned','HyperWin-Lab-R15-unsigned'),
 ('b=src.read(info)',"""b=src.read(info)
            if n=='assets/machine/drivers/viostor.sys':
                assert hashlib.sha256(b).hexdigest()=='a1cabcb4fdea38edc47e3b7f9414bd3cfe248f4c2ad2c38844201cf10b4cfec8'
                b=Path('driver/viostor.sys').read_bytes()"""),
 ('for n,b in sorted(native.items()):',"""for lic in sorted(Path('driver').glob('LICENSE*.txt')):
            dst.write(lic,'assets/licenses/'+lic.name,zipfile.ZIP_DEFLATED)
        for n,b in sorted(native.items()):"""),
 ('assert z.read(i)==src.read(i.filename)',"""assert z.read(i)==(Path('driver/viostor.sys').read_bytes() if i.filename=='assets/machine/drivers/viostor.sys' else src.read(i.filename))""")]:
    assert s.count(before)==1
    s=s.replace(before,after)
exec(compile(s,'r14-packaging','exec'))
