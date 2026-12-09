import pytest
from backend.axiom import brief, research


def test_explicit_inr_threshold_and_exclusion_survive_model():
    baseline = research.interpret("Indian pensions above INR 500 million, excluding Example Pension", 25)
    class Fixture:
        key = True
        version = "fixture"
        def generate(self, *args):
            return brief.Requirements(scope="India", categories=[], sectors=[], geographies=["India"],
                                      asset_classes=[], mandate="Pensions", exclusions=[], evidence_requirements=[],
                                      clarification="")
    result = brief.refine("Pensions", baseline, [], None, None, Fixture())
    assert result["minimum_crore"] == 50 and result["exclusions"] == ["Example Pension"]
    assert research.interpret("Indian pensions above INR 500 lakh", 25)["minimum_crore"] == 25
    with pytest.raises(ValueError, match="INR"):
        research.interpret("European funds above USD 50 million", 25)
