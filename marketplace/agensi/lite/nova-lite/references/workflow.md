# Evidence brief workflow

Gather the question, decision owner or audience, any geographic scope, the date and a maximum age for sources if timeliness affects the decision. Use publication dates from the sources and the actual date when they were read. Leave `published_at` absent when a source has no date. Search snippets are leads for reading the original and do not belong in `records`.

Pass `version: 1`, `query`, an ISO date `as_of`, and `records` to `scripts/evidence.py` as UTF-8 JSON on standard input. An optional integer `max_age_days` compares known publication dates with `as_of`. Each record has a unique `id`, original `url`, `title`, short `excerpt`, ISO `retrieved_at`, and `source_type` (`primary` or `secondary`). Add `published_at` only when observed. Preserving a second distinct passage from one page is useful when it supports a different condition. The same passage at the same normalized URL contributes one record.

For an isolated Agensi tool session, obtain the published script with the host file tool, run that unchanged source from a temporary file and pass only the JSON as data. Do not interpolate excerpts into shell commands. The helper returns ordered `records`, `duplicates`, `stale_ids`, and `undated_ids`. A nonzero exit with `error.code: invalid_input` means the helper rejected the request. Correct the named input or provide a partial brief with the missing evidence identified.

## Optional Agensi search

1. Confirm that the required tool is attached to the loaded listing. Use `find_tools` with its exact ID for the current parameter schema. For `agensi:google.serp.organic`, send a focused `q` and small initial `limit`, such as 5. Treat returned `results` as discovery leads and select only the public pages you need to inspect.
2. For `scrapegraphai.web.scrape`, use the runtime schema to pass one public HTML URL. Capture the relevant passage from the returned Markdown. Skip logins, paywalls, private networks, presigned URLs, and pages whose access rules disallow extraction.
3. Use `quote_tool` before any chargeable call. Show the user the actual quote, what will be sent and which actions it covers. Wait for explicit approval within the quote's validity period. Check `quote_status` if completion is ambiguous before attempting again. Use independently available host browsing or supplied excerpts if paid tools are unavailable or declined.

## Brief format

- **Decision and answer**. One decision and a recommendation, or the evidence needed to reach one.
- **What supports it**. The minimum facts with evidence IDs, source URLs, and dates.
- **What could change it**. Unresolved contradictions, scope or date limits, and assumptions.
- **Next check**. One concrete verification that would resolve the largest gap.
