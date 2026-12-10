# Document Intelligence workflow

Inputs are `text`, `markdown`, `csv` or `json`. Text locations are one-based lines, CSV locations are physical line spans, and JSON locations are JSON Pointers (empty for a scalar root). Hits are ranked on word overlap. Use separate queries for synonyms and check the omitted count and truncation markers. A lack of hits does not establish absence.

## Local example

Run `python3 -I scripts/extract.py < request.json` from the skill directory or pass the script body and JSON through the host's supported script interface. It reads a single UTF-8 JSON object up to 2 MiB and returns one JSON object. Invalid input exits 2 with a structured error. Successful output can be handed to another workflow as evidence, a checkpoint, or a report as appropriate.

Example request using fictional material

```json
{
  "version": 1,
  "query": "renewal",
  "documents": [
    {
      "id": "policy",
      "title": "Renewal policy",
      "format": "text",
      "content": "Last updated November.\nRenewal requires written consent."
    }
  ],
  "max_matches": 3
}
```

Actual local-helper response

```json
{
  "version": 1,
  "matches": [
    {
      "document_id": "policy",
      "format": "text",
      "location": "2",
      "text": "Renewal requires written consent.",
      "truncated": false
    }
  ],
  "unsupported_ids": [],
  "unmatched_ids": [],
  "omitted_matches": 0
}
```
