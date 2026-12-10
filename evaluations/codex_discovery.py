"""Check local Codex skill discovery without sending a model turn."""

import argparse
import asyncio
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from evaluations.cases import SCRIPT_NAMES
from evaluations.run import ROOT


async def find_catalogue(codex: str, test_root: Path, control: Path) -> list[dict]:
    process = await asyncio.create_subprocess_exec(
        codex, "app-server",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        cwd=test_root,
        limit=2_097_152,
    )

    async def send(message):
        process.stdin.write((json.dumps(message) + "\n").encode("utf-8"))
        await process.stdin.drain()

    async def response(request_id):
        while line := await process.stdout.readline():
            message = json.loads(line)
            if message.get("id") == request_id:
                if "error" in message:
                    raise RuntimeError(f"Codex app-server rejected request {request_id}")
                return message["result"]
        raise RuntimeError(f"Codex app-server stopped before completing request {request_id}")

    try:
        async with asyncio.timeout(20):
            await send({
                "method": "initialize", "id": 1,
                "params": {"clientInfo": {"name": "nova_release_qa", "version": "1"}},
            })
            await response(1)
            await send({"method": "initialized", "params": {}})
            await send({
                "method": "skills/list", "id": 2,
                "params": {"cwds": [str(test_root), str(control)], "forceReload": True},
            })
            return (await response(2))["data"]
    finally:
        process.stdin.close()
        if process.returncode is None:
            process.terminate()
            try:
                await asyncio.wait_for(process.wait(), timeout=3)
            except TimeoutError:
                process.kill()
                await process.wait()


def inspect(codex: str) -> dict:
    names = {f"nova-{name}" for name in SCRIPT_NAMES}
    version = subprocess.check_output([codex, "--version"], timeout=5, text=True).strip()
    with tempfile.TemporaryDirectory(prefix="nova-codex-discovery-") as directory:
        root = Path(directory).resolve()
        test_root, control = root / "with-skills", root / "no-skills"
        for name in sorted(names):
            shutil.copytree(ROOT / "skills" / name, test_root / ".agents" / "skills" / name)
        control.mkdir()
        result = {
            entry["cwd"]: entry
            for entry in asyncio.run(find_catalogue(codex, test_root, control))
        }
        installed = result[str(test_root)]
        discovered = sorted(
            skill["name"]
            for skill in installed["skills"]
            if skill["name"] in names and skill.get("enabled")
            and Path(skill["path"]).is_relative_to(test_root)
        )
        control_names = sorted(skill["name"] for skill in result[str(control)]["skills"] if skill["name"] in names)
    return {
        "codex_version": version,
        "discovered": discovered,
        "missing": sorted(names - set(discovered)),
        "control_matches": control_names,
        "model_turns": 0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path, help="Write sanitized discovery results to this file")
    args = parser.parse_args()
    codex = shutil.which("codex")
    if not codex:
        parser.error("Codex CLI is unavailable")

    result = inspect(codex)
    serialized = json.dumps(result, indent=2) + "\n"
    print(serialized, end="")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(serialized, encoding="utf-8")
    return int(bool(result["missing"] or result["control_matches"]))


if __name__ == "__main__":
    raise SystemExit(main())
