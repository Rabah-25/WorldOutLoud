import base64
import json
from types import SimpleNamespace
from backend.speech import synthesize


def test_generated_speech_uses_stdout_not_files(tmp_path,monkeypatch):
    voice=tmp_path/'voice.onnx'
    (tmp_path/'voice.onnx.json').write_text(json.dumps({'audio':{'sample_rate':24000},'phoneme_test':'\u0101'},ensure_ascii=False),encoding='utf-8')
    monkeypatch.setenv('PIPER_MODEL_EN',str(voice));monkeypatch.setenv('PIPER_EXECUTABLE','piper')
    def command(args,**kwargs):
        assert '--output-raw' in args and '--output_file' not in args
        return SimpleNamespace(stdout=b'\x00\x00'*240)
    monkeypatch.setattr('backend.speech.subprocess.run',command)
    assert len(base64.b64decode(synthesize('Hello','en')))==480
    assert sorted(p.name for p in tmp_path.iterdir())==['voice.onnx.json']
