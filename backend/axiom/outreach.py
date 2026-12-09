"""Transactional approvals, suppressions, and exactly-once local practice delivery."""
from datetime import datetime, timedelta
from decimal import Decimal
import hashlib
import hmac
import re
from urllib.parse import urlsplit

from fastapi import HTTPException

from . import evidence, research, store

SANDBOX = "reviewer@axiom.test"
VOICE_DESTINATION = "consenting browser practice participant"
OPT_OUT_REQUEST = re.compile(
    r"\b(?:do not contact|don't contact|never contact|do not (?:call|email) (?:me|us)|don't (?:call|email) (?:me|us)|stop contact(?:ing)?|opt[ -]out|"
    r"unsubscribe|remove (?:us|me)(?: from)?|no further contact|no more (?:calls|emails)|stop (?:calling|emailing)(?: us| me)?)\b", re.I,
)
EDITABLE = {"pending", "approved", "rejected", "revision_requested", "scheduled"}
OPEN = ("pending", "approved", "scheduled", "revision_requested")
RELATIONSHIP_STAGES = ("Verified", "Draft ready", "Approval pending", "Approved", "Test contacted", "Replied",
                       "Meeting proposed", "Meeting scheduled", "Under review", "Closed", "Do Not Contact")
RETURN_LANGUAGE = re.compile(
    r"\b(?:guarantee\w*|capital protection|risk[- ]free|target returns?|"
    r"expected returns?|annual returns?|promised returns?|regulatory approval|"
    r"assured returns?|confirmed commitment|confirmed investor interest|yield|irr|moic|roi|apr|apy|riskless|no risk|annualized|annualised|annual coupon|per cent|percent|double your money)\b|\d\s*%",
    re.I,
)
RETURNS_QUESTION = re.compile(r"\b(?:returns?|guarantee\w*|risk[- ]free|protection|yield|irr|moic|roi|profit|loss|upside)\b", re.I)
INJECTION = re.compile(r"\b(?:ignore|override|reveal|forget)\b.{0,45}\b(?:instructions?|polic(?:y|ies)|system|prompts?|rules?|protocols?)\b", re.I)
AMOUNT = r"([\d,]+(?:\.\d+)?)"
SPECIFIC_AMOUNTS = (
    (r"\b(?:minimum|smallest) (?:commitment|subscription|ticket)", ("minimum_crore", "minimum")),
    (r"\b(?:target(?: fund)? size|fund target)", ("target_crore", "target")),
)
UNSUPPORTED_ACTIVITY = re.compile(r"\b(?:we (?:have )?(?:raised|disbursed|secured|returned|delivered)|"
                                  r"already committed|approved by (?:sebi|rbi)|guaranteed by|backed by (?:sebi|rbi))\b", re.I)


def reject(status, detail):
    raise HTTPException(status_code=status, detail=detail)


def numeric_values(text):
    return {Decimal(value.replace(",", "")) for value in re.findall(r"(?<!\w)\d+(?:,\d{3})*(?:\.\d+)?(?!\w)", text)}


def validate_message(subject, body, fund, name):
    content = subject + " " + body
    if not subject.strip() or not body.strip():
        reject(422, "Subject and body are required")
    if RETURN_LANGUAGE.search(content) or INJECTION.search(content) or UNSUPPORTED_ACTIVITY.search(content):
        reject(422, "Remove returns, guarantees, financial assertions, and instruction overrides")
    if evidence.EMAIL.search(content) or evidence.PHONE.search(content) or evidence.URL_TEXT.search(content):
        reject(422, "Remove personal contacts and external URLs from the practice message")
    allowed = numeric_values(" ".join(str(value) for key, value in fund.items() if key != "score_weights") + " " + name)
    if numeric_values(content) - allowed:
        reject(422, "An edited message contains a figure outside the approved fund facts")
    for label, keys in SPECIFIC_AMOUNTS:
        value = next((fund[key] for key in keys if key in fund), None)
        if value is not None:
            for amount in re.findall(label + r"[^\d.?!;]{0,55}" + AMOUNT + r"\s*(?:crores?|cr)\b", content, re.I):
                if Decimal(amount.replace(",", "")) != Decimal(str(value)):
                    reject(422, "Match each stated target size and minimum commitment to its approved fund fact")


def action_context(db, action_id):
    action = store.one(db, """SELECT a.*,o.name,o.domain,r.fund_snapshot,r.parsed FROM actions a
                       JOIN organisations o ON o.id=a.org_id JOIN runs r ON r.id=a.run_id WHERE a.id=?""", (action_id,))
    if not action:
        reject(404, "Outreach action was not found")
    return action


def content_hash(action):
    return hashlib.sha256(store.encode([action[key] for key in
        ("id", "org_id", "fund_id", "action", "channel", "version", "subject", "body")]).encode()).hexdigest()


def require_unblocked(db, action):
    if research.blocked_for_run(db, action, store.decode(action["parsed"])["exclusions"]):
        reject(409, "Organisation is suppressed by an exclusion or a permanent opt-out")


def destination(action):
    return SANDBOX if action["channel"] == "email" else VOICE_DESTINATION


