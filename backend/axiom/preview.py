"""Disposable workspace for a protected Gemini preview without Blob storage."""
import os
from threading import Lock

from . import gemini


ORGANISATION = "gemini-rehearsal-example"
_lock = Lock()
_ready = False


def enabled():
    return gemini.enabled() and not os.getenv("BLOB_READ_WRITE_TOKEN") and os.getenv("AXIOM_STORAGE") in (None, "sqlite")


def ensure_ready():
    from . import store

    global _ready
    with _lock:
        if _ready:
            return
        store.initialise()
        with store.connect(write=True) as db:
            if not store.one(db, "SELECT id FROM runs WHERE id=?", (ORGANISATION,)):
                stamp = store.now()
                facts = store.one(db, "SELECT facts FROM funds WHERE id='arcadia'")["facts"]
                db.execute("""INSERT INTO runs(id,fund_id,user_id,brief,parsed,fund_snapshot,status,stage,target,created_at,finished_at)
                              VALUES (?,'arcadia','admin',?, ?, ?,'completed','Fictional Gemini rehearsal',1,?,?)""",
                           (ORGANISATION, "Fictional rehearsal organisation", store.encode({"exclusions": []}), facts, stamp, stamp))
                db.execute("""INSERT INTO organisations VALUES (?, ?, ?, ?, 'Fictional example','India',
                              'Rehearsal only', '', ?)""",
                           (ORGANISATION, "Fictional Rehearsal Investor", "fictional rehearsal investor", "axiom-rehearsal.invalid", stamp))
                db.execute("""INSERT INTO rankings VALUES (?, ?, 0, NULL, 'Fictional', '{}', '[]',
                              'Created solely for the Preview rehearsal.', '{}')""", (ORGANISATION, ORGANISATION))
        _ready = True
