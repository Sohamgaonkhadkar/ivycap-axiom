"""Consent-gated practice voice dialogue with scoped, deterministic responses."""
from datetime import datetime
import os
import re

from . import evidence, outreach, research, speech, store, voice_agent
from .model import Model

END = re.compile(r"\b(?:end (?:the )?call|hang up|stop (?:the )?(?:call|conversation)|goodbye)\b", re.I)
YES = re.compile(r"(?:yes|yeah|yep|sure|okay|ok|absolutely|go ahead|you may continue|"
                 r"(?:yes[,. ]+)?i (?:consent|agree)(?: to (?:both|the practice conversation and (?:saving )?the (?:text )?transcript))?)"
                 r"[.!]?", re.I)
NO = re.compile(r"^\s*no\b|\b(?:not now|do not consent|don't consent|do not agree|don't agree|"
                r"no consent|not a (?:good|convenient) time|not comfortable|can.t talk|"
                r"no transcript|(?:do not|don.t) (?:record|save|store|keep|transcribe)|without (?:recording|saving|keeping|storing|transcribing))\b", re.I)
WITHDRAW = re.compile(r"\b(?:(?:withdraw|revoke) (?:my )?consent|do not consent|don.t consent|"
                      r"(?:delete|remove|erase) (?:my |the )?(?:transcript|responses)|"
                      r"(?:stop|don.t|do not) (?:record(?:ing)?|sav(?:e|ing) (?:the|my) (?:transcript|responses)))\b", re.I)
INTEREST = re.compile(r"\b(?:not interested|not a fit|do not invest|don't invest|interested|would consider|would look|we invest)\b", re.I)
QUESTION = re.compile(r"^(?:what|when|why|where|who|how|can you|could you|do you|does (?:your|the)|is (?:your|the)|are you)\b", re.I)
ADVICE = re.compile(r"\b(?:investment advice|should (?:i|we) invest|recommend (?:that )?(?:i|we) invest|"
                    r"is (?:this|it) (?:a good|the right) investment)\b", re.I)
NEGATED = re.compile(r"\b(?:never|no|not|cannot|can.t|don.t|won.t|wouldn.t|couldn.t)\b", re.I)
MEETING_REQUEST = re.compile(r"\b(?:i (?:want|would like)|we (?:want|would like)|can we|could we|please|let.s)\b.{0,55}"
                             r"\b(?:talk|speak|meet|schedule|arrange|book)\b.{0,50}\b(?:human|person|partner|representative|meeting)\b|"
                             r"^(?:schedule|arrange|book) (?:a )?(?:practice )?meeting\b", re.I)
SUMMARY_REQUEST = re.compile(r"\b(?:send|share|email)\b.{0,35}\b(?:information|details|summary|material|deck)\b", re.I)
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


def audio_session(db, session_id, hosted=False):
    session = retrieve(db, session_id)
    if not session["consent"] or session["status"] != "conversation":
        outreach.reject(409, "An active practice session and participant consent are required")
    outreach.require_unblocked(db, outreach.action_context(db, session["action_id"]))
    if hosted:
        provider = speech.hosted_provider()
        if not provider:
            outreach.reject(503, "Gemini audio is unavailable")
        if session["outcome"].get("audio_provider") != provider or not session["outcome"].get("audio_consent_id"):
            outreach.reject(409, "The participant must separately allow Gemini audio")
    return session


