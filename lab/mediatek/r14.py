"""Run from lab/mediatek with Python 3.11+, curl, binutils and dpkg-deb.
Packages Test 13 with Lab identity. Optional PanVK dependencies live in
the APK, only the ICD is imported from the separate ZIP. No Termux runtime.
Use the original Lab signing key. Reinstalling Windows is not part of this build.
"""
import hashlib, re, struct, zipfile, subprocess as sp, copy, json, shlex
from pathlib import Path
from tools.package import manifest, resources
from concurrent.futures import ThreadPoolExecutor
if not __debug__:
    raise SystemExit("Run with checks enabled")
root = Path('build/r14')
root.mkdir(parents=True, exist_ok=True)
lock = """
fetch drv 328cdbf288f69ff55612c4c7d5e85037852ae9d10eed87750e56b78aa8500108 'https://github.com/Alhkxsj/mesa/releases/download/kbase-20261208/panvk-vulkan-termux-aarch64.deb'
fetch libandroid-shmem 0da3a24d558b93c92bcf8d611e0826a99ff96e396b148e6cdf33b47c47c57ff6 'https://packages.termux.dev/apt/termux-main/pool/main/liba/libandroid-shmem/libandroid-shmem_0.7_aarch64.deb'
fetch libandroid-support f2f145d6135ad4843ac9670153be3e3944dc1e6f1736d46d2306c28f2b86f517 'https://packages.termux.dev/apt/termux-main/pool/main/liba/libandroid-support/libandroid-support_29-1_aarch64.deb'
fetch libdisplay-info 6ff6d3a10ced70518860687281ccb9ed48e9cac1e696193332043a81c34ba6ed 'https://packages.termux.dev/apt/termux-main/pool/main/libd/libdisplay-info/libdisplay-info_0.4.0_aarch64.deb'
fetch libdrm 0cbe82140cf325c15473fbf53a3711fc7a2fb88e36a3eea58a3267c461ab4a17 'https://packages.termux.dev/apt/termux-main/pool/main/libd/libdrm/libdrm_2.4.134_aarch64.deb'
fetch libexpat ac744cb7cd047997da4410ca11d356ca9c952aa474b14a0032414d5677e0fbf1 'https://packages.termux.dev/apt/termux-main/pool/main/libe/libexpat/libexpat_2.11.0_aarch64.deb'
fetch libx11 c5206ee9cc26a63985d110b57bc24f23c7c97505e6100c4d6a8547a1aeed5532 'https://packages.termux.dev/apt/termux-main/pool/main/libx/libx11/libx11_1.8.14_aarch64.deb'
fetch libxau 2d86bed61ce89dd8fdb55e565aede10155f2ce3adaccb61d5f1375aec3314083 'https://packages.termux.dev/apt/termux-main/pool/main/libx/libxau/libxau_1.0.12-2_aarch64.deb'
fetch libxcb 191c3642b6a8c754bc75b69b94a81858ecb5f18766dc085aff55559b8087ad34 'https://packages.termux.dev/apt/termux-main/pool/main/libx/libxcb/libxcb_1.17.0-1_aarch64.deb'
fetch libxdmcp caea0cf5c0028af0840774094b8900ef7afffd8f9bbd7b1abfbe66851f0d6077 'https://packages.termux.dev/apt/termux-main/pool/main/libx/libxdmcp/libxdmcp_1.1.5-2_aarch64.deb'
fetch libxshmfence 7644c2969c2ce4d763785bd2a85eb32ccf8e5ad40228cd92b193f7edb6398d92 'https://packages.termux.dev/apt/termux-main/pool/main/libx/libxshmfence/libxshmfence_1.3.3-1_aarch64.deb'
fetch xcb-util-keysyms c472ec62b4d7da8056ab0016f159a53025ef3e27eef18d2f950e06d5928be067 'https://packages.termux.dev/apt/termux-x11/pool/main/x/xcb-util-keysyms/xcb-util-keysyms_0.4.1-1_aarch64.deb'
fetch zlib e3027565ae50bcd8ba5113c988b589754ae192c9cc3e6afbe3e4ed7c06b2598e 'https://packages.termux.dev/apt/termux-main/pool/main/z/zlib/zlib_1.4_aarch64.deb'
fetch zstd c487af7d68664585cc5187330acc7a7a054614cb742fcbb1d8a62e214bb3368a 'https://packages.termux.dev/apt/termux-main/pool/main/z/zstd/zstd_1.6.0_aarch64.deb'
fetch base 56b5ea3ef7edf4342164f159dd2859120ca8b392613ce3918cf8c42455f07247 https://github.com/nanofuxion/hyperwin/releases/download/v0.1.4-issue3-test/hyperwin-0.1.4-issue3-test13.apk
"""
def fetch(line):
    _, name, digest, url = shlex.split(line)
    path = root / (name + '.deb' if name != 'base' else 'test13.apk')
    if not path.exists():
        sp.run(['curl','-fsSL','--retry','3','--max-time','180',url,'-o',str(path)],check=True)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, name
    if name != 'base':
        sp.run(['dpkg-deb','-x',path,root/name],check=True)

