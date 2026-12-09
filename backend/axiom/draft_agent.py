"""Generate and critique draft pairs before the existing approval queue."""
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, Field



class Message(BaseModel):
    subject: str = Field(min_length=3, max_length=180)
    body: str = Field(min_length=25, max_length=1800)


class Pair(BaseModel):
    initial: Message
    follow_up: Message
    source: int = Field(ge=0)
    channel: Literal["Email-first", "Voice-first", "Research contact route"]
    role: str = Field(min_length=3, max_length=90)
    rationale: str = Field(min_length=5, max_length=300)


class Critique(BaseModel):
    accepted: bool
    issues: list[str] = Field(max_length=5)


def prepare(candidate, facts, strategy, model):
    from .outreach import validate_message
    claims = [c for c in candidate["claims"] if c["status"] in ("verified", "supported")][:10]
    if not claims:
        return None
    context = {"fund": facts, "organisation": candidate["name"], "type": strategy["prospect_type"],
               "claims": [{"id": i, "kind": c["type"], "quote": c["excerpt"]} for i, c in enumerate(claims)],
               "default_role": strategy["role"]}
    for _ in range(2):
        pair = model.generate(
            "Draft a concise initial email and a distinct follow-up for fictional, private-placement practice. "
            "Personalise to the supplied public evidence. Cite the source index in the structured response. "
            "Ask a question about fit. Include no invented names, recipients, URLs, commitments, return claims or "
            "financial figures outside the approved facts. Recommend contact research if no contact route is verified.",
            context, Pair)
        try:
            if pair.source >= len(claims):
                raise ValueError("Choose an existing evidence index")
            for msg in (pair.initial, pair.follow_up):
                validate_message(msg.subject, msg.body, facts, candidate["name"])
            review = model.generate(
                "Independently inspect both emails, recommended role and rationale against the quoted evidence and "
                "immutable fund facts. Reject unsupported claims, implied current capacity, invented individuals, "
                "identity confusion, performance claims, misleading contacts and generic or repetitive messages.",
                {**context, "proposal": pair.model_dump()}, Critique)
            if review.accepted and not review.issues:
                result = pair.model_dump()
                result["source"] = claims[pair.source]
                if not any(c["type"] == "Contact route" for c in claims):
                    result["channel"] = "Research contact route"
                return result
            context["revision_feedback"] = review.issues or ["Revise the unsupported draft"]
        except (HTTPException, ValueError) as exc:
            context["revision_feedback"] = [str(exc)]
    return None
