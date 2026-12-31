"""Exercise the actual receiver state machine without a board or network."""
from pathlib import Path
import sys,types,unittest
from unittest.mock import patch
N=types.SimpleNamespace

class FakeOutputs:
    def __init__(self):
        self.values=[0]*3
        self.writes=0
    def release(self):self.values=[0]*3
    def pose(self,l,r):self.values[:2]=[l,r]
    def set(self,i,v):self.values[i]=v

def receiver():
    timer=[0]
    rt=N(motion=N(out=FakeOutputs()))
    modules=dict(q9=N(load=lambda:dict(outputs=False,pair=[0,1]),Runtime=lambda cfg:rt),
                 network=N(STA_IF=0,WLAN=lambda i:N(isconnected=lambda:True)),
                 q9_motion=N(ms=lambda:timer[0],diff=lambda a,b:a-b))
    scope=dict(live=False,phone='192.168.1.2',seconds=10,inject=True,key='a'*32)
    code=(Path(__file__).resolve().parents[1]/'bench/receiver.py').read_text()
    with patch.dict(sys.modules,modules):
        exec(code.split("print('READY'")[0],scope)
    def send(t='poll',**kw):
        return scope['control']('local',dict(t=t,sid='one',**kw))
    def block(i):
        return send('q9_act',seq=i,gesture=dict(t='act',mode='append',steps=[dict(l=80,r=88,ms=40)]*25))
    send()
    return timer,rt,scope['b'],send,block

class TestWalk(unittest.TestCase):
    def test_replay(self):
        t,rt,b,send,block=receiver()
        for i in range(1,5):
            msg=block(i)
            if i==2:self.assertEqual(msg['t'],'q9_gap')
            if i==3:self.assertEqual(msg['t'],'status')
            if i in (2,3):self.assertEqual(block(i)['t'],'q9_ack')
        self.assertEqual((b.gaps,b.duplicates),(1,1))
        for i in range(1,369):
            t[0]=40*i
            if i%5==0:send()
            if i%25==0 and i<=150:block(4+i//25)
            rt.motion.tick(None)
            if i<100:self.assertEqual(b.played,0)
        self.assertEqual((b.state,b.played),('done',250))
        self.assertEqual(rt.motion.out.values,[0]*3)
    def test_cutoff_and_stop(self):
        for reason in ['heartbeat','stop','missing','late']:
            t,rt,b,send,block=receiver()
            for i in (1,2,2,3,4):block(i)
            t[0]=2000;send()
            t[0]=4000;rt.motion.tick(None)
            self.assertEqual(b.played,1)
            if reason=='stop':send('stop')
            if reason=='heartbeat':t[0]=5001
            if reason=='missing':del b.q[1];t[0]=4040
            if reason=='late':t[0]=4080
            rt.motion.tick(None)
            self.assertEqual(b.state,reason)
            self.assertEqual(rt.motion.out.values,[0]*3)
if __name__=='__main__':unittest.main()
