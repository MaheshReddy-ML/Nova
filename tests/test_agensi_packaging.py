import hashlib
import json
import subprocess
import sys
from zipfile import ZipFile

import pytest

from marketplace.agensi import build


def put(root, member, content):
    path = root / member
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


@pytest.fixture
def sources(tmp_path):
    source = tmp_path / "source"
    put(source, "LICENSE", "Test fixture license\n")
    put(source, "marketplace/agensi/shared/artifacts.md", "Output handoffs\n")
    scripts = {
        "orchestrator": "route",
        "deep-research": "evidence",
        "fact-check": "verify",
        "market-intelligence": "compare",
        "lead-intelligence": "qualify",
        "smart-outreach": "draft",
        "document-intelligence": "extract",
        "voice-briefing": "brief",
        "context-optimizer": "select",
        "executive-reports": "report",
    }
    for name, stem in {**scripts, "lite": "evidence"}.items():
        skill = f"nova-{name}"
        base = f"skills/{skill}" if name != "lite" else "marketplace/agensi/lite/nova-lite"
        put(source, f"{base}/SKILL.md", f"---\nname: {skill}\ndescription: Tests archives.\n---\n# Instructions\n")
        put(source, f"{base}/references/workflow.md", "Workflow\n")
        if name != "lite":
            put(source, f"{base}/scripts/{stem}.py", 'import json\nprint(json.dumps({"status": "ok"}))\n')
    put(source, "skills/nova-deep-research/scripts/.env", "fixture-only\n")
    put(source, "skills/nova-deep-research/references/unreviewed.md", "fixture-only\n")
    return source


def test_builds_exact_reproducible_release(tmp_path, sources):
    first, second = tmp_path / "first", tmp_path / "second"
    build.build_release(first, sources)
    build.build_release(second, sources)
    build.verify_release(first, sources)
    manifest = json.loads((first / "manifest.json").read_text())
    expected = {
        "nova-lite.zip", "nova-deep-research.zip", "nova-market-intelligence.zip",
        "nova-outreach-intelligence.zip", "nova-intelligence-suite.zip",
    }
    assert {package["filename"] for package in manifest["packages"]} == expected
    assert {file.name for file in first.iterdir()} == expected | {"manifest.json", "SHA256SUMS"}
    for item in manifest["packages"]:
        artifact = first / item["filename"]
        data = artifact.read_bytes()
        assert data == (second / artifact.name).read_bytes()
        assert item["sha256"] == hashlib.sha256(data).hexdigest()
        assert item["bytes"] == len(data)
        with ZipFile(artifact) as archive:
            assert archive.testzip() is None
            assert archive.namelist() == sorted(archive.namelist())
            assert set(archive.namelist()) == set(item["files"])
            assert "LICENSE" in archive.namelist()
            assert not any(".env" in path or "unreviewed" in path for path in archive.namelist())
    assert (first / "manifest.json").read_bytes() == (second / "manifest.json").read_bytes()
    assert (first / "SHA256SUMS").read_bytes() == (second / "SHA256SUMS").read_bytes()


def test_single_and_pack_layout_and_isolated_script(tmp_path, sources):
    output = tmp_path / "out"
    build.build_release(output, sources)
    with ZipFile(output / "nova-deep-research.zip") as single:
        assert set(single.namelist()) == {"LICENSE", "SKILL.md", "references/workflow.md", "scripts/evidence.py"}
        original = single.read("scripts/evidence.py")
    with ZipFile(output / "nova-lite.zip") as lite:
        assert lite.read("scripts/evidence.py") == original
        assert b"name: nova-lite" in lite.read("SKILL.md")
    with ZipFile(output / "nova-outreach-intelligence.zip") as pack:
        assert {path for path in pack.namelist() if path.endswith("SKILL.md")} == {
            "skills/nova-lead-intelligence/SKILL.md", "skills/nova-smart-outreach/SKILL.md",
        }
        assert pack.read("README.md").startswith(b"# Nova Outreach Intelligence\n")
        assert "shared/artifacts.md" in pack.namelist()
    script = tmp_path / "isolated.py"
    script.write_bytes(original)
    result = subprocess.run(
        [sys.executable, "-I", str(script)], input="{}", text=True, capture_output=True,
        check=True, cwd=tmp_path, env={}, timeout=10,
    )
    assert json.loads(result.stdout) == {"status": "ok"}


def test_verify_rejects_changed_release_artifact(tmp_path, sources):
    output = tmp_path / "out"
    build.build_release(output, sources)
    artifact = output / "nova-lite.zip"
    artifact.write_bytes(artifact.read_bytes() + b"changed")
    with pytest.raises(ValueError, match="nova-lite.zip"):
        build.verify_release(output, sources)


def test_release_examples_run_from_actual_archive_files(tmp_path):
    output = tmp_path / "release"
    build.build_release(output)
    result = subprocess.run(
        [sys.executable, str(build.ROOT / "marketplace/agensi/examples.py"), "--archives", str(output)],
        text=True, capture_output=True, check=True, cwd=tmp_path, timeout=30,
    )
    samples = json.loads(result.stdout)
    assert samples["nova-lite"]["undated_ids"] == ["pricing"]
    assert samples["nova-deep-research"]["duplicates"] == [{"id": "copy", "kept_id": "packaging"}]
    market = samples["nova-market-intelligence"]["comparisons"]
    assert [[entry["value"] for entry in group["entries"]] for group in market] == [[3, 4.99]]
    outreach = samples["nova-outreach-intelligence"]
    assert outreach["qualification"]["leads"][0]["score"] == 60
    assert outreach["draft"]["status"] == "draft"
    suite = samples["nova-intelligence-suite"]
    assert [claim["status"] for claim in suite["checks"]["claims"]] == ["supported", "contradicted"]
    assert suite["memo"]["items"][0]["evidence_ids"] == suite["briefing"]["evidence_ids"]
    assert suite["checkpoint"]["ready_ids"] == ["memo"]
    assert suite["context_selection"]["records"][0]["id"] == "delivery"
    assert suite["passage_extraction"]["matches"][0]["document_id"] == "delivery"


@pytest.mark.parametrize(("source", "contents", "error"), [
    ("SKILL.md", "---\nname: unrelated\ndescription: an example.\n---\n", "name"),
    ("SKILL.md", "---\nname: nova-deep-research\nname: nova-deep-research\ndescription: an example.\n---\n", "duplicate"),
    ("SKILL.md", "---\nname: nova-deep-research\ndescription: []\n---\n", "description"),
    ("references/workflow.md", "sample\x00text", "text"),
    ("scripts/evidence.py", "# " + "a" * 20_000, "20 KB"),
])
def test_rejects_malformed_reviewed_files(tmp_path, sources, source, contents, error):
    put(sources, f"skills/nova-deep-research/{source}", contents)
    output = tmp_path / "out"
    with pytest.raises(ValueError, match=error):
        build.build_release(output, sources)
    assert not output.exists()
