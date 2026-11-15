// Bounded local microphone -> authenticated backend Vosk/Piper -> PCM playback.
// No browser-vendor recognition or persistent audio files are used by this path.
export function encodePcm(chunks){
  let text='';
  for(const samples of chunks)for(const value of samples){text+=String.fromCharCode(value&255,(value>>8)&255);}
  return btoa(text);
}
export async function localSpeechTurn(api,language,signal,onState=()=>{},onResult=()=>{}){
  const Audio=window.AudioContext || window.webkitAudioContext;
  if(!Audio)throw Error('Local microphone capture unavailable');
  const context=new Audio();
  let media,source,node,silent,speaker;
  const cancelled=()=>{if(signal?.aborted)throw new DOMException('Stopped','AbortError');};
  const stopCapture=()=>{
    media?.getTracks().forEach(track=>track.stop());
    source?.disconnect();node?.disconnect();silent?.disconnect();
  };
  try {
    if(!context.audioWorklet || typeof AudioWorkletNode==='undefined')throw Error('Local capture unavailable; use browser recognition or typed questions');
    await context.resume();cancelled();
    media=await navigator.mediaDevices.getUserMedia({audio:{channelCount:1,echoCancellation:true,noiseSuppression:true},video:false});cancelled();
    await context.audioWorklet.addModule(new URL('./pcm-worklet.js',import.meta.url));cancelled();
    source=context.createMediaStreamSource(media);node=new AudioWorkletNode(context,'wol-pcm-capture');
    silent=context.createGain();silent.gain.value=0;source.connect(node);node.connect(silent);silent.connect(context.destination);
    onState('listening');
    const chunks=await new Promise((resolve,reject)=>{
      const parts=[];let samples=0,quiet=0,voiced=false;
      const abort=()=>finish(new DOMException('Stopped','AbortError'));
      const timer=setTimeout(()=>finish(),6500);
      function finish(error){clearTimeout(timer);signal?.removeEventListener('abort',abort);node.port.onmessage=null;error ? reject(error) : resolve(parts);}
      signal?.addEventListener('abort',abort,{once:true});
      node.port.onmessage=event=>{
        const part=event.data;if(!(part instanceof Int16Array))return;
        const limited=part.slice(0,Math.max(0,96000-samples));parts.push(limited);samples+=limited.length;
        const energy=limited.reduce((total,value)=>total+(value/32768)**2,0)/Math.max(1,limited.length);
        if(energy>.0004){voiced=true;quiet=0;}else quiet+=limited.length;
        if(samples>=96000 || (voiced && quiet>=11200))finish();
      };
      if(signal?.aborted)abort();
    });
    stopCapture();cancelled();
    if(!chunks.some(part=>part.some(value=>Math.abs(value)>100)))throw Error('No speech detected / Aucune parole détectée');
    onState('thinking');
    const result=await api('/speech',{method:'POST',signal,body:JSON.stringify({audio:encodePcm(chunks),language})});cancelled();
    onResult(result);onState('speaking');
    const binary=atob(result.audio),values=new Float32Array(binary.length/2);
    for(let i=0;i<values.length;i++){let value=binary.charCodeAt(i*2)|(binary.charCodeAt(i*2+1)<<8);if(value>=32768)value-=65536;values[i]=value/32768;}
    const buffer=context.createBuffer(1,values.length,24000);buffer.copyToChannel(values,0);speaker=context.createBufferSource();speaker.buffer=buffer;speaker.connect(context.destination);
    await new Promise((resolve,reject)=>{
      const abort=()=>{speaker.onended=null;try{speaker.stop();}catch{}reject(new DOMException('Stopped','AbortError'));};
      signal?.addEventListener('abort',abort,{once:true});speaker.onended=()=>{signal?.removeEventListener('abort',abort);resolve();};
      if(signal?.aborted)abort();else speaker.start();
    });
    onState('idle');return result;
  } finally {
    stopCapture();try{speaker?.stop();}catch{}
    await context.close();
  }
}
