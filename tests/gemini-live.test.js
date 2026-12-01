import test from 'node:test';
import assert from 'node:assert/strict';
import {liveUrl,decodeAudio,geminiLive,recoveryDelay,waitForRetry} from '../dashboard/src/services/gemini-live.js';
test('recovery honors provider cooldown and continues beyond four rotations without a tight loop',async()=>{
 assert.equal(recoveryDelay(0),1000);assert.equal(recoveryDelay(10),60000);
 assert.equal(recoveryDelay(2,120),120000);
 const controller=new AbortController();const pending=waitForRetry(controller.signal,60000);controller.abort();await pending;
});
test('Live uses secure app websocket; token is never in URL',()=>{assert.equal(liveUrl('https://demo.test/path'),'wss://demo.test/api/live');assert.throws(()=>liveUrl('http://demo.test'));});
test('Live validates real provider audio framing and converts signed PCM',()=>{const raw=String.fromCharCode(0,128,255,127);const samples=decodeAudio({mimeType:'audio/pcm;rate=24000',data:btoa(raw)});assert.equal(samples[0],-1);assert.ok(samples[1]>.99);assert.throws(()=>decodeAudio({mimeType:'audio/mp3',data:btoa(raw)}));assert.throws(()=>decodeAudio({mimeType:'audio/pcm',data:btoa('a')}));});

test('Live cancellation ignores late audio and releases owned resources',async()=>{
 const names=['window','navigator','AudioContext','AudioWorkletNode','WebSocket'];const before=Object.fromEntries(names.map(name=>[name,Object.getOwnPropertyDescriptor(globalThis,name)]));
 let socket,started=0,stopped=0,trackStops=0,closed=0,ready;
 const listening=new Promise(resolve=>ready=resolve),noop=()=>{};
 class Context{
  currentTime=0;destination={};audioWorklet={addModule:async()=>{}};
  async resume(){}async close(){closed++;}
  createMediaStreamSource(){return {connect:noop,disconnect:noop};}
  createGain(){return {gain:{value:1},connect:noop,disconnect:noop};}
  createBuffer(channels,length,rate){return {copyToChannel:noop,duration:length/rate};}
  createBufferSource(){return {connect:noop,disconnect:noop,start(){started++;},stop(){stopped++;}};}
 }
 class Capture{port={onmessage:null};connect(){}disconnect(){}}
 class Socket{
  static OPEN=1;readyState=1;bufferedAmount=0;
  constructor(){socket=this;queueMicrotask(()=>this.onopen());}
  send(raw){const value=JSON.parse(raw);if(value.token)queueMicrotask(()=>this.onmessage({data:JSON.stringify({ready:true,resume_id:'fixture-resume'})}));}
  close(){this.readyState=3;queueMicrotask(()=>this.onclose?.());}
 }
 const globals={window:{location:{origin:'https://fixture.test'}},navigator:{mediaDevices:{getUserMedia:async()=>({getTracks:()=>[{stop:()=>trackStops++}]})}},AudioContext:Context,AudioWorkletNode:Capture,WebSocket:Socket};
 for(const [name,value] of Object.entries(globals))Object.defineProperty(globalThis,name,{configurable:true,writable:true,value});
 try{
  const controller=new AbortController();const run=geminiLive({accessToken:async()=>'fixture-owner-token'},'en',controller.signal,state=>{if(state==='listening')ready();});await listening;
  for(let rotation=0;rotation<4;rotation++){
   const prior=socket;socket.onmessage({data:JSON.stringify({reconnect:true})});
   const deadline=Date.now()+3000;
   while(socket===prior&&Date.now()<deadline)await new Promise(resolve=>setTimeout(resolve,10));
   assert.notEqual(socket,prior,'healthy recovery stopped after a fixed number of rotations');
   await new Promise(resolve=>setTimeout(resolve,10));
  }
  const audio={data:JSON.stringify({serverContent:{modelTurn:{parts:[{inlineData:{mimeType:'audio/pcm;rate=24000',data:btoa('\0\0')}}]}}})};
  socket.onmessage(audio);assert.equal(started,1);
  socket.onmessage({data:JSON.stringify({serverContent:{interrupted:true}})});assert.equal(stopped,1);
  controller.abort();socket.onmessage(audio);await run;
  assert.equal(started,1);assert.ok(trackStops>=1);assert.equal(closed,1);
 }finally{for(const name of names){if(before[name])Object.defineProperty(globalThis,name,before[name]);else delete globalThis[name];}}
});
