# NOVA Intelligence Suite

Creator release note. Use this copy for the integrated skill pack only after Agensi confirms coexistence with individual listings. The native bundle has different contents and needs separate copy.

| Creator field | Value |
| --- | --- |
| ZIP filename | `nova-intelligence-suite.zip` |
| Launch price | $19.99 one-time |
| Categories | Research & Analysis · Agents & Orchestration · Business & Operations |
| Search tags | source research to decision memo, evidence-led executive reports, research workflow |
| Release version | 1.0.0 |

## Summary

Take a research question through verified claims, a cited decision memo and a briefing using the same evidence IDs.

## What it does

- Pass verified evidence between research, claim checking and decision reporting.
- Keep approved task dependencies, context limits and checkpoint state visible.
- Produce an executive memo and a word-bounded briefing from reviewed evidence.

## Who it’s for

Small research, operations and strategy teams that reuse the same findings across multiple deliverables.

## About this skill

A team can spend more time rechecking a memo than collecting its source material. The suite carries a shared evidence structure between ten workflows. Use an intake, plan the steps, keep the checked passages attached, and produce decision artifacts a reviewer can trace.

### Use cases

Turn public requirements into a decision pack, prepare a strategic readout, or resume a multi-stage research workflow.

### Tools and compatibility

Requires a connected agent supporting Agensi skills. Python 3.11+ is needed to run the deterministic helper. Deterministic helper verified with isolated local Python. Codex skill discovery is covered separately for the source catalogue. Live Codex invocation, Claude Code, Cursor and managed Agensi execution remain unverified for this product.

`agensi:google.serp.organic` and `scrapegraphai.web.scrape` are optional candidates for source discovery and public page extraction. Hosted execution is unverified. `corpoapi.companies.registry.search` and `anymailfinder.people.email.verify` are optional candidates for authorized companies and existing work addresses. Hosted execution is unverified. `elevenlabs:voices` and `elevenlabs:text-to-speech` are optional candidates. Audio may be chargeable. Hosted execution is unverified. The amount and approval requirements for optional hosted tools are separate from the listing price. Review the exact quote before any paid call.

### Permissions, hosts and files

No network for packaged scripts. Optional browsing and managed enrichment or speech use only approved public or authorized destinations. Read supplied task and evidence artifacts. Save outputs only to a user-authorized host location. No mail, credentials or creator-operated server.

## See it in action

**Example request** “Check these packaging claims, write the decision memo, then generate a narration with a 75-word cap.”

**Observed local result** A local handoff started from two documentation records. The claim audit classified the upload rule as `supported`, the delivery assumption as `contradicted`, and the unsupported payout claim as `insufficient_evidence`. The next checkpoint exposed `memo` as ready with one call remaining. The resulting memo and briefing retained `packaging` and `delivery` as evidence IDs. The briefing returned 14 words within the requested cap and required no paid calls.

**Local output excerpt**

```json
{
  "claim_statuses": {
    "upload": "supported",
    "delivery": "contradicted",
    "refund": "insufficient_evidence"
  },
  "next_task": "memo",
  "memo_evidence_ids": [
    "packaging",
    "delivery"
  ],
  "briefing_words": 14,
  "briefing_evidence_ids": [
    "packaging",
    "delivery"
  ]
}
```

## Known limitations

Integrated workflows require a host that can pass evidence records between skills. Managed tool execution and host activation are unverified. The approved platform route for overlapping individual and suite offerings is pending.

## Troubleshooting

If a handoff fails, reopen the versioned evidence IDs and checkpoint. Use the local text workflow when a managed tool or permission is unavailable. Contact the creator in Agensi with the version, a redacted input, the workflow step and the returned error.

## FAQ

What is in the skill pack? Research, claim audit, evidence context selection, market comparison, drafting, document extraction, briefing, lead qualification, orchestration and executive reporting.

## Changelog

1.0.0 · Prepares the ten-skill pack with shared evidence handoffs and executive reporting.
