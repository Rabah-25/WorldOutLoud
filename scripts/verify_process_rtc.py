"""Actual encoded RTP across processes. Auth/storage are labelled contract fixtures, not Supabase."""
import argparse,asyncio,hashlib,json,os,socket,subprocess,sys,time
from pathlib import Path


def server(port):
    os.environ.update(PYTHON_DOTENV_DISABLED='1',SUPABASE_URL='https://mock.supabase.co',SUPABASE_PUBLISHABLE_KEY='public-test-key',SUPABASE_EXPECTED_PROJECT_REF='',CLEANUP_ENABLED='false',YOLO_MODEL='',ENABLE_SEMANTIC_SEARCH='false',WEBRTC_STUN_URL='',WEBRTC_TURN_URL='',WEBRTC_TURN_USERNAME='',WEBRTC_TURN_CREDENTIAL='')
    sys.path.insert(0,str(Path('tests').resolve()))
    import httpx,uvicorn
    from conftest import CloudMock
    import backend.app as application
    cloud=CloudMock()
    application.cloud_http_client=lambda:httpx.AsyncClient(transport=httpx.MockTransport(cloud.handle))
    application.Vision.process=lambda *_:None  # Transport experiment excludes OCR/storage timing.
    uvicorn.run(application.app,host='127.0.0.1',port=port,access_log=False,log_level='error')