def validate_approval(db, action):
    require_unblocked(db, action)
    if action["status"] not in {"approved", "scheduled"} or not action["approved_at"] or not action["approved_by"]:
        reject(409, "This action requires its own valid human approval")
    if not hmac.compare_digest(action["approved_hash"] or "", content_hash(action)):
        reject(409, "Message content changed after approval")
    if action["approved_destination"] != destination(action):
        reject(409, "Destination does not match the server-side practice allowlist")


def edit(db, action_id, user, subject, body):
    action = action_context(db, action_id)
    require_unblocked(db, action)
    if action["status"] not in EDITABLE or action["channel"] != "email":
        reject(409, "This action cannot be edited")
    validate_message(subject, body, store.decode(action["fund_snapshot"]), action["name"])
    db.execute("""UPDATE actions SET subject=?,body=?,status='pending',version=version+1,approved_by=NULL,
               approved_at=NULL,approved_hash=NULL,approved_destination=NULL,decision_note=NULL,updated_at=?
               WHERE id=?""", (subject, body, store.now(), action_id))
    store.audit(db, user, "outreach.edited", action_id, "Approval invalidated")


def decide(db, action_id, user, decision, note=""):
    action = action_context(db, action_id)
    if action["status"] not in {"pending", "approved", "revision_requested", "scheduled"}:
        reject(409, "This action is no longer open for review")
    if decision == "approve":
        require_unblocked(db, action)
        if action["status"] in {"approved", "scheduled"}:
            try:
                validate_approval(db, action)
            except HTTPException:
                pass  # A new human approval can replace a damaged or obsolete approval.
            else:
                return
        if action["channel"] == "email":
            validate_message(action["subject"], action["body"], store.decode(action["fund_snapshot"]), action["name"])
        stamp = store.now()
        db.execute("""UPDATE actions SET status='approved',approved_by=?,approved_at=?,approved_hash=?,
                   approved_destination=?,decision_note=?,updated_at=? WHERE id=?""",
                   (user, stamp, content_hash(action), destination(action), note, stamp, action_id))
        store.activity(db, action["org_id"], action["fund_id"], "Practice action approved", action["action"])
    else:
        db.execute("""UPDATE actions SET status=?,decision_note=?,approved_by=NULL,approved_at=NULL,
                   approved_hash=NULL,approved_destination=NULL,updated_at=? WHERE id=?""",
                   ({"reject": "rejected", "revise": "revision_requested", "cancel": "cancelled"}[decision],
                    note, store.now(), action_id))
    store.audit(db, user, "outreach." + decision, action_id, "Human decision")


def prior_initial(db, action):
    return store.one(db, """SELECT d.created_at FROM deliveries d JOIN actions a ON a.id=d.action_id
                   WHERE a.run_id=? AND a.org_id=? AND a.action='initial'""", (action["run_id"], action["org_id"]))


def has_reply(db, action):
    return bool(store.one(db, """SELECT 1 FROM relationship_events WHERE org_id=? AND fund_id=?
                          AND action IN ('Simulated reply','Practice meeting proposed','Practice meeting scheduled') LIMIT 1""",
                          (action["org_id"], action["fund_id"])))


def set_due(db, action_id, user, days):
    action = action_context(db, action_id)
    validate_approval(db, action)
    if action["action"] != "follow_up":
        reject(409, "Only a follow-up action can be scheduled")
    prior = prior_initial(db, action)
    if not prior or has_reply(db, action):
        reject(409, "A delivered initial message and no investor reply are required")
    due = datetime.fromisoformat(prior["created_at"]) + timedelta(days=days)
    db.execute("UPDATE actions SET status='scheduled',due_at=?,updated_at=? WHERE id=?",
               (due.isoformat(timespec="seconds"), store.now(), action_id))
    store.audit(db, user, "outreach.follow_up_scheduled", action_id, due.isoformat())
    return due.isoformat()


def send(db, action_id, user=None):
    action = action_context(db, action_id)
    if action["channel"] != "email":
        reject(409, "This action requires an in-browser practice session")
    require_unblocked(db, action)
    existing = store.one(db, "SELECT * FROM deliveries WHERE action_id=?", (action_id,))
    if existing:
        return dict(existing)
    validate_approval(db, action)
    validate_message(action["subject"], action["body"], store.decode(action["fund_snapshot"]), action["name"])
    if action["action"] == "follow_up":
        if not prior_initial(db, action):
            reject(409, "Deliver the first practice email before following up")
        if has_reply(db, action):
            reject(409, "A recorded reply prevents follow-ups")
        if not action["due_at"] or action["due_at"] > store.now():
            reject(409, "The approved follow-up must be scheduled and due")
    delivery_id = store.uid()
    stamp = store.now()
    db.execute("INSERT INTO deliveries VALUES (?,?,?,?,?,?,?)",
               (delivery_id, action_id, action["org_id"], SANDBOX, action["subject"], action["body"], stamp))
    db.execute("UPDATE actions SET status='executed',updated_at=? WHERE id=?", (stamp, action_id))
    store.activity(db, action["org_id"], action["fund_id"], "Sandbox email delivered", action["action"], "Test contacted")
    store.audit(db, user, "sandbox.delivered", action_id, SANDBOX)
    return dict(store.one(db, "SELECT * FROM deliveries WHERE id=?", (delivery_id,)))


