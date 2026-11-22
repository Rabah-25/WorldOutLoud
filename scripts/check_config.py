"""Local first-run validation. Values and credentials are never printed or sent."""
import argparse, importlib.util, json
from pathlib import Path
from urllib.parse import urlsplit
from dotenv import dotenv_values

def demo_ice(private,production):
    from backend.rtc_config import ice_settings
    result={'WEBRTC_STUN_URL':private.get('WEBRTC_STUN_URL',production.get('WEBRTC_STUN_URL','stun:stun.cloudflare.com:3478')) or ''}
    for key in ('WEBRTC_TURN_URL','WEBRTC_TURN_USERNAME','WEBRTC_TURN_CREDENTIAL','WEBRTC_TURN_FREE_CONFIRMED'):
        result[key]=private.get(key,'') or ''
    ice_settings(result)
    return result

def check(root, demo=False):
    root=Path(root); config=dotenv_values(root/'.env'); private=dotenv_values(root/'.env.disposable') if demo else config
    results=[]
    def add(name,ok):results.append({'name':name,'status':'PASS' if ok else 'FAIL'})
    url=urlsplit(private.get('SUPABASE_URL') or '')
    add('SUPABASE_URL',url.scheme=='https' and bool(url.hostname) and url.username is None and not (url.query or url.fragment) and url.path in ('','/'))
    key=private.get('SUPABASE_PUBLISHABLE_KEY') or '';add('SUPABASE_PUBLISHABLE_KEY',key.startswith('sb_publishable_') and len(key)>25)
    if config.get('LOCAL_VLM_URL'):
        from backend.reasoning import local_config,CloudError
        try:add('LOCAL_VLM',local_config(config) is not None)
        except CloudError:add('LOCAL_VLM',False)
    if demo:
        from fastapi import HTTPException
        try:demo_ice(private,config);add('WEBRTC_CONFIGURATION',True)
        except HTTPException:add('WEBRTC_CONFIGURATION',False)
        ref=private.get('SUPABASE_TEST_PROJECT_REF');add('DISPOSABLE_TARGET',private.get('DISPOSABLE_AUTHORIZED')=='true' and bool(ref) and private.get('SUPABASE_URL')=='https://'+str(ref)+'.supabase.co' and bool(config.get('SUPABASE_URL')) and private.get('SUPABASE_URL')!=config.get('SUPABASE_URL'))
    for name in ('YOLO_MODEL','YOLO_LABELS','TESSDATA_DIR','EMBEDDING_MODEL_DIR','VOSK_MODEL_EN','VOSK_MODEL_FR','PIPER_MODEL_EN','PIPER_MODEL_FR','PIPER_EXECUTABLE'):
        if demo or config.get(name):add(name,bool(config.get(name)) and (root/str(config.get(name))).exists())
    if config.get('TESSDATA_DIR'):
        for lang in ('eng','fra'):add('OCR_'+lang,(root/config['TESSDATA_DIR']/(lang+'.traineddata')).is_file())
    for name in ('httpx','cv2','aiortc','numpy','fastapi'):add('module:'+name,importlib.util.find_spec(name) is not None)
    if importlib.util.find_spec('cv2'):
        import cv2
        for name in ('haarcascade_frontalface_default.xml','haarcascade_profileface.xml'):add('FACE_MODEL:'+name,not cv2.CascadeClassifier(cv2.data.haarcascades+name).empty())
    add('dashboard_build',(root/'dist/index.html').is_file())
    return results

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,default=Path.cwd());parser.add_argument('--demo',action='store_true');args=parser.parse_args()
    results=check(args.root,args.demo);print(json.dumps(results,indent=2));raise SystemExit(any(row['status']=='FAIL' for row in results))
if __name__=='__main__':main()
