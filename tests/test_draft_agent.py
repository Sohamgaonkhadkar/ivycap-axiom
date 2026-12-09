from backend.axiom import draft_agent, store


def test_semantic_rejection_triggers_revision_and_contact_gap():
    class Fixture:
        rounds = 0
        def generate(self, prompt, context, schema):
            if schema is draft_agent.Critique:
                self.rounds += 1
                return schema(accepted=self.rounds == 2, issues=["Revise the angle"] if self.rounds == 1 else [])
            return schema(initial={"subject": "Mandate question", "body": "Our fictional fund considers your private credit investments. How does your team set its criteria?"},
                          follow_up={"subject": "Following up", "body": "Would a written summary be relevant to your team?"},
                          channel="Email-first", role="Investment team", rationale="Confirm the mandate first", source=0,
                          evidence_detail="private credit investments")
    model = Fixture()
    result = draft_agent.prepare({"name": "Example", "claims": [{"status": "supported", "type": "Experience",
                                 "excerpt": "We assess private credit investments."}]}, store.FUND,
                                {"prospect_type": "Direct prospect", "role": "Investment team"}, model)
    assert result["channel"] == "Research contact route"
    assert model.rounds == 2 and result["source"]["type"] == "Experience"


def test_writer_requires_a_specific_deal_reference_and_revises_placeholders():
    class Fixture:
        writes = 0

        def generate(self, prompt, context, schema):
            if schema is draft_agent.Critique:
                assert context["selected_claim"]["kind"] == "Published comparable investment"
                return schema(accepted=True, issues=[])
            self.writes += 1
            assert context["published_deal_reference"] == {"source": 0, "manager": "Example Manager"}
            if self.writes == 2:
                assert "placeholders" in context["revision_feedback"][0]
            greeting = "[Recipient Name] " if self.writes == 1 else ""
            return schema(initial={"subject": "Venture debt filters",
                                   "body": greeting + "I saw the announced investment in a fund managed by Example Manager. "
                                   "How would your team screen a fictional early-stage credit fund?"},
                          follow_up={"subject": "Short strategy note",
                                     "body": "May I share a short summary of the fictional fund's borrower profile?"},
                          channel="Email-first", role="Investment team", rationale="Explore investment fit", source=0,
                          evidence_detail="managed by Example Manager")

    observed = []
    quote = "Example Institution will invest in an Indian venture debt fund managed by Example Manager."
    result = draft_agent.prepare({"name": "Example Institution", "claims": [
        {"status": "supported", "type": "Published comparable investment", "excerpt": quote}]}, store.FUND,
        {"prospect_type": "Direct prospect", "role": "Investment team"}, Fixture(), observed)
    assert result["source"]["excerpt"] == quote and "Example Manager" in result["initial"]["body"]
    assert observed == ["Message or evidence validation requested revision"]
