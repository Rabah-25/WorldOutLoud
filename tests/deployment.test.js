import test from "node:test";
import assert from "node:assert/strict";
import worker from "../dashboard/deploy/cloudflare-worker.mjs";

test("static dashboard uses only compiled assets", async () => {
  const response = await worker.fetch(
    new Request("https://dashboard.example.test/"),
    { ASSETS: { fetch: async () => new Response("dashboard") } },
  );
  assert.equal(await response.text(), "dashboard");
});

test("API proxy rejects missing or insecure upstream configuration", async () => {
  for (const origin of [
    "",
    "http://backend.example.test",
    "https://user:password@backend.example.test",
    "https://backend.example.test/private",
    "https://temporary.trycloudflare.com",
    "https://backend.example.test?key=x",
  ]) {
    const response = await worker.fetch(
      new Request("https://dashboard.example.test/api/status"),
      { BACKEND_ORIGIN: origin },
    );
    assert.equal(response.status, 503);
    assert.equal(response.headers.get("Cache-Control"), "no-store");
  }
});

test("API proxy preserves bearer and body but never follows upstream redirects", async (t) => {
  const original = globalThis.fetch;
  t.after(() => (globalThis.fetch = original));
  globalThis.fetch = async (request, options) => {
    assert.equal(request.url, "https://backend.example.test/api/auth/login");
    assert.equal(request.method, "POST");
    assert.equal(await request.text(), "authored-test-payload");
    assert.equal(
      request.headers.get("Authorization"),
      "Bearer authored-test-token",
    );
    assert.equal(options.redirect, "manual");
    return new Response("", {
      status: 302,
      headers: { Location: "https://unrelated.example.test/" },
    });
  };
  const response = await worker.fetch(
    new Request("https://dashboard.example.test/api/auth/login", {
      method: "POST",
      body: "authored-test-payload",
      headers: { Authorization: "Bearer authored-test-token" },
    }),
    { BACKEND_ORIGIN: "https://backend.example.test" },
  );
  assert.equal(response.status, 502);
});

test("upstream connection failure reveals no URL or credential", async (t) => {
  const original = globalThis.fetch;
  t.after(() => (globalThis.fetch = original));
  globalThis.fetch = async () => {
    throw new Error("private upstream diagnostics");
  };
  const response = await worker.fetch(
    new Request("https://dashboard.example.test/api/status"),
    { BACKEND_ORIGIN: "https://backend.example.test" },
  );
  assert.equal(response.status, 503);
  assert.deepEqual(await response.json(), { detail: "BACKEND_UNAVAILABLE" });
});
