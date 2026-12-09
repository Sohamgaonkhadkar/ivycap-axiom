"""Run live public sourcing in temporary SQLite and export the observed evidence."""

import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time

from fastapi import HTTPException
from fastapi.testclient import TestClient
import httpx

from backend.axiom import evidence, outreach, store
from backend.axiom.main import app
from backend.axiom.research import DEFAULT_BRIEF, WEIGHTS


CASES = (
    ("arcadia", DEFAULT_BRIEF, (), 30),
    ("domestic-pension", "Find only Indian pension investors that can consider INR 25 crore.",
     ("HDFC Pension Management Co. Ltd.", "sbipensionfunds.com"), 10),
    ("global-dfi", "Find international development finance institutions with healthcare or climate investment experience.",
     ("British International Investment", "adb.org"), 8),
)


def verify_links(urls):
    def one(url):
        for attempt in range(2):
            try:
                with httpx.stream("GET", url, timeout=10, follow_redirects=True) as response:
                    if response.is_success or attempt:
                        return url, response.status_code
            except httpx.HTTPError as error:
                if attempt:
                    return url, type(error).__name__
        raise RuntimeError("Unexpected source check state")

    with ThreadPoolExecutor(max_workers=8) as pool:
        return dict(pool.map(one, sorted(urls)))


def research_cases(client, directory):
    summaries = {}
    links = set()
    for name, brief, exclusions, target in CASES:
        payload = {"brief": brief, "exclusions": exclusions, "target": target}
        response = client.post("/api/research/runs", json=payload)
        response.raise_for_status()
        run_id = response.json()["id"]
        deadline = time.monotonic() + 240
        while True:
            result = client.get(f"/api/research/runs/{run_id}").json()
            if result["status"] not in {"queued", "running"}:
                break
            if time.monotonic() >= deadline:
                raise TimeoutError(f"{name} did not finish within four minutes")
            time.sleep(0.5)
        data = client.get(f"/api/research/runs/{run_id}/export?format=json")
        data.raise_for_status()
        snapshot = data.json()
        directory.joinpath(f"{name}-research.json").write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n")
        prospect_rows = [record for record in snapshot["investors"] if record["organisation"]["position"] is not None]
        compiled = []
        for row in prospect_rows:
            organisation = row["organisation"]
            assert organisation["strategy"]["public_evidence_fit"]
            assert sum(organisation["breakdown"].values()) == organisation["score"]
            assert all(0 <= value <= WEIGHTS[key] for key, value in organisation["breakdown"].items())
            assert not any(store.normal_name(organisation["name"]) == store.normal_name(name)
                           or organisation["domain"] == name for name in exclusions)
            citations = {claim["url"] for claim in row["claims"]}
            assert organisation["strategy"]["personalisation_source"]["url"] in citations
            for draft in row["drafts"]:
                try:
                    outreach.validate_message(draft["subject"], draft["body"], store.FUND, organisation["name"])
                    compiled.append({"organisation": organisation["name"], "action": draft["action"], "guardrail": "pass"})
                except HTTPException as error:
                    compiled.append({"organisation": organisation["name"], "action": draft["action"], "guardrail": error.detail})
            if organisation["strategy"].get("drafting_mode") == "Human drafting required":
                assert not row["drafts"]
            else:
                assert len(row["drafts"]) == 2
        assert [row["organisation"]["score"] for row in prospect_rows] == sorted(
            (row["organisation"]["score"] for row in prospect_rows), reverse=True)
        links.update(claim["url"] for row in snapshot["investors"] for claim in row["claims"])
        summaries[name] = {"status": result["status"], "scope": result["parsed"]["scope"],
                           "categories": result["parsed"]["categories"], "exclusions": result["parsed"]["exclusions"],
                           "counts": result["counts"], "draft_checks": compiled}
        print(name, result["status"], result["counts"], flush=True)
    return summaries, links


def reference_metrics(snapshot):
    reference = Path(__file__).resolve().parents[1] / "outputs/agent-evaluation/reference-roles.csv"
    with reference.open() as handle:
        reference_rows = list(csv.DictReader(handle))
    observed = {row["organisation"]["domain"]: row["organisation"]["kind"] for row in snapshot["investors"]}
    compared = [r for r in reference_rows if r["domain"] in observed]
    claims = [claim for row in snapshot["investors"] for claim in row["claims"]]
    return {"reference_provenance": "Six previously reviewed historical roles. Direct prospect means diligence only.",
            "reference_size": len(reference_rows), "reference_present": len(compared),
            "role_matches": sum(row["expected_role"] == observed[row["domain"]] for row in compared),
            "claims_total": len(claims), "claims_with_excerpt_and_url": sum(bool(c["url"] and c["excerpt"]) for c in claims)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--archived", type=Path, help="Also recheck links from an earlier evidence export")
    parser.add_argument("--live-model", action="store_true", help="Use the configured model with Tavily or Wikimedia")
    args = parser.parse_args()
    if args.live_model and not (os.getenv("OPENAI_API_KEY") or os.getenv("GEMINI_API_KEY")):
        parser.error("--live-model requires OPENAI_API_KEY or GEMINI_API_KEY")
    args.output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="axiom-research-evaluation-") as data:
        os.environ.update(AXIOM_DATABASE=str(Path(data) / "evaluation.sqlite"), AXIOM_DEMO_MODE="true", AXIOM_STORAGE="sqlite")
        if not args.live_model:
            for variable in ("TAVILY_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY"):
                os.environ.pop(variable, None)
        with TestClient(app) as client:
            client.post("/api/auth/login", json={"username": "admin", "password": "axiom-demo"}).raise_for_status()
            summaries, links = research_cases(client, args.output)
    if args.archived:
        links.update(claim["url"] for row in json.loads(args.archived.read_text())["investors"] for claim in row["claims"])
    status = verify_links(links)
    payload = {"measured_at_utc": datetime.now(UTC).isoformat(), "provider": "Configured live model" if args.live_model else "Public HTTP and regulator sources, no paid requests",
               "arcadia_reference": reference_metrics(json.loads((args.output / "arcadia-research.json").read_text())),
               "runs": summaries, "source_link_status": status}
    args.output.joinpath("research-metrics.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    print(f"Source links responding successfully: {sum(isinstance(value, int) and 200 <= value < 300 for value in status.values())}/{len(status)}")


if __name__ == "__main__":
    main()
