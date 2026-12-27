import copy,struct,zipfile,hashlib
from pathlib import Path
apk=Path('base/HyperWin-Lab-R15.apk')
assert hashlib.sha256(apk.read_bytes()).hexdigest()=='0a2cc0d9f7f68e95aff1fd5e039710947eb087d1f42365ce8d3b118e28b07ed9'
changes={'classes.dex':Path('lab/build/apk/classes.dex').read_bytes(),'assets/machine/guest/hwagent.exe':Path('hwagent.exe').read_bytes()}
agent=changes['assets/machine/guest/hwagent.exe']
assert agent[struct.unpack_from('<I',agent,60)[0]:][:6]==b'PE\0\0\x64\xaa'
assert b'labSend' in changes['classes.dex']
target='HyperWin-Lab-R16-unsigned.apk'
with zipfile.ZipFile(apk) as src:
    with zipfile.ZipFile(target,'w') as dst:
        for item in src.infolist():
            i=copy.copy(item);n=i.filename
            if n.startswith('META-INF/') and n.endswith(('.SF','.RSA','.DSA','.EC','MANIFEST.MF')):continue
            i.extra=b''
            if not i.compress_type:
                align=16384 if n.endswith('.so') else 4
                pad=-(dst.fp.tell()+34+len(n.encode()))%align
                i.extra=struct.pack('<HH',65535,pad)+bytes(pad)
            dst.writestr(i,changes.get(n,src.read(n)))
        dst.write('dex/classes.dex','classes2.dex',zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(target) as out:
        assert out.testzip() is None
        assert {n for n in out.namelist() if n not in src.namelist() or src.read(n)!=out.read(n)}==set(changes)|{'classes2.dex'}
