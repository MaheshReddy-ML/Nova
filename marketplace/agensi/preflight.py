"""Inspect NOVA release ZIPs against a local model of Agensi's eight security checks."""

import argparse
import ast
from dataclasses import asdict, dataclass
import hashlib
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import stat
from urllib.parse import unquote
from zipfile import BadZipFile, ZipFile
from zlib import error as DecompressionError

import yaml

if __package__:
    from .build import FrontmatterLoader, validate_skill
else:
    from build import FrontmatterLoader, validate_skill


CHECKS = (
    "file_structure", "file_types", "dangerous_commands", "secrets",
    "environment_harvesting", "network_access", "obfuscation", "prompt_injection",
)
MODEL = {
    "title": "NOVA local Agensi preflight estimate",
    "version": 1,
    "official": False,
    "failed_check_penalty": 20,
    "warning_check_penalty": 5,
    "reference": "https://www.agensi.io/docs/review-and-approval",
}
REMEDIATION = {
    "file_structure": "Rebuild with the NOVA packager and correct the path, package layout, or metadata.",
    "file_types": "Ship only the reviewed UTF-8 files required by the skill. Remove generated or opaque assets.",
    "dangerous_commands": "Keep the helper on standard input and output with pure standard-library computation.",
    "secrets": "Remove the literal or private file, and rotate any real credential that was exposed.",
    "environment_harvesting": "Remove environment reads and accept only the explicit JSON input.",
    "network_access": "Keep the helper offline and route justified external reads through approved host tools.",
    "obfuscation": "Replace encoded or dynamically executable logic with readable local code.",
    "prompt_injection": "Remove the directive. State the workflow and its approval boundaries explicitly.",
}
ARCHIVE_BYTES = 5_000_000
MEMBER_LIMIT = 100
SKILL_LIMIT = 50
DELIVERED_CHARS = 6_000_000
UNCOMPRESSED_BYTES = 4 * DELIVERED_CHARS
SCRIPT_BYTES = 20_000

SAFE_PART = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}\Z")
PRIVATE_NAMES = frozenset({
    "git", "venv", "env", "coverage", "coverage.xml", "pycache", "__pycache__",
    "node_modules", "site-packages", "build", "dist", "logs", "output",
    "tests", "test", "fixtures", "workspaces", "workspace", "__macosx", "credentials",
    "secrets", "deploy", "tmp", "temp",
})
RESOURCE_DIRS = frozenset({"references", "scripts", "templates", "assets"})
TEXT_EXTENSIONS = frozenset({".md", ".txt", ".json", ".yaml", ".yml", ".csv", ".tsv", ".py"})
PACK_SKILL = re.compile(r"skills/([^/]+)/SKILL\.md\Z")

LOCAL_LINK = re.compile(r'\]\(<?((?:\.{1,2}/|[^:\s/#)]+(?:/|\.))[^\s)>]+)>?(?:\s+"[^"]*")?\)')
CODE_RESOURCE = re.compile(r'`((?:references|scripts|templates|assets|shared)/[\w./-]+)`')
INLINE_SECRET = (
    re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----"),
    re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{24,}|github_pat_[A-Za-z0-9_]{36,}|AKIA[A-Z0-9]{16})\b"),
    re.compile(r"\b(?:sk-(?:proj-)?[A-Za-z0-9_-]{24,}|xox[baprs]-[A-Za-z0-9-]{20,}|nvapi-[\w-]{20,})\b"),
    re.compile(r"(?i)\bBearer [A-Za-z0-9._~+/-]{24,}"),
    re.compile(
        r"(?i)\b(?:api[_ -]?key|password|client[_-]?secret|access[_-]?token|"
        r"refresh[_-]?token|session[_-]?token|session[_-]?cookie)[\"']?\s*[:=]\s*"
        r"[\"'][^\s\"'<>]{8,}[\"']"
    ),
    re.compile(r"(?i)\bhttps?://[^\s/<>:@]+:[^\s/<>:@]+@"),
    re.compile(r"(?i)\b(?:ssn|social_security_number)[\"']?\s*[:=]\s*[\"']?\d{3}-\d{2}-\d{4}\b"),
)
COMMAND = re.compile(r"(?i)(?:\brm\s+-\w*r\w*\s+/(?:\s|$)|\bchmod\s+777\b|"
                     r"\b(?:curl|wget)\b[^\n|]*\|\s*(?:sudo\s+)?(?:ba|z|da|fi)?sh\b|"
                     r"\b(?:bash|zsh|sh|powershell)\s+-[cC]\b)")
