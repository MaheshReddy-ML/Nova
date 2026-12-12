# NOVA Context Lite

| Creator field | Value |
| --- | --- |
| ZIP filename | `nova-context-lite.zip` |
| Launch price | Free |
| Categories | Workflow Automation · Productivity |
| Search tags | remove duplicate context, handoff notes, extractive summary |
| Release version | 1.0.0 |

## Summary

Clean up repeated notes for a handoff and keep the useful sentences and their source IDs visible.

## What it does

- Collapse repeated blocks and record which input IDs were removed.
- Rank blocks by query relevance and retain required inputs.
- Extract a short summary and measure the change in text bytes and words.

## Who it’s for

Project leads and researchers preparing a handoff from notes that contain repeated paragraphs.

## About this skill

Copying an entire work history into a new session makes it easy to lose the few lines that matter. Supply one query and labeled blocks. The helper normalizes repeated text, organizes relevant passages, and builds a short extractive summary. It records which input items survived, which were duplicates, and how much text moved forward.

### Use cases

Reduce repeated meeting notes, clean up a project handoff, or extract useful lines from a supplied text packet.

### Tools and compatibility

Requires a connected agent supporting Agensi skills. Python 3.11+ is needed to run the deterministic helper. Deterministic helper verified with isolated local Python. Codex skill discovery is covered separately for the source catalogue. Live Codex invocation, Claude Code, Cursor and managed Agensi execution remain unverified for this product.

No managed tool is required.

### Permissions, hosts and files

No network access required by the helper. Supplied text blocks. No filesystem reads or writes by the helper.

## See it in action

**Example request** “Clean up three marketplace notes for a payout handoff. Keep the useful rule and show which copies were removed.”

**Observed local result** The local helper received three notes. It kept the `pricing` passage, mapped `copy` to that record, and listed `packaging` as omitted. The selected text fell from 70 to 24 UTF-8 bytes and from 11 to 4 words. The summary retained the source and the original wording, “No payout method needed.” The measurements describe text in this fixture.

**Local output excerpt**

```json
{
  "blocks": [
    {
      "id": "pricing",
      "text": "No payout method needed.",
      "match_count": 2,
      "summary": "No payout method needed."
    }
  ],
  "duplicates": [
    {
      "id": "copy",
      "kept_id": "pricing"
    }
  ],
  "omitted_ids": [
    "packaging"
  ],
  "metrics": {
    "input_bytes": 70,
    "selected_bytes": 24,
    "input_words": 11,
    "selected_words": 4
  }
}
```

## Known limitations

Similarity is based on text and query terms. Read the source again when an important paraphrase is missed. These byte and word counts describe the supplied text. Host token counts require a host tokenizer.

## Troubleshooting

Use short labeled blocks and pin the IDs for required facts before selecting fewer passages. Contact the creator in Agensi with the version, a redacted input, the workflow step and the returned error.

## FAQ

Can I use it for any notes? Yes, when you can provide text blocks and a query. Use an evidence and byte-budget workflow if you require precise source-field preservation under a hard budget.

## Changelog

1.0.0 · Adds standalone context cleanup with extractive summaries and visible size measurements.
