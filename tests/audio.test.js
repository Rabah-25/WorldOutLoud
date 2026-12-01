import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import {encodePcm,playPcm} from '../dashboard/src/services/audio.js';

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
 vm.runInNewContext(fs.readFileSync('dashboard/src/worklets/pcm-worklet.js','utf8'),{sampleRate:48000,Int16Array,AudioWorkletProcessor:class{constructor(){this.port={postMessage:data=>messages.push(data)};}},registerProcessor:(name,value)=>{assert.equal(name,'wol-pcm-capture');Processor=value;}});
 const processor=new Processor();
 for(let i=0;i<8;i++)processor.process([[new Float32Array(128).fill(1)]]);
 assert.equal(messages.length,1);assert.equal(messages[0].length,320);assert.equal(messages[0][0],32767);
});