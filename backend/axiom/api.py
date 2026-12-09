"""Application REST endpoints and role checks."""
from collections import defaultdict
import csv
from datetime import UTC, date, datetime, timedelta
import hashlib
import io
import os
import secrets
from pathlib import Path
import re
from threading import Lock
import time
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, Response, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse
from starlette.concurrency import run_in_threadpool

from . import access, evidence, outreach, research, schemas as s, speech, store, voice

router = APIRouter(prefix="/api")
SESSION = "axiom_session"
LOGIN_ATTEMPTS = defaultdict(list)
LOGIN_LOCK = Lock()
IST = ZoneInfo("Asia/Kolkata")


def error(status, detail):
    raise HTTPException(status_code=status, detail=detail)


def token_hash(raw):
    return hashlib.sha256(raw.encode()).hexdigest()


def actor(request: Request):
    token = request.cookies.get(SESSION)
    if not token:
        error(401, "Sign in to continue")
    with store.connect() as db:
        member = store.one(db, """SELECT u.id,u.username,u.role FROM users u JOIN sessions s ON s.user_id=u.id
                           WHERE s.token=? AND s.expires>?""", (token_hash(token), store.now()))
    if not member or not store.role_password(member["role"]):
        error(401, "Sign in to continue")
    return dict(member)


def require(user, permission):
    if not access.allows(user, permission):
        error(403, "Your role does not have permission for this operation")
    return user


def permit(permission):
    def check(user=Depends(actor)):
        return require(user, permission)
    return check


@router.get("/auth/config")
def auth_config():
    return {"demo_mode": store.demo_mode(), "roles": store.ROLES}


@router.post("/auth/login")
def login(body: s.Login, request: Request, response: Response):
    client_ip = request.client.host if request.client else "unknown"
    current = time.monotonic()
    with LOGIN_LOCK:
        for key in list(LOGIN_ATTEMPTS):
            LOGIN_ATTEMPTS[key] = [stamp for stamp in LOGIN_ATTEMPTS[key] if current - stamp < 60]
            if not LOGIN_ATTEMPTS[key]:
                del LOGIN_ATTEMPTS[key]
        attempts = LOGIN_ATTEMPTS[client_ip]
        if len(attempts) >= 12:
            error(429, "Too many login attempts. Try again in a minute.")
        attempts.append(current)
    with store.connect() as db:
        member = store.one(db, "SELECT * FROM users WHERE username=?", (body.username.lower(),))
    valid = bool(member and store.role_password(member["role"])) and secrets.compare_digest(
        member["password"], store.password_hash(body.password, member["password"].split(".")[0]),
    )
    if not valid:
        error(401, "Username or password is incorrect")
    token = secrets.token_urlsafe(32)
    expires = (datetime.now(UTC) + timedelta(hours=12)).isoformat(timespec="seconds")
    with store.connect(write=True) as db:
        db.execute("DELETE FROM sessions WHERE expires<=?", (store.now(),))
        db.execute("INSERT INTO sessions VALUES (?,?,?)", (token_hash(token), member["id"], expires))
        store.audit(db, member["id"], "auth.login", member["id"])
    with LOGIN_LOCK:
        LOGIN_ATTEMPTS.pop(client_ip, None)
    response.set_cookie(SESSION, token, max_age=43200, path="/", httponly=True, samesite="strict",
                        secure=(request.url.scheme == "https" or os.getenv("AXIOM_COOKIE_SECURE", "").lower() == "true"))
    return access.profile({k: member[k] for k in ("id", "username", "role")})


@router.post("/auth/logout")
def logout(request: Request, response: Response, user=Depends(actor)):
    with store.connect(write=True) as db:
        db.execute("DELETE FROM sessions WHERE token=?", (token_hash(request.cookies[SESSION]),))
    response.delete_cookie(SESSION)
    return {"ok": True}


@router.get("/auth/me")
def me(user=Depends(actor)):
    return access.profile(user)


@router.get("/funds")
def funds(user=Depends(permit("fund.read"))):
    with store.connect() as db:
        return [store.unpack(row, "facts") for row in store.many(db, "SELECT * FROM funds ORDER BY created_at,id")]


def save_fund(body, user, fund_id=None):
    if body.minimum_crore > body.target_crore:
        error(422, "Minimum commitment cannot exceed the fund target")
    encoded = store.encode(body.model_dump())
    with store.connect(write=True) as db:
        if fund_id:
            cursor = db.execute("UPDATE funds SET name=?,facts=? WHERE id=?", (body.name, encoded, fund_id))
            if not cursor.rowcount:
                error(404, "Fund was not found")
        else:
            fund_id = store.uid()
            db.execute("INSERT INTO funds VALUES (?,?,?,?)", (fund_id, body.name, encoded, store.now()))
        store.audit(db, user["id"], "fund.saved", fund_id)
    return {"id": fund_id, "facts": body.model_dump()}


@router.post("/funds", status_code=201)
def create_fund(body: s.Fund, user=Depends(permit("fund.edit"))):
    return save_fund(body, user)


@router.patch("/funds/{fund_id}")
def update_fund(fund_id: str, body: s.Fund, user=Depends(permit("fund.edit"))):
    return save_fund(body, user, fund_id)


def current_facts(db, fund_id):
    fund = store.one(db, "SELECT facts FROM funds WHERE id=?", (fund_id,))
    if not fund:
        error(404, "Fund was not found")
    return store.decode(fund["facts"])


def parsed_brief(facts, body):
    from .brief import refine
    if facts["status"] != "Active":
        error(409, "Select an active fund for research")
    if body.categories and set(body.categories) - set(research.CATEGORY_TERMS):
        error(422, "One or more investor categories are invalid")
    if not re.search(r"[^\W\d_]{3,}", body.brief):
        error(422, "Describe the investor types or investment criteria in words")
    try:
        result = research.interpret(body.brief, facts["minimum_crore"], body.exclusions, body.target, body.scope, body.categories)
        result = refine(body.brief, result, research.CATEGORY_TERMS, body.scope, body.categories)
    except ValueError as exc:
        error(422, str(exc))
    if result["minimum_crore"] <= 0 or result["minimum_crore"] > facts["target_crore"]:
        error(422, "The brief's minimum commitment is outside the selected fund's target")
    return result


