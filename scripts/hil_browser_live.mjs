// Real production-account UI. Credentials arrive on a private parent-process pipe only.
import {createRequire} from 'node:module';import fs from 'node:fs/promises';
const require=createRequire(import.meta.url);const {chromium}=require('../tmp/live-ui-tools/node_modules/playwright-core');
let input='';for await(const chunk of process.stdin)input+=chunk;let secrets=JSON.parse(input);input='';
const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'});
const report={scope:'actual Chromium real HTTPS and Supabase, no intercepted APIs or fixtures',samples:[],failures:[]};
try{
 const context=await browser.newContext();const page=await context.newPage();
 page.on('response',r=>{const path=new URL(r.url()).pathname;if(path.startsWith('/api/')&&r.status()>=400)report.failures.push({endpoint:path,status:r.status()});});
 await page.goto(secrets.url);await page.getByRole('combobox',{name:'Language / Langue'}).selectOption('en');
 await page.getByLabel('Email',{exact:true}).fill(secrets.email);await page.getByLabel('Password',{exact:true}).fill(secrets.password);secrets.email='';secrets.password='';
 await page.getByRole('button',{name:'Sign in with Supabase'}).click();await page.waitForTimeout(4000);
 report.authentication=report.failures.some(x=>x.endpoint==='/api/auth/login')?'FAILED':'REQUEST_NOT_REJECTED; private API results recorded separately';
 const nav=page.locator('nav').getByRole('button');await nav.nth(1).click();
 await page.evaluate(()=>{window.__hilVideo=document.querySelector('video');});
 for(let i=0;i<55;i++){
  const attached=await page.evaluate(()=>document.querySelector('video')?.srcObject?.getVideoTracks().some(t=>t.readyState==='live')||false);
  const watch=page.getByRole('button',{name:'Watch live',exact:true});if(!attached&&i%5===0&&await watch.isEnabled().catch(()=>false))await watch.click();
  await page.waitForTimeout(2000);
  report.samples.push(await page.evaluate(()=>{const v=document.querySelector('video'),q=v?.getVideoPlaybackQuality?.();return {utc:new Date().toISOString(),width:v?.videoWidth||0,height:v?.videoHeight||0,time:v?.currentTime||0,decoded:q?.totalVideoFrames??null,dropped:q?.droppedVideoFrames??null,sameElement:v===window.__hilVideo};}));
  if(i===10){await nav.nth(0).click();await nav.nth(2).click();await nav.nth(1).click();}
 }
 const a=report.samples.filter(x=>x.width>0&&x.decoded!==null);report.decoding=a.length>1&&a.at(-1).decoded>a[0].decoded?'PHYSICAL TEST PASS actual browser decoded frame progression':'BLOCKED';
 report.navigation_preserved_video=report.samples.every(x=>x.sameElement);report.physical_audio='NOT TESTED';
}catch(e){report.error='BROWSER_STEP_FAILED';report.error_type=e.constructor.name;}
finally{secrets={};await browser.close();await fs.writeFile('tmp/hil-browser-real-report.json',JSON.stringify(report,null,2));console.log(JSON.stringify({decoding:report.decoding,authentication:report.authentication,error:report.error}));}
