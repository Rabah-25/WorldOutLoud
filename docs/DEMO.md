# Live demonstration checklist

1. Use an authorized Supabase Free test project, applied migrations and two Auth users.
   Sign in as the same owner on publisher/viewer; use the second user to test isolation.
2. Show status truthfully, including disabled cloud/detector capabilities.
3. Publish a consented phone/browser camera stream. Use a second authorized viewer.
4. Show a moving handwritten card to establish that video is live, not a still image.
5. Present a sharp English sign, a French sign, a duplicate, a blurred card and a dark
   scene. Refresh timeline and explain what was selected and why.
6. Ask a current scene question, then search a known earlier sign. Show evidence IDs.
7. Ask about an unseen object. Demonstrate uncertainty, not an invented response.
8. Test English/French dictation/TTS if the browser supports them; show typed fallback.
9. Delete an observation: show 202 deleting and immediate private access rejection,
   then verify Storage bytes AND metadata are removed after the cleanup grace/worker cycle.
   Explain that no persistent local copy or fallback is made.
10. Stop camera and show tracks stop. Test unauthorized API access.
11. Present Quest hardware only after a real successful build/device trial. Never
    substitute the laptop camera as evidence that Quest passthrough/depth works.

Physical phone, Quest, speech provider and cloud results require fresh recordings.

## Current startup

Use backend port8001 (port8000 conflicts on this machine); Vite proxies /api to8001.
Follow FINAL_INTEGRATION.md for installed local YOLO/OCR and MOBILE.md for USB/PWA.
For the submitted evidence, show local actual OCR/embedding experiments separately
from authenticated live streaming. The additive pgvector migration is approved and applied; owner-token
write/isolation validation remains pending. Do not demonstrate deletion against valuable existing observations.
