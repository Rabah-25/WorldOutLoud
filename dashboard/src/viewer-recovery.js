// Bounded retries belong to a user-requested viewer, never a stopped/signed-out session.
export function decoderCounters(inbound, quality) {
  return {decoded:inbound?.framesDecoded??quality?.totalVideoFrames??null,
    dropped:inbound?.framesDropped??quality?.droppedVideoFrames??null};
}
export class ViewerRecovery {
  constructor(retry, schedule=(fn,ms)=>globalThis.setTimeout(fn,ms), cancel=handle=>globalThis.clearTimeout(handle)){this.retry=retry;this.schedule=schedule;this.cancelTimer=cancel;this.active=false;this.attempts=0;this.timer=null;this.events=[];}
  record(event){this.events.push({utc:new Date().toISOString(),event});this.events=this.events.slice(-20);}
  snapshot(){return {active:this.active,attempts:this.attempts,pending:this.timer!==null,events:this.events};}
  begin(manual=true){this.active=true;if(manual)this.attempts=0;this.record('begin');}
  cancel(){this.active=false;if(this.timer!==null)this.cancelTimer(this.timer);this.timer=null;this.record('cancel');}
  connected(){this.attempts=0;if(this.timer!==null)this.cancelTimer(this.timer);this.timer=null;this.record('connected');}
  reconnect(){if(!this.active||this.timer!==null||this.attempts>=5)return;this.record('schedule');const delay=Math.min(10000,1000*2**this.attempts++);this.timer=this.schedule(()=>{this.timer=null;this.record('retry');if(this.active)this.retry();},delay);}
}
