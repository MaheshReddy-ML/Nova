# NOVA Standalone release audit

This audit covers the Python 3.12 console, SQLite and workspace state, agent routing, public research, delivery approvals, and the separate voice bridge. It assumes one trusted OS account per NOVA instance. The FastAPI console binds to loopback. Treat remote console access and shared machines as different deployment models requiring separate authentication and data isolation.

## Architecture and trust boundaries

```mermaid
flowchart LR
  O["Owner browser and CLI"] --> A["NOVA console and agent"]
  A --> D["SQLite and workspace"]
  A --> R["Public research"]
  A --> M["Inference and speech providers"]
  A --> E["Approved email and notifications"]
  A --> B["Loopback bridge control"]
  B --> V["Authenticated call page"]
  B --> N["ntfy notification"]
  P["Owner phone"] --> V
```

| Boundary | Data and controls | Evidence |
| --- | --- | --- |
| Console and CLI | Text, audio, workspace records and state changes. Loopback bind, allowed hosts, same-origin WebSockets and a custom mutation header. The local OS account is the identity boundary. | [`nova/app.py`](../nova/app.py), [`nova/config.py`](../nova/config.py), [`nova/cli.py`](../nova/cli.py) |
| Agent and task dispatcher | Model tool calls and data from public sources enter the agent. Missions checkpoint to SQLite. Source retrieval and execution have separate limits. Drafting and delivery follow distinct application paths. | [`nova/agent.py`](../nova/agent.py), [`nova/runtime.py`](../nova/runtime.py), [`nova/store.py`](../nova/store.py) |
| Research and providers | Website URLs, search queries, provider tokens and documents derived from research. Public page and image fetches pin validated global addresses and check redirects and robots policy. Model and fixed-provider API traffic go to their configured services. | [`nova/research.py`](../nova/research.py), [`nova/research_wikidata.py`](../nova/research_wikidata.py), [`nova/gateway.py`](../nova/gateway.py) |
| Workspace and skill library | Drafts, profiles, transcripts, previews and provenance can contain private data. Preview routes and document readers validate paths. The standalone skill registry checks pinned hashes and serves reviewed text. | [`nova/app.py`](../nova/app.py), [`nova/toolkit.py`](../nova/toolkit.py), [`nova/skills/registry.py`](../nova/skills/registry.py) |
| Delivery and phone review | SMTP and Telegram dispatch require a matching review or an explicit owner request. Bridge control accepts one active call, and the public call UI requires an owner login. ntfy receives a generic ring notification, the call URL and any preview link. | [`nova/outreach.py`](../nova/outreach.py), [`nova/notifications.py`](../nova/notifications.py), [`voice_bridge/control.py`](../voice_bridge/control.py), [`voice_bridge/voice_bridge.py`](../voice_bridge/voice_bridge.py) |

Protect provider credentials, SMTP access, workspace records, call feedback, source citations, and operator time. Relevant inputs include untrusted websites and provider responses, browser requests, model-generated tools and peer clients that can reach the call page. An operator with access to the local OS account can already read these files or use local credentials.

## Findings and controls

