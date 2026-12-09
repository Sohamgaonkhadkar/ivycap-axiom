from backend.axiom.discovery_graph import Plan, discover
from backend.axiom.model import Model, ModelUnavailable
import pytest


class Planner:
    version = "fixture"
    calls = tokens = 0

    def generate(self, prompt, data, schema):
        self.calls += 1
        return Plan(query="find official public institutions " + str(self.calls),
                    category="Bank", missing_evidence="Identity", clarification="")


def test_feedback_uses_new_domains_and_terminates(monkeypatch):
    monkeypatch.setenv("AXIOM_SEARCH_ROUNDS", "2")
    model = Planner()
    def search(parsed):
        return {f"example{model.calls}.org": True}, 1, 1
    state = discover("Find banks", {"target": 30}, ["Bank"], search, lambda *a: None, lambda: False, model)
    assert state["successes"] == state["attempts"] == len(state["history"]) == len(state["domains"]) == 2


def test_cancel_before_model_or_search():
    model = Planner()
    state = discover("Find banks", {"target": 1}, ["Bank"], None, lambda *a: None, lambda: True, model)
    assert not state["history"] and model.calls == 0


def test_missing_credentials_are_explicit(monkeypatch):
    for key in ("OPENAI_API_KEY", "GEMINI_API_KEY", "AXIOM_LOCAL_MODEL_URL"):
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(ModelUnavailable, match="API_KEY"):
        Model().generate("plan", {}, Plan)


def test_token_ceiling_prevents_paid_request(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "fixture")
    monkeypatch.setenv("AXIOM_STAGE_TOKEN_LIMIT", "0")
    model = Model()
    with pytest.raises(ModelUnavailable, match="ceiling"):
        model.generate("plan", {}, Plan)
    assert model.calls == 0


def test_invalid_provider_json_retries_once_with_fallback(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "fixture")
    monkeypatch.setenv("AXIOM_FALLBACK_MODEL", "second-model")
    model = Model()
    output = Plan(query="institutional investors", category="Bank", missing_evidence="", clarification="")
    def generate(name, system, payload, timeout):
        return (output.model_dump_json() if name == "second-model" else "{}"), name, 11
    monkeypatch.setattr(model, "request", generate)
    assert model.generate("plan", {}, Plan) == output
    assert model.calls == 2 and model.tokens == 22


def test_gemini_requests_nested_draft_schema(monkeypatch):
    import httpx

    from backend.axiom.draft_agent import Pair
    from backend.axiom import model as model_module

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("AXIOM_LOCAL_MODEL_URL", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "fixture")
    message = {"subject": "Venture debt priorities", "body": "Could your team share its investment criteria?"}
    expected = Pair(initial=message, follow_up=message, source=0, evidence_detail="Venture debt priorities", channel="Email-first",
                    role="Investment team", rationale="Public organisational route")

    def post(url, *, headers, timeout, json):
        assert headers["x-goog-api-key"] == "fixture"
        schema = json["generationConfig"]["responseJsonSchema"]
        assert schema["properties"]["initial"]["required"] == ["subject", "body"]
        assert schema["properties"]["channel"]["enum"] == ["Email-first", "Voice-first", "Research contact route"]
        return httpx.Response(200, request=httpx.Request("POST", url), json={"candidates": [{
            "finishReason": "STOP", "content": {"parts": [{"text": expected.model_dump_json()}]},
        }]})

    monkeypatch.setattr(model_module.httpx, "post", post)
    assert Model().generate("Write the email pair", {}, Pair) == expected


def test_local_model_has_a_longer_bounded_timeout_and_sends_no_credential(monkeypatch):
    import httpx

    from backend.axiom import model as model_module

    monkeypatch.setenv("AXIOM_LOCAL_MODEL_URL", "http://127.0.0.1:8089/v1/")
    monkeypatch.setenv("AXIOM_LOCAL_MODEL_TIMEOUT", "120")
    monkeypatch.setenv("OPENAI_API_KEY", "cloud-only")
    monkeypatch.setenv("AXIOM_MODEL", "qwen")
    monkeypatch.setattr(model_module, "monotonic", lambda: 100)
    output = Plan(query="institutional investors", category="Bank", missing_evidence="", clarification="")
    client = httpx.Client

    def handle(request):
        assert request.url == "http://127.0.0.1:8089/v1/chat/completions"
        assert "authorization" not in request.headers
        assert request.extensions["timeout"]["read"] == 90
        return httpx.Response(200, json={"choices": [{"message": {"content": output.model_dump_json()}}]})

    def make_client(**options):
        assert options["trust_env"] is False
        return client(transport=httpx.MockTransport(handle), **options)

    monkeypatch.setattr(model_module.httpx, "Client", make_client)
    local = Model(seconds=16)
    assert local.available and local.deadline == 196
    assert local.generate("plan", {}, Plan) == output


def test_off_machine_local_model_endpoint_is_rejected(monkeypatch):
    monkeypatch.setenv("AXIOM_LOCAL_MODEL_URL", "http://example.com:8089/v1")
    with pytest.raises(ModelUnavailable, match="loopback"):
        Model().generate("plan", {}, Plan)
