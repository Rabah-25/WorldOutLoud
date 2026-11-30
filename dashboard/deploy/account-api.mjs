// Limited production reads while the Python processing server has no permanent origin.
const uuid = /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i;
const headers = {
  "Cache-Control": "no-store",
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "no-referrer",
};
const json = (data, status = 200) => Response.json(data, { status, headers });
const error = (detail, status) => json({ detail }, status);
export async function accountApi(req, env) {
  const url = new URL(req.url),
    path = url.pathname;
  const configured =
    /^https:\/\/[a-z0-9]+\.supabase\.co$/.test(
      env.PRODUCTION_SUPABASE_URL || "",
    ) && /^sb_publishable_/.test(env.PRODUCTION_PUBLISHABLE_KEY || "");
  if (path === "/api/config" && req.method === "GET")
    return json({
      deployment_environment: "production",
      supabase_configured: configured,
      read_only: true,
      processing_available: false,
      search_mode: "postgres_full_text",
      semantic_search: false,
    });
  if (!configured) return error("BACKEND_NOT_CONFIGURED", 503);
  const provider = (suffix, init = {}) =>
    fetch(env.PRODUCTION_SUPABASE_URL + suffix, {
      ...init,
      redirect: "manual",
      headers: {
        apikey: env.PRODUCTION_PUBLISHABLE_KEY,
        "Content-Type": "application/json",
        ...init.headers,
      },
    });
  const auth = /^\/api\/auth\/(login|refresh)$/.exec(path);
  if (auth && req.method === "POST") {
    if (!req.headers.get("Content-Type")?.startsWith("application/json"))
      return error("JSON_REQUIRED", 415);
    const b = await req.json().catch(() => null);
    const login = auth[1] === "login";
    if (
      login
        ? !(
            typeof b?.email === "string" &&
            b.email.length <= 254 &&
            typeof b.password === "string" &&
            b.password.length > 0 &&
            b.password.length <= 256
          )
        : !(
            typeof b?.refresh_token === "string" &&
            b.refresh_token.length > 0 &&
            b.refresh_token.length <= 4096
          )
    )
      return error("INVALID_REQUEST", 422);
    const r = await provider(
      "/auth/v1/token?grant_type=" + (login ? "password" : "refresh_token"),
      {
        method: "POST",
        body: JSON.stringify(
          login
            ? { email: b.email, password: b.password }
            : { refresh_token: b.refresh_token },
        ),
      },
    );
    if (!r.ok)
      return [400, 401].includes(r.status)
        ? error("AUTH_CREDENTIALS_REJECTED", 401)
        : error("AUTH_PROVIDER_UNAVAILABLE", r.status === 429 ? 429 : 503);
    const { access_token, refresh_token, expires_in, token_type } =
      await r.json();
    return json({ access_token, refresh_token, expires_in, token_type });
  }
  const image = /^\/api\/observations\/([^/]+)\/image$/.exec(path);
  const logout = path === "/api/auth/logout" && req.method === "POST";
  if (
    !logout &&
    !(
      req.method === "GET" &&
      (path === "/api/observations" ||
        path === "/api/questions" ||
        (image && uuid.test(image[1])))
    )
  )
    return error("PROCESSING_SERVER_OFFLINE", 503);
  const bearer = req.headers.get("Authorization");
  if (!/^Bearer \S+$/.test(bearer || "")) return error("AUTH_REQUIRED", 401);
  const h = { Authorization: bearer };
  const user = await provider("/auth/v1/user", { headers: h });
  if (!user.ok)
    return error(
      "AUTH_SESSION_UNAVAILABLE",
      user.status === 401 || user.status === 403 ? 401 : 503,
    );
  const { id } = await user.json();
  if (!uuid.test(id)) return error("AUTH_SESSION_INVALID", 401);
  let r;
  if (logout)
    r = await provider("/auth/v1/logout?scope=local", {
      method: "POST",
      headers: h,
    });
  else if (image) {
    // This Worker cannot sanitize legacy images or attest a client-supplied processing marker.
    return error("PRIVACY_PROCESSOR_REQUIRED", 503);
  } else if (path === "/api/questions")
    r = await provider(
      "/rest/v1/questions?select=*,evidence:answer_evidence(observation_id)&order=timestamp.desc&limit=50",
      { headers: h },
    );
  else {
    const q = url.searchParams;
    if (q.has("session_id")) return error("SESSION_PROCESSOR_REQUIRED", 503);
    const args = {
      p_query: q.get("q") || "",
      p_label: q.get("label") || "",
      p_since: q.get("since"),
      p_until: q.get("until"),
      p_limit: 50,
    };
    if (
      args.p_query.length > 500 ||
      args.p_label.length > 80 ||
      [args.p_since, args.p_until].some(
        (v) => v !== null && !Number.isFinite(Date.parse(v)),
      )
    )
      return error("INVALID_FILTER", 422);
    r = await provider("/rest/v1/rpc/search_observations", {
      method: "POST",
      headers: h,
      body: JSON.stringify(args),
    });
  }
  if (!r.ok) return error("PRIVATE_REQUEST_FAILED", r.status);
  if (logout) return json({ signed_out: true });
  return new Response(r.body, {
    headers: {
      ...headers,
      "Content-Type": image ? "image/jpeg" : "application/json",
    },
  });
}
