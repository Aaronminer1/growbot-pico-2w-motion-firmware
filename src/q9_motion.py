"""Q9 motion owner. Only the worker touches the PWM hardware."""
import time,struct,binascii,hashlib
from q9_act import ActEngine
ms=time.ticks_ms
diff=time.ticks_diff
add=time.ticks_add
WIGGLE=[{'l':60,'r':120,'ms':400},{'l':120,'r':60,'ms':400}]*2+[{'l':90,'r':90,'ms':300}]

def integer(x,low,high):
    if type(x)!=int or not low<=x<=high:
        raise ValueError('range')
    return x

class Outputs:
    def __init__(self,cfg):
        self.pair=cfg.get('pair',[0,1])
        if len(self.pair)!=2 or len(set(self.pair))!=2: raise ValueError('pair')
        for k in self.pair: integer(k,0,15)
        self.live=cfg.get('outputs') is True
        self.pwm={}
        self.values=[0]*16
        self.writes=0
    def set(self,k,v):
        integer(k,0,15)
        integer(v,1000,2000)
        if self.live:
            import machine
            if k not in self.pwm:
                self.pwm[k]=machine.PWM(machine.Pin(k),freq=50,duty_ns=0)
            self.pwm[k].duty_ns(v*1000)
        self.values[k]=v
        self.writes+=1
    def pose(self,l,r):
        a,b=[1000+int(1000*max(0,min(180,x))/180+0.5) for x in (l,r)]
        self.set(self.pair[0],a)
        self.set(self.pair[1],b)
    def release(self):
        if self.live:
            import machine
            for k,w in self.pwm.items():
                w.duty_ns(0)
                machine.Pin(k,machine.Pin.OUT,value=0)
            for w in self.pwm.values(): w.deinit()
            self.pwm.clear()
        self.values=[0]*16