with ThreadPoolExecutor(5) as pool:
    list(pool.map(fetch,lock.strip().splitlines()))

def dynamic(p):
    return sp.check_output(['readelf','-dW',p],text=True,env={'LC_ALL':'C','PATH':'/usr/bin:/bin'})

platform={'libc.so','libdl.so','liblog.so','libm.so','libc++_shared.so'}
def needed(d):
    return set(re.findall(r'NEEDED.*?\[(.*?)\]',d))-platform

files={p.name:p for p in root.glob('*/data/data/*/files/usr/lib/*.so*')}
driver='libvulkan_panfrost.so'
stack=[driver]
libs={}
while stack:
    name=stack.pop()
    if name in libs:
        continue
    p=files[name]
    d=dynamic(p)
    assert 'AArch64' in sp.check_output(['readelf','-h',p],text=True)
    libs[name]=(p,d)
    stack.extend(needed(d))
# Private SONAMEs prevent collisions with unrelated renderer dependencies.
alias={n:'libp%02d.so'%i for i,n in enumerate(sorted(libs)) if n!=driver}
def replace(b, old, new):
    a=old.encode()+b'\0'
    assert a in b and len(new)<=len(old), (old,new)
    return b.replace(a,new.encode().ljust(len(a),b'\0'))

native={}
for n,(p,d) in libs.items():
    b=p.read_bytes()
    for old in needed(d) | ({n} if n!=driver and 'SONAME' in d else set()):
        b=replace(b,old,alias[old])
    for path in re.findall(r'RUNPATH.*?\[(.*?)\]',d):
        b=replace(b,path,'$ORIGIN')
    out=root/alias.get(n,n)
    out.write_bytes(b)
    assert needed(dynamic(out))=={alias[a] for a in needed(d)}
    if n!=driver:
        native['lib/arm64-v8a/'+alias[n]]=b
with zipfile.ZipFile(root/'PanVK_G925_R14.zip','w',zipfile.ZIP_DEFLATED) as z:
    z.writestr('meta.json',json.dumps(dict(name='PanVK G925 Lab R14',libraryName=driver)))
    z.write(root/driver,driver)
    z.writestr('SOURCES.txt',lock)
target=root/'HyperWin-Lab-R14-unsigned.apk'
def add(z,info,b):
    info.extra=b''
    if info.compress_type==0:
        alignment=16384 if info.filename.endswith('.so') else 4
        pad=-(z.fp.tell()+30+len(info.filename.encode()))%alignment
        if pad:
            pad=(pad-4)%alignment
            info.extra=struct.pack('<HH',0xffff,pad)+bytes(pad)
    z.writestr(info,b)

with zipfile.ZipFile(root/'test13.apk') as src:
    assert not native.keys() & set(src.namelist())
    with zipfile.ZipFile(target,'w') as dst:
        for info in src.infolist():
            n=info.filename
            if n.startswith('META-INF/') and n.endswith(('.SF','.RSA','.DSA','.EC','MANIFEST.MF')):
                continue
            b=src.read(info)
            if n=='AndroidManifest.xml':
                b=manifest(b)
            if n=='resources.arsc':
                b=resources(b)
            add(dst,copy.copy(info),b)
        for n,b in sorted(native.items()):
            add(dst,zipfile.ZipInfo(n),b)
        dst.writestr('assets/panvk-sources.txt',lock,zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
        for i in z.infolist():
            if i.filename in src.namelist() and i.filename not in ('AndroidManifest.xml','resources.arsc'):
                assert z.read(i)==src.read(i.filename)
            if not i.compress_type:
                assert (i.header_offset+30+len(i.filename.encode())+len(i.extra))%(16384 if i.filename.endswith('.so') else 4)==0
        assert z.read('assets/machine/efi/COMPAT.EFI') in z.read('assets/setup-esp.img')
print('Test13 payload verified, private PanVK libraries:',len(native))
