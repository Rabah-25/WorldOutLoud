import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import {encodePcm,localSpeechTurn,playPcm} from '../web/local-speech.js';

test('PCM16 encoding is little endian including negative samples',()=>{
 assert.deepEqual([...Buffer.from(encodePcm([new Int16Array([0,32767,-32768,-1])]),'base64')],[0,0,255,127,0,128,255,255]);
});

test('PCM playback stops and disconnects on interruption',async()=>{
 let started=0,stopped=0,disconnected=0;
 const speaker={start(){started++;},stop(){stopped++;},disconnect(){disconnected++;}};
 const context={destination:{},createBuffer(){return {copyToChannel(){}};},createBufferSource(){return {...speaker,connect(){}};}};
 const controller=new AbortController();
 const result=playPcm(context,{audio:Buffer.from([0,0,1,0]).toString('base64')},controller.signal);
 controller.abort();await assert.rejects(result,{name:'AbortError'});
 assert.equal(started,1);assert.equal(stopped,1);assert.equal(disconnected,1);
});
test('worklet preserves fractional rate state and emits bounded 16k chunks',()=>{
 let Processor;const messages=[];
 vm.runInNewContext(fs.readFileSync('web/pcm-worklet.js','utf8'),{sampleRate:48000,Int16Array,AudioWorkletProcessor:class{constructor(){this.port={postMessage:data=>messages.push(data)};}},registerProcessor:(name,value)=>{assert.equal(name,'wol-pcm-capture');Processor=value;}});
 const processor=new Processor();
 for(let i=0;i<8;i++)processor.process([[new Float32Array(128).fill(1)]]);
 assert.equal(messages.length,1);assert.equal(messages[0].length,320);assert.equal(messages[0][0],32767);
});
test('microphone denial closes audio resources and never sends a question',async()=>{
 let closed=0,requests=0;
 globalThis.AudioWorkletNode=class{};
 globalThis.window={AudioContext:class{audioWorklet={};async resume(){}async close(){closed++;}}};
 Object.defineProperty(globalThis,'navigator',{configurable:true,value:{mediaDevices:{getUserMedia:async()=>{throw new DOMException('denied','NotAllowedError');}}}});
 await assert.rejects(localSpeechTurn(async()=>{requests++;},'en',new AbortController().signal),{name:'NotAllowedError'});
 assert.equal(closed,1);assert.equal(requests,0);
});
test('stop during permission wait releases a late microphone stream',async()=>{
 let release,started,stopped=0,closed=0,requests=0;
 const ready=new Promise(resolve=>started=resolve);
 globalThis.AudioWorkletNode=class{};
 globalThis.window={AudioContext:class{audioWorklet={};async resume(){}async close(){closed++;}}};
 Object.defineProperty(globalThis,'navigator',{configurable:true,value:{mediaDevices:{getUserMedia:()=>{started();return new Promise(resolve=>release=resolve);}}}});
 const controller=new AbortController();const turn=localSpeechTurn(async()=>requests++,'fr',controller.signal);
 await ready;controller.abort();release({getTracks:()=>[{stop:()=>stopped++}]});
 await assert.rejects(turn,{name:'AbortError'});assert.equal(stopped,1);assert.equal(closed,1);assert.equal(requests,0);
});


test('unsupported local capture fails before requesting microphone permission',async()=>{
 let requested=0,closed=0;
 globalThis.window={AudioContext:class{async resume(){}async close(){closed++;}}};
 Object.defineProperty(globalThis,'navigator',{configurable:true,value:{mediaDevices:{getUserMedia:async()=>{requested++;}}}});
 await assert.rejects(localSpeechTurn(async()=>{},'en',new AbortController().signal),/Local capture unavailable/);
 assert.equal(requested,0);assert.equal(closed,1);
});
