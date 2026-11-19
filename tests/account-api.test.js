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
test("password grant returns only session fields and sanitizes rejection", async (t) => {
  const original = globalThis.fetch;
  t.after(() => (globalThis.fetch = original));
  const login = () =>
    call("auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        email: "fixture@example.test",
        password: "authored-test",
      }),
    });
  globalThis.fetch = async (url, opts) => {
    assert.equal(
      url,
      "https://example.supabase.co/auth/v1/token?grant_type=password",
    );
    assert.equal(opts.redirect, "manual");
    assert.equal(opts.headers.apikey, env.PRODUCTION_PUBLISHABLE_KEY);
    return Response.json({
      access_token: "fixture",
      refresh_token: "fixture",
      expires_in: 3600,
      token_type: "bearer",
      user: { private: "fixture" },
    });
  };
  assert.deepEqual(Object.keys(await (await login()).json()).sort(), [
    "access_token",
    "expires_in",
    "refresh_token",
    "token_type",
  ]);
  globalThis.fetch = async () =>
    Response.json({ message: "private provider detail" }, { status: 400 });
  const denied = await login();
  assert.equal(denied.status, 401);
  assert.deepEqual(await denied.json(), {
    detail: "AUTH_CREDENTIALS_REJECTED",
  });
});
test("image lookup derives its path from the verified identity, never a query parameter", async (t) => {
  const original = globalThis.fetch;
  t.after(() => (globalThis.fetch = original));
  const image = "00000000-0000-0000-0000-000000000002";
  const owner = "00000000-0000-0000-0000-000000000001";
  globalThis.fetch = async (url) => {
    if (url.endsWith("/user")) return Response.json({ id: owner });
    assert.equal(
      url,
      `https://example.supabase.co/storage/v1/object/authenticated/observations/${owner}/${image}.jpg`,
    );
    return new Response(new Uint8Array([1]));
  };
  const r = await call("observations/" + image + "/image?owner=other", {
    headers: { Authorization: "Bearer fixture" },
  });
  assert.equal(r.status, 200);
  assert.equal(r.headers.get("Content-Type"), "image/jpeg");
});