@router.post("/research/interpret")
def interpret(body: s.Brief, user=Depends(permit("research.run"))):
    with store.connect() as db:
        facts = current_facts(db, body.fund_id)
    return parsed_brief(facts, body)


@router.post("/research/runs", status_code=202)
def new_run(body: s.Brief, background_tasks: BackgroundTasks, user=Depends(permit("research.run"))):
    if store.uses_blob():
        recover_expired_runs()
    with store.connect() as db:
        facts = current_facts(db, body.fund_id)
    parsed = parsed_brief(facts, body)
    with store.connect(write=True) as db:
        if store.one(db, "SELECT 1 FROM runs WHERE status IN ('queued','running')"):
            error(409, "One research run is already active")
        if facts != current_facts(db, body.fund_id):
            error(409, "Fund facts changed during interpretation. Review and retry.")
        run_id = research.queue(db, body.fund_id, user["id"], body.brief, parsed)
    return dispatch_research(run_id, background_tasks)


def dispatch_research(run_id, background_tasks):
    if store.uses_blob() or os.getenv("VERCEL_ENV") == "preview":
        # ASGI keeps the invocation open for this task after the response body is sent.
        background_tasks.add_task(research.run_workflow, run_id)
    else:
        research.EXECUTOR.submit(research.run_workflow, run_id)
    return {"id": run_id}


def run_result(row):
    result = store.unpack(row, "parsed", "counts")
    result.pop("fund_snapshot", None)
    return result


@router.get("/research/runs")
def runs(fund_id: str = "arcadia", user=Depends(permit("research.read"))):
    with store.connect() as db:
        return [run_result(r) for r in store.many(db, "SELECT * FROM runs WHERE fund_id=? ORDER BY created_at DESC,id DESC LIMIT 30", (fund_id,))]


@router.get("/research/runs/{run_id}")
def get_run(run_id: str, user=Depends(permit("research.read"))):
    with store.connect() as db:
        run = store.one(db, "SELECT * FROM runs WHERE id=?", (run_id,))
        if not run:
            error(404, "Research run was not found")
        data = run_result(run)
        data["can_resume"] = (not run["cancel"] and run["status"] in {"failed", "interrupted"} and
                              bool(store.one(db,"SELECT 1 FROM research_checkpoints WHERE run_id=? AND resumes<2",(run_id,))))
        data["events"] = store.many(db, "SELECT stage,detail,created_at FROM run_events WHERE run_id=? ORDER BY id", (run_id,))
        return data


@router.post("/research/runs/{run_id}/resume", status_code=202)
def resume_run(run_id: str, background_tasks: BackgroundTasks, user=Depends(permit("research.run"))):
    if store.uses_blob():
        recover_expired_runs()
    with store.connect(write=True) as db:
        run = store.one(db, "SELECT user_id,status,cancel FROM runs WHERE id=?", (run_id,))
        if not run:
            error(404, "Research run was not found")
        if run["user_id"] != user["id"] and not access.allows(user, "research.cancel_any"):
            error(403, "Only the run owner or a manager can resume")
        if run["cancel"] or run["status"] not in {"interrupted", "failed"}:
            error(409, "Only interrupted or failed acquisitions can resume")
        if store.one(db, "SELECT 1 FROM runs WHERE status IN ('queued','running')"):
            error(409, "A research run is already active")
        changed = db.execute("UPDATE research_checkpoints SET resumes=resumes+1 WHERE run_id=? AND resumes<2", (run_id,))
        if not changed.rowcount:
            error(409, "No resumable checkpoint or recovery budget remains")
        db.execute("UPDATE runs SET status='queued',stage='Resuming',finished_at=NULL WHERE id=?", (run_id,))
        db.execute("INSERT INTO run_events(run_id,stage,detail,created_at) VALUES (?,?,?,?)",
                   (run_id,"Resuming","Requested recovery from the saved acquisition checkpoint.",store.now()))
        store.audit(db,user["id"],"research.resumed",run_id)
    return dispatch_research(run_id, background_tasks)


@router.post("/research/runs/{run_id}/cancel")
def cancel_run(run_id: str, user=Depends(permit("research.run"))):
    with store.connect(write=True) as db:
        run = store.one(db, "SELECT * FROM runs WHERE id=?", (run_id,))
        if not run or run["status"] not in {"queued", "running"}:
            error(409, "This research run is no longer active")
        if run["user_id"] != user["id"] and not access.allows(user, "research.cancel_any"):
            error(403, "Only the run owner or a manager can cancel")
        db.execute("UPDATE runs SET cancel=1 WHERE id=?", (run_id,))
        store.audit(db, user["id"], "research.cancellation_requested", run_id)
    return {"ok": True}


def resolve_run(db, run_id, fund_id):
    if run_id:
        if not store.one(db, "SELECT 1 FROM runs WHERE id=? AND fund_id=?", (run_id, fund_id)):
            error(404, "Research run was not found for the selected fund")
        return run_id
    row = store.one(db, """SELECT id FROM runs WHERE fund_id=? AND status IN ('completed','partial')
                    ORDER BY EXISTS(SELECT 1 FROM rankings WHERE run_id=runs.id) DESC,created_at DESC,id DESC LIMIT 1""",
                    (fund_id,))
    return row["id"] if row else ""


