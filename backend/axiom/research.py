"""Explicit, evidence-first sourcing workflow and deterministic ranking."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from difflib import SequenceMatcher
import os
import re

import httpx

from . import evidence, store
from .sources import A, B, C, D, F, I, N, O, P, SOURCES, W

DEFAULT_BRIEF = ("Find Indian and global institutional investors that could commit at least INR 25 crore "
                 "to an Indian venture debt fund. Include private credit managers, family offices, "
                 "banks, insurers, pensions, development finance institutions, fund-of-funds, NBFCs "
                 "and potential wealth distribution partners.")
CATEGORY_TERMS = {B: r"\bbanks?\b", I: r"\binsur(?:ers?|ance)\b",
                  C: r"\b(?:private (?:credit|debt)|direct lending)\b",
                  D: r"\b(?:development finance|dfis?)\b", F: r"\bfunds?[- ]of[- ]funds\b",
                  N: r"\bnbfcs?\b", O: r"\bfamily offices?\b", P: r"\b(?:pension|provident|retirement)\w*\b",
                  W: r"\b(?:wealth|distribution partners?|channel partners?)\b",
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
    amount = re.search(r"(?<!\w)([-+]?\d[\d,.]*)\s*(?:crores?|cr)\b", guidance, re.I)
    if amount and not re.fullmatch(r"(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?", amount.group(1)):
        raise ValueError("Enter the minimum as a positive amount in crore, for example INR 25 crore")
    requested_min = float(amount.group(1).replace(",", "")) if amount else minimum
    sectors = [sector for sector in SECTORS if re.search(r"\b" + sector + r"\b", guidance, re.I)]
    return {"scope": scope, "categories": categories, "minimum_crore": requested_min,
            "sectors": sectors, "exclusions": list(dict.fromkeys(excluded))[:50], "target": target,
            "queries": [f"{scope if scope != 'Both' else 'India and global'} {group} institutional investment mandate "
                        for group in (categories or [C, D, F, I, B])[:8]]}


def tavily_domains(queries):
    key = os.getenv("TAVILY_API_KEY")
    if not key:
        return set(), "Public registries and official source catalogue"
    domains = set()
    successes = 0
    with httpx.Client(timeout=8) as client:
        for query in queries[:3]:
            try:
                result = client.post("https://api.tavily.com/search", headers={"Authorization": f"Bearer {key}"},
                                     json={"query": query, "max_results": 8, "search_depth": "basic"})
                result.raise_for_status()
                domains.update(evidence.official_domain(item["url"]) for item in result.json()["results"] if "url" in item)
                successes += 1
            except (httpx.HTTPError, ValueError, KeyError, TypeError):
                continue
    return domains, f"Public registries and official source catalogue. Tavily returned {len(domains)} domains from {successes} queries."


def value_for(candidate, kind):
    return next((claim["value"] for claim in candidate["claims"] if claim["type"] == kind), None)


def score(candidate, parsed, weights=WEIGHTS):
    experience = value_for(candidate, "Experience")
    india = value_for(candidate, "India connection") or value_for(candidate, "Registry listing")
    sector = value_for(candidate, "Sector reference")
    contact = value_for(candidate, "Contact route")
    category = candidate["category"]
    requested = not parsed["categories"] or category in parsed["categories"]
    components = {
        "experience": weights["experience"] if experience in {"Venture debt", "Private credit"} else
        round(weights["experience"] * 0.48) if experience == "Alternatives" else 0,
        "capacity": 0,
        "geography": weights["geography"] if india else 0,
        "alignment": weights["alignment"] if sector and requested else round(weights["alignment"] * 0.6)
        if (experience and requested) or (requested and category in {F, D, W}) else 0,
        "evidence": weights["evidence"] if value_for(candidate, "Registry listing") else
        round(weights["evidence"] * (0.8 if value_for(candidate, "Operating presence") else 0.5)),
        "contact": weights["contact"] if contact else 0,
    }
    eligibility = ("Channel partner · separate diligence" if category == W else
                   "Scope mismatch" if not requested and category != "Unclassified" else
                   "Eligibility uncertain · human review")
    missing = [f"Evidence of capacity for INR {parsed['minimum_crore']:g} crore", "Legal eligibility and investment intent"]
    for kind, label in [("Experience", "Relevant investment history"), ("Contact route", "Public contact route"),
                        ("Operating presence", "Current operating activity")]:
        if not value_for(candidate, kind) and not (kind == "Operating presence" and value_for(candidate, "Registry listing")):
            missing.append(label)
    if not india:
        missing.append("India investment mandate or footprint")
    if not value_for(candidate, "Investor category"):
        missing.append("Investor category")
    channel, role, angle = CHANNELS.get(category, ("Email-first", "Investment team", "investment mandate"))
    if experience == "Venture debt":
        angle = "venture debt mandate and potential strategy overlap"
    if experience == "Private credit":
        angle = f"private credit mandate and {angle}"
    if sector:
        angle += f", including the relevance of {sector}"
    if channel == "Voice-first" and not contact:
        channel = "Email-first"
    if experience:
        reasons = f"Published material references {experience.lower()}. "
    elif value_for(candidate, "Registry listing"):
        reasons = "An Indian regulator lists this entity. "
    else:
        reasons = "Identity confirmed on its official website. "
    reasons += "Commitment capacity and legal eligibility require review."
    strategy = {"channel": channel, "role": role, "angle": angle,
                "rationale": (f"Use a brief conversation to explore {angle}." if channel == "Voice-first" else
                              f"Start with a concise written question about {angle}."),
                "next": "Review sources and confirm eligibility. Use a separately approved practice action.",
                "sources": list(dict.fromkeys(c["url"] for c in candidate["claims"]))}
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


def finish(run_id, status, detail, counts):
    with store.connect(write=True) as db:
        stage = {"completed": "Complete", "partial": "Complete · partial result",
                 "cancelled": "Cancelled", "failed": "Failed"}[status]
        db.execute("UPDATE runs SET status=?,stage=?,finished_at=?,counts=? WHERE id=?",
                   (status, stage, store.now(), store.encode(counts), run_id))
        db.execute("INSERT INTO run_events(run_id,stage,detail,created_at) VALUES (?,?,?,?)",
                   (run_id, stage, detail, store.now()))
        store.audit(db, None, "research." + status, run_id, detail)


def is_cancelled(run_id):
    with store.connect() as db:
        return bool(store.one(db, "SELECT cancel FROM runs WHERE id=?", (run_id,))["cancel"])


def drafts(db, run, org, facts, ranking):
    strategy = ranking["strategy"]
    channel = "distribution" if org["category"] == W else "investment mandate"
    minimum = facts["minimum_crore"]
    intro = f"Hello {org['name']} team,"
    signature = f"Best,\n{facts['manager']}\nIndependent assignment practice draft"
    body = (f"{intro}\n\nI’m writing about {facts['name']}, a fictional practice fund focused on "
            f"{facts['objective'].rstrip('.')}. I’d like to learn how your team evaluates {strategy['angle']}. "
            f"The minimum commitment in the case brief is INR {minimum:g} crore and placement is restricted to eligible investors.\n\n"
            f"Would a short discussion with a fund representative about your {channel} be useful?\n\n{signature}")
    follow = (f"{intro}\n\nI’m following up on the note about {facts['name']}. If {strategy['angle']} "
              f"is relevant to your team, I can arrange a short conversation to discuss your review process. "
              f"If the timing is wrong, I’m happy to close the loop.\n\n{signature}")
    stamp = store.now()
    for action, subject, message in (("initial", f"{org['name']} | {facts['name']} discussion", body),
                                     ("follow_up", f"Following up | {facts['name']}", follow)):
        db.execute("""INSERT OR IGNORE INTO actions(id,run_id,org_id,fund_id,action,channel,subject,body,status,created_at,updated_at)
                   VALUES (?,?,?,?,?,'email',?,?,'pending',?,?)""",
                   (store.uid(), run["id"], org["id"], run["fund_id"], action, subject, message, stamp, stamp))


def save_research(run, records, counts):
    facts, parsed = store.decode(run["fund_snapshot"]), store.decode(run["parsed"])
    combined = {}
    domain_to_name = {}
    for candidate in records:
        canonical = store.normal_name(candidate["name"])
        domain = candidate["domain"]
        existing_key = canonical if canonical in combined else domain_to_name.get(domain)
        if existing_key:
            existing = combined[existing_key]
            existing["claims"].extend(candidate["claims"])
            if existing["category"] == "Unclassified":
                existing["category"] = candidate["category"]
            if candidate["origin"] == "registry":
                existing["region"] = "India-linked"
            counts["duplicates"] += 1
            continue
        domain_to_name[domain] = canonical
        combined[canonical] = candidate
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
                              retrieved_at,reliability,status,confidence) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                           (run["id"], org["id"], c["type"], c["value"], c["url"], c["title"], c["excerpt"],
                            c["published_at"], store.now(), c["reliability"], c["status"], c["confidence"]))
            scored.append((org, score(candidate, parsed)))
        unique = {org["id"]: (org, result) for org, result in scored}
        listed = sorted(unique.values(), key=lambda x: (-x[1]["score"], x[0]["name"].casefold()))
        position = 0
        for org, result in listed:
            ranked = position < 15 and result["eligibility"] != "Scope mismatch" and org["category"] != "Unclassified"
            position += int(ranked)
            db.execute("""INSERT INTO rankings VALUES (?,?,?,?,?,?,?, ?,?)""",
                       (run["id"], org["id"], result["score"], position if ranked else None, result["eligibility"],
                        store.encode(result["breakdown"]), store.encode(result["missing"]), result["explanation"],
                        store.encode(result["strategy"])))
            store.activity(db, org["id"], run["fund_id"], "Research verified", "Public evidence supports the organisation's identity.",
                           provenance="live")
            if ranked:
                drafts(db, run, org, facts, result)
        counts.update(verified=len(listed), ranked=position, possible_duplicates=counts["possible_duplicates"] // 2,
                      claims=store.one(db, "SELECT COUNT(*) n FROM claims WHERE run_id=?", (run["id"],))["n"],
                      sources=store.one(db, "SELECT COUNT(DISTINCT url) n FROM claims WHERE run_id=?", (run["id"],))["n"])
        return True


def run_workflow(run_id):
    started = datetime.now(UTC)
    counts = {"candidates": 0, "verified": 0, "ranked": 0, "claims": 0, "sources": 0, "rejected": 0,
              "duplicates": 0, "possible_duplicates": 0, "blocked": 0, "source_failures": {}}
    with store.connect() as db:
        run = dict(store.one(db, "SELECT * FROM runs WHERE id=?", (run_id,)))
    parsed = store.decode(run["parsed"])
    try:
        if is_cancelled(run_id):
            finish(run_id, "cancelled", "Cancelled before live acquisition.", counts)
            return
        event(run_id, "Understand brief", f"{parsed['scope']} scope. INR {parsed['minimum_crore']:g} crore target commitment.")
        domains, acquisition = tavily_domains(parsed["queries"])
        event(run_id, "Discover organisations", acquisition)
        relevant = [s for s in SOURCES if (parsed["scope"] == "Both" or s.scope == parsed["scope"])
                    and (not parsed["categories"] or s.category in parsed["categories"])]
        relevant.sort(key=lambda s: (s.domain not in domains, s.category not in {C, F, D}))
        if parsed["scope"] == "Both" and len(relevant) > 48:
            domestic = [s for s in relevant if s.scope == "India"][:26]
            international = [s for s in relevant if s.scope == "Global"][:24]
            relevant = domestic + international
        else:
            relevant = relevant[:55]
        registries = [key for key in evidence.REGISTRIES if parsed["scope"] != "Global"
                      and (not parsed["categories"] or key in parsed["categories"])]
        counts["candidates"] = len(relevant)
        event(run_id, "Retrieve and verify sources", f"Checking {len(relevant)} organisation entry points and "
              f"{len(registries)} regulator directories.", counts)
        records = []
        with evidence.client() as client, ThreadPoolExecutor(max_workers=8) as pool:
            pending = {pool.submit(evidence.verify_official, client, candidate, parsed["sectors"]): candidate.name
                       for candidate in relevant}
            pending.update({pool.submit(evidence.registry_records, client, category, 10 if len(relevant) > 25 else 28): category
                            for category in registries})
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
                processed += 1
                if processed % 7 == 0:
                    event(run_id, "Retrieve and verify sources", f"Processed {processed}/{len(pending)} source entry points. "
                          f"{len(records)} supported records before deduplication.", counts)
        if is_cancelled(run_id):
            finish(run_id, "cancelled", "Cancelled during source acquisition.", counts)
            return
        # Stable tie-breaking and deterministic merging regardless of network completion order.
        records.sort(key=lambda r: (r["origin"] != "official-site", r["name"].casefold(), r["domain"]))
        event(run_id, "Deduplicate and rank", f"{len(records)} supported records ready for relevance and eligibility review.", counts)
        event(run_id, "Generate outreach", "Writing a first email and follow-up for each ranked prospect.", counts)
        if not save_research(run, records, counts):
            finish(run_id, "cancelled", "Cancelled before database commit.", counts)
            return
        counts["elapsed_seconds"] = round((datetime.now(UTC) - started).total_seconds(), 1)
        fulfilled = counts["verified"] >= run["target"] and counts["ranked"] >= min(run["target"], 15)
        source_count = len(relevant) + len(registries)
        unavailable = {"unavailable", "source timeout", "source request failed", "source parse failure", "No directory rows available"}
        if source_count and sum(reason in unavailable for reason in counts["source_failures"].values()) == source_count:
            finish(run_id, "failed", "No usable public sources could be retrieved for this brief. Review the source checks and retry.", counts)
            return
        status = "completed" if fulfilled else "partial"
        finish(run_id, status, f"Verified {counts['verified']} organisations against a target of {run['target']}; "
               f"ranked {counts['ranked']}.", counts)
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
