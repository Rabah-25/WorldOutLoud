// Authenticated application websocket only. Provider credentials never reach this tab.
import {encodePcm} from './audio.js';
export function liveUrl(origin){const url=new URL('/api/live',origin);if(url.protocol!=='https:')throw Error('Gemini Live requires HTTPS');url.protocol='wss:';return url.href;}
export function decodeAudio(part){
  if(!/^audio\/pcm(?:;rate=24000)?$/.test(part.mimeType || ''))throw Error('LIVE_AUDIO_FORMAT_INVALID');
  const raw=atob(part.data);if(!raw.length || raw.length%2 || raw.length>960000)throw Error('LIVE_AUDIO_CHUNK_INVALID');
  const samples=new Float32Array(raw.length/2);for(let i=0;i<samples.length;i++){let v=raw.charCodeAt(i*2)|(raw.charCodeAt(i*2+1)<<8);samples[i]=(v>=32768?v-65536:v)/32768;}return samples;
}
export function recoveryDelay(failures,retrySeconds=0){return Math.max(Math.min(86400,Math.max(0,Number(retrySeconds)||0))*1000,Math.min(60000,1000*2**Math.min(6,Math.max(0,failures))));}
export function waitForRetry(signal,ms){return new Promise(resolve=>{
 if(signal.aborted){resolve();return;}
 const done=()=>{clearTimeout(timer);signal.removeEventListener('abort',done);resolve();};
 const timer=setTimeout(done,ms);signal.addEventListener('abort',done,{once:true});
});}
export async function geminiLive(auth,language,signal,onState=()=>{},onResult=()=>{},allowImages=false,sessionId=null){
 const context=new AudioContext(),speakers=new Set();let media,source,node,gain,socket,resume=null,next=0,question='',answer='';
 const stopAudio=()=>{for(const speaker of speakers){try{speaker.stop();}catch{}speaker.disconnect();}speakers.clear();next=context.currentTime;};
 const stop=()=>{socket?.close();stopAudio();media?.getTracks().forEach(track=>track.stop());};
 signal.addEventListener('abort',stop,{once:true});
 try{
  await context.resume();if(signal.aborted)return;
  media=await navigator.mediaDevices.getUserMedia({audio:{channelCount:1,echoCancellation:true,noiseSuppression:true},video:false});
  if(signal.aborted)return;
  await context.audioWorklet.addModule(new URL('../worklets/pcm-worklet.js',import.meta.url));
  source=context.createMediaStreamSource(media);node=new AudioWorkletNode(context,'wol-pcm-capture');gain=context.createGain();gain.gain.value=0;source.connect(node);node.connect(gain);gain.connect(context.destination);
  let failures=0;
  while(!signal.aborted){
   const token=await auth.accessToken();if(signal.aborted)return;
   let ready=false,hadReady=false,retrySeconds=0;
   await new Promise((resolve,reject)=>{
    socket=new WebSocket(liveUrl(window.location.origin));onState('connecting');
    const timeout=setTimeout(()=>{retrySeconds=20;socket.close();resolve();},20000);
    socket.onopen=()=>{if(signal.aborted){socket.close();return;}socket.send(JSON.stringify({token,language,resume_id:resume,allow_images:allowImages,session_id:sessionId}));};
    node.port.onmessage=event=>{if(!signal.aborted && ready && socket.readyState===WebSocket.OPEN && socket.bufferedAmount<64000)socket.send(JSON.stringify({audio:encodePcm([event.data])}));};
    socket.onerror=()=>{clearTimeout(timeout);socket.close();resolve();};
    socket.onmessage=event=>{if(signal.aborted)return;try{
     const data=JSON.parse(event.data);
     if(data.history_error)onState('History save unconfirmed: '+data.history_error);
     if(data.error){clearTimeout(timeout);ready=false;retrySeconds=data.retry_after_seconds||60;onState(data.error);socket.close();resolve();return;}
     if(data.ready){clearTimeout(timeout);ready=true;hadReady=true;resume=data.resume_id;onState('listening');}
     if(data.reconnect){socket.close();}
     const content=data.serverContent;if(!content)return;
     if(content.interrupted){stopAudio();question='';answer='';onState('listening');}
     question+=content.inputTranscription?.text || '';answer+=content.outputTranscription?.text || '';
     for(const part of content.modelTurn?.parts || [])if(part.inlineData){
      const samples=decodeAudio(part.inlineData);if(next-context.currentTime>8)stopAudio();
      const buffer=context.createBuffer(1,samples.length,24000);buffer.copyToChannel(samples,0);
      const speaker=context.createBufferSource();speaker.buffer=buffer;speaker.connect(context.destination);speakers.add(speaker);speaker.onended=()=>{speakers.delete(speaker);speaker.disconnect();};next=Math.max(next,context.currentTime);speaker.start(next);next+=buffer.duration;onState('speaking');
     }
     if(content.turnComplete){onResult({question,answer,provider:'gemini-live'});question='';answer='';onState('listening');}
    }catch(error){clearTimeout(timeout);socket.close();reject(error);}};
    socket.onclose=()=>{clearTimeout(timeout);ready=false;resolve();};
   });
   if(signal.aborted)break;
   failures=hadReady?0:Math.min(6,failures+1);
   const delay=recoveryDelay(failures,retrySeconds);onState('reconnecting ('+Math.ceil(delay/1000)+'s)');
   await waitForRetry(signal,delay);
  }
 }finally{signal.removeEventListener('abort',stop);stop();source?.disconnect();node?.disconnect();gain?.disconnect();await context.close();onState('idle');}
}
