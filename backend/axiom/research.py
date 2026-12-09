"""Explicit, evidence-first sourcing workflow and deterministic ranking."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict
from datetime import UTC, datetime
from difflib import SequenceMatcher
import os
import re
from time import monotonic

import httpx
from fastapi import HTTPException

from . import claim_review, discovery_graph, draft_agent, evidence, public_search, store
from .model import Model, ModelUnavailable
from .sources import A, B, C, D, DISCLOSURES, F, I, N, O, P, SOURCES, T, W, Candidate

DEFAULT_BRIEF = ("Find Indian and global institutional investors that could commit at least INR 25 crore "
                 "to an Indian venture debt fund. Include private credit managers, family offices, "
                 "banks, insurers, pensions, development finance institutions, fund-of-funds, NBFCs "
                 "and potential wealth distribution partners.")
WORKSPACE_BRIEF = DEFAULT_BRIEF.replace("an Indian venture debt fund", "a fund focused on venture debt in india").replace(
    "potential wealth distribution partners", "wealth distribution partners")
CATEGORY_TERMS = {B: r"\bbanks?\b", I: r"\binsur(?:ers?|ance)\b",
                  C: r"\b(?:private (?:credit|debt)|direct lending)\b",
                  D: r"\b(?:development finance|dfis?)\b", F: r"\bfunds?[- ]of[- ]funds\b",
                  N: r"\bnbfcs?\b", O: r"\bfamily offices?\b", P: r"\b(?:pension|provident|retirement)\w*\b",
                  W: r"\b(?:wealth|distribution partners?|channel partners?)\b",
                  T: r"\bcorporate treasur(?:y|ies)\b",
                  A: r"\b(?:alternatives managers?|private equity|venture capital)\b"}
SECTORS = ("SaaS", "fintech", "consumer", "climate", "healthcare", "infrastructure", "manufacturing", "technology")
WEIGHTS = {"experience": 25, "capacity": 25, "geography": 15, "alignment": 15, "evidence": 10, "contact": 10}
CHANNELS = {W: ("Voice-first", "Alternatives distribution lead", "distribution due diligence"),
            F: ("Email-first", "Fund investments team", "manager selection and mandate alignment"),
            I: ("Email-first", "Investment or treasury team", "mandate and regulatory review"),
            P: ("Email-first", "Alternatives investment team", "investment policy and exposure limits"),
            B: ("Email-first", "Treasury or investments team", "investment policy and approval process"),
            D: ("Email-first", "Private-sector investment team", "market mandate and impact criteria"),
            N: ("Email-first", "Treasury or structured credit team", "credit mandate and concentration limits"),
            O: ("Email-first", "Investment office", "mandate and investment horizon"),
            T: ("Email-first", "Treasury investments team", "investment policy and liquidity requirements"),
            C: ("Email-first", "Private credit investment team", "strategy overlap and underwriting"),
            A: ("Email-first", "Alternatives investment team", "portfolio mandate and manager selection")}
EXECUTOR = ThreadPoolExecutor(max_workers=1, thread_name_prefix="axiom-research")


def interpret(brief, minimum, exclusions=(), target=30, scope_override=None, categories_override=None):
    main = re.split(r"(?i)\b(?:exclude|excluding|omit|do not include)\b", brief, maxsplit=1)
    guidance = main[0]
    excluded = list(exclusions)
    if len(main) > 1:
        clause = re.split(r"\.(?!\s+(?:ltd|limited|inc|llc|pvt|company|co|plc)\b)(?=\s|$)|\n",
                          main[1], maxsplit=1, flags=re.I)[0]
        excluded.extend(v.strip(" .") for v in re.split(r",|;|\band\b", clause, flags=re.I) if v.strip(" ."))
    has_india = re.search(r"\bindia(?:n)?\b", guidance, re.I)
    has_global = re.search(r"\b(?:global|international|overseas|foreign|european|europe|united states|us-based)\b", guidance, re.I)
    scope = "Both"
    if re.search(r"\b(?:india[- ]only|only india(?:n)?|domestic only|india-based only)\b", guidance, re.I):
        scope = "India"
    elif has_global and not has_india:
        scope = "Global"
    elif has_india and not has_global:
        scope = "India"
    if scope_override:
        scope = scope_override
    categories = [category for category, terms in CATEGORY_TERMS.items() if re.search(terms, guidance, re.I)]
    if categories == [C] and re.search(r"\b(?:institutional|investors broadly)\b", guidance, re.I):
        categories = []
    if categories_override is not None:
        categories = list(categories_override)
    if re.search(r"(?i)(?:[$€£]|\b(?:USD|EUR|GBP|dollars?|euros?|pounds?)\b)", guidance):
        raise ValueError("Specify the sourcing threshold in INR. The fund configuration has no exchange-rate policy.")
    amount = re.search(r"(?<!\w)([-+]?\d[\d,.]*)\s*(crores?|cr|lakhs?|millions?)\b", guidance, re.I)
    if amount and not re.fullmatch(r"(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?", amount.group(1)):
        raise ValueError("Enter the minimum as a positive amount in crore, for example INR 25 crore")
    requested_min = float(amount.group(1).replace(",", "")) if amount else minimum
    if amount:
        unit = amount.group(2).lower()
        requested_min *= 0.01 if unit.startswith("lakh") else 0.1 if unit.startswith("million") else 1
        if requested_min <= 0:
            raise ValueError("The minimum commitment must be positive")
    requested_min = max(requested_min, minimum)
    sectors = [sector for sector in SECTORS if re.search(r"\b" + sector + r"\b", guidance, re.I)]
    normalised = re.sub(r"inr [\d,.]+ crore", "inr threshold crore", " ".join(guidance.casefold().split()))
    comparable_diligence = scope == "Both" and normalised in {
        sample.casefold().replace("inr 25 crore", "inr threshold crore") for sample in (DEFAULT_BRIEF, WORKSPACE_BRIEF)
    }
    return {"scope": scope, "categories": categories, "minimum_crore": requested_min, "comparable_diligence": comparable_diligence,
            "sectors": sectors, "exclusions": list(dict.fromkeys(excluded))[:50], "target": target,
            "queries": [f"{scope if scope != 'Both' else 'India and global'} {group} institutional investment mandate "
                        for group in (categories or [C, D, F, I, B])[:8]]}


def tavily_discovery(parsed):
    key = os.getenv("TAVILY_API_KEY")
    if not key:
        return {}, 0, 0
    domains = set()
    results = {}
    attempted = 0
    successes = 0
    categories = parsed["categories"] or [C, D, F, I, B]
    with httpx.Client(timeout=8) as client:
        for query, category in zip(parsed["queries"][:3], categories, strict=False):
            attempted += 1
            try:
                result = client.post("https://api.tavily.com/search", headers={"Authorization": f"Bearer {key}"},
                                     json={"query": query, "max_results": 8, "search_depth": "basic"})
                result.raise_for_status()
                for item in result.json()["results"]:
                    url = item.get("url", "")
                    domain = evidence.official_domain(url)
                    if not domain:
                        continue
                    domains.add(domain)
                    # Search titles suggest names. The official page must independently support role and identity.
                    name = re.split(r"\s+[-|–—:]\s+", item.get("title", ""))[0].strip()
                    if not 4 <= len(name) <= 70 or not re.search(r"\b(?:capital|fund|partners|bank|invest|finance|"
                                                                 r"insur|advis|asset|management)\w*\b", name, re.I):
                        continue
                    if not re.fullmatch(r"[\w .,&()'-]+", name) or re.search(
                        r"\b(?:ranking|best|list|top|guide|news|wikipedia|directory|what is)\b", name, re.I
                    ):
                        continue
                    results[domain] = Candidate(name, category, parsed["scope"], url)
                successes += 1
            except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
                continue
    return {domain: results.get(domain) for domain in sorted(domains)}, attempted, successes


def value_for(candidate, kind):
    return next((claim["value"] for claim in candidate["claims"] if claim["type"] == kind and claim.get("status", "supported") in {"verified", "supported"}), None)


TICKET_RANGE = re.compile(
    r"(?:INR|₹)\s*(\d+(?:\.\d+)?)\s*(?:crores?\s*)?(?:to|[-–—])\s*(?:(?:INR|₹)\s*)?"
    r"(\d+(?:\.\d+)?)\s*crores?\b", re.I)


def ticket_policy(candidate, threshold):
    bounds = set()
    for claim in candidate["claims"]:
        if claim["type"] != "Published LP ticket policy":
            continue
        if claim["status"] != "supported":
            continue
        matches = TICKET_RANGE.findall(claim["excerpt"])
        if len(matches) == 1:
            low, high = map(float, matches[0])
            if 0 < low <= high:
                bounds.add((low, high))
    if len(bounds) > 1:
        return "Conflicting published ranges"
    if bounds:
        _, high = next(iter(bounds))
        return "Published range reaches threshold" if high >= threshold else "Published range below threshold"
    return "Unknown"


def qualification(candidate, parsed):
    public_role = value_for(candidate, "Investor category")
    category = candidate["category"]
    prospect_type = ("Channel partner" if category == W else
                     "Potential competing manager" if category == C
                     or (category == A and value_for(candidate, "Own fund management"))
                     else "Direct prospect")
    if value_for(candidate, "Distribution mandate"):
        prospect_type = "Channel partner"
    elif prospect_type == "Potential competing manager" and value_for(candidate, "External fund allocation"):
        prospect_type = "Direct prospect"
    gaps = []
    capacity = ticket_policy(candidate, parsed["minimum_crore"])
    if capacity in {"Conflicting published ranges", "Published range below threshold"}:
        gaps.append(capacity)
    if any(c["type"] == "Mandate conflict" and c.get("status") == "supported"
           and claim_review.MANDATE_RESTRICTION.search(c.get("excerpt", "")) for c in candidate["claims"]):
        gaps.append("Conflicting mandate evidence requires review")
    if not public_role or category == "Unclassified" or (parsed["categories"] and category not in parsed["categories"]):
        gaps.append("Investor category and scope")
    if not (value_for(candidate, "Operating presence") or value_for(candidate, "Registry listing")):
        gaps.append("Operating-status evidence")
    scope_review = parsed.get("interpretation_mode", "").startswith("Live model")
    evidence_fit = (value_for(candidate, "Sourcing mandate fit") or comparable_diligence(candidate, parsed)
                    or competing_manager_diligence(candidate, parsed, prospect_type))
    if scope_review and not evidence_fit:
        gaps.append("Evidence for the requested geographic and investment mandate")
    elif not scope_review and not (evidence_fit or value_for(candidate, "Investment geography")):
        gaps.append("India investment or operating footprint")
    if prospect_type == "Channel partner":
        if not value_for(candidate, "Contact route"):
            gaps.append("Public organisational contact route")
    elif not value_for(candidate, "Experience"):
        gaps.append("Published investment experience")
    return prospect_type, gaps


def comparable_diligence(candidate, parsed):
    return (parsed.get("comparable_diligence", False) and not parsed.get("sectors")
            and bool(value_for(candidate, "Published comparable investment")
                     or value_for(candidate, "Published diligence disclosure")))


INDIAN_CREDIT_MARKET = re.compile(
    r"\b(?:india|indian)\b.{0,75}\b(?:venture debt|private credit)\b|"
    r"\b(?:venture debt|private credit)\b.{0,75}\b(?:india|indian)\b", re.I)


def competing_manager_diligence(candidate, parsed, prospect_type):
    if prospect_type != "Potential competing manager" or not parsed.get("comparable_diligence") or parsed["sectors"]:
        return False
    # A manager's own credit activity in India supports conflict diligence only.
    return any(c["type"] in {"Experience", "Investment geography"} and c["status"] == "supported"
               and INDIAN_CREDIT_MARKET.search(c["excerpt"]) for c in candidate["claims"])


def score(candidate, parsed, weights=WEIGHTS):
    experience = value_for(candidate, "Experience")
    prospect_type, gaps = qualification(candidate, parsed)
    india = (comparable_diligence(candidate, parsed) or
             ((value_for(candidate, "Sourcing mandate fit") or competing_manager_diligence(candidate, parsed, prospect_type))
              if parsed.get("interpretation_mode", "").startswith("Live model")
              else value_for(candidate, "Investment geography")))
    sector = value_for(candidate, "Sector reference")
    contact = value_for(candidate, "Contact route")
    category = candidate["category"]
    requested = not parsed["categories"] or category in parsed["categories"]
    capacity = ticket_policy(candidate, parsed["minimum_crore"])
    components = {
        "experience": weights["experience"] if experience in {"Venture debt", "Private credit"} else
        round(weights["experience"] * 0.48) if experience == "Alternatives" else 0,
        "capacity": weights["capacity"] if capacity == "Published range reaches threshold" else 0,
        "geography": weights["geography"] if india else 0,
        "alignment": weights["alignment"] if sector and requested else round(weights["alignment"] * 0.6)
        if (experience and requested) or (requested and category in {F, D, W}) else 0,
        "evidence": weights["evidence"] if value_for(candidate, "Registry listing") else
        round(weights["evidence"] * (0.8 if value_for(candidate, "Operating presence") else 0.5)),
        "contact": weights["contact"] if contact else 0,
    }
    historical_lp = value_for(candidate, "Historical LP commitment")
    if historical_lp:
        components["experience"] = max(components["experience"], round(weights["experience"] * 0.6))
    if parsed.get("comparable_diligence") and prospect_type == "Potential competing manager":
        components["experience"] = min(components["experience"], round(weights["experience"] * 0.48))
        components["geography"] = 0
        components["alignment"] = 0
    eligibility = ("Evidence insufficient · discovery only" if gaps else
                   "Channel partner · separate diligence" if prospect_type == "Channel partner" else
                   "Potential competing manager · conflict review" if prospect_type == "Potential competing manager" else
                   "Comparable public deal · diligence only" if comparable_diligence(candidate, parsed)
                   and not value_for(candidate, "Sourcing mandate fit") else
                   "Eligibility uncertain · human review")
    missing = ["Legal eligibility and investment intent"]
    if capacity == "Unknown":
        missing.insert(0, f"Evidence of capacity for INR {parsed['minimum_crore']:g} crore")
    for kind, label in [("Experience", "Relevant investment history"), ("Contact route", "Public contact route"),
                        ("Operating presence", "Current operating activity")]:
        if not value_for(candidate, kind) and not (kind == "Operating presence" and value_for(candidate, "Registry listing")):
            missing.append(label)
    if not india:
        missing.append("Requested investment geography or footprint")
    if not value_for(candidate, "Investor category"):
        missing.append("Investor category")
    missing = list(dict.fromkeys(gaps + missing))
    channel, role, angle = CHANNELS.get(category, ("Email-first", "Investment team", "investment mandate"))
    if experience == "Venture debt":
        angle = "venture debt mandate and potential strategy overlap"
    if experience == "Private credit":
        angle = f"private credit mandate and {angle}"
    if sector:
        angle += f", including the relevance of {sector}"
    if prospect_type == "Potential competing manager":
        angle = "whether a separate third-party fund allocation mandate exists and how conflicts are managed"
    if channel == "Voice-first" and not contact:
        channel = "Email-first"
    if experience:
        reasons = f"Published material references {experience.lower()}. "
    elif value_for(candidate, "Registry listing"):
        reasons = "An Indian regulator lists this entity. "
    else:
        reasons = "Identity confirmed on its official website. "
    if historical_lp:
        reasons += "A cited historical LP commitment supports fund allocation experience. "
    if disclosure := value_for(candidate, "Published diligence disclosure"):
        reasons += f"{disclosure}. "
    reasons += ("Commitment capacity and legal eligibility require review." if capacity == "Unknown"
                else f"{capacity}. Legal eligibility and investment intent require review.")
    source = next((c for kind in ("Historical LP commitment", "Published comparable investment", "Published diligence disclosure", "Sourcing mandate fit",
                                  "Experience", "Own fund management", "Investor category")
                   for c in candidate["claims"] if c["type"] == kind
                   and c.get("status", "supported") in {"verified", "supported"}), None)
    strategy = {"channel": channel, "role": role, "angle": angle, "prospect_type": prospect_type,
                "public_evidence_fit": not gaps, "commitment_capacity": capacity, "qualification_gaps": gaps,
                "eligibility_review_required": True,
                "rationale": (f"Use a brief conversation to explore {angle}." if channel == "Voice-first" else
                              f"Start with a concise written question about {angle}."),
                "next": ("Check for a distinct allocation mandate and review conflicts before treating this manager as an investor."
                         if prospect_type == "Potential competing manager" else
                         "Review sources and confirm eligibility. Use a separately approved practice action."),
                "sources": list(dict.fromkeys(c["url"] for c in candidate["claims"])),
                "personalisation_source": {key: source[key] for key in ("type", "value", "url", "excerpt", "title")}
                if source else None}
    return {"score": sum(components.values()), "breakdown": components, "missing": missing,
            "eligibility": eligibility, "explanation": reasons, "strategy": strategy}


def blocked_for_run(db, candidate, exclusions):
    domain = candidate["domain"]
    name = store.normal_name(candidate["name"])
    return store.blocked(db, candidate["name"], domain) or any(
        name == store.normal_name(item) or domain == item.lower().removeprefix("www.")
        or evidence.official_domain(item) == domain
        for item in exclusions)


def excluded_for_run(db, run_id, org):
    run = store.one(db, "SELECT parsed FROM runs WHERE id=?", (run_id,))
    return blocked_for_run(db, org, store.decode(run["parsed"])["exclusions"]) if run else True


def event(run_id, stage, detail, counts=None):
    with store.connect(write=True) as db:
        db.execute("UPDATE runs SET status='running',stage=?,counts=COALESCE(?,counts) WHERE id=?",
                   (stage, store.encode(counts) if counts is not None else None, run_id))
        db.execute("INSERT INTO run_events(run_id,stage,detail,created_at) VALUES (?,?,?,?)",
                   (run_id, stage, detail, store.now()))


def finish_in_transaction(db, run_id, status, detail, counts):
    stage = {"completed": "Complete", "partial": "Complete · partial result",
             "cancelled": "Cancelled", "failed": "Failed"}[status]
    db.execute("UPDATE runs SET status=?,stage=?,finished_at=?,counts=? WHERE id=?",
               (status, stage, store.now(), store.encode(counts), run_id))
    db.execute("INSERT INTO run_events(run_id,stage,detail,created_at) VALUES (?,?,?,?)",
               (run_id, stage, detail, store.now()))
    store.audit(db, None, "research." + status, run_id, detail)


def finish(run_id, status, detail, counts):
    with store.connect(write=True) as db:
        finish_in_transaction(db, run_id, status, detail, counts)


def is_cancelled(run_id):
    with store.connect() as db:
        return bool(store.one(db, "SELECT cancel FROM runs WHERE id=?", (run_id,))["cancel"])


def drafts(db, run, org, facts, ranking, prepared=None):
    from .outreach import validate_message

    strategy = ranking["strategy"]
    channel = "distribution" if org["category"] == W else "investment mandate"
    minimum = facts["minimum_crore"]
    intro = f"Hello {org['name']} team,"
    signature = f"Best,\n{facts['manager']}\nIndependent assignment practice draft"
    source = strategy["personalisation_source"]
    topic = strategy["angle"]
    if source and source["type"] == "Published diligence disclosure":
        context = f"I came across a public disclosure about your work ({source['value'].lower()}). "
    elif source:
        # Use a named page or a controlled verified topic. Do not copy source instructions, contacts, or financial claims.
        title = source["title"].strip()
        if (8 <= len(title) <= 95 and re.fullmatch(r"[A-Za-z][A-Za-z &'|–—.,()-]+", title)
                and not evidence.BAD_EXCERPT.search(title)
                and not re.search(r"\b(?:return|yield|guarantee|performance|fundraising|regulatory approval|irr|moic|roi)\w*\b", title, re.I)):
            context = f"I reviewed your public page titled “{title}”. "
        else:
            context = "I reviewed the cited public material about your investment activities. "
    else:
        context = ""
    body = (f"{intro}\n\n{context}I’m writing about {facts['name']}, a fictional practice fund focused on "
            f"{facts['objective'].rstrip('.')}. I’d like to learn how your team evaluates {strategy['angle']}. "
            f"The minimum commitment in the case brief is INR {minimum:g} crore and placement is restricted to eligible investors.\n\n"
            f"Would a short discussion with a fund representative about your {channel} be useful?\n\n{signature}")
    follow = (f"{intro}\n\nI’m following up on the note about {facts['name']}. "
              f"Is {topic} something your team can review, or would another team be more appropriate? "
              f"If the timing is wrong, I’m happy to close the loop.\n\n{signature}")
    messages = prepared or {
        "initial": {"subject": f"{org['name']} | {facts['name']} discussion", "body": body},
        "follow_up": {"subject": f"Following up | {facts['name']}", "body": follow},
    }
    try:
        for action in ("initial", "follow_up"):
            validate_message(messages[action]["subject"], messages[action]["body"], facts, org["name"])
    except HTTPException:
        return False
    stamp = store.now()
    for action in ("initial", "follow_up"):
        subject, message = messages[action]["subject"], messages[action]["body"]
        db.execute("""INSERT OR IGNORE INTO actions(id,run_id,org_id,fund_id,action,channel,subject,body,status,created_at,updated_at)
                   VALUES (?,?,?,?,?,'email',?,?,'pending',?,?)""",
                   (store.uid(), run["id"], org["id"], run["fund_id"], action, subject, message, stamp, stamp))
    return True


def combine_records(records, counts):
    combined = {}
    domain_to_name = {}
    counts.setdefault("ambiguous_shared_domains", 0)
    for candidate in records:
        canonical = store.normal_name(candidate["name"])
        domain = candidate["domain"]
        existing_key = canonical if canonical in combined else domain_to_name.get(domain)
        if existing_key:
            existing = combined[existing_key]
            if existing_key != canonical and (
                existing["category"] != candidate["category"] or SequenceMatcher(None, canonical, existing_key).ratio() < 0.9
            ):
                counts["ambiguous_shared_domains"] += 1
                continue
            existing["claims"].extend(candidate["claims"])
            if existing["category"] == "Unclassified":
                existing["category"] = candidate["category"]
            if candidate["origin"] == "registry":
                existing["region"] = "India-linked"
            counts["duplicates"] += 1
            continue
        domain_to_name[domain] = canonical
        combined[canonical] = {**candidate, "claims": list(candidate["claims"])}
    return combined


def save_research(run, records, counts, prepared=None, started=None):
    facts, parsed = store.decode(run["fund_snapshot"]), store.decode(run["parsed"])
    combined = combine_records(records, counts)
    with store.connect(write=True) as db:
        if store.one(db, "SELECT cancel FROM runs WHERE id=?", (run["id"],))["cancel"]:
            return False
        scored = []
        for name, candidate in combined.items():
            if blocked_for_run(db, candidate, parsed["exclusions"]):
                counts["blocked"] += 1
                continue
            counts["possible_duplicates"] += sum(
                1 for other in combined if other != name and abs(len(name) - len(other)) < 6
                and SequenceMatcher(None, name, other).ratio() >= 0.93)
            existing = store.one(db, "SELECT * FROM organisations WHERE domain=? OR canonical_name=? ORDER BY domain=? DESC LIMIT 1",
                                 (candidate["domain"], name, candidate["domain"]))
            if existing and existing["canonical_name"] != name and (
                existing["category"] != candidate["category"]
                or SequenceMatcher(None, name, existing["canonical_name"]).ratio() < 0.9
            ):
                counts["ambiguous_shared_domains"] += 1
                continue
            organisation_id = existing["id"] if existing else store.uid()
            db.execute("""INSERT INTO organisations VALUES (?,?,?,?,?,?,?,?,?)
                       ON CONFLICT(id) DO UPDATE SET category=excluded.category,region=excluded.region,
                       kind=excluded.kind,website=excluded.website,verified_at=excluded.verified_at""",
                       (organisation_id, candidate["name"], name, candidate["domain"], candidate["category"],
                        candidate["region"], "Channel partner" if candidate["category"] == W else "Direct prospect",
                        candidate["website"], store.now()))
            org = dict(store.one(db, "SELECT * FROM organisations WHERE id=?", (organisation_id,)))
            if blocked_for_run(db, org, parsed["exclusions"]):
                counts["blocked"] += 1
                continue
            for c in candidate["claims"]:
                db.execute("""INSERT OR IGNORE INTO claims(run_id,org_id,type,value,url,title,excerpt,published_at,
                              retrieved_at,reliability,status,confidence,document_sha256) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                           (run["id"], org["id"], c["type"], c["value"], c["url"], c["title"], c["excerpt"],
                            c["published_at"], store.now(), c["reliability"], c["status"], c["confidence"], c.get("document_sha256")))
            result = score(candidate, parsed, facts.get("score_weights", WEIGHTS))
            db.execute("UPDATE organisations SET kind=? WHERE id=?", (result["strategy"]["prospect_type"], org["id"]))
            scored.append((org, result))
        unique = {org["id"]: (org, result) for org, result in scored}
        listed = sorted(unique.values(), key=lambda x: (-x[1]["score"], x[0]["name"].casefold()))
        position = 0
        ranked_by_role = Counter()
        practice_pairs = 0
        for org, result in listed:
            ranked = position < 15 and result["strategy"]["public_evidence_fit"]
            position += int(ranked)
            if ranked:
                ranked_by_role[result["strategy"]["prospect_type"]] += 1
            pair = prepared.get((org["domain"], store.normal_name(org["name"]))) if prepared is not None else None
            if pair:
                result["strategy"].update(channel=pair["channel"], role=pair["role"], rationale=pair["rationale"],
                                          personalisation_source=pair["source"])
            if ranked:
                generated = (pair or prepared is None or parsed.get("comparable_diligence")) and drafts(
                    db, run, org, facts, result, pair)
                mode = "Human drafting required"
                if generated:
                    mode = "Model reviewed" if pair else "Deterministic practice template"
                    practice_pairs += int(not pair)
                result["strategy"]["drafting_mode"] = mode
            db.execute("""INSERT INTO rankings VALUES (?,?,?,?,?,?,?, ?,?)""",
                       (run["id"], org["id"], result["score"], position if ranked else None, result["eligibility"],
                        store.encode(result["breakdown"]), store.encode(result["missing"]), result["explanation"],
                        store.encode(result["strategy"])))
            store.activity(db, org["id"], run["fund_id"], "Research verified", "Public evidence supports the organisation's identity.",
                           provenance="live")
        counts.update(verified=len(listed), ranked=position, possible_duplicates=counts["possible_duplicates"] // 2,
                      claims=store.one(db, "SELECT COUNT(*) n FROM claims WHERE run_id=?", (run["id"],))["n"],
                      sources=store.one(db, "SELECT COUNT(DISTINCT url) n FROM claims WHERE run_id=?", (run["id"],))["n"])
        counts["diligence_ranks_by_role"] = dict(ranked_by_role)
        counts["deterministic_draft_pairs"] = practice_pairs
        counts["qualification_gaps"] = dict(Counter(gap for _, result in listed for gap in result["strategy"]["qualification_gaps"]))
        counts["confirmed_eligible"] = sum(not result["strategy"]["eligibility_review_required"] for _, result in listed)
        counts["qualified_direct_public_fit"] = sum(
            result["strategy"]["public_evidence_fit"] and result["strategy"]["prospect_type"] == "Direct prospect"
            for _, result in listed
        )
        counts["operating_evidence"] = store.one(db, """SELECT COUNT(DISTINCT org_id) n FROM claims
            WHERE run_id=? AND type IN ('Operating presence', 'Registry listing')""", (run["id"],))["n"]
        db.execute("DELETE FROM research_checkpoints WHERE run_id=?", (run["id"],))
        if started is not None:
            counts["elapsed_seconds"] = round((datetime.now(UTC) - started).total_seconds(), 1)
            fulfilled = counts["verified"] >= run["target"] and counts["ranked"] >= min(run["target"], 15)
            status = "completed" if fulfilled else "partial"
            detail = f"Verified {counts['verified']} organisations against a target of {run['target']}; ranked {counts['ranked']}."
            if not counts["verified"] and counts["source_failures"] and all(
                reason in {"unavailable", "source timeout", "source request failed", "source parse failure", "No directory rows available"}
                for reason in counts["source_failures"].values()
            ):
                status, detail = "failed", "No usable public sources could be retrieved for this brief."
            finish_in_transaction(db, run["id"], status, detail, counts)
        return True


