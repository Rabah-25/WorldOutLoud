"""Foreground disposable demo; Ctrl+C stops only the child this launcher owns."""
import argparse, os, re, secrets, tempfile, subprocess, sys, time
from pathlib import Path
from urllib.parse import urlsplit
import httpx
from dotenv import dotenv_values


def main():
    parser=argparse.ArgumentParser();parser.add_argument('assets',type=Path);parser.add_argument('endpoint',nargs='?');parser.add_argument('--check',action='store_true');parser.add_argument('--tunnel',action='store_true');parser.add_argument('--verify-rtc',action='store_true');args=parser.parse_args()
    root=args.assets.resolve();endpoint=args.endpoint.rstrip('/') if args.endpoint else None
    if args.verify_rtc and not args.tunnel:raise SystemExit('Synthetic HTTPS test requires the owned disposable tunnel')
    if args.tunnel and endpoint:raise SystemExit('Choose either a managed test tunnel or an existing HTTPS origin')
    if endpoint:
        u=urlsplit(endpoint)
        if u.scheme!='https' or not u.hostname or u.username or u.password or u.query or u.fragment or u.path:
            raise SystemExit('Expected an HTTPS origin without credentials or a path')
    from .check_config import check
    missing=[row['name'] for row in check(root,True) if row['status']=='FAIL']
    if missing:raise SystemExit('Missing/invalid local prerequisites: '+', '.join(missing))
    private=dotenv_values(root/'.env.disposable'); production=dotenv_values(root/'.env')
    ref=private.get('SUPABASE_TEST_PROJECT_REF')
    if not production.get('SUPABASE_URL') or private.get('DISPOSABLE_AUTHORIZED')!='true' or not ref or private.get('SUPABASE_URL')!='https://'+ref+'.supabase.co' or private['SUPABASE_URL']==production['SUPABASE_URL'] or not private.get('SUPABASE_PUBLISHABLE_KEY'):
        raise SystemExit('Separate authorized disposable configuration required')
    env={**os.environ,**{k:'' for k in production},'PYTHON_DOTENV_DISABLED':'1'}
    for k in ('YOLO_MODEL','YOLO_LABELS','TESSDATA_DIR','EMBEDDING_MODEL_DIR','VOSK_MODEL_EN','VOSK_MODEL_FR','PIPER_MODEL_EN','PIPER_MODEL_FR','PIPER_EXECUTABLE'):
        if production.get(k):env[k]=str((root/production[k]).resolve())
    marker=secrets.token_hex(12)
    env.update(WOL_DEMO_INSTANCE=marker,WORLDOUTLOUD_ENVIRONMENT='disposable',SUPABASE_EXPECTED_PROJECT_REF=ref,SUPABASE_URL=private['SUPABASE_URL'],SUPABASE_PUBLISHABLE_KEY=private['SUPABASE_PUBLISHABLE_KEY'],CLEANUP_ENABLED='false',SUPABASE_SECRET_KEY='',SUPABASE_SERVICE_ROLE_KEY='',ALLOW_CLOUD_IMAGES='false',ALLOW_GEMINI_LIVE='false',GEMINI_API_KEY='',FREE_TIER_CONFIRMED='false',ENABLE_SEMANTIC_SEARCH='true',ALLOW_LOCAL_SPEECH='true',WORLDOUTLOUD_READ_ONLY='false')
    local='http://127.0.0.1:8002'
    child=subprocess.Popen([sys.executable,'-m','uvicorn','backend.app:app','--host','127.0.0.1','--port','8002','--no-access-log'],env=env)
    tunnel=log=None
    try:
        for _ in range(100):
            if child.poll() is not None:raise SystemExit('Demo exited; check diagnostics and port 8002 ownership')
            try:
                cfg=httpx.get(local+'/api/config',timeout=1).json()
                if cfg.get('demo_instance')==marker and cfg['supabase_configured']:break
            except (ValueError,httpx.RequestError):pass
            time.sleep(.5)
        else:raise SystemExit('Isolated backend did not become ready')
        print('Laptop dashboard:',local,flush=True)
        if args.tunnel:
            exe=root/'tools/cloudflared/cloudflared.exe'
            with tempfile.TemporaryDirectory() as folder:
                path=Path(folder)/'tunnel.txt'
                log=path.open('wb')
                try:
                    tunnel=subprocess.Popen([str(exe),'tunnel','--no-autoupdate','--protocol','http2','--url',local],stdout=log,stderr=log)
                    for _ in range(60):
                        found=re.search(rb'https://[a-z0-9-]+\.trycloudflare\.com',path.read_bytes())
                        if found: endpoint=found[0].decode();break
                        if tunnel.poll() is not None:break
                        time.sleep(.5)
                    if not endpoint:raise SystemExit('No temporary tunnel address issued')
                    reason="not ready"
                    for _ in range(45):
                        try:
                            with httpx.Client(timeout=3) as http:
                                res=http.get(endpoint+'/api/config');reason=f'public config HTTP {res.status_code}'
                                if res.status_code==200 and res.json().get('demo_instance')==marker:
                                    status=http.get(endpoint+'/api/status').status_code;reason=f'private gate HTTP {status}'
                                    if status==401:break
                        except httpx.RequestError as error:reason=type(error).__name__+": "+str(error.__cause__ or "network failure")[:140]
                        except ValueError:reason+=" (not JSON)"
                        time.sleep(1)
                    else:raise SystemExit('Temporary HTTPS endpoint not verified: '+reason)
                    print('Verified temporary Quest/dashboard HTTPS endpoint:',endpoint,flush=True)
                    if args.verify_rtc:subprocess.run([sys.executable,'-m','scripts.verify_disposable_tunnel',endpoint,str(root)],check=True,timeout=160)
                    elif not args.check:child.wait()
                finally:
                    if tunnel and tunnel.poll() is None:tunnel.terminate();tunnel.wait(timeout=10)
                    log.close()
                return
        if endpoint:
            cfg=httpx.get(endpoint+'/api/config',timeout=10).json()
            if cfg.get('demo_instance')!=marker:raise SystemExit('HTTPS origin does not forward to this instance')
            print('Quest HTTPS endpoint:',endpoint,flush=True)
        else:print('Quest HTTPS endpoint: unavailable until an authorized trusted HTTPS proxy forwards to this instance.',flush=True)
        if args.check:
            if httpx.get(local+'/api/observations').status_code!=401 or httpx.get(local+'/').status_code!=200:raise SystemExit('Private gate or dashboard unavailable')
            print('PASS: dashboard, disposable config, anonymous denial.',flush=True)
        else:child.wait()
    except KeyboardInterrupt:pass
    finally:
        if child.poll() is None:child.terminate()
        child.wait(timeout=10)

if __name__=='__main__':main()