def change_audio_consent(db, session_id, user, allowed):
    session = audio_session(db, session_id)
    outcome = session["outcome"]
    if allowed:
        provider = speech.hosted_provider()
        if not provider:
            outreach.reject(503, "Gemini audio is unavailable")
        if outcome.get("audio_provider") != provider:
            outcome.update(audio_provider=provider, audio_consent_id=store.uid())
    else:
        outcome.pop("audio_provider", None)
        outcome.pop("audio_consent_id", None)
    db.execute("UPDATE voice SET outcome=? WHERE id=?", (store.encode(outcome), session_id))
    store.audit(db, user, "voice.audio_consent_granted" if allowed else "voice.audio_consent_revoked",
                session_id, speech.HOSTED_PROVIDER)
    return retrieve(db, session_id)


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
    model = Model()
    provider = model.provider if model.available and os.getenv("AXIOM_VOICE_MODEL") == "true" else None
    if provider:
        transcript[0]["text"] += (f" With your consent, {provider} will process your typed or transcribed replies "
                                  "to help interpret this practice conversation.")
    outcome = {"interest": "Unknown", "commitment": None, "timeline": None, "objections": [],
               "follow_up": False, "meeting": False, "next_action": "", "cursor": 0}
    outcome["model_provider"] = provider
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
    if ADVICE.search(text):
        return "I can share the fictional case facts. A human representative can discuss the materials, and you should seek independent advice on suitability."
    if re.search(r"\b(?:minimum|min(?:imum)? ticket|commitment size|ticket size)\b", text, re.I):
        return f"The minimum commitment in the fictional case brief is INR {facts['minimum_crore']:g} crore."
    if re.search(r"\b(?:target size|fund size|how big|how large)\b", text, re.I):
        return f"The target fund size in the case brief is INR {facts['target_crore']:g} crore."
    if re.search(r"\b(?:loan size|loan amount|how much (?:do you|per company)|typical loan)\b", text, re.I):
        return f"The case brief specifies INR {facts['loan_crore']} crore per company."
    if re.search(r"\b(?:duration|tenor|maturity|repayment period|how long (?:are|do|is))\b", text, re.I):
        return f"The case brief specifies loan durations of {facts['duration_months']} months."
    if re.search(r"\b(?:sectors?|industries)\b", text, re.I):
        return f"The case brief lists these sectors: {facts['sectors']}."
    if re.search(r"\b(?:eligibility|eligible|subscribe|placement)\b", text, re.I):
        return "The case brief describes private placement to eligible investors. A human fund representative can discuss eligibility."
    if re.search(r"\b(?:strategy|focus|stages?|tell me about (?:the|your) fund|what (?:does the fund do|is the fund))\b", text, re.I):
        return f"{facts['name']} is a fictional fund. Its objective is to {facts['objective'].rstrip('.')}. The case brief lists {facts['stages']}."
    if "?" in text or QUESTION.match(text.strip()):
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
    is_question = "?" in text or QUESTION.match(text.strip())
    if not is_question and re.search(r"\b(?:not interested|not a fit|do not invest|don't invest|no interest)\b", low):
        state["interest"] = "Cold"
        state["objections"].append("Participant declined or described a mandate mismatch")
        state["next_action"] = "Close the practice conversation"
        return "Understood. I’ll close the practice conversation here. Thank you for your time.", "completed"
    if not NEGATED.search(low) and MEETING_REQUEST.search(low):
        state["meeting"] = True
        state["interest"] = "Warm" if state["interest"] == "Unknown" else state["interest"]
        state["next_action"] = "Review practice meeting request"
        return "I’ve recorded a practice request to speak with a human fund partner. A team member can review the request. Thank you for your time.", "completed"
    if not NEGATED.search(low) and SUMMARY_REQUEST.search(low) and not low.startswith(("what", "when", "why", "how")):
        state["follow_up"] = True
        state["next_action"] = "Prepare a separately approved practice follow-up"
        return "I’ve recorded your request for more information. Any practice follow-up will require a separate human approval. Thank you for your time.", "completed"
    if is_question:
        return fund_answer(text, facts), "conversation"
    if not NEGATED.search(low) and INTEREST.search(low) and state["interest"] == "Unknown":
        state["interest"] = "Warm"
    if not NEGATED.search(low) and re.search(r"\b(?:ready to (?:start diligence|review the materials)|highly interested)\b", low):
        state["interest"] = "Hot"
    ticket = TICKET.search(text) if not NEGATED.search(low) else None
    timeline = TIME.search(text) if not NEGATED.search(low) else None
    if ticket:
        state["commitment"] = ticket.group(0)[:45]
    if timeline:
        state["timeline"] = timeline.group(0)[:45]
    if "smaller" in low or "below our" in low:
        state["objections"].append("Participant indicated a smaller typical commitment")
    answer = fund_answer(text, facts) if not (ticket or timeline) else None
    if answer:
        return answer, "conversation"
    cursor = state["cursor"]
    while (cursor == 1 and state["commitment"]) or (cursor == 2 and state["timeline"]):
        cursor += 1
    if cursor >= len(PROMPTS):
        if YES.fullmatch(low.strip()):
            return "Would you prefer a human partner, a written summary, or to close the practice session?", "conversation"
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


