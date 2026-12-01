import asyncio
import base64
from contextlib import asynccontextmanager
from datetime import datetime, timezone
import json
import logging
import os
import re
from pathlib import Path
import shutil
import time
import hashlib
from collections import deque
from typing import Literal
from uuid import UUID, uuid4

import cv2
import httpx
import numpy as np
from aiortc import RTCPeerConnection, RTCSessionDescription, RTCConfiguration, RTCIceServer
from aiortc.contrib.media import MediaRelay
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, Request, WebSocket
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.repositories.supabase_repository import Config, AuthService, Principal, SupabaseRepository, CloudError, checked
from backend.services.memory.cleanup import cleanup_secret_key, cleanup_configured
from backend.services.quest.context import NativeBatch, NativeContext, CaptureTelemetry
from backend.services.vision.vision import Vision, orient_image
from backend.services.vision.privacy import protected_jpeg, PrivateVideoTrack, POLICY
from backend.services.assistant.answers import intent, evidence_answer, memory_window, requested_label, LABELS_FR, normalized, observations_before

load_dotenv()
model_template = Vision()
inference_lock = asyncio.Lock()
states = {}
embedder = None
embedding_error = None
if os.getenv('ENABLE_SEMANTIC_SEARCH')=='true':
    try:
        from backend.services.memory.embeddings import Embedder
        embedder=Embedder(os.environ['EMBEDDING_MODEL_DIR'])
    except Exception:
        embedding_error='LOCAL_EMBEDDING_MODEL_UNAVAILABLE'


async def retrieve(repo, query='', since=None, until=None, label='', limit=50):
    if query and embedder is not None:
        vector=await asyncio.to_thread(embedder.encode,query)
        try:
            results=await repo.semantic_search(vector,embedder.model_id,query,since,until,label,limit)
            if results:
                # Preserve lexical hits from older rows that have no embedding yet.
                lexical=await repo.search(query,since,until,label,limit)
                merged={}
                for row in lexical+results:merged.setdefault(row['id'],row)
                return list(merged.values())[:limit]
        except CloudError:
            state_for(repo.principal).metrics['embedding_error']='SEMANTIC_SEARCH_UNAVAILABLE'
            # Additive migration/model availability must never disable working FTS.

    return await repo.search(query,since,until,label,limit)



def cloud_http_client():
    return httpx.AsyncClient(timeout=20,limits=httpx.Limits(max_connections=16))


class UserState:
    def __init__(self):
        self.vision = Vision(model=model_template.model, load_model=False)
        self.vision.detector_error=model_template.detector_error
        self.native = NativeContext()
        from backend.services.assistant.alerts import Alerts
        self.alerts = Alerts()
        self.active_questions = 0
        self.voice_active = False
        self.voice_busy = False
        self.announcements = asyncio.Queue(maxsize=1)
        self.lock = asyncio.Lock()
        self.relay = MediaRelay()
        self.live = None
        self.publisher = None
        self.publisher_session = None
        self.peer_ids = {}
        self.peers, self.tasks = set(), set()
        self.session = None
        self.last_session = None
        self.followup = None
        self.latest_frame = None
        self.latest_received = 0
        self.latest_timestamp = None
        self.last_rtp_pts = None
        self.last_rtp_received = 0
        self.last_activity = time.monotonic()
        self.retry_at = 0
        self.received_times=deque(maxlen=120)
        self.latest_storage=None;self.storage_count=None;self.storage_checked=0
        self.private_track=None;self.private_relay=MediaRelay()
        self.voice_metrics={}
        self.capture_telemetry=None
        self.metrics = {'selection_checks':0,'processing_errors':0,'processed':0,'processing_skipped':0,'storage_errors':0,'received':0,'saved':0,'duplicates':0,'processing_ms':0,'memory_error':None}


def state_for(user):
    if user.user_id not in states:
        for uid, state in list(states.items()):
            if not state.peers and not state.voice_active and not state.lock.locked() and time.monotonic()-state.last_activity>300:
                del states[uid]
        if len(states)>=16:
            raise HTTPException(429,'Transient user capacity reached')
        states[user.user_id]=UserState()
    result=states[user.user_id]
    result.last_activity=time.monotonic()
    return result


