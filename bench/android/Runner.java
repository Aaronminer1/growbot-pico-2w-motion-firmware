package lab.q9.walk;
import android.app.*;
import android.os.*;
import android.content.*;
import android.webkit.*;
import java.net.*;
import java.io.*;
public class Runner extends Service{
 WebView w;
 Handler handler=new Handler(Looper.getMainLooper());
 PowerManager.WakeLock wake;
 android.net.wifi.WifiManager.WifiLock lock;
 boolean stopping;
 Runnable ticker=new Runnable(){public void run(){
 if(stopping)return;
 w.evaluateJavascript("if(window.qstep)window.qstep()",r->{if(!stopping)handler.postDelayed(this,120);});
 }};
 public IBinder onBind(Intent i){return null;}
 void shutdown(){
 stopping=true;
 if(w!=null)w.evaluateJavascript("if(window.qstop)window.qstop()",null);
 handler.postDelayed(()->stopSelf(),600);
 }
 public int onStartCommand(Intent i,int flags,int start){
 if("STOP".equals(i.getAction())){shutdown();return START_NOT_STICKY;}
 if(w!=null)return START_NOT_STICKY;
 String k=i.getStringExtra("key"),ip=i.getStringExtra("ip");
 if(k==null||!k.matches("[a-f0-9]{32}")||ip==null||!android.util.Patterns.IP_ADDRESS.matcher(ip).matches()){stopSelf();return START_NOT_STICKY;}
 NotificationManager nm=getSystemService(NotificationManager.class);
 nm.createNotificationChannel(new NotificationChannel("bench","Servo test",NotificationManager.IMPORTANCE_LOW));
 PendingIntent halt=PendingIntent.getService(this,1,new Intent(this,Runner.class).setAction("STOP"),PendingIntent.FLAG_IMMUTABLE);
 Notification note=new Notification.Builder(this,"bench").setSmallIcon(android.R.drawable.ic_media_play).setContentTitle("Q9 Walk Bench").setContentText(i.getStringExtra("label")).setOngoing(true).addAction(new Notification.Action.Builder(null,"Stop servos",halt).build()).build();
 startForeground(12,note);
 wake=getSystemService(PowerManager.class).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK,"Q9:walk");
 wake.acquire(1230000);
 lock=getSystemService(android.net.wifi.WifiManager.class).createWifiLock(android.net.wifi.WifiManager.WIFI_MODE_FULL_LOW_LATENCY,"Q9Walk");
 lock.acquire();
 w=new WebView(this);
 WebSettings s=w.getSettings();s.setJavaScriptEnabled(true);s.setAllowFileAccess(false);s.setAllowContentAccess(false);s.setBlockNetworkLoads(true);
 w.addJavascriptInterface(new Object(){
 DatagramSocket sock;
 int id;
 @JavascriptInterface public synchronized String send(String msg){
 try{
 if(sock==null){sock=new DatagramSocket();sock.connect(InetAddress.getByName(ip),39854);}
 String prefix=k+String.format(java.util.Locale.US,"%08x",++id);
 byte[] buf=(prefix+msg).getBytes("UTF-8");
 sock.send(new DatagramPacket(buf,buf.length));
 long until=android.os.SystemClock.elapsedRealtime()+210;
 byte[] rep=new byte[1024];
 while(android.os.SystemClock.elapsedRealtime()<until){
 sock.setSoTimeout((int)Math.max(1,until-android.os.SystemClock.elapsedRealtime()));
 DatagramPacket pkt=new DatagramPacket(rep,rep.length);
 sock.receive(pkt);
 String result=new String(rep,0,pkt.getLength(),"UTF-8");
 if(result.startsWith(prefix)){android.util.Log.i("Q9Walk",result.substring(40));return result.substring(40);}
 }
 }catch(SocketTimeoutException e){}catch(Exception e){if(sock!=null)sock.close();sock=null;}
 android.util.Log.w("Q9Walk","no reply "+id);return "{}";
 }
 @JavascriptInterface public void end(){handler.post(()->stopSelf());}
 },"Bench");
 w.setWebViewClient(new WebViewClient(){
 public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){return true;}
 public WebResourceResponse shouldInterceptRequest(WebView v,WebResourceRequest r){
 String p=r.getUrl().getPath();
 try{if("q9.invalid".equals(r.getUrl().getHost())&&!p.contains(".."))return new WebResourceResponse(p.endsWith(".html")?"text/html":"application/javascript","UTF-8",getAssets().open(p.substring(1)));}catch(Exception e){}
 return new WebResourceResponse("text/plain","UTF-8",new ByteArrayInputStream(new byte[0]));
 }});
 w.loadUrl("https://q9.invalid/lab.html");
 handler.postDelayed(ticker,500);
 handler.postDelayed(()->shutdown(),1220000);
 return START_NOT_STICKY;
 }
 public void onDestroy(){
 handler.removeCallbacksAndMessages(null);
 if(w!=null)w.destroy();
 if(wake!=null&&wake.isHeld())wake.release();
 if(lock!=null&&lock.isHeld())lock.release();
 stopForeground(STOP_FOREGROUND_REMOVE);
 super.onDestroy();
 }
}
