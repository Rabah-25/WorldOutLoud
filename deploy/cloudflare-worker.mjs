import { accountApi } from "./account-api.mjs";
import { questEndpoint } from "./quest-discovery.mjs";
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
      const active = questEndpoint(env);
      if (url.pathname === '/api/quest/discovery') {
        if (request.method !== 'GET') return failure('METHOD_NOT_ALLOWED', 405);
        return active ? Response.json(active, {headers:{'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}}) : failure('PRODUCTION_LAPTOP_OFFLINE');
      }
      if (!active && !env.BACKEND_ORIGIN) return await accountApi(request, env);
      let origin;
      try {
        origin = new URL(active?.backend_url || env.BACKEND_ORIGIN);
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
        (!active && origin.hostname.endsWith(".trycloudflare.com"))
      )
        return failure("BACKEND_NOT_CONFIGURED");
      const upstream = new URL(url.pathname + url.search, origin);
      const r = await fetch(new Request(upstream, request), {
        redirect: "manual",
      });
      if (r.status >= 300 && r.status < 400)
        return failure("UPSTREAM_REDIRECT_BLOCKED", 502);
      if (r.status === 101) return r; // Upgrade only; actual video still uses ICE/RTP.
      const out = new Response(r.body, r);
      out.headers.set("Cache-Control", "private, no-store");
      out.headers.set("X-Content-Type-Options", "nosniff");
      return out;
    } catch {
      return failure("BACKEND_UNAVAILABLE");
    }
  },
};
