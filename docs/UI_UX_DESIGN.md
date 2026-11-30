# Dashboard design

WorldOutLoud has six destinations. Overview explains what is connected; Live vision separates a local camera preview, actual playback and a missing publisher; Visual memory searches private observations; AI assistant takes typed or spoken questions; History revisits answers; Settings holds account and accessibility preferences. The native Quest UI is independent.

The overview's line illustration represents light and sound, not a camera feed or activity graph. Unavailable metrics stay unavailable. The large 16:9 monitor needs an actual media event before it can show playback. The live panel shows native distance only when supplied; stored OCR and historical boxes belong to the associated observation, not the current video. The generated linework and icons are local SVG, with no external font, tracker or UI library.

`dashboard/src/workspace.jsx` contains navigation labels, shared metric cards and artwork. `dashboard/src/style.css` defines colors, typography, spacing, radii, focus rings, motion duration and breakpoints. Navigation becomes three columns on small screens. EN/FR, larger text and high contrast persist locally; passwords, access tokens, private images and microphone consent do not. The UI offers a skip link, heading focus after navigation, native labeled inputs, reduced motion and a native modal with Escape dismissal. Deletion requires confirmation and is disabled in read-only production memory mode.

The dashboard renders only returned evidence. No session grouping, face blurring, expired-record recovery or scene-aligned live boxes is asserted without corresponding backend evidence. On an offline processing server, historical keyword search can still work, and the UI explains why semantic search, capture and voice are unavailable.
