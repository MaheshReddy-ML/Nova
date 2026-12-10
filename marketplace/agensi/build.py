"""Build or verify the Nova Agensi release archives from an explicit file list."""

import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import tempfile
from zipfile import ZIP_STORED, ZipFile, ZipInfo

import yaml


ROOT = Path(__file__).resolve().parents[2]
MARKETPLACE = "marketplace/agensi"
DEFAULT_OUTPUT = ROOT / "dist/agensi-catalogue"
VERSION = "1.0.0"
SCRIPTS = {
    "nova-orchestrator": "route.py",
    "nova-deep-research": "evidence.py",
    "nova-fact-check": "verify.py",
    "nova-market-intelligence": "compare.py",
    "nova-lead-intelligence": "qualify.py",
    "nova-smart-outreach": "draft.py",
    "nova-document-intelligence": "extract.py",
    "nova-voice-briefing": "brief.py",
    "nova-context-optimizer": "select.py",
    "nova-executive-reports": "report.py",
}
PACKAGES = {
    "nova-research-lite": ("NOVA Research Lite", "0.00", ("nova-lite",)),
    "nova-context-lite": ("NOVA Context Lite", "0.00", ("nova-context-lite",)),
    "nova-factguard": ("NOVA FactGuard", "2.99", ("nova-fact-check",)),
    "nova-deeptrace-research": ("NOVA DeepTrace Research", "3.99", ("nova-deep-research",)),
    "nova-context-engine": ("NOVA Context Engine", "4.99", ("nova-context-optimizer",)),
    "nova-marketradar": ("NOVA MarketRadar", "4.99", ("nova-market-intelligence",)),
    "nova-smart-outreach": ("NOVA Smart Outreach", "3.99", ("nova-smart-outreach",)),
    "nova-document-intelligence": ("NOVA Document Intelligence", "3.99", ("nova-document-intelligence",)),
    "nova-voice-briefing": ("NOVA Voice Briefing", "2.99", ("nova-voice-briefing",)),
    "nova-lead-intelligence": ("NOVA Lead Intelligence", "4.99", ("nova-lead-intelligence",)),
    "nova-orchestrator-pro": ("NOVA Orchestrator Pro", "5.99", ("nova-orchestrator",)),
    "nova-intelligence-suite": ("NOVA Intelligence Suite", "19.99", tuple(SCRIPTS)),
}
FRONTMATTER_FIELDS = {
    "name", "description", "license", "compatibility", "metadata", "allowed-tools",
}


class FrontmatterLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        pairs = self.construct_pairs(node, deep=deep)
        mapping = {}
        for key, value in pairs:
            if not isinstance(key, str) or key in mapping:
                raise ValueError("frontmatter has a non-string or duplicate key")
            mapping[key] = value
        return mapping


def read_text(source: Path, member: str) -> str:
    path = source / member
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"Missing or linked package source {member}")
    text = path.read_text(encoding="utf-8")
    if not text.strip() or any(ord(char) < 32 and char not in "\n\t" for char in text):
        raise ValueError(f"Expected readable text in {member}")
    return text


def validate_skill(name: str, text: str) -> None:
    lines = text.splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError(f"{name} is missing YAML frontmatter")
    closing = lines.index("---", 1)
    data = yaml.load("\n".join(lines[1:closing]), Loader=FrontmatterLoader)
    if not isinstance(data, dict) or data.keys() - FRONTMATTER_FIELDS:
        raise ValueError(f"{name} contains invalid Agent Skills frontmatter fields")
    if data.get("name") != name or len(name) > 64 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise ValueError(f"{name} frontmatter name must match its directory")
    description = data.get("description")
    if not isinstance(description, str) or not description.strip() or len(description) > 1024:
        raise ValueError(f"{name} description must be a non-empty string of at most 1024 characters")
    for field in ("license", "compatibility", "allowed-tools"):
        if field in data and (not isinstance(data[field], str) or not data[field].strip()):
            raise ValueError(f"{name} {field} must be a non-empty string")
    if len(data.get("compatibility", "")) > 500:
        raise ValueError(f"{name} compatibility exceeds 500 characters")
    metadata = data.get("metadata", {})
    if not isinstance(metadata, dict) or any(not isinstance(value, str) for value in metadata.values()):
        raise ValueError(f"{name} metadata must map string keys to string values")
    if not any(line.strip() for line in lines[closing + 1:]) or len(lines) > 500:
        raise ValueError(f"{name} must contain instructions within 500 lines")


