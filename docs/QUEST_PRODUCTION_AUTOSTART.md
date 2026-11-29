# Single-account production Quest application

The owner explicitly selected an embedded account for the private presentation APK.
This supersedes the earlier X/email/password workflow for **normal production builds**.
Development and HIL builds retain their separate controls and never package this account.

## Private build configuration

Copy `.env.quest-production.example` to `.env.quest-production` locally. Its email and
password must identify the existing ordinary production account. The owner authorized
using the same values as the existing `.env.hardware-test`; the populated build file is
Git-ignored and restricted to the current Windows account. Never paste its values in
chat, commits, build arguments or diagnostic logs.

The verified project is `ggwckgaqubsxaztmgian`, host
`ggwckgaqubsxaztmgian.supabase.co`. The build rejects any other `.env` project.
Only email/password and the public project/discovery identity are packaged. There is
no service-role, Supabase secret key, Gemini key or Cloudflare credential in the APK.
The temporary Unity resource is removed from the source folder after the build,
including on failure. APKs remain ignored and must not be published with the PR.

**The email/password are extractable from the APK.** Device storage and compilation
do not make them secret. Anyone obtaining this APK can potentially sign in as that
account and access its private observations under its existing permissions. Keep this
APK private. Its real JWT role was verified as `authenticated`; existing owner-scoped
RLS remains authoritative. No account privileges or production policies were changed.
If the APK/account is exposed, the owner must rotate the password normally and rebuild;
the application cannot revoke a leaked embedded password by itself.

## Stable discovery, laptop backend

The APK contains this stable URL, not a temporary tunnel address:

`https://worldoutloud-production-dashboard.all-rights-reserved.workers.dev/api/quest/discovery`

No usable named-tunnel configuration was found locally. The existing Workers Free
deployment serves an expiring public identity document for the current laptop tunnel.
There is **no public write endpoint**. The launcher publishes it with the existing
Cloudflare OAuth session using documented `wrangler secret put`. It contains only the
HTTPS origin, backend instance, production project and expiration. Credentials are
not published. No domain purchase, paid plan, KV database or hosted FastAPI is used.

Run from the project directory:

```powershell
.\scripts\start-worldoutloud-live.ps1 -Port 8004
```

The launcher verifies the actual backend/project/private API gates before publication.
It uses the existing authenticated Wrangler installation/cache; `WOL_WRANGLER` can
select an already installed executable. Missing deployment authentication is reported
as a discovery-publication failure, never a test/backend fallback.
Discovery lasts 12 hours and is renewed by the running launcher. On normal shutdown,
the owned publication is cleared. The Worker rejects expired/invalid documents. While
valid it proxies API/WebSocket requests to the same laptop, so the permanent dashboard
can use live services. Without an active publication it retains its limited production
account/read-only adapter; that is not a running FastAPI server. A crashed launcher may
leave an unreachable document until expiration; native startup still checks the actual
backend before sending credentials and displays a reconnecting error instead of Ready.

References: [Cloudflare secrets](https://developers.cloudflare.com/workers/configuration/secrets/)
and [Workers WebSockets](https://developers.cloudflare.com/workers/runtime-apis/websockets/).
HTTPS signaling/proxying does not relay WebRTC RTP. A viable direct ICE route is still
required; cross-network TURN is not asserted.

## Startup and recovery

Launch WorldOutLoud normally. It selects production online mode, disregards any saved
test endpoint, resolves discovery, checks the production host/reference/instance,
authenticates, loads owner memory, and requests any missing permissions normally before
starting camera, detection, depth, authenticated publishing and configured Live voice.
Cloud-image consent remains separate and is not silently enabled by account sign-in.

B stops the session; A restarts through automatic authentication. There is no normal
mode selector or endpoint keyboard. Resuming a session paused by the OS retries
production startup. Sign-in/refresh failures retry with delays using the predefined
account; no replacement account/database or offline session is selected. JWT issuer
checking is an additional assertion, not a substitute for server-side verification.
The backend and Supabase still verify authentication and ownership on private requests.

Real provider errors and Free-tier limits cannot be promised never to occur. Recovery
must respect those limits. Supabase new-image capacity is separately blocked at the
current 200-row owner reservation cap; all existing records are preserved.

## Build and acceptance

```powershell
.\.venv\Scripts\python.exe -m scripts.build_quest_release
```

Normal builds use `WORLDOUTLOUD_PRODUCTION`, ARM64/IL2CPP and non-development player
options. `--hil` instead uses `WORLDOUTLOUD_HIL` without the embedded account. Old APKs
are never overwritten. Per-APK JSON receipts record source hashes, package, signer,
artifact SHA-256 and the intentional account-embedding exception to the secret scan.
The ordinary source/web secret scan has no such exception.

Successful compilation, actual normal-app launch/authentication, real camera capture,
decoded viewer video and calibrated distance accuracy are distinct acceptance gates.
See the dated production acceptance report for the actual results; this document alone
does not claim any physical test passed.
