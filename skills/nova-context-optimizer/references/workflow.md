# Context Optimizer workflow

The historical field name `budget_chars` denotes UTF-8 bytes of compact serialized records, including JSON brackets and delimiters. `used_chars` uses the same unit. Required records stay intact, or the request fails if they cannot fit. After pinned evidence, whole records are ranked on word overlap, source type and date. For an explicit duration question, numerical time intervals in an excerpt take priority. Verify that the interval applies to the entity and event in the question before citing it. Budget each research subquestion separately when needed. Provide up to 12 verified alternate names or search phrases in optional `aliases` (200 characters each). The helper ranks against those terms and the original query within the same budget. If the source or alias is unknown, review omitted IDs or retrieve additional evidence before answering.

Evidence records carry unique `id`, source `url`, `title`, verbatim `excerpt`, ISO `retrieved_at` and `source_type` (primary or secondary). Optional `published_at` must be supported by the source. The helper checks format and references. Inspecting the original source remains the host's responsibility.

## Local example

Run `python3 -I scripts/select.py < request.json` from the skill directory or pass the script body and JSON through the host's supported script interface. It reads a single UTF-8 JSON object up to 2 MiB and returns one JSON object. Invalid input exits 2 with a structured error. Successful output can be handed to another workflow as evidence, a checkpoint, or a report as appropriate.

Example request using fictional material

```json
{
  "version": 1,
  "query": "pricing credits",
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
  "required_ids": [
    "e1"
  ],
  "budget_chars": 500
}
```

Actual local-helper response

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
      "source_type": "primary",
      "published_at": "2026-11-03"
    }
  ],
  "omitted_ids": [],
  "used_chars": 194,
  "budget_chars": 500,
  "required_count": 1
}
```
