# Nova Agensi release candidates

The skill edition uses text instructions and standalone Python scripts. Its packages have no runtime dependency on the NOVA console, the creator's accounts or a hosted service. Keep the buyer-facing listing drafts separate from creator notes and sources.

| Archive | Contents | Listing plan |
| --- | --- | --- |
| `nova-lite.zip` | A short public-source brief for one decision | Free pilot |
| `nova-deep-research.zip` | Source discovery and an evidence ledger for multi-question research | Premium candidate |
| `nova-market-intelligence.zip` | Competitor comparisons with evidence, dates and units | Premium candidate |
| `nova-outreach-intelligence.zip` | Lead qualification and outreach drafts for review | Premium pack candidate |
| `nova-intelligence-suite.zip` | Ten skills from task routing to evidence, writing and briefings | Premium pack candidate |

Build and verify from the repository root using the locked project environment.

```sh
uv run --locked python marketplace/agensi/build.py --output dist/agensi
uv run --locked python marketplace/agensi/build.py --output dist/agensi --verify
uv run --locked python marketplace/agensi/examples.py --archives dist/agensi > dist/agensi-example-results.json
uv run --locked python -m pytest -q tests/test_agensi_packaging.py
```

`manifest.json` records the version, member paths and SHA-256 digests of the files and ZIPs. `SHA256SUMS` covers the ZIPs and manifest. Both commands validate the reviewed source membership for every archive. Fixed timestamps, Unix file modes, ordered entries and stored ZIP entries make outputs reproducible across runs, including when compression libraries change. The output directory is a local build artifact.

Only the named source script, instructions, workflow reference, MIT licence and where applicable a pack README and shared handoff guide are shipped. Each script operates on its own and reads data through standard input. The suite delivers a skill's own files and `shared/artifacts.md` without asking a buyer to install NOVA Standalone. The individual-skill ZIP layout puts `SKILL.md` at the root. Extract a single ZIP under its skill name if using a local Agent Skills host with directory-name matching. [Agent Skills specification](https://agentskills.io/specification) · [Agensi packaging](https://www.agensi.io/docs/packaging) · [Agensi file delivery](https://www.agensi.io/docs/how-agents-load-skills)

The examples read the released script bytes, copy one file at a time to a fresh temporary directory, and run Python in isolated mode without site packages. The inputs use public source excerpts checked on 2026-12-10 and a demo sender. This produces reproducible listing examples for all five archives without tool charges or outbound messages.

## Review before listing

1. Run the local build, tests and end-to-end archive samples. Inspect the final archive paths and `SHA256SUMS`. Verify every buyer-facing claim against the shipped files and supported hosts, then copy the relevant sections of [the listing drafts](listings.md) into the submission fields.
2. Check the creator dashboard for the five candidate names and the permissions inferred from each ZIP. Keep the smallest set of tools needed for demonstrated use. Packs are single listings with a shared attachment budget. Populate Requires explicitly with Python 3.11+ for the deterministic helper and any permissions actually required. [Website submission](https://www.agensi.io/docs/submit-on-the-website) · [Agensi tool attachment](https://www.agensi.io/docs/tools-in-skills)
3. Confirm ownership and the treatment of MIT permissions for users acquiring skills through Agensi. The creator FAQ permits owned or appropriately licensed open-source skills. The existing MIT notice is included in all ZIPs. Section 8.2 describes a separate personal-use licence for copies through the marketplace. Confirm how both are presented before a paid listing. [Creator FAQ](https://www.agensi.io/docs/creator-faq) · [Agensi terms](https://www.agensi.io/terms#8-intellectual-property)
4. The owner needs to authorize any submission and choose a payout method before a paid listing. The hosted scan, manual review and signed-in tool verification require the creator or an authorized testing session. Local format checks cover package structure and required fields. [Agensi seller guide](https://www.agensi.io/sell) · [Agensi submission and review](https://www.agensi.io/terms#6-listing-and-selling-skills)

Recommend the free decision-brief pilot first, followed by one focused paid candidate after creator review, a live host test and a review of early demand. Use the suite only when buyers need handoffs across multiple stages. [Market comparison and pricing](market-review.md)
