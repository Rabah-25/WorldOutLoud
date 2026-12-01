// Exercises the compiled dashboard in Chromium on a loopback-only HTTPS origin.
// API, JWT and Gemini messages are fixtures. Media uses two real browser WebRTC peers.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmdirSync, unlinkSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { createServer } from "node:https";
import { tmpdir } from "node:os";
import { extname, join, resolve, sep } from "node:path";
import { chromium } from "playwright-core";

const build = resolve(process.argv[2] || "dist");
const defaultOpenSSL = "C:/Program Files/Git/usr/bin/openssl.exe";
const openssl = process.env.OPENSSL_BIN || (existsSync(defaultOpenSSL) ? defaultOpenSSL : "openssl");
const certificates = mkdtempSync(join(tmpdir(), "wol-dashboard-test-"));
const key = join(certificates, "key.pem");
const cert = join(certificates, "cert.pem");
execFileSync(openssl, ["req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
  "-subj", "/CN=localhost", "-keyout", key, "-out", cert], { stdio: "ignore" });

const mime = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css",
  ".webmanifest": "application/manifest+json", ".png": "image/png" };
const staticServer = createServer({ key: readFileSync(key), cert: readFileSync(cert) }, async (request, response) => {
  const { pathname } = new URL(request.url, "https://localhost");
  const path = resolve(build, pathname === "/" ? "index.html" : "." + pathname);
  try {
    if (!path.startsWith(build + sep)) throw Error("Outside fixture root");
    const body = await readFile(path);
    response.writeHead(200, { "Content-Type": mime[extname(path)] || "application/octet-stream" });
    response.end(body);
  } catch {
    response.writeHead(404);
    response.end();
  }
});
await new Promise((resolve) => staticServer.listen(0, "127.0.0.1", resolve));
const origin = "https://127.0.0.1:" + staticServer.address().port;
const chrome = process.env.CHROME_BIN || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const routes = [
  ["overview", "Overview"], ["live-vision", "Live vision"], ["visual-memory", "Visual memory"],
  ["assistant", "AI assistant"], ["history", "History"], ["settings", "Settings"],
];
const observation = { id: "fixture", text: "Printed sign", timestamp: "2026-11-30T14:00:00Z",
  objects: [{ label: "chair", confidence: 0.9, source: "quest_yolov9t" }] };
const history = [{ id: "history", question: "What is ahead?", answer: "A chair.", timestamp: observation.timestamp,
  language: "en", evidence: ["fixture"] }];
const config = { supabase_configured: true, processing_available: true, deployment_environment: "disposable" };
const pipeline = { transport: { fps: 12 }, storage: { total_ready: 1 } };
const image = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+t+X8AAAAASUVORK5CYII=", "base64");
const errors = [];
const totals = { login: 0, refresh: 0, logout: 0, view: 0, publish: 0, deletedPeers: 0, audioPackets: 0, voiceCloses: 0, voiceOpens: 0 };
let refreshedWhileActive = false;
let activeVoice;
let browser, page;

function sendVoiceReply(socket, text) {
  socket.send(JSON.stringify({ serverContent: {
    modelTurn: { parts: [{ inlineData: { mimeType: "audio/pcm;rate=24000",
      data: Buffer.alloc(480, 1).toString("base64") } }] },
    inputTranscription: { text: "Fixture voice question" },
    outputTranscription: { text }, turnComplete: true,
  } }));
}