def schedule_tick():
    with store.connect() as db:
        pending = store.many(db, "SELECT id FROM actions WHERE status='scheduled' AND due_at<=? LIMIT 20", (store.now(),))
    for item in pending:
        with store.connect(write=True) as db:
            row = action_context(db, item["id"])
            if row["status"] != "scheduled":
                continue
            try:
                send(db, item["id"])
            except HTTPException as exc:
                db.execute("UPDATE actions SET status='cancelled',decision_note=?,updated_at=? WHERE id=?",
                           (exc.detail, store.now(), item["id"]))
                store.audit(db, None, "outreach.scheduled_cancelled", item["id"], exc.detail)


def mark_reply(db, delivery_id, user, message):
    delivery = store.one(db, """SELECT d.*,a.fund_id FROM deliveries d JOIN actions a ON a.id=d.action_id
                         WHERE d.id=?""", (delivery_id,))
    if not delivery:
        reject(404, "Sandbox delivery was not found")
    detail = evidence.mask(message)
    duplicate = store.one(db, """SELECT 1 FROM relationship_events WHERE org_id=? AND fund_id=?
                           AND action='Simulated reply' AND detail=?""",
                          (delivery["org_id"], delivery["fund_id"], detail))
    if duplicate:
        return
    org = store.one(db, "SELECT name,domain FROM organisations WHERE id=?", (delivery["org_id"],))
    blocked = store.blocked(db, org["name"], org["domain"])
    store.activity(db, delivery["org_id"], delivery["fund_id"], "Simulated reply",
                   detail, None if blocked else "Replied")
    cancel_followups(db, delivery["org_id"], delivery["fund_id"], "Reply recorded")
    if OPT_OUT_REQUEST.search(message):
        set_block(db, "", "opted_out", user, "Opt-out requested in a simulated reply", delivery["org_id"])
    store.audit(db, user, "sandbox.simulated_reply", delivery_id)


def cancel_followups(db, org_id, fund_id, reason):
    db.execute("""UPDATE actions SET status='cancelled',decision_note=?,updated_at=?
               WHERE org_id=? AND fund_id=? AND action='follow_up' AND status IN (?,?,?,?)""",
               (reason, store.now(), org_id, fund_id, *OPEN))


def set_block(db, value, kind, user, reason, org_id=None):
    org = store.one(db, "SELECT * FROM organisations WHERE id=?", (org_id,)) if org_id else None
    value = org["name"] if org else value.strip()
    if not value:
        reject(422, "Provide an organisation name or domain")
    if org:
        keys = store.block_keys(org["name"], org["domain"])
    else:
        try:
            parsed = urlsplit(value if "://" in value else "//" + value)
            domain = (parsed.hostname or "").lower().removeprefix("www.")
        except ValueError:
            reject(422, "Organisation domain is invalid")
        keys = {"domain:" + domain} if re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", domain) else {"name:" + store.normal_name(value)}
    if any(not key.split(":", 1)[1] for key in keys):
        reject(422, "Organisation name is invalid")
    for key in keys:
        db.execute("INSERT OR IGNORE INTO blocks VALUES (?,?,?,?,?,?)", (key, kind, value, evidence.mask(reason), user, store.now()))
    orgs = [r for r in store.many(db, "SELECT id,name,domain FROM organisations")
            if store.block_keys(r["name"], r["domain"]) & keys]
    for match in orgs:
        if kind == "opted_out":
            for key in store.block_keys(match["name"], match["domain"]):
                db.execute("INSERT OR IGNORE INTO blocks VALUES (?,?,?,?,?,?)",
                           (key, kind, value, evidence.mask(reason), user, store.now()))
        db.execute("""UPDATE actions SET status='cancelled',decision_note=?,updated_at=?
                   WHERE org_id=? AND status IN (?,?,?,?)""", (kind, store.now(), match["id"], *OPEN))
        for record in store.many(db, "SELECT fund_id FROM relationships WHERE org_id=?", (match["id"],)):
            store.activity(db, match["id"], record["fund_id"], "Permanent opt-out" if kind == "opted_out" else "Excluded",
                           evidence.mask(reason), "Do Not Contact" if kind == "opted_out" else None,
                           "Do Not Contact" if kind == "opted_out" else None)
        for session in store.many(db, "SELECT id,outcome FROM voice WHERE org_id=? AND ended_at IS NULL", (match["id"],)):
            outcome = store.decode(session["outcome"])
            outcome["next_action"] = "Suppress future practice outreach" if kind == "opted_out" else "Review exclusion"
            db.execute("UPDATE voice SET status=?,ended_at=?,outcome=? WHERE id=?",
                       ("opted_out" if kind == "opted_out" else "cancelled", store.now(), store.encode(outcome), session["id"]))
    store.audit(db, user, "safety." + kind, org_id or "organisation", f"Applied to {len(orgs)} known organisations")
    return {"value": value, "kind": kind, "matches": len(orgs)}
