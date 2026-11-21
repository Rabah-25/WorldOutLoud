"""Free local Vosk STT + Piper TTS fallback. Explicit local models, no downloads."""
import base64
import json
import os
import subprocess
from pathlib import Path
import numpy as np


def transcribe(audio, language):
    from vosk import Model, KaldiRecognizer
    path = os.environ.get('VOSK_MODEL_' + language.upper())
    if not path or not Path(path).is_dir():
        raise RuntimeError('Local Vosk model missing')
    # One fallback request at a time; model cache avoids repeated load after the first turn.
    if path not in models:
        models[path] = Model(path)
    recognizer = KaldiRecognizer(models[path], 16000)
    recognizer.AcceptWaveform(audio)
    return str(json.loads(recognizer.FinalResult()).get('text', '')).strip()


models = {}


def synthesize(text, language, timeout=25):
    voice = os.environ.get('PIPER_MODEL_' + language.upper())
    executable = os.environ.get('PIPER_EXECUTABLE')
    if not voice or not executable:
        raise RuntimeError('Local Piper voice missing')
    # Voice config is a pretrained asset. Generated speech is never written to disk.
    rate=int(json.loads(Path(voice+'.json').read_text(encoding='utf-8'))['audio']['sample_rate'])
    if rate<8000 or rate>48000:raise ValueError('Unsupported voice sample rate')
    result=subprocess.run([executable,'--model',voice,'--output-raw'],input=text.encode('utf-8'),
                          capture_output=True,timeout=timeout,check=True)
    if len(result.stdout)%2:raise ValueError('Invalid PCM16 speech')
    values=np.frombuffer(result.stdout[:rate*20*2],dtype='<i2')
    if not len(values):raise ValueError('Empty speech output')
    samples=np.interp(np.arange(0,len(values),rate/24000),np.arange(len(values)),values).astype('<i2')
    return base64.b64encode(samples.tobytes()).decode()
