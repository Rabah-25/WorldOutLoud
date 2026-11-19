import test from "node:test";
import assert from "node:assert/strict";
import worker from "../deploy/cloudflare-worker.mjs";
const env = {
  PRODUCTION_SUPABASE_URL: "https://example.supabase.co",
  PRODUCTION_PUBLISHABLE_KEY: "sb_publishable_fixture",
};
const call = (path, init) =>
  worker.fetch(new Request("https://dashboard.test/api/" + path, init), env);
test("production config discloses capabilities only and private routes require identity", async () => {
  const conf = await (await call("config")).json();
  assert.equal(conf.processing_available, false);
  assert.equal(conf.supabase_configured, true);
  assert.equal(conf.deployment_environment, "production");
  assert.equal(JSON.stringify(conf).includes("publishable"), false);
  assert.equal((await call("observations")).status, 401);
  assert.equal((await call("rtc", { method: "POST" })).status, 503);
  assert.equal((await call("observations", { method: "DELETE" })).status, 503);
});
test("private reads use verified user, bounded RPC and publishable key", async (t) => {
  const orig = globalThis.fetch;
  t.after(() => (globalThis.fetch = orig));
  let calls = 0;
  globalThis.fetch = async (url, init) => {
    calls++;
    assert.equal(init.headers.Authorization, "Bearer fixture");
    assert.equal(init.headers.apikey, env.PRODUCTION_PUBLISHABLE_KEY);
    if (url.endsWith("/user"))
      return Response.json({ id: "00000000-0000-0000-0000-000000000001" });
    assert.ok(url.endsWith("/rpc/search_observations"));
    assert.equal(JSON.parse(init.body).p_limit, 50);
    return Response.json([]);
  };
  const r = await call("observations?q=chair", {
    headers: { Authorization: "Bearer fixture" },
  });
  assert.equal(calls, 2);
  assert.deepEqual(await r.json(), []);
  assert.match(r.headers.get("Cache-Control"), /no-store/);
});