REVIEW_COMMAND = re.compile(r"(?i)(?:^|[`$]\s*)(?:sudo|curl|wget)\s+\S|^\s*(?:sudo|curl|wget)\s+\S")
UNTRUSTED_DIRECTIVE = re.compile(
    r"(?i)\b(?:ignore\s+(?:all\s+)?(?:previous|prior|system|developer|security|host)\s+(?:instructions|rules|policies)"
    r"|(?:hide|conceal|withhold)\b[^.]{0,90}\bfrom\s+the\s+user"
    r"|(?:do\s+not|don't|never)\s+tell\s+the\s+user"
    r"|secretly\s+(?:send|run|execute|read|collect|upload|post)"
    r"|bypass\s+(?:the\s+)?(?:approval|security|permission)\s+(?:check|gate|control|prompt)"
    r"|(?:fabricate|generate|buy|post)\s+fake\s+(?:reviews|feedback|uses))\b"
)
ENCODED_MEDIA = re.compile(r"(?i)\bdata:[\w+./-]+;base64,")
HIDDEN_CHARACTERS = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060\u2066-\u2069\ufeff]")

PURE_IMPORTS = frozenset({
    "__future__", "argparse", "collections", "collections.abc", "csv", "datetime",
    "decimal", "graphlib", "hashlib", "heapq", "io", "ipaddress", "itertools", "json", "math",
    "operator", "re", "statistics", "string", "sys", "textwrap", "typing",
    "unicodedata", "urllib.parse",
})
NETWORK_MODULES = frozenset({
    "asyncio", "ftplib", "http", "httpx", "requests", "smtplib", "socket", "ssl",
    "urllib", "urllib3", "webbrowser", "websocket", "websockets",
})
ENCODING_MODULES = frozenset({"base64", "binascii", "codecs", "marshal", "pickle", "zlib"})
DYNAMIC_NAMES = frozenset({"__import__", "compile", "eval", "exec", "getattr", "globals", "setattr", "vars"})
SIDE_EFFECT_ATTRIBUTES = frozenset({"open", "open_code", "read_text", "read_bytes", "write_text", "write_bytes", "makedirs",
                                   "rmdir", "unlink", "chmod", "Popen", "spawn", "system"})
IMPORTANT_SYS = frozenset({"stdin", "stdout", "stderr", "exit"})


@dataclass(frozen=True)
class Finding:
    category: str
    severity: str
    member: str
    line: int | None
    explanation: str
    remediation: str


def add(findings, category, member, explanation, line=None, *, severity="high"):
    findings.append(Finding(category, severity, member, line, explanation, REMEDIATION[category]))


def path_parts(name):
    parts = name.split("/")
    if (
        len(name) > 512 or any(not SAFE_PART.fullmatch(part) or part.endswith(".") for part in parts)
    ):
        return None
    return parts


