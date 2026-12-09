"""Exercise the configured model through the product services using only public and fictional data."""
import json
import os
from tempfile import TemporaryDirectory
from pathlib import Path

from .verify_research import CASES
from backend.axiom import claim_review, discovery_graph, draft_agent, evidence, public_search, research, store, voice_agent
from backend.axiom.assistant import answer
from backend.axiom.brief import refine
from backend.axiom.model import Model, ModelUnavailable
from backend.axiom.sources import D, SOURCES


def check():
    model = Model(max_calls=22, seconds=175)
    if not model.key:
        raise SystemExit("A server-side Gemini or OpenAI credential is required.")
    metrics = {"provider": "Gemini" if model.gemini else "OpenAI", "briefs": []}
    for _, brief, exclusions, target in CASES:
        parsed = refine(brief, research.interpret(brief, 25, exclusions, target), research.CATEGORY_TERMS, None, None, model)
        metrics["briefs"].append({"mode": parsed["interpretation_mode"], "minimum": parsed["minimum_crore"],
                                  "scope": parsed["scope"], "categories": parsed["categories"]})
    brief = "Find Nordic development finance institutions which publish their institutional lending mandate."
    parsed = research.interpret(brief, 25, target=3, scope_override="Global", categories_override=[D])
    parsed["search_provider"] = "Wikimedia"
    graph = discovery_graph.discover(brief, parsed, [D], public_search.wikimedia, lambda *a: None,
                                     lambda: False, model, max_rounds=2)
    metrics.update(queries=graph["history"], search_requests=graph["attempts"],
                   successful_search_requests=graph["successes"], lead_count=len(graph["domains"]), stopping=graph["stopping"])
    known = {c.domain for c in SOURCES}
    with evidence.client() as client:
        for domain, lead in sorted(graph["domains"].items(), key=lambda x: x[0] in known)[:5]:
            record, _ = evidence.verify_official(client, lead)
            if not record or record["category"] == "Unclassified":
                continue
            metrics.update(verified_organisation=record["name"], previously_unseen=domain not in known,
                           source_urls=sorted({c["url"] for c in record["claims"]}))
            semantic = claim_review.enrich(record, model, parsed)
            metrics["semantic_observations"] = len(semantic)
            record["claims"].extend(semantic)
            strategy = research.score(record,parsed)["strategy"]
            pair = draft_agent.prepare(record,store.FUND,strategy,model)
            metrics["reviewed_draft_pair"] = bool(pair)
            claims = [{**c,"id":i+1} for i,c in enumerate(record["claims"])]
            org = {"name":record["name"],"reason":"Diligence","missing":["Current capacity"],"position":None,"evidence":claims}
            metrics["cited_answers"] = len(answer(model, "Which institution is identified in this source?", [org]))
            break
    fixture = "Actually our typical investment is 40 crore and we review next quarter. What is the minimum?"
    move, mode = voice_agent.interpret(fixture, {})
    metrics["synthetic_voice"] = {"mode":mode, "commitment":move.commitment if move else None,
                                  "timeline":move.timeline if move else None}
    metrics.update(model_version=model.version, shared_model_requests=model.calls, shared_model_tokens=model.tokens)
    return metrics


if __name__ == "__main__":
    try:
        with TemporaryDirectory() as tmp:
            os.environ.update(AXIOM_STORAGE="sqlite", AXIOM_DATABASE=str(Path(tmp)/"test.sqlite"))
            result=check()
    except (ValueError, ModelUnavailable) as exc:
        result={"verification_error":str(exc)}
    print("AXIOM_PROVIDER_RESULT " + json.dumps(result,ensure_ascii=True), flush=True)
