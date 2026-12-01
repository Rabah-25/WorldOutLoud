# Dashboard architecture

The React dashboard runs inside React Router's declarative `HashRouter`. The
fragment identifies one of the six pages and stays in the browser, so a bookmark
or reload uses the same FastAPI or Cloudflare HTML entry point.
[React Router HashRouter](https://reactrouter.com/api/declarative-routers/HashRouter)

| Route | Page |
| --- | --- |
| `/#/overview` | System overview and sign-in |
| `/#/live-vision` | Browser camera, Quest viewer, decoder counters and depth |
| `/#/visual-memory` | Private observations, session filters and deletion |
| `/#/assistant` | Typed questions and Gemini Live conversation |
| `/#/history` | Saved questions, answers and evidence counts |
| `/#/settings` | Account, display preferences and camera/speech shortcuts |

```text
dashboard/src/
  main.jsx                     React entry point
  App.jsx                      Persistent application and session hooks
  app/router.js                Route metadata, legacy links and heading focus
  pages/                       The six independent page components
  components/                  Layout, sidebar, icon, metric, signal, observation and account panel
  hooks/                       Session state and effects
  services/                    Authenticated API, auth, WebRTC, voice, PCM and media status
  worklets/pcm-worklet.js      Browser microphone processing
  i18n/                        English/French dictionaries and shared translation access
  styles/style.css             Existing shared styling
```

The application owns authentication, data, camera and voice hooks. Page components render their state and request actions. The layout renders a single Live Vision section with a persistent video element. The route toggles that section's visibility. Navigation preserves its peer, track, video source and retry state, as well as active voice sessions. Camera Stop releases video resources. The Assistant's Stop and microphone-consent control release voice. Sign-out invalidates both and clears private observations, conversation results and pending requests. Revoking image consent cancels a conversation or question that could still be using the previous permission.

The existing `AuthSession` owns the memory-only tokens and serialized refresh. Shared API calls check the auth generation, forward cancellation and reject late stale-session responses. Observation thumbnails use that same request path and revoke their object URLs on cleanup. Status, history and memory retain the established polling cadences. Language and display preferences are the only browser-persisted state.

The router supports both `/#/visual-memory/observation-{id}` and
`/#observation-{id}`. The current router location determines page visibility.
The shell, hooks and media-sensitive pages stay mounted as the route changes.
Observation focus waits for the matching card. The skip link leaves the route
intact. Unknown routes show Overview.

The existing CSS, WebRTC signaling, Gemini Live WebSocket and PCM worklet stay
in their current formats. `react-router@7.18.7` supports the existing React and
Node runtime. The worklet is still a separate same-origin asset in the Vite build.

## Verify a local build

```powershell
npm test
npm run build
node scripts/verify-dashboard-refactor.mjs
```

Build with the laptop services stopped. The browser test serves the compiled `dist/` directory over loopback HTTPS. It uses Chrome with fixture credentials, synthetic media, real loopback WebRTC peers, an actual AudioWorklet and a fixture Live WebSocket. It makes no requests to production or to Gemini. Set `CHROME_BIN` or `OPENSSL_BIN` if Chrome or OpenSSL is installed at a nonstandard location. The local fixture generates its own temporary TLS keypair.
