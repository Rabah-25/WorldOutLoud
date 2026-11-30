# Dashboard architecture

The React dashboard is a single application shell with six direct routes. The paths after `/#/` are handled in the browser so reloading or opening a bookmarked page works with the existing FastAPI static mount and Cloudflare assets setup.

| Route | Page |
| --- | --- |
| `/#/overview` | System overview and sign-in |
| `/#/live-vision` | Browser camera, Quest viewer, decoder counters and depth |
| `/#/visual-memory` | Private observations, session filters and deletion |
| `/#/assistant` | Typed questions and Gemini Live conversation |
| `/#/history` | Saved questions, answers and evidence counts |
| `/#/settings` | Account, display preferences and camera/speech shortcuts |

```text
web/
  main.jsx                     React entry point
  app/                         Composition and hash routes
  layouts/                     Persistent workspace shell
  pages/                       The six independent page components
  components/                  Sidebar, shared graphics, observations, account panel
  hooks/                       Session state and effects
  services/api.js              Authenticated JSON and binary requests
  i18n/translations.js          Shared English/French labels and navigation copy
  auth.js, rtc.js              Auth and WebRTC transports
  gemini-live.js, audio.js      Voice transport and PCM
  pcm-worklet.js               Browser microphone processing
  viewer-recovery.js           Bounded viewer retry logic
  pipeline-status.js           Dashboard metric interpretation
  detection-source.js          Detection source labels
  style.css                    Existing shared styling
```

The application owns authentication, data, camera and voice hooks. Page components render their state and request actions. The layout renders a single Live Vision section with a persistent video element. The route toggles that section's visibility. Navigation preserves its peer, track, video source and retry state, as well as active voice sessions. Camera Stop releases video resources. The Assistant's Stop and microphone-consent control release voice. Sign-out invalidates both and clears private observations, conversation results and pending requests. Revoking image consent cancels a conversation or question that could still be using the previous permission.

The existing `AuthSession` owns the memory-only tokens and serialized refresh. Shared API calls check the auth generation, forward cancellation and reject late stale-session responses. Observation thumbnails use that same request path and revoke their object URLs on cleanup. Status, history and memory retain the established polling cadences. Language and display preferences are the only browser-persisted state.

The existing CSS, WebRTC signaling, Gemini Live WebSocket and PCM worklet stay in their current formats. The frontend adds no package or deployment dependency.

## Verify a local build

```powershell
npm test
npm run build -- --outDir tmp/dashboard-refactor-build
node scripts/verify-dashboard-refactor.mjs tmp/dashboard-refactor-build
```

The separate output directory keeps the running laptop backend's `dist` files intact. The browser test uses Chrome with fixture credentials, synthetic media, real loopback WebRTC peers, an actual AudioWorklet and a fixture Live WebSocket. It makes no requests to production or to Gemini. Set `CHROME_BIN` or `OPENSSL_BIN` if Chrome or OpenSSL is installed at a nonstandard location. The local fixture generates its own temporary TLS keypair.
