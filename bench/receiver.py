def quiet(*args):pass
import q9,network,time
from q9_motion import ms,diff
cfg=q9.load()
assert not cfg['outputs'] and cfg['pair']==[0,1]
cfg.update(outputs=live,growbot=False,peer=phone,token=key)
wlan=network.WLAN(network.STA_IF)
assert wlan.isconnected()
rt=q9.Runtime(cfg)
m=rt.motion
out=m.out
count=seconds
class Walk:
 sid=None
 state='wait'
 stopped=False
 played=0
 received=0
 gaps=0
 duplicates=0
 lastgap=0
 prev=ms()
 last=ms()
 start=ms()
 anchor=None
 lastpose=(80,88)
 q={}
 mirror=0
b=Walk()
def elapsed():return diff(ms(),b.start)
def due(i):
 if b.anchor is None:return 0 if i<=4 else 100000
 return b.anchor+1000*(i-1)-elapsed()
def finish(reason):
 b.state=reason
 out.release()
 b.q.clear()
 quiet('FINISH',reason,elapsed(),b.played,b.gaps,b.duplicates,*out.values[:3])
def setpose(l,r):
 out.pose(l,r)
 out.set(2,out.values[0])
 b.mirror+=1
 assert out.values[0]==out.values[2]
def advance(send):
 if b.state!='run':
  if b.state=='wait' and elapsed()>60000:rt.active=False
  if b.state!='wait' and diff(ms(),b.last)>1800:rt.active=False
  return
 t=elapsed()
 if b.stopped:
  finish('stop')
  return
 if diff(ms(),b.last)>3000:
  finish('heartbeat')
  return
 if b.anchor is None:
  if t>5000:finish('startup')
  return
 f=b.played
 late=t-b.anchor-40*f
 if late<0:return
 if f>=count*25:
  if late>=720:
   finish('done')
   return
  j=late//40
  if j!=b.cool:
   b.cool=j
   l,r=b.lastpose
   setpose(round(l+(80-l)*(j+1)/18),round(r+(88-r)*(j+1)/18))
  return
 i=f//25+1
 if late>=40 or i not in b.q:
  finish('late' if late>=40 else 'missing')
  return
 pose=b.q[i][f%25]
 l,r=pose
 if abs(l-b.lastpose[0])>8 or abs(r-b.lastpose[1])>8:
  finish('range')
  return
 setpose(l,r)
 b.lastpose=pose
 b.played+=1
 if f%25==24:del b.q[i]
 quiet('FRAME %d %d %d %d %d %d %d %d'%(f,t,elapsed(),l,r,out.values[0],out.values[1],out.values[2]))
b.cool=-1
def guarded(send):
 try:advance(send)
 except Exception as exc:
  import sys;sys.print_exception(exc);quiet('FAULT',type(exc).__name__)
  finish('fault')
m.tick=guarded
def control(src,x):
 t=x.get('t')
 if b.state=='wait' and t=='poll':
  b.sid=x['sid']
  b.start=ms()
  b.last=ms()
  b.state='run'
  quiet('BEGIN',live)
 if x.get('sid')!=b.sid or not b.sid:return {'t':'invalid'}
 b.last=ms()
 if diff(ms(),b.prev)>400:quiet('PAUSE',elapsed(),diff(ms(),b.prev))
 b.prev=ms()
 i=x.get('seq',0)
 reply='status'
 if b.state=='run':
  if t=='stop':
   b.stopped=True
  elif t=='q9_act':
   if i<=b.received:
    b.duplicates+=1
    quiet('DUP',i,elapsed())
    reply='q9_ack'
   elif i==b.received+1 and i<=count and len(b.q)<8:
    if inject and i%10==2 and b.lastgap!=i:
     b.lastgap=i
     b.gaps+=1
     quiet('GAP',i,elapsed())
     reply='q9_gap'
    else:
     g=x['gesture']
     assert len(g['steps'])==25 and g['t']=='act' and g['mode']=='append'
     data=[]
     for p in g['steps']:
      l=p['l']
      r=p['r']
      assert type(l)==int and type(r)==int and 12<=l<=80 and 88<=r<=156 and p['ms']==40
      data.append((l,r))
     if b.state!='run':return {'t':'invalid'}
     b.q[i]=data
     b.received=i
     if i==4:
      b.anchor=elapsed()+4000
      quiet('ANCHOR',b.anchor)
     quiet('ACCEPT',i,elapsed(),due(i))
     reply='status' if inject and i%10==3 else 'q9_ack'
 return dict(t=reply,sid=b.sid,seq=i,ok=1,live=live,state=b.state,count=count,next=b.received+1,due=due(b.received+1),played=b.played,gaps=b.gaps,duplicates=b.duplicates)
import json
try:wlan.config(pm=network.WLAN.PM_NONE)
except Exception:pass
secret=key.encode()
b.packet=0
b.addr=None
def receive(sock,unused):
 try:item=sock.recvfrom(1600)
 except OSError:return
 if not item:return
 data,src=item
 if src[0]!=phone or len(data)<42 or data[:32]!=secret or (b.addr and b.addr!=src):return
 try:
  packet=int(data[32:40],16)
  if packet<=b.packet:return
  b.packet=packet
  b.addr=src
  a=control('local',json.loads(data[40:]))
  sock.sendto(data[:40]+json.dumps(a).encode(),src)
 except Exception as exc:
  quiet('NET',type(exc).__name__)
rt.udp=receive
rt.command=lambda src,msg:{'t':'disabled'}
print('READY',wlan.ifconfig()[0])
try:rt.run(wlan)
finally:
 out.release()
 quiet('FINAL',out.writes,*out.values[:3],b.mirror)
