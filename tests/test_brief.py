import pytest
from backend.axiom import brief, research


def test_explicit_inr_threshold_and_exclusion_survive_model():
    baseline = research.interpret("Indian pensions above INR 500 million, excluding Example Pension", 25)
    class Fixture:
        available = True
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


@pytest.mark.parametrize(("text", "override", "expected"), [
    (research.DEFAULT_BRIEF, None, "Both"),
    (research.DEFAULT_BRIEF, "India", "India"),
    ("Find global institutions investing in Indian private credit.", None, "Global"),
])
def test_explicit_dual_scope_survives_model_interpretation(text, override, expected):
    class Fixture:
        available = True
        version = "fixture"

        def generate(self, *args):
            return brief.Requirements(scope="Global", categories=[], sectors=[], geographies=["India"],
                                      asset_classes=[], mandate="Invest in Indian private credit", exclusions=[],
                                      evidence_requirements=[], clarification="")

    baseline = research.interpret(text, 25, scope_override=override)
    result = brief.refine(text, baseline, [], override, None, Fixture())
    assert result["scope"] == expected
    assert result["geographies"] == ["India"]