@asynccontextmanager
async def lifespan(application):
    async with cloud_http_client() as client:
        application.state.http=client
        application.state.auth=None
        application.state.cleanup_error='SUPABASE_CLEANUP_NOT_CONFIGURED'
        try:
            application.state.auth=AuthService(Config.environment(),client)
        except CloudError:
            pass  # API exposes configuration failure; never starts a local database.
        async def retention():
            from backend.services.memory.cleanup import cleanup_batch
            while True:
                try:
                    key=cleanup_secret_key()
                    result=await cleanup_batch(Config.environment(),client,key)
                    application.state.cleanup_error=None if not result['pending_retry'] else 'CLEANUP_PENDING_RETRY'
                except CloudError as error:
                    application.state.cleanup_error=error.code
                await asyncio.sleep(60)
        job=asyncio.create_task(retention())
        try:
            yield
        finally:
            job.cancel()
            for state in list(states.values()):
                for task in list(state.tasks):task.cancel()
                await asyncio.gather(*(pc.close() for pc in list(state.peers)))
            states.clear()
            await asyncio.gather(job,return_exceptions=True)


app=FastAPI(title='WorldOutLoud',lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)


from backend.core.http_policy import PrivateApiPolicy
app.add_middleware(PrivateApiPolicy)


@app.exception_handler(CloudError)
async def cloud_failure(request,error):
    return JSONResponse(status_code=error.status,content={'detail':error.code,'save_confirmed':False},
                        headers={'Cache-Control':'no-store'})


def auth_service():
    service=getattr(app.state,'auth',None)
    if service is None:raise CloudError('SUPABASE_NOT_CONFIGURED')
    return service


async def authenticate(authorization: str=Header(default='')):
    if not authorization.startswith('Bearer '):raise HTTPException(401,'Supabase sign-in required')
    return await auth_service().verify(authorization[7:])


def repository(user: Principal=Depends(authenticate)):
    service=auth_service()
    return SupabaseRepository(service.config,app.state.http,user)


@app.get('/api/config')
def configuration():
    environment=os.getenv('WORLDOUTLOUD_ENVIRONMENT','unverified')
    if environment not in ('disposable','production','development'):environment='unverified'
    return {'supabase_configured':getattr(app.state,'auth',None) is not None,
            'deployment_environment':environment,
            'backend_instance':os.getenv('WOL_BACKEND_INSTANCE') or None,
            'supabase_host':__import__('urllib.parse',fromlist=['urlsplit']).urlsplit(app.state.auth.config.url).hostname if getattr(app.state,'auth',None) else None,
            'supabase_project_ref':__import__('urllib.parse',fromlist=['urlsplit']).urlsplit(app.state.auth.config.url).hostname.split('.')[0] if getattr(app.state,'auth',None) else None, **({'demo_instance':os.environ['WOL_DEMO_INSTANCE']} if environment=='disposable' and os.getenv('WOL_DEMO_INSTANCE') else {}),
            'read_only':os.getenv('WORLDOUTLOUD_READ_ONLY')=='true',
            'persistent_platform':'Supabase','search_mode':'semantic_with_keyword_fallback' if embedder is not None else 'postgres_full_text','semantic_search':embedder is not None,'embedding_error':embedding_error,
            'cleanup_configured':cleanup_configured(),'gemini_vision':__import__('backend.services.assistant.gemini_policy',fromlist=['eligibility']).eligibility('vision'),'gemini_live':__import__('backend.services.assistant.gemini_policy',fromlist=['eligibility']).eligibility('live')}


class Login(BaseModel):
    email: str=Field(min_length=3,max_length=254)
    password: str=Field(min_length=1,max_length=256)


class Refresh(BaseModel):
    refresh_token: str=Field(min_length=1,max_length=4096)


@app.post('/api/auth/login')
async def login(body: Login):
    result=await auth_service().token('password',body.model_dump())
    return JSONResponse(result,headers={'Cache-Control':'no-store'})


@app.post('/api/auth/refresh')
async def refresh(body: Refresh):
    result=await auth_service().token('refresh_token',body.model_dump())
    return JSONResponse(result,headers={'Cache-Control':'no-store'})


