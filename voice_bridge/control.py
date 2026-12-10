"""Local control service so Nova (a separate Python environment) can place voice-review calls.

    .venv/bin/python control.py           # starts the call page and control API on loopback
    .venv/bin/python control.py --tunnel  # public tunnel, requires a patched bridge and page password

API (bound to 127.0.0.1 only):
    GET  /health            {"ok": true, "public_url": ..., "ntfy": true}
    POST /calls             {"status_summary": ..., "questions": ..., "preview_url": ""}  -> {"id": ..., "status": "ringing"}
    GET  /calls/{id}        {"id", "status": "ringing" | "done" | "failed", "result"}

Call endpoints require X-Nova-Owner: 1 from a local, non-browser client. An active call occupies one worker.
"""
import argparse
import logging
import os
import re
import subprocess
import threading
import uuid

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware

if __package__:
    from .voice_bridge import _BRIDGE
else:
    from voice_bridge import _BRIDGE

log = logging.getLogger("voice_bridge.control")
TUNNEL_URL = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
CONTROL_PORT = int(os.getenv("VOICE_BRIDGE_CONTROL_PORT", "7861"))
MAX_PENDING_CALLS = 1
MAX_RETAINED_CALLS = 20
MAX_REQUEST_BYTES = 16_384


class CallRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

    status_summary: str = Field(min_length=1, max_length=1200)
    questions: str = Field(min_length=1, max_length=1200)
    preview_url: str = Field(default="", max_length=500)


def require_local_client(request):
    if "origin" in request.headers or request.headers.get("x-nova-owner") != "1":
        raise HTTPException(403, "Call control requires a local NOVA client.")


def start_tunnel(port, timeout=45):
    """Run a Cloudflare quick tunnel to the call page and return its public HTTPS URL (it changes on every start)."""
    process = subprocess.Popen(["cloudflared", "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{port}"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    ready = threading.Event()
    urls = []

    def monitor():
        try:
            with process.stderr:
                for line in process.stderr:
                    if not urls and (match := TUNNEL_URL.search(line)):
                        urls.append(match.group(0))
                        ready.set()
        finally:
            ready.set()

    reader = threading.Thread(target=monitor, name="cloudflared-logs", daemon=True)
    try:
        reader.start()
        if ready.wait(timeout) and urls:
            return urls[0], process
        raise RuntimeError("cloudflared did not report a tunnel URL. Check the network or use --no-tunnel.")
    except BaseException:
        stop_tunnel(process)
        if reader.is_alive():
            reader.join(timeout=1)
        raise


def stop_tunnel(process):
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def create_app():
    app = FastAPI(title="voice_bridge control", docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    jobs = {}
    jobs_lock = threading.Lock()

    @app.get("/health")
    def health():
        with jobs_lock:
            busy = _BRIDGE.call_lock.locked() or any(job["status"] == "ringing" for job in jobs.values())
        return {"ok": True, "public_url": _BRIDGE.public_url, "ntfy": _BRIDGE.phone_notice_available, "busy": busy}

    @app.post("/calls")
    async def start(request: Request):
        require_local_client(request)
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > MAX_REQUEST_BYTES:
                raise HTTPException(413, "Call request exceeded its size limit.")
            body.extend(chunk)
        try:
            data = CallRequest.model_validate_json(body)
        except ValidationError as exc:
            raise HTTPException(422, "Send a valid status summary, questions and optional preview URL.") from exc

        key = uuid.uuid4().hex
        job = {"id": key, "status": "ringing", "result": None}
        with jobs_lock:
            pending = sum(item["status"] == "ringing" for item in jobs.values())
            if pending >= MAX_PENDING_CALLS or _BRIDGE.call_lock.locked():
                raise HTTPException(409, "A voice review call is already active.")
            if len(jobs) >= MAX_RETAINED_CALLS:
                del jobs[next(iter(jobs))]
            jobs[key] = job

        def run():
            try:
                result = _BRIDGE.call(data.status_summary, data.questions, data.preview_url)
            except Exception as exc:  # noqa: BLE001 - report a structured failure to Nova
                log.warning("Voice call failed (%s)", type(exc).__name__)
                with jobs_lock:
                    job.update(status="failed", result="Voice review could not be completed.")
            else:
                with jobs_lock:
                    job.update(status="done", result=result[:20_000])

        try:
            threading.Thread(target=run, name=f"call-{key}", daemon=True).start()
        except RuntimeError as exc:
            with jobs_lock:
                del jobs[key]
            raise HTTPException(503, "Voice review worker could not start.") from exc
        return {"id": key, "status": "ringing", "result": None}

    @app.get("/calls/{key}")
    def status(key: str, request: Request):
        require_local_client(request)
        with jobs_lock:
            if key not in jobs:
                raise HTTPException(404, "Unknown call.")
            return jobs[key].copy()

    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    tunnel_mode = parser.add_mutually_exclusive_group()
    tunnel_mode.add_argument("--tunnel", action="store_true", help="start cloudflared after public access checks")
    tunnel_mode.add_argument("--no-tunnel", dest="tunnel", action="store_false", help="start without cloudflared (default)")
    parser.set_defaults(tunnel=False)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    tunnel = None
    log.info("Loading speech models and the call page (first start downloads them)...")
    _BRIDGE.ensure_server(public=args.tunnel)
    try:
        if args.tunnel:
            _BRIDGE.public_url, tunnel = start_tunnel(_BRIDGE.port)
        log.info("Ready. Call page: %s · ntfy topic set: %s · control API: http://127.0.0.1:%s",
                 _BRIDGE.public_url, bool(_BRIDGE.topic), CONTROL_PORT)
        uvicorn.run(create_app(), host="127.0.0.1", port=CONTROL_PORT, log_level="warning")
    finally:
        if tunnel:
            stop_tunnel(tunnel)


if __name__ == "__main__":
    main()
