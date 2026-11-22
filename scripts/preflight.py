"""Read-only software acceptance: no headset commands, uploads, deletion or schema changes."""
import argparse,asyncio,base64,ctypes,hashlib,json,os,socket,subprocess,time
from pathlib import Path
from datetime import datetime,timezone
import httpx
from dotenv import dotenv_values


def available_memory_gib():
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(name,ctypes.c_ulonglong) for name in ('total','available','page_total','page_available','virtual_total','virtual_available','extended')]
    memory=Memory();memory.length=ctypes.sizeof(memory)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):raise RuntimeError('MEMORY_QUERY_FAILED')
    return memory.available/2**30


def validate_target(private,production):
    ref=private.get('SUPABASE_TEST_PROJECT_REF')
    if private.get('DISPOSABLE_AUTHORIZED')!='true' or not ref or private.get('SUPABASE_URL')!='https://'+ref+'.supabase.co' or not production.get('SUPABASE_URL') or private['SUPABASE_URL']==production['SUPABASE_URL']:
        raise RuntimeError('DISPOSABLE_PROJECT_MISMATCH')


def network_check(root):
    with socket.socket() as sock:
        try:sock.bind(('127.0.0.1',8002))
        except OSError:raise RuntimeError('PORT_8002_IN_USE; stop the existing owner-controlled launcher, never kill unrelated services') from None
    raw=subprocess.check_output(['powershell.exe','-NoProfile','-File',str(root/'scripts/check-demo-network.ps1'),'-Json'],text=True,timeout=30)
    network=json.loads(raw)
    count=sum(bool(item.get('usable_ipv4')) for item in network['interfaces'])
    return {'ok':count>0,'usable_interfaces':count,'hotspot':network['hotspot_status'],'quest_association':'NOT TESTED','network_changes':0}


def capacity(private,production,account='B',client=None):
    validate_target(private,production)
    from backend.cleanup import validate_secret_key
    key=private.get('SUPABASE_SECRET_KEY','');validate_secret_key(key)
    owned=client is None;client=client or httpx.Client(timeout=15,trust_env=False)
    token=None
    try:
        response=client.post(private['SUPABASE_URL']+'/auth/v1/token',params={'grant_type':'password'},headers={'apikey':private['SUPABASE_PUBLISHABLE_KEY']},json={'email':private['SUPABASE_TEST_EMAIL_'+account],'password':private['SUPABASE_TEST_PASSWORD_'+account]})
        response.raise_for_status();session=response.json();owner=session['user']['id'];token=session['access_token']
        counts={}
        for table,limit in (('observations',200),('questions',500)):
            response=client.get(private['SUPABASE_URL']+'/rest/v1/'+table,params={'select':'id','user_id':'eq.'+owner,'limit':1},headers={'apikey':key,'Prefer':'count=exact'})
            response.raise_for_status();count=int(response.headers['content-range'].split('/')[-1]);counts[table]={'used':count,'remaining':limit-count}
        minimum={'observations':60,'questions':20}  # Five-minute demo at the selector's maximum1save/5seconds.
        return {'ok':all(counts[name]['remaining']>=limit for name,limit in minimum.items()),'account':account,'capacity':counts,'minimum_free':minimum,'writes':0}
    finally:
        if token:
            # Local scope revokes only this probe's session, preserving other user sessions.
            try:client.post(private['SUPABASE_URL']+'/auth/v1/logout',params={'scope':'local'},headers={'apikey':private['SUPABASE_PUBLISHABLE_KEY'],'Authorization':'Bearer '+token}).raise_for_status()
            except httpx.HTTPError:pass
        if owned:client.close()


