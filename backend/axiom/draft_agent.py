"""Generate and critique draft pairs before the existing approval queue."""
from difflib import SequenceMatcher
import re
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, Field

PERSONALISATION_TYPES = ("Historical LP commitment", "Published comparable investment", "Published diligence disclosure", "Sourcing mandate fit",
                         "Allocator mandate", "Distribution mandate", "Experience", "Published investment activity")
PLACEHOLDER = re.compile(r"\[[^\[\]]+\]|\{[^{}]+\}|<[^<>]+>|\b(?:recipient name|your name|insert name)\b", re.I)

class Message(BaseModel):
    subject: str = Field(min_length=3, max_length=180)
    body: str = Field(min_length=25, max_length=1800)


class Pair(BaseModel):
    initial: Message
    follow_up: Message
    source: int = Field(ge=0)
    evidence_detail: str = Field(min_length=12, max_length=110)
    channel: Literal["Email-first", "Voice-first", "Research contact route"]
    role: str = Field(min_length=3, max_length=90)
    rationale: str = Field(min_length=5, max_length=300)


class Critique(BaseModel):
    accepted: bool
    issues: list[str] = Field(max_length=5)


def prepare(candidate, facts, strategy, model, diagnostics=None):
    from . import evidence
    from .outreach import validate_message
    diagnostics = diagnostics if diagnostics is not None else []
    supported = [c for c in candidate["claims"] if c["status"] in ("verified", "supported")]
    claims = [c for kind in PERSONALISATION_TYPES for c in supported if c["type"] == kind][:4]
    if not claims:
        diagnostics.append("No eligible personalisation claim")
        return None
    match = (evidence.THIRD_PARTY_DEBT_FUND.search(claims[0]["excerpt"])
             if claims[0]["type"] == "Published comparable investment" else None)
    anchor = match[1].strip() if match else ""
    contact_available = any(c["type"] == "Contact route" for c in supported)
    channels = ["Email-first"]
    if contact_available and strategy.get("channel") == "Voice-first":
        channels.append("Voice-first")
    context = {"fund": {key: facts[key] for key in ("name", "manager", "objective")},
               "organisation": candidate["name"], "type": strategy["prospect_type"],
               "claims": [{"id": i, "kind": c["type"], "quote": c["excerpt"], "date": c.get("published_at")}
                          for i, c in enumerate(claims)],
               "role": strategy["role"], "angle": strategy.get("angle", "the investor's decision criteria"),
               "channels": channels if contact_available else ["Research contact route"]}
    if anchor:
        context["published_deal_reference"] = {"source": 0, "manager": anchor}
    for _ in range(3):
        pair = model.generate(
            "Write two short emails for a fictional fund practice exercise. In the initial email, mention one "
            "specific strategy, transaction or borrower detail from a supplied claim. Copy the relevant words "
            "verbatim to evidence_detail and include them naturally in the initial email. Ask a question using "
            "the supplied angle. A published deal is context only. Do not infer a current mandate, interest or capacity. "
            "For a potential competing manager, ask whether a separate allocation mandate exists and how conflicts "
            "are reviewed. Its own lending activity does not establish allocations to external funds. "
            "Omit amounts, dates, performance, addresses and links. Address the team without a personal name. "
            "If published_deal_reference is supplied, use its exact manager name as a published example in the "
            "initial email and cite its source ID. Describe the fund as fictional in the initial email, using its supplied name. "
            "Use no placeholders or signatures. In the follow-up, offer a different next step, such as sending "
            "a short overview, with no repeated evidence sentence. Use the supplied role and an allowed channel. "
            "Return the claim ID as source. Apply any revision feedback without copying the previous draft.",
            context, Pair)
        context["previous_draft"] = pair.model_dump(exclude={"rationale"})
        try:
            if pair.source >= len(claims):
                raise ValueError("Choose a supplied claim ID for the initial email's evidence")
            detail = " ".join(pair.evidence_detail.casefold().split())
            opening = " ".join(pair.initial.body.casefold().split())
            source_excerpt = " ".join(claims[pair.source]["excerpt"].casefold().split())
            if len(detail) < 12 or detail not in source_excerpt or detail not in opening:
                raise ValueError("Use the same specific detail from the cited quote in evidence_detail and in the email")
            if not re.search(r"\bfictional\b", opening):
                raise ValueError("Describe the fund as fictional in the initial email")
            if anchor and (pair.source != 0 or anchor.casefold() not in pair.initial.body.casefold()):
                raise ValueError("Use the published deal manager name in the initial email and cite claim zero")
            for msg in (pair.initial, pair.follow_up):
                if PLACEHOLDER.search(msg.subject + " " + msg.body):
                    raise ValueError("Remove contact placeholders and use an organisation-team greeting")
                validate_message(msg.subject, msg.body, facts, candidate["name"])
            if SequenceMatcher(None, pair.initial.body.casefold(), pair.follow_up.body.casefold()).ratio() > 0.82:
                raise ValueError("The follow-up needs a distinct purpose and wording")
            # The backend owns which channels the evidence permits.
            channel = pair.channel if pair.channel in context["channels"] else context["channels"][0]
            review = model.generate(
                "Review these two practice emails against the supplied fund facts and selected claim. "
                "A question about the recipient's current policy is allowed. A historical deal can be described as "
                "a dated or published example, without inferring a current mandate. A valid initial email cites "
                "a specific evidence detail and a valid follow-up proposes a distinct next step. Repeating the "
                "fund or recipient name is allowed. A named manager, strategy or specific borrower focus from the "
                "selected claim is sufficient personalisation. Reject any suggestion that the fictional fund is operating. "
                "Reject material unsupported assertions, invented contacts, "
                "financial promises, or a missing evidence reference. For each issue quote the exact offending "
                "text and explain the problem, or name the missing requirement. Return accepted=true and no "
                "issues when both messages meet these checks.",
                {"organisation": candidate["name"], "fund": context["fund"],
                 "selected_claim": context["claims"][pair.source], "proposal": {
                     "initial": pair.initial.model_dump(), "follow_up": pair.follow_up.model_dump()}}, Critique)
            if review.accepted and not review.issues:
                result = pair.model_dump()
                result["source"] = claims[pair.source]
                result["channel"] = channel
                result["role"] = strategy["role"]
                return result
            diagnostics.append("Semantic reviewer requested revision")
            context["revision_feedback"] = [issue[:220] for issue in review.issues] or ["Revise the unsupported draft"]
        except (HTTPException, ValueError) as exc:
            diagnostics.append("Message or evidence validation requested revision")
            context["revision_feedback"] = [str(exc)]
    return None
