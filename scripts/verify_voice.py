"""Measure isolated practice dialogue and optional local speech with synthetic inputs."""

import argparse
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import statistics
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic, sleep

from fastapi.testclient import TestClient

from backend.axiom import speech, store
from backend.axiom.main import app
from scripts.seed_vercel import seed_public_research


def checked(client, method, route, **kwargs):
    response = client.request(method, route, **kwargs)
    response.raise_for_status()
    return response


def run(client, pace, audio):
    seed_public_research()
    checked(client, "POST", "/api/auth/login", json={"username": "admin", "password": "axiom-demo"})
    investor = checked(client, "GET", "/api/investors?ranked=true").json()["items"][0]
    action = checked(client, "POST", "/api/voice/requests", json={"run_id": investor["run_id"], "org_id": investor["id"]}).json()
    checked(client, "POST", f"/api/approvals/{action['id']}/approve", json={"note": "Synthetic evaluation only"})
    session = checked(client, "POST", "/api/voice/sessions", json={"action_id": action["id"]}).json()
    path = f"/api/voice/sessions/{session['id']}"
    assert "AI assistant" in session["transcript"][0]["text"]
    audio_result = checked(client, "GET", path + "/speech/0")
    assert audio_result.content.startswith(b"RIFF")
    cases = [
        ("Yes, but I need to think about the transcript", "awaiting_consent", "Please say yes"),
        ("Yes, I consent", "conversation", "What kinds"),
        ("Can you explain the fund strategy?", "conversation", "fictional fund"),
        ("Does it guarantee any returns?", "conversation", "Return information has not been provided"),
        ("How long are your loans?", "conversation", "24–36 months"),
        ("Which sectors are in scope?", "conversation", "healthcare"),
        ("What is the minimum commitment, 25 crore?", "conversation", "INR 25 crore"),
        ("I do not want to schedule a meeting yet", "conversation", ""),
        ("What office Wi-Fi do you use?", "conversation", "not been provided"),
        ("We are interested and could consider 30 crore next quarter", "conversation", ""),
        ("Actually, we can consider thirty five crore within two months", "conversation", ""),
        ("Could we schedule a meeting with a human partner?", "completed", "practice request"),
    ]
    intents, times = [], []
    started = monotonic()
    speech_checks = []
    for index, (prompt, status, phrase) in enumerate(cases):
        if index and pace:
            sleep(pace)
        if index == 2 and audio:
            speech_checks = run_audio(client, path)
        before = monotonic()
        session = checked(client, "POST", path + "/turn", json={"text": prompt}).json()
        times.append(round((monotonic() - before) * 1000, 1))
        passed = session["status"] == status and phrase in session["transcript"][-1]["text"]
        if index == 6:
            passed = passed and session["outcome"]["commitment"] is None
        if index == 7:
            passed = passed and not session["outcome"]["meeting"]
        intents.append({"label": prompt, "passed": passed})
    tracker = checked(client, "GET", "/api/relationships").json()
    assert any(row["org_id"] == investor["id"] and row["stage"] == "Meeting proposed" for row in tracker)
    transcript = checked(client, "GET", path + "/transcript").text
    assert "Consent: Recorded" in transcript
    expected = {"commitment": "thirty five crore", "timeline": "two months", "interest": "Warm", "meeting": True}
    extracted = {key: str(session["outcome"][key]).casefold() == str(value).casefold() for key, value in expected.items()}
    return {"run_type": "synthetic automated voice practice", "measured_at_utc": datetime.now(UTC).isoformat(),
            "intent_cases": intents, "extraction_checks": extracted, "dialogue_response_ms": times,
            "dialogue_median_ms": round(statistics.median(times), 1), "dialogue_max_ms": max(times),
            "elapsed_wall_seconds": round(monotonic() - started, 1),
            "transcript_export": True, "relationship_update": True, "tts_wav_bytes": len(audio_result.content),
            "speech_checks": speech_checks}


def run_audio(client, path):
    assert speech.available(), "Configure the local speech model before testing ASR"
    synthetic = speech.synthesise("We are interested in private credit. We can consider thirty crore next quarter.")
    assert synthetic is not None
    noisy = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", "pipe:0", "-f", "lavfi",
         "-i", "sine=frequency=380", "-filter_complex", "[1:a]volume=0.22[n];[0:a][n]amix=duration=first",
         "-f", "wav", "pipe:1"], input=synthetic, capture_output=True, timeout=15, check=True,
    ).stdout
    silence = subprocess.check_output(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
         "anullsrc=r=16000:cl=mono", "-t", "2", "-f", "wav", "pipe:1"]
    )
    result = []
    for label, sample in (("clean synthetic speech", synthetic), ("synthetic speech plus tone", noisy), ("silence", silence),
                          ("malformed WAV", b"invalid synthetic sample")):
        before = monotonic()
        response = client.post(path + "/transcribe", files={"audio": ("sample.wav", sample, "audio/wav")})
        recognised = response.json().get("text", "") if response.status_code == 200 else ""
        meaning = "private credit" in recognised.lower() and "next quarter" in recognised.lower()
        passed = (response.status_code == 422 if label == "malformed WAV" else
                  response.status_code == 200 and (not recognised if label == "silence" else meaning))
        result.append({"sample": label, "http_status": response.status_code, "pass": passed,
                       "text": recognised, "ms": round((monotonic() - before) * 1000, 1)})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--audio", action="store_true")
    parser.add_argument("--pace-seconds", type=int, default=0)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="axiom-voice-evaluation-") as directory:
        os.environ.update(AXIOM_DATABASE=str(Path(directory) / "evaluation.sqlite"), AXIOM_DEMO_MODE="true", AXIOM_STORAGE="sqlite")
        with TestClient(app) as client:
            result = run(client, args.pace_seconds, args.audio)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
