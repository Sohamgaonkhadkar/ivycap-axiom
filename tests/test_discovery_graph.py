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
    for key in ("OPENAI_API_KEY", "GEMINI_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(ModelUnavailable, match="API_KEY"):
        Model().generate("plan", {}, Plan)
