# NOVA MarketRadar

| Creator field | Value |
| --- | --- |
| ZIP filename | `nova-marketradar.zip` |
| Launch price | $4.99 one-time |
| Categories | Research & Analysis · Business & Operations |
| Search tags | competitor pricing matrix, product pricing, market positioning, comparable offers |
| Release version | 1.0.0 |

## Summary

Compare competitor prices, features or metrics with clear units, billing bases and a source for each row.

## What it does

- Group comparable values by metric, unit and billing basis.
- Keep observed values, estimates and interpretations distinguishable.
- Carry evidence IDs into a market comparison the buyer can inspect.

## Who it’s for

Founders and product managers refreshing a competitive landscape for pricing, customer segments or positioning.

## About this skill

A table can make monthly prices, lifetime prices and uncertain estimates look interchangeable. MarketRadar helps your agent define the customer, decision date and comparison basis. A deterministic helper groups like measurements and records the original evidence for each row. Use that matrix to guide an evidence-backed discussion of segments and positioning.

### Use cases

Compare SaaS pricing, review a product launch category, or assemble sourced evidence for a pricing change.

### Tools and compatibility

Requires a connected agent supporting Agensi skills. Python 3.11+ is needed to run the deterministic helper. Deterministic helper verified with isolated local Python. Codex skill discovery is covered separately for the source catalogue. Live Codex invocation, Claude Code, Cursor and managed Agensi execution remain unverified for this product.

`agensi:google.serp.organic` and `scrapegraphai.web.scrape` are optional candidates for source discovery and public page extraction. Hosted execution is unverified. The amount and approval requirements for optional hosted tools are separate from the listing price. Review the exact quote before any paid call.

### Permissions, hosts and files

No network access for the helper. Optional host browsing uses only approved source pages. If Agensi is connected, optional approved calls use Agensi’s managed registry. Read supplied or permitted public competitor evidence. No account scraping or filesystem writes.

## See it in action

**Example request** “Compare the one-time list prices for two competing research skills in USD.”

**Observed local result** The local comparator grouped two supplied listing prices under one metric and billing basis. On the December 10, 2026 snapshot it returned $5.00 for Deep Research and $4.99 for SourceCheck, each marked `observed` with a distinct evidence ID. The two rows can be checked independently. A monthly fee would remain in a different group.

**Local output excerpt**

```json
{
  "metric": "Listed product price",
  "unit": "USD",
  "basis": "one-time listing price",
  "entries": [
    {
      "company": "Deep Research: Cited, Cross-Checked Reports",
      "value": 5,
      "status": "observed",
      "evidence_id": "deep-research"
    },
    {
      "company": "SourceCheck Research Briefs",
      "value": 4.99,
      "status": "observed",
      "evidence_id": "sourcecheck"
    }
  ]
}
```

## Known limitations

The helper does not infer competitor sales or turn a price into a revenue estimate. Verify dates, taxes and plan scope before using figures commercially.

## Troubleshooting

If apparently comparable figures split into separate groups, inspect the declared unit, measurement and billing basis first. Contact the creator in Agensi with the version, a redacted input, the workflow step and the returned error.

## FAQ

Can I compare non-price data? Yes. Supply a distinct metric, unit and measurement basis.

## Changelog

1.0.0 · Adds the standalone observed and estimated market comparison matrix.
