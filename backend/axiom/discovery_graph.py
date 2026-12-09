"""Plan public searches, observe their yield and replan within a run budget."""
import os
from time import monotonic
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from .model import Model, ModelUnavailable


class Plan(BaseModel):
    query: str = Field(min_length=8, max_length=240)
    category: str = Field(max_length=80)
    missing_evidence: str = Field(max_length=240)
    clarification: str = Field(max_length=240)


class State(TypedDict):
    history: list[str]
    domains: dict
    attempts: int
    successes: int
    recovered: int
    plan: Plan | None
    stopping: str


def query_budget():
    try:
        return min(8, max(1, int(os.getenv("AXIOM_SEARCH_ROUNDS", "3"))))
    except ValueError:
        return 3


def discover(brief, parsed, categories, search, emit, cancelled, model=None, max_rounds=None, prior_queries=()):
    model = model or Model()
    max_queries = max_rounds or query_budget()
    deadline = monotonic() + 75
    constraints = {key: value for key, value in parsed.items() if key not in {"queries", "interpretation_mode"}}
    is_wikimedia = constraints.get("search_provider") != "Tavily"
    search_style = ("Use a search-engine query targeted at official websites and published deals. "
                    if constraints.get("search_provider") == "Tavily" else
                    "Use a short Wikipedia article title or a two- to six-word topic naming institutions. "
                    "Omit rupee amounts, cheque thresholds and long criteria from the query. ")

    def plan(state):
        if cancelled() or monotonic() >= deadline:
            return {"stopping": "Cancelled or research planning deadline reached"}
        try:
            proposal = model.generate(
                "Propose one search to find previously unseen organisations for this sourcing brief. "
                + search_style + "Copy exactly one value from allowed_categories into category. Pick a new topic "
                "or institution after a low-yield search. Describe the evidence sought briefly. "
                "Use an empty clarification unless the brief has an essential unresolved constraint.",
                {"brief": brief, "constraints": constraints, "allowed_categories": list(categories),
                 "queries_tried": [*prior_queries, *state["history"]], "found_domains": sorted(state["domains"])[:40]}, Plan)
        except ModelUnavailable as exc:
            return {"stopping": str(exc)}
        if proposal.clarification and not parsed.get("comparable_diligence"):
            return {"stopping": "Clarification required: " + proposal.clarification}
        previous = {" ".join(q.casefold().split()) for q in (*prior_queries, *state["history"])}
        if (proposal.clarification or proposal.category not in categories or " ".join(proposal.query.casefold().split()) in previous
                or (is_wikimedia and len(proposal.query.split()) > 8)):
            topics = [
                ("Development finance", "Development finance institutions India"),
                ("Fund of funds", "India startup fund of funds"),
                ("Private credit manager", "Venture debt in India"),
                ("Pension investor", "Pension funds in India"),
                ("Insurer", "Insurance companies in India"),
                ("Wealth channel", "Wealth management India"),
            ]
            fallback = next(((kind, query) for kind, query in topics
                             if kind in categories and query.casefold() not in previous), None)
            if not fallback:
                return {"stopping": "Planner returned no usable query within the brief categories"}
            kind, query = fallback
            emit("Recover search plan", "The model query was unsuitable. Trying a bounded category search.")
            return {"plan": Plan(query=query, category=kind, clarification="",
                                 missing_evidence="Official institution, allocation or investment mandate"),
                    "recovered": state["recovered"] + 1}
        return {"plan": proposal}

    def execute(state):
        if cancelled() or monotonic() >= deadline:
            return {"stopping": "Cancelled or search deadline reached"}
        p = state["plan"]
        emit("Search public sources", f"{p.query} · Evidence sought: {p.missing_evidence}")
        hits, attempts, successes = search({**parsed, "queries": [p.query], "categories": [p.category]})
        combined = dict(state["domains"])
        for domain, lead in hits.items():
            if lead or domain not in combined:
                combined[domain] = lead
        emit("Review discovery", f"{len(hits)} result domains; {sum(bool(v) for v in combined.values())} candidate leads across searches.")
        return {"history": [*state["history"], p.query], "domains": combined,
                "attempts": state["attempts"] + attempts, "successes": state["successes"] + successes}

    def next_round(state):
        if (state["stopping"] or cancelled() or monotonic() >= deadline or len(state["history"]) >= max_queries
                or sum(bool(v) for v in state["domains"].values()) >= parsed["target"]):
            return END
        return "plan"

    graph = StateGraph(State)
    graph.add_node("plan", plan)
    graph.add_node("search", execute)
    graph.add_edge(START, "plan")
    graph.add_conditional_edges("plan", lambda s: END if s["stopping"] else "search")
    graph.add_conditional_edges("search", next_round)
    initial = State(history=[], domains={}, attempts=0, successes=0, recovered=0, plan=None, stopping="")
    state = graph.compile().invoke(initial)
    emit("Discovery graph", f"{state['stopping'] or 'Search budget or coverage target reached'}. "
         f"Model {model.version}, {model.calls} requests, {model.tokens} reported tokens.")
    return state