def privacy_requests(text):
    clauses = re.split(r"[.!?;]+\s*|\bbut\b", text.strip().replace("’", "'"), flags=re.I)
    # A hypothetical question can precede a separate, explicit instruction in the same turn.
    instructions = [c.strip() for c in clauses if c.strip() and not re.match(
        r"^(?:what|how|where|if|can i|could i|i don.t want to opt out)\b", c.strip(), re.I)]
    return (any(WITHDRAW.search(c) for c in instructions),
            any(outreach.OPT_OUT_REQUEST.search(c) for c in instructions))


def model_turn_allowed(session, text):
    provider = session["outcome"].get("model_provider")
    model = Model()
    if (not model.available or os.getenv("AXIOM_VOICE_MODEL") != "true" or provider != model.provider
            or not session["consent"] or session["status"] != "conversation" or len(session["transcript"]) >= 42):
        return False
    guards = (WITHDRAW, END, NO, outreach.OPT_OUT_REQUEST, outreach.RETURNS_QUESTION, outreach.INJECTION,
              ADVICE, MEETING_REQUEST, SUMMARY_REQUEST)
    return not any(guard.search(text) for guard in guards) and not re.search(
        r"\b(?:not interested|not a fit|do not invest|don't invest|no interest|permission to call)\b", text, re.I)


def turn(db, session_id, user, text, expected_entries, interpretation=None):
    session = retrieve(db, session_id)
    if session["status"] in TERMINAL:
        outreach.reject(409, "The practice session is already closed")
    withdrawal, opt_out = privacy_requests(text)
    if expected_entries is not None and expected_entries != len(session["transcript"]) and not (withdrawal or opt_out):
        outreach.reject(409, "The transcript changed. Refresh before continuing.")
    action = outreach.action_context(db, session["action_id"])
    facts = store.decode(action["fund_snapshot"])
    outcome = session["outcome"]
    text = text.strip().replace("’", "'")
    if session["consent"] and withdrawal:
        session["consent"] = 0
        session["transcript"] = session["transcript"][:1]
        outcome.clear()
        outcome.update(interest="Unknown", commitment=None, timeline=None, objections=[], meeting=False,
                       follow_up=False, next_action="Consent withdrawn and participant content discarded")
        if opt_out:
            outreach.set_block(db, "", "opted_out", user, "Participant requested opt-out during browser practice", session["org_id"])
        return persist(db, session, user, "cancelled", response="I’ve ended the practice session and discarded your responses.")
    if opt_out:
        outcome.update(interest="Do Not Contact", next_action="Suppress future practice outreach")
        outreach.set_block(db, "", "opted_out", user, "Participant requested opt-out during browser practice", session["org_id"])
        return persist(db, session, user, "opted_out", "Opt-out requested" if session["consent"] else None,
                       "Understood. I’ve recorded your opt-out and will end the practice session.")
    outreach.require_unblocked(db, action)
    if session["status"] == "awaiting_consent":
        if NO.search(text) or END.search(text):
            outcome["next_action"] = "Close without continuing"
            return persist(db, session, user, "declined", response="Understood. I’ll end the practice session now.")
        if YES.fullmatch(text):
            session["consent"] = 1
            outcome["cursor"] = 1
            return persist(db, session, user, "conversation", "Consent to practice and text transcript granted",
                           "Thank you. " + PROMPTS[0])
        return persist(db, session, user, "awaiting_consent",
                       response="Please say yes to agree to the practice conversation and text transcript, or no to end.")
    if len(session["transcript"]) >= 42 or END.search(text):
        outcome["next_action"] = "Review practice conversation notes"
        return persist(db, session, user, "completed", text, "Thank you. I’ll close the practice session here.")
    masked = evidence.mask(text)
    move = None
    if interpretation and model_turn_allowed(session, text):
        move, outcome["dialogue_mode"] = interpretation
    if move:
        if not NEGATED.search(text) and INTEREST.search(text) and outcome["interest"] == "Unknown":
            outcome["interest"] = "Warm"
        response = voice_agent.respond(masked, outcome, facts, move, len(session["transcript"]) + 1)
        status = "conversation"
    else:
        response, status = dialogue(masked, outcome, facts)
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
