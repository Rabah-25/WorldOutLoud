import pytest
from scripts.network_config import report

def test_hotspot_ip_changes_and_virtual_adapters_never_become_gateway():
    for address in ['192.168.137.1','10.42.0.1']:
        rows=[{'alias':'Wi-Fi','ipv4':['10.0.0.2'],'gateway':['10.0.0.1']},{'description':'Microsoft Wi-Fi Direct Virtual Adapter','ipv4':[address]},{'description':'VMware Ethernet','ipv4':['192.168.6.1']}]
        r=report(rows);assert r['hotspot_addresses']==[address];assert [i['kind'] for i in r['interfaces']]==['uplink','hotspot','virtual']
    assert not report([{'description':'Wi-Fi Direct','ipv4':['169.254.4.2','127.0.0.1','::1']}])['hotspot_addresses']
    assert not report([])['hotspot_addresses']

@pytest.mark.parametrize('since,until',[('2026-01-01T00:00','2026-02-01T00:00Z'),('2026-03-01T00:00Z','2026-02-01T00:00Z')])
def test_time_filters_reject_ambiguous_or_reversed_bounds(client,since,until):
    assert client.get('/api/observations',params={'since':since,'until':until},headers={'Authorization':'Bearer user-a'}).status_code==422

def test_configuration_missing_values_are_named_not_exposed(tmp_path):
    from scripts.check_config import check
    (tmp_path/'.env').write_text('SUPABASE_URL=http://invalid\nSUPABASE_PUBLISHABLE_KEY=not-a-private-fixture\n')
    results=check(tmp_path);assert any(r['name']=='SUPABASE_URL' and r['status']=='FAIL' for r in results)
    assert 'not-a-private-fixture' not in str(results)

def test_privacy_failure_blocks_persistence_and_private_images(monkeypatch,client,cloud):
    import cv2,numpy as np
    from backend import privacy
    from conftest import USER_A
    monkeypatch.setattr(privacy,'detector',lambda: (_ for _ in ()).throw(ValueError('FACE_MODEL_UNAVAILABLE')))
    image=cv2.imencode('.jpg',np.random.default_rng(8).integers(0,255,(120,160,3),np.uint8))[1].tobytes()
    response=client.post('/api/frame',headers={'Authorization':'Bearer user-a','Content-Type':'image/jpeg'},content=image)
    assert response.status_code==503 and not cloud.images
    key='33333333-3333-4333-8333-333333333333';cloud.images[USER_A+'/'+key+'.jpg']=image
    cloud.rows[key]={'id':key,'user_id':USER_A,'status':'ready','image_path':USER_A+'/'+key+'.jpg'}
    private=client.get('/api/observations/'+key+'/image',headers={'Authorization':'Bearer user-a'})
    assert private.status_code==503 and private.json()['detail']=='PRIVACY_PROCESSING_FAILED'


def test_session_followups_and_last_seen_never_cross_session(client,cloud):
    import asyncio
    from datetime import datetime,timezone
    from backend.app import app,state_for
    from backend.supabase_repository import Principal
    from conftest import USER_A,USER_B
    sid='44444444-4444-4444-8444-444444444444';other='55555555-5555-4555-8555-555555555555'
    cloud.sessions[sid]=USER_A;cloud.sessions[other]=USER_A
    for key,session,label in [('chair',sid,'chair'),('bag',other,'backpack')]:
        cloud.rows[key]={'id':key,'user_id':USER_A,'session_id':session,'status':'ready','text':'','timestamp':datetime.now(timezone.utc).isoformat(),'objects':[{'label':label,'confidence':.9}],'info':''}
    headers={'Authorization':'Bearer user-a'}
    first=client.post('/api/ask',headers=headers,json={'question':'Did we see a chair earlier?','session_id':sid}).json()
    assert first['evidence']==['chair'] and 'chair' in first['answer']
    follow=client.post('/api/ask',headers=headers,json={'question':'Where was it last seen?','session_id':sid}).json()
    assert follow['evidence']==['chair'] and 'real-world location is not known' in follow['answer']
    absent=client.post('/api/ask',headers=headers,json={'question':'Where was it last seen?','session_id':other}).json()
    assert 'chair' not in absent['evidence']
    isolated=client.post('/api/ask',headers={'Authorization':'Bearer user-b'},json={'question':'Did we see a chair earlier?','session_id':sid}).json()
    assert isolated['evidence']==[]


def test_live_revalidates_token_during_session(monkeypatch,client,cloud):
    import asyncio,json,backend.live as live
    class Provider:
        def __init__(self):self.events=asyncio.Queue()
        async def __aenter__(self):return self
        async def __aexit__(self,*args):pass
        def __aiter__(self):return self
        async def __anext__(self):return json.dumps(await self.events.get())
        async def send(self,value):
            if 'setup' in json.loads(value):await self.events.put({'setupComplete':{}})
    for name,value in {'ALLOW_GEMINI_LIVE':'true','FREE_TIER_CONFIRMED':'true','GEMINI_LIVE_MODEL':'contract-model','GEMINI_API_KEY':'fixture-only'}.items():monkeypatch.setenv(name,value)
    monkeypatch.setattr(live,'AUTH_RECHECK_SECONDS',.01)
    monkeypatch.setattr(live.websockets,'connect',lambda *a,**k:Provider())
    with client.websocket_connect('/api/live') as ws:
        ws.send_json({'token':'user-a','language':'en'});assert ws.receive_json()['ready']
        cloud.fail('user',401)
        assert ws.receive_json()['error']=='SUPABASE_ACCESS_DENIED'
    assert not live.active