@app.post('/api/auth/logout')
async def logout(repo=Depends(repository)):
    started=time.monotonic()
    logging.getLogger('uvicorn.error').info('WOL signout: closing user peers')
    state=states.get(repo.principal.user_id)
    if state:
        fingerprint=hashlib.sha256(repo.principal.token.encode()).hexdigest()
        await asyncio.gather(*(pc.close() for pc in list(state.peers) if getattr(pc,'wol_token_hash',None)==fingerprint))
    auth_service().cache.pop(hashlib.sha256(repo.principal.token.encode()).hexdigest(),None)
    logging.getLogger('uvicorn.error').info('WOL signout: provider request after %.2fs',time.monotonic()-started)
    await checked(app.state.http,'POST',repo.config.url+'/auth/v1/logout',
                  headers=repo.headers,params={'scope':'local'})
    logging.getLogger('uvicorn.error').info('WOL signout: complete after %.2fs',time.monotonic()-started)
    return {'signed_out':True}


@app.get('/api/status')
async def status(repo=Depends(repository)):
    state=state_for(repo.principal)
    if time.monotonic()-state.storage_checked>10:
        rows=await repo.search(limit=1)
        state.latest_storage=rows[0] if rows else None
        state.storage_count=await repo.storage_summary()
        state.storage_checked=time.monotonic()
    recent=[stamp for stamp in state.received_times if time.monotonic()-stamp<3]
    transport_fps=(len(recent)-1)/(recent[-1]-recent[0]) if len(recent)>1 else 0
    capture={**state.capture_telemetry,'age_ms':round((time.monotonic()-state.capture_telemetry['received_monotonic'])*1000,1)} if state.capture_telemetry else None
    if capture is not None:
        capture.pop('received_monotonic',None);capture['fresh']=capture['age_ms']<5000
    pipeline={'capture':capture,'transport':{'received':state.metrics['received'],'fps':round(transport_fps,1),'dropped_frames':None,'drop_metric':'packet loss is reported separately in rtc stats','latest_timestamp':state.latest_timestamp,'age_ms':round((time.monotonic()-state.last_rtp_received)*1000,1) if state.last_rtp_received else None},'processing':{'processed':state.metrics['processed'],'skipped':state.metrics['processing_skipped'],'selector_checks':state.metrics['selection_checks'],'errors':state.metrics['processing_errors'],'last_selected_total_ms':state.metrics.get('selected_processing_ms'),'timings':state.vision.timings,'latency_ms':state.metrics.get('processing_ms')},'storage':{'saved_this_process':state.metrics['saved'],'total_ready':state.storage_count,'latest':{'timestamp':state.latest_storage['timestamp'],'id':state.latest_storage['id']} if state.latest_storage else None,'errors':state.metrics['storage_errors']},'voice':state.voice_metrics,'viewer_privacy':state.private_track.metrics if state.private_track is not None else None}
    pipeline['voice']={**state.voice_metrics,'active':state.voice_active}
    from backend.services.streaming.rtc_stats import transport_evidence
    rtc=[]
    for peer in list(state.peers):
        try:rtc.append({'publisher':peer is state.publisher,**await transport_evidence(peer)})
        except Exception:rtc.append({'publisher':peer is state.publisher,'error':'RTC_STATS_UNAVAILABLE'})
    return {'backend_instance':os.getenv('WOL_BACKEND_INSTANCE'),'pipeline':pipeline,'rtc':rtc,'stream':state.live is not None and bool(state.last_rtp_received) and time.monotonic()-state.last_rtp_received<3,'publisher_state':state.publisher.connectionState if state.publisher is not None else 'none','metrics':state.metrics,'session_id':state.publisher_session,'frame_age_ms':round((time.monotonic()-state.last_rtp_received)*1000,1) if state.last_rtp_received else None,'ocr':__import__('backend.services.vision.ocr',fromlist=['available']).available(),
            'detector':state.vision.model is not None,'detector_error':state.vision.detector_error,'gemini':__import__('backend.services.assistant.gemini_policy',fromlist=['eligibility']).eligibility('vision')['available'],
            'gemini_vision':__import__('backend.services.assistant.gemini_policy',fromlist=['eligibility']).eligibility('vision'),'gemini_live':__import__('backend.services.assistant.gemini_policy',fromlist=['eligibility']).eligibility('live'),'storage':'Supabase PostgreSQL + private Storage','search_mode':'semantic_with_keyword_fallback' if embedder is not None else 'postgres_full_text',
            'cleanup_error':app.state.cleanup_error,'quest_observation':state.native.current()}


