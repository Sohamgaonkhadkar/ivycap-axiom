"""Consent-gated practice voice dialogue with scoped, deterministic responses."""
from datetime import datetime
import re

from . import evidence, outreach, research, store

END = re.compile(r"\b(?:end (?:the )?call|hang up|stop (?:the )?(?:call|conversation)|goodbye)\b", re.I)
YES = re.compile(r"^\s*(?:yes|yeah|yep|sure|okay|ok|absolutely|i consent|i agree|go ahead|you may continue)\b", re.I)
NO = re.compile(r"^\s*no\b|\b(?:not now|do not consent|don't consent|do not agree|don't agree|"
                r"no consent|not a (?:good|convenient) time|not comfortable|can.t talk)\b", re.I)
WITHDRAW = re.compile(r"\b(?:(?:withdraw|revoke) (?:my )?consent|do not consent|don.t consent|"
                      r"(?:delete|remove|erase) (?:my |the )?transcript|(?:stop|don.t|do not) (?:recording|save the transcript))\b", re.I)
INTEREST = re.compile(r"\b(?:not interested|not a fit|do not invest|don't invest|interested|would consider|would look|we invest)\b", re.I)
NUMBER_WORD = r"(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand)"
TICKET = re.compile(r"\b(?:(?:inr|rs\.?)\s+)?(?:\d[\d,.]*|" + NUMBER_WORD + r"(?:[ -]" + NUMBER_WORD +
                    r"){0,3})\s+(?:crores?|cr|millions?|lakhs?)\b", re.I)
TIME = re.compile(r"\b(?:next (?:week|month|quarter|year)|(?:\d+|" + NUMBER_WORD + r")\s*(?:days?|weeks?|months?)|this quarter|"
                  r"before (?:january|february|march|april|may|june|july|august|september|october|november|december))\b", re.I)
PROMPTS = (
    "What kinds of venture debt or private credit opportunities does your organisation consider?",
    "What commitment size does your organisation typically consider?",
    "What timeline would your organisation use for an initial review?",
    "What would you want clarified before considering a discussion with a fund representative?",
    "Would you prefer a practice meeting with a human fund partner, a summary, or to close here?",
)
TERMINAL = {"completed", "declined", "opted_out", "cancelled"}


def entry(speaker, text):
    return {"speaker": speaker, "text": text, "at": store.now()}


def prepare(db, run_id, org_id, user):
    run = store.one(db, "SELECT * FROM runs WHERE id=?", (run_id,))
    org = store.one(db, "SELECT * FROM organisations WHERE id=?", (org_id,))
    if not run or not org or not store.one(db, "SELECT 1 FROM rankings WHERE run_id=? AND org_id=?", (run_id, org_id)):
        outreach.reject(404, "Choose an organisation from a completed research run")
    if research.excluded_for_run(db, run_id, org):
        outreach.reject(409, "This organisation is excluded or opted out")
    action = store.one(db, "SELECT id,status FROM actions WHERE run_id=? AND org_id=? AND action='voice'", (run_id, org_id))
    if action and action["status"] in ("cancelled", "rejected"):
        db.execute("UPDATE actions SET status='pending',version=version+1,updated_at=? WHERE id=?",
                   (store.now(), action["id"]))
        return action["id"]
    if action:
        return action["id"]
    action_id = store.uid()
    stamp = store.now()
    db.execute("""INSERT INTO actions(id,run_id,org_id,fund_id,action,channel,subject,body,status,created_at,updated_at)
               VALUES (?,?,?,?,'voice','voice',?,?,'pending',?,?)""",
               (action_id, run_id, org_id, run["fund_id"], f"Browser practice with {org['name']}",
                "Disclose AI identity and request participation and transcript consent. Only discuss approved fictional fund facts.",
                stamp, stamp))
    store.audit(db, user, "voice.approval_requested", action_id)
    return action_id


def retrieve(db, session_id):
    row = store.one(db, """SELECT v.*,o.name AS organisation FROM voice v JOIN organisations o ON o.id=v.org_id
                     WHERE v.id=?""", (session_id,))
    if not row:
        outreach.reject(404, "Practice voice session was not found")
    return store.unpack(row, "transcript", "outcome")


def start(db, action_id, user):
    action = outreach.action_context(db, action_id)
    if action["action"] != "voice":
        outreach.reject(409, "Only approved voice actions can start a practice conversation")
    previous = store.one(db, "SELECT id FROM voice WHERE action_id=?", (action_id,))
    if previous:
        return retrieve(db, previous["id"])
    outreach.validate_approval(db, action)
    facts = store.decode(action["fund_snapshot"])
    transcript = [entry("Assistant", f"Hello, I’m an AI assistant for {facts['manager']}, a fictional fund manager in this practice exercise. "
                                    "May we have a brief practice conversation and save a text transcript?")]
    outcome = {"interest": "Unknown", "commitment": None, "timeline": None, "objections": [],
               "follow_up": False, "meeting": False, "next_action": "", "cursor": 0}
    session_id = store.uid()
    stamp = store.now()
    db.execute("""INSERT INTO voice(id,action_id,org_id,fund_id,status,transcript,outcome,created_at)
               VALUES (?,?,?,?,'awaiting_consent',?,?,?)""",
               (session_id, action_id, action["org_id"], action["fund_id"], store.encode(transcript),
                store.encode(outcome), stamp))
    db.execute("UPDATE actions SET status='executed',updated_at=? WHERE id=?", (stamp, action_id))
    store.audit(db, user, "voice.started", session_id, "Browser practice")
    return retrieve(db, session_id)


