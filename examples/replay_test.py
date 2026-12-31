"""Dry-run Pi example. Python 3 standard library only. Use on an isolated LAN."""
import getpass, hashlib, json, secrets, socket, struct, sys, time, zlib
from urllib.request import Request, urlopen

def check(host, key):
    def call(**msg):
        req = Request('http://' + host + '/command', json.dumps(msg).encode(),
                      {'Authorization':'Bearer ' + key, 'Content-Type':'application/json'})
        with urlopen(req, timeout=6) as reply:
            return json.load(reply)
    status = call(t='status')
    if status.get('outputs') is not False or status.get('mode')!='idle':
        raise RuntimeError('Use an idle Q9 in simulation mode only')
    sid = secrets.randbelow(65535)+1
    def frame(i):
        word=0
        for ch in range(16):
            word=(word<<12)|(1200+((i+ch)*10)%600)
        data=struct.pack('>HH',sid,i)+word.to_bytes(24,'big')
        return data+struct.pack('>I',zlib.crc32(data))
    records=[frame(i) for i in range(160)]
    expected=hashlib.sha256(b''.join(records)).hexdigest()
    peer=(host,39854)
    skipped={24,25,87,125,126}
    replayed=set()
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as udp:
        udp.bind(('',39853))
        udp.settimeout(5)
        session=struct.pack('>H',sid)
        answer=call(t='play',sid=sid,count=len(records))
        if not answer.get('ok'):raise RuntimeError(str(answer))
        try:
            first,addr=udp.recvfrom(64)
            assert first==b'GO'+session and addr==peer
            t0=time.monotonic()
            sent=0
            while time.monotonic()-t0<14:
                elapsed=time.monotonic()-t0
                if sent<len(records) and elapsed>=sent/50:
                    if sent not in skipped:udp.sendto(records[sent],peer)
                    sent+=1
                    continue
                udp.settimeout(.002)
                try:msg,addr=udp.recvfrom(64)
                except socket.timeout:continue
                if addr!=peer or msg[2:4]!=session:continue
                if msg[:2]==b'OK':break
                if msg[:2]!=b'RQ' or len(msg)!=10:continue
                base,bits=struct.unpack_from('>HI',msg,4)
                for k in range(32):
                    if bits&(1<<k) and base+k<sent:
                        udp.sendto(records[base+k],peer)
                        replayed.add(base+k)
            last=call(t='status')['last']
            assert last['reason']=='complete' and last['issued']==160
            assert last['sha256']==expected and skipped<=replayed
            print('Replay verified',last['issued'],'steps, recovered all 5 omitted records, holds',last['holds'])
        finally:
            call(t='stop')

if __name__=='__main__':
    check(sys.argv[1],getpass.getpass('Q9 key: '))
