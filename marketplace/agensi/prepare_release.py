"""Assemble the reviewed desktop release from hash-matched QA and archives."""

import argparse
import csv
import json
import re
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

from build import DEFAULT_OUTPUT, ROOT, SCRIPTS, sha256, verify_release

MARKETPLACE = ROOT / "marketplace/agensi"
BLOCKERS = {
    "nova-context-engine": "Measured evidence recall and cited-fact coverage declined against full context.",
    "nova-voice-briefing": "The required managed voice integration has no authorized end-to-end execution yet.",
    "nova-intelligence-suite": (
        "Inherits the Context Engine and Voice Briefing gates. Confirm marketplace acceptance of the "
        "overlapping standalone skills, or use an eligible native bundle."
    ),
}
TOOLS = {
    "nova-research-lite": "Optional public search and HTML extraction",
    "nova-deeptrace-research": "Optional public search and HTML extraction",
    "nova-marketradar": "Optional public search and HTML extraction",
    "nova-lead-intelligence": "Optional registry and authorized work-email verification",
    "nova-voice-briefing": "Voice catalogue and stock-voice synthesis",
    "nova-intelligence-suite": "Optional search, extraction, registry, email verification and voice",
}
DIRECTORIES = (
    "01-UPLOAD-READY", "02-LISTING-MATERIALS", "03-QA-REPORTS",
    "04-BRANDING-ASSETS", "05-BENCHMARKS", "06-BLOCKED-PACKAGES",
)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def script_coverage(product, data):
    paths = []
    for skill in product["skills"]:
        if skill == "nova-context-lite":
            paths.append("marketplace/agensi/lite/nova-context-lite/scripts/compact.py")
        else:
            owner = "nova-deep-research" if skill == "nova-lite" else skill
            directory = f"skills/{owner}/scripts"
            paths.append(f"{directory}/{SCRIPTS[owner]}")
            if skill == "nova-deep-research":
                paths.append(f"{directory}/trace.py")
    return {path: round(data[path]["summary"]["percent_covered"], 2) for path in paths}


def brand(destination, products):
    original = ROOT / "nova/static/brand/mark-128.png"
    mark = Image.open(original).convert("RGBA").resize((112, 112), Image.Resampling.LANCZOS)
    for product in products:
        title = product["title"].removeprefix("NOVA ")
        image = Image.new("RGBA", (512, 512), "#0d1930")
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 500, 511, 511), fill="#70bfff")
        draw.rectangle((36, 36, 475, 475), outline="#345886", width=2)
        image.alpha_composite(mark, (53, 56))
        draw.text((54, 221), "NOVA", fill="#8dccff", font=ImageFont.load_default(size=27))
        font = ImageFont.load_default(size=48)
        lines, line = [], ""
        for word in title.split():
            candidate = " ".join(filter(None, (line, word)))
            if line and draw.textlength(candidate, font=font) > 390:
                lines.append(line)
                line = word
            else:
                line = candidate
        lines.append(line)
        draw.multiline_text((52, 275), "\n".join(lines), fill="#f3f7ff", font=font, spacing=6)
        image.convert("RGB").save(destination / f"{Path(product['filename']).stem}.png")
    for name in ("nova-mark.svg", "nova-lockup-dark.png", "nova-lockup-light.png"):
        shutil.copy2(ROOT / "docs/images" / name, destination)