async def exercise(origin):
    import httpx,numpy as np
    from av import VideoFrame
    from aiortc import RTCPeerConnection,RTCConfiguration,RTCSessionDescription,VideoStreamTrack
    from .verify_disposable_tunnel import transport_evidence
    class Pattern(VideoStreamTrack):
        paused=False
        async def recv(self):
            while self.paused:await asyncio.sleep(.05)
            pts,base=await self.next_timestamp()
            image=np.zeros((120,160,3),np.uint8);x=(pts//3000)%120;image[:,x:x+30]=255
            frame=VideoFrame.from_ndarray(image,format='bgr24');frame.pts=pts;frame.time_base=base;return frame
    report={'scope':'separate client/backend processes on one Windows host; encoded synthetic pixels','auth_storage':'contract fixtures only, not live Supabase/RLS','physical_quest':'NOT-RUN','cross_network':'NOT-RUN','turn':False,'rounds':[]}
    async with httpx.AsyncClient(base_url=origin,headers={'Authorization':'Bearer user-a'},timeout=40,trust_env=False) as api:
        for _ in range(100):
            try:
                if (await api.get('/api/config')).status_code==200:break
            except httpx.RequestError:pass
            await asyncio.sleep(.1)
        else:raise RuntimeError('FIXTURE_BACKEND_NOT_READY')
        assert (await api.get('/api/status',headers={'Authorization':'Bearer invalid'})).status_code==401
        bad=await api.post('/api/rtc',json={'role':'publish','sdp':'invalid fixture SDP','type':'offer'})
        assert bad.status_code==422
        report['invalid_negotiation_rejected']=True
        async def negotiate(pc,role):
            await pc.setLocalDescription(await pc.createOffer())
            result=await api.post('/api/rtc',json={'role':role,'sdp':pc.localDescription.sdp,'type':'offer'})
            result.raise_for_status();data=result.json();await pc.setRemoteDescription(RTCSessionDescription(sdp=data['sdp'],type=data['type']));return data
        for number in range(2):
            producer=RTCPeerConnection(RTCConfiguration(iceServers=[]));viewer=RTCPeerConnection(RTCConfiguration(iceServers=[]));reading=[]
            source=Pattern();producer.addTrack(source);frames=[];ready=asyncio.Event();decoded_count=0
            @viewer.on('track')
            def receive(track):
                async def read():
                    nonlocal decoded_count
                    while True:
                        frame=await track.recv();decoded_count+=1;frames.append(hashlib.sha256(frame.to_ndarray(format='bgr24').tobytes()).hexdigest())
                        if len(set(frames))>=5:ready.set()
                        if len(frames)>30:frames.pop(0)
                reading.append(asyncio.create_task(read()))
            published=None
            try:
                published=await negotiate(producer,'publish')
                denied=await api.post('/api/rtc',headers={'Authorization':'Bearer user-b'},json={'role':'view','type':'offer','sdp':'unused'})
                assert denied.status_code==409
                viewer.addTransceiver('video',direction='recvonly');viewed=await negotiate(viewer,'view')
                await asyncio.wait_for(ready.wait(),20)
                before=(await api.get('/api/status')).json();assert before['metrics']['received']>0 and before['frame_age_ms']<2000
                from datetime import datetime,timezone
                language='en' if number==0 else 'fr'
                metadata={'sequence':1,'camera_timestamp':datetime.now(timezone.utc).isoformat(),'age_ms':20,'inference_ms':20,'eye':'left','objects':[{'label':'chair','confidence':.9,'box':[.2,.2,.6,.6],'distance_m':None,'distance_status':'invalid_or_unaligned'}]}
                assert (await api.post('/api/quest/observations',json=metadata)).status_code==200
                assert (await api.post('/api/alerts',json={'enabled':True,'language':language})).json()['event'] is None
                metadata['sequence']=2;metadata['camera_timestamp']=datetime.now(timezone.utc).isoformat()
                assert (await api.post('/api/quest/observations',json=metadata)).status_code==200
                event=(await api.post('/api/alerts',json={'enabled':True,'language':language})).json()['event']
                assert event['label']=='chair' and event['language']==language and 'distance' not in event
                assert (await api.post('/api/quest/observations',json=metadata)).status_code==409
                report.setdefault('simulated_native_alerts',[]).append({'language':language,'text':event['text'],'metadata':'synthetic fixture, not real YOLO detection'})
                if number==0 and os.getenv('LOCAL_VLM_URL'):
                    control_start=time.perf_counter();control_count=before['metrics']['received'];control_decoded=decoded_count;await asyncio.sleep(2)
                    control=(await api.get('/api/status')).json()
                    control_fps=(control['metrics']['received']-control_count)/(time.perf_counter()-control_start)
                    control_viewer_fps=(decoded_count-control_decoded)/(time.perf_counter()-control_start);model_decoded=decoded_count
                    started=time.perf_counter();result=await api.post('/api/ask',json={'question':'Describe only the visible pattern.','scope':'current','language':'en'})
                    result.raise_for_status();data=result.json();elapsed=time.perf_counter()-started
                    after_model=(await api.get('/api/status')).json()
                    report['model_media_overlap']={'provider':data['provider'],'provider_error':data['provider_error'],'answer':data['answer'],'request_ms':round(elapsed*1000,2),'control_received_fps':round(control_fps,2),'during_model_received_fps':round((after_model['metrics']['received']-control['metrics']['received'])/elapsed,2),'control_decoded_viewer_fps':round(control_viewer_fps,2),'during_model_decoded_viewer_fps':round((decoded_count-model_decoded)/elapsed,2),'freshness_ms':after_model['frame_age_ms'],'scope':'one160x120 synthetic pattern request; includes per-viewer face-redaction cost; not a controlled field benchmark'}
                    assert data['provider']=='local-vlm' and after_model['frame_age_ms']<2000
                source.paused=True;await asyncio.sleep(2.4)
                paused=(await api.get('/api/status')).json();assert paused['frame_age_ms']>=2000
                assert (await api.post('/api/alerts',json={'enabled':True})).json()['event'] is None
                source.paused=False
                for _ in range(60):
                    after=(await api.get('/api/status')).json()
                    if after['metrics']['received']>paused['metrics']['received'] and after['frame_age_ms']<1000:break
                    await asyncio.sleep(.1)
                else:raise RuntimeError('MEDIA_DID_NOT_RESUME')
                report['rounds'].append({'round':number+1,'changing_decoded_frames':len(set(frames)),'received':after['metrics']['received'],'pause_age_ms':paused['frame_age_ms'],'resumed_age_ms':after['frame_age_ms'],'viewer_transport':await transport_evidence(viewer)})
                stopped=await api.delete('/api/rtc/'+viewed['peer_id']);assert stopped.status_code in (200,404)
                await viewer.close()
            finally:
                if published:
                    response=await api.delete('/api/rtc/'+published['peer_id']);assert response.status_code in (200,404)
                await asyncio.gather(viewer.close(),producer.close(),return_exceptions=True)
                for job in reading:job.cancel()
                await asyncio.gather(*reading,return_exceptions=True)
            state=(await api.get('/api/status')).json();assert not state['stream'] and state['publisher_state']=='none'
            assert (await api.post('/api/alerts',json={'enabled':True})).json()['event'] is None
        report.update(status='PASS',pause_resume=True,viewer_shutdown=True,publisher_shutdown=True,republish=True,unauthorized_denied=True)
    return report


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--server',type=int);args=parser.parse_args()
    if args.server:return server(args.server)
    with socket.socket() as listener:listener.bind(('127.0.0.1',0));port=listener.getsockname()[1]
    start=time.monotonic();log=Path('tmp/integrated-process-rtc.log')
    with log.open('wb') as stream:
        child=subprocess.Popen([sys.executable,'-m','scripts.verify_process_rtc','--server',str(port)],stdout=stream,stderr=subprocess.STDOUT,env={**os.environ,'PYTHON_DOTENV_DISABLED':'1'})
        try:
            report=asyncio.run(exercise('http://127.0.0.1:'+str(port)))
            report.update(elapsed_seconds=round(time.monotonic()-start,2),separate_processes=child.pid!=os.getpid())
            Path('evidence/test-results/integrated-process-rtc.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
        finally:
            child.terminate()
            try:child.wait(10)
            except subprocess.TimeoutExpired:child.kill();child.wait(5)

if __name__=='__main__':main()