def skill_files(source: Path, name: str) -> dict[str, str]:
    if name == "nova-lite":
        directory = f"{MARKETPLACE}/lite/{name}"
        script = "scripts/evidence.py"
        script_source = f"skills/nova-deep-research/{script}"
    elif name == "nova-context-lite":
        directory = f"{MARKETPLACE}/lite/{name}"
        script = "scripts/compact.py"
        script_source = f"{directory}/{script}"
    else:
        directory = f"skills/{name}"
        script = f"scripts/{SCRIPTS[name]}"
        script_source = f"{directory}/{script}"
    files = {
        "SKILL.md": read_text(source, f"{directory}/SKILL.md"),
        "references/workflow.md": read_text(source, f"{directory}/references/workflow.md"),
        script: read_text(source, script_source),
    }
    if name == "nova-deep-research":
        for member in ("scripts/trace.py", "references/trace.md"):
            files[member] = read_text(source, f"{directory}/{member}")
    validate_skill(name, files["SKILL.md"])
    for member, content in files.items():
        if member.startswith("scripts/"):
            if len(content.encode("utf-8")) >= 20_000:
                raise ValueError(f"{name} {member} exceeds Nova's 20 KB script budget")
            compile(content, f"{name}/{member}", "exec")
    return files


def package_files(source: Path, title: str, skills: tuple[str, ...]) -> dict[str, str]:
    files = {"LICENSE": read_text(source, "LICENSE")}
    if len(skills) == 1:
        files.update(skill_files(source, skills[0]))
    else:
        files["README.md"] = f"# {title}\n\n" + "\n".join(
            f"- {skill}" for skill in skills
        ) + "\n"
        files["shared/artifacts.md"] = read_text(source, f"{MARKETPLACE}/shared/artifacts.md")
        for skill in skills:
            files.update({f"skills/{skill}/{path}": text for path, text in skill_files(source, skill).items()})
    # Use the stricter agent-upload envelope for all text-only release candidates.
    if len(skills) > 50 or len(files) > 100 or sum(map(len, files.values())) > 6_000_000:
        raise ValueError(f"{title} exceeds Agensi delivery limits")
    return files


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def release_files(source: Path) -> dict[str, bytes]:
    source = source.resolve()
    manifest = {"version": VERSION, "packages": []}
    archives = {}
    for slug, (title, price, skills) in PACKAGES.items():
        files = package_files(source, title, skills)
        filename = f"{slug}.zip"
        buffer = io.BytesIO()
        members = {}
        with ZipFile(buffer, "w", compression=ZIP_STORED) as archive:
            for path, value in sorted(files.items()):
                data = value.encode("utf-8")
                entry = ZipInfo(path)
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                archive.writestr(entry, data)
                members[path] = sha256(data)
        payload = buffer.getvalue()
        if len(payload) > 5_000_000:
            raise ValueError(f"{filename} exceeds the Agensi agent upload size limit")
        with ZipFile(io.BytesIO(payload)) as archive:
            if archive.testzip() or archive.namelist() != list(members):
                raise ValueError(f"{filename} failed ZIP member verification")
        archives[filename] = payload
        manifest["packages"].append({
            "filename": filename, "title": title, "price_usd": price, "skills": list(skills),
            "bytes": len(payload), "sha256": sha256(payload), "file_count": len(members),
            "skill_count": len(skills), "files": members,
        })
    artifacts = {**archives, "manifest.json": (json.dumps(manifest, indent=2) + "\n").encode("utf-8")}
    artifacts["SHA256SUMS"] = "".join(
        f"{sha256(data)}  {filename}\n" for filename, data in sorted(artifacts.items())
    ).encode("utf-8")
    return artifacts


def build_release(output: Path, source: Path = ROOT) -> None:
    artifacts = release_files(source)
    check_output_members(output, artifacts)
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as staging:
        for filename, data in artifacts.items():
            (Path(staging) / filename).write_bytes(data)
        for filename in artifacts:
            (Path(staging) / filename).replace(output / filename)


def verify_release(output: Path, source: Path = ROOT) -> None:
    artifacts = release_files(source)
    check_output_members(output, artifacts)
    for filename, expected in artifacts.items():
        path = output / filename
        if not path.is_file() or path.stat().st_size != len(expected) or path.read_bytes() != expected:
            raise ValueError(f"Missing or different artifact {filename}")


def check_output_members(output: Path, artifacts: dict[str, bytes]) -> None:
    unexpected = sorted(item.name for item in output.glob("*.zip") if item.name not in artifacts)
    if unexpected:
        raise ValueError(f"Use a clean output directory. Unexpected ZIPs: {', '.join(unexpected)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=DEFAULT_OUTPUT, type=Path)
    parser.add_argument("--verify", action="store_true", help="compare existing artifacts against a clean local build")
    args = parser.parse_args()
    try:
        if not args.verify:
            build_release(args.output)
        verify_release(args.output)
    except (OSError, ValueError, SyntaxError, yaml.YAMLError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"Verified {len(PACKAGES)} archives, manifest.json and SHA256SUMS in {args.output}")


if __name__ == "__main__":
    main()
