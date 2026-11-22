"""One owned, authenticated loopback-only llama.cpp process; never a public model API."""
import os,secrets,socket,subprocess,time,hashlib
from contextlib import contextmanager
from pathlib import Path
import httpx
from .fetch_vlm import VERSION,MODEL,PROJECTOR,HASHES


@contextmanager
def running(threads=4):
    root=Path(__file__).resolve().parents[1]
    executable=root/'tools/llama'/VERSION/'llama-server.exe'
    weights=root/'models/vlm'
    if not all(p.is_file() for p in (executable,weights/MODEL,weights/PROJECTOR)):
        raise RuntimeError('LOCAL_VLM_ASSETS_MISSING: run python -m scripts.fetch_vlm')
    verifying=time.monotonic()
    for name,digest in HASHES.items():
        with (weights/name).open('rb') as stream:
            if hashlib.file_digest(stream,'sha256').hexdigest()!=digest:raise RuntimeError('LOCAL_VLM_ASSET_INTEGRITY_FAILED')
    verified_ms=round((time.monotonic()-verifying)*1000,2)
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    key=secrets.token_urlsafe(32);url='http://127.0.0.1:'+str(port)
    log=root/'tmp/local-vlm-runtime.log';log.parent.mkdir(exist_ok=True)
    # Official image chat API/flags: github.com/ggml-org/llama.cpp/tools/server/README.md.
    with log.open('wb') as output:
        child=subprocess.Popen([str(executable),'-m',str(weights/MODEL),'--mmproj',str(weights/PROJECTOR),'--alias','local-vision','--host','127.0.0.1','--port',str(port),'--parallel','1','--ctx-size','4096','--threads',str(threads),'--threads-batch',str(threads),'--n-gpu-layers','0','--image-max-tokens','256','--no-webui','--no-warmup','--log-verbosity','1'],stdout=output,stderr=subprocess.STDOUT,env={**os.environ,'LLAMA_API_KEY':key},creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        start=time.monotonic()
        try:
            with httpx.Client(timeout=2,trust_env=False) as client:
                while time.monotonic()-start<120:
                    if child.poll() is not None:raise RuntimeError('LOCAL_VLM_PROCESS_FAILED; inspect private runtime log')
                    try:
                        if client.get(url+'/health',headers={'Authorization':'Bearer '+key}).status_code==200:break
                    except httpx.RequestError:pass
                    time.sleep(.25)
                else:raise RuntimeError('LOCAL_VLM_LOAD_TIMEOUT')
            yield {'LOCAL_VLM_URL':url,'LOCAL_VLM_KEY':key,'load_ms':round((time.monotonic()-start)*1000,2),'asset_verification_ms':verified_ms,'pid':child.pid}
        finally:
            if child.poll() is None:
                child.terminate()
                try:child.wait(10)
                except subprocess.TimeoutExpired:child.kill();child.wait(5)

def main(command=None):
    import sys,runpy
    command=sys.argv[1:] if command is None else command
    if not command:raise SystemExit('Pass a child module, e.g. scripts.start_demo . --tunnel')
    with running() as runtime:
        print('Verified local Qwen3-VL runtime ready; loopback only',flush=True)
        previous={k:os.environ.get(k) for k in ('LOCAL_VLM_URL','LOCAL_VLM_KEY')};argv=sys.argv
        try:
            os.environ.update({k:v for k,v in runtime.items() if k.startswith('LOCAL_')})
            sys.argv=command
            # Same-process execution lets Ctrl+C unwind backend/tunnel cleanup before model cleanup.
            runpy.run_module(command[0],run_name='__main__')
        except KeyboardInterrupt:pass
        finally:
            sys.argv=argv
            for k,v in previous.items():
                if v is None:os.environ.pop(k,None)
                else:os.environ[k]=v

if __name__=='__main__':main()
