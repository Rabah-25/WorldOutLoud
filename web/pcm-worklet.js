class PcmCapture extends AudioWorkletProcessor {
  constructor(){super();this.phase=0;this.sum=0;this.count=0;this.output=[];}
  process(inputs){
    const channel=inputs[0]?.[0];
    if(channel)for(const value of channel){
      this.sum+=value;this.count++;this.phase+=16000;
      if(this.phase>=sampleRate){
        this.output.push(Math.round(Math.max(-1,Math.min(1,this.sum/this.count))*32767));
        this.phase-=sampleRate;this.sum=0;this.count=0;
      }
      if(this.output.length===320){
        const samples=new Int16Array(this.output);this.port.postMessage(samples,[samples.buffer]);this.output=[];
      }
    }
    return true;
  }
}
registerProcessor('wol-pcm-capture',PcmCapture);