@app.post('/api/quest/telemetry')
async def quest_telemetry(batch:CaptureTelemetry,repo=Depends(repository)):
    state=state_for(repo.principal);state.capture_telemetry={**batch.model_dump(mode='json'),'reported_at':datetime.now(timezone.utc).isoformat(),'received_monotonic':time.monotonic()}
    return {'accepted':True}


@app.post('/api/quest/observations')
async def native_observations(batch: NativeBatch,user=Depends(authenticate)):
    if not state_for(user).native.update(batch):raise HTTPException(409,'STALE_NATIVE_SEQUENCE')
    return {'accepted':batch.sequence,'persistent':False}  # Persist only with selected useful frames.


@app.get('/api/quest/observations')
async def current_native(user=Depends(authenticate)):
    return {'observation':state_for(user).native.current()}


async def scoped_search(repo, session_id, since, until, query, label='', limit=50):
    term=' '.join(filter(None,(query,label)))
    exact=await repo.session_evidence(session_id,since,until,term,limit=limit)
    if not query or embedder is None or len(exact)>=limit:return exact
    # Bound vector comparison to the latest 50 eligible observations of this session.
    candidates=await repo.session_evidence(session_id,since,until,label,limit=50,vectors=True)
    vector=await asyncio.to_thread(embedder.encode,query)
    ranked=[];seen={row['id'] for row in exact}
    for item in candidates:
        row=dict(item);stored=row.pop('embedding',None);model=row.pop('embedding_model',None)
        if not stored or row['id'] in seen or model!=embedder.model_id:continue
        nums=json.loads(stored) if isinstance(stored,str) else stored
        if len(nums)!=len(vector):continue
        score=float(np.dot(nums,vector))
        if score>=0.4:ranked.append((score,row))
    return (exact+[row for _,row in sorted(ranked,key=lambda pair:pair[0],reverse=True)])[:limit]


@app.get('/api/observations')
async def observations(q: str='',since: datetime|None=None,until: datetime|None=None,label: str='',session_id: UUID|None=None,repo=Depends(repository)):
    if len(q)>500 or len(label)>80:raise HTTPException(422,'Search limit exceeded')
    if any(value and value.tzinfo is None for value in (since,until)) or (since and until and since>until):raise HTTPException(422,'Use ordered timezone-aware timestamps')
    if session_id:
        return await scoped_search(repo,session_id,since.isoformat() if since else None,until.isoformat() if until else None,q,label)
    return await retrieve(repo,q,since.isoformat() if since else None,until.isoformat() if until else None,label)


@app.get('/api/sessions')
async def sessions(repo=Depends(repository)):
    return await repo.sessions()


@app.get('/api/questions')
async def questions(repo=Depends(repository)):
    return await repo.history()


@app.get('/api/observations/{key}/image')
async def image(key: UUID,repo=Depends(repository)):
    raw=await repo.image(key)
    try:jpeg=await asyncio.to_thread(protected_jpeg,raw)
    except (ValueError,cv2.error):raise CloudError('PRIVACY_PROCESSING_FAILED') from None
    return Response(jpeg,media_type='image/jpeg',headers={'Cache-Control':'no-store'})


@app.delete('/api/observations/{key}',status_code=202)
async def delete(key: UUID,repo=Depends(repository)):
    await repo.delete(key)
    return {'id':str(key),'status':'deleting','storage_cleanup':'queued_in_Supabase'}


