# Smart Outreach workflow

The duplicate key is a hash of normalized sender, business domain and stage. Pass prior authorized send keys as `sent_keys`. The key is a conservative campaign-independent guard and does not create a send log or imply delivery. Send outside the skill only when separately authorized, and record success only after a delivery receipt or host confirmation.

Evidence records carry unique `id`, source `url`, `title`, verbatim `excerpt`, ISO `retrieved_at` and `source_type` (primary or secondary). Optional `published_at` must be supported by the source. The helper checks format and references. Inspecting the original source remains the host's responsibility.

## Local example

Run `python3 -I scripts/draft.py < request.json` from the skill directory or pass the script body and JSON through the host's supported script interface. It reads a single UTF-8 JSON object up to 2 MiB and returns one JSON object. Invalid input exits 2 with a structured error. Successful output can be handed to another workflow as evidence, a checkpoint, or a report as appropriate.

Example request using fictional material

```json
{
  "version": 1,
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
  "lead": {
    "company": "Example",
    "domain": "example.org"
  },
  "sender": "Ari",
  "offer": "I can prepare a one-page pricing comparison.",
  "call_to_action": "Would that be useful?",
  "observation": {
    "text": "Standard costs 20 credits.",
    "evidence_id": "e1"
  },
  "tone": "consultative"
}
```

Local-helper response excerpt. The full result also contains a SHA-256 duplicate key.

```json
{
  "version": 1,

  "status": "draft",
  "subject": "A question for Example",
  "body": "Hello Example team,\n\nI’m reaching out with a specific observation. Your public material states: “Standard costs 20 credits.”\n\nIt made me wonder whether this would be useful.\n\nI can prepare a one-page pricing comparison.\n\nWould that be useful?\n\nAri",
  "evidence_ids": [
    "e1"
  ]
}
```
