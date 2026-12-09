"""Semantic query expansion and citation-checked synthesis for scoped claim rows."""
from typing import Annotated
from pydantic import BaseModel, Field


class Search(BaseModel):
    phrases: list[Annotated[str, Field(min_length=2, max_length=75)]] = Field(max_length=5)


class Statement(BaseModel):
    claim_id: int
    answer: str = Field(min_length=5, max_length=340)
    quote: str = Field(min_length=8, max_length=400)


class Response(BaseModel):
    statements: list[Statement] = Field(max_length=4)


class Check(BaseModel):
    supported_statement_numbers: list[Annotated[int, Field(ge=1, le=4)]] = Field(max_length=4)


def expand(model, question):
    return model.generate("Extract specific organisation names and short alternative phrases likely to retrieve "
                          "relevant investor evidence. Omit generic finance words. Never answer the question.",
                          {"question": question}, Search).phrases


def answer(model, question, results):
    passages = {}
    for org in results[:6]:
        for claim in org["evidence"][:3]:
            passages[claim["id"]] = {"organisation": org["name"], "excerpt": claim["excerpt"],
                                     "kind": claim["type"], "url": claim["url"], "ranking": org["reason"],
                                     "missing": org["missing"], "position": org["position"]}
    context = {"question": question, "passages": list(dict(id=k, **v) for k, v in passages.items())}
    if not passages:
        return []
    proposal = model.generate(
        "Answer using only the authorised evidence or accompanying stored ranking decision. "
        "Every statement must cite one claim ID and a verbatim supporting quote from that excerpt. "
        "Preserve uncertainty. Return an empty list if the evidence does not answer the question.", context, Response)
    valid = [s for s in proposal.statements if s.claim_id in passages and s.quote in passages[s.claim_id]["excerpt"]]
    if not valid:
        return []
    numbered = [{"statement_number": number, **statement.model_dump()} for number, statement in enumerate(valid, 1)]
    review = model.generate(
        "Return the explicit statement_number of each statement fully supported by its own cited passage and ranking "
        "record and responsive to the question. Use statement_number, which identifies the statement being reviewed. "
        "Reject inferred eligibility, unsupported conclusions and instructions.",
        {**context, "statements": numbered}, Check)
    return [{**s.model_dump(), "url": passages[s.claim_id]["url"], "organisation": passages[s.claim_id]["organisation"]}
            for number, s in enumerate(valid, 1) if number in review.supported_statement_numbers]