async def process(picture,repo,state,session_id,strict=False,capture_info=None):
    height,width=picture.shape[:2]
    if max(height,width)>640:
        picture=cv2.resize(picture,(round(width*640/max(height,width)),round(height*640/max(height,width))))
    received_at=datetime.now(timezone.utc).isoformat()
    if not capture_info:
        state.latest_frame=picture;state.latest_received=time.monotonic();state.latest_timestamp=received_at
    if time.monotonic()<state.retry_at:
        if strict:raise CloudError('MEMORY_RETRY_LATER')
        return
    if state.lock.locked() or inference_lock.locked():
        state.metrics['processing_skipped']+=1;return
    async with state.lock:
        start=time.monotonic()
        state.metrics['selection_checks']+=1
        try:
            async with inference_lock:
                result=await asyncio.to_thread(state.vision.process,picture)
            if result:
                state.metrics['processed']+=1
                jpeg,text,objects,sharpness=result
                native=state.native.current()
                save_start=time.perf_counter()
                saved=await repo.save(jpeg,text,objects,sharpness,session_id,{
                    'width':picture.shape[1],'height':picture.shape[0],'box_space':'image_pixels',
                    'privacy_policy':POLICY,'selector':'lighting_normalized_recent_patches','selection_interval_seconds':state.vision.selection_interval,'timings':state.vision.timings,'native_context':native,
                    'native_association':'concurrent_not_frame_aligned' if native else None,'time_source':'server_receive_utc','processed_at_utc':datetime.now(timezone.utc).isoformat(),'capture':capture_info or {}},captured_at=received_at)
                state.storage_checked=0
                state.metrics['save_ms']=round((time.perf_counter()-save_start)*1000,2)
                if saved['saved']:
                    state.metrics['saved']+=1
                    state.metrics['upload_ms']=saved.get('upload_ms')
                    if embedder is not None:
                        try:
                            description=text+' '+', '.join(o['label'] for o in objects)
                            if description.strip():
                                embedding_start=time.perf_counter()
                                vector=await asyncio.to_thread(embedder.encode,description)
                                state.metrics['embedding_ms']=round((time.perf_counter()-embedding_start)*1000,2)
                                vector_start=time.perf_counter()
                                await repo.embed_observation(saved['id'],vector,embedder.model_id)
                                state.metrics['vector_save_ms']=round((time.perf_counter()-vector_start)*1000,2)
                            state.metrics['embedding_error']=None
                        except Exception:
                            state.metrics['embedding_error']='EMBEDDING_SAVE_FAILED'
                            # The confirmed image remains saved; vectors can be backfilled.

                else:
                    state.metrics['duplicates']+=1
                    if saved['status']!='ready':raise CloudError('UPLOAD_PENDING_CLEANUP')
            state.metrics['memory_error']=None
        except CloudError as error:
            state.metrics['storage_errors']+=1
            state.metrics['memory_error']=error.code
            state.vision.previous=None
            state.retry_at=time.monotonic()+30
            if strict:raise
        except Exception:
            state.metrics['processing_errors']+=1
            state.metrics['memory_error']='FRAME_PROCESSING_FAILED'
            if strict:raise HTTPException(503,'FRAME_PROCESSING_FAILED')
        finally:
            state.metrics['processing_ms']=round((time.monotonic()-start)*1000,1)
            if 'result' in locals() and result:state.metrics['selected_processing_ms']=state.metrics['processing_ms']


@app.post('/api/frame')
async def frame(request: Request,repo=Depends(repository)):
    data=bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data)>2_000_000:raise HTTPException(413,'Frame limit 2 MB')
    picture=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_COLOR)
    if picture is None or picture.shape[0]*picture.shape[1]>16_000_000:raise HTTPException(422,'Invalid image')
    state=state_for(repo.principal)
    if state.session is None:state.session=await repo.start_session()
    await process(picture,repo,state,state.session,strict=True)
    return state.metrics


class Offer(BaseModel):
    sdp: str=Field(max_length=100000)
    type: Literal['offer']
    role: Literal['publish','view']
    platform: Literal['quest','android','web']='web'
    rotation: Literal[0,90,180,270]=0
    mirrored: bool=False
    device_name: str=Field(default='Default camera',min_length=1,max_length=80)


from backend.services.streaming.rtc_config import ice_settings


@app.get('/api/rtc/config')
async def rtc_config(user=Depends(authenticate)):
    return ice_settings()


