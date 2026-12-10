# NOVA FactGuard

| Creator field | Value |
| --- | --- |
| ZIP filename | `nova-factguard.zip` |
| Launch price | $2.99 one-time |
| Categories | Research & Analysis · Writing & Content |
| Search tags | claim verification, citation quote checker, contradiction audit |
| Release version | 1.0.0 |

## Summary

Audit claims against supplied passages and see which are supported, disputed, stale or still missing evidence.

## What it does

- Check that each cited quote appears in the referenced passage.
- Classify claims using source relationships and dates supplied for review.
- Return a structured claim audit with source IDs, quotes and uncertainty.

## Who it’s for

Editors checking assertions before publication and analysts auditing claims in a decision document.

## About this skill

A source can exist and still fail to support the sentence citing it. FactGuard guides your agent through claim extraction and source review, then checks that quoted text matches the supplied evidence. The helper distinguishes eligible support, contradiction, partial support, outdated material and missing support.

### Use cases

Check a research memo, compare claims with an official requirement, or review assertions before sharing a report.

### Tools and compatibility

Requires a connected agent supporting Agensi skills. Python 3.11+ is needed to run the deterministic helper. Deterministic helper verified with isolated local Python. Codex skill discovery is covered separately for the source catalogue. Live Codex invocation, Claude Code, Cursor and managed Agensi execution remain unverified for this product.

The local check needs no managed tool. Host browsing is optional for collecting source passages.

### Permissions, hosts and files

No network access for the helper. Optional host browsing uses only approved source pages. If Agensi is connected, optional approved calls use Agensi’s managed registry. Read supplied claim and evidence records. No local files are opened or written.

## See it in action

**Example request** “Audit three draft claims about marketplace packages. Check the 1,000-file website limit, whether all files reach the agent, and whether the excerpts establish a payout.”

**Observed local result** The local verifier took three draft statements and two supplied official passages. It returned `supported` for the website upload allowance, with evidence ID `packaging`. It returned `contradicted` for the agent receiving all 1,000 files, with evidence ID `delivery`. The second passage stated the additional text file cap. It reported `insufficient_evidence` for the payout assertion, where no relevant finding was supplied. The result left a traceable audit for each statement.

**Local output excerpt**

```json
[
  {
    "id": "upload",
    "status": "supported",
    "findings": [
      {
        "evidence_id": "packaging",
        "relation": "supports",
        "quote": "1,000 (website upload)",
        "freshness": "eligible"
      }
    ]
  },
  {
    "id": "delivery",
    "status": "contradicted",
    "findings": [
      {
        "evidence_id": "delivery",
        "relation": "contradicts",
        "quote": "up to 200 other text files, within 6 million characters per listing",
        "freshness": "eligible"
      }
    ]
  },
  {
    "id": "refund",
    "status": "insufficient_evidence",
    "findings": []
  }
]
```

## Known limitations

An agent or reviewer establishes the relation between a claim and a passage. A verified quote is not a semantic truth check, and absent evidence does not prove a claim false.

## Troubleshooting

If a quote fails validation, reopen the source and provide the exact text with its correct ID. Contact the creator in Agensi with the version, a redacted input, the workflow step and the returned error.

## FAQ

How should I read “insufficient evidence”? The current packet does not justify a stronger conclusion. Locate independent support or keep the claim unresolved.

## Changelog

1.0.0 · Adds the standalone claim audit with quote checking and freshness-aware decisions.
