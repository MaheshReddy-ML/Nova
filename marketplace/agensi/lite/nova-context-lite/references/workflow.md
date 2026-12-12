# Context Lite input and review

Run `python3 -I scripts/compact.py < request.json` or provide the standalone script and input through the host's runner. The helper reads one JSON object from stdin and writes one result. Invalid input exits 2 with `error.code` set to `invalid_input`. The input limit is 1 MiB.

| Input | Meaning |
| --- | --- |
| `version` | Integer 1 |
| `query` | Nonempty question or topic |
| `blocks` | Up to 200 objects with a unique `id`, `text` of up to 8,000 characters, and optional `source` |
| `keep_ids` | Optional list of supplied IDs to retain |
| `max_blocks` | Optional result count from 1 to 200, default 8 |

Copy only the equivalent passages into a deduplication comparison. The helper normalizes case and whitespace for comparison, and preserves original kept text. Different source URLs remain separate so identical claims from different sources retain their provenance. A pinned record wins its duplicate group. Multiple explicitly pinned aliases stay in the output.

The result includes each retained passage, a `match_count` and an extracted `summary` sentence, along with `duplicates`, `omitted_ids` and `metrics`. Order follows the pins, then lexical relevance with input order as the tie-breaker. Check whether the excerpt omits a nearby exception. Recover omitted text from the original notes. Byte and whitespace-delimited word counts cover block text alone and exclude the JSON wrapper, summaries and metadata. They are separate from the target model's token count.

An example input includes one payout-policy passage, a repeated copy from the same source and unrelated package text. Set `max_blocks` to 1 to retain the payout passage and inspect the two dispositions before using the handoff.