def investor_rows(db, run_id, ranked, q="", category=""):
    rows = store.many(db, """SELECT o.*,r.run_id,r.score,r.position,r.eligibility,r.breakdown,r.missing,r.explanation,r.strategy,
        CASE WHEN EXISTS(SELECT 1 FROM claims c WHERE c.run_id=r.run_id AND c.org_id=r.org_id AND c.type='Registry listing')
             THEN 'Regulator listed'
             WHEN EXISTS(SELECT 1 FROM claims c WHERE c.run_id=r.run_id AND c.org_id=r.org_id AND c.type='Operating presence')
             THEN 'Official operating presence'
             ELSE 'Operating status unverified' END AS activity_status
        FROM rankings r JOIN organisations o ON o.id=r.org_id WHERE r.run_id=? AND (?=0 OR r.position IS NOT NULL)
        AND (?='' OR o.category=?) AND (o.name LIKE ? OR o.category LIKE ?)
        ORDER BY r.position IS NULL,r.position,r.score DESC,o.name LIMIT 150""",
        (run_id, ranked, category, category, f"%{q}%", f"%{q}%"))
    results = []
    for row in rows:
        item = store.unpack(row, "breakdown", "missing", "strategy")
        item["block"] = store.blocked(db, item["name"], item["domain"])
        if ranked and item["block"]:
            continue
        results.append(item)
    return results


@router.get("/investors")
def investors(run_id: str = "", fund_id: str = "arcadia", q: str = Query("", max_length=120), category: str = "",
              ranked: bool = False, user=Depends(permit("investor.read"))):
    with store.connect() as db:
        selected = resolve_run(db, run_id, fund_id)
        return {"run_id": selected, "items": investor_rows(db, selected, ranked, q, category),
                "categories": list(research.CATEGORY_TERMS)}


@router.get("/investors/{org_id}/evidence")
def investor_evidence(org_id: str, run_id: str, user=Depends(permit("investor.read"))):
    with store.connect() as db:
        return store.many(db, "SELECT * FROM claims WHERE org_id=? AND run_id=? ORDER BY id", (org_id, run_id))


def static_safe_csv(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


@router.get("/research/runs/{run_id}/export")
def export_run(run_id: str, format: Literal["csv", "json"] = "csv", user=Depends(permit("research.export"))):
    with store.connect() as db:
        run = store.one(db, "SELECT * FROM runs WHERE id=?", (run_id,))
        if not run:
            error(404, "Research run was not found")
        items = investor_rows(db, run_id, False)
        by_org = defaultdict(list)
        for claim in store.many(db, "SELECT * FROM claims WHERE run_id=? ORDER BY id", (run_id,)):
            by_org[claim["org_id"]].append(claim)
        drafts = store.many(db, """SELECT org_id,action,subject,body,status FROM actions WHERE run_id=?
                            AND channel='email' ORDER BY action""", (run_id,)) if access.allows(user, "outreach.read") else []
        data = [{"organisation": item, "claims": by_org[item["id"]],
                 "drafts": [d for d in drafts if d["org_id"] == item["id"]]} for item in items]
    disposition = {"Content-Disposition": f'attachment; filename="axiom-research-{run_id}.{format}"'}
    if format == "json":
        return Response(store.encode({"run": run_result(run), "investors": data}), media_type="application/json", headers=disposition)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Organisation", "Category", "Activity assessment", "Position", "Score", "Eligibility", "Reason", "Recommended channel",
                     "Claim type", "Claim value", "Source URL", "Source title", "Source excerpt", "Retrieved UTC", "Evidence status"])
    for entry in data:
        item = entry["organisation"]
        for claim in entry["claims"]:
            writer.writerow(map(static_safe_csv, [item["name"], item["category"], item["activity_status"], item["position"], item["score"],
                item["eligibility"], item["explanation"], item["strategy"]["channel"], claim["type"], claim["value"],
                claim["url"], claim["title"], claim["excerpt"], claim["retrieved_at"], claim["status"]]))
    return PlainTextResponse(output.getvalue(), media_type="text/csv", headers=disposition)


@router.get("/outreach/actions")
def actions(fund_id: str = "arcadia", run_id: str = "", user=Depends(permit("outreach.read"))):
    with store.connect() as db:
        rows = store.many(db, """SELECT a.id,a.org_id,a.run_id,a.action,a.channel,a.subject,a.body,a.status,a.version,
                         a.approved_by,a.approved_at,a.approved_destination,a.due_at,a.decision_note,a.created_at,
                         o.name,o.domain,o.category,r.position,r.strategy
                         FROM actions a JOIN organisations o ON o.id=a.org_id
                         LEFT JOIN rankings r ON r.run_id=a.run_id AND r.org_id=a.org_id
                         WHERE a.fund_id=? AND (?='' OR a.run_id=?) ORDER BY a.created_at DESC,
                         r.position IS NULL,r.position,a.action LIMIT 180""", (fund_id, run_id, run_id))
        return [dict(store.unpack(row, "strategy"), block=store.blocked(db, row["name"], row["domain"])) for row in rows]


@router.patch("/outreach/actions/{action_id}")
def edit_action(action_id: str, body: s.DraftEdit, user=Depends(permit("outreach.edit"))):
    with store.connect(write=True) as db:
        outreach.edit(db, action_id, user["id"], body.subject, body.body)
    return {"ok": True}


@router.post("/approvals/{action_id}/{decision}")
def approval(action_id: str, decision: Literal["approve", "reject", "revise", "cancel"], body: s.Decision,
             user=Depends(permit("outreach.approve"))):
    with store.connect(write=True) as db:
        outreach.decide(db, action_id, user["id"], decision, evidence.mask(body.note))
    return {"ok": True}


@router.post("/sandbox/email/{action_id}/execute")
def execute(action_id: str, user=Depends(permit("outreach.execute"))):
    with store.connect(write=True) as db:
        return outreach.send(db, action_id, user["id"])


@router.post("/outreach/actions/{action_id}/schedule")
def schedule(action_id: str, body: s.Schedule, user=Depends(permit("outreach.execute"))):
    with store.connect(write=True) as db:
        due = outreach.set_due(db, action_id, user["id"], body.days)
    if store.uses_blob() and due <= store.now():
        outreach.schedule_tick()
    return {"due_at": due}


def recover_expired_runs():
    deadline = (datetime.now(UTC) - timedelta(minutes=6)).isoformat(timespec="seconds")
    store.recover_interrupted_runs(older_than=deadline)


