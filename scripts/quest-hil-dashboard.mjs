// Real page only. No routing, fixtures, credential reads, screenshots or personal content exports.
import {createRequire} from 'node:module';
import fs from 'node:fs/promises';
const require=createRequire(import.meta.url);
const {chromium}=require('../tmp/live-ui-tools/node_modules/playwright-core');
const url=new URL(process.argv[2]);
if(url.protocol!=='https:'||url.username||url.password||url.search||url.hash)throw Error('Trusted HTTPS origin required');
const context=await chromium.launchPersistentContext('tmp/quest-hil-browser-private',{headless:false,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',viewport:{width:1280,height:900}});
const page=context.pages()[0]||await context.newPage();
const report={scope:'actual browser, no synthetic routes; audible quality not tested',samples:[],private_content_exported:false};
try{
 await page.goto(url.origin);
 console.log('Sign in normally in the opened browser, select Watch Live. No password is collected by this script. Sampling for 90 seconds.');
 for(let i=0;i<30;i++){
  await page.waitForTimeout(3000);
  report.samples.push(await page.evaluate(()=>{const v=document.querySelector('video');const q=v?.getVideoPlaybackQuality?.();return {timestamp:new Date().toISOString(),videoPresent:!!v,width:v?.videoWidth||0,height:v?.videoHeight||0,time:v?.currentTime||0,decoded:q?.totalVideoFrames??null,dropped:q?.droppedVideoFrames??null,ready:v?.readyState??0};}));
 }
 const active=report.samples.filter(x=>x.decoded!==null&&x.width>0);
 report.decoding=active.length>1&&active.at(-1).decoded>active[0].decoded?'PHYSICAL TEST PASS':'BLOCKED';
 report.authentication='NOT TESTED independently; no token or account details read';
 report.route_navigation='NOT TESTED';report.voice_quality='NOT TESTED';
 await fs.writeFile('tmp/quest-hil-dashboard-report.json',JSON.stringify(report,null,2));
 console.log(JSON.stringify({decoding:report.decoding,evidence:'tmp/quest-hil-dashboard-report.json'}));
}finally{await context.close();}
