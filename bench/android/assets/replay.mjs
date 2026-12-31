// Opt-in gesture adapter. Use only with a negotiated, session-aware receiver.
export function replayBody(body, sid, send, fail, clock=()=>performance.now()){
 let seq=0,closed=false;
 const pending=new Map();
 function cancel(){
  if(closed)return;
  closed=true; pending.clear();clearInterval(timer);
  send({t:'stop',sid,through:seq});
 }
 function tick(){
  for(const [i,v] of pending){
   const age=clock()-v.start;
   if(age>=2800){cancel();fail(i);return}
   if(age>=v.next){v.next=age+150;send(v.frame)}
  }
 }
 const timer=setInterval(tick,25);
 return {
  act(steps,mode='replace'){
   if(closed||!body.ready||pending.size>=32)throw Error('Unavailable');
   if(mode==='replace')pending.clear();
   const rid=body.act(steps,mode);
   return rid;
  },
  // Substitute this send method for the gesture lane only after negotiation.
  capture(m){
   if(closed||m.t!=='act'||pending.size>=32)throw Error('Invalid gesture');
   const frame={t:'q9_act',sid,seq:++seq,gesture:m};
   pending.set(seq,{start:clock(),next:150,frame});send(frame);
  },
  receive(m){
   if(closed||m.sid!==sid)return;
   const v=pending.get(m.seq);if(!v)return;
   if(m.t==='q9_ack'&&m.ok===1)pending.delete(m.seq);
   else if(m.t==='q9_gap')send(v.frame);
   else if(m.t==='q9_ack'){cancel();fail(m.seq)}
  },
  stop:cancel, outstanding:()=>pending.size
 };
}

// Return a facade for an already connected RelayBody. Never replace the live socket.
export function attachReplay(body,sid,send,fail){
 if(!sid||typeof send!=='function'||typeof fail!=='function')throw Error('Session required');
 let q;
 const adapter=new Proxy(body,{
  get(target,k){
   if(k==='ws')return {readyState:target.ready?1:0,send:s=>q.capture(JSON.parse(s))};
   return Reflect.get(target,k,target)
  }
 });
 q=replayBody(adapter,sid,send,fail);
 return q
}
