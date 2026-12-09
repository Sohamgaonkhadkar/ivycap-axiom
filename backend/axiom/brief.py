"""Interpret sourcing constraints without granting the model authority over fund facts."""
from typing import Annotated, Literal
from pydantic import BaseModel, Field
from .model import Model, ModelUnavailable

Term = Annotated[str, Field(min_length=1, max_length=150)]


class Requirements(BaseModel):
    scope: Literal["India", "Global", "Both"]
    categories: list[Term] = Field(max_length=12)
    sectors: list[Term] = Field(max_length=12)
    geographies: list[Term] = Field(max_length=12)
    asset_classes: list[Term] = Field(max_length=12)
    mandate: str = Field(max_length=350)
    exclusions: list[Term] = Field(max_length=35)
    evidence_requirements: list[Term] = Field(max_length=8)
    clarification: str = Field(max_length=240)


def refine(text, baseline, allowed, scope_override, categories_override, model=None):
    model = model or Model(max_calls=2, seconds=16)
    if not model.key:
        return {**baseline, "interpretation_mode": "Rule-based · no model configured"}
    try:
        requirements = model.generate(
            "Interpret this investor sourcing brief. Select investor types only from allowed categories. "
            "Separate investor domicile from investment destination. Extract explicit exclusions verbatim. "
            "Use an empty clarification unless an essential instruction is ambiguous or mutually contradictory. "
            "Do not invent facts, investor names, constraints, currencies or categories.",
            {"brief": text, "allowed_categories": list(allowed)}, Requirements)
    except ModelUnavailable as exc:
        return {**baseline, "interpretation_mode": f"Rule-based · {exc}"}
    if requirements.clarification:
        raise ValueError(requirements.clarification)
    if set(requirements.categories) - set(allowed):
        raise ValueError("Please specify the investor category for this search.")
    result = requirements.model_dump(exclude={"clarification"})
    result["scope"] = scope_override or result["scope"]
    result["categories"] = categories_override if categories_override is not None else result["categories"]
    result["exclusions"] = list(dict.fromkeys([*baseline["exclusions"], *result["exclusions"]]))
    return {**baseline, **result, "interpretation_mode": f"Live model · {model.version}"}
