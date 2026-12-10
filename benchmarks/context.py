"""Compare full evidence context with bounded selection on the same fixed cases."""

import argparse
import hashlib
import json
import platform
from datetime import datetime
from importlib.metadata import version
from pathlib import Path
from statistics import median
from zoneinfo import ZoneInfo

from benchmarks.context_cases import cases
from evaluations.run import ROOT, execute

REPEATS = 5
ENCODING = "cl100k_base"
SCRIPT = ROOT / "skills/nova-context-optimizer/scripts/select.py"


def compact(value) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def metrics(query, records, facts, count_tokens):
    by_id = {record["id"]: record for record in records}
    missing_ids = sorted(set(facts) - by_id.keys())
    missing_facts = [
        record_id for record_id, fact in facts.items()
        if record_id not in by_id or fact not in by_id[record_id]["excerpt"]
    ]
    context = compact({"query": query, "records": records})
    return {
        "evidence_ids": list(by_id),
        "context_bytes": len(context.encode("utf-8")),
        "context_tokens": count_tokens(context),
        "evidence_recalled": len(facts) - len(missing_ids),
        "facts_preserved": len(facts) - len(missing_facts),
        "expected_count": len(facts),
        "missing_evidence_ids": missing_ids,
        "missing_fact_ids": missing_facts,
    }


def benchmark_case(case, count_tokens):
    payload = case["input"]
    times = []
    selected = None
    for _ in range(REPEATS):
        exit_code, output, elapsed_ms = execute("context-optimizer", "select.py", payload)
        if exit_code:
            raise ValueError(f"{case['id']} rejected its benchmark input")
        if selected is not None and selected != output:
            raise ValueError(f"{case['id']} selection was not repeatable")
        selected = output
        times.append(round(elapsed_ms, 3))
    if selected["used_chars"] > payload["budget_chars"]:
        raise ValueError(f"{case['id']} exceeded the evidence byte budget")

    return {
        "case": case["id"],
        "split": case["split"],
        "budget_bytes": payload["budget_chars"],
        "baseline": metrics(payload["query"], payload["records"], case["facts"], count_tokens),
        "selected": metrics(payload["query"], selected["records"], case["facts"], count_tokens),
        "selected_script_ms": times,
    }


def summarize(rows):
    tokens = sum(row["baseline"]["context_tokens"] for row in rows)
    selected_tokens = sum(row["selected"]["context_tokens"] for row in rows)
    return {
        "case_count": len(rows),
        "baseline_tokens": tokens,
        "selected_tokens": selected_tokens,
        "token_reduction": round(1 - selected_tokens / tokens, 6),
        "expected_evidence": sum(row["baseline"]["expected_count"] for row in rows),
        "baseline_evidence_recalled": sum(row["baseline"]["evidence_recalled"] for row in rows),
        "selected_evidence_recalled": sum(row["selected"]["evidence_recalled"] for row in rows),
        "baseline_facts_preserved": sum(row["baseline"]["facts_preserved"] for row in rows),
        "selected_facts_preserved": sum(row["selected"]["facts_preserved"] for row in rows),
        "selected_script_p50_ms": median(value for row in rows for value in row["selected_script_ms"]),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Raw JSON output path")
    args = parser.parse_args()

    try:
        import tiktoken
    except ImportError:
        parser.error("Install the documented tiktoken version in an isolated environment")
    encoding = tiktoken.get_encoding(ENCODING)

    def count_tokens(value):
        return len(encoding.encode_ordinary(value))

    fixture = cases()
    rows = [benchmark_case(case, count_tokens) for case in fixture]
    summary = {
        split: summarize([row for row in rows if row["split"] == split])
        for split in ("development", "held-out")
    }
    summary["all"] = summarize(rows)
    raw = {
        "protocol": "nova-context-v1",
        "measured_at": datetime.now(ZoneInfo("Asia/Kolkata")).isoformat(timespec="seconds"),
        "environment": {"platform": platform.platform(), "python": platform.python_version()},
        "source_sha256": hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),
        "fixture_sha256": hashlib.sha256(compact(fixture).encode("utf-8")).hexdigest(),
        "tokenizer": {"library": "tiktoken", "version": version("tiktoken"), "encoding": ENCODING},
        "provider_calls": 0,
        "model": None,
        "process_repeats": REPEATS,
        "results": rows,
        "summary": summary,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
