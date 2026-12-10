# NOVA Smart Outreach

| Creator field | Value |
| --- | --- |
| ZIP filename | `nova-smart-outreach.zip` |
| Launch price | $3.99 one-time |
| Categories | Sales & Lead Gen · Writing & Content |
| Search tags | research-backed email draft, follow-up draft, outreach review |
| Release version | 1.0.0 |

## Summary

Turn one verified company observation into a reviewable outreach or follow-up draft with duplicate protection.

## What it does

- Tie draft observations to source excerpts you can inspect.
- Generate a first-contact or follow-up draft from a supplied offer and next step.
- Return a stable duplicate key for review history without sending messages.

## Who it’s for

Founders and partnership leads preparing a small number of relevant, manually reviewed introductions.

## About this skill

A draft is easier to approve when you can see why the observation was used and whether a previous run covered the same stage. Supply an organization, the observation with its evidence ID, your offer, and a next step. The helper validates the evidence relationship and returns a draft plus a duplicate key.

### Use cases

Write a review-only introduction after reading a public company page or prepare a follow-up from already authorized evidence.

### Tools and compatibility

Requires a connected agent supporting Agensi skills. Python 3.11+ is needed to run the deterministic helper. Deterministic helper verified with isolated local Python. Codex skill discovery is covered separately for the source catalogue. Live Codex invocation, Claude Code, Cursor and managed Agensi execution remain unverified for this product.

No managed tool is required.

### Permissions, hosts and files

No network access required by the helper. Read supplied evidence and prior duplicate keys only. No mail or contact permissions required.

## See it in action

**Example request** “Draft a note offering a short researcher training exercise, using the supplied evidence about The Carpentries.”

**Observed local result** The local draft helper received one supplied public observation, a fictional sender, an offer, and a review question. It returned status `draft` and the evidence ID `skills`. Its subject was “A question for The Carpentries”. The editable body referenced the documented researcher training, stated the offered exercise and asked whether the team would review it. No recipient address or delivery was required.

**Local output excerpt**

```json
{
  "status": "draft",
  "subject": "A question for The Carpentries",
  "evidence_ids": [
    "skills"
  ]
}
```

## Known limitations

Drafts require an informed human review for context, tone, suitability and applicable rules. This helper does not send, harvest contacts or verify mailbox deliverability.

## Troubleshooting

If an evidence observation is rejected, provide the exact excerpt. Supply prior draft keys when you want duplicates suppressed. Contact the creator in Agensi with the version, a redacted input, the workflow step and the returned error.

## FAQ

Can I use it without a mail connector? Yes. It returns review text and accepts no sending credentials.

## Changelog

1.0.0 · Adds source-backed review-only drafts with repeat detection and editable follow-ups.