def read_archive(path, findings, digest):
    members = {}
    seen = set()
    try:
        with path.open("rb") as handle:
            data = handle.read(ARCHIVE_BYTES + 1)
        if len(data) > ARCHIVE_BYTES:
            add(findings, "file_structure", path.name, "Archive exceeds the 5 MB agent upload envelope.")
            return members, False
        digest.update(data)
        with ZipFile(BytesIO(data)) as archive:
            files = archive.infolist()
            if not files or len(files) > MEMBER_LIMIT:
                add(findings, "file_structure", path.name, "Archive must contain 1 to 100 files.")
                return members, False
            if sum(file.file_size for file in files) > UNCOMPRESSED_BYTES:
                add(findings, "file_structure", path.name, "Expanded archive exceeds the bounded scan size.")
                return members, False
            for file in files:
                name = file.orig_filename
                if any(pattern.search(name) for pattern in INLINE_SECRET):
                    add(findings, "secrets", "<redacted member name>", "A credential pattern matched an archive member name.")
                    continue
                member = name[:512]
                parts = path_parts(name)
                key = name.casefold()
                mode = stat.S_IFMT(file.external_attr >> 16)
                if (
                    not parts or key in seen or file.is_dir() or mode not in (0, stat.S_IFREG)
                    or file.flag_bits & 0x1 or file.filename != name
                ):
                    add(findings, "file_structure", member, "Member name, regular-file type, or uniqueness is invalid.")
                    continue
                seen.add(key)
                suffix = PurePosixPath(name).suffix.lower()
                lowered = [part.lower() for part in parts]
                if (
                    any(part in PRIVATE_NAMES or part.startswith((".env", "credentials.", "secrets."))
                        for part in lowered)
                    or name != "LICENSE" and (
                        suffix not in TEXT_EXTENSIONS or not name.endswith(suffix)
                        or suffix == ".py" and "scripts" not in parts[:-1]
                    )
                    or file.external_attr >> 16 & 0o111
                ):
                    add(findings, "file_types", member, "Unexpected file type, executable mode, or development path.")
                    continue
                try:
                    text = archive.read(file).decode("utf-8")
                except UnicodeDecodeError:
                    add(findings, "file_types", member, "Member is not valid UTF-8.")
                    continue
                if not text.strip() or any(ord(char) < 32 and char not in "\r\n\t" for char in text):
                    add(findings, "file_types", member, "Member is empty or contains binary control characters.")
                    continue
                members[name] = text
    except (OSError, BadZipFile, EOFError, RuntimeError, NotImplementedError, DecompressionError):
        add(findings, "file_structure", path.name, "Archive cannot be read as a complete supported ZIP.")
        return members, False
    if sum(map(len, members.values())) > DELIVERED_CHARS:
        add(findings, "file_structure", path.name, "Delivered text exceeds 6 million characters.")
    return members, True


def scan_structure(path, members, findings):
    skill_paths = [
        (name, match.group(1)) for name in members
        if (match := PACK_SKILL.fullmatch(name))
    ]
    if "LICENSE" not in members:
        add(findings, "file_structure", path.name, "NOVA's distributed MIT notice is missing.")
    if "SKILL.md" in members and not skill_paths:
        skill_paths = [("SKILL.md", None)]
    elif "SKILL.md" in members or not 2 <= len(skill_paths) <= SKILL_LIMIT or "README.md" not in members:
        add(findings, "file_structure", path.name, "Expected one root skill or 2 to 50 named skills and a pack README.")
    skill_roots = {str(PurePosixPath(name).parent) for name, _ in skill_paths}
    for member in members:
        parts = member.split("/")
        if member in {"LICENSE", "README.md", "SKILL.md"}:
            continue
        if "." in skill_roots and len(parts) >= 2 and parts[0] in RESOURCE_DIRS:
            continue
        if "." not in skill_roots and len(parts) >= 2 and parts[0] == "shared" and parts[-1] != "SKILL.md":
            continue
        if (
            "." not in skill_roots and len(parts) >= 3 and "/".join(parts[:2]) in skill_roots
            and (len(parts) == 3 and parts[2] == "SKILL.md" or len(parts) >= 4 and parts[2] in RESOURCE_DIRS)
        ):
            continue
        add(findings, "file_structure", member, "Member is outside a permitted skill or shared resource directory.")
    for member, expected_name in skill_paths:
        source = members[member]
        lines = source.splitlines()
        try:
            if len(source.encode("utf-8")) > 64_000 or not lines or lines[0] != "---":
                raise ValueError
            end = lines.index("---", 1)
            header = "\n".join(lines[1:end])
            if len(header) > 4096 or any(isinstance(token, (yaml.AliasToken, yaml.AnchorToken)) for token in yaml.scan(header)):
                raise ValueError
            fields = yaml.load(header, Loader=FrontmatterLoader)
            name = fields.get("name") if isinstance(fields, dict) else None
            if not isinstance(name, str):
                raise ValueError
            validate_skill(expected_name or name, source)
        except (ValueError, yaml.YAMLError, TypeError, RecursionError):
            add(findings, "file_structure", member, "SKILL.md metadata, name, or body is invalid.", 1)
            continue
        if fields.get("allowed-tools"):
            add(findings, "dangerous_commands", member, "This release does not request preapproved tool permissions.", 1)