| ID | Finding | Change and verification | Remaining risk |
| --- | --- | --- | --- |
| ST-01 | Slow page responses could retain the research lock beyond the HTTPX inactivity timeout. Openverse originally buffered its response before checking its size. | Public page requests have a whole-operation deadline after address resolution. Page, image and Openverse reads test byte bounds during streaming. Local regressions verify lock release and early response termination. [HTTPX timeout behavior](https://www.python-httpx.org/advanced/timeouts/) | The wider provider inventory still needs per-integration streaming and total-time review. Egress policy should independently block private destinations for hosted deployments. |
| ST-02 | Bridge control lacked browser request guards, request and job bounds, and a distinction between an unavailable bridge and an active call. | The control API validates hosts, rejects browser-origin requests, validates local call payloads, bounds the active job and history, and protects transcript routes. NOVA passes the local guard header and reports a busy bridge separately. | Other processes under the same OS account can access loopback. Transcript retention is in memory on the bridge and persists in NOVA when its watcher records completed feedback. |
| ST-03 | A public tunnel exposed an unauthenticated call page. The tunnel startup deadline also depended on the child emitting a log line. | Loopback is the default. Public startup requires patched dependencies and an owner password before starting the tunnel. Disabled automatic sharing, request monitoring and default Gradio analytics. Tunnel startup now enforces an independent deadline and reaps failed children. [Gradio authentication](https://gradio.app/guides/sharing-your-app#authentication) | The public bridge is blocked by the current FastRTC dependency constraints. The real phone-to-tunnel connection remains unverified. |
| ST-04 | Owner email and call intent checks also matched discussion, negation and generic references. | The agent requires a direct owner instruction before invoking email or call tools. Positive requests and rejected examples run through the real agent dispatch with local stubs. | The supported wording is deliberately narrower. Source text can still influence summaries and draft content. The owner must review evidence and consequential actions. |
| ST-05 | Research data, model responses and workspace artifacts cross different trust boundaries. | Public-target checks, rooted paths, parameterized store queries, template escaping, preview content policies and hashed skill revisions were traced in source. Browser acceptance used a fresh temporary SQLite workspace. | A complete dependency and provenance audit remains part of the release gate. A model may repeat misleading source content even when the source URL is real. A single-owner workspace provides no tenant isolation. |

The default wake word uses Moonshine. Alternative openWakeWord pretrained models carry noncommercial terms. Keep the existing MIT license and bundled component notices with standalone distributions. Business photographs in site concepts follow their owners' rights and are used for private previews. [NOVA's third-party notices](../THIRD_PARTY_NOTICES.md)

## Verification evidence

| Check | Result |
| --- | --- |
| Baseline `uv run --locked pytest -q` on `9429297` | 152 passed in 10.53 s with Python 3.12 on macOS arm64. |
| Standalone suite | 169 passed in 11.76 s across the original standalone suite and the added regressions. |
| Separate bridge lifecycle | Three offline tests passed in 3.64 s, covering mock call join and reuse, the no-show timeout, and a real local Kokoro to Moonshine transcription round trip from cached models. |
| Console acceptance | `nova serve`, `/health` and `tests/browser_acceptance.py` passed on a clean temporary workspace. Chromium exercised desktop, mobile, the mission form, navigation, skills, and a local text turn through the WebSocket. Live microphone transcription and model audio were outside this run. |
| Call page access | Local FastRTC and Gradio with audio fixtures returned HTTP 401 for a guest config request and 200 after owner login. No external tunnel, phone or provider was used. |
| Local status benchmark | The built-in CLI ran 200 deterministic status queries on a synthetic 80-message conversation. It recorded p50 0.0015 ms, p95 0.0018 ms and zero model calls. The reported 8,973 and 143 context figures are character-based token upper-bound estimates, with no output quality inference from the difference. |

## Optional voice-bridge dependency gate

`pip-audit` against the isolated bridge environment covered 104 distributions. It reported 99 records across Gradio 5.50.0, Pillow 11.3.0 and Starlette 0.52.1, corresponding to 71 distinct advisory IDs after removing duplicates. A fresh Python 3.12 resolution of [`voice_bridge/requirements.txt`](../voice_bridge/requirements.txt) selected the same affected versions and reported the same findings in 101 distributions. The audit includes high-severity issues in the web UI and image library. [Gradio GHSA-7hp7-4p35-3cx2](https://github.com/advisories/GHSA-7hp7-4p35-3cx2), [Pillow GHSA-cfh3-3jmp-rvhc](https://github.com/advisories/GHSA-cfh3-3jmp-rvhc), [Starlette GHSA-86qp-5c8j-p5mr](https://github.com/advisories/GHSA-86qp-5c8j-p5mr)

Resolving with `gradio>=6.16.0`, `pillow>=13.0.0`, and `starlette>=1.3.1` failed. Available non-yanked FastRTC releases at or above 0.0.30 require Gradio below 6. Gradio 5.50.0 also requires Pillow below 12 and Starlette below 1. Keep the bridge on loopback until a supported FastRTC stack resolves and passes an audit. The diagnostics and pinned environment snapshots are in `output/standalone-release-audit/` in the working checkout.

## Release scope

The tested standalone console is a single-owner local application. Sending real messages, paid inference, real mobile WebRTC, live provider model availability, provider data handling, and a hosted multi-user deployment each need their own verification. The portable marketplace distribution uses separate code and does not require running the standalone console or bridge.
