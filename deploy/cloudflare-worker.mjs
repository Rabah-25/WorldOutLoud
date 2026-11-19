import { accountApi } from "./account-api.mjs";
const failure = (detail, status = 503) =>
  Response.json(
    { detail },
    { status, headers: { "Cache-Control": "no-store" } },
  );
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (!url.pathname.startsWith("/api/")) return env.ASSETS.fetch(request);
    try {
      if (!env.BACKEND_ORIGIN) return await accountApi(request, env);
      let origin;
      try {
        origin = new URL(env.BACKEND_ORIGIN);
      } catch {
        return failure("BACKEND_NOT_CONFIGURED");
      }
      if (
        origin.protocol !== "https:" ||
        origin.username ||
        origin.password ||
        origin.pathname !== "/" ||
        origin.search ||
        origin.hash ||
        origin.hostname.endsWith(".trycloudflare.com")
      )
        return failure("BACKEND_NOT_CONFIGURED");
      const upstream = new URL(url.pathname + url.search, origin);
      const r = await fetch(new Request(upstream, request), {
        redirect: "manual",
      });
      if (r.status >= 300 && r.status < 400)
        return failure("UPSTREAM_REDIRECT_BLOCKED", 502);
      const out = new Response(r.body, r);
      out.headers.set("Cache-Control", "private, no-store");
      out.headers.set("X-Content-Type-Options", "nosniff");
      return out;
    } catch {
      return failure("BACKEND_UNAVAILABLE");
    }
  },
};
