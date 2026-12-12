"""Run each release candidate's packaged scripts against replayable examples."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

if __package__:
    from .build import DEFAULT_OUTPUT, verify_release
else:
    from build import DEFAULT_OUTPUT, verify_release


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
        "title": "Deep Research: Cited, Cross-Checked Reports", "excerpt": "Buy skill $5",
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


def invoke(script_bytes, script_name, payload):
    """Run a single archive member without the archive, repo, or site packages on its path."""
    with TemporaryDirectory() as folder:
        directory = Path(folder)
        script = directory / script_name
        script.write_bytes(script_bytes)
        process = subprocess.run(
            [sys.executable, "-I", "-S", str(script)],
            input=json.dumps(payload, ensure_ascii=False, allow_nan=False), capture_output=True,
            encoding="utf-8", cwd=directory, env={}, timeout=10, check=False,
        )
    if process.stderr:
        raise ValueError(f"{script_name} wrote to stderr")
    output = json.loads(process.stdout)
    if not isinstance(output, dict):
        raise ValueError(f"{script_name} did not return a JSON object")
    return process.returncode, output


def run(output_dir, package, member, **data):
    with ZipFile(output_dir / f"{package}.zip") as archive:
        code, output = invoke(archive.read(member), Path(member).name, {"version": 1, **data})
    if code:
        raise RuntimeError(f"{package} {member} exited {code}")
    return output


def examples(output_dir):
    lite = run(
        output_dir, "nova-research-lite", "scripts/evidence.py", as_of=AS_OF,
        query="Does a free Agensi skill listing require a payout method?", records=evidence(PRICING),
    )
    context_lite = run(
        output_dir, "nova-context-lite", "scripts/compact.py",
        query="payout method",
        blocks=[
            {"id": "pricing", "text": PRICING["excerpt"], "source": PRICING["url"]},
            {"id": "copy", "text": PRICING["excerpt"], "source": PRICING["url"]},
            {"id": "packaging", "text": PACKAGING["excerpt"], "source": PACKAGING["url"]},
        ],
        max_blocks=1,
    )
    duplicate = {**PACKAGING, "id": "copy", "url": PACKAGING["url"] + "?utm_source=release-example"}
    research = run(
        output_dir, "nova-deeptrace-research", "scripts/evidence.py", as_of=AS_OF,
        query="What are Agensi's upload and buyer delivery file limits?",
        records=evidence(PACKAGING, DELIVERY, duplicate),
    )
    market_payload = {
        "as_of": AS_OF,
        "records": evidence(*RESEARCH_COMPETITORS),
        "entries": [
            {
                "company": competitor["title"], "metric": "Listed product price",
                "unit": "USD", "basis": "one-time listing price", "value": price,
                "status": "observed", "evidence_id": competitor["id"],
            }
            for competitor, price in zip(RESEARCH_COMPETITORS, (5, 4.99), strict=True)
        ],
    }
    market = run(output_dir, "nova-marketradar", "scripts/compare.py", **market_payload)
    lead_payload = {
        "records": evidence(CARPENTRIES),
        "criteria": [{"id": "researcher-training", "weight": 3}, {"id": "available-budget", "weight": 2}],
        "leads": [{
            "company": "The Carpentries", "domain": domain, "evidence_id": "skills",
            "criteria_ids": ["researcher-training"],
        } for domain in ("carpentries.org", "CARPENTRIES.ORG")],
    }
    leads = run(output_dir, "nova-lead-intelligence", "scripts/qualify.py", **lead_payload)
    draft_payload = {
        "records": evidence(CARPENTRIES), "lead": leads["leads"][0], "sender": "Nova demo sender",
        "offer": "I can share a short example exercise for a researcher training session.",
        "call_to_action": "Would you be open to reviewing it?",
        "observation": {"text": CARPENTRIES["excerpt"], "evidence_id": "skills"},
    }
    draft = run(output_dir, "nova-smart-outreach", "scripts/draft.py", **draft_payload)
    suite = "nova-intelligence-suite"
    suite_research = run(
        output_dir, suite, "skills/nova-deep-research/scripts/evidence.py", as_of=AS_OF,
        query="What are Agensi's upload and buyer delivery file limits?",
        records=evidence(PACKAGING, DELIVERY, duplicate),
    )
    records = suite_research["records"]
    trace_payload = {
        "as_of": AS_OF,
        "query": "What file allowances can a marketplace author rely on?",
        "questions": [
            {"id": "upload", "question": "How many files can the website accept in one package?"},
            {"id": "delivery", "question": "Will the customer's agent receive all those files?", "depends_on": ["upload"]},
        ],
        "records": evidence(PACKAGING),
        "findings": [{
            "question_id": "upload", "evidence_id": "packaging", "relation": "supports", "quote": PACKAGING["excerpt"],
        }],
    }
    trace = run(output_dir, "nova-deeptrace-research", "scripts/trace.py", **trace_payload)
    suite_trace = run(output_dir, suite, "skills/nova-deep-research/scripts/trace.py", **trace_payload)
    fact_payload = {
        "as_of": AS_OF, "records": records,
        "claims": [{
            "id": "upload", "text": "The website accepts up to 1,000 files per package.",
            "findings": [{"evidence_id": "packaging", "relation": "supports", "quote": PACKAGING["excerpt"]}],
        }, {
            "id": "delivery", "text": "Agensi delivers all 1,000 files to a buyer's agent.",
            "findings": [{"evidence_id": "delivery", "relation": "contradicts", "quote": DELIVERY["excerpt"]}],
        }, {
            "id": "refund", "text": "The supplied packaging excerpts establish a payout amount.",
            "findings": [],
        }],
    }
    checks = run(output_dir, "nova-factguard", "scripts/verify.py", **fact_payload)
    suite_checks = run(output_dir, suite, "skills/nova-fact-check/scripts/verify.py", **fact_payload)
    memo = run(
        output_dir, suite, "skills/nova-executive-reports/scripts/report.py", title="Plan the release archive",
        kind="memo", records=records, items=[{
            "label": "Decision", "text": "Use the stricter agent delivery envelope when choosing shared files.",
            "evidence_ids": ["packaging", "delivery"],
            "uncertainty": "These published limits were checked on 2026-12-10. Verify them again before listing.",
        }],
    )
    voice_payload = {
        "title": memo["title"], "max_words": 75, "records": records,
        "sections": [{"text": item["text"], "evidence_ids": item["evidence_ids"]} for item in memo["items"]],
    }
    briefing = run(output_dir, "nova-voice-briefing", "scripts/brief.py", **voice_payload)
    suite_briefing = run(output_dir, suite, "skills/nova-voice-briefing/scripts/brief.py", **voice_payload)
    context_payload = {
        "records": records, "query": "agent delivery", "required_ids": ["delivery"], "budget_chars": 300,
    }
    selection = run(output_dir, "nova-context-engine", "scripts/select.py", **context_payload)
    suite_selection = run(output_dir, suite, "skills/nova-context-optimizer/scripts/select.py", **context_payload)
    route_payload = {
        "capabilities": ["local-script"], "max_calls": 2, "tasks": [
            {"id": "verify", "description": "Check claims", "capability": "local-script", "depends_on": []},
            {"id": "memo", "description": "Format memo", "capability": "local-script", "depends_on": ["verify"]},
        ],
        "checkpoint": {"version": 1, "events": [
            {"task_id": "verify", "status": "succeeded", "artifact": "claim-audit"},
        ]},
    }
    checkpoint = run(output_dir, "nova-orchestrator-pro", "scripts/route.py", **route_payload)
    suite_checkpoint = run(output_dir, suite, "skills/nova-orchestrator/scripts/route.py", **route_payload)
    document_payload = {
        "query": "files",
        "documents": [
            {"id": key["id"], "title": key["title"], "format": "text", "content": key["excerpt"]}
            for key in (DELIVERY, {**PACKAGING, "excerpt": "Files per package: 1,000 (website upload)"})
        ],
    }
    extraction = run(output_dir, "nova-document-intelligence", "scripts/extract.py", **document_payload)
    suite_extraction = run(output_dir, suite, "skills/nova-document-intelligence/scripts/extract.py", **document_payload)
    suite_market = run(output_dir, suite, "skills/nova-market-intelligence/scripts/compare.py", **market_payload)
    suite_leads = run(output_dir, suite, "skills/nova-lead-intelligence/scripts/qualify.py", **lead_payload)
    suite_draft = run(output_dir, suite, "skills/nova-smart-outreach/scripts/draft.py",
                      **{**draft_payload, "lead": suite_leads["leads"][0]})
    return {
        "as_of": AS_OF,
        "nova-research-lite": lite,
        "nova-context-lite": context_lite,
        "nova-deeptrace-research": {"evidence_index": research, "trace": trace},
        "nova-factguard": checks,
        "nova-context-engine": selection,
        "nova-marketradar": market,
        "nova-lead-intelligence": leads,
        "nova-smart-outreach": draft,
        "nova-document-intelligence": extraction,
        "nova-voice-briefing": briefing,
        "nova-orchestrator-pro": checkpoint,
        "nova-intelligence-suite": {
            "research": suite_research, "trace": suite_trace, "checks": suite_checks, "memo": memo, "briefing": suite_briefing,
            "context_selection": suite_selection, "checkpoint": suite_checkpoint,
            "passage_extraction": suite_extraction, "market": suite_market, "leads": suite_leads,
            "draft": suite_draft,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", default=DEFAULT_OUTPUT, type=Path)
    args = parser.parse_args()
    verify_release(args.archives)
    print(json.dumps(examples(args.archives), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