def apk_check(root):
    from .build_quest_release import validate_package,source_inputs
    report=json.loads((root/'evidence/test-results/release-quest-apk.json').read_text())
    apk=root/report['apk']
    with apk.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    if digest!=report['sha256'] or source_inputs(root)!=report['source_inputs_sha256_lf']:raise RuntimeError('APK_OR_AUTHORED_SOURCE_CHANGED')
    android=Path('C:/Program Files/Unity/Hub/Editor/6000.3.0f1/Editor/Data/PlaybackEngines/AndroidPlayer')
    env={**os.environ,'JAVA_HOME':str(android/'OpenJDK')};tools=android/'SDK/build-tools/36.0.0'
    badging=subprocess.check_output([str(tools/'aapt.exe'),'dump','badging',str(apk)],env=env,text=True,timeout=30);validate_package(badging)
    def signer(path):
        result=subprocess.check_output([str(tools/'apksigner.bat'),'verify','--print-certs',str(path)],env=env,text=True,timeout=30)
        return next(line.split(': ',1)[1] for line in result.splitlines() if 'certificate SHA-256 digest:' in line)
    if signer(apk)!=signer(root/'quest/WorldOutLoud/Builds/WorldOutLoud.apk'):raise RuntimeError('APK_UPDATE_SIGNER_MISMATCH')
    return {'ok':True,'apk':report['apk'],'sha256':digest,'package':report['package'],'installed':False}


