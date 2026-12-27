from pathlib import Path
root=Path('lab/smali/dev/hyperwin/app')
a=root/'GuestAgent.smali'
s=a.read_text()
def edit(x,y):
 global s
 assert s.count(x)==1,x
 s=s.replace(x,y)
edit('    if-ge v0, v13, :cond_5','    const/16 v3, 0x9\n    if-ge v0, v3, :cond_5')
edit('sent agent version 8','sent agent version 9')
edit('    .line 521\n    const-string v4, "cmd /c start /b', '''    move-result v4
    if-nez v4, :pushOK
    return-void
    :pushOK
    .line 521
    const-string v4, "cmd /c start /b''')
i=s.index('    const/4 v9, 0x1',s.index('.method private final frame(I[BI)V'))
s=s[:i]+'''    const/16 v3, 0x2c
    if-ne v0, v3, :ordinary
    invoke-static {v1}, Ldev/hyperwin/app/Bridge16;->reply([B)V
    return-void
    :ordinary
'''+s[i:]
a.write_text(s+'''
.method public static labSend(I[B)V
    .locals 2
    sget-object v0, Ldev/hyperwin/app/GuestAgent;->INSTANCE:Ldev/hyperwin/app/GuestAgent;
    array-length v1, p1
    invoke-direct {v0,p0,p1,v1}, Ldev/hyperwin/app/GuestAgent;->send(I[BI)V
    return-void
.end method
''')
a=root/'MainActivity.smali';s=a.read_text()
edit('invoke-direct {p0}, Ldev/hyperwin/app/MainActivity;->togglePhoneKeyboard()V','invoke-static {p0}, Ldev/hyperwin/app/Bridge16;->menu(Landroid/app/Activity;)V')
edit('"Android keyboard"','"输入与同步 / Android keyboard"')
edit("Show or hide your phone\\'s on-screen keyboard.","中文输入、双向文本剪贴板和时区同步")
a.write_text(s+'''
.method public final labKeyboard()V
    .locals 0
    invoke-direct {p0}, Ldev/hyperwin/app/MainActivity;->togglePhoneKeyboard()V
    return-void
.end method
''')
a=root/'GuestView$onCreateInputConnection$1.smali';s=a.read_text()
i=s.index('    .line 38',s.index('.method public commitText'))
s=s[:i]+'''    invoke-static {p1}, Ldev/hyperwin/app/Bridge16;->type(Ljava/lang/CharSequence;)Z
    move-result p2
    if-eqz p2, :legacy
    return p2
    :legacy
'''+s[i:]
i=s.index('    .line 45',s.index('.method public setComposingText'))
s=s[:i]+'''    invoke-static {}, Ldev/hyperwin/app/Bridge16;->ready()Z
    move-result p2
    if-eqz p2, :legacy
    iput-object p1, p0, Ldev/hyperwin/app/GuestView$onCreateInputConnection$1;->composing:Ljava/lang/String;
    return p2
    :legacy
'''+s[i:]
i=s.index('    .line 53',s.index('.method public finishComposingText'))
s=s[:i]+'''    iget-object v0, p0, Ldev/hyperwin/app/GuestView$onCreateInputConnection$1;->composing:Ljava/lang/String;
    invoke-static {v0}, Ldev/hyperwin/app/Bridge16;->type(Ljava/lang/CharSequence;)Z
'''+s[i:]
a.write_text(s)
