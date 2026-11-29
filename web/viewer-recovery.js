// Bounded retries belong to a user-requested viewer, never a stopped/signed-out session.
export class ViewerRecovery {
  constructor(retry, schedule=setTimeout, cancel=clearTimeout){this.retry=retry;this.schedule=schedule;this.cancelTimer=cancel;this.active=false;this.attempts=0;this.timer=null;}
  begin(manual=true){this.active=true;if(manual)this.attempts=0;}
  cancel(){this.active=false;if(this.timer!==null)this.cancelTimer(this.timer);this.timer=null;}
  connected(){this.attempts=0;if(this.timer!==null)this.cancelTimer(this.timer);this.timer=null;}
  reconnect(){if(!this.active||this.timer!==null||this.attempts>=5)return;const delay=Math.min(10000,1000*2**this.attempts++);this.timer=this.schedule(()=>{this.timer=null;if(this.active)this.retry();},delay);}
}
