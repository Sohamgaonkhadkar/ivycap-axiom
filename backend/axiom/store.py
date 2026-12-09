"""SQLite migrations, durable records, and a labelled synthetic operations dataset."""
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
from threading import Lock
import time
import re
import secrets
import sqlite3
import unicodedata
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

from .access import ROLES
from .blob_storage import WriteConflict, configured_database

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY, username TEXT UNIQUE NOT NULL, role TEXT NOT NULL, password TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
  token TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), expires TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS funds (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, facts TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS runs (
  id TEXT PRIMARY KEY, fund_id TEXT NOT NULL REFERENCES funds(id), user_id TEXT NOT NULL REFERENCES users(id),
  brief TEXT NOT NULL, parsed TEXT NOT NULL, fund_snapshot TEXT NOT NULL, status TEXT NOT NULL,
  stage TEXT NOT NULL, target INTEGER NOT NULL, counts TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL, finished_at TEXT, cancel INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS run_events (
  id INTEGER PRIMARY KEY, run_id TEXT NOT NULL REFERENCES runs(id), stage TEXT NOT NULL,
  detail TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS organisations (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, canonical_name TEXT NOT NULL, domain TEXT NOT NULL UNIQUE,
  category TEXT NOT NULL, region TEXT NOT NULL, kind TEXT NOT NULL, website TEXT NOT NULL,
  verified_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS organisations_name ON organisations(canonical_name);
CREATE TABLE IF NOT EXISTS research_checkpoints (
  run_id TEXT PRIMARY KEY REFERENCES runs(id), payload TEXT NOT NULL, resumes INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS claims (
  id INTEGER PRIMARY KEY, run_id TEXT NOT NULL REFERENCES runs(id),
  org_id TEXT NOT NULL REFERENCES organisations(id), type TEXT NOT NULL, value TEXT NOT NULL,
  url TEXT NOT NULL, title TEXT NOT NULL, excerpt TEXT NOT NULL, published_at TEXT, retrieved_at TEXT NOT NULL,
  reliability TEXT NOT NULL, status TEXT NOT NULL, confidence TEXT NOT NULL,
  UNIQUE(run_id, org_id, type, url)
);
CREATE TABLE IF NOT EXISTS rankings (
  run_id TEXT NOT NULL REFERENCES runs(id), org_id TEXT NOT NULL REFERENCES organisations(id),
  score INTEGER NOT NULL, position INTEGER, eligibility TEXT NOT NULL, breakdown TEXT NOT NULL,
  missing TEXT NOT NULL, explanation TEXT NOT NULL, strategy TEXT NOT NULL, PRIMARY KEY(run_id, org_id)
);
CREATE TABLE IF NOT EXISTS blocks (
  key TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('excluded','opted_out')), value TEXT NOT NULL,
  reason TEXT NOT NULL, created_by TEXT REFERENCES users(id), created_at TEXT NOT NULL, PRIMARY KEY(key, kind)
);
CREATE TABLE IF NOT EXISTS actions (
  id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES runs(id),
  org_id TEXT NOT NULL REFERENCES organisations(id), fund_id TEXT NOT NULL REFERENCES funds(id),
  action TEXT NOT NULL CHECK(action IN ('initial','follow_up','voice')),
  channel TEXT NOT NULL, subject TEXT NOT NULL, body TEXT NOT NULL, status TEXT NOT NULL,
  version INTEGER NOT NULL DEFAULT 1, approved_by TEXT REFERENCES users(id), approved_at TEXT,
  approved_hash TEXT, approved_destination TEXT, due_at TEXT, decision_note TEXT,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL, UNIQUE(run_id, org_id, action)
);
CREATE INDEX IF NOT EXISTS actions_status ON actions(status, due_at);
CREATE TABLE IF NOT EXISTS deliveries (
  id TEXT PRIMARY KEY, action_id TEXT UNIQUE NOT NULL REFERENCES actions(id),
  org_id TEXT NOT NULL REFERENCES organisations(id), destination TEXT NOT NULL, subject TEXT NOT NULL,
  body TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS relationships (
  org_id TEXT NOT NULL REFERENCES organisations(id), fund_id TEXT NOT NULL REFERENCES funds(id),
  stage TEXT NOT NULL, interest TEXT NOT NULL DEFAULT 'Unknown', notes TEXT NOT NULL DEFAULT '',
  owner TEXT NOT NULL DEFAULT '', next_action TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL,
  PRIMARY KEY(org_id, fund_id)
);
CREATE TABLE IF NOT EXISTS relationship_events (
  id INTEGER PRIMARY KEY, org_id TEXT NOT NULL REFERENCES organisations(id),
  fund_id TEXT NOT NULL REFERENCES funds(id), action TEXT NOT NULL, detail TEXT NOT NULL,
  provenance TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS relationship_events_pair ON relationship_events(org_id,fund_id,created_at);
CREATE TABLE IF NOT EXISTS voice (
  id TEXT PRIMARY KEY, action_id TEXT UNIQUE NOT NULL REFERENCES actions(id),
  org_id TEXT NOT NULL REFERENCES organisations(id), fund_id TEXT NOT NULL REFERENCES funds(id),
  status TEXT NOT NULL, consent INTEGER NOT NULL DEFAULT 0, transcript TEXT NOT NULL,
  outcome TEXT NOT NULL, created_at TEXT NOT NULL, ended_at TEXT
);
CREATE TABLE IF NOT EXISTS audit (
  id INTEGER PRIMARY KEY, user_id TEXT REFERENCES users(id), event TEXT NOT NULL, entity TEXT NOT NULL,
  detail TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS employees (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, department TEXT NOT NULL, role TEXT NOT NULL,
  joined TEXT NOT NULL, work_status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
  id TEXT PRIMARY KEY, employee_id TEXT NOT NULL REFERENCES employees(id), title TEXT NOT NULL,
  priority TEXT NOT NULL, status TEXT NOT NULL, due_at TEXT NOT NULL, created_at TEXT NOT NULL, completed_at TEXT
);
CREATE TABLE IF NOT EXISTS history (
  id INTEGER PRIMARY KEY, date TEXT NOT NULL, event TEXT NOT NULL, employee_id TEXT REFERENCES employees(id),
  department TEXT NOT NULL, value INTEGER NOT NULL, fund_id TEXT NOT NULL
);
"""

FUND = {
    "name": "Arcadia Venture Debt Fund I",
    "manager": "Arcadia Credit Partners",
    "location": "New Delhi",
    "type": "Venture debt",
    "objective": "Provide venture debt to VC-backed Indian startups",
    "target_crore": 2000,
    "minimum_crore": 25,
    "geography": "India",
    "stages": "Series A to Series C",
    "loan_crore": "10–75",
    "duration_months": "24–36",
    "sectors": "SaaS, fintech, consumer, climate, healthcare",
    "placement": "Private placement to eligible investors",
    "status": "Active",
}
DEMO_PASSWORD = "axiom-demo"


def now():
    return datetime.now(UTC).isoformat(timespec="seconds")


def uid():
    return secrets.token_hex(9)


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def decode(value):
    return json.loads(value)


def unpack(row, *fields):
    if row is None:
        return None
    result = dict(row)
    for field in fields:
        result[field] = decode(result[field])
    return result


def one(db, sql, params=()):
    return db.execute(sql, params).fetchone()


def many(db, sql, params=()):
    return [dict(row) for row in db.execute(sql, params)]


def normal_name(value):
    base = unicodedata.normalize("NFKD", value).casefold()
    base = re.sub(r"[^a-z0-9 ]", " ", base)
    words = base.split()
    while words and words[-1] in {"llp", "limited", "ltd", "inc", "plc", "pvt", "private", "llc", "corporation", "corp"}:
        words.pop()
    return " ".join(words)


def demo_mode():
    return os.getenv("AXIOM_DEMO_MODE", "true").lower() == "true"


def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()
    return f"{salt}.{digest}"


def uses_blob():
    return os.getenv("AXIOM_STORAGE") == "vercel"


@contextmanager
def connect(write=False):
    if uses_blob():
        with configured_database().connect(write=write) as db:
            yield db
        return
    path = Path(os.getenv("AXIOM_DATABASE") or ROOT / "data" / "axiom.sqlite")
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=12)
    db.execute("PRAGMA foreign_keys = ON")
    db.row_factory = sqlite3.Row
    try:
        if write:
            db.execute("BEGIN IMMEDIATE")
        yield db
        if write:
            db.commit()
    finally:
        db.close()


def migrate_claims(db):
    if "document_sha256" not in {row[1] for row in db.execute("PRAGMA table_info(claims)")}:
        db.execute("ALTER TABLE claims ADD COLUMN document_sha256 TEXT")
    db.execute("PRAGMA user_version=3")
    db.commit()


def initialise():
    if uses_blob():
        with connect(write=True) as db:
            if db.execute("PRAGMA user_version").fetchone()[0] < 3:
                db.executescript(SCHEMA)
                migrate_claims(db)
            seed_workspace(db)
        return
    with connect() as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript(SCHEMA)
        migrate_claims(db)
    with connect(write=True) as db:
        seed_workspace(db)


def role_password(role):
    if role not in ROLES:
        return None
    configured = os.getenv(f"AXIOM_{role.upper()}_PASSWORD")
    if demo_mode():
        return configured or DEMO_PASSWORD
    return configured if configured and len(configured) >= 16 else None


def seed_workspace(db):
    if not role_password("admin"):
        raise RuntimeError("Set AXIOM_ADMIN_PASSWORD to at least 16 characters outside demo mode")
    for role in ROLES:
        password = role_password(role)
        if not password:
            db.execute("DELETE FROM sessions WHERE user_id=?", (role,))
            continue
        existing = one(db, "SELECT password FROM users WHERE id=?", (role,))
        if existing is None:
            db.execute("INSERT INTO users VALUES (?,?,?,?)", (role, role, role, password_hash(password)))
        else:
            previous = existing["password"]
            if not secrets.compare_digest(password_hash(password, previous.split(".")[0]), previous):
                db.execute("UPDATE users SET password=? WHERE id=?", (password_hash(password), role))
                db.execute("DELETE FROM sessions WHERE user_id=?", (role,))
    db.execute("INSERT OR IGNORE INTO funds VALUES (?,?,?,?)", ("arcadia", FUND["name"], encode(FUND), now()))
    seed_operations(db)


_initialise_lock = Lock()
_blob_ready = False


def ensure_blob_ready():
    global _blob_ready
    with _initialise_lock:
        if _blob_ready:
            return
        for attempt in range(4):
            try:
                initialise()
                _blob_ready = True
                return
            except WriteConflict:
                if attempt == 3:
                    raise
                time.sleep(0.1 * (attempt + 1))


def recover_interrupted_runs(*, older_than=None):
    with connect(write=True) as db:
        for row in many(db, """SELECT id FROM runs WHERE status IN ('queued','running')
                            AND (? IS NULL OR COALESCE((SELECT MAX(created_at) FROM run_events WHERE run_id=runs.id),created_at)<?)""", (older_than, older_than)):
            db.execute("UPDATE runs SET status='interrupted',stage='Interrupted',finished_at=? WHERE id=?",
                       (now(), row["id"]))
            db.execute("INSERT INTO run_events(run_id,stage,detail,created_at) VALUES (?,?,?,?)",
                       (row["id"], "Interrupted", "An earlier worker was interrupted. Existing evidence remains available.", now()))


def seed_operations(db):
    if one(db, "SELECT id FROM employees LIMIT 1"):
        return
    staff = [
        ("anika", "Anika Rao", "Investment Research", "Research lead", "2024-08-12", "Active"),
        ("dev", "Dev Mehta", "Fund Management", "Fund analyst", "2025-01-07", "Active"),
        ("maya", "Maya Sen", "Investor Relations", "Relationship manager", "2025-03-18", "Active"),
        ("ishaan", "Ishaan Kapoor", "Investment Research", "Investment analyst", "2025-07-21", "Active"),
        ("tara", "Tara Iyer", "Portfolio Operations", "Operations associate", "2024-11-05", "Active"),
    ]
    db.executemany("INSERT INTO employees VALUES (?,?,?,?,?,?)", staff)
    titles = ["Review source coverage", "Prepare fund briefing", "Review practice follow-up",
              "Check investor category tags", "Reconcile portfolio records"]
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    for index, member in enumerate(staff):
        for offset in range(3):
            due = today + timedelta(days=index + offset * 3 - 4)
            complete = offset == 0
            db.execute("INSERT INTO tasks VALUES (?,?,?,?,?,?,?,?)",
                       (uid(), member[0], titles[index] if offset == 0 else
                        ["", "Review weekly priorities", "Prepare process notes"][offset],
                        "High" if offset == 1 else "Normal", "Done" if complete else "Open",
                        due.isoformat(), (due - timedelta(days=7)).isoformat(),
                        (due - timedelta(days=1)).isoformat() if complete else None))
    for week in range(52):
        day = (today - timedelta(days=7 * week)).isoformat()
        for i, member in enumerate(staff):
            for event_type, value in (("reviewed", 1 + (week * 3 + i * 2) % 8),
                                      ("tasks_completed", 1 + (week + i) % 5)):
                db.execute("INSERT INTO history(date,event,employee_id,department,value,fund_id) VALUES (?,?,?,?,?,?)",
                           (day, event_type, member[0], member[2], value, "arcadia"))


def audit(db, user, event, entity, detail=""):
    db.execute("INSERT INTO audit(user_id,event,entity,detail,created_at) VALUES (?,?,?,?,?)",
               (user, event, entity, detail, now()))


def activity(db, org, fund, event, detail, stage=None, interest=None, provenance="practice"):
    stamp = now()
    db.execute("""INSERT OR IGNORE INTO relationships(org_id,fund_id,stage,updated_at)
               VALUES (?,?,?,?)""", (org, fund, stage or "Verified", stamp))
    if event in {"Sandbox email delivered", "Practice voice session ended", "Simulated reply"}:
        # Automatic activity should not reopen an advanced or closed relationship.
        current = one(db, "SELECT stage FROM relationships WHERE org_id=? AND fund_id=?", (org, fund))["stage"]
        advanced = {"Meeting proposed", "Meeting scheduled", "Under review", "Closed", "Do Not Contact"}
        if current in advanced or (current == "Replied" and stage == "Test contacted"):
            stage = None
    db.execute("""UPDATE relationships SET stage=CASE WHEN stage='Do Not Contact' THEN stage ELSE COALESCE(?,stage) END,
               interest=CASE WHEN stage='Do Not Contact' THEN interest ELSE COALESCE(?,interest) END,
               updated_at=? WHERE org_id=? AND fund_id=?""", (stage, interest, stamp, org, fund))
    db.execute("INSERT INTO relationship_events(org_id,fund_id,action,detail,provenance,created_at) VALUES (?,?,?,?,?,?)",
               (org, fund, event, detail, provenance, stamp))


def block_keys(name, domain):
    return {"name:" + normal_name(name), "domain:" + domain.lower().removeprefix("www.")}


def blocked(db, name, domain):
    keys = tuple(block_keys(name, domain))
    row = one(db, "SELECT kind FROM blocks WHERE key IN (?,?) ORDER BY kind DESC LIMIT 1", keys)
    return row["kind"] if row else None
