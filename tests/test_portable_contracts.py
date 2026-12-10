import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RECORD = {
    "id": "official",
    "url": "https://example.org/pricing",
    "title": "Pricing",
    "excerpt": "Standard costs 20 credits.",
    "retrieved_at": "2026-12-01",
    "published_at": "2026-11-01",
    "source_type": "primary",
}


def run_script(skill, script, payload):
    return subprocess.run(
        [sys.executable, "-I", str(ROOT / "skills" / f"nova-{skill}" / "scripts" / script)],
        input=json.dumps({"version": 1, **payload}),
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )


def test_bookkeeping_cannot_advance_past_dependencies():
    result = run_script("orchestrator", "route.py", {
        "tasks": [
            {"id": "evidence", "description": "Read evidence", "capability": "read", "depends_on": []},
            {"id": "report", "description": "Write report", "capability": "read", "depends_on": ["evidence"]},
        ],
        "capabilities": ["read"],
        "max_calls": 4,
        "checkpoint": {"version": 1, "events": [{"task_id": "report", "status": "succeeded"}]},
    })
    assert result.returncode == 2
    assert json.loads(result.stdout)["error"]["code"] == "invalid_input"


def test_research_retains_distinct_passages_from_the_same_source():
    result = run_script("deep-research", "evidence.py", {
        "query": "pricing",
        "records": [
            RECORD,
            {**RECORD, "id": "copy", "url": RECORD["url"] + "?utm_source=feed"},
            {**RECORD, "id": "enterprise", "excerpt": "Enterprise prices are quoted separately."},
        ],
        "as_of": "2026-12-01",
    })
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert {record["id"] for record in report["records"]} == {"official", "enterprise"}
    assert report["duplicates"] == [{"id": "copy", "kept_id": "official"}]


def test_fact_check_rejects_a_quote_that_never_appeared():
    result = run_script("fact-check", "verify.py", {
        "records": [RECORD],
        "claims": [{"id": "c1", "text": "Standard is free.", "findings": [
            {"evidence_id": "official", "relation": "supports", "quote": "Standard is free."},
        ]}],
        "as_of": "2026-12-01",
    })
    assert result.returncode == 2
    assert json.loads(result.stdout)["error"]["code"] == "invalid_input"


@pytest.mark.parametrize("size, expected", [(500, 0), (20, 2)])
def test_context_keeps_requested_evidence_or_reports_impossible_budget(size, expected):
    result = run_script("context-optimizer", "select.py", {
        "query": "unrelated", "records": [RECORD], "required_ids": ["official"], "budget_chars": size,
    })
    assert result.returncode == expected
    output = json.loads(result.stdout)
    if expected == 0:
        assert output["records"] == [RECORD]
        assert output["used_chars"] <= size
    else:
        assert output["error"]["code"] == "invalid_input"


@pytest.mark.parametrize(
    ("skill", "script", "payload", "field", "expected"),
    [
        (
            "market-intelligence", "compare.py",
            {"as_of": "2026-12-01", "records": [RECORD], "entries": [
                {"company": "Example", "metric": "Price", "value": 20, "unit": "credits", "evidence_id": "official"},
            ]},
            "comparisons", [{"metric": "Price", "unit": "credits", "entries": [
                {"company": "Example", "metric": "Price", "value": 20, "unit": "credits", "evidence_id": "official"},
            ]}],
        ),
        (
            "lead-intelligence", "qualify.py",
            {"records": [RECORD], "criteria": [{"id": "target", "weight": 2}], "leads": [
                {"company": "Example", "domain": "EXAMPLE.ORG", "evidence_id": "official",
                 "criteria_ids": ["target"]},
                {"company": "Example copy", "domain": "example.org", "evidence_id": "official",
                 "criteria_ids": []},
            ]},
            "duplicates", ["example.org"],
        ),
        (
            "smart-outreach", "draft.py",
            {"records": [RECORD], "lead": {"company": "Example", "domain": "example.org"},
             "sender": "Ari", "offer": "I can compare annual options.", "call_to_action": "Open to a short chat?",
             "observation": {"text": RECORD["excerpt"], "evidence_id": "official"}},
            "status", "draft",
        ),
        (
            "document-intelligence", "extract.py",
            {"query": "notebook", "documents": [
                {"id": "d1", "title": "Assets", "format": "xlsx", "content": "unavailable"},
                {"id": "d2", "title": "Notes", "format": "text", "content": "A notebook is on the desk."},
            ]},
            "unsupported_ids", ["d1"],
        ),
        (
            "voice-briefing", "brief.py",
            {"title": "Price update", "records": [RECORD],
             "sections": [{"text": RECORD["excerpt"], "evidence_ids": ["official"]}]},
            "evidence_ids", ["official"],
        ),
        (
            "executive-reports", "report.py",
            {"title": "Budget decision", "kind": "memo", "records": [RECORD],
             "items": [{"label": "Standard", "text": RECORD["excerpt"], "evidence_ids": ["official"]}]},
            "sources", [{"id": "official", "title": RECORD["title"], "url": RECORD["url"]}],
        ),
    ],
)
def test_portable_workflow(skill, script, payload, field, expected):
    result = run_script(skill, script, payload)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)[field] == expected