try {
  browser = await chromium.launch({
    ...(existsSync(chrome) ? { executablePath: chrome } : {}),
    args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"],
  });
  const context = await browser.newContext({ ignoreHTTPSErrors: true });
  page = await context.newPage();
  page.setDefaultTimeout(15000);
  page.on("pageerror", (error) => errors.push(error.message));
  await page.addInitScript(() => {
    window.mediaFixture = { peers: new Map(), captures: [], incoming: 0, audioStarts: 0, clockOffset: 0 };
    const now = Date.now;
    Date.now = () => now() + window.mediaFixture.clockOffset;
    const acquire = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
    navigator.mediaDevices.getUserMedia = async (...args) => {
      const stream = await acquire(...args);
      window.mediaFixture.captures.push(stream);
      return stream;
    };
    const play = AudioBufferSourceNode.prototype.start;
    AudioBufferSourceNode.prototype.start = function (...args) {
      window.mediaFixture.audioStarts++;
      return play.apply(this, args);
    };
  });
  await context.route(origin + "/api/**", async (route) => {
    const request = route.request();
    const { pathname } = new URL(request.url());
    const json = (value, status = 200) => route.fulfill({ json: value, status });
    if (pathname === "/api/config") return json(config);
    if (pathname === "/api/auth/login") {
      totals.login++;
      return json({ access_token: "fixture-initial", refresh_token: "fixture-refresh", expires_in: 1 });
    }
    if (pathname === "/api/auth/refresh") {
      totals.refresh++;
      if (request.postDataJSON().refresh_token === "fixture-refreshed") {
        refreshedWhileActive = true;
        return json({ access_token: "fixture-rotated", refresh_token: "fixture-rotated-refresh", expires_in: 3600 });
      }
      assert.equal(request.postDataJSON().refresh_token, "fixture-refresh");
      return json({ access_token: "fixture-token", refresh_token: "fixture-refreshed", expires_in: 3600 });
    }
    const token = request.headers().authorization;
    assert.ok(token === "Bearer fixture-token" || (refreshedWhileActive && token === "Bearer fixture-rotated"), pathname);
    if (pathname === "/api/auth/logout") {
      totals.logout++;
      return json({ ok: true });
    }
    if (pathname === "/api/status")
      return json({ metrics: { received: 3, saved: 1 }, ocr: true, detector: true,
        stream: true, pipeline, quest_observation: { camera_timestamp: observation.timestamp,
          surface_ahead: { distance_m: 2.4 }, objects: [] } });
    if (pathname === "/api/observations") return json([observation]);
    if (pathname === "/api/sessions") return json([{ id: "sample-session", started_at: observation.timestamp }]);
    if (pathname === "/api/questions") return json(history);
    if (pathname === "/api/observations/fixture/image")
      return route.fulfill({ body: image, contentType: "image/png" });
    if (pathname === "/api/ask")
      return json({ answer: "A chair.", provider: "gemini", supporting_observations: [observation] });
    if (pathname === "/api/rtc/config") return json({ iceServers: [] });
    if (pathname.startsWith("/api/rtc/") && request.method() === "DELETE") {
      totals.deletedPeers++;
      await page.evaluate((id) => {
        const fixture = window.mediaFixture.peers.get(id);
        fixture?.close();
        window.mediaFixture.peers.delete(id);
      }, pathname.split("/").at(-1));
      return json({ ok: true });
    }
    if (pathname === "/api/rtc") {
      const offer = request.postDataJSON();
      totals[offer.role]++;
      if (offer.role === "view" && totals.view === 1) return json({ detail: "No live camera" }, 409);
      const id = offer.role + totals[offer.role];
      const answer = await page.evaluate(async ({ sdp, role, id }) => {
        const remote = new RTCPeerConnection({ iceServers: [] });
        const canvas = document.createElement("canvas");
        canvas.width = 320;
        canvas.height = 180;
        const draw = canvas.getContext("2d");
        let timer, stream;
        window.mediaFixture.peers.set(id, { close() {
          clearInterval(timer);
          stream?.getTracks().forEach((track) => track.stop());
          remote.close();
        } });
        remote.ontrack = () => window.mediaFixture.incoming++;
        await remote.setRemoteDescription({ type: "offer", sdp });
        if (role === "view") {
          stream = canvas.captureStream(12);
          const tx = remote.getTransceivers()[0];
          tx.direction = "sendonly";
          await tx.sender.replaceTrack(stream.getVideoTracks()[0]);
          let frame = 0;
          timer = setInterval(() => {
            draw.fillStyle = frame++ % 2 ? "#246" : "#c65";
            draw.fillRect(0, 0, 320, 180);
          }, 80);
        }
        await remote.setLocalDescription(await remote.createAnswer());
        if (remote.iceGatheringState !== "complete")
          await new Promise((resolve, reject) => {
            const timeout = setTimeout(() => reject(Error("Fixture ICE timeout")), 5000);
            remote.addEventListener("icegatheringstatechange", function changed() {
              if (remote.iceGatheringState !== "complete") return;
              clearTimeout(timeout);
              remote.removeEventListener("icegatheringstatechange", changed);
              resolve();
            });
          });
        return { type: remote.localDescription.type, sdp: remote.localDescription.sdp, peer_id: id };
      }, { ...offer, id });
      return json(answer);
    }
    throw Error("Unstubbed fixture endpoint " + pathname);
  });

  await page.routeWebSocket(origin.replace("https:", "wss:") + "/api/live", (socket) => {
    const expectedToken = refreshedWhileActive ? "fixture-rotated" : "fixture-token";
    activeVoice = socket;
    totals.voiceOpens++;
    socket.onClose(() => totals.voiceCloses++);
    socket.onMessage((raw) => {
      const message = JSON.parse(String(raw));
      if (message.token) {
        assert.equal(message.token, expectedToken);
        socket.send(JSON.stringify({ ready: true, resume_id: "fixture-resume" }));
      } else if (message.audio) {
        totals.audioPackets++;
        if (totals.audioPackets === 1) sendVoiceReply(socket, "Fixture voice reply");
      }
    });
  });

  const heading = (name) => page.getByRole("heading", { name, level: 1, exact: true });
  const navigation = (name) => page.getByRole("navigation").getByRole("button", { name, exact: true });
  const go = async (name) => { await navigation(name).click(); await heading(name).waitFor(); };
  const signIn = async () => {
    await page.getByLabel("Email", { exact: true }).fill("test@fixture.test");
    await page.getByLabel("Password", { exact: true }).fill("fixture-password");
    await page.getByRole("button", { name: "Sign in with Supabase" }).click();
    await page.getByRole("button", { name: "Sign out", exact: true }).waitFor();
  };
  const monitor = page.locator("video");
  const readyFrames = () => page.waitForFunction(() => document.querySelector("video").getVideoPlaybackQuality().totalVideoFrames > 5);
  const awaitEnded = (kind) => page.waitForFunction(
    (kind) => window.mediaFixture.captures.flatMap((stream) => stream.getTracks())
      .filter((track) => track.kind === kind).at(-1)?.readyState === "ended", kind);

  for (const [slug, name] of routes) {
    await page.goto(origin + "/#/" + slug);
    await heading(name).waitFor();
    await page.reload();
    await heading(name).waitFor();
  }
  await page.goto(origin + "/#/overview");
  await signIn();
  assert.equal(totals.refresh, 1);
  await go("Live vision");
  await page.getByRole("checkbox", { name: /I have consent/ }).check();
  await page.getByRole("button", { name: "Watch live" }).click();
  await readyFrames();
  assert.equal(totals.view, 2, "viewer should recover from the first no-camera response");
  const initialFrames = await monitor.evaluate((video) => {
    window.expectedVideo = video;
    window.expectedStream = video.srcObject;
    return video.getVideoPlaybackQuality().totalVideoFrames;
  });
  await page.getByText(/Surface ahead.*2.4/).waitFor();
  for (const [, name] of routes) await go(name);
  await page.goBack();
  await heading("History").waitFor();
  await page.goForward();
  await heading("Settings").waitFor();
  const skip = page.getByRole("link", { name: "Skip to workspace" });
  await skip.focus();
  await skip.press("Enter");
  assert.equal(await page.evaluate(() => document.activeElement.id), "workspace");
  assert.ok(page.url().endsWith("#/settings"));
  await go("Live vision");
  assert.equal(await monitor.evaluate((video) => video === window.expectedVideo && video.srcObject === window.expectedStream), true);
  await page.waitForFunction((initial) => document.querySelector("video").getVideoPlaybackQuality().totalVideoFrames > initial, initialFrames);
  assert.equal(totals.view, 2);
  await page.getByRole("button", { name: "Stop", exact: true }).click();
  await page.waitForFunction(() => document.querySelector("video").srcObject === null);

  await page.getByRole("button", { name: "Start camera" }).click();
  await page.waitForFunction(() => window.mediaFixture.incoming > 0);
  assert.equal(totals.publish, 1);
  await monitor.evaluate((video) => {
    window.expectedVideo = video;
    window.expectedStream = video.srcObject;
  });
  await go("AI assistant");
  await page.getByRole("checkbox", { name: /Allow microphone audio/ }).check();
  await page.getByRole("button", { name: "Speak question" }).click();
  await page.getByText("Fixture voice reply", { exact: true }).waitFor();
  await page.waitForFunction(() => window.mediaFixture.audioStarts > 0);
  const rotatedRequest = page.waitForRequest((request) =>
    request.url().includes("/api/") && request.headers().authorization === "Bearer fixture-rotated");
  await page.evaluate(() => { window.mediaFixture.clockOffset = 3_600_000; });
  await Promise.all([go("Visual memory"), rotatedRequest]);
  assert.equal(totals.refresh, 2);
  await page.getByRole("button", { name: "View details" }).waitFor();
  await page.getByRole("img", { name: "Printed sign" }).waitFor();
  const before = totals.audioPackets;
  for (const [, name] of routes) await go(name);
  await page.goBack();
  await heading("History").waitFor();
  await page.goForward();
  await heading("Settings").waitFor();
  for (const hash of ["#/visual-memory/observation-fixture", "#observation-fixture"]) {
    await page.evaluate((hash) => { window.location.hash = hash; }, hash);
    await heading("Visual memory").waitFor();
    await page.waitForFunction(() => document.activeElement?.id === "observation-fixture");
    assert.equal(await monitor.evaluate((video) => video === window.expectedVideo && video.srcObject === window.expectedStream), true);
  }
  assert.equal(totals.publish, 1);
  assert.equal(totals.view, 2);
  const priorPlayback = await page.evaluate(() => window.mediaFixture.audioStarts);
  sendVoiceReply(activeVoice, "Fixture reply after navigation");
  await page.waitForFunction((prior) => window.mediaFixture.audioStarts > prior, priorPlayback);
  await go("History");
  await page.getByText("What is ahead?", { exact: true }).waitFor();
  assert.equal(totals.voiceCloses, 0);
  assert.equal(totals.voiceOpens, 1);
  await go("Live vision");
  assert.equal(await monitor.evaluate((video) => video.srcObject.getVideoTracks()[0].readyState), "live");
  await page.getByRole("button", { name: "Stop", exact: true }).click();
  await awaitEnded("video");
  assert.equal(totals.voiceCloses, 0, "camera stop must leave the voice session active");
  await go("AI assistant");
  assert.ok(totals.audioPackets > before);
  await page.getByRole("checkbox", { name: /Allow microphone audio/ }).uncheck();
  await awaitEnded("audio");

  await page.getByRole("textbox", { name: "Question or search text" }).fill("What is visible?");
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  const evidence = page.getByRole("list", { name: "Supporting observations" }).getByRole("link");
  await evidence.click();
  await heading("Visual memory").waitFor();
  await page.waitForFunction(() => document.activeElement?.id === "observation-fixture");
  const memorySearch = page.getByRole("searchbox", { name: "Text or meaning" });
  await memorySearch.fill("chair");
  await Promise.all([
    page.waitForResponse((response) =>
      new URL(response.url()).searchParams.get("q") === "chair" && response.ok()),
    page.getByRole("button", { name: "Search memory" }).click(),
  ]);

  // Visit Settings with both media lifecycles active and sign out from there.
  await go("Live vision");
  await page.getByRole("button", { name: "Start camera" }).click();
  await page.waitForFunction(() => window.mediaFixture.incoming > 1);
  await go("AI assistant");
  await page.getByRole("checkbox", { name: /Allow microphone audio/ }).check();
  await page.getByRole("button", { name: "Speak question" }).click();
  await page.getByText("Listening", { exact: true }).waitFor();
  await go("Settings");
  await page.getByRole("checkbox", { name: "Larger text" }).check();
  await page.getByRole("checkbox", { name: "High contrast" }).check();
  await page.getByRole("button", { name: "Sign out", exact: true }).click();
  await page.getByRole("button", { name: "Sign in with Supabase" }).waitFor();
  await awaitEnded("video");
  await awaitEnded("audio");
  assert.equal(await monitor.evaluate((video) => video.srcObject), null);
  assert.equal(totals.logout, 1);
  await page.getByRole("combobox", { name: "Language / Langue" }).selectOption("fr");
  await heading("Réglages").waitFor();
  await page.reload();
  await heading("Réglages").waitFor();
  assert.equal(await page.locator("html").getAttribute("lang"), "fr");
  assert.equal(await page.locator(".shell").getAttribute("class"), "shell large contrast");
  assert.deepEqual(await page.evaluate(() => Object.keys(localStorage).sort()), ["wol-contrast", "wol-language", "wol-large"]);
  config.read_only = true;
  config.processing_available = false;
  await page.reload();
  await page.getByRole("combobox", { name: "Language / Langue" }).selectOption("en");
  await heading("Settings").waitFor();
  await signIn();
  await go("Visual memory");
  await page.getByRole("img", { name: "Printed sign" }).waitFor();
  assert.ok(await page.getByRole("button", { name: "Delete", exact: true }).isDisabled());
  await go("Live vision");
  assert.ok(await page.getByRole("button", { name: "Start camera", exact: true }).isDisabled());
  for (const width of [390, 1280]) {
    await page.setViewportSize({ width, height: 900 });
    for (const [slug, name] of routes) {
      await go(name);
      assert.ok(page.url().endsWith("#/" + slug));
      assert.equal(await page.getByRole("navigation").count(), 1);
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), name + " overflows at " + width);
    }
  }
  assert.deepEqual(errors, []);
  assert.ok(totals.deletedPeers >= 2);
  console.log("PASS Chromium navigation, refresh, auth, private media, playback, recovery, voice, cleanup, translations and preferences", totals);
} catch (error) {
  console.error("Browser fixture counters", totals);
  console.error("Uncaught browser errors", errors);
  console.error("Visible application alert", await page?.getByRole("alert").allTextContents());
  console.error("Voice fixture diagnostics", await page?.evaluate(() => ({
    statuses: Array.from(document.querySelectorAll('section:not([hidden]) [role="status"]'), (node) => node.textContent),
    tracks: window.mediaFixture?.captures.map((stream) => stream.getTracks().map((track) => [track.kind, track.readyState])),
    pcmResources: performance.getEntriesByType("resource").filter(entry => entry.name.includes("worklet")).map(entry => entry.name),
  })));
  throw error;
} finally {
  await browser?.close();
  await new Promise((resolve) => staticServer.close(resolve));
  unlinkSync(key);
  unlinkSync(cert);
  rmdirSync(certificates);
}
