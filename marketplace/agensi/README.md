# NOVA Agensi catalogue

The 12 intended listings use standalone, standard-library Python helpers and Agent Skills instructions. They operate independently of the NOVA console. See the [product catalogue, exact launch prices and listing drafts](listings.md), [launch plan](LAUNCH_PLAN.md), and [current requirements matrix](REQUIREMENTS_MATRIX.md).

Run from the repository root.

```sh
uv run --locked python marketplace/agensi/build.py
uv run --locked python marketplace/agensi/build.py --verify
uv run --locked python marketplace/agensi/preflight.py dist/agensi-catalogue/*.zip --json output/preflight.json
uv run --locked python -m marketplace.agensi.catalogue_qa --json output/catalogue-qa.json
uv run --locked python marketplace/agensi/examples.py > output/catalogue-examples.json
uv run --locked pytest --cov=skills --cov=marketplace/agensi/lite/nova-context-lite/scripts --cov-fail-under=90
```

Use a new output directory for reproducibility checks. The builder rejects obsolete or unexpected members in its output directory. The manifest records exact membership, file counts, prices and SHA-256 digests. Test cases, commercial evidence and brand materials stay outside the customer archives.

The standalone skills retain internal IDs and the suite bundles the ten paid and executive workflow directories. The single-skill ZIP places `SKILL.md` at the root. Extract under its frontmatter name if a local host requires directory-name matching. For the suite, each skill has independent scripts, plus a shared artifact guide. Outreach prepares drafts and uses no message send. [Agent Skills format](https://agentskills.io/specification) · [Agensi packaging](https://www.agensi.io/docs/packaging)

Use the [upload guide](UPLOAD_GUIDE.md) and the [release ledger](RELEASE_LEDGER.md) for qualification and submission status. Tool access and costs are managed in the user's host. A local preflight score and isolated Python execution do not establish Agensi approval or customer use. [Tool reference](tools.md)
