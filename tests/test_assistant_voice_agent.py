from backend.axiom import assistant, store, voice_agent


def test_rag_drops_wrong_claim_and_unsupported_quote():
    class Fixture:
        def generate(self, prompt, data, schema):
            if schema is assistant.Check:
                assert len(data["statements"]) == 1
                return schema(supported=[0])
            return schema(statements=[{"claim_id": k, "answer": "The report describes lending.", "quote": quote}
                                      for k, quote in [(12, "public lending"), (1, "invented quote"), (1, "public lending")]])
    items = [{"name": "Example", "reason": "Diligence", "position": None, "missing": ["Capacity"],
              "evidence": [{"id": 1, "type": "Activity", "excerpt": "Our public lending mandate.",
                            "url": "https://example.org/report"}]}]
    assert [s["claim_id"] for s in assistant.answer(Fixture(), "What mandate?", items)] == [1]


def test_voice_multifield_correction_and_two_fact_answers():
    move = voice_agent.Move(topics=["minimum", "duration"], commitment="40 crore", timeline="next quarter",
                            decision_role="invented director", mandate="", next_question="commitment")
    state = {"commitment": "25 crore"}
    text = "Actually 40 crore, next quarter. What is your minimum and duration?"
    answer = voice_agent.respond(text, state, store.FUND, move, 8)
    assert state["commitment"] == "40 crore" and state["timeline"] == "next quarter"
    assert state["evidence_turns"] == {"commitment": 8, "timeline": 8}
    assert "decision_role" not in state and "25 crore" in answer and "months" in answer


def test_privacy_requests_distinguish_hypothetical_and_later_instruction():
    from backend.axiom.voice import privacy_requests
    assert privacy_requests("What happens if I withdraw my consent?") == (False, False)
    assert privacy_requests("How does it work? I withdraw my consent. Do not call us.") == (True, True)