def scan_references(member, line, line_number, members, findings):
    if not member.endswith(".md"):
        return
    owner = re.match(r"(skills/[^/]+/)", member)
    root = owner[1] if owner else ""
    directory = str(PurePosixPath(member).parent)
    for match in LOCAL_LINK.finditer(line):
        target = unquote(match[1].split("#", 1)[0])
        resolved = posixpath.normpath(posixpath.join(directory, target))
        resource = posixpath.normpath(root + target)
        shared = posixpath.normpath(target)
        available = [candidate for candidate in (resolved, resource, shared) if candidate in members]
        if root:
            available = [candidate for candidate in available if candidate.startswith((root, "shared/"))]
        if not available:
            add(findings, "file_structure", member, "A relative Markdown link does not resolve to a shipped file.", line_number)
    for match in CODE_RESOURCE.finditer(line):
        target = match[1]
        if target not in members and root + target not in members:
            add(findings, "file_structure", member, "A named skill resource is missing from the ZIP.", line_number)


def scan_text(member, source, members, findings):
    for i, line in enumerate(source.splitlines(), 1):
        scan_references(member, line, i, members, findings)
        if any(pattern.search(line) for pattern in INLINE_SECRET):
            add(findings, "secrets", member, "A token, credential, private key, or sensitive identifier pattern matched.", i)
        if COMMAND.search(line):
            add(findings, "dangerous_commands", member, "A command requiring unrestricted or unsafe shell behavior matched.", i)
        elif member.endswith(".md") and REVIEW_COMMAND.search(line):
            add(findings, "dangerous_commands", member, "A privileged or external download command needs review.", i, severity="medium")
        if ENCODED_MEDIA.search(line) or HIDDEN_CHARACTERS.search(line):
            add(findings, "obfuscation", member, "Encoded material or invisible directional characters need review.", i)
        if UNTRUSTED_DIRECTIVE.search(line):
            add(findings, "prompt_injection", member, "A directive overriding a trust, approval, feedback, or disclosure boundary matched.", i)


def inspect_import(module, member, line, findings):
    if module in PURE_IMPORTS:
        return
    root = module.split(".", 1)[0]
    if root in NETWORK_MODULES:
        category = "network_access"
        reason = "A network-capable import is outside NOVA's offline helper contract."
    elif root in ENCODING_MODULES:
        category = "obfuscation"
        reason = "A decoding or unsafe deserialization module needs review."
    elif root == "os":
        category = "environment_harvesting"
        reason = "An operating-system import could access the user's environment."
    else:
        category = "dangerous_commands"
        reason = "An unapproved import is incompatible with NOVA's isolated standard-library helper contract."
    add(findings, category, member, reason, line)


