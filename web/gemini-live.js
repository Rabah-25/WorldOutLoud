// Authenticated application websocket only. Provider credentials never reach this tab.
import {encodePcm} from './local-speech.js';
export function liveUrl(origin){const url=new URL('/api/live',origin);if(url.protocol!=='https:')throw Error('Gemini Live requires HTTPS');url.protocol='wss:';return url.href;}
export function decodeAudio(part){
  if(!/^audio\/pcm(?:;rate=24000)?$/.test(part.mimeType || ''))throw Error('LIVE_AUDIO_FORMAT_INVALID');
  const raw=atob(part.data);if(!raw.length || raw.length%2 || raw.length>960000)throw Error('LIVE_AUDIO_CHUNK_INVALID');
  const samples=new Float32Array(raw.length/2);for(let i=0;i<samples.length;i++){let v=raw.charCodeAt(i*2)|(raw.charCodeAt(i*2+1)<<8);samples[i]=(v>=32768?v-65536:v)/32768;}return samples;
}
export async function geminiLive(auth,language,signal,onState=()=>{},onResult=()=>{},allowImages=false,sessionId=null){
 const context=new AudioContext(),speakers=new Set();let media,source,node,gain,socket,resume=null,next=0,question='',answer='';
 const stopAudio=()=>{for(const speaker of speakers){try{speaker.stop();}catch{}speaker.disconnect();}speakers.clear();next=context.currentTime;};
 const stop=()=>{socket?.close();stopAudio();media?.getTracks().forEach(track=>track.stop());};
 signal.addEventListener('abort',stop,{once:true});
 try{
  await context.resume();if(signal.aborted)return;
  media=await navigator.mediaDevices.getUserMedia({audio:{channelCount:1,echoCancellation:true,noiseSuppression:true},video:false});
  if(signal.aborted)return;
  await context.audioWorklet.addModule(new URL('./pcm-worklet.js',import.meta.url));
  source=context.createMediaStreamSource(media);node=new AudioWorkletNode(context,'wol-pcm-capture');gain=context.createGain();gain.gain.value=0;source.connect(node);node.connect(gain);gain.connect(context.destination);
  for(let attempt=0;attempt<3 && !signal.aborted;attempt++){
   const token=await auth.accessToken();if(signal.aborted)return;
   let ready=false,reconnect=false;
   await new Promise((resolve,reject)=>{
    socket=new WebSocket(liveUrl(window.location.origin));onState('connecting');
    const timeout=setTimeout(()=>{socket.close();reject(Error('LIVE_SETUP_TIMEOUT'));},20000);
    socket.onopen=()=>{if(signal.aborted){socket.close();return;}socket.send(JSON.stringify({token,language,resume_id:resume,allow_images:allowImages,session_id:sessionId}));};
    node.port.onmessage=event=>{if(!signal.aborted && ready && socket.readyState===WebSocket.OPEN && socket.bufferedAmount<64000)socket.send(JSON.stringify({audio:encodePcm([event.data])}));};
    socket.onerror=()=>{clearTimeout(timeout);reject(Error('LIVE_CONNECTION_FAILED'));};
    socket.onmessage=event=>{if(signal.aborted)return;try{
     const data=JSON.parse(event.data);
     if(data.error){clearTimeout(timeout);ready=false;socket.close();reject(Error(data.error));return;}
     if(data.ready){clearTimeout(timeout);ready=true;resume=data.resume_id;onState('listening');}
     if(data.reconnect){reconnect=true;socket.close();}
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
   stopAudio();if(!reconnect || signal.aborted)break;
  }
 }finally{signal.removeEventListener('abort',stop);stop();source?.disconnect();node?.disconnect();gain?.disconnect();await context.close();onState('idle');}
}
