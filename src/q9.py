"""Pico 2 W single firmware for local JSON, GrowBot and optional replay."""
import _thread,network,socket,json,os,time,gc,binascii,machine
from q9_motion import Motion,ms,diff,add
CONFIG='q9.json'
def load():
    if CONFIG not in os.listdir():return {}
    with open(CONFIG) as f:return json.load(f)
def configure(ssid=None,password=None,*,outputs=None,growbot=None,pair=None,peer=None):
    c=load()
    if ssid is not None:
        if not password:raise ValueError('password required')
        c.update(ssid=ssid,password=password)
    if outputs is not None:c['outputs']=outputs is True
    if growbot is not None:c['growbot']=growbot is True
    if pair is not None:c['pair']=list(pair)
    if peer is not None:c['peer']=peer
    Motion(c)
    if not c.get('token'):c['token']=binascii.hexlify(os.urandom(16)).decode()
    with open(CONFIG+'.new','w') as f:json.dump(c,f)
    os.rename(CONFIG+'.new',CONFIG)
    os.sync()
    return c['token']

class Runtime:
    def __init__(self,cfg):
        self.cfg=cfg
        self.motion=Motion(cfg)
        self.active=True
        self.cmd=None
        self.answer=None
        self.rx=[None]*128
        self.wp=self.rp=0
        self.tx=None
        self.closed=False
        self.relay=None
        self.fail=None
        self.stamp=ms()
    def send(self,data):
        self.tx=data
    def worker(self):
        m=self.motion
        try:
            while self.active:
                if self.cmd:
                    src,msg=self.cmd
                    try:self.answer=m.command(src,msg)
                    except Exception as e:
                        self.answer=dict(t='ack',rid=msg.get('rid'),ok=0,error=str(e)[:48])
                    self.cmd=None
                try:
                    if diff(ms(),self.stamp)>1000 and m.owner:m.finish('network_stall')
                    if m.stream:
                        key=m.stream.key
                        while self.rp!=self.wp:
                            pkt=self.rx[self.rp]
                            self.rx[self.rp]=None
                            self.rp=(self.rp+1)%128
                            m.stream.accept(pkt)
                        m.tick(self.send)
                        if not m.stream:self.send(b'OK'+key)
                    else:
                        self.rp=self.wp
                        m.tick(self.send)
                except Exception as e:
                    m.finish(str(e)[:48])
                time.sleep_ms(1)
        finally:
            m.finish('shutdown')
            self.closed=True
    def command(self,src,msg):
        if type(msg)!=dict:raise ValueError('format')
        if msg.get('t')=='wifi_status':
            return dict(t='wifi_status',rid=msg.get('rid'),result={},link=dict(up_ms=ms(),rssi=network.WLAN(network.STA_IF).status('rssi'),pm='off'))
        if self.closed:raise OSError('worker')
        self.answer=None
        self.cmd=(src,msg)
        t=ms()
        while self.cmd:
            if diff(ms(),t)>500:
                self.active=False
                raise OSError('worker timeout')
            time.sleep_ms(1)
        if src=='local' and msg.get('t') in ('pose','frame') and self.answer.get('ok',1):
            self.answer['us']=self.motion.out.values[:]
        if msg.get('t')=='status':
            self.answer.update(relay=bool(self.relay),relay_error=self.fail)
        return self.answer
    def disconnect(self):
        if self.relay:
            try:self.relay.close()
            except Exception:pass
            self.relay=None
        if self.motion.owner=='growbot':self.command('growbot',{'t':'stop'})
    def udp(self,s,peer):
        if self.tx:
            data=self.tx
            self.tx=None
            try:s.sendto(data,peer)
            except OSError:pass
        for _ in range(12):
            try:item=s.recvfrom(64)
            except OSError:return
            if not item:return
            if item[1]==peer and self.motion.stream and (self.wp+1)%128!=self.rp:
                self.rx[self.wp]=item[0]
                self.wp=(self.wp+1)%128
    def http(self,client,msg):
        if b'\r\n\r\n' not in msg:
            if len(msg)>3072:raise ValueError('headers')
            return False
        h,data=msg.split(b'\r\n\r\n',1)
        lines=h.split(b'\r\n')
        verb,path=lines[0].split()[:2]
        code='200 OK'
        mime='application/json'
        if verb==b'GET' and path==b'/':
            from q9_assets import PAGE
            body=PAGE
            mime='text/html; charset=utf-8'
        elif verb==b'POST' and path==b'/command':
            headers={}
            for l in lines[1:]:
                k,v=l.split(b':',1)
                headers[k.lower()]=v.strip()
            if headers.get(b'authorization')!=b'Bearer '+self.cfg['token'].encode():
                code='401 Unauthorized'
                body=b'{"error":"unauthorized"}'
            else:
                n=int(headers.get(b'content-length',0))
                if not 0<n<=4096:raise ValueError("size")
                if len(data)<n:return False
                body=json.dumps(self.command('local',json.loads(data[:n]))).encode()
        else:
            code='404 Not Found'
            body=b'{}'
        client.settimeout(1)
        client.write(('HTTP/1.1 %s\r\nContent-Type: %s\r\nContent-Length: %d\r\nCache-Control: no-store\r\nX-Frame-Options: DENY\r\nConnection: close\r\n\r\n'%(code,mime,len(body))).encode()+body)
        return True
    def run(self,wlan):
        http=socket.socket()
        udp=None
        peer=self.cfg.get('peer')
        if peer:
            peer=(peer,39853)
            udp=socket.socket(2,2)
            udp.bind(('0.0.0.0',39854))
            udp.setblocking(False)
        http.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        http.bind(('0.0.0.0',80))
        http.listen(3)
        http.setblocking(False)
        retry=ms()
        c=None
        _thread.start_new_thread(self.worker,())
        try:
            while self.active and not self.closed and wlan.isconnected():
                self.stamp=ms()
                if udp:self.udp(udp,peer)
                if c is None:
                    try:
                        c,_=http.accept()
                        c.setblocking(False)
                        buf=b''
                        since=ms()
                    except OSError:c=None
                if c is not None:
                    done=diff(ms(),since)>1800
                    if not done:
                        try:part=c.recv(1024)
                        except OSError as ex:
                            part=None
                            if ex.args[0] not in (11,110):done=True
                        if part==b'':done=True
                        if part:
                            buf+=part
                            try:done=self.http(c,buf)
                            except Exception:done=True
                    if done:
                        c.close()
                        c=None
                if self.cfg.get('growbot'):
                    if self.relay:
                        try:self.relay.tick(self.command)
                        except Exception as e:
                            self.fail=type(e).__name__
                            self.disconnect()
                            retry=add(ms(),15000)
                    elif c is None and not self.motion.owner and diff(ms(),retry)>=0:
                        try:
                            import q9_ws
                            gc.collect()
                            self.relay=q9_ws.connect()
                            self.fail=None
                        except Exception as e:
                            self.fail=type(e).__name__
                            retry=add(ms(),30000)
                time.sleep_ms(2)
        finally:
            self.active=False
            if c is not None:c.close()
            http.close()
            if udp:udp.close()
            if self.relay:self.relay.close()
            time.sleep_ms(100)

def start():
    cfg=load()
    if not cfg.get('token'):
        print('Q9 ready. USB setup: import q9; q9.configure()')
        return
    if 'ssid' not in cfg:
        import secrets
        cfg.update(ssid=secrets.WIFI_SSID,password=secrets.WIFI_PASSWORD)
    wlan=network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.config(pm=wlan.PM_NONE)
    while True:
        if not wlan.isconnected():
            wlan.connect(cfg['ssid'],cfg['password'])
            for _ in range(200):
                if wlan.isconnected():break
                time.sleep_ms(100)
            if not wlan.isconnected():
                wlan.disconnect()
                time.sleep_ms(1500)
                continue
        print('Q9 http://'+wlan.ifconfig()[0]+'/', 'LIVE' if cfg.get('outputs') else 'DRY')
        Runtime(cfg).run(wlan)
        gc.collect()
        time.sleep_ms(500)