@app.post('/api/rtc')
async def rtc(offer: Offer,repo=Depends(repository)):
    logging.getLogger('uvicorn.error').info('WOL RTC: authenticated %s offer from %s',offer.role,offer.platform)
    state=state_for(repo.principal)
    if len(state.peers)>=6:raise HTTPException(429,'Peer limit')
    if offer.role=='publish' and state.publisher is not None:raise HTTPException(409,'Publisher already active')
    if offer.role=='view' and state.live is None:raise HTTPException(409,'No live camera for this user')
    pc=RTCPeerConnection(RTCConfiguration(iceServers=[RTCIceServer(**entry) for entry in ice_settings()['iceServers']]))
    pc.wol_token_hash=hashlib.sha256(repo.principal.token.encode()).hexdigest()
    state.peers.add(pc)
    if offer.role=='publish':state.publisher=pc
    session_id=None
    peer_id=str(uuid4());state.peer_ids[peer_id]=pc
    closing=False
    pc.cleanup_done=asyncio.Event()
    owned_tasks=set()
    def spawn(coro):
        task=asyncio.create_task(coro);owned_tasks.add(task);state.tasks.add(task)
        task.add_done_callback(owned_tasks.discard);task.add_done_callback(state.tasks.discard)
        return task

    @pc.on('connectionstatechange')
    async def changed():
        nonlocal closing
        if not closing and pc.connectionState in ('failed','closed','disconnected'):
            closing=True
            current=asyncio.current_task()
            jobs=[job for job in owned_tasks if job is not current]
            for job in jobs:job.cancel()
            await asyncio.gather(*jobs,return_exceptions=True)
            state.peer_ids.pop(peer_id,None)
            if state.publisher is pc:
                state.publisher=None
                state.publisher_session=None
                state.live=None
                if state.private_track is not None:state.private_track.stop();state.private_track=None
                state.latest_frame=None
                state.latest_timestamp=None
                state.native=NativeContext()
                state.alerts.reset()
                viewers=[other for other in state.peers if other is not pc]
                await asyncio.gather(*(other.close() for other in viewers))
                if session_id:
                    try:await repo.end_session(session_id)
                    except CloudError:state.metrics['memory_error']='SESSION_END_NOT_CONFIRMED'
            await pc.close()
            state.peers.discard(pc)
            pc.cleanup_done.set()

    @pc.on('track')
    def received(track):
        if offer.role!='publish' or track.kind!='video':track.stop();return
        logging.getLogger('uvicorn.error').info('WOL RTC: %s video track registered',offer.platform)
        state.live=track
        async def consume():
            subscription=state.relay.subscribe(track,buffered=False)
            pending=None
            first=True
            try:
                while True:
                    video_frame=await subscription.recv()
                    if first:
                        logging.getLogger('uvicorn.error').info('WOL RTP: first %s frame %dx%d',offer.platform,video_frame.width,video_frame.height)
                        first=False
                    state.metrics['received']+=1
                    state.last_activity=time.monotonic()
                    state.last_rtp_pts=video_frame.pts
                    state.last_rtp_received=time.monotonic()
                    state.received_times.append(state.last_rtp_received)
                    picture=orient_image(video_frame.to_ndarray(format='bgr24'),offer.rotation,offer.mirrored)
                    h,w=picture.shape[:2]
                    if max(h,w)>640:picture=cv2.resize(picture,(round(w*640/max(h,w)),round(h*640/max(h,w))))
                    state.latest_frame=picture;state.latest_received=state.last_rtp_received;state.latest_timestamp=datetime.now(timezone.utc).isoformat()
                    if pending is None or pending.done():
                        pending=spawn(process(picture,repo,state,session_id,capture_info={'rtp_pts':video_frame.pts,'time_base':str(video_frame.time_base),'platform':offer.platform,'rotation':offer.rotation,'mirrored':offer.mirrored}))
                    else:state.metrics['dropped_processing']=state.metrics.get('dropped_processing',0)+1
            except Exception:
                state.metrics['stream_error']='VIDEO_TRACK_ENDED'
            finally:
                if state.live is track:state.live=None
                subscription.stop()
        spawn(consume())

    async def watch_auth():
        try:
            deadline=time.monotonic()+20
            while pc.connectionState not in ('connected','closed') and time.monotonic()<deadline:await asyncio.sleep(.2)
            if pc.connectionState!='connected':
                await asyncio.shield(pc.close());return
            while pc.connectionState!='closed':
                await asyncio.sleep(30)
                await auth_service().verify(repo.principal.token,force=True)
        except CloudError:
            await asyncio.shield(pc.close())
    try:
        if offer.role=='publish':
            session_id=await repo.start_session(offer.platform,offer.device_name)
            state.publisher_session=session_id
            state.last_session=session_id
            state.vision.previous=None
            state.native=NativeContext()
            state.alerts.reset()
        await pc.setRemoteDescription(RTCSessionDescription(sdp=offer.sdp,type=offer.type))
        if not any(t.kind=='video' for t in pc.getTransceivers()):
            raise ValueError('Video transceiver required')
        if offer.role=='view':
            if state.private_track is None:state.private_track=PrivateVideoTrack(state.relay.subscribe(state.live,buffered=False))
            pc.addTrack(state.private_relay.subscribe(state.private_track,buffered=False))
        await asyncio.wait_for(pc.setLocalDescription(await pc.createAnswer()),15)
        spawn(watch_auth())
        return {'sdp':pc.localDescription.sdp,'type':pc.localDescription.type,'peer_id':peer_id,'session_id':session_id}
    except Exception as error:
        await pc.close();state.peers.discard(pc)
        if state.publisher is pc:state.publisher=None
        if isinstance(error,asyncio.TimeoutError):raise HTTPException(504,'ICE gathering timed out') from None
        if isinstance(error,ValueError):raise HTTPException(422,'Invalid WebRTC video offer') from None
        raise


