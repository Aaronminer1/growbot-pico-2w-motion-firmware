"""CPython tests for Q9 motion, no network or GPIO required."""
import unittest, sys, struct, time, zlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
clock=0
time.ticks_ms=lambda:clock
time.ticks_diff=lambda a,b:a-b
time.ticks_add=lambda a,b:a+b
import q9_motion as q

def frame(i):
    data=struct.pack('>HH',45,i)+bytes.fromhex('5dc5dc')*8
    return data+struct.pack('>I',zlib.crc32(data))

class TestMotion(unittest.TestCase):
    def setUp(self):
        global clock
        clock=0
        self.m=q.Motion(dict(pair=[4,5],peer='test'))
    def test_mapping_and_timeout(self):
        global clock
        self.m.command('growbot',dict(t='pose',lr='0,180'))
        self.assertEqual(self.m.out.values[4:6],[1000,2000])
        clock=500
        self.m.tick(None)
        self.assertFalse(any(self.m.out.values))
    def test_owner(self):
        self.m.command('growbot',dict(t='routine',name='wiggle'))
        self.assertRaises(ValueError,self.m.command,'local',dict(t='frame',us=[1500]*16))
        self.m.command('local',dict(t='stop'))
        self.m.command('local',dict(t='frame',us=[1500]*16))
        self.m.command('growbot',dict(t='stop'))
        self.assertFalse(any(self.m.out.values))
    def test_replay(self):
        global clock
        sent=[]
        self.m.command('local',dict(t='play',sid=45,count=105))
        r=self.m.stream
        for i in reversed(range(105)):
            if i!=2:r.accept(frame(i))
        r.accept(frame(0))
        r.accept(frame(2)[:-1]+bytes([frame(2)[-1]^1]))
        clock=2000
        self.m.tick(sent.append)
        self.assertEqual(self.m.out.writes,0)
        self.assertIn(b'RQ'+struct.pack('>HHI',45,2,1),sent)
        r.accept(frame(2))
        for i in range(106):
            clock=2020+20*i
            self.m.tick(sent.append)
        self.assertEqual(self.m.last['issued'],105)
        self.assertEqual(self.m.last['duplicates'],1)
        self.assertEqual(self.m.last['reason'],'complete')
        self.assertEqual(self.m.out.writes,105*16)
        self.assertFalse(any(self.m.out.values))
    def test_gap(self):
        global clock
        self.m.command('local',dict(t='play',sid=45,count=101))
        r=self.m.stream
        for i in range(100):r.accept(frame(i))
        for clock in range(2000,4001,20):self.m.tick(lambda b:None)
        self.assertEqual(r.at,100)
        self.assertEqual(r.holds,1)
        clock=4200
        r.accept(frame(100))
        self.m.tick(lambda b:None)
        self.assertEqual(r.at,101)
        self.m.command('growbot',dict(t='stop'))
        self.assertFalse(any(self.m.out.values))
    def test_bad_frame(self):
        self.assertRaises(ValueError,self.m.command,'local',dict(t='frame',us=[1400]*15+[2100]))
        self.assertEqual(self.m.out.writes,0)
if __name__=='__main__':unittest.main()
