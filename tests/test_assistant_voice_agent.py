from backend.axiom import assistant, store, voice_agent


def test_rag_drops_wrong_claim_and_unsupported_quote():
    class Fixture:
        def generate(self, prompt, data, schema):
            if schema is assistant.Check:
                assert [(s["statement_number"], s["claim_id"]) for s in data["statements"]] == [(1, 2), (2, 306)]
                return schema(supported_statement_numbers=[2])
            return schema(statements=[{"claim_id": k, "answer": "The report describes lending.", "quote": quote}
                                      for k, quote in [(12, "public lending"), (306, "invented quote"),
                                                       (2, "public lending"), (306, "private lending")]])
    items = [{"name": "Example", "reason": "Diligence", "position": None, "missing": ["Capacity"],
              "evidence": [{"id": 2, "type": "Activity", "excerpt": "Our public lending mandate.",
                            "url": "https://example.org/report"},
                           {"id": 306, "type": "Activity", "excerpt": "Our private lending mandate.",
                            "url": "https://example.org/private"}]}]
    answers = assistant.answer(Fixture(), "What mandate?", items)
    assert [(s["claim_id"], s["url"]) for s in answers] == [(306, "https://example.org/private")]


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