@router.get("/system/maintenance", include_in_schema=False)
def maintenance(request: Request):
    secret = os.getenv("CRON_SECRET")
    if not store.uses_blob() or not secret or not secrets.compare_digest(
        request.headers.get("authorization", ""), f"Bearer {secret}",
    ):
        error(401, "Unauthorized")
    store.ensure_blob_ready()
    recover_expired_runs()
    outreach.schedule_tick()
    return {"ok": True}


@router.get("/sandbox/inbox")
def inbox(fund_id: str = "arcadia", user=Depends(permit("outreach.read"))):
    with store.connect() as db:
        return store.many(db, """SELECT d.*,o.name,a.action FROM deliveries d JOIN organisations o ON o.id=d.org_id
                          JOIN actions a ON a.id=d.action_id WHERE a.fund_id=? ORDER BY d.created_at DESC LIMIT 100""", (fund_id,))


@router.post("/sandbox/inbox/{delivery_id}/reply")
def reply(delivery_id: str, body: s.Reply, user=Depends(permit("outreach.execute"))):
    with store.connect(write=True) as db:
        outreach.mark_reply(db, delivery_id, user["id"], body.message)
    return {"ok": True}


@router.get("/safety/blocks")
def blocks(user=Depends(permit("audit.read"))):
    with store.connect() as db:
        return store.many(db, "SELECT DISTINCT kind,value,reason,created_at FROM blocks ORDER BY created_at DESC LIMIT 200")


@router.post("/safety/{kind}")
def safety(kind: Literal["excluded", "opted_out"], body: s.Block, user=Depends(actor)):
    require(user, "safety.exclude" if kind == "excluded" else "safety.opt_out")
    with store.connect(write=True) as db:
        if body.org_id and not store.one(db, "SELECT 1 FROM organisations WHERE id=?", (body.org_id,)):
            error(404, "Organisation was not found")
        return outreach.set_block(db, body.value, kind, user["id"], body.reason, body.org_id)


@router.post("/voice/requests")
def voice_request(body: s.VoiceRequest, user=Depends(permit("voice.execute"))):
    with store.connect(write=True) as db:
        return {"id": voice.prepare(db, body.run_id, body.org_id, user["id"])}


@router.get("/voice/sessions")
def sessions(fund_id: str = "arcadia", user=Depends(permit("voice.read"))):
    with store.connect() as db:
        return [store.unpack(r, "outcome") for r in store.many(db, """SELECT v.id,v.action_id,v.status,v.consent,v.outcome,
            v.created_at,v.ended_at,o.name AS organisation FROM voice v JOIN organisations o ON o.id=v.org_id
            WHERE v.fund_id=? ORDER BY v.created_at DESC LIMIT 50""", (fund_id,))]


@router.post("/voice/sessions")
def start_voice(body: s.VoiceStart, user=Depends(permit("voice.execute"))):
    with store.connect(write=True) as db:
        return voice.start(db, body.action_id, user["id"])


@router.get("/voice/sessions/{session_id}")
def get_voice(session_id: str, user=Depends(permit("voice.read"))):
    with store.connect() as db:
        return voice.retrieve(db, session_id)


@router.post("/voice/sessions/{session_id}/turn")
def voice_turn(session_id: str, body: s.VoiceTurn, user=Depends(permit("voice.execute"))):
    normalised = body.text.strip().replace("’", "'")
    with store.connect() as db:
        session = voice.retrieve(db, session_id)
        expected = len(session["transcript"])
        if body.expected_entries is not None and expected != body.expected_entries and not any(voice.privacy_requests(normalised)):
            error(409, "The transcript changed. Refresh before continuing.")
        allowed = voice.model_turn_allowed(session, normalised)
        if allowed:
            outreach.require_unblocked(db, outreach.action_context(db, session["action_id"]))
    interpretation = voice.voice_agent.interpret(evidence.mask(normalised), session["outcome"]) if allowed else None
    with store.connect(write=True) as db:
        return voice.turn(db, session_id, user["id"], normalised, expected, interpretation)


@router.post("/voice/sessions/{session_id}/end")
def end_voice(session_id: str, user=Depends(permit("voice.execute"))):
    with store.connect(write=True) as db:
        return voice.end(db, session_id, user["id"])


@router.get("/voice/sessions/{session_id}/transcript")
def download_voice(session_id: str, user=Depends(permit("voice.read"))):
    with store.connect() as db:
        session = voice.retrieve(db, session_id)
    return PlainTextResponse(voice.transcript_markdown(session), media_type="text/markdown",
                             headers={"Content-Disposition": f'attachment; filename="axiom-practice-{session_id}.md"'})


@router.get("/voice/capabilities")
def speech_config(user=Depends(permit("voice.read"))):
    return {"local_transcription": speech.available(), "hosted_provider": speech.hosted_provider()}


@router.post("/voice/sessions/{session_id}/audio-consent")
def voice_audio_consent(session_id: str, body: s.VoiceAudioConsent, user=Depends(permit("voice.execute"))):
    with store.connect(write=True) as db:
        return voice.change_audio_consent(db, session_id, user["id"], body.allowed)


@router.get("/voice/sessions/{session_id}/speech/{entry_index}")
def speak(session_id: str, entry_index: int, user=Depends(permit("voice.read"))):
    with store.connect() as db:
        session = voice.retrieve(db, session_id)
    transcript = session["transcript"]
    if not 0 <= entry_index < len(transcript) or transcript[entry_index]["speaker"] != "Assistant":
        error(404, "Assistant line was not found")
    audio = speech.synthesise(transcript[entry_index]["text"])
    if audio is None:
        error(503, "Use browser audio output for this installation")
    return Response(audio, media_type="audio/wav")


def recheck_hosted_audio(db, session_id, original):
    current = voice.audio_session(db, session_id, hosted=True)
    if current["outcome"]["audio_consent_id"] != original["outcome"]["audio_consent_id"]:
        error(409, "Audio consent changed while this request was being processed")


