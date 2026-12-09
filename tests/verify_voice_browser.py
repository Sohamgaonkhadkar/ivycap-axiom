"""Verify audio capture, permission denial, and reopening a practice session on a local demo."""

import argparse
from pathlib import Path
import re
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


def verify(browser, base):
    with browser.new_context(permissions=["microphone"]) as context:
        page = context.new_page()
        page.goto(base, wait_until="domcontentloaded")
        page.get_by_role("button", name="Enter demo workspace").click()
        expect(page.get_by_role("heading", name="Executive overview")).to_be_visible()
        api = context.request
        investors = api.get(base + "/api/investors?ranked=true").json()["items"]
        org = investors[0]
        voice = api.post(base + "/api/voice/requests", data={"run_id": org["run_id"], "org_id": org["id"]})
        assert voice.ok
        action_id = voice.json()["id"]
        assert api.post(base + f"/api/approvals/{action_id}/approve", data={"note": "Synthetic browser audio check"}).ok
        page.goto(base + "/voice", wait_until="domcontentloaded")
        page.get_by_role("button", name="Start", exact=True).click()
        expect(page.get_by_text("Confirm participant consent")).to_be_visible()
        expect(page.get_by_role("button", name="Start microphone")).to_have_count(0)
        page.get_by_role("button", name="Consent and continue").click()
        playback = page.get_by_role("button", name="Play assistant voice").last
        playback.click()
        page.get_by_role("button", name="Interrupt").click()
        expect(page.get_by_role("button", name="Interrupt")).to_have_count(0)
        page.get_by_role("button", name="Start microphone").click()
        expect(page.get_by_role("button", name="Stop microphone")).to_be_visible()
        page.wait_for_timeout(6500)
        with page.expect_response(lambda reply: reply.url.endswith("/transcribe"), timeout=30000) as audio:
            page.get_by_role("button", name="Stop microphone").click()
        assert audio.value.ok, audio.value.status
        expect(page.get_by_role("textbox", name="Practice reply")).to_have_value(
            re.compile(r"private credit.*next quarter", re.I), timeout=10000
        )
        print("Chromium MediaRecorder uploaded the virtual microphone sample. Local ASR populated the review field.")

        page.reload(wait_until="domcontentloaded")
        page.get_by_role("button", name=f"Open practice session for {org['name']}").click()
        expect(page.get_by_role("textbox", name="Practice reply")).to_have_value("")
        page.evaluate("""() => {
          navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException("Denied", "NotAllowedError"))
        }""")
        page.get_by_role("button", name="Start microphone").click()
        expect(page.get_by_text("Microphone access failed. Check permissions or type your reply.")).to_be_visible()
        page.get_by_role("textbox", name="Practice reply").fill("We may consider 30 crore next quarter")
        page.get_by_role("button", name="Send", exact=True).click()
        expect(page.get_by_text("We may consider 30 crore next quarter")).to_be_visible()
        page.get_by_role("button", name="End session").click()
        expect(page.get_by_text("Practice outcome")).to_be_visible()
        with page.expect_download() as item:
            page.get_by_role("link", name="Export transcript").click()
        path = item.value.path()
        assert "Consent: Recorded" in path.read_text() and "We may consider 30 crore next quarter" in path.read_text()
        print("Reload recovered the session. Simulated microphone denial left typed input and transcript export available.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:3313")
    parser.add_argument("--chromium")
    parser.add_argument("--sample", required=True, type=Path)
    args = parser.parse_args()
    if urlsplit(args.base_url).hostname not in {"127.0.0.1", "localhost"}:
        parser.error("This check writes synthetic practice data and runs only against a local demo.")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium, args=[
            "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", "--autoplay-policy=no-user-gesture-required",
            f"--use-file-for-fake-audio-capture={args.sample.resolve()}",
        ])
        verify(browser, args.base_url.rstrip("/"))
        browser.close()


if __name__ == "__main__":
    main()
