"""Seed a new Vercel demo database from the checked-in public research export."""
import json

from backend.axiom import store


def seed_public_research():
    archive = json.loads((store.ROOT / "outputs" / "arcadia-research.json").read_text())
    run = archive["run"]
    with store.connect(write=True) as db:
        if store.one(db, "SELECT 1 FROM runs WHERE id=?", (run["id"],)):
            return False
        fund = store.one(db, "SELECT facts FROM funds WHERE id=?", (run["fund_id"],))
        db.execute("""INSERT INTO runs(id,fund_id,user_id,brief,parsed,fund_snapshot,status,stage,target,counts,
                      created_at,finished_at,cancel) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,0)""",
                   (run["id"], run["fund_id"], "admin", run["brief"], store.encode(run["parsed"]),
                    fund["facts"], run["status"], run["stage"], run["target"], store.encode(run["counts"]),
                    run["created_at"], run["finished_at"]))
        db.execute("INSERT INTO run_events(run_id,stage,detail,created_at) VALUES (?,?,?,?)",
                   (run["id"], run["stage"], "Imported the original, source-linked public research run.", run["finished_at"]))
        for record in archive["investors"]:
            org = record["organisation"]
            db.execute("""INSERT OR IGNORE INTO organisations(id,name,canonical_name,domain,category,region,kind,website,verified_at)
                          VALUES (?,?,?,?,?,?,?,?,?)""",
                       tuple(org[key] for key in ("id","name","canonical_name","domain","category","region","kind","website","verified_at")))
            if not store.one(db, "SELECT 1 FROM organisations WHERE id=?", (org["id"],)):
                raise ValueError("A published organisation conflicts with a pre-existing record")
            db.execute("""INSERT INTO rankings(run_id,org_id,score,position,eligibility,breakdown,missing,explanation,strategy)
                          VALUES (?,?,?,?,?,?,?,?,?)""",
                       (run["id"], org["id"], org["score"], org["position"], org["eligibility"],
                        store.encode(org["breakdown"]), store.encode(org["missing"]), org["explanation"], store.encode(org["strategy"])))
            for claim in record["claims"]:
                db.execute("""INSERT INTO claims(run_id,org_id,type,value,url,title,excerpt,published_at,retrieved_at,reliability,status,confidence)
                              VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                           (run["id"], org["id"], *(claim[key] for key in ("type","value","url","title","excerpt","published_at",
                                                                          "retrieved_at","reliability","status","confidence"))))
            db.execute("""INSERT OR IGNORE INTO relationships(org_id,fund_id,stage,updated_at) VALUES (?,?,'Verified',?)""",
                       (org["id"], run["fund_id"], org["verified_at"]))
            db.execute("""INSERT INTO relationship_events(org_id,fund_id,action,detail,provenance,created_at)
                          VALUES (?,?,'Research verified','Recorded evidence from the original live run.','live',?)""",
                       (org["id"], run["fund_id"], org["verified_at"]))
            for draft in record["drafts"]:
                db.execute("""INSERT INTO actions(id,run_id,org_id,fund_id,action,channel,subject,body,status,created_at,updated_at)
                              VALUES (?,?,?,?,?,'email',?,?,'pending',?,?)""",
                           (store.uid(), run["id"], org["id"], run["fund_id"], draft["action"], draft["subject"],
                            draft["body"], run["finished_at"], run["finished_at"]))
    return True


if __name__ == "__main__":
    if not store.uses_blob() or not store.demo_mode():
        raise SystemExit("This script requires an explicitly configured Vercel demo database")
    store.ensure_blob_ready()
    print("Published research seeded." if seed_public_research() else "Published research was already present.")
