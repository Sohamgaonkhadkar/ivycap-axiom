"""Run the end-to-end workflow in a temporary database and export one practice tracker row."""

import argparse
import csv
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep

from fastapi.testclient import TestClient

from backend.axiom import outreach, research, store
from backend.axiom.main import app


def run(client, output):
    def request(method, path, **kwargs):
        response = client.request(method, path, **kwargs)
        response.raise_for_status()
        return response

    def login(role):
        request("POST", "/api/auth/login", json={"username": role, "password": "axiom-demo"})

    login("manager")
    fund = request("POST", "/api/funds", json={**store.FUND, "name": "Arcadia Verification Fund (fictional)"}).json()
    fund_id = fund["id"]
    login("analyst")
    payload = {"fund_id": fund_id, "brief": research.DEFAULT_BRIEF, "target": 30, "exclusions": ["adb.org"]}
    interpretation = request("POST", "/api/research/interpret", json=payload).json()
    assert interpretation["exclusions"] == ["adb.org"]
    run_id = request("POST", "/api/research/runs", json=payload).json()["id"]
    deadline = monotonic() + 240
    while True:
        run = request("GET", f"/api/research/runs/{run_id}").json()
        if run["status"] not in {"queued", "running"}:
            break
        if monotonic() >= deadline:
            raise TimeoutError("The local research run exceeded four minutes")
        sleep(0.5)
    assert run["status"] in {"completed", "partial"}, run
    ranked = request("GET", "/api/investors", params={"fund_id": fund_id, "run_id": run_id, "ranked": True}).json()["items"]
    assert ranked, "No evidence-qualified practice prospect was available"
    investor = next((row for row in ranked if row["kind"] == "Direct prospect"), ranked[0])
    assert investor["strategy"]["personalisation_source"]["url"]
    print(f"Live research finished with {len(ranked)} assessed prospects. Using {investor['name']} for role-play.", flush=True)

    login("relations")
    actions = request("GET", "/api/outreach/actions", params={"fund_id": fund_id, "run_id": run_id}).json()
    actions = {item["action"]: item["id"] for item in actions if item["org_id"] == investor["id"]}
    voice = request("POST", "/api/voice/requests", json={"run_id": run_id, "org_id": investor["id"]}).json()["id"]
    assert client.post(f"/api/sandbox/email/{actions['initial']}/execute").status_code == 409
    assert client.post("/api/voice/sessions", json={"action_id": voice}).status_code == 409
    login("manager")
    for action in (*actions.values(), voice):
        request("POST", f"/api/approvals/{action}/approve", json={"note": "Synthetic verification only"})
    login("relations")
    delivery = request("POST", f"/api/sandbox/email/{actions['initial']}/execute").json()
    assert delivery["destination"] == outreach.SANDBOX
    assert request("POST", f"/api/sandbox/email/{actions['initial']}/execute").json()["id"] == delivery["id"]
    request("POST", f"/api/outreach/actions/{actions['follow_up']}/schedule", json={"days": 3})
    request("POST", f"/api/sandbox/inbox/{delivery['id']}/reply", json={"message": "Synthetic request to review the mandate"})
    assert client.post(f"/api/sandbox/email/{actions['follow_up']}/execute").status_code == 409
    session = request("POST", "/api/voice/sessions", json={"action_id": voice}).json()
    path = f"/api/voice/sessions/{session['id']}"
    for text in ("Yes, I consent", "We might consider 30 crore next quarter", "Could we schedule a meeting with a human partner?"):
        session = request("POST", path + "/turn", json={"text": text}).json()
    assert session["status"] == "completed" and session["outcome"]["meeting"]
    assert "Consent: Recorded" in request("GET", path + "/transcript").text
    request("PATCH", f"/api/relationships/{investor['id']}", params={"fund_id": fund_id},
            json={"owner": "Practice team", "next_action": "Review the proposed practice meeting"})
    tracker = request("GET", "/api/relationships/export", params={"fund_id": fund_id, "q": investor["name"],
                                                                  "channel": "voice"}).text
    rows = list(csv.DictReader(StringIO(tracker)))
    assert len(rows) == 1
    assert rows[0]["Stage"] == "Meeting proposed" and rows[0]["Scheduled follow-up UTC"] == ""
    assert rows[0]["Consented practice call summary"].startswith("Practice only.")
    assert rows[0]["Last practice interaction UTC"] and rows[0]["Owner"] == "Practice team"
    analytics = request("GET", "/api/analytics/overview", params={"fund_id": fund_id, "provenance": "practice"}).json()
    assert analytics["available"]
    output.mkdir(parents=True, exist_ok=True)
    tracker = tracker.replace(fund_id, "Arcadia Verification Fund (fictional)")
    (output / "outreach-tracker-practice.csv").write_text(tracker)
    result = {"workflow": "Live public sourcing and synthetic sandbox activity", "run_id": run_id,
              "run_status": run["status"], "counts": run["counts"], "organisation": investor["name"],
              "sandbox_only": True, "reply_stopped_follow_up": True, "voice_consent": True,
              "meeting_proposed": True, "tracker_rows_exported": len(rows), "practice_analytics_available": True}
    (output / "workflow-metrics.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="axiom-workflow-") as path:
        os.environ.update(AXIOM_STORAGE="sqlite", AXIOM_DEMO_MODE="true", AXIOM_DATABASE=str(Path(path) / "workflow.sqlite"))
        os.environ.pop("TAVILY_API_KEY", None)
        with TestClient(app) as client:
            run(client, args.output)


if __name__ == "__main__":
    main()
