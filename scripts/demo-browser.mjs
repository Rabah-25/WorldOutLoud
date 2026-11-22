import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const {chromium,devices}=require((process.env.WOL_QA_MODULES||'../tmp/ui-tools/node_modules')+'/playwright-core');
const report={kind:'real dashboard HTTP and encoded synthetic video; no physical camera',status:'FAIL'};
let browser,page,stage='launch';const apiErrors=[];
try {
 browser=await chromium.launch({executablePath:process.env.WOL_CHROME});
 page=await browser.newPage({...devices["Pixel 7"]});report.client="Android Chrome emulation; not a physical phone";const failures=[];page.on('pageerror',e=>failures.push(e.name));page.on('response',r=>{const path=new URL(r.url()).pathname;if(path.startsWith('/api/')&&r.status()>=400)apiErrors.push({path,status:r.status()});});
 await page.addInitScript(()=>{const Native=window.RTCPeerConnection;window.RTCPeerConnection=class extends Native{constructor(...args){super(...args);(window.__wolPeers??=[]).push(this);}};});
 await page.goto(process.env.WOL_DEMO_URL);
 await page.getByRole('combobox',{name:'Language / Langue'}).selectOption('en');
 stage='real disposable login';
 await page.getByLabel('Email',{exact:true}).fill(process.env.SUPABASE_TEST_EMAIL_A);
 await page.getByLabel('Password',{exact:true}).fill(process.env.SUPABASE_TEST_PASSWORD_A);
 await page.getByRole('button',{name:'Sign in with Supabase'}).click();
 await page.getByRole('button',{name:'Sign out'}).waitFor();
 stage='real video';await page.locator('nav button').nth(1).click();
 await page.getByRole('checkbox',{name:'I have consent'}).check();
 await page.getByRole('button',{name:'Watch live'}).tap();
 await page.waitForFunction(()=>{const v=document.querySelector('video');return v&&v.videoWidth>0&&v.currentTime>0},{},{timeout:25000});
 const sample=()=>page.locator('video').evaluate(v=>{const c=document.createElement('canvas');c.width=160;c.height=90;const ctx=c.getContext('2d');ctx.drawImage(v,0,0,160,90);const pixels=ctx.getImageData(0,0,160,90).data;let hash=0;for(let i=0;i<pixels.length;i+=4)hash=(Math.imul(hash,31)+pixels[i])|0;return {hash,time:v.currentTime,width:v.videoWidth,height:v.videoHeight,frames:v.getVideoPlaybackQuality().totalVideoFrames};});
 const a=await sample();let b=a;const motionStart=Date.now(),hashes=new Set([a.hash]);report.video_samples=[a];stage='changing pixels';
 while(hashes.size<3&&Date.now()-motionStart<10000){await page.waitForTimeout(250);b=await sample();hashes.add(b.hash);report.video_samples.push(b);}
 assert.ok(hashes.size>=3);stage='advancing video';assert.ok(b.time>a.time&&b.frames>a.frames);
 report.video={width:b.width,height:b.height,decoded_frames:b.frames,changing_pixels:true,distinct_rendered_samples:hashes.size,motion_sample_ms:Date.now()-motionStart};
 stage='session search';await page.locator('nav button').nth(2).click();
 const sessions=page.getByLabel('Camera session');await sessions.focus();await sessions.locator(`option[value="${process.env.WOL_DEMO_SESSION}"]`).waitFor({state:'attached'});await sessions.selectOption(process.env.WOL_DEMO_SESSION);
 await page.getByLabel('Text or meaning').fill('204');await page.getByRole('button',{name:'Search memory'}).click();
 await page.getByRole('button',{name:'View details'}).first().waitFor();report.session_search=true;
 stage='evidence answer';await page.locator('nav button').nth(3).click();await page.getByLabel('Question or search text').fill('What did the sign say?');const pendingAnswer=page.waitForResponse(r=>new URL(r.url()).pathname==='/api/ask',{timeout:45000});await page.getByRole('button',{name:'Ask',exact:true}).click();const answerResponse=await pendingAnswer;const answer=await answerResponse.json();report.generated_answer={http:answerResponse.status(),provider:answer.provider,provider_error:answer.provider_error,contains_expected_text:(answer.answer||'').includes('204')};stage='evidence provider';assert.equal(answer.provider,process.env.WOL_EXPECTED_PROVIDER||'evidence-only');assert.ok(report.generated_answer.contains_expected_text);await page.locator('.reply').filter({hasText:'204'}).waitFor();await page.getByRole('status').filter({hasText:'Answer provider: '+(process.env.WOL_EXPECTED_PROVIDER||'evidence-only')}).waitFor();report.evidence_answer=true;report.active_provider=process.env.WOL_EXPECTED_PROVIDER||'evidence-only';
 stage='history';await page.locator('nav button').nth(4).tap();await page.getByRole('heading',{name:'What did the sign say?',exact:true}).first().waitFor();report.history=true;stage='French settings';await page.locator('nav button').nth(5).tap();await page.getByRole('combobox',{name:'Language / Langue'}).selectOption('fr');await page.waitForFunction(()=>document.documentElement.lang==='fr');report.settings_and_french=true;report.touch_navigation=true;
 assert.deepEqual(failures,[]);report.status='PASS';
} catch(error) {report.stage=stage;report.error=error.name;report.api_errors=apiErrors;report.video_state=await page?.locator('video').evaluate(v=>({width:v.videoWidth,time:v.currentTime,ready:v.readyState,paused:v.paused})).catch(()=>null);report.peer_states=await page?.evaluate(()=>(window.__wolPeers||[]).map(pc=>({connection:pc.connectionState,ice:pc.iceConnectionState,gathering:pc.iceGatheringState,signaling:pc.signalingState}))).catch(()=>[]);process.exitCode=1;}
finally {await browser?.close();fs.writeFileSync('evidence/test-results/offline-browser.json',JSON.stringify(report,null,2));console.log(JSON.stringify(report));}
