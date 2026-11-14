"""Free local Vosk STT + Piper TTS fallback. Explicit local models, no downloads."""
import base64
import io
import json
import os
import subprocess
import tempfile
import wave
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


def synthesize(text, language):
    voice = os.environ.get('PIPER_MODEL_' + language.upper())
    executable = os.environ.get('PIPER_EXECUTABLE')
    if not voice or not executable:
        raise RuntimeError('Local Piper voice missing')
    with tempfile.TemporaryDirectory() as directory:
        target = Path(directory) / 'answer.wav'
        subprocess.run([executable, '--model', voice, '--output_file', str(target)],
                       input=text.encode('utf-8'), capture_output=True, timeout=25, check=True)
        with wave.open(str(target), 'rb') as wav:
            if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
                raise ValueError('Piper PCM16 mono output required')
            rate = wav.getframerate()
            values = np.frombuffer(wav.readframes(min(wav.getnframes(), rate * 20)), dtype='<i2')
        if not len(values):
            raise ValueError('Empty speech output')
        x = np.arange(len(values))
        samples = np.interp(np.arange(0, len(values), rate/24000), x, values).astype('<i2')
        return base64.b64encode(samples.tobytes()).decode()
