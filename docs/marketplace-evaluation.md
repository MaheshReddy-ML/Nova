# Marketplace evaluation

The portable suite checks isolated script behavior, local host discovery, deterministic context selection, and local model extraction. Each uses synthetic inputs. Live tool access and model activation within a marketplace agent require separate verification.

## Portable script scenarios

Run from the repository root with Python 3.12.

```sh
python -m evaluations.run --json output/portable-evaluation-results.json
uv run --locked python -m pytest tests/test_marketplace_evaluation.py
```

The catalogue contains 124 scenarios across the ten skills. All 124 passed on macOS arm64 under Python 3.11, 3.12 and 3.14. This checks the portable tools separately from standalone Nova's Python 3.12 environment. The pytest suite also checks malformed byte-level requests, evidence-field validation, stable ranking at the document result cap, and replay of a previously drafted outreach key.

The standalone evaluator copies one executable into a clean temporary directory, runs it with Python isolation and an allowlisted environment, and passes JSON on standard input. The pytest suite applies the same scenario contracts to the source entry points from temporary working directories so the coverage collector can follow the original files. Checks cover exit code, JSON shape at asserted paths, and scenario-specific results. Cases cover normal workflows, malformed inputs, conflicting and stale sources, missing evidence, unequal comparison units, long or unsupported documents, output budgets, missing capabilities, interrupted checkpoints, approval denial, and repeat-draft suppression. Document instruction samples remain data when returned as evidence.

Accepted fact-check scenarios assert all seven supplied evidence IDs and exact quote strings. Unregistered references and an invented quote are rejected. This establishes synthetic citation fidelity, while public URL availability and whether a live source supports a live claim remain outside this score. A platform can satisfy citation formatting and still cite evidence that does not answer the question.

The focused evaluation, contract and package suite reported 93% combined statement and branch coverage across the ten release scripts. Coverage varied by skill. The score is scoped to the portable helpers and does not include test evidence for standalone Nova or marketplace execution.

## Context selection benchmark

```sh
uv run --isolated --no-project --python 3.12 --with tiktoken==0.12.0 \
  python -m benchmarks.context --output output/context-results.json
```

The benchmark evaluates the same eight queries and evidence corpora with and without selection. The baseline includes the full evidence list. The selected arm applies a fixed evidence byte budget and serializes the same query and returned evidence using the same compact JSON format. Both arms count tokens with `cl100k_base` from `tiktoken` 0.12.0. Each selected case is run five times. Process timing includes JSON transport and Python startup. The token totals exclude tool envelopes and model messages. The fixture includes four development cases and four held-out cases. The original evaluation excluded held-out cases from tuning.

The updated selector retained all 11 expected evidence records and preserved the exact fact text in those records. Selection used 2,131 tokens versus 7,860 with full evidence, a 72.9% reduction. The original fixture contains four development and four previously held-out cases. The duration recovery fix was informed by an observed failure on that fixture, so this rerun is a regression check. [Raw deterministic context results](../benchmarks/context-results.json).

## Local model comparison

```sh
uv run --locked python -m benchmarks.local_model --output output/local-model-results.json
```

The experiment used the cached `qwen3:4b-instruct-2507-q4_K_M` model with Ollama in loopback-only mode. Both arms used the same prompt and schema, a fixed seed, a 4,096-token context window and a 180-token output limit. When the selected arm abstained or failed citation verification, it retried once using the full supplied evidence. Both attempts count toward token and timing totals.

| Metric | Full context | Selected with recovery |
| --- | ---: | ---: |
| Actual input tokens | 9,452 | 5,358 |
| Actual output tokens | 273 | 287 |
| Expected facts in cited answers | 9/11 | 9/11 |
| Expected facts in the four originally held-out cases | 4/5 | 4/5 |
| Quote and source ID matches | 10/10 | 10/10 |
| Generation calls | 8 | 10 |

Selection with recovery reduced input tokens by 43.3%. The two systems missed the same expected facts. The measurements cover eight synthetic cases on one local model. Managed execution and performance with new inputs remain unverified. [Raw local model results](../benchmarks/local-model-results.json).

## Host compatibility

| Target | Discovery | Basic executable workflow | Live host model and optional tools |
| --- | --- | --- | --- |
| Codex CLI 0.176.0-alpha.10 | Verified 10/10 in a clean project, zero Nova skills in the control | Same standalone script suite passed | Unverified |
| Claude Code | Unverified in this environment | Requires host command permission or external Python | Unverified |
| Cursor | Unverified in this environment | Requires host command permission or external Python | Unverified |
| Other Agent Skills hosts | Unverified individually | Supported format alone does not establish an executable runtime | Unverified |
| Agensi | Creator workspace unverified | Local candidate ZIP tests are documented with the packaging workflow | Managed attachments, billing and isolated execution unverified |

The Codex probe uses the installed app server and `skills/list`. It does not start a model turn or alter persistent skill settings. The positive project contains the ten skills under `.agents/skills`. The negative project has no packaged skills. These checks establish discovery and non-discovery in the two directories. Trigger quality and model-selected invocation were outside the probe. [Codex App Server](https://learn.chatgpt.com/docs/app-server), [Claude Code skills](https://code.claude.com/docs/en/skills), [Cursor Agent Skills release notes](https://cursor.com/changelog/2-4).

A separate read-only Codex OSS probe installed the Fact Check skill in a temporary directory and attempted an explicit skill request and an unrelated arithmetic control with the same cached model through loopback. Both requests exceeded a 27-second bound. A loopback provider diagnostic then reported missing model metadata, excluded skills from its context budget and failed the turn. No model-controlled invocation or non-invocation was established.

```sh
python -m evaluations.codex_discovery --json output/codex-discovery-results.json
```

[Recorded Codex discovery results](../evaluations/codex-discovery-results.json) contain skill names and the CLI version.
