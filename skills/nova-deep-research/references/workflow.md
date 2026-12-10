# Deep Research workflow

Use `as_of` to reject impossible future retrieval dates and optional `max_age_days` to flag stale publications. An undated source remains marked undated. Deduplication ignores fragments and UTM tags but preserves distinct excerpts, attribution, and IDs for the surviving records. Prioritize direct primary evidence relevant to the question. Keep secondary evidence when it adds a distinct independent account. Agensi may offer `agensi:google.serp.organic` and `scrapegraphai.web.scrape`; use host tools only within their permissions and price approval.

Evidence records carry unique `id`, source `url`, `title`, verbatim `excerpt`, ISO `retrieved_at` and `source_type` (primary or secondary). Optional `published_at` must be supported by the source. The helper checks format and references. Inspecting the original source remains the host's responsibility.

For Agensi tools, discover attached capabilities, inspect the exact inputs and quote in the host, obtain explicit approval for the charge, and only then run it. Poll the original call if delivery is uncertain. Use native authorized search, supplied documents or a text deliverable when tools are unavailable.

## Local example

Run `python3 -I scripts/evidence.py < request.json` from the skill directory or pass the script body and JSON through the host's supported script interface. It reads a single UTF-8 JSON object up to 2 MiB and returns one JSON object. Invalid input exits 2 with a structured error. Successful output can be handed to another workflow as evidence, a checkpoint, or a report as appropriate.

Example request using fictional material

```json
{
  "version": 1,
  "query": "What does Standard cost?",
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
  "as_of": "2026-12-03",
  "max_age_days": 120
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
  "duplicates": [],
  "stale_ids": [],
  "undated_ids": []
}
```