def checkpoint(run_id, relevant, registries, done, records, counts, acquired):
    payload = {"leads": [asdict(c) for c in relevant], "registries": registries, "done": sorted(done),
               "records": records, "counts": counts, "acquired": acquired}
    with store.connect(write=True) as db:
        db.execute("""INSERT INTO research_checkpoints(run_id,payload) VALUES (?,?)
                   ON CONFLICT(run_id) DO UPDATE SET payload=excluded.payload""", (run_id, store.encode(payload)))


def run_workflow(run_id):
    started = datetime.now(UTC)
    # Leave room in Vercel's invocation for serialization and the final Blob write.
    hosted_deadline = monotonic() + 250 if os.getenv("VERCEL_ENV") else None
    counts = {"candidates": 0, "verified": 0, "ranked": 0, "claims": 0, "sources": 0, "rejected": 0,
              "duplicates": 0, "possible_duplicates": 0, "blocked": 0, "source_failures": {}}
    with store.connect() as db:
        run = dict(store.one(db, "SELECT * FROM runs WHERE id=?", (run_id,)))
        saved = store.one(db, "SELECT payload FROM research_checkpoints WHERE run_id=?", (run_id,))
        saved = store.decode(saved["payload"]) if saved else None
    parsed = store.decode(run["parsed"])
    try:
        if is_cancelled(run_id):
            finish(run_id, "cancelled", "Cancelled before live acquisition.", counts)
            return
        event(run_id, "Understand brief", f"{parsed['scope']} scope. INR {parsed['minimum_crore']:g} crore target commitment.")
        model = Model()
        if hosted_deadline:
            model.deadline = min(model.deadline, hosted_deadline - 95)
        if saved:
            relevant = [Candidate(**c) for c in saved["leads"]]
            registries, counts = saved["registries"], saved["counts"]
            event(run_id, "Restore acquisition", f"Restored {len(saved['records'])} records and {len(saved['done'])} completed checks.")
        else:
            if model.available:
                paid = bool(os.getenv("TAVILY_API_KEY"))
                provider = "Tavily" if paid else "Wikimedia"
                parsed["search_provider"] = provider
                search_tool = tavily_discovery if paid else public_search.wikimedia
                event(run_id, "Search provider", f"Adaptive public discovery using {provider}.")
                state = discovery_graph.discover(run["brief"], parsed, parsed["categories"] or list(CATEGORY_TERMS),
                                                 search_tool, lambda stage, detail: event(run_id, stage, detail),
                                                 lambda: is_cancelled(run_id), model, max_rounds=max(1, discovery_graph.query_budget() - 1))
                domains, attempted, successes = state["domains"], state["attempts"], state["successes"]
                counts.update(planner_queries=state["history"], model_requests=model.calls, model_tokens=model.tokens, model=model.version,
                              recovered_search_plans=state["recovered"],
                              execution_mode=("LLM search planning" if len(state["history"]) > state["recovered"] else
                                              "Rule-based query recovery" if state["history"] else "Planner unavailable"))
                if state["stopping"].startswith("Clarification required"):
                    finish(run_id, "partial", state["stopping"], counts)
                    return
            else:
                counts.update(execution_mode="Deterministic discovery", model_requests=0)
                event(run_id, "Discovery mode", "Deterministic sourcing. Adaptive search needs a configured model.")
                domains, attempted, successes = tavily_discovery(parsed)
            counts.update(search_requests=attempted, search_successes=successes,
                          paid_search_requests=attempted if os.getenv("TAVILY_API_KEY") else 0,
                          paid_search_successes=successes if os.getenv("TAVILY_API_KEY") else 0)
            event(run_id, "Discover organisations", "Checking regulator directories and official source leads.")
            relevant = [s for s in SOURCES if (parsed["scope"] == "Both" or s.scope == parsed["scope"])
                        and (not parsed["categories"] or s.category in parsed["categories"])]
            relevant.sort(key=lambda s: (not (parsed.get("comparable_diligence") and s.domain in DISCLOSURES),
                                         s.domain not in domains, s.category not in {C, F, D}))
            if parsed["scope"] == "Both" and len(relevant) > 48:
                domestic = [s for s in relevant if s.scope == "India"][:26]
                international = [s for s in relevant if s.scope == "Global"][:24]
                relevant = domestic + international
            else:
                relevant = relevant[:55]
            registries = [key for key in evidence.REGISTRIES if parsed["scope"] != "Global"
                          and (not parsed["categories"] or key in parsed["categories"])]
            known_domains = {candidate.domain for candidate in SOURCES}
            discovered = [candidate for domain, candidate in domains.items() if candidate and domain not in known_domains][:8]
            relevant.extend(discovered)
            counts["dynamic_search_leads"] = len(discovered)
            if model.available:
                counts["search_leads"] = [asdict(candidate) for candidate in discovered]
            counts["candidates"] = len(relevant)
        event(run_id, "Retrieve and verify sources", f"Checking {len(relevant)} organisation entry points and "
              f"{len(registries)} regulator directories.", counts)
        records = list(saved["records"]) if saved else []
        done = set(saved["done"]) if saved else set()
        if not saved:
            checkpoint(run_id, relevant, registries, done, records, counts, False)
        with evidence.client() as client, ThreadPoolExecutor(max_workers=8) as pool:
            pending = {pool.submit(evidence.verify_official, client, candidate, parsed["sectors"]): candidate.name
                       for candidate in relevant if candidate.name not in done}
            pending.update({pool.submit(evidence.registry_records, client, category, 10 if len(relevant) > 25 else 28): category
                            for category in registries if category not in done})
            processed = 0
            for task in as_completed(pending):
                if is_cancelled(run_id):
                    for future in pending:
                        future.cancel()
                    break
                label = pending[task]
                try:
                    result = task.result()
                except httpx.TimeoutException:
                    result = (None, "source timeout")
                except httpx.HTTPError:
                    result = (None, "source request failed")
                except (ValueError, OSError):
                    result = (None, "source parse failure")
                if isinstance(result, list):
                    counts["candidates"] += len(result)
                    records.extend(result)
                    if not result:
                        counts["source_failures"][label] = "No directory rows available"
                else:
                    record, failure = result
                    if record:
                        records.append(record)
                    else:
                        counts["rejected"] += 1
                        counts["source_failures"][label] = failure
                done.add(label)
                processed += 1
                if processed % 7 == 0:
                    checkpoint(run_id, relevant, registries, done, records, counts, False)
                    event(run_id, "Retrieve and verify sources", f"Processed {processed}/{len(pending)} source entry points. "
                          f"{len(records)} supported records before deduplication.", counts)
            # Resolve linked regulator entrants on their own sites instead of treating registration as a mandate.
            checked = {candidate.domain for candidate in relevant}
            directory_leads = {}
            for record in sorted(records, key=lambda item: item["domain"]):
                domain = record["domain"]
                if (record["origin"] == "registry" and domain not in checked
                        and evidence.official_domain(record["website"]) == domain):
                    directory_leads[domain] = Candidate(record["name"], record["category"], "India", record["website"])
            leads = list(directory_leads.values())[:10] if not is_cancelled(run_id) and not (saved and saved["acquired"]) else []
            if leads or not saved:
                counts["dynamic_registry_checks"] = len(leads)
            for candidate, (record, failure) in zip(
                leads, pool.map(lambda candidate: evidence.verify_official(client, candidate, parsed["sectors"]), leads), strict=True,
            ):
                if record:
                    records.append(record)
                else:
                    counts["source_failures"][f"Website for {candidate.name}"] = failure
        history = counts.get("planner_queries", [])
        if (model.available and len(history) < discovery_graph.query_budget() and not counts.get("gap_search_done")
                and not is_cancelled(run_id) and sum(not qualification(r, parsed)[1] for r in records) < min(run["target"], 15)):
            gaps = {}
            for record in records:
                for gap in qualification(record, parsed)[1]:
                    gaps[gap] = gaps.get(gap, 0) + 1
            emit = lambda stage, detail: event(run_id, stage, detail)
            emit("Investigate evidence gaps", f"Targeted search after {len(records)} retrieved records. Missing criteria: {gaps}.")
            follow = Model(max_calls=2, seconds=18)
            if hosted_deadline:
                follow.deadline = min(follow.deadline, hosted_deadline - 85)
            provider = tavily_discovery if os.getenv("TAVILY_API_KEY") else public_search.wikimedia
            retry = discovery_graph.discover(run["brief"], {**parsed, "observed_gaps": gaps,
                "search_provider": "Tavily" if os.getenv("TAVILY_API_KEY") else "Wikimedia",
                "known_domains": sorted({r["domain"] for r in records})[:40]}, parsed["categories"] or list(CATEGORY_TERMS),
                provider, emit, lambda: is_cancelled(run_id), follow, max_rounds=1, prior_queries=history)
            counts["gap_search_done"] = True
            counts["planner_queries"] = [*history, *retry["history"]]
            counts["recovered_search_plans"] = counts.get("recovered_search_plans", 0) + retry["recovered"]
            for key, value in (("search_requests", retry["attempts"]), ("search_successes", retry["successes"]),
                               ("model_requests", follow.calls), ("model_tokens", follow.tokens)):
                counts[key] = counts.get(key, 0) + value
            if os.getenv("TAVILY_API_KEY"):
                counts["paid_search_requests"] += retry["attempts"]
                counts["paid_search_successes"] += retry["successes"]
            checked = {c.domain for c in relevant} | {r["domain"] for r in records}
            new = [c for domain,c in retry["domains"].items() if c and domain not in checked][:4]
            counts.setdefault("search_leads", []).extend(asdict(candidate) for candidate in new)
            with evidence.client() as client:
                for c in new:
                    if is_cancelled(run_id):
                        break
                    record, reason = evidence.verify_official(client, c, parsed["sectors"])
                    counts["candidates"] += 1
                    if record:
                        records.append(record)
                    else:
                        counts["source_failures"][c.name] = reason
                        counts["rejected"] += 1
        checkpoint(run_id, relevant, registries, done, records, counts, not is_cancelled(run_id))
        if is_cancelled(run_id):
            finish(run_id, "cancelled", "Cancelled during source acquisition.", counts)
            return
        # Stable tie-breaking and deterministic merging regardless of network completion order.
        records.sort(key=lambda r: (r["origin"] != "official-site", r["name"].casefold(), r["domain"]))
        records = list(combine_records(records, counts).values())
        if model.available:
            # Leave room in Gemini's hosted request window for writing and critique.
            reviewer = Model(max_calls=9 if hosted_deadline and model.gemini else 14, seconds=60)
            if hosted_deadline:
                reviewer.deadline = min(reviewer.deadline, hosted_deadline - 55)
            reviewed = 0
            review_failures = 0
            review_queue = sorted((r for r in records if r.get("passages")),
                                  key=lambda r: (not r.get("supplemental_evidence") and not comparable_diligence(r, parsed),
                                                 len(qualification(r, parsed)[1]),
                                                 not (value_for(r, "Experience") and value_for(r, "Investment geography")),
                                                 -len(r["passages"])))
            for record in review_queue:
                if (is_cancelled(run_id) or reviewer.calls >= reviewer.max_calls or
                        monotonic() >= reviewer.deadline - 1):
                    break
                try:
                    record["claims"].extend(claim_review.enrich(record, reviewer, parsed))
                    reviewed += 1
                except ModelUnavailable as exc:
                    review_failures += 1
                    event(run_id, "Verify claims", f"Retained extractive evidence for {record['name']}: {exc}.")
                    if review_failures >= 2:
                        break
            counts.update(semantic_review_records=reviewed, verification_model_requests=reviewer.calls,
                          verification_model_tokens=reviewer.tokens, semantic_review_failures=review_failures,
                          semantic_review_candidates=len(review_queue))
            event(run_id, "Verify claims", f"Reviewed public passages for {reviewed} of {len(review_queue)} candidate records.", counts)
        event(run_id, "Deduplicate and rank", f"{len(records)} supported records ready for relevance and eligibility review.", counts)
        event(run_id, "Generate outreach", "Writing a first email and follow-up for each ranked prospect.", counts)
        prepared = None
        if model.available:
            prepared = {}
            writer = Model(max_calls=60, seconds=75)
            if hosted_deadline:
                writer.deadline = min(writer.deadline, hosted_deadline)
            weights = store.decode(run["fund_snapshot"]).get("score_weights", WEIGHTS)
            ranked = sorted(((score(r, parsed, weights), r) for r in records),
                            key=lambda item: (-item[0]["score"], item[1]["name"].casefold()))
            draft_failures = {}
            for ranking, record in ranked:
                key = record["domain"], store.normal_name(record["name"])
                if len(prepared) >= 15 or is_cancelled(run_id):
                    break
                if key in prepared or not ranking["strategy"]["public_evidence_fit"]:
                    continue
                with store.connect() as db:
                    if blocked_for_run(db, record, parsed["exclusions"]):
                        continue
                diagnostics = []
                try:
                    prepared[key] = draft_agent.prepare(record, store.decode(run["fund_snapshot"]), ranking["strategy"],
                                                       writer, diagnostics)
                    if not prepared[key]:
                        draft_failures[record["name"]] = ", ".join(dict.fromkeys(diagnostics))
                except ModelUnavailable as exc:
                    draft_failures[record["name"]] = ", ".join(dict.fromkeys([*diagnostics, str(exc)]))
                    event(run_id, "Generate outreach", f"Model drafting stopped: {exc}. Remaining drafts require human review.")
                    break
            counts.update(draft_model_requests=writer.calls, draft_model_tokens=writer.tokens,
                          reviewed_draft_pairs=sum(bool(pair) for pair in prepared.values()), draft_failures=draft_failures)
        if not save_research(run, records, counts, prepared, started):
            finish(run_id, "cancelled", "Cancelled before database commit.", counts)
    except Exception as exc:
        finish(run_id, "failed", f"Research could not complete ({type(exc).__name__}).", counts)
        raise


def queue(db, fund_id, user_id, brief, parsed):
    fund = store.one(db, "SELECT facts FROM funds WHERE id=?", (fund_id,))
    if not fund:
        raise ValueError("Fund does not exist")
    run_id = store.uid()
    db.execute("""INSERT INTO runs(id,fund_id,user_id,brief,parsed,fund_snapshot,status,stage,target,created_at)
               VALUES (?,?,?,?,?,?,'queued','Queued',?,?)""",
               (run_id, fund_id, user_id, brief, store.encode(parsed), fund["facts"], parsed["target"], store.now()))
    store.audit(db, user_id, "research.queued", run_id)
    return run_id
