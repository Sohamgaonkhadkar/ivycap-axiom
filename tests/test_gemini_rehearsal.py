"""Exercise the Preview-only provider boundary using a mocked Gemini response."""
from fastapi.testclient import TestClient
import httpx
import pytest

from backend.axiom import gemini, preview
from backend.axiom.main import app


@pytest.fixture
def rehearsal_client(monkeypatch, tmp_path):
    monkeypatch.setenv("VERCEL_ENV", "preview")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("AXIOM_DATABASE", str(tmp_path / "preview.sqlite"))
    monkeypatch.setenv("AXIOM_DEMO_MODE", "true")
    monkeypatch.delenv("AXIOM_STORAGE", raising=False)
    monkeypatch.delenv("BLOB_READ_WRITE_TOKEN", raising=False)
    monkeypatch.setattr(preview, "_ready", False)
    with TestClient(app) as client:
        assert client.post("/api/auth/login", json={"username": "admin", "password": "axiom-demo"}).is_success
        yield client


def start(client):
    org = client.get("/api/investors").json()["items"][0]
    action = client.post("/api/voice/requests", json={"run_id": org["run_id"], "org_id": org["id"]}).json()["id"]
    assert client.post("/api/voice/sessions", json={"action_id": action}).status_code == 409
    assert client.post(f"/api/approvals/{action}/approve", json={}).is_success
    response = client.post("/api/voice/sessions", json={"action_id": action})
    assert response.is_success
    return f"/api/voice/sessions/{response.json()['id']}"


def test_only_fictional_example_reaches_gemini(rehearsal_client, monkeypatch):
    client = rehearsal_client
    path = start(client)
    provider_requests = []

    def reply(url, **kwargs):
        provider_requests.append((url, kwargs["json"]))
        return httpx.Response(200, request=httpx.Request("POST", url), json={"candidates": [{
            "finishReason": "STOP", "content": {"parts": [{"text": '{"topic":"sectors"}'}]},
        }]})

    monkeypatch.setattr(gemini.httpx, "post", reply)
    assert client.post(path + "/rehearsal", json={"example": "duration", "expected_entries": 1}).status_code == 409
    assert client.post(path + "/turn", json={"text": "Yes, I consent", "expected_entries": 1}).is_success
    typed = "My name is Private Example Name."
    assert client.post(path + "/turn", json={"text": typed, "expected_entries": 3}).is_success
    assert client.post(path + "/rehearsal", json={"example": "duration", "expected_entries": 3}).status_code == 409
    assert client.post(path + "/rehearsal", json={"example": "duration", "expected_entries": 5, "text": typed}).status_code == 422
    assert not provider_requests
    result = client.post(path + "/rehearsal", json={"example": "duration", "expected_entries": 5})
    assert result.status_code == 200, result.text
    turn = result.json()
    assert turn["engine"] == "gemini"
    assert "SaaS, fintech" in turn["session"]["transcript"][-1]["text"]
    url, sent = provider_requests.pop()
    assert url.endswith(":generateContent")
    text = sent["contents"][0]["parts"][0]["text"]
    assert text.endswith(gemini.REHEARSALS["duration"][1])
    assert typed not in text and "Fictional Rehearsal Investor" not in text


def test_provider_failure_falls_back_and_production_cannot_call(rehearsal_client, monkeypatch):
    client = rehearsal_client
    path = start(client)
    assert client.post(path + "/turn", json={"text": "Yes", "expected_entries": 1}).is_success

    def rate_limit(url, **kwargs):
        return httpx.Response(429, request=httpx.Request("POST", url))

    monkeypatch.setattr(gemini.httpx, "post", rate_limit)
    response = client.post(path + "/rehearsal", json={"example": "duration", "expected_entries": 3})
    assert response.status_code == 200, response.text
    turn = response.json()
    assert turn["engine"] == "local"
    assert "24–36 months" in turn["session"]["transcript"][-1]["text"]
    monkeypatch.setenv("VERCEL_ENV", "production")
    assert "rehearsal" not in client.get("/api/voice/capabilities").json()
    assert client.post(path + "/rehearsal", json={"example": "duration", "expected_entries": 5}).status_code == 404


def test_withdrawal_during_model_request_discards_synthetic_turn(rehearsal_client, monkeypatch):
    client = rehearsal_client
    path = start(client)
    assert client.post(path + "/turn", json={"text": "Yes", "expected_entries": 1}).is_success

    def classify(example):
        result = client.post(path + "/turn", json={"text": "I withdraw my consent", "expected_entries": 3})
        assert result.json()["status"] == "cancelled"
        return example

    monkeypatch.setattr(gemini, "classify", classify)
    assert client.post(path + "/rehearsal", json={"example": "duration", "expected_entries": 3}).status_code == 409
    assert all(line["speaker"] != "Participant" for line in client.get(path).json()["transcript"])