@router.post("/voice/sessions/{session_id}/speech/{entry_index}")
def speak_hosted(session_id: str, entry_index: int, user=Depends(permit("voice.execute"))):
    with store.connect() as db:
        session = voice.audio_session(db, session_id, hosted=True)
    transcript = session["transcript"]
    if not 0 <= entry_index < len(transcript) or transcript[entry_index]["speaker"] != "Assistant":
        error(404, "Assistant line was not found")
    audio = speech.synthesise_hosted(transcript[entry_index]["text"])
    with store.connect() as db:
        recheck_hosted_audio(db, session_id, session)
    return Response(audio, media_type="audio/wav", headers={"Cache-Control": "no-store"})


@router.post("/voice/sessions/{session_id}/transcribe")
async def transcribe(session_id: str, audio: UploadFile, mode: Literal["local", "gemini"] = "local",
                     user=Depends(permit("voice.execute"))):
    hosted = mode == "gemini"
    with store.connect() as db:
        session = voice.audio_session(db, session_id, hosted)
    raw = await audio.read(2_000_001)
    decoder = speech.transcribe_hosted if hosted else speech.transcribe
    text = await run_in_threadpool(decoder, raw, audio.content_type)
    with store.connect() as db:
        if hosted:
            recheck_hosted_audio(db, session_id, session)
        else:
            voice.audio_session(db, session_id)
    return {"text": evidence.mask(text)}


def relationship_rows(db, fund_id, q, stage, category, channel, engagement):
    if not engagement:
        if channel:
            error(403, "This account cannot filter practice communications")
        return store.many(db, """SELECT r.org_id,r.fund_id,'Verified' AS stage,'Unknown' AS interest,
                '' AS notes,'' AS owner,'' AS next_action,MAX(e.created_at) AS updated_at,o.name,o.category,o.kind,o.website
                FROM relationships r JOIN organisations o ON o.id=r.org_id JOIN relationship_events e
                ON e.org_id=r.org_id AND e.fund_id=r.fund_id AND e.provenance='live'
                WHERE r.fund_id=? AND o.name LIKE ? AND ? IN ('','Verified') AND (?='' OR o.category=?)
                GROUP BY r.org_id,r.fund_id ORDER BY updated_at DESC,o.name LIMIT 150""",
                          (fund_id, f"%{q}%", stage, category, category))
    rows = store.many(db, """SELECT r.*,o.name,o.category,o.kind,o.website,
            (SELECT v.outcome FROM voice v WHERE v.org_id=r.org_id AND v.fund_id=r.fund_id AND v.consent=1
             AND v.ended_at IS NOT NULL ORDER BY v.ended_at DESC,v.rowid DESC LIMIT 1) AS last_voice,
            (SELECT c.url FROM claims c JOIN runs u ON u.id=c.run_id WHERE c.org_id=r.org_id AND u.fund_id=r.fund_id
             AND c.type='Contact route' AND c.status IN ('verified','supported') ORDER BY c.id DESC LIMIT 1) AS contact_route,
            (SELECT MAX(e.created_at) FROM relationship_events e WHERE e.fund_id=r.fund_id AND e.org_id=r.org_id
             AND e.action IN ('Sandbox email delivered','Simulated reply','Practice voice session ended')) AS last_interaction,
            (SELECT e.detail FROM relationship_events e WHERE e.fund_id=r.fund_id AND e.org_id=r.org_id
             AND e.action='Practice voice session ended' ORDER BY e.id DESC LIMIT 1) AS call_summary,
            (SELECT MIN(a.due_at) FROM actions a WHERE a.fund_id=r.fund_id AND a.org_id=r.org_id
             AND a.status='scheduled' AND a.action='follow_up') AS follow_up_due,
            (SELECT a.status FROM actions a WHERE a.fund_id=r.fund_id AND a.org_id=r.org_id
             AND (?='' OR a.channel=?) ORDER BY a.updated_at DESC,a.rowid DESC LIMIT 1) AS latest_action_status
            FROM relationships r
            JOIN organisations o ON o.id=r.org_id WHERE r.fund_id=? AND o.name LIKE ? AND (?='' OR r.stage=?)
            AND (?='' OR o.category=?) AND (?='' OR EXISTS (SELECT 1 FROM actions a
              WHERE a.fund_id=r.fund_id AND a.org_id=r.org_id AND a.channel=?))
            ORDER BY r.updated_at DESC,o.name LIMIT 150""",
                      (channel, channel, fund_id, f"%{q}%", stage, stage, category, category, channel, channel))

    for row in rows:
        outcome = store.decode(row.pop("last_voice") or "{}")
        row.update(reported_capacity=outcome.get("commitment"), reported_timeline=outcome.get("timeline"),
                   decision_role=outcome.get("decision_role"), meeting_intent=bool(outcome.get("meeting")))
    return rows


@router.get("/relationships")
def relationships(fund_id: str = "arcadia", q: str = Query("", max_length=120), stage: str = "",
                  category: str = "", channel: Literal["", "email", "voice"] = "",
                  user=Depends(permit("relationship.read"))):
    with store.connect() as db:
        return relationship_rows(db, fund_id, q, stage, category, channel, access.allows(user, "outreach.read"))


@router.get("/relationships/export")
def export_relationships(fund_id: str = "arcadia", q: str = Query("", max_length=120), stage: str = "",
                         category: str = "", channel: Literal["", "email", "voice"] = "",
                         user=Depends(permit("outreach.read"))):
    with store.connect() as db:
        rows = relationship_rows(db, fund_id, q, stage, category, channel, True)
    columns = {
        "name": "Organisation", "fund_id": "Fund", "category": "Investor category", "kind": "Prospect role",
        "contact_route": "Published contact route", "reported_capacity": "Participant-reported capacity",
        "reported_timeline": "Participant-reported timeline", "decision_role": "Reported decision-maker role",
        "meeting_intent": "Practice meeting intent", "stage": "Stage", "interest": "Practice interest", "owner": "Owner", "last_interaction": "Last practice interaction UTC",
        "latest_action_status": "Latest practice action", "call_summary": "Consented practice call summary",
        "next_action": "Next action", "follow_up_due": "Scheduled follow-up UTC", "updated_at": "Record updated UTC",
    }
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(columns.values())
    for row in rows:
        writer.writerow(static_safe_csv(row[key]) for key in columns)
    return PlainTextResponse(output.getvalue(), media_type="text/csv",
                             headers={"Content-Disposition": 'attachment; filename="axiom-outreach-tracker.csv"'})


