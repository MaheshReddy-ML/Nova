# Executive Reports workflow

Report `kind` is summary, memo or risk-register. Items carry a label, text, non-empty evidence IDs and optional uncertainty. Risk items also require integer likelihood and impact, both 1–5, and produce their product. Links reference original evidence IDs. Store JSON as the traceable report and Markdown as the readable export.

Evidence records carry unique `id`, source `url`, `title`, verbatim `excerpt`, ISO `retrieved_at` and `source_type` (primary or secondary). Optional `published_at` must be supported by the source. The helper checks format and references. Inspecting the original source remains the host's responsibility.

## Local example

Run `python3 -I scripts/report.py < request.json` from the skill directory or pass the script body and JSON through the host's supported script interface. It reads a single UTF-8 JSON object up to 2 MiB and returns one JSON object. Invalid input exits 2 with a structured error. Successful output can be handed to another workflow as evidence, a checkpoint, or a report as appropriate.

Example request using fictional material

```json
{
  "version": 1,
  "title": "Budget decision",
  "kind": "memo",
  "records": [
    {
      "id": "e1",
      "url": "https://example.org/pricing",
      "title": "Example pricing",
      "excerpt": "Standard costs 20 credits.",
      "retrieved_at": "2026-12-03",
      "published_at": "2026-11-03",
      "source_type": "primary"
    }
  ],
  "items": [
    {
      "label": "Published amount",
      "text": "Standard costs 20 credits.",
      "evidence_ids": [
        "e1"
      ],
      "uncertainty": "Billing period is unspecified."
    }
  ]
}
```

Actual local-helper response

```json
{
  "version": 1,
  "title": "Budget decision",
  "kind": "memo",
  "items": [
    {
      "label": "Published amount",
      "text": "Standard costs 20 credits.",
      "evidence_ids": [
        "e1"
      ],
      "uncertainty": "Billing period is unspecified."
    }
  ],
  "sources": [
    {
      "id": "e1",
      "title": "Example pricing",
      "url": "https://example.org/pricing"
    }
  ],
  "markdown": "# Budget decision\n\n## Decision memo\n\n### Published amount\n\nStandard costs 20 credits. [e1][evidence-e1]\n\n**Uncertainty** Billing period is unspecified.\n\n## Sources\n\n- [Example pricing][evidence-e1]\n\n[evidence-e1]: <https://example.org/pricing>\n"
}
```
