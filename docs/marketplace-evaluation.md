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

The benchmark evaluates the same eight queries and evidence corpora with and without selection. The baseline includes the full evidence list. The selected arm applies a fixed evidence byte budget and serializes the same query and returned evidence using the same compact JSON format. Both arms count tokens with `cl100k_base` from `tiktoken` 0.12.0. Each selected case is run five times. Process timing includes JSON transport and Python startup. The token totals exclude tool envelopes and model messages. The fixture includes four development cases and four held-out cases. Held-out cases were excluded from optimizer tuning.

| Split | Cases | Full context tokens | Selected context tokens | Reduction | Evidence recalled |
| --- | ---: | ---: | ---: | ---: | --- |
| Development | 4 | 3,820 | 1,089 | 71.5% | 6/6 in both arms |
| Held-out | 4 | 4,040 | 988 | 75.5% | 5/5 full, 4/5 selected |
| All | 8 | 7,860 | 2,077 | 73.6% | 11/11 full, 10/11 selected |

The selected arm preserved the exact expected fact substring for each retrieved ground-truth record. The worst case retrieved zero of one required answer records. The query used a colloquial service alias and the corresponding title and excerpt had no literal keyword overlap. A host can ask for the service name, retrieve the record using authorized search, or mark a known evidence ID as required. When those options fail, it should disclose insufficient evidence. The benchmark exceeds the 25% token reduction target, with a measurable recall regression that keeps the release gate open.

The recorded median selected subprocess time was 19.3 ms on macOS arm64 with Python 3.12.12. [Raw deterministic context results](../benchmarks/context-results.json) include model-independent evidence metrics, per-run timing samples and source and fixture hashes.

## Local model comparison

```sh
python -m benchmarks.local_model --output output/local-model-results.json
```

Run this optional benchmark with the exact `qwen3:4b-instruct-2507-q4_K_M` model already present in Ollama's local cache. The script starts a temporary loopback server, verifies cloud mode is disabled and the model is cached, and shuts down the server after the comparison. The measured environment used Ollama 0.32.5 with the model digest recorded in the raw data. Both arms use an identical prompt and JSON output schema with a fixed seed, temperature zero, a 4,096-token context window and a 180-token output limit. Each arm generates once per case, with alternating arm order. Ollama reports actual prompt and generation tokens. [Ollama local mode](https://docs.ollama.com/faq), [generation metrics](https://docs.ollama.com/api/generate).

| Metric | Full context | Selected context |
| --- | ---: | ---: |
| Actual input tokens | 9,452 | 2,970 |
| Actual output tokens | 273 | 233 |
| Expected facts in cited answers | 9/11 | 8/11 |
| Expected held-out facts in cited answers | 4/5 | 4/5 |
| Quote and source ID matches | 10/10 | 8/8 |
| Valid structured responses | 8/8 | 8/8 |
| Abstentions | 0 | 2 |
| Median generation time | 2.04 s | 1.12 s |

Selection reduced input tokens by 68.6%. The model abstained on the selected alias case after the optimizer dropped its relevant record. The full-context model instead cited a different record about a 12-day policy. That quote matched its source, but the expected policy was 17 days. Selection also caused a development-case abstention even though the expected records were present. Their presence alone did not ensure the model used them. This small paired run measures one local model's extraction behavior. It leaves model variability, general citation validity, external tools and marketplace latency unverified. [Raw local model results](../benchmarks/local-model-results.json).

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
