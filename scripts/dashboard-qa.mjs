import { checkPrivateViews } from "./dashboard-fixtures.mjs";
import { createServer } from "node:http";
import fs from "node:fs/promises";
import path from "node:path";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import worker from "../dashboard/deploy/cloudflare-worker.mjs";
const require = createRequire(import.meta.url);
const tool = process.env.WOL_QA_MODULES || "../tmp/ui-tools/node_modules";
const { chromium } = require(tool + "/playwright-core");
const AxeBuilder = require(tool + "/@axe-core/playwright").default;
const dest = "evidence/dashboard";
await fs.mkdir(dest, { recursive: true });
const site = process.argv[2];
let server;
if (!site) {
  server = createServer(async (req, res) => {
    try {
      if (req.url.startsWith("/api/")) {
        const r = await worker.fetch(
          new Request("http://localhost" + req.url),
          {
            PRODUCTION_SUPABASE_URL: process.env.WOL_QA_PUBLIC_URL,
            PRODUCTION_PUBLISHABLE_KEY: process.env.WOL_QA_PUBLIC_KEY,
          },
        );
        res.writeHead(r.status, { "Content-Type": "application/json" });
        res.end(await r.text());
        return;
      }
      const name = path.resolve(
        "dist",
        "." + (req.url === "/" ? "/index.html" : req.url),
      );
      if (!name.startsWith(path.resolve("dist") + path.sep)) throw Error();
      const mime = {
        ".html": "text/html",
        ".css": "text/css",
        ".js": "text/javascript",
        ".png": "image/png",
        ".webmanifest": "application/manifest+json",
      };
      res.writeHead(200, {
        "Content-Type": mime[path.extname(name)] || "text/plain",
      });
      res.end(await fs.readFile(name));
    } catch {
      res.end();
    }
  });
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
}
const origin = site || `http://127.0.0.1:${server.address().port}`;
const browser = await chromium.launch({
  executablePath: process.env.WOL_CHROME,
});
try {
  const ctx = await browser.newContext({ reducedMotion: "reduce" });
  const p = await ctx.newPage();
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  for (const [label, width, height] of [
    ["desktop", 1440, 960],
    ["tablet", 820, 1180],
    ["mobile", 390, 844],
    ["small", 320, 650],
    ["4k", 3840, 2160],
  ]) {
    await p.setViewportSize({ width, height });
    await p.goto(origin);
    await p.locator("h1").waitFor();
    await p
      .getByRole("combobox", { name: "Language / Langue" })
      .selectOption("en");
    for (let i = 0; i < 6; i++) {
      await p.locator("nav button").nth(i).click();
      assert.equal(
        await p.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
        true,
        `${label} view ${i} overflow`,
      );
      if (label === "desktop") {
        const result = await new AxeBuilder({ page: p })
          .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
          .analyze();
        assert.deepEqual(
          result.violations.map((v) => v.id),
          [],
          `axe view ${i}`,
        );
      }
      if (label === "desktop" && i === 1)
        await p.screenshot({ path: `${dest}/live-standby.png` });
      if (i === 0 && ["desktop", "mobile", "tablet"].includes(label))
        await p.screenshot({ path: `${dest}/${label}.png` });
    }
    await p
      .getByRole("combobox", { name: "Language / Langue" })
      .selectOption("fr");
    await p.locator("nav button").first().click();
    assert.equal(await p.locator("h1").innerText(), "Vue d’ensemble");
    assert.ok(
      await p.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    );
    console.log(label, "EN/FR and six views pass");
  }
  await p.reload();
  await p.keyboard.press("Tab");
  assert.equal(await p.locator(":focus").getAttribute("class"), "skip");
  assert.deepEqual(errors, []);
  console.log("axe checks, skip link and runtime exceptions: pass");
  const cdp = await ctx.newCDPSession(p);
  await cdp.send("Network.enable");
  await cdp.send("Network.setCacheDisabled", { cacheDisabled: true });
  await cdp.send("Network.emulateNetworkConditions", {
    offline: false,
    latency: 150,
    downloadThroughput: 200000,
    uploadThroughput: 100000,
  });
  await p.reload();
  await p.locator("h1").waitFor();
  const elapsed = await p.evaluate(
    () => performance.getEntriesByType("navigation")[0].loadEventEnd,
  );
  assert.ok(elapsed > 0);
  console.log(
    "One throttled loopback/browser page load (ms):",
    Math.round(elapsed),
  );
  await cdp.detach();
  if (!site) await checkPrivateViews(p, origin, assert);
} finally {
  await browser.close();
  server?.close();
}
