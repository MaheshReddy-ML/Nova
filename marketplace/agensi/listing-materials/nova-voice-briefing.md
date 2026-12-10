# NOVA Voice Briefing

| Creator field | Value |
| --- | --- |
| ZIP filename | `nova-voice-briefing.zip` |
| Launch price | $2.99 one-time |
| Categories | Business & Operations · Writing & Content |
| Search tags | executive briefing script, research narration, source-cited spoken summary |
| Release version | 1.0.0 |

## Summary

Turn reviewed findings into a short, cited narration script that stays useful even when audio is unavailable.

## What it does

- Compose a briefing from supplied sections and evidence IDs.
- Respect the requested word budget and return the number of included words.
- Keep the cited text deliverable available when optional audio is declined.

## Who it’s for

Team leads and researchers preparing a concise readout before a review meeting.

## About this skill

A spoken update should fit the time available and still point reviewers to supporting evidence. Supply approved briefing sections with their sources and a word cap. The helper assembles the script and keeps the evidence references attached. A compatible connected host can optionally request an approved voice rendering.

### Use cases

Create an executive pre-read, turn a research decision into a spoken update, or provide a script to another speaker.

### Tools and compatibility

Requires a connected agent supporting Agensi skills. Python 3.11+ is needed to run the deterministic helper. Deterministic helper verified with isolated local Python. Codex skill discovery is covered separately for the source catalogue. Live Codex invocation, Claude Code, Cursor and managed Agensi execution remain unverified for this product.

`elevenlabs:voices` and `elevenlabs:text-to-speech` are optional candidates. Audio may be chargeable. Hosted execution is unverified. The amount and approval requirements for optional hosted tools are separate from the listing price. Review the exact quote before any paid call.

### Permissions, hosts and files

No network access for text. Optional audio uses the approved Agensi connection and its managed voice provider. Read supplied sections and evidence. No microphone, recording permission or filesystem write is required for text.

## See it in action

**Example request** “Turn the release archive memo into a narration under 75 words and retain the citations.”

**Observed local result** The local helper converted a cited archive decision into a short script titled “Plan the release archive.” It kept the evidence IDs `packaging` and `delivery` and returned 14 words within the 75-word cap, with zero omitted sections. A team can read that text aloud and still review the sources. This demonstration did not render audio or use a paid provider.

**Local output excerpt**

```json
{
  "script": "Plan the release archive\n\nUse the stricter agent delivery envelope when choosing shared files.",
  "words": 14,
  "evidence_ids": [
    "packaging",
    "delivery"
  ],
  "omitted_count": 0
}
```

## Known limitations

A word cap constrains text length but does not guarantee a spoken duration. Rendering requires separate consent for the text, voice and any charge.

## Troubleshooting

If audio is unavailable or approval is declined, use the cited script. If one section is too long, supply a shorter version while preserving its sources. Contact the creator in Agensi with the version, a redacted input, the workflow step and the returned error.

## FAQ

Is audio included in the listing price? The product returns a script. An optional provider-run voice render may be billed separately after approval.

## Changelog

1.0.0 · Adds a word-bounded, evidence-linked briefing generator.
