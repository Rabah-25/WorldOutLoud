// Real native browser timer regression. No accounts, media fixtures or provider requests.
import {chromium} from 'playwright-core';
import fs from 'node:fs/promises';
const source=(await fs.readFile('dashboard/src/services/viewer-recovery.js','utf8')).replaceAll('export ','');
const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'});
let report;
try {
 const page=await browser.newPage();
 report=await page.evaluate(async source=>{
  const Recovery=new Function(source+';return ViewerRecovery;')();let retries=0;
  const r=new Recovery(()=>retries++);r.begin();r.reconnect();
  await new Promise(resolve=>setTimeout(resolve,1200));
  const first=retries;r.reconnect();r.cancel();await new Promise(resolve=>setTimeout(resolve,1200));
  return {scope:'real Chromium native timers; not a physical media test',retry_fired:first===1,cancel_prevented_second:retries===1};
 },source);
 if(!report.retry_fired||!report.cancel_prevented_second)throw Error('Browser retry/cancel failed');
 report.status='PASS';
} finally {await browser.close();}
await fs.writeFile('evidence/test-results/viewer-browser-native-timers.json',JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify(report));
