"""Reproduce the tested free local speech assets; no inference API or user audio."""
import concurrent.futures,hashlib,math,urllib.request,zipfile
from pathlib import Path
from scripts.fetch_local_assets import fetch

REVISION='6b9cfaacb4fb2e02a9621227e3c1a48bec9710c3'
VOICES=[('en/en_US/ryan/low/','en_US-ryan-low',63104526,'8d21a085cc4c0010f1f3e91d5008c8691277ccfa744eb0d747becd33a3444baf','b27147e56b0525962609f82f58171f4618cbf17c6fb043d7d724ff28cc4aed60'),('fr/fr_FR/siwis/medium/','fr_FR-siwis-medium',63221984,'b1d946fd68d0347155fa59bce0a018924abbef3c1561181db45ca463d83963ef','df814aa3dfedd00510a07144442cc0a220ff21e43d03c3b078444fc0be68fc37')]


def ranged_fetch(url,path,size,digest):
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()==digest:return
    chunk=1024*1024;folder=path.parent/(path.name+'.parts');folder.mkdir(exist_ok=True)
    def part(index):
        start=index*chunk;end=min(size,(index+1)*chunk)-1;target=folder/str(index)
        if target.exists() and target.stat().st_size==end-start+1:return
        with urllib.request.urlopen(urllib.request.Request(url+'?download=true&part='+str(index),headers={'Range':f'bytes={start}-{end}'}),timeout=60) as source:
            if source.status!=206:raise RuntimeError('Expected bounded range response')
            data=source.read()
        if len(data)!=end-start+1:raise RuntimeError('Incomplete voice chunk')
        target.write_bytes(data)
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:list(pool.map(part,range(math.ceil(size/chunk))))
    temporary=path.with_suffix(path.suffix+'.partial')
    with temporary.open('wb') as target:
        for index in range(math.ceil(size/chunk)):target.write((folder/str(index)).read_bytes())
    if hashlib.sha256(temporary.read_bytes()).hexdigest()!=digest:raise RuntimeError('Voice hash mismatch')
    temporary.replace(path);print('Verified',path.name)


def main():
    root=Path('models/speech');root.mkdir(parents=True,exist_ok=True)
    for name,short,digest in [('vosk-model-small-en-us-0.15','en','30f26242c4eb449f948e42cb302dd7a686cb29a3423a8367f99ff41780942498'),('vosk-model-small-fr-0.22','fr','cabf6180e177eb9b3a9a9d43a437bd5e549f3a7d09525e5d69a3fed787be12ad')]:
        archive=root/(short+'.zip');fetch('https://alphacephei.com/vosk/models/'+name+'.zip',archive,digest)
        if not (root/name).exists():
            with zipfile.ZipFile(archive) as source:source.extractall(root)
    base='https://huggingface.co/rhasspy/piper-voices/resolve/'+REVISION+'/'
    for prefix,name,size,digest,config_digest in VOICES:
        ranged_fetch(base+prefix+name+'.onnx',root/(name+'.onnx'),size,digest)
        fetch(base+prefix+name+'.onnx.json',root/(name+'.onnx.json'),config_digest)
        fetch(base+prefix+'MODEL_CARD',root/(name+'-MODEL_CARD'))
    print('Assets ready. English Ryan voice is CC BY-NC-SA4.0; French Siwis is CC BY4.0. Preserve model-card attribution. See docs/SPEECH.md.')

if __name__=='__main__':main()