def assemble(args, stage):
    verify_release(args.archives)
    manifest = read_json(args.archives / "manifest.json")
    scans = {Path(row["archive"]).name: row for row in read_json(args.preflight)["archives"]}
    qa = read_json(args.qa)
    coverage = read_json(args.coverage)
    test_log = args.test_log.read_text(encoding="utf-8")
    passes = re.search(r"(?m)^([0-9]+) passed(?:, [0-9]+ warnings?)? in ", test_log)
    if not passes or coverage["totals"]["percent_covered"] < 90:
        raise ValueError("Successful full regression and 90% coverage evidence is required")

    for subdir in DIRECTORIES:
        (stage / subdir).mkdir()
    listings = stage / DIRECTORIES[1]
    reports = stage / DIRECTORIES[2]
    benchmarks = stage / DIRECTORIES[4]
    for name in (
        "COMPETITOR_ANALYSIS.md", "PRICING_STRATEGY.md", "PRODUCT_POSITIONING.md", "LAUNCH_PLAN.md",
        "REVENUE_SCENARIOS.md", "competitive-intelligence.json",
    ):
        shutil.copy2(MARKETPLACE / name, listings)
    for file in (MARKETPLACE / "listing-materials").glob("*.md"):
        shutil.copy2(file, listings)

    for file in (args.preflight, args.qa, args.coverage, args.test_log, args.examples,
                 MARKETPLACE / "REQUIREMENTS_MATRIX.md", MARKETPLACE / "RELEASE_LEDGER.md",
                 MARKETPLACE / "tools.md", ROOT / "LICENSE"):
        shutil.copy2(file, reports)
    for file in (
        ROOT / "docs/marketplace-evaluation.md", ROOT / "benchmarks/context-results.json",
        ROOT / "benchmarks/local-model-results.json", ROOT / "evaluations/codex-discovery-results.json",
    ):
        shutil.copy2(file, benchmarks)
    brand(stage / DIRECTORIES[3], manifest["packages"])

    for product in manifest["packages"]:
        filename = product["filename"]
        slug = Path(filename).stem
        cases = qa["packages"][slug]
        scan = scans[filename]
        archive = args.archives / filename
        digest = sha256(archive.read_bytes())
        if scan["sha256"] != digest or product["sha256"] != digest:
            raise ValueError(f"QA evidence does not match {filename}")
        if not (listings / (slug + ".md")).is_file():
            raise ValueError(f"Missing listing copy for {filename}")
        case_count = sum(cases.values())
        passed = sum(value for label, value in cases.items() if label.endswith("_passed"))
        if case_count < (30 if slug == "nova-intelligence-suite" else 20) or passed != case_count or scan["status"] != "PASS":
            status = "FAILED"
            reason = "One or more mandatory package or adversarial checks failed."
        elif slug in BLOCKERS:
            status = "BLOCKED"
            reason = BLOCKERS[slug]
        else:
            status = "LOCAL PRECHECK PASSED"
            reason = "Hosted review and in-agent execution remain separate external checks."
        folder = DIRECTORIES[0] if status == "LOCAL PRECHECK PASSED" else DIRECTORIES[5]
        path = args.destination / folder / filename
        shutil.copyfile(archive, stage / folder / filename)
        product.update(path=str(path), status=status, remaining_gate=reason, local_security_score=scan["score"],
                       tests=cases, coverage=script_coverage(product, coverage["files"]))
        tool = TOOLS.get(slug, "None required")
        benchmark = (
            "See paired raw benchmarks in 05-BENCHMARKS, including the measured evidence-recall loss."
            if slug in {"nova-context-engine", "nova-intelligence-suite"}
            else "Isolated fixture latency in the exact-ZIP QA report. Production performance unverified."
        )
        (reports / f"{slug}.md").write_text(
            f"""# {product['title']}

- Verdict **{status}**
- ZIP `{path}`
- Version {manifest["version"]} · USD {product["price_usd"]}
- {product["bytes"]:,} bytes · {product["file_count"]} files · {product["skill_count"]} skills
- ZIP structure, reproducibility and SHA-256 verified
- Eight-point security preflight {scan["status"]}, {scan["score"]}/100 local estimate
- Exact ZIP scenarios {passed}/{case_count} passed. Counts by type `{json.dumps(cases)}`
- Measured helper coverage `{json.dumps(product["coverage"])}`
- Benchmark evidence. {benchmark}
- Verified local execution of the isolated executable helpers. Managed customer integrations remain unverified.
- Integrations. {tool}. See the included tool reference for approval, permission and fallback.
- Original NOVA MIT notice included. Standalone third-party library archive excluded.
- Codex skill discovery is documented for the source catalogue. Live invocation, Claude Code and Cursor remain unverified.
- Remaining gate. {reason}
""", encoding="utf-8")

    save_json(stage / "RELEASE-MANIFEST.json", manifest)
    checksum_lines = [f'{product["sha256"]}  {Path(product["path"]).relative_to(args.destination)}'
                      for product in manifest["packages"]]
    checksum_lines.append(f'{sha256((stage / "RELEASE-MANIFEST.json").read_bytes())}  RELEASE-MANIFEST.json')
    (stage / "SHA256SUMS.txt").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")
    with (stage / "PRODUCT-CATALOGUE.csv").open("w", newline="", encoding="utf-8") as csv_file:
        fields = ("title", "filename", "price_usd", "bytes", "file_count", "skill_count", "status", "path")
        writer = csv.DictWriter(csv_file, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(manifest["packages"])
    shutil.copy2(MARKETPLACE / "UPLOAD_GUIDE.md", stage / "UPLOAD-GUIDE.md")
    available = sum(product["status"] == "LOCAL PRECHECK PASSED" for product in manifest["packages"])
    scenarios = sum(len([row for row in qa["results"] if row["product"] == Path(product["filename"]).stem])
                    for product in manifest["packages"])
    product_rows = "\n".join(
        f'| {product["title"]} | {product["price_usd"]} | {product["status"]} | {product["remaining_gate"]} |'
        for product in manifest["packages"]
    )
    (stage / "FINAL-RELEASE-REPORT.md").write_text(
        f"""# NOVA Agensi release · {manifest["version"]}

**{available}/12 packages passed applicable local release gates.** All twelve validated archives are recorded in the release manifest and checksums. A local precheck is separate from Agensi's live-review status.

The local suite passed {passes[1]} tests with {coverage["totals"]["percent_covered"]:.2f}% aggregate coverage. Exact ZIP tests also exercised {scenarios} product scenarios including integrated Suite workflows. The tests exercised packaged Python helpers with supplied and held-out inputs. Actual tool calls and public customer use require an approved live listing and explicit permissions.

| Product | USD | Local status | Remaining gate |
| --- | ---: | --- | --- |
{product_rows}

The security scores approximate documented checks. See 03-QA-REPORTS for checks and per-product evidence. See 05-BENCHMARKS for coverage tradeoffs and compatibility limits. Use the marketplace activity report for any server-side submission and approval status observed after assembly.
""", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, default=DEFAULT_OUTPUT)
    for name in ("preflight", "qa", "coverage", "test-log", "examples", "destination"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    args.destination = args.destination.absolute()
    if args.destination.exists():
        parser.error("Destination exists. Use a new empty path to preserve existing release files.")
    with TemporaryDirectory(dir=args.destination.parent) as work:
        stage = Path(work) / args.destination.name
        stage.mkdir()
        assemble(args, stage)
        stage.rename(args.destination)
    print(args.destination)


if __name__ == "__main__":
    main()
