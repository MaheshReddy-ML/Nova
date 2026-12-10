import asyncio
import subprocess
import sys
import threading
import time
from types import SimpleNamespace

import httpx
import pytest
from fastapi.testclient import TestClient

from nova import research as research_module
from nova.domain import NovaError
from nova.research import PublicResearch
from nova.store import Store


class SlowResponse(httpx.AsyncByteStream):
    async def __aiter__(self):
        yield b"first chunk"
        await asyncio.sleep(0.2)
        yield b"second chunk"


async def test_public_page_has_an_absolute_deadline(tmp_path, monkeypatch):
    store = Store(tmp_path / "research.db")
    research = PublicResearch(store)
    await research.close()
    monkeypatch.setattr(research_module, "PAGE_TIMEOUT", 0.05, raising=False)

    async def destination(url):
        return url, "public.example"

    monkeypatch.setattr(research, "destination", destination)
    transport = httpx.MockTransport(lambda request: httpx.Response(200, stream=SlowResponse()))
    try:
        async with httpx.AsyncClient(transport=transport) as research.client:
            with pytest.raises(NovaError) as error:
                await research.request("https://public.example/")
        assert error.value.code == "web_timeout" and error.value.transient
        assert not research.lock.locked()
    finally:
        store.db.close()


async def test_openverse_stops_reading_at_the_response_budget(tmp_path, monkeypatch):
    store = Store(tmp_path / "research.db")
    research = PublicResearch(store)
    await research.close()
    monkeypatch.setattr(research_module, "MAX_PAGE", 12)
    read = []

    class ObservedResponse(httpx.AsyncByteStream):
        async def __aiter__(self):
            for number in range(3):
                read.append(number)
                yield b"some data"

    transport = httpx.MockTransport(lambda request: httpx.Response(200, stream=ObservedResponse()))
    try:
        async with httpx.AsyncClient(transport=transport) as research.client:
            with pytest.raises(NovaError) as error:
                await research.openverse("industrial design")
        assert error.value.code == "openverse_response"
        assert read == [0, 1]
        assert store.cached("openverse:v1:industrial design") is None
    finally:
        store.db.close()


def test_bridge_control_rejects_browser_and_untrusted_host(monkeypatch):
    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")
    from voice_bridge import control

    def unexpected_call(*args):
        pytest.fail("Invalid requests must never reach the bridge")

    monkeypatch.setattr(control._BRIDGE, "call", unexpected_call)
    body = {"status_summary": "Sample summary", "questions": "Sample question"}
    with TestClient(control.create_app(), base_url="http://127.0.0.1") as client:
        assert client.get("/health").status_code == 200
        assert client.get("/health", headers={"host": "different.example"}).status_code == 400
        assert client.post("/calls", json=body).status_code == 403
        headers = {"x-nova-owner": "1", "origin": "http://127.0.0.1"}
        assert client.post("/calls", json=body, headers=headers).status_code == 403
        headers.pop("origin")
        assert client.post("/calls", json={**body, "questions": 42}, headers=headers).status_code == 422
        assert client.post("/calls", json={**body, "questions": "a" * 20000}, headers=headers).status_code == 413


def test_bridge_control_bounds_jobs_and_protects_transcripts(monkeypatch):
    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")
    from voice_bridge import control

    launched, release = threading.Event(), threading.Event()

    def call(*args):
        launched.set()
        assert release.wait(5)
        return "Review transcript"

    bridge = SimpleNamespace(call=call, call_lock=threading.Lock(), public_url="", phone_notice_available=False)
    monkeypatch.setattr(control, "_BRIDGE", bridge)
    monkeypatch.setattr(control, "MAX_PENDING_CALLS", 1, raising=False)
    body = {"status_summary": "Sample summary", "questions": "Sample question"}
    owner = {"x-nova-owner": "1"}
    with TestClient(control.create_app(), base_url="http://localhost:7861") as client:
        try:
            launched_job = client.post("/calls", json=body, headers=owner)
            assert launched_job.status_code == 200 and launched.wait(5)
            status_url = f"/calls/{launched_job.json()['id']}"
            assert client.post("/calls", json=body, headers=owner).status_code == 409
            assert client.get(status_url).status_code == 403
            assert client.get(status_url, headers=owner).json()["status"] == "ringing"
        finally:
            release.set()
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            job = client.get(status_url, headers=owner).json()
            if job["status"] == "done":
                break
            time.sleep(0.01)
        assert job["status"] == "done" and job["result"] == "Review transcript"


def test_public_voice_page_requires_auth_before_loading_models(monkeypatch):
    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")
    monkeypatch.setenv("VOICE_BRIDGE_HOST", "127.0.0.1")
    monkeypatch.setenv("PUBLIC_TUNNEL_URL", "https://voice.example")
    monkeypatch.delenv("VOICE_BRIDGE_PASSWORD", raising=False)
    from voice_bridge import voice_bridge

    bridge = voice_bridge._Bridge()
    monkeypatch.setattr(bridge, "_models", lambda: pytest.fail("Models must not load before the access check"))
    with pytest.raises(RuntimeError, match="VOICE_BRIDGE_PASSWORD"):
        bridge.ensure_server()
    assert not bridge.started


def test_public_voice_page_blocks_an_unpatched_dependency(monkeypatch):
    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")
    monkeypatch.setenv("VOICE_BRIDGE_HOST", "127.0.0.1")
    monkeypatch.setenv("PUBLIC_TUNNEL_URL", "https://voice.example")
    monkeypatch.setenv("VOICE_BRIDGE_PASSWORD", "fixture-password-for-test")
    from voice_bridge import voice_bridge

    def version(package):
        return {"gradio": "5.50.0", "pillow": "13.0.0", "starlette": "1.10.0"}[package]

    bridge = voice_bridge._Bridge()
    monkeypatch.setattr(voice_bridge, "package_version", version, raising=False)
    monkeypatch.setattr(bridge, "_models", lambda: pytest.fail("Models must not load before the dependency check"))
    with pytest.raises(RuntimeError, match="patched dependencies"):
        bridge.ensure_server()
    assert not bridge.started


def test_silent_tunnel_startup_stops_at_the_deadline(monkeypatch):
    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")
    from voice_bridge import control

    with subprocess.Popen([sys.executable, "-c", "import time; time.sleep(1.5)"],
                          stderr=subprocess.PIPE, text=True) as child:
        monkeypatch.setattr(control.subprocess, "Popen", lambda *args, **kwargs: child)
        started = time.monotonic()
        with pytest.raises(RuntimeError, match="did not report"):
            control.start_tunnel(7860, timeout=0.05)
        assert time.monotonic() - started < 1
        assert child.poll() is not None


def test_loopback_call_does_not_send_a_phone_notification(monkeypatch):
    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")
    monkeypatch.setenv("VOICE_BRIDGE_HOST", "127.0.0.1")
    monkeypatch.setenv("NTFY_TOPIC", "fixture-topic")
    monkeypatch.delenv("PUBLIC_TUNNEL_URL", raising=False)
    from voice_bridge import voice_bridge

    bridge = voice_bridge._Bridge()
    session = voice_bridge._Session("fixture", "Sample summary", "Sample question", "")

    def unexpected_notification(*args, **kwargs):
        pytest.fail("A loopback call page cannot be joined from a phone")

    monkeypatch.setattr(voice_bridge.httpx, "post", unexpected_notification)
    assert bridge._ring(session) is False