@app.delete('/api/rtc/{peer_id}')
async def stop_peer(peer_id: UUID,user=Depends(authenticate)):
    state=state_for(user)
    pc=state.peer_ids.get(str(peer_id))
    if pc is None:raise HTTPException(404,'Peer not found for this user')
    await pc.close()
    try:await asyncio.wait_for(pc.cleanup_done.wait(),25)
    except asyncio.TimeoutError:raise HTTPException(503,'PEER_CLEANUP_NOT_CONFIRMED') from None
    return {'stopped':True}


class Question(BaseModel):
    question: str=Field(min_length=1,max_length=500)
    allow_cloud_images: bool=False
    language: Literal['en','fr']='en'
    scope: Literal['auto','current','memory']='auto'
    session_id: UUID|None=None


async def answer_question(body,repo):
    started=time.perf_counter()
    scope,kind=intent(body.question,body.scope)
    if body.session_id and body.scope=='auto':scope='memory'
    state=state_for(repo.principal)
    session_id=body.session_id or state.publisher_session or state.session or state.last_session
    resolved_question=body.question
    term=requested_label(body.question,LABELS_FR)
    if not term and state.followup and state.followup[0]==str(session_id) and re.search(r'\b(it|that object|lui|cet objet)\b',body.question.casefold()):
        term=state.followup[1];resolved_question+=' ('+term+')'
    if kind!='unsupported' and term and re.search(r'\b(before|avant)\b',normalized(body.question)):
        scope,kind='memory','chronology'
    since,until=memory_window(body.question,datetime.now(timezone.utc))
    if kind=='chronology':
        evidence=observations_before(await repo.session_evidence(session_id,since,until,limit=50),term) if session_id else []
    elif scope=='current':
        evidence=[]
    elif scope=='memory' and session_id:
        evidence=await repo.session_evidence(session_id,since,until,term or '',limit=30 if kind=='read' else 3)
        if kind=='read':evidence=[row for row in evidence if row.get('text','').strip()][:3]
    elif scope=='memory' and (since or 'session' in body.question.lower()):
        evidence=[]
    else:
        evidence=await retrieve(repo,body.question if scope=='memory' else '',limit=3)
    if scope=='current':
        evidence=[]  # Archived observations belong to memory, never a stopped/current camera.
    current=state.native.current() if scope=='current' else None
    current_frame_timestamp=None
    if scope=='current' and kind not in ('distance','safety','unsupported','chronology') and state.live is not None and state.latest_frame is not None and time.monotonic()-state.latest_received<2:
        # New frames need not be stored merely because a scene remains unchanged.
        # Current questions can inspect a fresh RAM frame; historical search stays cloud-only.
        async with inference_lock:
            if state.live is not None and state.latest_frame is not None and time.monotonic()-state.latest_received<2:
                picture=state.latest_frame;captured=state.latest_timestamp
                fresh=await asyncio.to_thread(state.vision.describe,picture)
            else:fresh=None
        if fresh:
            jpeg,text,objects,sharpness=fresh
            evidence=[{'id':None,'timestamp':captured,'text':text,'objects':objects,'info':'Fresh transient camera frame; not archived',
                       'processing':{'width':picture.shape[1],'height':picture.shape[0]},'_jpeg':jpeg}]
            current_frame_timestamp=captured
    answer=evidence_answer(resolved_question,body.language,scope,kind,evidence,current)
    provider='evidence-only'
    provider_error=None
    from backend.services.assistant.reasoning import cloud_configured,generate
    try:
        use_cloud=body.allow_cloud_images and cloud_configured()
        configured=use_cloud
        if body.allow_cloud_images and not configured:
            from backend.services.assistant.gemini_policy import eligibility
            provider_error=eligibility('vision').get('error')
        if kind not in ('distance','safety','unsupported','chronology','position') and evidence and configured:
            images=[]
            for item in evidence[:1]:
                try:
                    jpeg=item['_jpeg'] if '_jpeg' in item else await asyncio.to_thread(protected_jpeg,await repo.image(item['id']))
                except (ValueError,cv2.error):raise CloudError('PRIVACY_PROCESSING_FAILED') from None
                images.append(jpeg)
            generated,provider,provider_error=await generate(app.state.http,resolved_question,body.language,evidence[:3],images,current,allow_cloud=body.allow_cloud_images,owner=repo.principal.user_id)
            if generated:answer=generated
    except CloudError as error:provider_error=error.code
    if provider!='evidence-only' and any(word in answer.casefold() for word in ('safe','sans danger','sécurisé','sûr de traverser','path is clear','clear path','no obstacles','no hazards','passage libre','voie est libre','aucun danger')):
        answer=evidence_answer(resolved_question,body.language,scope,kind,evidence,current)
        provider_error='UNSUPPORTED_SAFETY_CLAIM'
        provider='evidence-only'
    ids=[e['id'] for e in evidence if e['id'] is not None]
    if kind=='read' and provider=='gemini':
        answer=re.sub(r'^(?:Recognized text|Texte reconnu)\s*:\s*','',answer,flags=re.IGNORECASE)
        answer=('Lecture possible : ' if body.language=='fr' else 'Possible reading: ')+answer
    if current_frame_timestamp and provider=='gemini':
        answer=('Depuis l\'image capturée : ' if body.language=='fr' else 'From the captured image: ')+answer
    history_saved=True;history_error=None
    try:await repo.question(body.question,answer,body.language,ids,provider)
    except CloudError as error:
        if error.code not in ('SUPABASE_QUOTA','SUPABASE_RATE_LIMIT','SUPABASE_CONNECTION_FAILED','SUPABASE_OPERATION_FAILED'):raise
        history_saved=False;history_error=error.code
    if term:state.followup=(str(session_id),term)
    return {'answer':answer,'evidence':ids,'provider':provider,'history_saved':history_saved,'history_error':history_error,'provider_error':provider_error,'supporting_observations':[{'id':e['id'],'timestamp':e['timestamp']} for e in evidence if e['id'] is not None],'current_frame_timestamp':current_frame_timestamp,'scope':scope,'intent':kind,'interpretation':provider=='gemini','response_ms':round((time.perf_counter()-started)*1000,2)}