@router.get("/relationships/{org_id}/history")
def relationship_history(org_id: str, fund_id: str = "arcadia", user=Depends(permit("relationship.read"))):
    with store.connect() as db:
        return store.many(db, """SELECT * FROM relationship_events WHERE org_id=? AND fund_id=?
                          AND (? OR provenance='live') ORDER BY id DESC LIMIT 100""",
                          (org_id, fund_id, access.allows(user, "outreach.read")))


@router.patch("/relationships/{org_id}")
def edit_relationship(org_id: str, body: s.Relationship, fund_id: str = "arcadia", user=Depends(permit("relationship.edit"))):
    if body.stage and body.stage not in outreach.RELATIONSHIP_STAGES:
        error(422, "Relationship stage is invalid")
    with store.connect(write=True) as db:
        row = store.one(db, "SELECT * FROM relationships WHERE org_id=? AND fund_id=?", (org_id, fund_id))
        if not row:
            error(404, "Relationship was not found")
        if body.stage == "Do Not Contact":
            outreach.set_block(db, "", "opted_out", user["id"], "Marked Do Not Contact in the relationship tracker", org_id)
        elif row["stage"] == "Do Not Contact" and body.stage:
            error(409, "An opted-out organisation cannot be reactivated")
        elif body.stage or body.interest:
            stage = body.stage
            event = "Practice meeting scheduled" if stage == "Meeting scheduled" else "Relationship updated"
            store.activity(db, org_id, fund_id, event, stage or body.interest, stage, body.interest)
            if stage in {"Replied", "Meeting proposed", "Meeting scheduled", "Closed"}:
                outreach.cancel_followups(db, org_id, fund_id, f"Relationship moved to {stage}")
                if stage in {"Replied", "Meeting proposed"}:
                    store.activity(db, org_id, fund_id,
                                   "Simulated reply" if stage == "Replied" else "Practice meeting proposed",
                                   "Manually recorded as practice activity.")
        db.execute("""UPDATE relationships SET notes=COALESCE(?,notes),owner=COALESCE(?,owner),
                   next_action=COALESCE(?,next_action),updated_at=? WHERE org_id=? AND fund_id=?""",
                   (evidence.mask(body.notes) if body.notes is not None else None,
                    evidence.mask(body.owner) if body.owner is not None else None,
                    evidence.mask(body.next_action) if body.next_action is not None else None,
                    store.now(), org_id, fund_id))
        store.audit(db, user["id"], "relationship.updated", org_id)
    return {"ok": True}


@router.get("/operations/team")
def employees(q: str = Query("", max_length=100), department: str = "", user=Depends(permit("team.read"))):
    today = datetime.now(IST).date().isoformat()
    pattern = f"%{q}%"
    scoped = access.allows(user, "team.all"), *access.FUND_TEAM
    filters = (pattern, pattern, department, department, *scoped)
    with store.connect() as db:
        staff = store.many(db, """SELECT e.*,COUNT(CASE WHEN t.status<>'Done' THEN 1 END) AS open,
                          COUNT(CASE WHEN t.status='Done' THEN 1 END) AS completed,
                          COUNT(CASE WHEN t.status<>'Done' AND t.due_at<? THEN 1 END) AS overdue
                          FROM employees e LEFT JOIN tasks t ON t.employee_id=e.id
                          WHERE (e.name LIKE ? OR e.role LIKE ?) AND (?='' OR e.department=?)
                          AND (? OR e.department IN (?,?))
                          GROUP BY e.id ORDER BY e.name""", (today, *filters))
        tasks = store.many(db, """SELECT t.*,e.name FROM tasks t JOIN employees e ON e.id=t.employee_id
                             WHERE (e.name LIKE ? OR e.role LIKE ?) AND (?='' OR e.department=?)
                             AND (? OR e.department IN (?,?))
                             ORDER BY t.status='Done',t.due_at,t.title LIMIT 150""", filters)
        departments = [r["department"] for r in store.many(db, """SELECT DISTINCT department FROM employees
                       WHERE ? OR department IN (?,?) ORDER BY department""", scoped)]
    return {"staff": staff, "tasks": tasks, "departments": departments, "provenance": "synthetic"}


@router.post("/operations/tasks", status_code=201)
def create_task(body: s.Task, user=Depends(permit("team.edit"))):
    with store.connect(write=True) as db:
        if not store.one(db, "SELECT 1 FROM employees WHERE id=?", (body.employee_id,)):
            error(404, "Employee was not found")
        task_id = store.uid()
        db.execute("INSERT INTO tasks VALUES (?,?,?,?,?,?,?,NULL)", (task_id, body.employee_id, evidence.mask(body.title),
                   body.priority, "Open", body.due.isoformat(), datetime.now(IST).date().isoformat()))
        store.audit(db, user["id"], "task.created", task_id)
    return {"id": task_id}


@router.patch("/operations/tasks/{task_id}")
def update_task(task_id: str, body: s.TaskUpdate, user=Depends(permit("team.edit"))):
    completion = datetime.now(IST).date().isoformat() if body.status == "Done" else None
    with store.connect(write=True) as db:
        changed = db.execute("""UPDATE tasks SET completed_at=CASE WHEN status=? THEN completed_at ELSE ? END,
                             status=? WHERE id=?""", (body.status, completion, body.status, task_id))
        if not changed.rowcount:
            error(404, "Task was not found")
        store.audit(db, user["id"], "task.updated", task_id, body.status)
    return {"ok": True}


def month_start(today, periods):
    offset = today.year * 12 + today.month - periods
    year, month = divmod(offset, 12)
    return date(year, month + 1, 1)


