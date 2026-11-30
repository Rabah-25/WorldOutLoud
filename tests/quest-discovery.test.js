import test from 'node:test';
import assert from 'node:assert/strict';
import {questEndpoint,productionProject} from '../dashboard/deploy/quest-discovery.mjs';
import worker from '../dashboard/deploy/cloudflare-worker.mjs';
const now=Date.now();
const data={backend_url:'https://verified-fixture.trycloudflare.com',backend_instance:'a'.repeat(24),environment:'production',project_ref:productionProject,expires_at:new Date(now+3600000).toISOString()};
const env=entry=>({PRODUCTION_SUPABASE_URL:`https://${productionProject}.supabase.co`,QUEST_PRODUCTION_ENDPOINT:JSON.stringify(entry)});
test('discovery rejects expired, untrusted, mixed-project and credential-bearing targets',()=>{
  assert.ok(questEndpoint(env(data),now));
  for(const patch of [{backend_url:'http://localhost:8004'},{backend_url:'https://evil.example'},{backend_url:'https://user:secret@fixture.trycloudflare.com'},{backend_url:'https://fixture.trycloudflare.com/path'},{project_ref:'other'},{environment:'disposable'},{expires_at:new Date(now-1).toISOString()},{expires_at:new Date(now+90000000).toISOString()}])
    assert.equal(questEndpoint(env({...data,...patch}),now),null);
});
test('discovery is read-only and unavailable is explicit',async()=>{
  const request=new Request('https://dashboard.example/api/quest/discovery');
  const response=await worker.fetch(request,env(data));
  assert.equal(response.status,200);assert.equal(response.headers.get('cache-control'),'no-store');
  assert.deepEqual(await response.json(),data);
  assert.equal((await worker.fetch(request,{})).status,503);
  assert.equal((await worker.fetch(new Request(request,{method:'POST'}),env(data))).status,405);
});

test('a failed production tunnel reports account-only capabilities and leaves RTC unavailable',async t=>{
  const original=globalThis.fetch;
  t.after(()=>{globalThis.fetch=original;});
  const bindings={...env(data),PRODUCTION_PUBLISHABLE_KEY:'sb_publishable_fixture'};
  globalThis.fetch=async()=>new Response('Tunnel offline',{status:530});
  const config=await worker.fetch(new Request('https://dashboard.example/api/config'),bindings);
  assert.equal(config.status,200);
  assert.equal((await config.json()).processing_available,false);
  const rtc=await worker.fetch(new Request('https://dashboard.example/api/rtc',{method:'POST'}),bindings);
  assert.equal(rtc.status,530);
});
