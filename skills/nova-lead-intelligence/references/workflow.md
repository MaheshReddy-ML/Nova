# Lead Intelligence workflow

Each criterion has a positive weight and each verified criterion contributes its share of the total. A missing criterion contributes zero and should be explained as unknown when appropriate. A contact email must use the supplied business domain or a subdomain and appear in the bound excerpt. Agensi may offer `corpoapi.companies.registry.search` for covered business registries and `anymailfinder.people.email.verify` for an already-known authorized work address. Review location, authority, current cost, and result before use.

Evidence records carry unique `id`, source `url`, `title`, verbatim `excerpt`, ISO `retrieved_at` and `source_type` (primary or secondary). Optional `published_at` must be supported by the source. The helper checks format and references. Inspecting the original source remains the host's responsibility.

For Agensi tools, discover attached capabilities, inspect the exact inputs and quote in the host, obtain explicit approval for the charge, and only then run it. Poll the original call if delivery is uncertain. Use native authorized search, supplied documents or a text deliverable when tools are unavailable.

## Local example

Run `python3 -I scripts/qualify.py < request.json` from the skill directory or pass the script body and JSON through the host's supported script interface. It reads a single UTF-8 JSON object up to 2 MiB and returns one JSON object. Invalid input exits 2 with a structured error. Successful output can be handed to another workflow as evidence, a checkpoint, or a report as appropriate.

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
  "criteria": [
    {
      "id": "public-pricing",
      "weight": 4
    }
  ],
  "leads": [
    {
      "company": "Example",
      "domain": "example.org",
      "evidence_id": "e1",
      "criteria_ids": [
        "public-pricing"
      ]
    }
  ]
}
```

Actual local-helper response

```json
{
  "version": 1,
  "leads": [
    {
      "company": "Example",
      "domain": "example.org",
      "evidence_id": "e1",
      "criteria_ids": [
        "public-pricing"
      ],
      "score": 100.0
    }
  ],
  "duplicates": []
}
```
