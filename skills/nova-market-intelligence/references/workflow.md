# Market Intelligence workflow

An entry carries `company`, `metric`, `value`, `unit`, and `evidence_id`. Add `basis` for an interval, region, tier or tax treatment. Optional `status` is observed, estimate or interpretation. Normalize labels consistently before running. A pricing range may be text with an explicit unit. Keep missing values as a separate gap list, never as zero.

Evidence records carry unique `id`, source `url`, `title`, verbatim `excerpt`, ISO `retrieved_at` and `source_type` (primary or secondary). Optional `published_at` must be supported by the source. The helper checks format and references. Inspecting the original source remains the host's responsibility.

## Local example

Run `python3 -I scripts/compare.py < request.json` from the skill directory or pass the script body and JSON through the host's supported script interface. It reads a single UTF-8 JSON object up to 2 MiB and returns one JSON object. Invalid input exits 2 with a structured error. Successful output can be handed to another workflow as evidence, a checkpoint, or a report as appropriate.

Example request using fictional material

```json
{
  "version": 1,
  "as_of": "2026-12-03",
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
  "entries": [
    {
      "company": "Example",
      "metric": "Standard plan",
      "value": 20,
      "unit": "credits",
      "basis": "per seat",
      "status": "observed",
      "evidence_id": "e1"
    }
  ]
}
```

Actual local-helper response

```json
{
  "version": 1,
  "as_of": "2026-12-03",
  "comparisons": [
    {
      "metric": "Standard plan",
      "unit": "credits",
      "entries": [
        {
          "company": "Example",
          "metric": "Standard plan",
          "value": 20,
          "unit": "credits",
          "evidence_id": "e1",
          "basis": "per seat",
          "status": "observed"
        }
      ],
      "basis": "per seat"
    }
  ]
}
```
