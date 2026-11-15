"""Real local Piper->Vosk test using synthetic speech, never a microphone claim."""
import os,time,json,base64
from pathlib import Path
import numpy as np
from backend.speech import synthesize,transcribe

def configure():
    root=Path.cwd();models=root/'models/speech'
    os.environ['PIPER_EXECUTABLE']=str(root/'.venv/Scripts/piper.exe')
    for lang,voice,model in [('EN','en_US-ryan-low','vosk-model-small-en-us-0.15'),('FR','fr_FR-siwis-medium','vosk-model-small-fr-0.22')]:
        os.environ['PIPER_MODEL_'+lang]=str(models/(voice+'.onnx'))
        os.environ['VOSK_MODEL_'+lang]=str(models/model)

def main():
    import vosk;vosk.SetLogLevel(-1)
    configure();results=[]
    for lang,text in [('en','Read the sign.'),('fr','Lis le panneau.')]:
        start=time.perf_counter();encoded=synthesize(text,lang);tts_ms=(time.perf_counter()-start)*1000
        values=np.frombuffer(base64.b64decode(encoded),dtype='<i2')
        pcm=np.interp(np.arange(0,len(values),24000/16000),np.arange(len(values)),values).astype('<i2').tobytes()
        start=time.perf_counter();recognized=transcribe(pcm,lang);stt_ms=(time.perf_counter()-start)*1000
        results.append({'language':lang,'input_text':text,'recognized':recognized,'tts_ms':round(tts_ms,2),'stt_ms':round(stt_ms,2),'audio_seconds':round(len(pcm)/32000,2)})
    report={'kind':'actual local Piper synthesis and Vosk transcription of synthesized questions; not microphone or speaker playback verification','results':results}
    Path('evidence/test-results/local-speech-roundtrip.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
