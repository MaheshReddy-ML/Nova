import json
import subprocess
import sys
from pathlib import Path

import pytest

from evaluations.cases import PRICE, SCRIPT_NAMES, all_cases, smart_outreach
from evaluations.run import execute, select

ROOT = Path(__file__).resolve().parents[1]
MAX_INPUT = 2_097_152


def test_evaluation_runner_cli_has_help():
    result = subprocess.run(
        [sys.executable, "-m", "evaluations.run", "--help"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "--json" in result.stdout


@pytest.mark.parametrize("case", all_cases(), ids=lambda case: case.id)
def test_portable_skill_scenario(case, tmp_path):
    raw = json.dumps(case.payload, ensure_ascii=False).encode("utf-8")
    code, response = run_source(case.skill, raw, tmp_path)
    assert code == case.exit_code, response
    for path, expected in case.expected.items():
        assert select(response, path) == expected, path


def test_scenarios_cover_catalogue():
    from collections import Counter

    cases = all_cases()
    assert len(cases) >= 100
    assert len({case.id for case in cases}) == len(cases)
    counts = Counter(case.skill for case in cases)
    assert len(counts) == 10
    assert all(count >= 10 for count in counts.values())


def test_outreach_history_suppresses_repeat_draft():
    payload = next(iter(smart_outreach())).payload
    first_exit, first, _ = execute("smart-outreach", "draft.py", payload)
    assert first_exit == 0
    assert first["status"] == "draft"
    repeated = {
        **payload,
        "lead": {**payload["lead"], "domain": payload["lead"]["domain"].upper() + "."},
        "sent_keys": [first["key"]],
    }
    second_exit, second, _ = execute("smart-outreach", "draft.py", repeated)
    assert second_exit == 0
    assert second["key"] == first["key"]
    assert second["status"] == "duplicate"
    assert second["subject"] == second["body"] == ""
    follow_up_exit, follow_up, _ = execute("smart-outreach", "draft.py", {**repeated, "stage": "follow-up"})
    assert follow_up_exit == 0
    assert follow_up["key"] != first["key"]
    assert follow_up["status"] == "draft"


def run_source(skill, raw, directory):
    script = ROOT / "skills" / f"nova-{skill}" / "scripts" / SCRIPT_NAMES[skill]
    result = subprocess.run(
        [sys.executable, "-I", str(script)],
        input=raw,
        capture_output=True,
        cwd=directory,
        timeout=5,
        check=False,
    )
    assert not result.stderr
    return result.returncode, json.loads(result.stdout)


@pytest.mark.parametrize("skill", SCRIPT_NAMES)
@pytest.mark.parametrize(
    ("raw", "message"),
    [
        pytest.param(b'{"version":1,', "Invalid or deeply nested JSON", id="truncated-object"),
        pytest.param(b'{"version":1,"note":"\xff"}', "Invalid or deeply nested JSON", id="invalid-utf8"),
        pytest.param(b'{"version":1,"tag":{"a":1,"a":2}}', "JSON keys must be unique", id="nested-duplicate-key"),
        pytest.param(b'{"version":1,"tag":NaN}', "Non-finite JSON number", id="non-finite-number"),
        pytest.param(b'[]', "input must be an object", id="array-envelope"),
        pytest.param(b'{"version":true}', "version must be an integer", id="boolean-version"),
        pytest.param(b'{"version":2}', "version must be an integer", id="unsupported-version"),
        pytest.param(
            b"[" * 1500 + b"0" + b"]" * 1500,
            ("Invalid or deeply nested JSON", "input must be an object"),
            id="deeply-nested-array-envelope",
        ),
        pytest.param(b' ' * (MAX_INPUT + 1), "Input exceeds 2 MiB", id="input-byte-limit"),
    ],
)
def test_malformed_portable_message_has_one_structured_error(skill, raw, message, tmp_path):
    code, response = run_source(skill, raw, tmp_path)
    assert code == 2
    assert set(response) == {"error"}
    assert set(response["error"]) == {"code", "message"}
    assert response["error"]["code"] == "invalid_input"
    prefixes = (message,) if isinstance(message, str) else message
    assert response["error"]["message"].startswith(prefixes)


EVIDENCE_SKILLS = tuple(skill for skill in SCRIPT_NAMES if skill not in {"orchestrator", "document-intelligence"})
PUBLIC_RECORD = dict(PRICE, excerpt="CITATION_FIXTURE_ONLY")


@pytest.mark.parametrize("skill", EVIDENCE_SKILLS)
@pytest.mark.parametrize(
    ("records", "message"),
    [
        pytest.param({}, "records must be an array", id="records-envelope"),
        pytest.param([0], "record must be an object", id="record-envelope"),
        pytest.param([dict(PUBLIC_RECORD, id="bad id")], "record.id must be an identifier", id="bad-id"),
        pytest.param([PUBLIC_RECORD, PUBLIC_RECORD], "Evidence IDs must be unique", id="duplicate-id"),
        pytest.param([dict(PUBLIC_RECORD, url="https://example.org/a b")], "url contains invalid", id="url-whitespace"),
        pytest.param([dict(PUBLIC_RECORD, url="ftp://example.org/a")], "must be an HTTP(S)", id="unsupported-url"),
        pytest.param([dict(PUBLIC_RECORD, url="https://fixture@example.org/a")], "without credentials", id="url-userinfo"),
        pytest.param([dict(PUBLIC_RECORD, url="https://example.org:0")], "port is invalid", id="invalid-port"),
        pytest.param([dict(PUBLIC_RECORD, title="x" * 301)], "record.title must be", id="title-length"),
        pytest.param([dict(PUBLIC_RECORD, title="some\x00text")], "record.title contains invalid", id="control-character"),
        pytest.param([dict(PUBLIC_RECORD, title="some\ud800text")], "record.title contains invalid", id="lone-surrogate"),
        pytest.param([dict(PUBLIC_RECORD, retrieved_at="09/15/2025")], "ISO date", id="invalid-date-format"),
        pytest.param([dict(PUBLIC_RECORD, retrieved_at="2025-02-31")], "valid calendar date", id="invalid-calendar-date"),
        pytest.param([dict(PUBLIC_RECORD, published_at="2025-09-16")], "cannot follow retrieval", id="future-publication"),
        pytest.param([dict(PUBLIC_RECORD, source_type="unverified")], "record.source_type must be", id="invalid-source-type"),
    ],
)
def test_evidence_validation_is_consistent_and_does_not_echo_content(skill, records, message, tmp_path):
    payload = {"version": 1, "query": "Check public evidence", "records": records}
    code, response = run_source(skill, json.dumps(payload).encode("utf-8"), tmp_path)
    assert code == 2
    assert response["error"]["code"] == "invalid_input"
    assert message in response["error"]["message"]
    assert "CITATION_FIXTURE_ONLY" not in response["error"]["message"]


def test_document_limits_results_after_ranking_the_entire_input(tmp_path):
    document = {
        "id": "minutes",
        "title": "Renewal meeting minutes",
        "format": "text",
        "content": "Harbor first\n" + "Harbor notes\n" * 1000 + "Harbor renewal date\nHarbor final",
    }
    request = {"version": 1, "query": "Harbor renewal date", "max_matches": 2, "documents": [document]}
    code, response = run_source("document-intelligence", json.dumps(request).encode("utf-8"), tmp_path)
    assert code == 0
    assert [item["location"] for item in response["matches"]] == ["1002", "1"]
    assert response["omitted_matches"] == 1001