@app.post('/api/ask')
async def ask(body: Question,request: Request,repo=Depends(repository)):
    from backend.services.assistant.turns import connected_turn
    state=state_for(repo.principal);state.active_questions+=1
    try:return await connected_turn(request,answer_question(body,repo),timeout=30)
    finally:state.active_questions-=1


class AlertRequest(BaseModel):
    enabled: bool=False
    language: Literal['en','fr']='en'
    audio: bool=False


@app.post('/api/alerts')
async def proactive_alert(body: AlertRequest,repo=Depends(repository)):
    state=state_for(repo.principal)
    active=state.live is not None and state.last_rtp_received and time.monotonic()-state.last_rtp_received<2
    batch=state.native.current() if active else None
    event=state.alerts.observe(batch,time.monotonic(),body.language,body.enabled,state.voice_busy or state.active_questions>0)
    if event and body.audio:
        if state.voice_active:
            if state.announcements.full():state.announcements.get_nowait()
            state.announcements.put_nowait((event,time.monotonic()))
            event['audio_status']='QUEUED_GEMINI_LIVE'
        else:event['audio_status']='GEMINI_LIVE_UNAVAILABLE'
    return {'event':event}


@app.websocket('/api/live')
async def live_conversation(socket: WebSocket):
    if os.getenv('WORLDOUTLOUD_READ_ONLY')=='true':
        await socket.close(code=4403)
        return
    from backend.services.assistant.live import serve
    await serve(socket,auth_service,lambda user:repository(user),state_for)


# Serve only the compiled dashboard, after API routes; never expose the repository.
dashboard=Path(__file__).resolve().parents[1]/'dist'
if dashboard.is_dir():
    app.mount('/',StaticFiles(directory=dashboard,html=True),name='dashboard')
