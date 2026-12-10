"""Run each release candidate's packaged scripts against replayable examples."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from build import ROOT, verify_release


AS_OF = "2026-12-10"
PRICING = {
    "id": "pricing", "url": "https://www.agensi.io/docs/pricing-your-skill",
    "title": "Agensi pricing your skill", "excerpt": "No payout method needed.",
}
PACKAGING = {
    "id": "packaging", "url": "https://www.agensi.io/docs/packaging",
    "title": "Agensi package limits", "excerpt": "1,000 (website upload)",
}
DELIVERY = {
    "id": "delivery", "url": "https://www.agensi.io/docs/how-agents-load-skills",
    "title": "How agents load skills", "excerpt": "up to 200 other text files, within 6 million characters per listing",
}
RESEARCH_COMPETITORS = [
    {
        "id": "deep-research", "url": "https://www.agensi.io/skills/deep-research-cited-cross-checked-reports",
        "title": "Deep Research: Cited, Cross-Checked Reports", "excerpt": "Buy skill $3",
    },
    {
        "id": "sourcecheck", "url": "https://www.agensi.io/skills/sourcecheck-research-briefs",
        "title": "SourceCheck Research Briefs", "excerpt": "Buy skill $4.99",
    },
]
CARPENTRIES = {
    "id": "skills", "url": "https://carpentries.org/about-us/", "title": "The Carpentries",
    "excerpt": "The Carpentries teaches foundational coding and data science skills to researchers worldwide.",
}


def evidence(*records):
    return [{**record, "retrieved_at": AS_OF, "source_type": "primary"} for record in records]


def run(output_dir, package, member, **data):
    with ZipFile(output_dir / f"{package}.zip") as archive, TemporaryDirectory() as folder:
        directory = Path(folder)
        script = directory / Path(member).name
        script.write_bytes(archive.read(member))
        process = subprocess.run(
            [sys.executable, "-I", "-S", str(script)],
            input=json.dumps({"version": 1, **data}), capture_output=True,
            encoding="utf-8", cwd=directory, env={}, timeout=10, check=False,
        )
        if process.returncode:
            raise RuntimeError(f"{package} {member} exited {process.returncode}: {process.stdout}{process.stderr}")
        return json.loads(process.stdout)


def examples(output_dir):
    lite = run(
        output_dir, "nova-lite", "scripts/evidence.py", as_of=AS_OF,
        query="Does a free Agensi skill listing require a payout method?", records=evidence(PRICING),
    )
    duplicate = {**PACKAGING, "id": "copy", "url": PACKAGING["url"] + "?utm_source=release-example"}
    research = run(
        output_dir, "nova-deep-research", "scripts/evidence.py", as_of=AS_OF,
        query="What are Agensi's upload and buyer delivery file limits?",
        records=evidence(PACKAGING, DELIVERY, duplicate),
    )
    market = run(
        output_dir, "nova-market-intelligence", "scripts/compare.py", as_of=AS_OF,
        records=evidence(*RESEARCH_COMPETITORS), entries=[
            {
                "company": competitor["title"], "metric": "Listed product price",
                "unit": "USD", "basis": "one-time listing price", "value": price,
                "status": "observed", "evidence_id": competitor["id"],
            }
            for competitor, price in zip(RESEARCH_COMPETITORS, (3, 4.99), strict=True)
        ],
    )
    outreach_package = "nova-outreach-intelligence"
    leads = run(
        output_dir, outreach_package, "skills/nova-lead-intelligence/scripts/qualify.py",
        records=evidence(CARPENTRIES), criteria=[{"id": "researcher-training", "weight": 3}, {"id": "available-budget", "weight": 2}],
        leads=[{
            "company": "The Carpentries", "domain": domain, "evidence_id": "skills",
            "criteria_ids": ["researcher-training"],
        } for domain in ("carpentries.org", "CARPENTRIES.ORG")],
    )
    draft = run(
        output_dir, outreach_package, "skills/nova-smart-outreach/scripts/draft.py",
        records=evidence(CARPENTRIES), lead=leads["leads"][0], sender="Nova demo sender",
        offer="I can share a short example exercise for a researcher training session.",
        call_to_action="Would you be open to reviewing it?",
        observation={"text": CARPENTRIES["excerpt"], "evidence_id": "skills"},
    )
    suite = "nova-intelligence-suite"
    records = research["records"]
    checks = run(
        output_dir, suite, "skills/nova-fact-check/scripts/verify.py", as_of=AS_OF, records=records,
        claims=[{
            "id": "upload", "text": "The website accepts up to 1,000 files per package.",
            "findings": [{"evidence_id": "packaging", "relation": "supports", "quote": PACKAGING["excerpt"]}],
        }, {
            "id": "delivery", "text": "Agensi delivers all 1,000 files to a buyer's agent.",
            "findings": [{"evidence_id": "delivery", "relation": "contradicts", "quote": DELIVERY["excerpt"]}],
        }],
    )
    memo = run(
        output_dir, suite, "skills/nova-executive-reports/scripts/report.py", title="Plan the release archive",
        kind="memo", records=records, items=[{
            "label": "Decision", "text": "Use the stricter agent delivery envelope when choosing shared files.",
            "evidence_ids": ["packaging", "delivery"],
            "uncertainty": "These published limits were checked on 2026-12-10. Verify them again before listing.",
        }],
    )
    briefing = run(
        output_dir, suite, "skills/nova-voice-briefing/scripts/brief.py", title=memo["title"],
        max_words=75, records=records,
        sections=[{"text": item["text"], "evidence_ids": item["evidence_ids"]} for item in memo["items"]],
    )
    selection = run(
        output_dir, suite, "skills/nova-context-optimizer/scripts/select.py", records=records,
        query="agent delivery", required_ids=["delivery"], budget_chars=430,
    )
    checkpoint = run(
        output_dir, suite, "skills/nova-orchestrator/scripts/route.py", capabilities=["local-script"],
        max_calls=2, tasks=[
            {"id": "verify", "description": "Check claims", "capability": "local-script", "depends_on": []},
            {"id": "memo", "description": "Format memo", "capability": "local-script", "depends_on": ["verify"]},
        ], checkpoint={"version": 1, "events": [{"task_id": "verify", "status": "succeeded", "artifact": "claim-audit"}]},
    )
    extraction = run(
        output_dir, suite, "skills/nova-document-intelligence/scripts/extract.py", query="200 text files",
        documents=[{"id": "delivery", "title": DELIVERY["title"], "format": "text", "content": DELIVERY["excerpt"]}],
    )
    return {
        "as_of": AS_OF,
        "nova-lite": lite,
        "nova-deep-research": research,
        "nova-market-intelligence": market,
        "nova-outreach-intelligence": {"qualification": leads, "draft": draft},
        "nova-intelligence-suite": {
            "checks": checks, "memo": memo, "briefing": briefing,
            "context_selection": selection, "checkpoint": checkpoint, "passage_extraction": extraction,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", default=ROOT / "dist/agensi", type=Path)
    args = parser.parse_args()
    verify_release(args.archives)
    print(json.dumps(examples(args.archives), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
