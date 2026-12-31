"""Outbound GrowBot WebSocket adapter. Certificate and name validation are mandatory."""
import ssl,socket,struct,time,os,json,binascii,hashlib,machine
from q9_assets import ROOT
HOST='growbot-relay.growbot.workers.dev'
ID='gb-'+binascii.hexlify(machine.unique_id()).decode()[-6:]
def b64(b):
    return binascii.b2a_base64(b).strip()
def hello():
    return dict(t='hello',id=ID,caps=['hb'],boot=dict(reset=machine.reset_cause(),up_ms=time.ticks_ms(),fw='Q9'))
def secure():
    if time.localtime()[0]<2025:
        import ntptime
        ntptime.settime()
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.verify_mode=ssl.CERT_REQUIRED
    ctx.load_verify_locations(cadata=binascii.a2b_base64(ROOT))
    addr=socket.getaddrinfo(HOST,443)[0][-1]
    raw=socket.socket()
    try:
        raw.settimeout(5)
        raw.connect(addr)
        return ctx.wrap_socket(raw,server_hostname=HOST)
    except:
        raw.close()
        raise
def upgrade(s):
    key=b64(os.urandom(16))
    request=('GET /d/%s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n'%(ID,HOST,key.decode())).encode()
    if s.write(request)!=len(request):raise OSError('upgrade')
    data=b''
    while not data.endswith(b'\r\n\r\n'):
        c=s.read(1)
        if not c or len(data)>3072:raise OSError('headers')
        data+=c
    lines=data.split(b'\r\n')
    accept=b64(hashlib.sha1(key+b'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest())
    if lines[0].split()[1]!=b'101' or not any(l.lower().startswith(b'sec-websocket-accept:') and l.split(b':',1)[1].strip()==accept for l in lines):
        raise OSError('upgrade')
    s.setblocking(False)
    return Relay(s)
def connect():
    s=secure()
    try:return upgrade(s)
    except:
        s.close()
        raise
class Relay:
    def __init__(self,s):
        self.s=s
        self.buf=b''
        self.tx=b''
        self.last=self.hb=time.ticks_ms()
        self.send(json.dumps(hello()).encode())
    def send(self,b,op=1):
        if len(self.tx)>4096 or len(b)>4096:raise OSError('full')
        mask=os.urandom(4)
        head=bytes((128|op,128|len(b))) if len(b)<126 else bytes((128|op,254))+struct.pack('>H',len(b))
        d=bytearray(b)
        for i in range(len(d)):d[i]^=mask[i%4]
        self.tx+=head+mask+d
    def tick(self,handle):
        now=time.ticks_ms()
        if time.ticks_diff(now,self.last)>30000:raise OSError('heartbeat')
        if time.ticks_diff(now,self.hb)>=15000:
            self.send(b'{"t":"hb"}')
            self.hb=now
        if self.tx:
            n=self.s.write(self.tx)
            if n:self.tx=self.tx[n:]
        b=self.s.read(1024)
        if b==b'':raise OSError('closed')
        if b:self.buf+=b
        while len(self.buf)>=2:
            op,n=self.buf[:2]
            if op not in (129,137,138) or n>=127:raise OSError('frame')
            off=2
            if n==126:
                if len(self.buf)<4:return
                n=struct.unpack_from('>H',self.buf,2)[0]
                off=4
            if n>4096:raise OSError('oversize')
            if len(self.buf)<off+n:return
            data=self.buf[off:off+n]
            self.buf=self.buf[off+n:]
            self.last=now
            if op==137:self.send(data,10)
            if op==129:
                m=json.loads(data)
                if m.get('t') in ('hb_ack','status','welcome','hello','ping'):continue
                if m.get('t') not in ('pose','act','routine','stop','wifi_status'):continue
                answer=handle('growbot',m)
                if m['t']!='pose' or 'seq' in m:self.send(json.dumps(answer).encode())
    def close(self):
        self.s.close()

