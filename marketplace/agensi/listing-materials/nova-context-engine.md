# NOVA Context Engine

| Creator field | Value |
| --- | --- |
| ZIP filename | `nova-context-engine.zip` |
| Launch price | $4.99 one-time |
| Categories | Workflow Automation · Research & Analysis |
| Search tags | evidence context budget, pinned sources, context reduction, late retrieval |
| Release version | 1.0.0 |

## Summary

Fit cited evidence into a defined byte budget, preserve required records and see which sources to retrieve later.

## What it does

- Keep pinned evidence within a caller-supplied byte budget.
- Rank remaining records by query relevance and remove exact duplicate evidence.
- Return omitted IDs and measured bytes for a second retrieval pass.

## Who it’s for

Research leads managing extensive source packets and agent operators resuming analysis under explicit limits.

## About this skill

An oversized evidence packet makes it harder to preserve the right sources. Supply a query, evidence IDs and a byte ceiling. The helper retains required records and their source fields, then uses the remaining budget on eligible records. The agent can use the omitted IDs and retained evidence to build a hierarchical handoff and retrieve a missing source.

### Use cases

Prepare a bounded claim-check packet, compress a review handoff or revisit omitted evidence when the research question shifts.

### Tools and compatibility

Requires a connected agent supporting Agensi skills. Python 3.11+ is needed to run the deterministic helper. Deterministic helper verified with isolated local Python. Codex skill discovery is covered separately for the source catalogue. Live Codex invocation, Claude Code, Cursor and managed Agensi execution remain unverified for this product.

No managed tool is required.

### Permissions, hosts and files

No network access required by the helper. Supplied JSON evidence records. No filesystem writes or automatic retrieval.

## See it in action

**Example request** “For agent delivery, keep the `delivery` evidence and fit this two-source packet into 300 serialized UTF-8 bytes.”

**Observed local result** The input contained upload and agent-delivery records and one required evidence ID. The local selector kept `delivery`, listed `packaging` as omitted, and reported 242 of 300 serialized UTF-8 bytes used, with one required record retained. The source URL and excerpt remained in the retained record. The omitted ID gives the reviewer a specific item to retrieve when the question changes.

**Local output excerpt**

```json
{
  "retained": [
    "delivery"
  ],
  "omitted_ids": [
    "packaging"
  ],
  "used_chars": 242,
  "budget_chars": 300,
  "required_count": 1
}
```

## Known limitations

The limit measures serialized UTF-8 bytes, and host context limits may use tokens. Lexical relevance can miss paraphrases. Inspect omitted records before drawing conclusions. A retry can increase input use for an individual request.

## Troubleshooting

If required sources exceed the budget, split the task or raise the limit. Keep overall system instructions and permissions in the host’s own message context. Contact the creator in Agensi with the version, a redacted input, the workflow step and the returned error.

## FAQ

Can an omitted citation be recovered? Yes, when the source store still has its ID. Ask the host to fetch the record and rerun selection with it pinned.

## Changelog

1.0.0 · Adds a standalone pinned-evidence selector with byte accounting and omission reporting.
