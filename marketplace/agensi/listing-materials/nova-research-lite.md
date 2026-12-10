# NOVA Research Lite

| Creator field | Value |
| --- | --- |
| ZIP filename | `nova-research-lite.zip` |
| Launch price | Free |
| Categories | Research & Analysis |
| Search tags | source-backed brief, public source research, evidence checklist |
| Release version | 1.0.0 |

## Summary

Get a short answer to one practical question with source excerpts, gaps and a next check.

## What it does

- Frame a small decision as questions you can check against public sources.
- Organize source excerpts with IDs, dates and duplicate mappings.
- Build a compact evidence brief with a follow-up for missing information.

## Who it’s for

Solo operators checking an eligibility requirement and project leads verifying a purchase condition before a review.

## About this skill

A practical decision can be held up by one unclear rule. Give your agent the decision and any sources you already have. The workflow identifies which claims could change the decision. It keeps the passages, where they came from and their date status together for review. Its evidence helper works on supplied excerpts, while your agent collects sources and writes the answer.

### Use cases

Check a public programme requirement, confirm a billing condition or hand off one open decision.

### Tools and compatibility

Requires a connected agent supporting Agensi skills. Python 3.11+ is needed to run the deterministic helper. Deterministic helper verified with isolated local Python. Codex skill discovery is covered separately for the source catalogue. Live Codex invocation, Claude Code, Cursor and managed Agensi execution remain unverified for this product.

`agensi:google.serp.organic` and `scrapegraphai.web.scrape` are optional candidates for source discovery and public page extraction. Hosted execution is unverified. The amount and approval requirements for optional hosted tools are separate from the listing price. Review the exact quote before any paid call.

### Permissions, hosts and files

No network access for the helper. Optional host browsing uses only approved source pages. If Agensi is connected, optional approved calls use Agensi’s managed registry. Supplied excerpts or access to selected public pages. No filesystem writes by the helper.

## See it in action

**Example request** “Do I need a payout method to list a free Agensi skill? Use the supplied excerpt and show what needs rechecking.”

**Observed local result** The input was a question and one excerpt from Agensi’s public pricing guidance. The local evidence helper returned one record, `pricing`, with its source and retrieval date. It reported `undated_ids: [pricing]` and no fabricated publication date. The supplied excerpt said a payout method is unnecessary for a free listing. The result leaves a concrete recheck before changing that listing to paid.

**Local output excerpt**

```json
{
  "source": {
    "id": "pricing",
    "title": "Agensi pricing your skill",
    "excerpt": "No payout method needed.",
    "retrieved_at": "2026-12-10",
    "source_type": "primary"
  },
  "duplicates": [],
  "stale_ids": [],
  "undated_ids": [
    "pricing"
  ]
}
```

## Known limitations

A fresh answer requires current sources. If an excerpt is missing or a host cannot read the source, keep the gap visible. The helper checks and organizes evidence. It relies on the agent for interpreting the passages.

## Troubleshooting

Supply a URL and the exact passage with its retrieval date if search is unavailable. Contact the creator in Agensi with the version, a redacted input, the workflow step and the returned error.

## FAQ

Does it require a paid tool? Supplied excerpts work without a hosted lookup.

## Changelog

1.0.0 · Adds a short public-source decision workflow with deduplication and date status.