class Replay:
    def __init__(self,sid,n):
        self.key=struct.pack('>H',integer(sid,1,65535))
        self.n=integer(n,1,65535)
        self.buf=[None]*512
        self.retry=[0]*512
        self.start=ms()
        self.at=0
        self.requests=0
        self.duplicates=0
        self.next_scan=-50
        self.due=None
        self.paused=None
        self.digest=hashlib.sha256()
        self.holds=0
        self.anchor=None
        self.last_go=-500
    def accept(self,b):
        if len(b)!=32 or b[:2]!=self.key or binascii.crc32(b[:28])&0xffffffff!=struct.unpack_from('>I',b,28)[0]:return
        i=struct.unpack_from('>H',b,2)[0]
        if not self.at<=i<min(self.at+512,self.n):return
        if self.buf[i%512] is not None:
            if self.buf[i%512]!=b:raise ValueError('conflict')
            self.duplicates+=1
            return
        self.buf[i%512]=b
        if self.anchor is None:self.anchor=add(ms(),-20*i)
    def tick(self,out,send):
        now=ms()
        if self.anchor is None:
            t=diff(now,self.start)
            if t>8000:raise ValueError('no_sender')
            if t-self.last_go>=500:
                send(b'GO'+self.key)
                self.last_go=t
            return False
        t=diff(now,self.anchor)
        if t-self.next_scan>=20:
            self.next_scan=t
            first=-1
            bits=0
            for i in range(self.at,min(self.n,self.at+512,(t-50)//20+1)):
                if first>=0 and i>=first+32:break
                k=i%512
                if self.buf[k] is None and t>=self.retry[k]:
                    if first<0:first=i
                    bits|=1<<(i-first)
                    self.retry[k]=t+120
            if first>=0:
                send(b'RQ'+self.key+struct.pack('>HI',first,bits))
                self.requests+=1
        if self.due is None:
            if t>10000:raise ValueError('startup_gap')
            if t<2000 or any(self.buf[i] is None for i in range(min(100,self.n))):return False
            self.due=now
        if diff(now,self.due)<0:return False
        if self.at==self.n:return True
        k=self.at%512
        b=self.buf[k]
        if b is None:
            if self.paused is None:
                self.holds+=1
                self.paused=now
            if diff(now,self.paused)>8000:raise ValueError('gap')
            return False
        if self.paused is not None or diff(now,self.due)>=20:self.due=now
        self.paused=None
        vals=[]
        for p in range(4,28,3):
            vals.append(integer(b[p]*16+(b[p+1]>>4),1000,2000))
            vals.append(integer((b[p+1]&15)*256+b[p+2],1000,2000))
        for ch,v in enumerate(vals):out.set(ch,v)
        self.digest.update(b)
        self.buf[k]=None
        self.at+=1
        self.due=add(self.due,20)
        return False

class Motion:
    def __init__(self,cfg):
        self.out=Outputs(cfg)
        self.eng=ActEngine(self.out.pose,self.out.release,ms,diff)
        self.owner=None
        self.kind='idle'
        self.stream=None
        self.last={}
        self.can_stream=bool(cfg.get('peer'))
        self.last_pose=0
        self.next=ms()
    def finish(self,reason):
        self.out.release()
        self.eng.clear()
        r=self.stream
        if r:
            self.last=dict(reason=reason,issued=r.at,requests=r.requests,duplicates=r.duplicates,holds=r.holds,sha256=binascii.hexlify(r.digest.digest()).decode())
        else:self.last={'reason':reason}
        self.stream=None
        self.kind='idle'
        self.owner=None
    def command(self,source,m):
        cmd=m.get('t')
        ack={'t':'ack','rid':m.get('rid'),'ok':1,'queued_ms':0}
        if cmd=='stop':
            self.finish('stop')
            return ack
        if cmd=='status':
            return dict(t='status',fw='Q9',outputs=self.out.live,owner=self.owner,mode=self.kind,pair=self.out.pair,us=self.out.values[:],writes=self.out.writes,issued=self.stream.at if self.stream else 0,last=self.last)
        if self.owner and (self.owner!=source or self.stream):raise ValueError('busy')
        if cmd=='pose':
            a,b=map(float,m['lr'].split(','))
            if not (0<=a<=180 and 0<=b<=180):raise ValueError('degrees')
            if self.kind!='pose':self.finish('replace')
            self.out.pose(a,b)
            self.last_pose=ms()
            if 'seq' in m:ack={'t':'ack','seq':m['seq'],'ts':m.get('ts',0)}
        elif cmd=='frame':
            vals=m['us']
            if type(vals)!=list or len(vals)!=16:raise ValueError('channels')
            for v in vals:integer(v,1000,2000)
            if self.kind!='frame':self.finish('replace')
            for i,v in enumerate(vals):self.out.set(i,v)
            self.last_pose=ms()
        elif cmd in ('act','routine'):
            if cmd=='routine' and m.get('name')!='wiggle':raise ValueError('routine')
            steps=WIGGLE if cmd=='routine' else m['steps']
            mode=m.get('mode','replace') if cmd=='act' else 'replace'
            if mode not in ('replace','append') or type(steps)!=list or not 1<=len(steps)<=64:raise ValueError('steps')
            if mode=='append' and len(self.eng.q)+len(steps)>128:raise ValueError('full')
            for step in steps:
                if type(step)!=dict or (step.get('l') is None and step.get('r') is None):raise ValueError('step')
                for k in ('l','r'):
                    if step.get(k)!=None and not 0<=float(step[k])<=180:raise ValueError('angle')
                integer(step.get('ms',400),0,3000)
            if sum(step.get('ms',400) for step in steps)>15000:raise ValueError('duration')
            if self.kind not in ('act','routine'):self.finish('replace')
            ok,q=self.eng.enqueue(steps,mode)
            if not ok:raise ValueError('full')
            ack['queued_ms']=q
        elif cmd=='play' and source=='local' and self.can_stream:
            stream=Replay(m['sid'],m.get('count',30000))
            self.finish('replace')
            self.stream=stream
            ack['buffer_ms']=2000
        else:raise ValueError('command')
        self.owner=source
        self.kind=cmd
        return ack
    def tick(self,send):
        now=ms()
        if self.stream:
            if self.stream.tick(self.out,send):
                self.finish('complete')
        elif self.kind in ('pose','frame') and diff(now,self.last_pose)>=500:self.finish('deadman')
        elif self.eng.active and diff(now,self.next)>=0:
            self.next=add(now,20)
            if not self.eng.tick():self.finish('complete')
