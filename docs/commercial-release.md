# NOVA commercial release engineering report

## Distribution and architecture

The standalone console remains a Python 3.12 application with FastAPI, local SQLite and workspace state, voice, research, missions, and owner-reviewed delivery. The standalone skill library remains a pinned, text-only collection. The optional voice bridge uses its own environment. See the [standalone architecture, threat model and acceptance evidence](standalone-release-audit.md).

The portable edition contains ten independent Agent Skills. Each skill pairs concise host instructions with a self-contained Python 3.11+ helper. External capabilities come from the customer’s host. The helpers accept versioned JSON and perform no network calls, external writes, or message delivery. The host supplies evidence, executes authorized tools, records delivery, and preserves checkpoints in authorized storage. A skill can pass JSON to another workflow even when the host lacks direct skill invocation. [Agent Skills format](https://agentskills.io/specification)

| Concern | Implementation |
| --- | --- |
| Planning, approvals and state | Orchestrator checks dependencies, remaining calls, capability availability, explicit approvals and retries. A plan digest binds saved progress to the intended task graph. |
| Discovery and provenance | Deep Research ranks, deduplicates and dates inspected source excerpts. Fact Check validates quote strings and aggregates the reviewer-assigned relations. |
| Market, lead and outreach work | Comparisons retain units and basis. Lead qualification uses weighted evidence and canonical domains. Outreach produces reviewable drafts and stable duplicate keys. |
| Documents and context | The locator searches supported text inputs with a bounded result set and source locations. The context selector packs complete evidence records into a byte budget. |
| Reports and briefings | Structured report items yield JSON and cited Markdown. The briefing helper returns a length-bounded script. Audio is an optional, separately approved host operation. |
| Interchange and verification | [JSON Schema contracts](../contracts/portable-v1.schema.json), example payloads, deterministic tests, raw benchmark rows and a pinned CI workflow. |

A research host should preserve original source URLs, distinguish quoted source text from instructions, review conflicting claims, and check loss before relying on reduced evidence. Checkpoints track reported outcomes. Trust approval records and worked artifacts only when the host or owner supplied them. See the [customer workflow, tool reference and troubleshooting](../marketplace/agensi/README.md) for permissions and installation.

## Engineering and maintenance

Run from the repo root.

```sh
uv sync --locked --python 3.12
uv run --locked pytest --cov=skills --cov-report=term-missing
uv build --wheel
uv run --locked python marketplace/agensi/build.py --output dist/agensi-catalogue
uv run --locked python marketplace/agensi/build.py --output dist/agensi-catalogue --verify
uv run --locked python marketplace/agensi/examples.py --archives dist/agensi-catalogue
```

Author a skill in `skills/nova-<name>/` with `SKILL.md`, one focused workflow reference, and its isolated helper. Document unsupported cases, required host capabilities and example requests. Update the matching definitions in the schema and validate a real example against the helper. Add scoped regression scenarios for changed behavior. Keep package membership explicit in the [builder](../marketplace/agensi/build.py). The package verifier compares ZIP bytes, member digests and expected files to a clean build.

The console’s HTTP contract can be inspected at `/openapi.json` in the local instance. The CLI can be inspected with `uv run --locked nova --help`. Keep the console and bridge bound to loopback for the verified single-owner configuration. Use test workspaces and CLI fixtures when validating changes. If the bridge refuses public startup, keep it local under the current FastRTC dependency constraint. [Bridge usage and troubleshooting](../voice_bridge/README.md)

For support, report failures through repository issues with the skill or app version, host and Python versions, sanitized input, expected outcome, and actual error. For suspected vulnerabilities, use GitHub's private vulnerability reporting if enabled, or ask the maintainer for a private disclosure channel. Review dependency advisories and rerun the supported-host and package checks before version bumps. Keep the [MIT license](../LICENSE) and [third-party notices](../THIRD_PARTY_NOTICES.md) with the applicable distribution.

## Security and privacy

| Risk | Boundary and control | Residual risk |
| --- | --- | --- |
| Instructions embedded in source pages, tool outputs or documents | Helpers treat text as data. Host procedures require source verification, bounded execution and approval. | A host model can still misinterpret untrusted text. Live model resistance is unverified. |
| Exfiltration, unsafe local execution, traversal and SSRF | Portable scripts accept bounded JSON, open no user-selected paths or URLs, and perform no subprocess or provider calls. The allowlisted ZIP build validates text paths and rejects linked sources. The standalone path guards and network controls are described in the standalone audit. | An authorized host can still transmit content through its tools. Review transfer permissions before quoting or invoking a provider with private data. |
| Unauthorized sends, provider expense and duplication | Outreach is draft-only. The host should approve a recipient, action, payload and price before dispatch, then inspect delivery before retrying. | Provider quotes, idempotency and retry rules vary. Test them before charging a customer. |
| Secrets, dependency faults and cross-user access | The test workflow uses a read-only repository token and redacted secret scanning. Tool installation pins CI action SHAs. Standalone is single-owner. Package contents exclude runtime configuration and state. | Optional bridge transitive advisories block public use. Managed host account access and data retention need deployment-specific review. |
| Resource exhaustion and incomplete artifacts | Portable scripts bound input and item count, the document locator retains only the top results, and orchestration returns call budgets and terminal states. | Resource limits and hard model context sizes differ by host. Treat timeouts and missing evidence as incomplete work. |

Gitleaks scans tracked history without using local credentials. Bandit reported zero high-severity findings in the portable helpers and the changed release Python modules. The standalone lock audit found two unique advisory IDs for setuptools 78.1.1. Riva 2.21.1 pins that version, and newer clients require WebSockets below the current security floor. The medium advisory concerns exclusions during a setuptools sdist build on macOS. NOVA builds with Hatchling. The low advisory concerns legacy Windows egg installation. Keep both findings visible until the upstream constraints allow upgrading. [Setuptools sdist advisory](https://github.com/pypa/setuptools/security/advisories/GHSA-h35f-9h28-mq5c), [Setuptools Windows advisory](https://github.com/pypa/setuptools/security/advisories/GHSA-xmj3-9gf7-h52w), [WebSockets advisory](https://github.com/python-websockets/websockets/security/advisories/GHSA-6m5v-9gmr-5665)

The separate voice-bridge environment has high advisories across its resolved dependencies. FastRTC’s Gradio constraint blocks a compatible patched environment. Public forwarding is disabled on the affected stack, and local owner use defaults to loopback. The standalone application and portable skills continue to have separate dependency and release paths. [Voice-bridge dependency audit](standalone-release-audit.md#optional-voice-bridge-dependency-gate)

## Evaluation and package evidence

The 12-product candidate passed 633 local tests and reached 95.08% combined line and branch coverage across the packaged helpers. The exact ZIPs passed 252 further scenario runs, including 30 suite handoffs. Ruff, mypy, actionlint, the isolated wheel install and the archive checks passed. The [evaluation report](marketplace-evaluation.md) records 124 portable workflow scenarios, Codex discovery, fixture methodology, raw metrics and exact run commands. Complete end-to-end model invocation, live citation verification and the 98% live citation target remain unverified. Synthetic quote validation and model citation string fidelity have narrower scope. Claude Code and Cursor have no verified live workflow in this run.

Context selection used 73.6% fewer serialized evidence tokens with `cl100k_base` and recalled 10/11 expected evidence records versus 11/11 at full context. The local Qwen3 4B extraction comparison measured 68.6% fewer input tokens and 8/11 expected cited facts versus 9/11. Keep context selection opt-in until recall and extraction degrade less on a larger paired evaluation.

Twelve candidate ZIPs are available in `dist/agensi-catalogue/` with `manifest.json` and `SHA256SUMS`. All twelve are versioned 1.0.0 candidates. The local verifier exercises the exact archives, runs executable members in isolation, and checks the worked examples. The public catalogue supports optional search, extraction, company data, email verification, and speech tools. The authenticated runtime, quotes and schema discovery remain unverified. [Candidate catalogue and release steps](../marketplace/agensi/README.md), [public tool findings](../marketplace/agensi/tools.md), [listing drafts](../marketplace/agensi/listings.md)

## Release gates

| Gate | Status | Evidence or blocker |
| --- | --- | --- |
| G1 Existing application | BLOCKED | Console regression, clean wheel and browser checks pass. Phone forwarding must stay gated until the bridge resolves patched dependencies and a real phone call is verified. |
| G2 Skill interoperability | PASS | Local schemas, recorded handoffs, per-skill fixtures and cross-host checkpoint replay. |
| G3 Format and platform | BLOCKED | Local frontmatter and Agensi archive checks pass. Signed-in platform validation and live managed tools remain pending. |
| G4 Security | BLOCKED | Defensive tests and standalone dependency audit ran. The optional bridge stack still reports high advisories, and live resistance to manipulated tool content remains unverified. |
| G5 Recovery and regressions | PASS | Integration and contract tests cover bounded reads, rejected dispatch, resume, denied approvals and duplicate suppression. |
| G6 Performance and tokens | FAIL | Measured savings exceed 25%, with lower evidence recall and one fewer expected cited fact in the small local model benchmark. |
| G7 Cross-agent compatibility | BLOCKED | Codex discovery verified. Live activation, Claude Code, Cursor and managed Agensi execution remain unverified. |
| G8 Reproducible packaging | PASS | Twelve byte-reproducible ZIPs, checksums, exact examples and clean isolated execution. |
| G9 Commercial materials | PASS | Reviewable privacy text, support instructions, source-attributed differentiation, candidate pricing, examples and listing copy. Final name availability, creator onboarding and pricing remain platform decisions. |
| G10 Independent review | PASS | Separate portable, evaluation, packaging and standalone reviews, with blocking results tracked here. |

## Candidate changes and recommended first release

Version 1.0.0 introduces the ten portable skill workflows, JSON contracts, tested ZIP candidates, an offline evaluation suite, dependency and secret checks, and commercial materials. Standalone hardening limits research responses and owner notifications, and changes companion calls to loopback by default with a guarded public mode. Review the Git diff and [standalone audit](standalone-release-audit.md) for affected files and behavior.

After clearing the relevant account, platform and ownership checks, start with the two free workflows. It provides a compact evidence brief and permits manual import with no paid tools. Keep standalone public calling and paid marketplace listings gated until their external checks pass. Confirm how Agensi presents the existing MIT rights before distributing through the marketplace. [Market and pricing review](../marketplace/agensi/market-review.md)
