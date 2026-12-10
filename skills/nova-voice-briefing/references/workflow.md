# Voice Briefing workflow

The word budget includes the title. Sections are accepted as a prefix, preserving their order and evidence IDs. If no sections fit, shorten them or increase a user-approved budget. Agensi may offer `elevenlabs:voices` and `elevenlabs:text-to-speech` with a licensed stock voice. Inspect runtime permissions, quote and signed output. Keep sensitive text local unless its transfer is explicitly authorized.

Evidence records carry unique `id`, source `url`, `title`, verbatim `excerpt`, ISO `retrieved_at` and `source_type` (primary or secondary). Optional `published_at` must be supported by the source. The helper checks format and references. Inspecting the original source remains the host's responsibility.

For Agensi tools, discover attached capabilities, inspect the exact inputs and quote in the host, obtain explicit approval for the charge, and only then run it. Poll the original call if delivery is uncertain. Use native authorized search, supplied documents or a text deliverable when tools are unavailable.

## Local example

Run `python3 -I scripts/brief.py < request.json` from the skill directory or pass the script body and JSON through the host's supported script interface. It reads a single UTF-8 JSON object up to 2 MiB and returns one JSON object. Invalid input exits 2 with a structured error. Successful output can be handed to another workflow as evidence, a checkpoint, or a report as appropriate.

Example request using fictional material

```json
{
  "version": 1,
  "title": "Standard pricing update",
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
  "sections": [
    {
      "text": "The published Standard plan costs twenty credits.",
      "evidence_ids": [
        "e1"
      ]
    }
  ],
  "max_words": 50
}
```

Actual local-helper response

```json
{
  "version": 1,
  "script": "Standard pricing update\n\nThe published Standard plan costs twenty credits.",
  "words": 10,
  "evidence_ids": [
    "e1"
  ],
  "omitted_count": 0
}
```
