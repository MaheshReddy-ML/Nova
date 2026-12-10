"""Fail CI on unreviewed advisories while retaining the complete audit report."""

import json
import sys
from pathlib import Path

# Riva 2.21.1 requires this exact version. See docs/commercial-release.md for
# applicability and the newer Riva versions' conflicting WebSocket constraint.
REVIEWED = {
    ("setuptools", "78.1.1", "PYSEC-2026-3447"),
    ("setuptools", "78.1.1", "GHSA-xmj3-9gf7-h52w"),
}


def main(report_path):
    report = json.loads(Path(report_path).read_text(encoding="utf-8"))
    dependencies = report["dependencies"]
    if not dependencies:
        raise ValueError("No dependencies audited")
    failures = 0
    for package in dependencies:
        if "skip_reason" in package:
            print(f"Unaudited dependency: {package['name']}")
            failures += 1
        findings = {item["id"] for item in package.get("vulns", [])}
        for advisory in sorted(findings):
            record = (package["name"], package["version"], advisory)
            reviewed = record in REVIEWED
            print(f"{'Reviewed' if reviewed else 'Unreviewed'} advisory: {' '.join(record)}")
            failures += not reviewed
    print(f"Audited {len(dependencies)} dependencies. {failures} unreviewed findings or skips.")
    return int(failures > 0)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
