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

from pathlib import Path
d=Path('lab/smali/dev/hyperwin/app')
p=d/'MainActivity.smali'
s=p.read_text()
i=s.index('    .line 241',s.index(' onCreate(Landroid/os/Bundle;)V'))
p.write_text(s[:i]+'''    invoke-virtual {v0}, Landroid/content/Context;->getFilesDir()Ljava/io/File;
    move-result-object v1
    sput-object v1, Ldev/hyperwin/app/LabProbe;->dir:Ljava/io/File;

'''+s[i:])
p=d/'LabProbe.smali'
s=p.read_text().replace('.method public static sample','''.field public static volatile dir:Ljava/io/File;
.field public static volatile ms:I
.field public static volatile until:J
.method public static sample''')
i=s.index('    new-instance v0')
s=s[:i]+'''    const/4 v3, 0x0
    const v1, 0xa00544
    invoke-virtual {p0,v1}, Ljava/nio/ByteBuffer;->getInt(I)I
    move-result v0
    const v1, 0x4c414203
    if-ne v0,v1,:set
    sget-object v0, Ldev/hyperwin/app/LabProbe;->dir:Ljava/io/File;
    if-eqz v0,:set
    new-instance v1, Ljava/io/File;
    const-string v2, "timer3.ms"
    invoke-direct {v1,v0,v2}, Ljava/io/File;-><init>(Ljava/io/File;Ljava/lang/String;)V
    invoke-virtual {v1}, Ljava/io/File;->exists()Z
    move-result v0
    const/16 v3, 10
    if-eqz v0,:set
    invoke-virtual {v1}, Ljava/io/File;->length()J
    move-result-wide v0
    long-to-int v3,v0
    const/4 v2,5
    if-eq v3,v2,:set
    const/16 v2,10
    if-eq v3,v2,:set
    const/16 v2,20
    if-eq v3,v2,:set
    const/16 v2,50
    if-eq v3,v2,:set
    const/4 v3,0
    :set
    sput v3, Ldev/hyperwin/app/LabProbe;->ms:I
    invoke-static {}, Landroid/os/SystemClock;->elapsedRealtime()J
    move-result-wide v0
    const-wide/16 v2,3000
    add-long/2addr v0,v2
    sput-wide v0, Ldev/hyperwin/app/LabProbe;->until:J
'''+s[i:]
i=s.index('    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString')
p.write_text(s[:i]+'''    const-string v1, " ms="
    invoke-virtual {v0,v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    sget v1, Ldev/hyperwin/app/LabProbe;->ms:I
    invoke-virtual {v0,v1}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;
'''+s[i:])
p=d/'VsockInput.smali'
s=p.read_text()
i=s.index('    const-wide/16 v2, 0x3e8',s.index('.method private final connectLoop'))
j=s.index('    .line 87',i)
p.write_text(s[:i]+'''    sget-boolean v2, Ldev/hyperwin/app/VsockInput;->connected:Z
    if-eqz v2,:retry
    sget v6, Ldev/hyperwin/app/LabProbe;->ms:I
    if-lez v6,:idle
    invoke-static {}, Landroid/os/SystemClock;->elapsedRealtime()J
    move-result-wide v2
    sget-wide v4, Ldev/hyperwin/app/LabProbe;->until:J
    cmp-long v2,v2,v4
    if-gez v2,:idle
    const/4 v2,3
    new-array v3,v2,[B
    const/16 v4,0x7e
    const/4 v5,0
    aput-byte v4,v3,v5
    const/16 v4,0x54
    const/4 v5,1
    aput-byte v4,v3,v5
    const/4 v5,2
    aput-byte v2,v3,v5
    invoke-direct {p0,v3}, Ldev/hyperwin/app/VsockInput;->send([B)Z
    int-to-long v2,v6
    goto :pause
    :idle
    const-wide/16 v2,200
    goto :pause
    :retry
    const-wide/16 v2,1000
    :pause
'''+s[j:])
