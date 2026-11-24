// Real Chromium interactions; authored API responses only, no production credentials/writes.
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {checkPrivateViews} from './dashboard-fixtures.mjs';
const require=createRequire(import.meta.url);
const {chromium}=require('../tmp/live-ui-tools/node_modules/playwright-core');
const origin=process.argv[2];if(!origin)throw Error('Provide the verified current HTTPS origin');
const browser=await chromium.launch({executablePath:process.env.WOL_CHROME||'C:/Program Files/Google/Chrome/Application/chrome.exe'});
const checks=[];
try {
 const context=await browser.newContext();const page=await context.newPage();let fakeLoginCalls=0;
 await page.route('**/api/**',async route=>{
  const path=new URL(route.request().url()).pathname;
  if(path==='/api/config')return route.fulfill({json:{deployment_environment:'production',supabase_configured:true}});
  if(path==='/api/auth/login'){fakeLoginCalls++;return route.fulfill({status:401,json:{detail:'AUTH_CREDENTIALS_REJECTED'}});}
  return route.fulfill({status:401,json:{detail:'AUTH_REQUIRED'}});
 });
 for(const width of [390,768,1280]){
  await page.setViewportSize({width,height:950});await page.goto(origin);
  await page.getByRole('combobox',{name:'Language / Langue'}).selectOption('en');
  await page.getByLabel('Email',{exact:true}).fill('fixture@example.test');
  await page.getByLabel('Password',{exact:true}).fill('not-a-real-password');
  await page.getByRole('button',{name:'Sign in with Supabase'}).click();
  await page.locator('form #login-error').waitFor();
  assert.match(await page.locator('form #login-error').innerText(),/HTTP 401.*AUTH_CREDENTIALS_REJECTED/);
  assert.equal(await page.locator('input[type=password]').inputValue(),'');
  assert.equal(await page.locator('input[type=password]').getAttribute('aria-describedby'),'login-error');
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
  const video=await page.$('video');await page.locator('nav button').nth(1).click();await page.locator('nav button').nth(5).click();await page.locator('nav button').nth(1).click();
  assert.equal(await video.evaluate(node=>node.isConnected&&node===document.querySelector('video')),true);
  await page.locator('nav button').nth(5).click();
  if(width===390)await page.screenshot({path:'evidence/screenshots/live-login-error-mobile.png',fullPage:true});
  checks.push({width,inline_error:true,password_cleared:true,aria_error_association:true,video_element_preserved_across_views:true,overflow:false});
 }
 assert.equal(fakeLoginCalls,3);await context.close();
 const privateContext=await browser.newContext();const p=await privateContext.newPage();await checkPrivateViews(p,origin,assert);await privateContext.close();
 const report={status:'PASS',scope:'actual Chrome against current HTTPS assets with authored API fixtures; not production-account authentication or real media',checks,private_fixture_views:'PASS',physical_android:'NOT TESTED'};
 await fs.writeFile('evidence/test-results/live-dashboard-ui.json',JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
} finally {await browser.close();}
