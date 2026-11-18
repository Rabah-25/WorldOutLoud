# Separate authentication environments and stable HTTPS

Supabase identities are scoped to a project. A production account cannot authenticate
against the disposable project unless separately created there. Do not reset users,
copy passwords, or silently change a backend's project to address a project mismatch.

`WORLDOUTLOUD_ENVIRONMENT` labels the dashboard as disposable, production or development.
`SUPABASE_EXPECTED_PROJECT_REF` optionally pins the intended project host and fails
before contacting another project. Every backend process must have its own explicit
environment; do not rely on an ambient `.env` to select a project.

The approved production preview uses a separate loopback backend on port 8003 with
only the existing production URL and publishable key. `WORLDOUTLOUD_READ_ONLY=true`
blocks application writes, uploads, stream negotiation, speech and live WebSockets.
Normal login/refresh/logout and authenticated reads/search remain available. Cleanup
is disabled even if accidentally enabled elsewhere. The disposable process remains
separate on port 8002. No administrative key is needed by either preview.

The user confirmed production sign-in on 2026-11-18. The database was empty, so positive
production retrieval quality remains NOT-RUN. Disposable sign-in and private reads
were independently verified over HTTPS. Never use production data as test fixtures.

## Stable address preparation (not deployed)

`wrangler.jsonc` and `deploy/cloudflare-worker.mjs` prepare a named Cloudflare Workers
Free dashboard with static assets and an HTTPS API proxy. Its `BACKEND_ORIGIN` is
intentionally empty, causing API requests to fail closed with 503. The proxy forwards
the existing bearer authentication and does not follow redirects with credentials.
No user credentials or Supabase secret keys belong in Worker source or variables.

A named Worker can use a stable account-specific `workers.dev` address without buying
a domain. [Official routing documentation](https://developers.cloudflare.com/workers/configuration/routing/workers-dev/).
Static assets are free; dynamic Free requests are quota limited.
[Official limits](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/).
Confirm the account is Free and obtain deployment approval before publishing. Use a
separate disposable Worker name/configuration for tests; never silently repurpose
that origin as production. Update authentication environment labels together with
any explicitly authorized backend change.

Preparation checks: four proxy unit tests and the dashboard production build pass.
A Wrangler 4.164.0 dry run failed during npm dependency download (ECONNRESET and cache
cleanup EPERM), so actual Wrangler packaging/deployment is NOT-RUN. No Cloudflare
account configuration, subscription or permanent deployment was created.

A Worker does not run this Python backend, ONNX, Tesseract, Vosk, Piper or aiortc.
A continuously reachable backend is still required to stop depending on the laptop.
No verified permanent free compute/relay solution has been deployed. HTTPS tunneling
carries signaling, not WebRTC RTP. Existing STUN can discover public candidates but
cannot guarantee traversal of restrictive/symmetric NAT; authenticated TURN would
be needed for some networks. Do not claim cross-network Quest video from HTTPS or
unit tests. Preserve the same-network option and record actual ICE/media results.

Temporary Quick Tunnels are session-only, expire under a one-hour local guard, and
must be stopped after testing. Their URLs are not stable production deployment URLs.
