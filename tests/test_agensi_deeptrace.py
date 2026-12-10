import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/nova-deep-research/scripts/trace.py"
RECORD = {
    "id": "package", "url": "https://www.agensi.io/docs/packaging", "title": "Packaging",
    "excerpt": "1,000 (website upload)", "source_type": "primary", "retrieved_at": "2026-12-10",
}
QUESTION = {"id": "limit", "question": "Is the website upload cap 1,000 files?"}
FINDING = {"question_id": "limit", "evidence_id": "package", "relation": "supports", "quote": RECORD["excerpt"]}


def inputs(**overrides):
    return {
        "version": 1, "query": "Assess package constraints", "as_of": "2026-12-10",
        "questions": [QUESTION], "records": [RECORD], "findings": [FINDING], **overrides,
    }


def cli(request):
    result = subprocess.run(
        [sys.executable, "-I", str(SCRIPT)],
        input=json.dumps(request).encode(), capture_output=True, check=False, timeout=5,
    )
    assert result.stdout, result.stderr.decode()
    return result.returncode, json.loads(result.stdout)


@pytest.mark.parametrize(("overrides", "expected"), [
    ({}, "supported"),
    ({"findings": [{**FINDING, "relation": "contradicts"}]}, "contradicted"),
    ({"findings": [{**FINDING, "relation": "partial"}]}, "partial"),
    ({"findings": []}, "gap"),
    ({"findings": [], "records": []}, "gap"),
    ({"max_age_days": 0}, "gap"),
    ({"max_age_days": 60, "records": [{**RECORD, "published_at": "2026-01-03"}]}, "gap"),
    ({"max_age_days": 60, "records": [{**RECORD, "published_at": "2026-11-11"}]}, "supported"),
    ({"records": [{**RECORD, "source_type": "secondary"}]}, "supported"),
    ({"records": [RECORD, {**RECORD, "id": "second"}], "findings": [
        FINDING, {**FINDING, "evidence_id": "second", "relation": "contradicts"},
    ]}, "conflict"),
])
def test_evidence_map_labels_source_coverage(overrides, expected):
    status, result = cli(inputs(**overrides))
    assert status == 0 and result["questions"][0]["status"] == expected
    assert result["as_of"] == "2026-12-10"


def test_questions_are_ordered_by_dependency_and_unresolved_prerequisites_are_visible():
    dependent = {"id": "followup", "question": "Does this also apply to file delivery?", "depends_on": ["limit"]}
    _, result = cli(inputs(questions=[dependent, QUESTION], findings=[]))
    assert [question["id"] for question in result["questions"]] == ["limit", "followup"]
    assert result["questions"][1]["unresolved_dependencies"] == ["limit"]


@pytest.mark.parametrize("overrides", [
    {"query": ""},
    {"questions": []},
    {"questions": [QUESTION, QUESTION]},
    {"questions": [{**QUESTION, "depends_on": ["limit"]}]},
    {"questions": [{**QUESTION, "depends_on": ["other"]}]},
    {"questions": [{**QUESTION, "depends_on": ["other", "other"]}]},
    {"findings": [FINDING, FINDING]},
    {"findings": [{**FINDING, "quote": "A claim that never appeared"}]},
    {"findings": [{**FINDING, "relation": "guess"}]},
    {"findings": [{**FINDING, "question_id": "missing"}]},
    {"findings": [{**FINDING, "evidence_id": "missing"}]},
])
def test_invalid_sources_and_relationships_fail(overrides):
    status, result = cli(inputs(**overrides))
    assert status == 2 and result["error"]["code"] == "invalid_input"


@pytest.mark.parametrize("overrides", [
    {"records": []},
    {"records": [{**RECORD, "retrieved_at": "2026-12-11"}]},
    {"records": [{**RECORD, "published_at": "2026-12-11"}]},
    {"records": [{**RECORD, "url": "file:///tmp/local-source"}]},
    {"records": [{**RECORD, "url": "https://example.org/invalid space"}]},
    {"records": [{**RECORD, "retrieved_at": "2026-02-30"}]},
    {"records": [RECORD, RECORD]},
    {"questions": ["unstructured"]},
    {"questions": [{**QUESTION, "id": "white space"}]},
    {"version": True},
    {"as_of": "2026-2-3"},
    {"max_age_days": -1},
])
def test_rejects_invalid_research_boundaries(overrides):
    status, result = cli(inputs(**overrides))
    assert status == 2 and result["error"]["code"] == "invalid_input"


def test_unresolved_prerequisite_propagates_through_supported_intermediate_questions():
    questions = [
        {"id": "root", "question": "Is this US-specific?"},
        {**QUESTION, "depends_on": ["root"]},
        {"id": "last", "question": "Does the cap apply here?", "depends_on": ["limit"]},
    ]
    _, result = cli(inputs(questions=questions, findings=[FINDING, {**FINDING, "question_id": "last"}]))
    assert result["unresolved_ids"] == ["root", "limit", "last"]
    assert result["questions"][-1]["unresolved_dependencies"] == ["limit"]
