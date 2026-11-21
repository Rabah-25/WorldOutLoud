# Backend hosting feasibility

Current implemented architecture remains laptop processing plus the existing permanent read-only Worker dashboard. The deployed production Worker was not replaced, reconfigured or connected to the disposable Supabase project. An online dashboard is not an always-on media/AI backend. No accounts, payment methods, paid services or cloud resources were created.

Measured previous full software pipeline required peak1590.92MiB RAM and197.26% single-core CPU basis; models/OCR/YOLO/speech run native Python and subprocesses, while aiortc needs reachable ICE media transport. Add the local VLM's actual measured RAM/CPU from integrated-generative-vlm.json when available. Model files and existing speech/vision assets require local disk, with bounded background work throughout a session. These are runtime requirements, not a static frontend.

| Official option researched | Relevant limits | Decision |
|---|---|---|
| Cloudflare Workers Free |128MB memory and10ms CPU/request; incompatible with this measured native pipeline | Keep frontend/account API; do not pretend it runs FastAPI/OpenCV/llama.cpp |
| Render Free web service |512MB and limited CPU; inactive services spin down; public web-service transport is HTTP, not an established UDP media host | Does not meet measured memory/always-on/media needs |
| Hugging Face CPU Basic Space |2vCPU,16GBRAM and ephemeral disk support Python/Docker, but free sleeping and documented HTTP app-port exposure do not establish public UDP/TURN or always-on service | Possible separate AI experiment, not a verified replacement for this whole backend; none deployed |
| Oracle Always Free VM |Potential native Python/UDP compatibility, but new account/card verification, available capacity and inactivity policies are external prerequisites | No authorized existing VM or guaranteed zero-spend entitlement; do not treat trial credits as permanent hosting |

Sources inspected22November2026: [Workers limits](https://developers.cloudflare.com/workers/platform/limits/), [Render free](https://render.com/docs/free), [Render compute](https://render.com/docs/compute-plans), [Spaces overview](https://huggingface.co/docs/hub/spaces-overview), [Spaces app-port configuration](https://huggingface.co/docs/hub/spaces-config-reference), [Oracle free FAQ](https://www.oracle.com/cloud/free/faq/). Public resource offers do not establish account eligibility or an authorized deployed host. The assessment is a runtime compatibility inference from documented limits and measured usage, not a deployed benchmark of these vendors.

Reliable zero-additional-cost solution: laptop-hosted isolated FastAPI with the verified temporary HTTPS launcher, model child on authenticated loopback and direct same-LAN/hotspot UDP when physically verified. The laptop must stay running. Worker production account features remain separately accessible; media/AI correctly report unavailable without a separately authorized permanent FastAPI origin. No stable24/7processing URL is claimed. A future production processor/deployment needs explicit authorization, project-identity separation and real media tests.
