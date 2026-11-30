# Experimental camera-view announcements

Default OFF. Supported labels: chair, bottle, backpack and laptop. Messages only state a detected object in the camera view, in EN/FR. No distance, route blockage, door/stair state, identity or safe-passage assertion. These are optional research assistance, not collision avoidance or certified navigation.

backend/alerts.py requires2 distinct increasing native observation sequences, confidence>=0.8, a short confirmation gap, no duplicate sequence,30second per-category cooldown and8second global cooldown. /api/alerts additionally requires authenticated ownership, fresh actual RTP reception and NativeContext's current sample. Missing/stopped/stale video or unavailable detections produce no alert. State resets with publisher lifecycle. No synthetic production event source or shared authentication secret was introduced.

Text announcements remain available independently of voice. Audio is queued only to the owner's active Gemini Live session after opt-in. It waits for idle conversation, expires after8seconds and rechecks current detections and RTP freshness. Without verified Live access it reports GEMINI_LIVE_UNAVAILABLE; no other speech engine runs.

PASS deterministic tests: repeated/false/unsupported detections, replay/stale suppression, cooldown, language, cancellation/disabled state and shutdown reset; API rejects anonymous/no-live requests. Physical alert behavior is not established by these tests. See tests/test_alerts.py and tests/audio.test.js.
