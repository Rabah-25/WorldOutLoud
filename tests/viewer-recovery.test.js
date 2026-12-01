import test from 'node:test';import assert from 'node:assert/strict';import {ViewerRecovery,decoderCounters} from '../dashboard/src/services/viewer-recovery.js';
test('decoder freshness remains observable when the receiver disappears or omits framesDecoded',()=>{
 assert.deepEqual(decoderCounters(undefined,{totalVideoFrames:1336,droppedVideoFrames:2}),{decoded:1336,dropped:2});
 assert.deepEqual(decoderCounters({kind:'video'},{totalVideoFrames:1336,droppedVideoFrames:2}),{decoded:1336,dropped:2});
 assert.deepEqual(decoderCounters({framesDecoded:0,framesDropped:0},{totalVideoFrames:100}),{decoded:0,dropped:0});
 assert.deepEqual(decoderCounters(undefined,undefined),{decoded:null,dropped:null});
});
test('viewer retry is bounded and duplicate schedules do not create extra connections',()=>{let pending,attempts=0;const r=new ViewerRecovery(()=>attempts++,fn=>(pending=fn,1),()=>{});r.begin();for(let i=0;i<8;i++){r.reconnect();r.reconnect();if(pending){const fn=pending;pending=null;fn();}}assert.equal(attempts,5);});
test('stop cancels pending retries and success resets the retry budget',()=>{let pending,cancelled=0,calls=0;const r=new ViewerRecovery(()=>calls++,fn=>(pending=fn,1),()=>cancelled++);r.begin();r.reconnect();r.cancel();pending();assert.equal(calls,0);assert.equal(cancelled,1);r.begin(false);r.connected();assert.equal(r.attempts,0);});
