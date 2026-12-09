from backend.axiom import draft_agent, store


def test_semantic_rejection_triggers_revision_and_contact_gap():
    class Fixture:
        rounds = 0
        def generate(self, prompt, context, schema):
            if schema is draft_agent.Critique:
                self.rounds += 1
                return schema(accepted=self.rounds == 2, issues=["Revise the angle"] if self.rounds == 1 else [])
            return schema(initial={"subject": "Mandate question", "body": "How do you assess a private credit mandate?"},
                          follow_up={"subject": "Following up", "body": "Would a written summary be relevant to your team?"},
                          channel="Email-first", role="Investment team", rationale="Confirm the mandate first", source=0)
    model = Fixture()
    result = draft_agent.prepare({"name": "Example", "claims": [{"status": "supported", "type": "Experience",
                                 "excerpt": "We assess private credit investments."}]}, store.FUND,
                                {"prospect_type": "Direct prospect", "role": "Investment team"}, model)
    assert result["channel"] == "Research contact route"
    assert model.rounds == 2 and result["source"]["type"] == "Experience"
