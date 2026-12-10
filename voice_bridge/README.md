# voice_bridge

A free, open-source tool your agent can call to **phone you for a live voice review** while you're away from your desk.

```python
from voice_bridge import call_user_for_review, TOOL_SCHEMA

feedback = call_user_for_review(
    status_summary="I rebuilt the landing hero with a bolder headline and one call to action.",
    questions="Dark or light hero? Should pricing stay in the header?",
    preview_url="https://your-preview.example",
)
# feedback = "[voice review 3fa1 · ended: owner ended the call]\nOWNER INSTRUCTIONS:\n- Use the dark hero ...\n\nTRANSCRIPT:\n..."
```

`TOOL_SCHEMA` is a ready-made function-calling definition (OpenAI, Groq and Gemini compatible) to add to your agent's tools.

## Use it from Nova

Leave `PUBLIC_TUNNEL_URL` empty for local use. Start the bridge to open the call page on this machine:

```sh
cd voice_bridge && .venv/bin/python control.py
```

Public forwarding with `--tunnel` or `PUBLIC_TUNNEL_URL` is blocked with the current FastRTC dependency constraints. A patched public deployment also requires a unique `VOICE_BRIDGE_PASSWORD` of at least 16 characters in `voice_bridge/.env`. Sign in as `nova` with that password. [Standalone release audit](../docs/standalone-release-audit.md)

Say or type **"call me"** or **"ring me about the Regal Muse concept"**. For local use, open the URL printed by the bridge on the same device. The bridge publishes an ntfy notification only when remote review is available. When the call ends, your instructions and the
transcript are saved in **Memory** and announced in the dashboard's live activity. Nova only calls you, never other numbers,
and only when you ask for a call. Calling real phone numbers would need a paid telephony provider such as Twilio.

## How a call works

1. NOVA sends an **urgent ntfy push** to your topic. The ntfy app rings and shows **Join call** and **Open preview** buttons.
2. Tap **Join call** to open the FastRTC page and start the call. The assistant greets you, summarises the work in one sentence and asks its first question.
3. Talk normally. Speech-to-text (Moonshine) and text-to-speech (Kokoro) run **locally**. Only the text goes to Groq (or Gemini) for replies of one or two sentences.
4. Say "that's all", "bye" or "go ahead and ship it" to end the call, or just hang up; the call ends after `VOICE_BRIDGE_IDLE_TIMEOUT` seconds of silence.
5. `call_user_for_review` returns your instructions as bullet points, followed by the full transcript.

The Python function blocks until the call ends and serializes concurrent requests. The control API rejects a new request while a call is active and retains the last 20 completed or failed calls in memory. Local control clients must send `X-Nova-Owner: 1` for `/calls` and `/calls/{id}`. This header is a browser request guard. The API relies on loopback access for native clients.

## Setup

```sh
cd voice_bridge
uv venv --python 3.12 && uv pip install -r requirements.txt   # or: python -m venv .venv && pip install -r requirements.txt
cp .env.example .env                                         # configure a model provider
python control.py                                            # starts local review and the control API
```

- **Phone ringing.** Install the ntfy app (Android or iOS), subscribe to your `NTFY_TOPIC`, and allow urgent or high-priority notifications to break through Do Not Disturb. ntfy rings through the app, not through a phone number. Placing a real call to a phone number would need a paid telephony provider such as Twilio.
- **Topic privacy.** Use a long, random topic name. Anyone with access to the topic can see the notification, which includes the call URL and any preview link. For a private alternative, use an access-controlled ntfy server and set `NTFY_SERVER`.
- **Remote review.** Wait for a patched bridge dependency set before forwarding the call page. Remote WebRTC also needs HTTPS and may need a TURN server on networks that block peer-to-peer media.

## Verified locally

`pytest test_voice_bridge.py` covers three things:
- A real Kokoro → Moonshine round trip ("Please use the dark hero" was transcribed correctly).
- The full call lifecycle with a stubbed LLM: join, greeting, reply, goodbye, the returned transcript and a second call in the same process.
- The no-show timeout.

The call page was also launched in a background thread and served over HTTP. Live Groq replies, ntfy delivery to your phone and the tunnel need your keys and device, so they weren't exercised here.
