# NOVA Lead Intelligence

| Creator field | Value |
| --- | --- |
| ZIP filename | `nova-lead-intelligence.zip` |
| Launch price | $4.99 one-time |
| Categories | Sales & Lead Gen · Research & Analysis |
| Search tags | weighted company fit scoring, qualify leads, company shortlist |
| Release version | 1.0.0 |

## Summary

Turn authorized company evidence into a deduplicated shortlist ranked by your own fit criteria.

## What it does

- Score companies against your named, weighted criteria.
- Normalize duplicate company domains and return their evidence IDs.
- Export a structured shortlist with unresolved qualification gaps.

## Who it’s for

Business development researchers and partnership teams qualifying a short list of organizations.

## About this skill

A good shortlist shows why each organization fits. Supply company evidence and weights for the signals you care about. The helper normalizes the domains, calculates the scores and hands back selected records for human review. Add live business enrichment only with authorized public sources and permissions.

### Use cases

Rank partner organizations, prepare a focused opportunity list, or check why a prospect met some criteria.

### Tools and compatibility

Requires a connected agent supporting Agensi skills. Python 3.11+ is needed to run the deterministic helper. Deterministic helper verified with isolated local Python. Codex skill discovery is covered separately for the source catalogue. Live Codex invocation, Claude Code, Cursor and managed Agensi execution remain unverified for this product.

`corpoapi.companies.registry.search` and `anymailfinder.people.email.verify` are optional candidates for authorized companies and existing work addresses. Hosted execution is unverified. The amount and approval requirements for optional hosted tools are separate from the listing price. Review the exact quote before any paid call.

### Permissions, hosts and files

No network access for scoring. Optional host discovery uses approved public company pages and managed tools through Agensi. Read supplied or authorized public company records only. No personal inbox access or sending.

## See it in action

**Example request** “Score The Carpentries for researcher training and visible budget. Its domain appears twice with different capitalization.”

**Observed local result** The local qualifier received two spellings of the same domain and weights of three for researcher training and two for available budget. It returned one normalized hostname with a fit score of 60 out of 100. The training criterion traced to evidence ID `skills`. The available budget remained unconfirmed and contributed no points.

**Local output excerpt**

```json
{
  "leads": [
    {
      "company": "The Carpentries",
      "evidence_id": "skills",
      "criteria_ids": [
        "researcher-training"
      ],
      "score": 60.0
    }
  ],
  "duplicates_count": 1
}
```

## Known limitations

A fit score is not a prediction of conversion. Existing work addresses need authorization for verification. Unknown fields stay unresolved.

## Troubleshooting

Check that your criterion IDs match the evidence mappings before lowering a score or discarding a company. Contact the creator in Agensi with the version, a redacted input, the workflow step and the returned error.

## FAQ

Does this send outreach? It returns company qualification records. Review and contact decisions stay with you.

## Changelog

1.0.0 · Adds weighted fit scoring, canonical domain deduplication and reviewable company records.
