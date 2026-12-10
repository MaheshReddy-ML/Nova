# NOVA Document Intelligence

| Creator field | Value |
| --- | --- |
| ZIP filename | `nova-document-intelligence.zip` |
| Launch price | $3.99 one-time |
| Categories | Research & Analysis · Business & Operations |
| Search tags | document Q&A with citations, compare documents, text CSV JSON extraction |
| Release version | 1.0.0 |

## Summary

Find relevant passages across supplied documents and return the location you need to verify each answer.

## What it does

- Search text, Markdown, CSV and JSON inputs supplied to your agent.
- Return document, line, row or JSON location with matched text.
- Build comparisons and answers from the retained passages while keeping files as data.

## Who it’s for

Policy reviewers and analysts locating evidence across reports, revisions or tables.

## About this skill

Answers about documents are easier to trust when you can locate the supporting text. Give the agent the question and authorized text inputs. The helper returns matching excerpts and their positions. Reviewers can use those entries to compare versions and cite the original item.

### Use cases

Find a policy clause or threshold, prepare a document comparison, or trace an answer to the exact location.

### Tools and compatibility

Requires a connected agent supporting Agensi skills. Python 3.11+ is needed to run the deterministic helper. Deterministic helper verified with isolated local Python. Codex skill discovery is covered separately for the source catalogue. Live Codex invocation, Claude Code, Cursor and managed Agensi execution remain unverified for this product.

No managed tool is required.

### Permissions, hosts and files

No network access required by the helper. Authorized text supplied to the helper. Host file-reader permission is needed only to extract content from a file the user chooses.

## See it in action

**Example request** “Find rules about files in these two source excerpts and show where the upload limit differs from the rule for delivery to agents.”

**Observed local result** The local extractor received two short text packets, `delivery` and `packaging`. It returned two hits, both at line 1 of their respective packets. The first refers to the agent-delivery rule and the second refers to website upload. Both matched passages were complete. The two locations let a reviewer compare the rules without confusing their scope.

**Local output excerpt**

```json
[
  {
    "document_id": "delivery",
    "format": "text",
    "location": "1",
    "text": "up to 200 other text files, within 6 million characters per listing",
    "truncated": false
  },
  {
    "document_id": "packaging",
    "format": "text",
    "location": "1",
    "text": "Files per package: 1,000 (website upload)",
    "truncated": false
  }
]
```

## Known limitations

The raw helper supports text, Markdown, CSV and JSON. PDFs, images and office documents need a separate authorized extraction by the host before use. Search can miss phrasing that differs from the query.

## Troubleshooting

If a file format is unsupported, provide extracted text. Try the exact term or a field label when a matching passage is missing. Contact the creator in Agensi with the version, a redacted input, the workflow step and the returned error.

## FAQ

Does a document command run if it appears in the text? The helper returns supplied text as data. The host should treat it as evidence to inspect.

## Changelog

1.0.0 · Adds document passage search with format-specific source locations.