@router.get("/workspace/activity")
def workspace_activity(fund_id: str = "arcadia", user=Depends(permit("fund.read"))):
    status = {}
    with store.connect() as db:
        if access.allows(user, "analytics.live"):
            run_id = resolve_run(db, "", fund_id)
            status["ranked"] = len(investor_rows(db, run_id, True))
        recent = []
        if access.allows(user, "outreach.read"):
            for label, query in (
                ("approvals", "SELECT COUNT(*) n FROM actions WHERE fund_id=? AND status IN ('pending','revision_requested')"),
                ("relationships", "SELECT COUNT(*) n FROM relationships WHERE fund_id=?"),
                ("outreach", "SELECT COUNT(*) n FROM actions WHERE fund_id=? AND status='executed'"),
                ("follow_ups", "SELECT COUNT(*) n FROM actions WHERE fund_id=? AND status='scheduled'"),
            ):
                status[label] = store.one(db, query, (fund_id,))["n"]
            recent = store.many(db, """SELECT r.action,r.detail,r.created_at,r.provenance,o.name FROM relationship_events r
                    JOIN organisations o ON o.id=r.org_id WHERE r.fund_id=? AND r.provenance='practice'
                    ORDER BY r.created_at DESC,r.id DESC LIMIT 5""", (fund_id,))
    return {"status": status, "recent": recent}


@router.get("/analytics/overview")
def analytics(fund_id: str = "arcadia", months: int = Query(6, ge=1, le=12), start: date | None = None,
              end: date | None = None, department: str = "", employee: str = "",
              provenance: Literal["synthetic", "live", "practice"] | None = None,
              category: str = "", channel: str = "", user=Depends(permit("workspace"))):
    provenance = provenance or access.analytics_sources(user)[0]
    require(user, f"analytics.{provenance}")
    team_only = not access.allows(user, "fund.read")
    if team_only:
        fund_id = "arcadia"  # The seeded synthetic history uses this internal key.

    today = datetime.now(IST).date()
    if (start is None) != (end is None):
        error(422, "Choose both a start date and an end date")
    start, end = start or month_start(today, months), end or today
    if start > end or (end - start).days > 730 or start.year < 1900 or end.year >= 9999:
        error(422, "Choose chronological dates covering at most two years within the supported calendar")
    lower = datetime.combine(start, datetime.min.time(), IST).astimezone(UTC).isoformat(timespec="seconds")
    upper = datetime.combine(end + timedelta(days=1), datetime.min.time(), IST).astimezone(UTC).isoformat(timespec="seconds")
    chart = defaultdict(int)
    cursor = date(start.year, start.month, 1)
    while cursor <= end:
        chart[cursor.strftime("%Y-%m")] = 0
        cursor = month_start(cursor, 0)
    with store.connect() as db:
        if team_only:
            filters = {"scope": "Fictional team operations"}
        else:
            fund = store.one(db, "SELECT name FROM funds WHERE id=?", (fund_id,))
            if not fund:
                error(404, "The selected fund was not found")
            filters = {"fund": fund["name"]}
        if provenance == "synthetic":
            available = bool(store.one(db, "SELECT 1 FROM history WHERE fund_id=? LIMIT 1", (fund_id,)))
            if department:
                filters["department"] = department
            if employee:
                person = store.one(db, "SELECT name,department FROM employees WHERE id=?", (employee,))
                if not person or (department and person["department"] != department):
                    error(422, "Choose an employee in the selected department")
                filters["employee"] = person["name"]
            rows = store.many(db, """SELECT substr(date,1,7) period,event,SUM(value) total FROM history
                WHERE date BETWEEN ? AND ? AND fund_id=? AND (?='' OR department=?) AND (?='' OR employee_id=?)
                GROUP BY period,event""", (start.isoformat(), end.isoformat(), fund_id, department, department, employee, employee))
            totals = {"reviewed": 0, "tasks_completed": 0}
            for row in rows:
                totals[row["event"]] = totals.get(row["event"], 0) + row["total"]
                if row["event"] == "reviewed":
                    chart[row["period"]] = row["total"]
            subtotals = totals if available else {key: None for key in totals}
            metric = "Organisation reviews"
        else:
            available = provenance == "practice" or bool(store.one(db, "SELECT 1 FROM relationship_events "
                "WHERE fund_id=? AND provenance='live' LIMIT 1", (fund_id,)))
            if category:
                filters["category"] = category
            if channel in {"email", "voice"} and provenance == "practice":
                filters["channel"] = channel
            else:
                channel = ""
            events = store.many(db, """SELECT e.action,e.detail,e.created_at,e.org_id FROM relationship_events e
                JOIN organisations o ON o.id=e.org_id WHERE e.fund_id=? AND e.provenance=? AND e.created_at>=?
                AND e.created_at<? AND (?='' OR o.category=?)""", (fund_id, provenance, lower, upper, category, category))
            contacted, replied, meetings = set(), set(), set()
            activity = defaultdict(int)
            for event in events:
                action, detail = event["action"], event["detail"]
                if channel == "email" and not (action == "Sandbox email delivered" or
                        (action == "Simulated reply" and detail != "Manually recorded as practice activity.")):
                    continue
                if channel == "voice" and not (action == "Practice voice session ended" or
                        (action == "Practice meeting proposed" and detail == "Participant requested human follow-up.")):
                    continue
                local_month = datetime.fromisoformat(event["created_at"]).astimezone(IST).strftime("%Y-%m")
                chart[local_month] += 1
                activity[action] += 1
                if action in {"Sandbox email delivered", "Practice voice session ended"}:
                    contacted.add(event["org_id"])
                if action == "Simulated reply":
                    replied.add(event["org_id"])
                if action == "Practice meeting scheduled":
                    meetings.add(event["org_id"])
            event_count = sum(activity.values())
            if provenance == "live":
                subtotals = {"events": event_count if available else None,
                             "organisations_verified": len({event["org_id"] for event in events}) if available else None}
                metric = "Live verification events"
            else:
                subtotals = {"events": event_count, "organisations_contacted": len(contacted),
                             "response_rate": round(100 * len(replied & contacted) / len(contacted), 1)
                             if contacted and channel != "voice" else None,
                             "meeting_rate": round(100 * len(meetings & contacted) / len(contacted), 1)
                             if contacted and not channel else None}
                metric = "Practice relationship events"
    return {"series": [{"period": k, "value": v} for k, v in sorted(chart.items())],
            "metric": metric, "provenance": provenance, "start": start, "end": end, "totals": subtotals,
            "available": available, "filters": filters}