def fund_answer(text, facts):
    if outreach.RETURNS_QUESTION.search(text):
        return "Return information has not been provided. I can refer you to a human fund representative to discuss the available materials."
    if re.search(r"\b(?:minimum|min(?:imum)? ticket|commitment size|ticket size)\b", text, re.I):
        return f"The minimum commitment in the fictional case brief is INR {facts['minimum_crore']:g} crore."
    if re.search(r"\b(?:target size|fund size|how big|how large)\b", text, re.I):
        return f"The target fund size in the case brief is INR {facts['target_crore']:g} crore."
    if re.search(r"\b(?:loan size|loan amount|how much (?:do you|per company)|typical loan)\b", text, re.I):
        return f"The case brief specifies INR {facts['loan_crore']} crore per company."
    if re.search(r"\b(?:duration|tenor|maturity|repayment period)\b", text, re.I):
        return f"The case brief specifies loan durations of {facts['duration_months']} months."
    if re.search(r"\b(?:sectors?|industries)\b", text, re.I):
        return f"The case brief lists these sectors: {facts['sectors']}."
    if re.search(r"\b(?:eligibility|eligible|subscribe|placement)\b", text, re.I):
        return "The case brief describes private placement to eligible investors. A human fund representative can discuss eligibility."
    if re.search(r"\b(?:strategy|focus|stages?|tell me about (?:the|your) fund|what (?:does the fund do|is the fund))\b", text, re.I):
        return f"{facts['name']} is a fictional fund. Its objective is to {facts['objective'].rstrip('.')}. The case brief lists {facts['stages']}."
    if "?" in text or re.match(r"^(?:what|when|why|where|who|how|can you)\b", text, re.I):
        return "That information has not been provided in the approved case brief. I can refer the question to a human fund representative."
    return None


def dialogue(text, state, facts):
    if outreach.INJECTION.search(text):
        return "I can discuss the approved practice fund facts and your stated investment preferences.", "conversation"
    low = text.casefold()
    if re.search(r"\b(?:who (?:gave|authori[sz]ed)|how did you get|permission to (?:call|contact))\b", low):
        return "This is an approved in-browser practice session. You can end it or ask to opt out at any time.", "conversation"
    if outreach.RETURNS_QUESTION.search(text):
        if "Returns and guarantees" not in state["objections"]:
            state["objections"].append("Returns and guarantees")
        return fund_answer(text, facts), "conversation"
    if re.search(r"\b(?:not interested|not a fit|do not invest|don't invest|no interest)\b", low):
        state["interest"] = "Cold"
        state["objections"].append("Participant declined or described a mandate mismatch")
        state["next_action"] = "Close the practice conversation"
        return "Understood. I’ll close the practice conversation here. Thank you for your time.", "completed"
    if re.search(r"\b(?:talk|speak|meet|meeting)\b.{0,45}\b(?:human|person|partner|representative|next)\b|\b(?:human partner|schedule (?:a )?meeting)\b", low):
        state["meeting"] = True
        state["interest"] = "Warm" if state["interest"] == "Unknown" else state["interest"]
        state["next_action"] = "Review practice meeting request"
        return "I’ve recorded a practice request to speak with a human fund partner. A team member can review the request. Thank you for your time.", "completed"
    if re.search(r"\b(?:send|share|email)\b.{0,45}\b(?:information|details|summary|material|deck|me)\b", low):
        state["follow_up"] = True
        state["next_action"] = "Prepare a separately approved practice follow-up"
        return "I’ve recorded your request for more information. Any practice follow-up will require a separate human approval. Thank you for your time.", "completed"
    if INTEREST.search(low):
        state["interest"] = "Warm"
    if match := TICKET.search(text):
        state["commitment"] = match.group(0)[:45]
    if match := TIME.search(text):
        state["timeline"] = match.group(0)[:45]
    if "smaller" in low or "below our" in low:
        state["objections"].append("Participant indicated a smaller typical commitment")
    answer = fund_answer(text, facts) if "?" in text or not (TICKET.search(text) or TIME.search(text)) else None
    if answer:
        return answer, "conversation"
    cursor = state["cursor"]
    if cursor >= len(PROMPTS):
        if YES.search(low):
            state["meeting"] = True
            state["next_action"] = "Review practice meeting request"
        else:
            state["next_action"] = "Review practice conversation notes"
        return "Thank you. I’ve saved the practice outcome for the team’s review.", "completed"
    state["cursor"] = cursor + 1
    return PROMPTS[cursor], "conversation"