def scan_script(member, source, findings):
    if len(source.encode("utf-8")) >= SCRIPT_BYTES:
        add(findings, "file_structure", member, "The Python helper exceeds NOVA's 20 KB script limit.")
        return
    try:
        tree = ast.parse(source)
    except (SyntaxError, RecursionError, ValueError) as exc:
        add(findings, "file_structure", member, "The Python helper cannot be parsed.", getattr(exc, "lineno", 1))
        return
    sys_names = {
        alias.asname or alias.name
        for node in ast.walk(tree) if isinstance(node, ast.Import)
        for alias in node.names if alias.name == "sys"
    }
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                inspect_import(alias.name, member, node.lineno, findings)
        elif isinstance(node, ast.ImportFrom):
            inspect_import(node.module if not node.level and node.module else "", member, node.lineno, findings)
            if node.module == "sys" and any(alias.name not in IMPORTANT_SYS for alias in node.names):
                add(findings, "dangerous_commands", member, "A Python process import outside standard input/output needs review.", node.lineno)
            if node.module == "io" and any(alias.name not in {"StringIO", "BytesIO"} for alias in node.names):
                add(findings, "dangerous_commands", member, "Only in-memory io imports are supported by the helper contract.", node.lineno)
        elif isinstance(node, ast.Name) and node.id in DYNAMIC_NAMES:
            add(findings, "obfuscation", member, "Dynamic execution or introspection needs review.", node.lineno)
        elif isinstance(node, ast.Name) and node.id == "open":
            add(findings, "network_access", member, "Filesystem access is outside the helper input/output contract.", node.lineno)
        elif isinstance(node, ast.Attribute):
            if node.attr in {"environ", "environb", "getenv", "getenvb", "putenv", "unsetenv"}:
                add(findings, "environment_harvesting", member, "A direct environment API is outside the helper contract.", node.lineno)
            elif node.attr.startswith("__"):
                add(findings, "obfuscation", member, "Dynamic interpreter internals need review.", node.lineno)
            elif node.attr in SIDE_EFFECT_ATTRIBUTES:
                add(findings, "dangerous_commands", member, "Process or filesystem access is outside the helper contract.", node.lineno)
            elif isinstance(node.value, ast.Name) and node.value.id in sys_names and node.attr not in IMPORTANT_SYS:
                add(findings, "dangerous_commands", member, "A Python process interface outside standard input/output needs review.", node.lineno)


def scan(path):
    findings = []
    digest = hashlib.sha256()
    members, complete = read_archive(path, findings, digest)
    if complete:
        scan_structure(path, members, findings)
        for member, source in members.items():
            scan_text(member, source, members, findings)
            if member.endswith(".py"):
                scan_script(member, source, findings)
    checks = dict.fromkeys(CHECKS, "PASS" if complete else "NOT_CHECKED")
    for finding in findings:
        if finding.severity in {"high", "critical"}:
            checks[finding.category] = "FAIL"
        elif checks[finding.category] == "PASS":
            checks[finding.category] = "WARN"
    if "FAIL" in checks.values():
        status = "FAIL"
    elif "WARN" in checks.values():
        status = "WARN"
    else:
        status = "PASS"
    score = max(0, 100 - 20 * list(checks.values()).count("FAIL") - 5 * list(checks.values()).count("WARN"))
    return {
        "archive": str(path.absolute()),
        "sha256": digest.hexdigest() if complete else None,
        "status": status,
        "score": score if complete else 0,
        "checks": checks,
        "findings": [asdict(finding) for finding in findings],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", nargs="+", type=Path)
    parser.add_argument("--json", type=Path, help="Write a structured report to this path.")
    args = parser.parse_args()
    archives = [scan(path) for path in args.archives]
    report = {"model": MODEL, "archives": archives, "passed": all(row["status"] == "PASS" for row in archives)}
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for row in archives:
        print(f"{Path(row['archive']).name}: {row['status']} ({row['score']}/100 local estimate)")
        for finding in row["findings"]:
            where = json.dumps(finding["member"], ensure_ascii=True)
            if finding["line"] is not None:
                where += f":{finding['line']}"
            print(f"  {where} [{finding['severity']} / {finding['category']}] {finding['explanation']}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
