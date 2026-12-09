"""Two-pass evidence assessment over previously fetched public passages."""
import re
from typing import Literal

from pydantic import BaseModel, Field

from . import evidence

MANDATE_RESTRICTION = re.compile(
    r"\b(?:exclud\w*|prohibit\w*|restrict\w*|ineligible|barred|forbidden|(?:invest|lend|financ)\w* only|"
    r"only (?:in|financ\w*|invest\w*|lend\w*|eligible)|(?:does not|do not|cannot|will not|may not) "
    r"(?:invest|lend|finance|allocate|distribute))\b", re.I,
)
PAST_ALLOCATION = re.compile(r"\b(?:invested in|committed to|made (?:a|an) (?:commitment|investment)|"
                             r"subscribed to|became a limited partner)\b", re.I)


class Observation(BaseModel):
    passage: int = Field(ge=0)
    category: Literal["Historical LP commitment", "Allocator mandate", "Distribution mandate", "Mandate conflict", "Sourcing mandate fit", "Published LP ticket policy"]
    quote: str = Field(min_length=18, max_length=400)


class Extraction(BaseModel):
    observations: list[Observation] = Field(max_length=4)


class Verdict(BaseModel):
    item: int = Field(ge=0)
    decision: Literal["supported", "conflicting", "outdated", "unsupported"]


class Review(BaseModel):
    verdicts: list[Verdict] = Field(max_length=4)


def enrich(record, model, requirements=None):
    passages = record.get("passages", [])[:6]
    if not passages:
        return []
    requirements = requirements or {}
    context = {"criteria": {k: requirements[k] for k in ("scope", "geographies", "asset_classes", "sectors", "mandate")
                            if k in requirements}, "organisation": record["name"], "passages": [
        {"id": i, "text": p["text"], "date": p["date"]} for i, p in enumerate(passages)]}
    extracted = model.generate(
        "Extract up to four facts about this exact entity, citing the passage ID and quoting verbatim. "
        "Historical LP commitment is an executed or expressly committed allocation to an outside manager's fund. "
        "Announcements of plans to invest, the entity's own product, total fund size and lending to companies "
        "do not establish a historical LP commitment. "
        "Published LP ticket policy requires an explicit current per-external-fund commitment range of the named "
        "institution. Reject historical deals, AUM, loans, other entities' commitments, and manager fundraising. "
        "Sourcing mandate fit requires an attributed investment or distribution policy applicable to the requested "
        "asset class, investment geography and explicit sector filters. Scope India or Global describes investor "
        "domicile. A homepage mention, past deal or office address does not establish a current mandate. "
        "Mandate conflict requires a quoted restriction that actually contradicts the requested scope. "
        "An announcement of a positive investment does not establish a mandate conflict. "
        "Return no observations when evidence is absent.", context, Extraction)
    items = [o for o in extracted.observations if o.passage < len(passages)
             and o.quote in passages[o.passage]["text"] and not evidence.BAD_EXCERPT.search(o.quote)
             and (o.category != "Historical LP commitment" or PAST_ALLOCATION.search(o.quote))
             and (o.category != "Mandate conflict" or MANDATE_RESTRICTION.search(o.quote))]
    if not items:
        return []
    review = model.generate(
        "Independently verify each quote and category using its source context. Return the explicit item number. "
        "Use unsupported if it does not prove the category. Use conflicting only for explicit evidence of a "
        "contradiction. Check actor, geography, negation, chronology and external fund versus own fund. "
        "A historical allocation establishes experience only. A positive allocation cannot prove a restriction.",
        {**context, "passages": [context["passages"][i] for i in sorted({o.passage for o in items})],
         "items": [{"item": number, **observation.model_dump()} for number, observation in enumerate(items)]}, Review)
    result = []
    for idx, item in enumerate(items):
        decisions = [v.decision for v in review.verdicts if v.item == idx]
        if len(decisions) != 1 or decisions[0] == "unsupported":
            continue
        passage = passages[item.passage]
        result.append({"type": item.category, "value": evidence.source_excerpt(item.quote),
                       "excerpt": evidence.source_excerpt(item.quote), "url": passage["url"], "title": passage["title"],
                       "published_at": passage["date"], "document_sha256": passage["digest"], "status": decisions[0],
                       "confidence": "Medium", "reliability": "Official organisation · model-reviewed passage"})
    return result
