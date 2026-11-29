# Single-account production Quest application

The normal release uses the existing production account and stable backend discovery. It asks for a one-time sign-in with the original Meta keyboard. Subsequent launches restore the account automatically while its device session is valid. Development and HIL builds retain their own controls.

## Private build configuration

Keep the existing Git-ignored `.env.quest-production` file local and restricted. The build validates the configured project and derives a SHA-256 fingerprint of the normalized email. It stages only that fingerprint and the public project/discovery identity. The release scan checks APK entries for the actual account values and known provider credentials. A fingerprint is an account binding and can be checked against guessed email addresses.

The pinned production project is `ggwckgaqubsxaztmgian`. The Quest checks the JWT issuer, authenticated audience, and account fingerprint after Supabase Auth issues a grant. The backend and Supabase continue verifying authentication and enforcing owner-scoped RLS.

The Quest encrypts the rotating Supabase refresh token with Android Keystore before saving it to app-private preferences. Access tokens and the initial password are used in memory. Existing older APKs that embedded a production password remain sensitive and must be kept private.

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

Launch WorldOutLoud normally. The app checks HTTPS discovery and the pinned production backend. The first launch asks for email and password using the native Meta keyboard. Confirm each field with the keyboard. Use X to retry enrollment if it was canceled or the grant was revoked. Later launches refresh the stored grant and start automatically.

After authentication, camera and microphone permission dialogs remain under normal system control. Cloud-image consent remains a separate opt-in. B stops the session and A starts it again without re-entering credentials while the device session is valid. A temporary backend failure retains the encrypted refresh grant for retry. A rejected grant requires a fresh sign-in.

## Build and acceptance

```powershell
.\.venv\Scripts\python.exe -m scripts.build_quest_release
```

Normal builds use `WORLDOUTLOUD_PRODUCTION`, ARM64/IL2CPP and non-development player options. `--hil` uses the distinct hardware-test mode. The build generates a separate temporary scene from the pinned official sample and preserves the saved scene and previous APKs. Per-APK JSON receipts record source hashes, package, signer and artifact SHA-256.

Successful compilation, actual normal-app launch/authentication, real camera capture,
decoded viewer video and calibrated distance accuracy are distinct acceptance gates.
See the dated production acceptance report for the actual results; this document alone
does not claim any physical test passed.
