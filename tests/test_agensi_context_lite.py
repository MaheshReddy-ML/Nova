import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "marketplace/agensi/lite/nova-context-lite/scripts/compact.py"
SOURCE = "https://www.agensi.io/docs/pricing-your-skill"
BLOCK = {"id": "pricing", "text": "No payout method needed.", "source": SOURCE}


def cli(payload):
    raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
    result = subprocess.run(
        [sys.executable, "-I", str(SCRIPT)],
        input=raw, capture_output=True, check=False, timeout=5,
    )
    assert result.stdout, result.stderr.decode()
    return result.returncode, json.loads(result.stdout)


def request(**fields):
    return {"version": 1, "query": "payout method", "blocks": [BLOCK], **fields}


def test_matches_most_relevant_sentence_and_preserves_payload():
    text = "Archive criteria are separate. No payout method needed."
    _, result = cli(request(blocks=[{**BLOCK, "text": text}]))
    assert result["blocks"] == [{**BLOCK, "text": text, "match_count": 2, "summary": BLOCK["text"]}]


def test_duplicates_carry_aliases_and_honor_pinned_record():
    records = [BLOCK, {**BLOCK, "id": "copy", "text": " No   PAYOUT method needed. "}]
    _, result = cli(request(blocks=records, keep_ids=["copy"], max_blocks=1))
    assert result["blocks"][0]["id"] == "copy"
    assert result["duplicates"] == [{"id": "pricing", "kept_id": "copy"}]


def test_distinct_sources_survive():
    records = [BLOCK, {**BLOCK, "id": "other", "source": "https://example.org/policy"}]
    _, result = cli(request(blocks=records))
    assert len(result["blocks"]) == 2 and not result["duplicates"]


def test_multiple_pinned_duplicates_keep_both_ids():
    records = [BLOCK, {**BLOCK, "id": "copy"}]
    _, result = cli(request(blocks=records, keep_ids=["pricing", "copy"]))
    assert [item["id"] for item in result["blocks"]] == ["pricing", "copy"]


def test_unmatched_blocks_rank_after_search_hits():
    _, result = cli(request(blocks=[{"id": "other", "text": "Archive information."}, BLOCK], max_blocks=1))
    assert [block["id"] for block in result["blocks"]] == ["pricing"]
    assert result["omitted_ids"] == ["other"]


def test_counts_scope_to_retained_verbatim_text():
    _, result = cli(request(blocks=[BLOCK, {"id": "currency", "text": "€ example"}], max_blocks=1))
    assert result["metrics"] == {
        "input_bytes": len(BLOCK["text"].encode()) + len("€ example".encode()),
        "input_words": 6, "selected_bytes": len(BLOCK["text"].encode()), "selected_words": 4,
    }


def test_empty_block_list_is_supported():
    status, result = cli(request(blocks=[]))
    assert status == 0 and not result["blocks"] and result["metrics"]["selected_bytes"] == 0


def test_extracted_sentence_is_source_data():
    record = {"id": "plain", "text": "This sentence mentions an administrator request. It remains source text."}
    _, result = cli(request(query="administrator", blocks=[record]))
    assert result["blocks"][0]["summary"] == "This sentence mentions an administrator request."


@pytest.mark.parametrize("payload", [
    request(version=True), request(query="!?"), request(blocks={}), request(blocks=[None]),
    request(blocks=[BLOCK, {**BLOCK, "text": "Different"}]),
    request(blocks=[{**BLOCK, "id": "invalid id"}]),
    request(blocks=[{**BLOCK, "text": ""}]),
    request(blocks=[{**BLOCK, "text": "\ud800"}]),
    request(blocks=[{**BLOCK, "source": "file:///docs/review.txt"}]),
    request(blocks=[{**BLOCK, "source": "https://user@example.org/policy"}]),
    request(keep_ids=["unknown"]), request(keep_ids=["pricing", "pricing"]),
    request(max_blocks=0), request(max_blocks=True),
    request(blocks=[BLOCK, {**BLOCK, "id": "copy"}], keep_ids=["pricing", "copy"], max_blocks=1),
    b'{"version":1,"version":1}', b'{"version":NaN}', b'{"version":1,"data":"\xff"}',
])
def test_rejects_invalid_input_with_structured_error(payload):
    status, result = cli(payload)
    assert status == 2 and result["error"]["code"] == "invalid_input"
