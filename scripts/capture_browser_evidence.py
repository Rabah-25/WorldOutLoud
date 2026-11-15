"""Actual isolated browser captures; no personal profile, account cookies or camera."""
import asyncio,base64,json,subprocess,time,urllib.request
from pathlib import Path
import websockets

async def main():
    root=Path.cwd();profile=root/'tmp/headless-evidence-profile';profile.mkdir(parents=True,exist_ok=True)
    marker=profile/'DevToolsActivePort'
    marker.unlink(missing_ok=True)
    process=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--user-data-dir='+str(profile),'--remote-debugging-port=0','about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            if marker.exists():break
            await asyncio.sleep(.1)
        port=int(marker.read_text().splitlines()[0]);pages=json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/json/list',timeout=5))
        async with websockets.connect(pages[0]['webSocketDebuggerUrl'],max_size=15_000_000) as ws:
            sequence=0
            async def command(method,params=None):
                nonlocal sequence
                sequence+=1;identifier=sequence;await ws.send(json.dumps({'id':identifier,'method':method,'params':params or {}}))
                while True:
                    event=json.loads(await ws.recv())
                    if event.get('id')==identifier:
                        if 'error' in event:raise RuntimeError('Browser command failed: '+method)
                        return event.get('result',{})
            await command('Emulation.setDeviceMetricsOverride',{'width':390,'height':1100,'deviceScaleFactor':1,'mobile':True})
            await command('Page.navigate',{'url':'http://127.0.0.1:5173'})
            for _ in range(80):
                ready=await command('Runtime.evaluate',{'expression':"!!document.querySelector('header select')",'returnByValue':True})
                if ready['result'].get('value'):break
                await asyncio.sleep(.1)
            await asyncio.sleep(.5)
            report={'kind':'actual isolated headless mobile browser rendering, not physical Android','results':[]}
            for language in ('en','fr'):
                if language=='fr':
                    await command('Runtime.evaluate',{'expression':"var select=document.querySelector('header select');select.value='fr';select.dispatchEvent(new Event('change',{bubbles:true}));"})
                    await asyncio.sleep(.3)
                result=await command('Runtime.evaluate',{'expression':"JSON.stringify({language:document.documentElement.lang,width:innerWidth,scrollWidth:document.documentElement.scrollWidth,overflow:document.documentElement.scrollWidth>innerWidth,localSpeechOption:[...document.querySelectorAll('option')].some(x=>x.value==='local'),localSpeechSelected:!!document.querySelector('option[value=local]')?.selected,cameraDisabled:[...document.querySelectorAll('button')].filter(x=>x.textContent.toLowerCase().includes('cam'))[0]?.disabled})",'returnByValue':True})
                report['results'].append(json.loads(result['result']['value']))
                layout=await command('Page.getLayoutMetrics');height=min(6000,layout['cssContentSize']['height'])
                capture=await command('Page.captureScreenshot',{'format':'png','captureBeyondViewport':True,'clip':{'x':0,'y':0,'width':390,'height':height,'scale':1}})
                (root/f'evidence/screenshots/mobile-{language}-20261115.png').write_bytes(base64.b64decode(capture['data']))
            (root/'evidence/test-results/mobile-isolated-browser.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
            try:await command('Browser.close')
            except Exception:pass
    finally:
        try:process.wait(timeout=5)
        except subprocess.TimeoutExpired:process.terminate()

if __name__=='__main__':asyncio.run(main())