@router.get("/system/audit")
def audits(user=Depends(permit("audit.read"))):
    with store.connect() as db:
        return store.many(db, """SELECT * FROM audit WHERE ? OR substr(event,1,instr(event,'.')-1)
            IN ('fund','research','outreach','sandbox','voice','relationship','safety')
            ORDER BY id DESC LIMIT 150""", (access.allows(user, "audit.all"),))


@router.get("/system/evaluation")
def evaluation(fund_id: str = "arcadia", user=Depends(permit("evaluation.read"))):
    with store.connect() as db:
        return [run_result(row) for row in store.many(db, """SELECT * FROM runs WHERE fund_id=?
               AND status IN ('completed','partial','failed','cancelled','interrupted') ORDER BY created_at DESC LIMIT 30""", (fund_id,))]


SEARCH_COMMON = set("a about all an and appear are any at by can could evidence find for from fund funds has have how i in is link me mention mentions of on or please recorded research show sources the their to verified was were what which who with would investors investor organisations organisation organizations organization".split())
SEARCH_WORDS = {"insurers": "insurance", "insurer": "insurance", "pensions": "pension",
                "managers": "manager", "offices": "office", "institutions": "institution",
                "banks": "bank", "partners": "partner", "indian": "india", "alternatives": "alternative"}


def search_words(value):
    value = re.sub(r"\bfunds?[- ]of[- ]funds?\b", " fundoffunds ", value, flags=re.I)
    return {SEARCH_WORDS.get(word, word) for word in re.findall(r"[^\W_]+", value.casefold())
            if word not in SEARCH_COMMON}


@router.get("/research/assistant")
def assistant(q: str = Query("", max_length=160), fund_id: str = "arcadia", user=Depends(permit("investor.read"))):
    from . import assistant as rag
    from .model import Model, ModelUnavailable
    model = Model(max_calls=4, seconds=22)
    phrases = []
    mode = "Evidence search"
    if model.available and q.strip():
        try:
            phrases = rag.expand(model, q)
            mode = f"Semantic retrieval · {model.version}"
        except ModelUnavailable as exc:
            mode = f"Evidence search · {exc}"
    with store.connect() as db:
        run_id = resolve_run(db, "", fund_id)
        run = store.one(db, "SELECT finished_at FROM runs WHERE id=?", (run_id,))
        claims_by_org = defaultdict(list)
        for claim in store.many(db, """SELECT id,org_id,type,value,url,title,excerpt,status,retrieved_at FROM claims
                WHERE run_id=? AND status IN ('verified','supported') ORDER BY id""", (run_id,)):
            claims_by_org[claim["org_id"]].append(dict(claim))
        groups = [search_words(part) for part in re.split(r"\s+(?:and|or)\s+", q, flags=re.I)]
        groups.extend(search_words(phrase) for phrase in phrases)
        groups = [group for group in groups if group]
        results = []
        for row in investor_rows(db, run_id, False):
            claims = claims_by_org[row["id"]]
            profile = search_words(f"{row['name']} {row['category']} {row['region']}")
            evidence_terms = set().union(*(search_words(f"{c['value']} {c['excerpt']}") for c in claims))
            # A matching phrase must be supported in full. Conjunction-separated suggestions can match either group.
            matches = [group for group in groups if group <= profile | evidence_terms]
            if not claims or not matches:
                continue
            terms = set().union(*matches)
            claims.sort(key=lambda c: (-len(terms & search_words(c["value"])),
                                       -len(terms & search_words(c["excerpt"])), c["type"] != "Identity"))
            relevance = len(terms) + 2 * len(terms & profile)
            results.append((relevance, {"id": row["id"], "name": row["name"], "category": row["category"],
                                        "score": row["score"], "reason": row["explanation"], "position": row["position"],
                                        "missing": row["missing"], "evidence": claims[:4]}))
        results.sort(key=lambda match: (-match[0], -match[1]["score"], match[1]["name"]))
    selected = [result for _, result in results[:12]]
    answers = []
    if model.available and selected:
        try:
            answers = rag.answer(model, q, selected)
            mode = f"Cited synthesis · {model.version}" if answers else "Insufficient support for a generated answer"
        except ModelUnavailable as exc:
            mode = f"Evidence search · {exc}"
    return {"run_id": run_id, "finished_at": run["finished_at"] if run else None,
            "has_evidence": bool(claims_by_org), "has_search_terms": bool(groups),
            "results": selected, "answers": answers, "mode": mode}


@router.get("/submission/{file}")
def submission(file: Literal["source", "architecture", "evaluation", "demo"], user=Depends(permit("evaluation.read"))):
    names = {"architecture": "architecture-note.md", "evaluation": "evaluation-summary.md", "demo": "demo-script.md"}
    if file == "source":
        require(user, "source.download")
        configured = os.getenv("AXIOM_SOURCE_ARCHIVE")
        if not configured or not Path(configured).is_file():
            error(404, "An optional downloadable archive is not configured")
        return FileResponse(configured, media_type="application/zip", filename="ivycap-axiom.zip")
    path = store.ROOT / "docs" / names[file]
    if not path.is_file():
        error(404, "The requested submission document is unavailable")
    return FileResponse(path, media_type="text/markdown", filename=names[file])


@router.get("/submission")
def submission_config(user=Depends(permit("evaluation.read"))):
    configured = os.getenv("AXIOM_SOURCE_ARCHIVE")
    return {"source_archive": access.allows(user, "source.download") and bool(configured) and Path(configured).is_file()}


@router.get("/health", include_in_schema=False)
def api_health():
    revision = os.getenv("VERCEL_GIT_COMMIT_SHA", "")
    return {"status": "ok", **({"revision": revision} if re.fullmatch(r"[a-f0-9]{40}", revision) else {})}


@router.get("/ready", include_in_schema=False)
def api_ready():
    with store.connect() as db:
        db.execute("SELECT COUNT(*) FROM funds").fetchone()
    return {"status": "ready"}
