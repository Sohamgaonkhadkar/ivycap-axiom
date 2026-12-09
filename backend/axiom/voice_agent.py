"""Choose grounded conversational moves for a consenting practice participant."""
from typing import Literal
from pydantic import BaseModel, Field

from .model import Model, ModelUnavailable


class Move(BaseModel):
    topics: list[Literal["minimum", "fund size", "strategy", "sectors", "loan size", "duration",
                         "eligibility", "returns", "unknown"]] = Field(max_length=5)
    commitment: str = Field(max_length=70)
    timeline: str = Field(max_length=80)
    mandate: str = Field(max_length=130)
    decision_role: str = Field(max_length=100)
    next_question: Literal["mandate", "commitment", "timeline", "decision_role", "next_step"]


QUESTIONS = {"mandate": "Where would venture debt fit within your investment mandate?",
             "commitment": "What size of commitment would your team typically review?",
             "timeline": "When would your team be ready for an initial review?",
             "decision_role": "Which role on your team reviews this kind of opportunity?",
             "next_step": "Would a written summary or a conversation with a fund partner be more useful?"}


def interpret(text, state):
    model = Model(max_calls=1, seconds=8)
    try:
        move = model.generate(
            "Interpret this single practice turn. Extract only verbatim phrases describing the participant's own "
            "latest position. Use empty strings for absent fields. Questions about the fund do not report the "
            "participant's capacity. Identify every fund question and select a relevant unanswered next question. "
            "Do not infer consent, opt-outs, meetings, commitments or interest.",
            {"participant": text, "known_fields": {k: bool(state.get(k)) for k in QUESTIONS}}, Move)
        return move, f"Model-assisted · {model.version}"
    except ModelUnavailable as exc:
        return None, f"Local dialogue · {exc}"


def respond(text, state, facts, move, turn_number):
    from .voice import fund_answer
    for field in ("commitment", "timeline", "mandate", "decision_role"):
        phrase = getattr(move, field)
        if phrase and phrase in text:
            state[field] = phrase
            state.setdefault("evidence_turns", {})[field] = turn_number
    replies = [fund_answer(topic if topic != "unknown" else "What else?", facts)
               for topic in dict.fromkeys(move.topics)]
    next_field = move.next_question
    if state.get(next_field):
        next_field = next((field for field in QUESTIONS if not state.get(field)), "next_step")
    return " ".join([*(reply for reply in replies if reply), QUESTIONS[next_field]])