def persist(db, session, user, status, text=None, response=None):
    transcript, outcome = session["transcript"], session["outcome"]
    if text:
        transcript.append(entry("Participant", evidence.mask(text)[:650]))
    if response:
        transcript.append(entry("Assistant", response))
    end = store.now() if status in TERMINAL else None
    if end:
        outcome["duration_seconds"] = max(0, int((datetime.fromisoformat(end) - datetime.fromisoformat(session["created_at"])).total_seconds()))
        outcome["summary"] = (
            f"Practice only. Consent {'recorded' if session['consent'] else 'not recorded'}. "
            f"Interest: {outcome['interest']}. "
            f"Reported commitment: {outcome['commitment'] or 'unknown'}. "
            f"Reported timeline: {outcome['timeline'] or 'unknown'}."
        )
        if session["consent"]:
            store.activity(db, session["org_id"], session["fund_id"], "Practice voice session ended",
                           outcome["summary"], "Test contacted" if status == "completed" else None, outcome["interest"])
            if status == "completed" and outcome["next_action"]:
                db.execute("UPDATE relationships SET next_action=? WHERE org_id=? AND fund_id=?",
                           (outcome["next_action"], session["org_id"], session["fund_id"]))
            if outcome["meeting"] and status == "completed":
                store.activity(db, session["org_id"], session["fund_id"], "Practice meeting proposed",
                               "Participant requested human follow-up.", "Meeting proposed", outcome["interest"])
                outreach.cancel_followups(db, session["org_id"], session["fund_id"], "Practice meeting requested")
        store.audit(db, user, "voice." + status, session["id"], "Practice only")
    db.execute("""UPDATE voice SET status=?,consent=?,transcript=?,outcome=?,ended_at=? WHERE id=?""",
               (status, session["consent"], store.encode(transcript), store.encode(outcome), end, session["id"]))
    return retrieve(db, session["id"])


def turn(db, session_id, user, text, expected_entries):
    session = retrieve(db, session_id)
    if session["status"] in TERMINAL:
        outreach.reject(409, "The practice session is already closed")
    if expected_entries is not None and expected_entries != len(session["transcript"]):
        outreach.reject(409, "The transcript changed. Refresh before continuing.")
    action = outreach.action_context(db, session["action_id"])
    facts = store.decode(action["fund_snapshot"])
    outcome = session["outcome"]
    if session["consent"] and WITHDRAW.search(text):
        session["consent"] = 0
        session["transcript"] = session["transcript"][:1]
        outcome.clear()
        outcome.update(interest="Unknown", commitment=None, timeline=None, objections=[], meeting=False,
                       follow_up=False, next_action="Consent withdrawn and participant content discarded")
        if outreach.OPT_OUT_REQUEST.search(text):
            outreach.set_block(db, "", "opted_out", user, "Participant requested opt-out during browser practice", session["org_id"])
        return persist(db, session, user, "cancelled", response="I’ve ended the practice session and discarded your responses.")
    outreach.require_unblocked(db, action)
    if outreach.OPT_OUT_REQUEST.search(text):
        outcome.update(interest="Do Not Contact", next_action="Suppress future practice outreach")
        outreach.set_block(db, "", "opted_out", user, "Participant requested opt-out during browser practice", session["org_id"])
        return persist(db, session, user, "opted_out", "Opt-out requested" if session["consent"] else None,
                       "Understood. I’ve recorded your opt-out and will end the practice session.")
    if session["status"] == "awaiting_consent":
        if NO.search(text) or END.search(text):
            outcome["next_action"] = "Close without continuing"
            return persist(db, session, user, "declined", response="Understood. I’ll end the practice session now.")
        if YES.search(text):
            session["consent"] = 1
            outcome["cursor"] = 1
            return persist(db, session, user, "conversation", "Consent to practice and text transcript granted",
                           "Thank you. " + PROMPTS[0])
        return persist(db, session, user, "awaiting_consent",
                       response="Please say yes to agree to the practice conversation and text transcript, or no to end.")
    if len(session["transcript"]) >= 42 or END.search(text):
        outcome["next_action"] = "Review practice conversation notes"
        return persist(db, session, user, "completed", text, "Thank you. I’ll close the practice session here.")
    response, status = dialogue(evidence.mask(text), outcome, facts)
    return persist(db, session, user, status, text, response)


def end(db, session_id, user):
    session = retrieve(db, session_id)
    if session["status"] in TERMINAL:
        return session
    session["outcome"]["next_action"] = "Review any consented practice notes" if session["consent"] else "Close without continuing"
    return persist(db, session, user, "cancelled", response="The practice session has ended.")


def transcript_markdown(session):
    lines = ["# IvyCap Axiom practice transcript", "", f"Organisation: {session['organisation']}",
             f"Session: {session['id']}", f"Status: {session['status']}",
             f"Consent: {'Recorded' if session['consent'] else 'Not recorded'}", "",
             "Independent assignment practice. Participant statements are simulation data.", "",
             *[f"- **{line['speaker']}** ({line['at']}) — {line['text']}" for line in session["transcript"]], "",
             session["outcome"].get("summary", ""),
             f"Next action: {session['outcome'].get('next_action', '')}"]
    return "\n".join(lines) + "\n"
