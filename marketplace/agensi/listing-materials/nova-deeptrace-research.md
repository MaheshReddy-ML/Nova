# NOVA DeepTrace Research

| Creator field | Value |
| --- | --- |
| ZIP filename | `nova-deeptrace-research.zip` |
| Launch price | $3.99 one-time |
| Categories | Research & Analysis · Business & Operations |
| Search tags | primary source research, citation ledger, research report |
| Release version | 1.0.0 |

## Summary

Build a research report from a reusable ledger of primary sources, conflicting evidence and open questions.

## What it does

- Split a research question into claims and sources you can investigate in stages.
- Deduplicate repeated passages while preserving distinct passages from the same source.
- Flag stale or undated evidence and return source IDs for later review.
- Link dependent questions to eligible findings and flag conflicts or research gaps.

## Who it’s for

Analysts comparing public requirements and founders assembling evidence for a decision.

## About this skill

Repeated links and old claims can mask what a team actually knows. DeepTrace guides the agent to plan a multi-source investigation, check open questions, and keep the ledger as a deliverable. The evidence index gives passages stable IDs, prefers primary records when ranking, removes redundant copies and surfaces date status. The trace helper maps direct evidence to each question, validates supplied quotations, and reports conflicting or unresolved findings against the question dependencies.

### Use cases

Reconcile official documents, research a technical decision, or prepare a source packet for a claim audit.

### Tools and compatibility

Requires a connected agent supporting Agensi skills. Python 3.11+ is needed to run the deterministic helper. Deterministic helper verified with isolated local Python. Codex skill discovery is covered separately for the source catalogue. Live Codex invocation, Claude Code, Cursor and managed Agensi execution remain unverified for this product.

`agensi:google.serp.organic` and `scrapegraphai.web.scrape` are optional candidates for source discovery and public page extraction. Hosted execution is unverified. The amount and approval requirements for optional hosted tools are separate from the listing price. Review the exact quote before any paid call.

### Permissions, hosts and files

No network access for the helper. Optional host browsing uses only approved source pages. If Agensi is connected, optional approved calls use Agensi’s managed registry. Use authorized public pages or supplied passages. No filesystem writes by the helper.

## See it in action

**Example request** “Compare Agensi website upload and agent delivery limits. Index two rules and one duplicate, then mark which dependent question still needs its evidence attached.”

**Observed local result** The local helper received records labeled `packaging`, `delivery` and `copy`. It returned two records and mapped `copy` to `packaging`. Both original rules kept their source IDs. The input entries `copy`, `delivery` and `packaging` were all flagged as having no supplied publication date. The trace then marked the upload question `supported` with the `packaging` source. The dependent delivery question remained `gap` because the example did not attach a finding to it. The reviewer receives `unresolved_ids: [delivery]` even though a related excerpt appears elsewhere in the evidence index.

**Local output excerpt**

```json
{
  "duplicates": [
    {
      "id": "copy",
      "kept_id": "packaging"
    }
  ],
  "questions": [
    {
      "id": "upload",
      "depends_on": [],
      "status": "supported"
    },
    {
      "id": "delivery",
      "depends_on": [
        "upload"
      ],
      "status": "gap"
    }
  ],
  "unresolved_ids": [
    "delivery"
  ]
}
```

## Known limitations

Live retrieval and source interpretation require an agent with appropriate access. Resolve conflicting scopes and dates before treating a passage as decisive.

## Troubleshooting

If several links describe the same source, preserve their IDs and exact excerpts before running deduplication. Contact the creator in Agensi with the version, a redacted input, the workflow step and the returned error.

## FAQ

Can another reviewer use the ledger? Yes, the JSON retains the original URL, evidence ID, passage and retrieval metadata.

## Changelog

1.0.0 · Adds a standalone multi-source evidence index and a question-to-finding trace with duplicate, freshness and gap reporting.
