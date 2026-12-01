import assert from "node:assert/strict";
import test from "node:test";
import { observationPath, readRoute } from "../dashboard/src/app/router.js";
import { createApi } from "../dashboard/src/services/api.js";

test("all dashboard hashes resolve, including legacy observation anchors", () => {
  const routes = ["overview", "live-vision", "visual-memory", "assistant", "history", "settings"];
  for (const [page, name] of routes.entries())
    assert.deepEqual(readRoute("/" + name), { page, observation: null });
  for (const anchor of [observationPath("sample"), "/observation-sample"])
    assert.deepEqual(readRoute(anchor), { page: 2, observation: "observation-sample" });
  assert.deepEqual(readRoute("/unknown"), { page: 0, observation: null });
  assert.equal(observationPath("a/b #"), "/visual-memory/observation-a%2Fb%20%23");
  assert.deepEqual(readRoute(observationPath("a/b #")), { page: 2, observation: "observation-a/b #" });
});

test("protected JSON and images use the current token and forward cancellation", async () => {
  const controller = new AbortController();
  const paths = [];
  const auth = { generation: 0, accessToken: async () => "fixture-token" };
  const api = createApi(auth, async (path, options) => {
    paths.push(path);
    assert.equal(options.headers.Authorization, "Bearer fixture-token");
    assert.equal(options.signal, controller.signal);
    return path.endsWith("/image")
      ? new Response("image-bytes", { headers: { "Content-Type": "image/jpeg" } })
      : Response.json({ ok: true });
  });
  assert.deepEqual(await api.request("/status", { signal: controller.signal }), { ok: true });
  assert.equal((await api.image("fixture", controller.signal)).type, "image/jpeg");
  assert.deepEqual(paths, ["/api/status", "/api/observations/fixture/image"]);
  controller.abort();
  await assert.rejects(api.request("/status", { signal: controller.signal }), { name: "AbortError" });
  assert.equal(paths.length, 2);
});

test("an API response from a previous auth generation is rejected", async () => {
  const auth = { generation: 0, accessToken: async () => "fixture-token" };
  const api = createApi(auth, async () => {
    auth.generation++;
    return Response.json({ private: true });
  });
  await assert.rejects(api.request("/status"), /AUTH_SESSION_CHANGED/);
});

test("HTTP errors keep the existing status and detail format", async () => {
  const auth = { generation: 0, accessToken: async () => "fixture-token" };
  const api = createApi(auth, async () => Response.json({ detail: "No live camera" }, { status: 409 }));
  await assert.rejects(api.request("/rtc?fixture=1"), /\/api\/rtc: HTTP 409.*No live camera/);
});
