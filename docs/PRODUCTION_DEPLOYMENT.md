# Production deployment

## Current production discovery update — 29 November 2026

The permanent Workers hostname below is unchanged. The normal Quest application
resolves `/api/quest/discovery` there. After enrollment on the original Meta keyboard,
the Quest restores its session with an Android Keystore-protected refresh grant.
See [production startup](QUEST_PRODUCTION_AUTOSTART.md)
and [November 30 verification](FINAL_PRODUCTION_COMPLETION_20261130.md).

An authenticated launcher publication (`QUEST_PRODUCTION_ENDPOINT`) enables the
Worker to proxy API/WebSocket traffic to the verified, expiring production laptop
tunnel. This is an explicit discovery mechanism, **not** a permanent Quick Tunnel
hostname or cloud-hosted FastAPI. No public update endpoint or new paid resource
was created. If the publication is absent/expired, the limited read-only account
adapter below remains available. The legacy BACKEND_ORIGIN configuration still
rejects temporary tunnel addresses. WebRTC media still requires an actual ICE route.

The owner authorized keeping the current live session running until they stop it.
The unchanged URL served the polished assets and actual authenticated decoded
Quest video. Source deployment version was `6fb61252-263d-450b-a93a-5049a0d8c2b5`;
subsequent authenticated discovery updates create their own Worker versions.

## Earlier deployment record

Production: https://worldoutloud-production-dashboard.all-rights-reserved.workers.dev (Workers Free confirmed by owner). Three deployments kept the hostname. Current Worker version: 3b817e15-1fde-418c-a265-aef06ba0374a, source 4ff8b3b. Public TLS and asset bytes verified; six views at five widths passed, as did the signed-out accessibility checks. Private reads reject anonymous requests (401); invalid production sign-in now returns 401 instead of 503 after the provider redirect fix. On 19 November 2026 the account owner confirmed successful sign-in on the permanent dashboard using their existing production account. FastAPI is not deployed.

## What runs where

The browser loads Vite assets from Cloudflare. The Worker handles same-origin `/api/` requests. With `BACKEND_ORIGIN` empty, its limited production adapter supports password sign-in, refresh, local-scope logout, the existing `search_observations` SQL function, private JPEG retrieval and question history. It cannot create or delete observations. Production uses only the existing publishable identity plus the requesting user's token. The adapter checks the provider's user ID before constructing an image path. RLS and Storage policies remain in Supabase. Nothing creates a database, user, bucket or policy. Passwords and tokens stay out of persistent browser storage. API responses are not cached. Static response headers are in `dashboard/public/_headers`.

Full processing still runs on the development computer: aiortc needs reachable media connections, and OpenCV, YOLO, Tesseract, speech and semantic embeddings run in Python. No authorized always-on free origin or authenticated TURN deployment was established. Do not set a temporary tunnel as production `BACKEND_ORIGIN`. Only point it to an independently verified permanent HTTPS **production** server. The proxy then forwards the existing API, including auth, to that server. HTTPS signaling alone does not carry RTP or establish reachability across NAT. The Quest should retain its existing configuration until a processing origin is verified.

## Release and rollback

1. Check the account's **Workers & Pages → Plans** or billing subscription. Confirm **Workers Free** for the same account used by Wrangler. Do not enable a subscription or purchase a domain. Public static assets have no request charge. Worker API requests on Free share the account's 100,000/day allowance and 10 ms CPU/request limit. Overflow can make APIs unavailable. See Cloudflare Workers documentation: *Platform / Limits* and *Static Assets / Billing and Limitations*.
2. From `feature/initial-build`, run `npm ci`, `npm test`, `npm run build`, and the browser and Python checks in PRODUCTION_VERIFICATION.md. Verify `wrangler whoami`. Provide the reviewed existing `.env` and separate `.env.disposable` locally. Never send these files to Wrangler or Git.
3. Set `WOL_WRANGLER` to the installed Wrangler executable. Run `.\.venv\Scripts\python.exe scripts/publish-dashboard.py`. It rebuilds from committed source, extracts exactly two non-administrative values, checks the production and test origins differ, and uses a temporary bindings file. The Worker version message contains the source SHA. Do not put a service-role/secret key in these bindings.
4. Use only the hostname **actually returned by Wrangler**. Check HTTPS, homepage, assets, security headers, `/api/config`, blocked anonymous reads, and normal sign-in with the account owner. Run `node scripts/dashboard-qa.mjs <HTTPS-origin>` signed out. A second `deploy` with the same Worker name must return the same hostname. Record both version IDs here before describing stability as verified.
5. For regression after an update: `wrangler deployments list --config wrangler.jsonc`, verify the intended previous version and bindings, then `wrangler rollback <previous-version-id> --config wrangler.jsonc`. A first release has no earlier version to restore. A frontend rollback does not revert Supabase data or policies.
