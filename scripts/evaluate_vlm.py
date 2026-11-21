"""Real image-conditioned local generation on public/authored fixtures, never production data."""
import asyncio,hashlib,json,os,subprocess,time
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from dotenv import dotenv_values
from backend.privacy import protected_jpeg
from backend.reasoning import generate
from backend.detection import OnnxDetector
from .local_vlm import running


def process_metrics(pid):
    command=f'Get-Process -Id {int(pid)} | Select-Object WorkingSet64,PeakWorkingSet64,CPU | ConvertTo-Json'
    return json.loads(subprocess.check_output(['powershell.exe','-NoProfile','-Command',command],text=True,creationflags=subprocess.CREATE_NO_WINDOW))


async def measure(report):
    from datetime import datetime,timezone
    import httpx
    async with httpx.AsyncClient(timeout=10,trust_env=False) as client:
        denied=await client.post(os.environ['LOCAL_VLM_URL']+'/v1/chat/completions',json={'model':'local-vision','messages':[{'role':'user','content':'Public authentication probe'}]})
        assert denied.status_code==401
        report['unauthenticated_model_api_denied']=True
    values=dotenv_values('.env')
    detector=OnnxDetector(values['YOLO_MODEL'],values['YOLO_LABELS'])
    os.environ['YOLO_LABELS']=values['YOLO_LABELS']
    fruit=cv2.imread('models/evaluation/fruits.jpg')
    if fruit is None:raise RuntimeError('PUBLIC_FRUIT_FIXTURE_MISSING')
    objects=detector.detect(fruit)
    cases=[]
    for language,number in [('en','204'),('fr','305')]:
        card=Image.new('RGB',(640,160),'white')
        ImageDraw.Draw(card).text((20,45),'EXIT ROOM '+number,font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',44),fill='black')
        image=np.array(card)[:,:,::-1].copy()
        cases.append((language,'Read the visible text.' if language=='en' else 'Lis le texte visible.',image,[],number))
    for language in ('en','fr'):
        cases.append((language,'Describe only the detected orange.' if language=='en' else 'Decris uniquement cette orange detectee.',fruit,objects,'orange'))
    for language,question,image,detected,expected in cases:
        encoded=cv2.imencode('.jpg',image)[1].tobytes();jpeg=await asyncio.to_thread(protected_jpeg,encoded)
        rows=[{'timestamp':datetime.now(timezone.utc).isoformat(),'text':'','objects':detected,'info':'Public/authored benchmark fixture; not physical camera evidence'}]
        start=time.perf_counter();answer,provider,error=await generate(None,question,language,rows,[jpeg])
        record={'language':language,'question':question,'input_sha256':hashlib.sha256(jpeg).hexdigest(),'answer':answer,'provider':provider,'provider_error':error,'latency_ms':round((time.perf_counter()-start)*1000,2),'expected_keyword':expected,'keyword_present':expected in (answer or '').lower(),'ocr_context':''}
        report['results'].append(record)
        if provider!='local-vlm' or not record['keyword_present']:raise RuntimeError('ACTUAL_GENERATIVE_FIXTURE_FAILED')
    missing=await generate(None,'Is there a chair?','en',rows,[jpeg])
    report['absent_object_probe']={'answer':missing[0],'provider':missing[1],'error':missing[2],'note':'A filtered fallback is not successful model refusal; inspect actual wording'}


def main():
    report={'status':'RUNNING','runtime':'llama.cpp b12608 CPU','model':'Qwen3-VL-2B-Instruct','input':'two authored sign images with different numbers and no OCR hints; public OpenCV fruit photograph','results':[],'physical_camera':'NOT-RUN','independent_language_quality_review':'NOT-RUN'}
    start=time.perf_counter();before={k:os.environ.get(k) for k in ('LOCAL_VLM_URL','LOCAL_VLM_KEY','ALLOW_CLOUD_IMAGES','FREE_TIER_CONFIRMED')}
    try:
        with running() as runtime:
            os.environ.update({k:v for k,v in runtime.items() if k.startswith('LOCAL_')});os.environ.update(ALLOW_CLOUD_IMAGES='false',FREE_TIER_CONFIRMED='false')
            report['load_ms']=runtime['load_ms'];report['asset_verification_ms']=runtime['asset_verification_ms'];report['loaded_process']=process_metrics(runtime['pid'])
            started=time.perf_counter();asyncio.run(measure(report));duration=time.perf_counter()-started;report['after_inference_process']=process_metrics(runtime['pid'])
            report['inference_cpu_percent_single_core_basis']=round(100*(report['after_inference_process']['CPU']-report['loaded_process']['CPU'])/duration,2)
            report['peak_model_working_set_mib']=round(report['after_inference_process']['PeakWorkingSet64']/2**20,2)
            report['first_whole_answer_ms']=report['results'][0]['latency_ms'];report['first_token_latency']='NOT-RUN: non-streaming provider'
        report.update(status='PASS',owned_model_shutdown=True,elapsed_seconds=round(time.perf_counter()-start,2))
    except RuntimeError as error:
        report.update(status='BLOCKED' if str(error).startswith('LOCAL_VLM_ASSETS_MISSING') else 'FAIL',error=str(error).split(':')[0])
    finally:
        for key,value in before.items():
            if value is None:os.environ.pop(key,None)
            else:os.environ[key]=value
    Path('evidence/test-results/integrated-generative-vlm.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
    return 0 if report['status']=='PASS' else 2

if __name__=='__main__':raise SystemExit(main())
