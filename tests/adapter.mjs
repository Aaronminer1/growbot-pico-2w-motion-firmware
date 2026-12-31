import assert from 'node:assert/strict';
import {attachReplay} from '../bench/android/assets/replay.mjs';
const sent=[];
const body={ws:{readyState:1},get ready(){return this.ws.readyState===1},
 act(steps,mode){this.ws.send(JSON.stringify({t:'act',steps,mode}));}};
const q=attachReplay(body,'test',m=>sent.push(m),()=>assert.fail());
try{
 q.act([{l:80,r:88,ms:40}],'append');
 q.receive({t:'q9_ack',sid:'stale',seq:1,ok:1});
 assert.equal(q.outstanding(),1);
 q.receive({t:'q9_gap',sid:'test',seq:1});
 assert.deepEqual(sent[0],sent[1]);
 q.receive({t:'q9_ack',sid:'test',seq:1,ok:1});
 assert.equal(q.outstanding(),0);
}finally{q.stop()}
assert.equal(sent.at(-1).t,'stop');
assert.throws(()=>q.act([]));
