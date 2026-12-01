"""Signed-out browser fixture checks only; no real account or provider access."""

import asyncio
import base64
import functools
import json
import subprocess
import threading
import time
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import websockets

root = Path.cwd()


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == "/api/config":
            data = json.dumps(
                {
                    "supabase_configured": True,
                    "deployment_environment": "disposable",
                    "semantic_search": True,
                    **{
                        "gemini_" + k: {
                            "model": m,
                            "status": "BLOCKED",
                            "error": "GEMINI_FREE_ELIGIBILITY_NOT_VERIFIED",
                            "available": False,
                        }
                        for k, m in [
                            ("vision", "gemini-3.5-flash-lite"),
                            ("live", "gemini-3.8-live"),
                        ]
                    },
                }
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(data)
        else:
            super().do_GET()


async def main():
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(Handler, directory=str(root / "dist"))
    )
    threading.Thread(target=server.serve_forever, daemon=True).start()
    profile = root / "tmp/gemini-isolated-browser"
    profile.mkdir(exist_ok=True)
    marker = profile / "DevToolsActivePort"
    marker.unlink(missing_ok=True)
    chrome = subprocess.Popen(
        [
            "C:/Program Files/Google/Chrome/Application/chrome.exe",
            "--headless=new",
            "--no-first-run",
            "--no-default-browser-check",
            "--user-data-dir=" + str(profile),
            "--remote-debugging-port=0",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(100):
            if marker.exists():
                break
            await asyncio.sleep(0.1)
        port = int(marker.read_text().splitlines()[0])
        pages = json.load(
            urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=5)
        )
        rows = []
        async with websockets.connect(
            pages[0]["webSocketDebuggerUrl"], max_size=15000000
        ) as ws:
            seq = 0

            async def cmd(method, params=None):
                nonlocal seq
                seq += 1
                identifier = seq
                await ws.send(
                    json.dumps(
                        {"id": identifier, "method": method, "params": params or {}}
                    )
                )
                while True:
                    event = json.loads(await ws.recv())
                    if event.get("id") == identifier:
                        if "error" in event:
                            raise RuntimeError(method + " failed")
                        return event.get("result", {})

            await cmd(
                "Page.navigate", {"url": "http://127.0.0.1:" + str(server.server_port)}
            )
            for _ in range(80):
                ready = await cmd(
                    "Runtime.evaluate",
                    {
                        "expression": "!!document.querySelector('header select')",
                        "returnByValue": True,
                    },
                )
                if ready["result"].get("value"):
                    break
                await asyncio.sleep(0.1)
            await cmd(
                "Runtime.evaluate",
                {
                    "expression": "document.querySelectorAll('nav button')[3].click();setTimeout(()=>document.querySelectorAll('details').forEach(x=>x.open=true),50)"
                },
            )
            await asyncio.sleep(0.3)
            for width in (390, 768, 1280):
                await cmd(
                    "Emulation.setDeviceMetricsOverride",
                    {
                        "width": width,
                        "height": 1000,
                        "deviceScaleFactor": 1,
                        "mobile": width < 500,
                    },
                )
                for language in ("en", "fr"):
                    await cmd(
                        "Runtime.evaluate",
                        {
                            "expression": "var s=document.querySelector('header select');s.value='"
                            + language
                            + "';s.dispatchEvent(new Event('change',{bubbles:true}));"
                        },
                    )
                    await asyncio.sleep(0.15)
                    raw = await cmd(
                        "Runtime.evaluate",
                        {
                            "expression": "JSON.stringify({language:document.documentElement.lang,width:innerWidth,overflow:document.documentElement.scrollWidth>innerWidth,liveSelected:document.body.innerText.includes('Gemini Live') && !document.querySelector('option[value=\"local\"]') && !document.querySelector('option[value=\"browser\"]'),blockedShown:document.body.innerText.includes('GEMINI_FREE_ELIGIBILITY_NOT_VERIFIED'),customKeyboard:document.body.innerText.includes('CUSTOM KEYBOARD')})",
                            "returnByValue": True,
                        },
                    )
                    row = json.loads(raw["result"]["value"])
                    print(json.dumps(row), flush=True)
                    assert (
                        not row["overflow"]
                        and row["liveSelected"]
                        and row["blockedShown"]
                    )
                    rows.append(row)
            shot = await cmd("Page.captureScreenshot", {"format": "png"})
            (root / "evidence/screenshots/gemini-restoration-settings.png").write_bytes(
                base64.b64decode(shot["data"])
            )
            report = {
                "status": "PASS",
                "scope": "actual Chrome signed-out AI preferences render with authored blocked configuration fixture; not real authentication microphone or provider",
                "checks": rows,
                "physical_android": "NOT TESTED",
            }
            (root / "evidence/test-results/gemini-browser.json").write_text(
                json.dumps(report, indent=2), encoding="utf-8"
            )
            print(json.dumps(report))
            try:
                await cmd("Browser.close")
            except Exception:
                pass
    finally:
        server.shutdown()
        server.server_close()
        try:
            chrome.wait(5)
        except subprocess.TimeoutExpired:
            chrome.terminate()
            chrome.wait(5)


asyncio.run(main())
