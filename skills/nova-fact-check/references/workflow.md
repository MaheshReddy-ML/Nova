# Fact Check workflow

The deterministic result is `supported`, `contradicted`, `partially_supported`, `insufficient_evidence` or `outdated`. A live support/contradiction mix returns partially supported. With a max age, undated and stale passages do not contribute eligible relations. With no eligible relation, stale passages yield outdated. Record the URL and dates from the original evidence record rather than inferring missing dates.

Evidence records carry unique `id`, source `url`, `title`, verbatim `excerpt`, ISO `retrieved_at` and `source_type` (primary or secondary). Optional `published_at` must be supported by the source. The helper checks format and references. Inspecting the original source remains the host's responsibility.

## Local example

Run `python3 -I scripts/verify.py < request.json` from the skill directory or pass the script body and JSON through the host's supported script interface. It reads a single UTF-8 JSON object up to 2 MiB and returns one JSON object. Invalid input exits 2 with a structured error. Successful output can be handed to another workflow as evidence, a checkpoint, or a report as appropriate.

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
  "claims": [
    {
      "id": "c1",
      "text": "Standard costs 20 credits.",
      "findings": [
        {
          "evidence_id": "e1",
          "relation": "supports",
          "quote": "Standard costs 20 credits."
        }
      ]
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
  "claims": [
    {
      "id": "c1",
      "text": "Standard costs 20 credits.",
      "status": "supported",
      "findings": [
        {
          "evidence_id": "e1",
          "relation": "supports",
          "quote": "Standard costs 20 credits.",
          "freshness": "eligible"
        }
      ]
    }
  ],
  "as_of": "2026-12-03"
}
```
