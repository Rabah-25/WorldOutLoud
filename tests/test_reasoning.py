import asyncio,base64
import httpx,pytest
from backend import reasoning
from backend.supabase_repository import CloudError


def test_configured_cloud_still_requires_explicit_turn_consent(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from backend.app import Question,SpeechTurn
    for key,value in {'GEMINI_API_KEY':'contract-key','GEMINI_MODEL':'contract-model','FREE_TIER_CONFIRMED':'true','ALLOW_CLOUD_IMAGES':'true'}.items():monkeypatch.setenv(key,value)
    assert not Question(question='Read').allow_cloud_images
    assert not SpeechTurn(language='en',audio='AAAA').allow_cloud_images
    post=AsyncMock()
    result=asyncio.run(reasoning.generate(SimpleNamespace(post=post),'Read','en',[{'text':'204','objects':[]}],[b'redacted']))
    assert result==(None,'evidence-only',None);post.assert_not_awaited()


def test_local_endpoint_cannot_be_remote_or_leak_credentials(monkeypatch):
    monkeypatch.setenv('LOCAL_VLM_KEY','x'*32)
    for url in ('https://example.test:80','http://127.0.0.1:80/private','http://user@127.0.0.1:80','http://localhost:80','http://127.0.0.1:80?q=private','http://127.0.0.1:invalid'):
        monkeypatch.setenv('LOCAL_VLM_URL',url)
        with pytest.raises(CloudError):reasoning.local_config()


def test_real_image_protocol_timeout_empty_failure_and_cancel(monkeypatch):
    monkeypatch.setenv('LOCAL_VLM_URL','http://127.0.0.1:9999');monkeypatch.setenv('LOCAL_VLM_KEY','x'*32)
    monkeypatch.setenv('FREE_TIER_CONFIRMED','false')
    original=httpx.AsyncClient;seen=[]
    async def handler(request):
        import json
        json_load=json.loads(request.content);seen.append(json_load)
        assert request.headers['Authorization']=='Bearer '+'x'*32
        assert json_load['cache_prompt'] is False
        assert len(json_load['messages'][0]['content'])==2
        uri=json_load['messages'][0]['content'][1]['image_url']['url']
        assert base64.b64decode(uri.split(',')[1])==b'redacted-fixture'
        return httpx.Response(200,json={'choices':[{'message':{'content':'Une orange est visible.'}}]})
    monkeypatch.setattr(reasoning.httpx,'AsyncClient',lambda **kw:original(transport=httpx.MockTransport(handler),**kw))
    async def scenario():
        rows=[{'timestamp':'2026-11-21T12:00:00Z','text':'','objects':[{'label':'orange','confidence':.9}]}]
        result=await reasoning.generate(None,'Decris cette image','fr',rows,[b'redacted-fixture',b'older-safe-image',b'oldest-safe-image'])
        assert result==('Une orange est visible.','local-vlm',None) and len(seen)==1
        await reasoning.local_lock.acquire()
        try:assert (await reasoning.generate(None,'q','en',rows,[b'x']))[2]=='LOCAL_VLM_BUSY'
        finally:reasoning.local_lock.release()
        async def timeout(_):raise httpx.ReadTimeout('private runtime details')
        monkeypatch.setattr(reasoning.httpx,'AsyncClient',lambda **kw:original(transport=httpx.MockTransport(timeout),**kw))
        assert (await reasoning.generate(None,'q','en',rows,[b'x']))[2]=='LOCAL_VLM_TIMEOUT_OR_UNAVAILABLE'
        assert not reasoning.local_lock.locked()
        async def cancelled(_):raise asyncio.CancelledError()
        monkeypatch.setattr(reasoning.httpx,'AsyncClient',lambda **kw:original(transport=httpx.MockTransport(cancelled),**kw))
        with pytest.raises(asyncio.CancelledError):await reasoning.generate(None,'q','en',rows,[b'x'])
        assert not reasoning.local_lock.locked()
    asyncio.run(scenario())


def test_known_unconfirmed_object_claim_is_rejected():
    rows=[{'objects':[{'label':'bottle','confidence':.9}]}]
    assert reasoning.grounded('A bottle is visible.',rows)
    assert not reasoning.grounded('A chair is visible.',rows)
    assert not reasoning.grounded('Une chaise est visible.',rows)


def test_local_privacy_failure_stops_generation_and_missing_evidence(client,cloud,monkeypatch):
    from backend import app as application
    from unittest.mock import AsyncMock
    from conftest import USER_A
    monkeypatch.setenv('LOCAL_VLM_URL','http://127.0.0.1:9999');monkeypatch.setenv('LOCAL_VLM_KEY','x'*32)
    generate=AsyncMock();monkeypatch.setattr(reasoning,'generate',generate)
    sid='44444444-4444-4444-8444-444444444444'
    cloud.sessions[sid]=USER_A
    body={'question':'Describe the last saved image','session_id':sid}
    response=client.post('/api/ask',headers={'Authorization':'Bearer user-a'},json=body)
    assert response.status_code==200 and response.json()['provider']=='evidence-only';generate.assert_not_awaited()
    key='33333333-3333-4333-8333-333333333333'
    cloud.rows[key]={'id':key,'user_id':USER_A,'session_id':sid,'status':'ready','timestamp':'2026-11-21T12:00:00Z','text':'204','objects':[],'image_path':USER_A+'/'+key+'.jpg'}
    cloud.images[USER_A+'/'+key+'.jpg']=b'bad-image'
    monkeypatch.setattr(application,'protected_jpeg',lambda _:(_ for _ in ()).throw(ValueError()))
    response=client.post('/api/ask',headers={'Authorization':'Bearer user-a'},json=body)
    assert response.json()['provider_error']=='PRIVACY_PROCESSING_FAILED';generate.assert_not_awaited()


def test_ocr_safety_word_is_evidence_not_a_route_assurance(client,cloud):
    from conftest import USER_A
    sid='44444444-4444-4444-8444-444444444444';key='33333333-3333-4333-8333-333333333333'
    cloud.sessions[sid]=USER_A
    cloud.rows[key]={'id':key,'user_id':USER_A,'session_id':sid,'status':'ready','timestamp':'2026-11-21T12:00:00Z','text':'SAFE ROOM 204','objects':[],'info':''}
    response=client.post('/api/ask',headers={'Authorization':'Bearer user-a'},json={'question':'Read the sign','session_id':sid})
    assert response.status_code==200 and response.json()['answer']=='Recognized text: SAFE ROOM 204'
    assert response.json()['provider']=='evidence-only'


def test_local_answer_does_not_fetch_unselected_older_image(client,cloud,monkeypatch):
    from unittest.mock import AsyncMock
    import cv2,numpy as np
    from conftest import USER_A
    monkeypatch.setenv('LOCAL_VLM_URL','http://127.0.0.1:9999');monkeypatch.setenv('LOCAL_VLM_KEY','x'*32)
    sid='44444444-4444-4444-8444-444444444444';cloud.sessions[sid]=USER_A
    for key,minute in [('33333333-3333-4333-8333-333333333333','01'),('55555555-5555-4555-8555-555555555555','00')]:
        path=USER_A+'/'+key+'.jpg'
        cloud.rows[key]={'id':key,'user_id':USER_A,'session_id':sid,'status':'ready','timestamp':'2026-11-21T12:'+minute+':00Z','text':'EXIT ROOM 204','objects':[],'image_path':path}
        cloud.images[path]=cv2.imencode('.jpg',np.zeros((64,64,3),np.uint8))[1].tobytes() if minute=='01' else b'invalid older image'
    generate=AsyncMock(return_value=('EXIT ROOM 204','local-vlm',None));monkeypatch.setattr(reasoning,'generate',generate)
    response=client.post('/api/ask',headers={'Authorization':'Bearer user-a'},json={'question':'Read the sign','session_id':sid})
    assert response.status_code==200 and response.json()['provider']=='local-vlm'
    assert response.json()['answer'].startswith('Possible reading: ')
    french=client.post('/api/ask',headers={'Authorization':'Bearer user-a'},json={'question':'Lis le panneau','language':'fr','session_id':sid})
    assert french.json()['answer'].startswith('Lecture possible : ')
    assert len(generate.await_args.args[4])==1
