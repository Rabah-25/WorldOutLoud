// Real production-account UI. Credentials arrive on a private parent-process pipe only.
import {createRequire} from 'node:module';import fs from 'node:fs/promises';
const require=createRequire(import.meta.url);const {chromium}=require('playwright-core');
let input='';for await(const chunk of process.stdin)input+=chunk;let secrets=JSON.parse(input);input='';
const browser=await chromium.launch({headless:process.env.WOL_HIL_HEADED!=='1',executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'});
const runId=Date.now();
let page;
const report={run_id:runId,scope:'actual Chromium and Supabase, no intercepted APIs or fixtures',viewer_origin:secrets.url,network_scope:secrets.url.startsWith('http://127.0.0.1:')?'local laptop viewer; Quest HTTPS signaling verified separately':'public HTTPS viewer',samples:[],failures:[],api_counts:{}};
try{
 const context=await browser.newContext();page=await context.newPage();
 page.on('response',r=>{const path=new URL(r.url()).pathname.replace(/[0-9a-f]{8}-[0-9a-f-]{27,}/gi,':id');if(path.startsWith('/api/'))report.api_counts[path]=(report.api_counts[path]||0)+1;if(path.startsWith('/api/')&&r.status()>=400)report.failures.push({endpoint:path,status:r.status()});});
 for(let attempt=0;;attempt++){try{await page.goto(secrets.url);break;}catch(e){if(attempt>=5)throw e;await page.waitForTimeout(2000);}}await page.getByRole('combobox',{name:'Language / Langue'}).selectOption('en');
 await page.getByLabel('Email',{exact:true}).fill(secrets.email);await page.getByLabel('Password',{exact:true}).fill(secrets.password);secrets.email='';secrets.password='';
 report.form_validity=await page.locator('input[type=email]').evaluate(e=>e.validity.valid);
 const [login]=await Promise.all([
  page.waitForResponse(r=>new URL(r.url()).pathname==='/api/auth/login'&&r.request().method()==='POST',{timeout:30000}),
  page.getByRole('button',{name:'Sign in with Supabase'}).click(),
 ]);
 report.login_http_status=login.status();
 report.authentication=login.ok()?'AUTOMATED PASS real login HTTP success':'BLOCKED login HTTP '+login.status();
 if(!login.ok())throw new Error('Production sign-in HTTP '+login.status());
 await page.getByRole('button',{name:'Sign out',exact:true}).waitFor({state:'attached',timeout:10000});
 report.signed_in_label=await page.getByText('Signed in',{exact:false}).count()>0;
 await fs.writeFile('tmp/hil-browser-login-state.json',JSON.stringify({authentication:report.authentication,form_validity:report.form_validity,signed_in_label:report.signed_in_label,api_counts:report.api_counts}));
 report.phase='navigate';const nav=page.locator('nav').getByRole('button');await nav.nth(1).click();report.phase='consent';await page.getByRole('checkbox',{name:/I have consent/}).check();report.phase='watch';
 await page.evaluate(()=>{window.__hilVideo=document.querySelector('video');});
 let initialWatch=false;
 for(let i=0;i<Number(process.env.WOL_HIL_BROWSER_SAMPLES||55);i++){
  const attached=await page.evaluate(()=>document.querySelector('video')?.srcObject?.getVideoTracks().some(t=>t.readyState==='live')||false);
  const watch=page.getByRole('button',{name:'Watch live',exact:true});if(i===0)report.watch_enabled=await watch.isEnabled().catch(()=>false);if(!initialWatch&&await watch.isEnabled().catch(()=>false)){await watch.click();initialWatch=true;}
  await page.waitForTimeout(2000);
  report.samples.push(await page.evaluate(()=>{const v=document.querySelector('video'),q=v?.getVideoPlaybackQuality?.();return {utc:new Date().toISOString(),width:v?.videoWidth||0,height:v?.videoHeight||0,time:v?.currentTime||0,decoded:q?.totalVideoFrames??null,dropped:q?.droppedVideoFrames??null,recovery:v?.dataset.viewerRecovery?JSON.parse(v.dataset.viewerRecovery):null,sameElement:v===window.__hilVideo};}));
  if(i%10===0){await fs.writeFile('tmp/hil-browser-progress-private.json',JSON.stringify(report.samples.at(-1)));await fs.writeFile('tmp/hil-browser-progress-'+runId+'.json',JSON.stringify(report,null,2));}
  if(i===10&&process.env.WOL_HIL_SKIP_NAV!=='1'){report.navigation=[];for(const n of [0,2,3,4,5,1]){await nav.nth(n).click();await page.waitForTimeout(300);report.navigation.push({page:n,videoPreserved:await page.evaluate(()=>document.querySelector('video')===window.__hilVideo)});}}
 }
 const a=report.samples.filter(x=>x.width>0&&x.decoded!==null);report.decoding=a.length>1&&a.at(-1).decoded>a[0].decoded?'PHYSICAL TEST PASS actual browser decoded frame progression':'BLOCKED';
 report.navigation_preserved_video=report.samples.every(x=>x.sameElement);report.physical_audio='NOT TESTED';
 report.decode_intervals=report.samples.slice(1).map((s,i)=>({utc:s.utc,decodedDelta:s.decoded-report.samples[i].decoded,seconds:(Date.parse(s.utc)-Date.parse(report.samples[i].utc))/1000}));
}catch(e){report.error='BROWSER_STEP_FAILED';report.error_type=e.constructor.name;report.error_summary=String(e.message).split('\n')[0].slice(0,120);console.log(JSON.stringify({phase:report.phase,error_type:report.error_type,summary:report.error_summary}));}
finally{secrets={};
 try{if(page&&report.authentication==='AUTOMATED PASS real login HTTP success'){await page.locator('nav').getByRole('button').nth(5).click({timeout:3000});await page.getByRole('button',{name:'Sign out',exact:true}).click({timeout:3000});report.test_session_signout='UI signout requested';}}catch{report.test_session_signout='NOT CONFIRMED';}
 await browser.close();await fs.writeFile('tmp/hil-browser-real-'+Date.now()+'.json',JSON.stringify(report,null,2));await fs.writeFile('tmp/hil-browser-real-report.json',JSON.stringify(report,null,2));console.log(JSON.stringify({decoding:report.decoding,authentication:report.authentication,error:report.error}));}
