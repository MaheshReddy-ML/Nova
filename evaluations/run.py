"""Exercise each standalone script in a clean, temporary directory."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from time import perf_counter_ns
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Case:
    skill: str
    name: str
    script: str
    payload: Any
    expected: dict[str, Any]
    exit_code: int = 0

    @property
    def id(self) -> str:
        return f"{self.skill}/{self.name}"


@dataclass(frozen=True)
class Result:
    id: str
    passed: bool
    exit_code: int | None
    elapsed_ms: float
    detail: str = ""


def execute(skill: str, script: str, payload: Any) -> tuple[int, dict, float]:
    """Copy only the distributed script and run it with an isolated environment."""
    script_path = ROOT / "skills" / f"nova-{skill}" / "scripts" / script
    with tempfile.TemporaryDirectory(prefix="nova-evaluation-") as directory:
        isolated = Path(directory) / script
        isolated.write_bytes(script_path.read_bytes())
        started = perf_counter_ns()
        result = subprocess.run(
            [sys.executable, "-I", str(isolated)],
            input=json.dumps(payload, ensure_ascii=False, allow_nan=False),
            encoding="utf-8",
            capture_output=True,
            cwd=directory,
            env={"LC_ALL": "C.UTF-8", "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")},
            timeout=5,
            check=False,
        )
        elapsed_ms = (perf_counter_ns() - started) / 1_000_000
    if result.stderr:
        raise ValueError("Script wrote to stderr")
    try:
        output = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise ValueError("Script did not produce a single JSON value") from exc
    if not isinstance(output, dict):
        raise ValueError("Script output was not an object")
    return result.returncode, output, elapsed_ms


def select(output: Any, path: str) -> Any:
    for part in path.split("."):
        if part == "#":
            output = len(output)
        elif isinstance(output, list):
            output = output[int(part)]
        else:
            output = output[part]
    return output


def evaluate(case: Case) -> Result:
    try:
        exit_code, output, elapsed_ms = execute(case.skill, case.script, case.payload)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        detail = type(exc).__name__ if isinstance(exc, OSError) else str(exc)
        return Result(case.id, False, None, 0, detail)
    if exit_code != case.exit_code:
        return Result(case.id, False, exit_code, elapsed_ms, f"Expected exit {case.exit_code}")
    for path, expected in case.expected.items():
        try:
            actual = select(output, path)
        except (IndexError, KeyError, TypeError, ValueError):
            return Result(case.id, False, exit_code, elapsed_ms, f"Missing field {path}")
        if actual != expected:
            return Result(
                case.id, False, exit_code, elapsed_ms,
                f"{path} expected {expected!r}, received {actual!r}",
            )
    return Result(case.id, True, exit_code, elapsed_ms)


def main() -> int:
    from evaluations.cases import all_cases

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path, help="Write per-case results to this file")
    args = parser.parse_args()

    results = [evaluate(case) for case in all_cases()]
    passed = sum(result.passed for result in results)
    for result in results:
        if not result.passed:
            print(f"FAIL {result.id} ({result.detail})")
    print(f"{passed}/{len(results)} portable scenarios passed")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(
            json.dumps([asdict(result) for result in results], indent=2) + "\n",
            encoding="utf-8",
        )
    return int(passed != len(results))


if __name__ == "__main__":
    raise SystemExit(main())