async def probe_model():
    import cv2,numpy as np
    from PIL import Image,ImageDraw,ImageFont
    from backend.privacy import protected_jpeg
    from backend.reasoning import generate
    card=Image.new('RGB',(640,160),'white');ImageDraw.Draw(card).text((20,45),'EXIT ROOM 204',font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',44),fill='black')
    jpeg=protected_jpeg(cv2.imencode('.jpg',np.array(card)[:,:,::-1])[1].tobytes())
    started=time.perf_counter();answer,provider,error=await generate(None,'Read the visible writing.','en',[{'text':'','objects':[]}],[jpeg])
    return {'ok':provider=='local-vlm' and '204' in (answer or ''),'provider':provider,'error':error,'response_ms':round((time.perf_counter()-started)*1000,2),'input':'authored image with empty OCR context'}


def engines(config):
    import cv2,numpy as np
    from PIL import Image,ImageDraw,ImageFont
    from backend.vision import Vision
    from backend.embeddings import Embedder
    from backend.speech import synthesize,transcribe
    card=Image.new('RGB',(640,160),'white');ImageDraw.Draw(card).text((20,45),'EXIT ROOM 204',font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',44),fill='black')
    vision=Vision();result=vision.describe(np.array(card)[:,:,::-1].copy())
    if vision.model is None or result is None or '204' not in result[1]:raise RuntimeError('VISION_OCR_NOT_READY')
    vector=Embedder(config['EMBEDDING_MODEL_DIR']).encode('sortie salle')
    if len(vector)!=384:raise RuntimeError('EMBEDDING_NOT_READY')
    speech=[]
    for language,text in (('en','Read the sign.'),('fr','Lis le panneau.')):
        started=time.perf_counter();raw=np.frombuffer(base64.b64decode(synthesize(text,language)),dtype='<i2')
        samples=np.interp(np.arange(0,len(raw),24000/16000),np.arange(len(raw)),raw).astype('<i2')
        transcript=transcribe(samples.tobytes(),language)
        if not transcript or ('sign' if language=='en' else 'panneau') not in transcript:raise RuntimeError('LOCAL_SPEECH_NOT_READY')
        speech.append({'language':language,'transcript':transcript,'response_ms':round((time.perf_counter()-started)*1000,2)})
    return {'ok':True,'yolo_ocr_embeddings':'actual engines','speech':speech,'microphone':'NOT TESTED'}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--static',action='store_true',help='Defer model inference to the already-owned startup runtime');parser.add_argument('--account',choices=('A','B'),default='B');args=parser.parse_args()
    root=Path(__file__).resolve().parents[1];os.chdir(root);rows=[]
    def check(name,action):
        try:
            result=action();row={'name':name,'status':'PASS' if result.get('ok') else 'BLOCKED',**result}
        except Exception as error:
            from backend.supabase_repository import CloudError
            code='HTTP_'+str(error.response.status_code) if isinstance(error,httpx.HTTPStatusError) else str(error) if isinstance(error,RuntimeError) else type(error).__name__
            row={'name':name,'status':'BLOCKED','error':error.code if isinstance(error,CloudError) else code}
        rows.append(row);print(json.dumps(row,ensure_ascii=True),flush=True)
    from .check_config import check as config_check
    check('configuration',lambda:{'ok':all(row['status']=='PASS' for row in config_check(root,True)),'checks':config_check(root,True)})
    production=dotenv_values(root/'.env');private=dotenv_values(root/'.env.disposable')
    check('free_memory',lambda:{'ok':(free:=available_memory_gib())>=3,'available_gib':round(free,2),'minimum_gib':3,'note':'Measured model peak2.72GiB; actual engine/model probes must also pass; paging and full pipeline measured separately'})
    check('disposable_auth_capacity',lambda:capacity(private,production,args.account))
    check('quest_apk',lambda:apk_check(root))
    check('network_and_port',lambda:network_check(root))
    check('https_prerequisites',lambda:{'ok':(root/'tools/cloudflared/cloudflared.exe').is_file(),'endpoint':'created and TLS/auth checked by startup; no OS certificate changes'})
    from .fetch_vlm import HASHES,VERSION
    def assets():
        for name,digest in HASHES.items():
            with (root/'models/vlm'/name).open('rb') as stream:
                if hashlib.file_digest(stream,'sha256').hexdigest()!=digest:raise RuntimeError('VLM_ASSET_HASH_MISMATCH')
        return {'ok':(root/'tools/llama'/VERSION/'llama-server.exe').is_file()}
    check('local_model_assets',assets)
    keys=('YOLO_MODEL','YOLO_LABELS','TESSDATA_DIR','EMBEDDING_MODEL_DIR','VOSK_MODEL_EN','VOSK_MODEL_FR','PIPER_MODEL_EN','PIPER_MODEL_FR','PIPER_EXECUTABLE')
    before={k:os.environ.get(k) for k in keys}
    try:
        config={k:str((root/production[k]).resolve()) for k in keys if production.get(k)};os.environ.update(config)
        check('vision_memory_speech_engines',lambda:engines(config))
        if not args.static and all(row['status']=='PASS' for row in rows):
            from .local_vlm import running
            def model():
                with running() as runtime:
                    old={k:os.environ.get(k) for k in ('LOCAL_VLM_URL','LOCAL_VLM_KEY')}
                    try:
                        os.environ.update({k:v for k,v in runtime.items() if k.startswith('LOCAL_')});return asyncio.run(probe_model())
                    finally:
                        for k,v in old.items():
                            if v is None:os.environ.pop(k,None)
                            else:os.environ[k]=v
            check('actual_local_image_inference',model)
    finally:
        for k,v in before.items():
            if v is None:os.environ.pop(k,None)
            else:os.environ[k]=v
    rows.append({'name':'physical_quest_camera_depth_keyboard_audio_hotspot','status':'NOT TESTED'})
    blocked=any(row['status']=='BLOCKED' for row in rows)
    verdict='NOT READY — SOFTWARE BLOCKERS REMAIN' if blocked else 'STARTUP PREREQUISITES PASS; model inference deferred' if args.static else 'READY FOR PHYSICAL QUEST TESTING'
    report={'recorded_utc':datetime.now(timezone.utc).isoformat(),'verdict':verdict,'checks':rows,'data_writes':0,'device_operations':0}
    (root/'evidence/test-results'/('pretest-startup-prerequisites.json' if args.static else 'pretest-preflight.json')).write_text(json.dumps(report,indent=2),encoding='utf-8');print(verdict)
    return int(blocked)

if __name__=='__main__':raise SystemExit(main())
