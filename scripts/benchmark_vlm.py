"""Paired CPU thread experiment on identical authored images; no Supabase writes."""
import asyncio,json,os,time,statistics
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from .local_vlm import running
from .preflight import available_memory_gib
from .evaluate_vlm import process_metrics
from backend.reasoning import generate
from backend.privacy import protected_jpeg


async def measure():
    results=[]
    for repeat in range(2):
        for language,number in (('en','204'),('fr','305')):
            card=Image.new('RGB',(640,160),'white');ImageDraw.Draw(card).text((20,45),'EXIT ROOM '+number,font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',44),fill='black')
            jpeg=protected_jpeg(cv2.imencode('.jpg',np.array(card)[:,:,::-1])[1].tobytes())
            start=time.perf_counter();answer,provider,error=await generate(None,'Read the visible text.' if language=='en' else 'Lis le texte visible.',language,[{'text':'','objects':[]}],[jpeg])
            result={'repeat':repeat,'language':language,'answer':answer,'provider':provider,'error':error,'ms':round((time.perf_counter()-start)*1000,2)};results.append(result)
            if provider!='local-vlm' or number not in (answer or ''):raise RuntimeError('BENCHMARK_INFERENCE_FAILED')
    start=time.perf_counter();pending=asyncio.create_task(generate(None,'Describe this image.','en',[{'text':'','objects':[]}],[jpeg]))
    await asyncio.sleep(.5);pending.cancel();await asyncio.gather(pending,return_exceptions=True)
    answer,provider,error=await generate(None,'Lis le texte visible.','fr',[{'text':'','objects':[]}],[jpeg])
    if provider!='local-vlm' or '305' not in (answer or ''):raise RuntimeError('MODEL_DID_NOT_RECOVER_AFTER_ABORT')
    return results,round((time.perf_counter()-start)*1000,2)


def main():
    report={'status':'RUNNING','input':'identical authored204/305 signs, no OCR hints','physical':'NOT TESTED','runs':[]}
    old={k:os.environ.get(k) for k in ('LOCAL_VLM_URL','LOCAL_VLM_KEY')}
    try:
        for threads in (4,8):
            free=available_memory_gib()
            with running(threads=threads) as runtime:
                os.environ.update({k:v for k,v in runtime.items() if k.startswith('LOCAL_')})
                rows,recovery=asyncio.run(measure());metrics=process_metrics(runtime['pid'])
                record={'threads':threads,'free_memory_before_gib':round(free,2),'load_ms':runtime['load_ms'],'results':rows,'median_ms':statistics.median(row['ms'] for row in rows),'abort_and_next_answer_ms':recovery,'peak_model_mib':round(metrics['PeakWorkingSet64']/2**20,2)}
                report['runs'].append(record);print(json.dumps(record),flush=True)
        report['status']='PASS'
    finally:
        for k,v in old.items():
            if v is None:os.environ.pop(k,None)
            else:os.environ[k]=v
        Path('evidence/test-results/pretest-vlm-benchmark.json').write_text(json.dumps(report,indent=2),encoding='utf-8')

if __name__=='__main__':main()
