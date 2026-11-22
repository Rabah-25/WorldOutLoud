// Shared PCM framing and playback for Gemini Live. No recognition or synthesis engine.
export function encodePcm(chunks){
  let text='';
  for(const samples of chunks)for(const value of samples){text+=String.fromCharCode(value&255,(value>>8)&255);}
  return btoa(text);
}
export async function playPcm(context,result,signal){
  const binary=atob(result.audio),values=new Float32Array(binary.length/2);
  if(binary.length%2 || !values.length || values.length>480000)throw Error('Invalid bounded PCM audio');
  for(let i=0;i<values.length;i++){let value=binary.charCodeAt(i*2)|(binary.charCodeAt(i*2+1)<<8);if(value>=32768)value-=65536;values[i]=value/32768;}
  const buffer=context.createBuffer(1,values.length,24000);buffer.copyToChannel(values,0);
  const speaker=context.createBufferSource();speaker.buffer=buffer;speaker.connect(context.destination);
  await new Promise((resolve,reject)=>{
    const abort=()=>{speaker.onended=null;signal?.removeEventListener('abort',abort);try{speaker.stop();}catch{}speaker.disconnect();reject(new DOMException('Stopped','AbortError'));};
    signal?.addEventListener('abort',abort,{once:true});speaker.onended=()=>{signal?.removeEventListener('abort',abort);speaker.disconnect();resolve();};
    if(signal?.aborted)abort();else speaker.start();
  });
}
