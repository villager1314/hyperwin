package dev.hyperwin.app;
import android.app.*;
import android.content.*;
import android.os.*;
import android.widget.Toast;
import java.lang.ref.WeakReference;
import java.nio.*;
import java.util.Arrays;
import java.util.concurrent.*;
import static java.nio.charset.StandardCharsets.UTF_16LE;

public final class Bridge16 {
    private static final Handler ui=new Handler(Looper.getMainLooper());
    private static final ExecutorService io=Executors.newSingleThreadExecutor();
    private static WeakReference<Activity> owner=new WeakReference<>(null);
    private static long until;
    private static int pending;
    private static void note(String s) {
        Activity a=owner.get();
        if(a!=null && !a.isDestroyed()) Toast.makeText(a,s,Toast.LENGTH_SHORT).show();
    }
    public static boolean ready(){return GuestAgent.INSTANCE.getAgentVersion()==9;}
    private static void send(int op, byte[] data) {
        if(!ready()){note("请等待 Windows Agent 9 连接");return;}
        if(op!=40){
            if(pending!=0 && SystemClock.elapsedRealtime()<until){note("正在等待 Windows");return;}
            pending=op;
            until=SystemClock.elapsedRealtime()+6000;
            ui.postDelayed(()->{
                if(pending==op && SystemClock.elapsedRealtime()>=until){
                    pending=0;note("Windows 未响应，请解锁后重试");
                }
            },6100);
        }
        io.execute(()->{ if(ready())GuestAgent.labSend(op,data); });
    }
    public static boolean type(CharSequence text) {
        if(!ready())return false;
        String s=text.toString();
        if(s.isEmpty())return true;
        if(s.length()>16384){note("文字超过 16384 个 UTF-16 单元，请分段输入");return true;}
        send(40,s.getBytes(UTF_16LE));
        return true;
    }
    public static void menu(Activity a) {
        owner=new WeakReference<>(a);
        String zone=java.util.TimeZone.getDefault().getID();
        new AlertDialog.Builder(a).setTitle("输入与同步").setItems(new String[]{
            "显示或隐藏 Android 输入法","复制到 Windows 剪贴板","从 Windows 剪贴板复制","同步平板时间和时区 · "+zone
        },(d,n)->{
            if(n==0){ui.post(()->((MainActivity)a).labKeyboard());return;}
            if(n==1){
                ClipboardManager cm=a.getSystemService(ClipboardManager.class);
                ClipData clip=cm.getPrimaryClip();
                CharSequence t=clip!=null && clip.getItemCount()>0?clip.getItemAt(0).getText():null;
                if(t==null||t.length()==0||t.length()>16384){note("需要非空纯文本，最多 16384 个 UTF-16 单元");return;}
                send(41,t.toString().getBytes(UTF_16LE));
            }else if(n==2)send(42,new byte[0]);
            else{
                String id=android.icu.util.TimeZone.getWindowsID(java.util.TimeZone.getDefault().getID());
                byte[] z=(id==null?"":id).getBytes(UTF_16LE);
                send(43,ByteBuffer.allocate(8+z.length).order(ByteOrder.LITTLE_ENDIAN).putLong(System.currentTimeMillis()).put(z).array());
            }
        }).show();
    }
    public static void reply(byte[] b){
        if(b.length<2||b.length>32770)return;
        ui.postDelayed(()->{
            Activity a=owner.get();
            int op=b[0];
            if(op==40){if(b[1]==0)note("文字发送失败，请确认已解锁");return;}
            if(op!=pending||SystemClock.elapsedRealtime()>until)return;
            pending=0;
            if(a==null||a.isDestroyed()||!a.hasWindowFocus())return;
            if(b[1]==0){note("同步失败，请检查 Windows 是否解锁、剪贴板是否有短文本");return;}
            if(op==42 && b.length>2 && b.length%2==0){
                String s=new String(b,2,b.length-2,UTF_16LE);
                a.getSystemService(ClipboardManager.class).setPrimaryClip(ClipData.newPlainText("Windows",s));
                note("已复制到 Android");
            } else if(op==41)note("已复制，回到 Windows 按 Ctrl+V");
            else if(op==43)note(b[1]==1?"已同步时间和时区":"只同步了 UTC，Windows 原时区已保留");
        },250);
    }
}
class MainActivity extends Activity { public void labKeyboard(){} }
class GuestAgent {static GuestAgent INSTANCE;public int getAgentVersion(){return 0;}public static void labSend(int op,byte[] b){}}
