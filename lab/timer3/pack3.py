from pathlib import Path
p=Path('lab/AndroidManifest.xml')
s=p.read_text().replace('package="dev.hyperwin.app"','package="dev.hyperwin.lab.timer5"').replace('android:authorities="dev.hyperwin.app.', 'android:authorities="dev.hyperwin.lab.timer5.').replace('dev.hyperwin.app.DYNAMIC_', 'dev.hyperwin.lab.timer5.DYNAMIC_').replace('android:label="HyperWin"','android:label="HyperWin Lab" android:debuggable="true"')
p.write_text(s)
d=Path('lab/smali/dev/hyperwin/app')
def replace_method(name,signature,result):
 p=d/(name+'.smali')
 s=p.read_text();i=s.index('\n',s.index('.method private final '+signature));j=s.index('.end method',i)
 p.write_text(s[:i]+'\n    .locals 0\n    '+result+'\n.end method'+s[j+11:])
replace_method('GuestAgent','registerDebugCommands(', 'return-void')
replace_method('AvfLaunch','debugFrameDump(', 'const/4 p0, 0x0\n    return-object p0')
replace_method('AvfLaunch','debugTapEnabled(', 'const/4 p0, 0x1\n    return p0')
p=d/'AvfLaunch$startDebugTap$1$frame$1.smali'
s=p.read_text();i=s.index('\n',s.index('move-result-object v0',s.index('->order(Ljava/nio/ByteOrder;)')))
p.write_text(s[:i]+'\n    invoke-static {v0}, Ldev/hyperwin/app/LabProbe;->sample(Ljava/nio/ByteBuffer;)V\n'+s[i:])
s=""".class public final Ldev/hyperwin/app/LabProbe;
.super Ljava/lang/Object;
.method public static sample(Ljava/nio/ByteBuffer;)V
    .locals 4
    new-instance v0, Ljava/lang/StringBuilder;
    invoke-direct {v0}, Ljava/lang/StringBuilder;-><init>()V
"""
for k,n in [(2,'pci'),(31,'round'),(44,'input'),(320,'create'),(321,'createStatus'),(322,'phase'),(323,'waitStatus'),(324,'ctl'),(325,'deltaLo'),(326,'deltaHi'),(327,'cntLo'),(328,'cntHi'),(329,'sample'),(330,'trigger'),(331,'pre'),(332,'post'),(333,'cpus'),(334,'freq'),(336,'restores'),(337,'driver'),(338,'beats')]:
 s+=f"""    const-string v1, " {n}="
    invoke-virtual {{v0, v1}}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    const v2, {hex(0xa00000+4*k)}
    invoke-virtual {{p0,v2}}, Ljava/nio/ByteBuffer;->getInt(I)I
    move-result v3
    invoke-static {{v3}}, Ljava/lang/Integer;->toHexString(I)Ljava/lang/String;
    move-result-object v1
    invoke-virtual {{v0, v1}}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
"""
s+='''    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;
    move-result-object v0
    const-string v1, "HWLab"
    invoke-static {v1,v0}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I
    return-void
.end method
'''
(d/'LabProbe.smali').write_text(s)

p=Path('lab/apktool.yml')
p.write_text(p.read_text().replace('versionName: 0.1.4','versionName: 0.1.4-lab3'))