@pytest.mark.parametrize(
    ("skill", "script", "request_schema", "result_schema"),
    [
        ("orchestrator", "route.py", "orchestrationRequest", "orchestrationResult"),
        ("deep-research", "evidence.py", "researchRequest", "researchResult"),
        ("fact-check", "verify.py", "factCheckRequest", "factCheckResult"),
        ("market-intelligence", "compare.py", "marketRequest", "marketResult"),
        ("lead-intelligence", "qualify.py", "leadRequest", "leadResult"),
        ("smart-outreach", "draft.py", "outreachRequest", "outreachDraft"),
        ("document-intelligence", "extract.py", "documentRequest", "documentResult"),
        ("voice-briefing", "brief.py", "briefingRequest", "briefingResult"),
        ("context-optimizer", "select.py", "contextRequest", "contextSummary"),
        ("executive-reports", "report.py", "reportRequest", "reportResult"),
    ],
)
def test_documented_example_matches_contract_and_actual_cli(skill, script, request_schema, result_schema):
    import re

    from jsonschema import Draft202012Validator, FormatChecker

    schema = json.loads((ROOT / "contracts" / "portable-v1.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    guide = ROOT / "skills" / f"nova-{skill}" / "references" / "workflow.md"
    supplied, quoted = [json.loads(block) for block in re.findall(r"```json\n(.*?)\n```", guide.read_text(), re.S)]
    run = run_script(skill, script, supplied)
    assert run.returncode == 0, run.stderr
    actual = json.loads(run.stdout)
    for definition, payload in [(request_schema, supplied), (result_schema, actual)]:
        validator = Draft202012Validator(
            {**schema, "$ref": f"#/$defs/{definition}"}, format_checker=FormatChecker(),
        )
        validator.validate(payload)
    if skill == "smart-outreach":
        actual.pop("key")  # The documented excerpt omits the generated digest.
    assert actual == quoted


def test_checkpoint_can_resume_on_host_with_a_different_capability():
    tasks = [
        {"id": "search", "description": "Find evidence", "capability": "search", "depends_on": []},
        {"id": "write", "description": "Write report", "capability": "text", "depends_on": ["search"]},
    ]
    first = run_script("orchestrator", "route.py", {
        "tasks": tasks, "capabilities": ["search"], "max_calls": 4,
        "event": {"task_id": "search", "status": "succeeded"},
    })
    assert first.returncode == 0
    checkpoint = json.loads(first.stdout)["checkpoint"]
    resumed = run_script("orchestrator", "route.py", {
        "tasks": tasks, "capabilities": ["text"], "max_calls": 4, "checkpoint": checkpoint,
    })
    assert resumed.returncode == 0
    assert json.loads(resumed.stdout)["ready_ids"] == ["write"]
    modified = [tasks[0], {**tasks[1], "description": "Publish report"}]
    mismatch = run_script("orchestrator", "route.py", {
        "tasks": modified, "capabilities": ["text"], "max_calls": 4, "checkpoint": checkpoint,
    })
    assert mismatch.returncode == 2


def test_checkpoint_does_not_apply_new_event_without_current_approval():
    task = {"id": "publish", "description": "Publish", "capability": "publish", "depends_on": [],
            "requires_approval": True}
    request = {"tasks": [task], "capabilities": ["publish"], "max_calls": 1,
               "event": {"task_id": "publish", "status": "succeeded"}}
    assert run_script("orchestrator", "route.py", request).returncode == 2
    approved = run_script("orchestrator", "route.py", {
        **request, "approvals": [{"task_id": "publish", "decision": "approved"}],
    })
    assert approved.returncode == 0
    checkpoint = json.loads(approved.stdout)["checkpoint"]
    replay = run_script("orchestrator", "route.py", {
        "tasks": [task], "capabilities": [], "max_calls": 1, "checkpoint": checkpoint,
    })
    assert json.loads(replay.stdout)["status"] == "complete"


@pytest.mark.parametrize("key", ["x" * 1100, "\ud800"])
def test_document_rejects_unrepresentable_json_locations(key):
    result = run_script("document-intelligence", "extract.py", {
        "query": "budget", "documents": [
            {"id": "a", "title": "Totals", "format": "json", "content": json.dumps({key: "Budget"})},
        ],
    })
    assert result.returncode == 2
    assert json.loads(result.stdout)["error"]["code"] == "invalid_input"


def test_context_selection_uses_supplied_aliases_under_budget():
    primary = {
        "id": "schedule", "url": "https://example.org/cutoff",
        "title": "Dispatch calendar", "excerpt": "The dispatch calendar closes on Thursday.",
        "retrieved_at": "2026-12-01", "source_type": "primary",
    }
    distracting = {**primary, "id": "annex", "url": "https://example.org/annex",
                   "title": "Annex map", "excerpt": "The meeting annex is east of the lobby."}
    request = {"version": 1, "query": "Project Orion", "aliases": ["dispatch calendar"],
               "records": [distracting, primary], "budget_chars": 280}
    response = run_script("context-optimizer", "select.py", request)
    assert response.returncode == 0
    result = json.loads(response.stdout)
    assert [record["id"] for record in result["records"]] == ["schedule"]
    assert result["used_chars"] <= request["budget_chars"]


def test_context_duration_question_prefers_explicit_duration_to_repeated_query():
    generic = {
        "id": "general", "url": "https://example.org/delay",
        "title": "Warranty claim processing",
        "excerpt": "Warranty claim processing begins after a waiting period.",
        "retrieved_at": "2026-12-01", "source_type": "primary",
    }
    duration = {**generic, "id": "notice", "url": "https://example.org/notice",
                "title": "Service turnaround", "excerpt": "The published waiting period is 14 business days."}
    request = {"query": "How long does warranty claim processing take?",
               "records": [generic, duration], "budget_chars": 285}
    result = run_script("context-optimizer", "select.py", request)
    assert result.returncode == 0
    assert [row["id"] for row in json.loads(result.stdout)["records"]] == ["notice"]
