"""Run the five-role browser route and control checks against a seeded demo."""

import argparse
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

PAGES = {
    "/dashboard": "Executive overview", "/funds": "Fund management", "/discovery": "AI discovery",
    "/investors": "Investor directory", "/ranking": "Investor ranking", "/outreach": "Outreach studio",
    "/approvals": "Approval centre", "/voice": "AI voice practice", "/relationships": "Relationship tracker",
    "/analytics": "Historical analytics", "/team": "Team & workload", "/reports": "Reports",
    "/research": "Research assistant", "/evaluation": "Evaluation", "/audit": "Safety & audit",
    "/settings": "Settings",
}
DENIED = {
    "admin": set(), "manager": set(),
    "analyst": {"/outreach", "/approvals", "/voice", "/team", "/audit"},
    "relations": {"/team", "/evaluation", "/audit"},
    "hr": set(PAGES) - {"/dashboard", "/analytics", "/team", "/reports", "/settings"},
}
REPORTS = {
    "admin": ["synthetic", "live", "practice"], "analyst": ["live"], "manager": ["live", "practice"],
    "relations": ["practice"], "hr": ["synthetic"],
}
BADGES = {"synthetic": "Synthetic operations data", "live": "Live research data",
          "practice": "Practice outreach data"}
KPI = {"admin": "Pending approvals", "analyst": "Ranked prospects", "manager": "Pending approvals",
       "relations": "Executed practice actions", "hr": "Open tasks"}


def check_role(browser, base, role, screenshots, ignore_https_errors):
    with browser.new_context(viewport={"width": 1440, "height": 1000},
                             reduced_motion="reduce", ignore_https_errors=ignore_https_errors) as context:
        page = context.new_page()

        def visit(path):
            page.goto(base + path, wait_until="domcontentloaded")

        def capture(name):
            if screenshots:
                page.screenshot(path=screenshots / f"{name}.png", animations="disabled")

        visit("/")
        page.get_by_role("combobox", name="Workspace role").select_option(role)
        page.get_by_role("button", name="Enter demo workspace").click()
        expect(page.get_by_role("heading", name=PAGES["/dashboard"])).to_be_visible()
        nav = page.get_by_role("navigation", name="Workspace navigation")
        expected = set(PAGES) - DENIED[role]
        actual = set(nav.get_by_role("link").evaluate_all("(links) => links.map(link => link.pathname)"))
        assert actual == expected, (role, expected - actual, actual - expected)

        errors, denied_requests = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("response", lambda response: denied_requests.append(response.url)
                if "/api/" in response.url and response.status in (401, 403) else None)

        for path, heading in PAGES.items():
            visit(path)
            if path in expected:
                expect(page.get_by_role("heading", level=1)).to_have_text(heading)
                expect(page.get_by_text("Access restricted", exact=True)).to_have_count(0)
            else:
                expect(page.get_by_text("Access restricted", exact=True)).to_be_visible()
                expect(page.get_by_role("heading", name=heading, exact=True)).to_have_count(0)

        visit("/dashboard")
        expect(page.get_by_text(KPI[role], exact=True)).to_be_visible()
        if role == "admin":
            expect(page.get_by_role("button", name="Verified organisations", exact=False)).to_contain_text("66")
            capture("executive-overview")
        if role == "hr":
            expect(page.get_by_label("Active fund")).to_have_count(0)
            expect(page.get_by_text("Arcadia Venture Debt Fund I", exact=True)).to_have_count(0)
            expect(page.locator(".overview-metrics strong").first).to_have_text("5")
            capture("hr-overview")
        if role == "analyst":
            expect(page.get_by_text("Pending approvals", exact=True)).to_have_count(0)
        if role == "relations":
            expect(page.get_by_role("heading", name="Recent practice activity")).to_be_visible()
            expect(page.get_by_text("Ranked prospects", exact=True)).to_have_count(0)

        visit("/analytics")
        expect(page.get_by_role("heading", name=PAGES["/analytics"])).to_be_visible()
        source = page.get_by_label("Data source", exact=True)
        if len(REPORTS[role]) > 1:
            expect(source.locator("option")).to_have_count(len(REPORTS[role]))
            assert source.locator("option").evaluate_all("(options) => options.map(option => option.value)") == REPORTS[role]
        else:
            expect(source).to_have_count(0)
        expect(page.get_by_text(BADGES[REPORTS[role][0]], exact=True)).to_be_visible()

        visit("/reports")
        export = page.get_by_role("button", name="Export summary")
        expect(export).to_be_enabled()
        with page.expect_download() as download:
            export.click()
        report = download.value.path().read_text()
        assert f"Data source {REPORTS[role][0]}" in report
        if role == "hr":
            assert "Arcadia" not in report and "Fictional team operations" in report
        expect(page.get_by_role("heading", name="Research evidence")).to_have_count(
            1 if role in {"admin", "analyst", "manager"} else 0)

        if role != "hr":
            visit("/funds")
            name = page.get_by_label("Fund name", exact=True)
            if role in {"admin", "manager"}:
                expect(name).to_be_editable()
            else:
                expect(name).to_be_disabled()
            visit("/discovery")
            expect(page.get_by_role("button", name="Start live research")).to_have_count(0 if role == "relations" else 1)
        if role in {"admin", "manager", "relations"}:
            visit("/approvals")
            # This checks the exact same displayed action under different role profiles.
            page.get_by_role("button", name="Review initial for Alteria Capital", exact=True).click()
            drawer = page.get_by_role("dialog")
            expect(drawer.get_by_label("Subject")).not_to_be_editable()
            expect(drawer.get_by_role("button", name="Approve action")).to_have_count(0 if role == "relations" else 1)
            if role == "manager":
                capture("approval-centre")
            visit("/outreach")
            subject = page.get_by_label("Subject", exact=True)
            expect(subject).to_be_visible()
            if role == "manager":
                expect(subject).not_to_be_editable()
            else:
                expect(subject).to_be_editable()
            visit("/voice")
            expect(page.get_by_role("button", name="Request voice approval")).to_have_count(0 if role == "manager" else 1)
        if role in {"manager", "hr"}:
            visit("/team")
            expect(page.get_by_role("button", name="Assign task", exact=True)).to_have_count(1 if role == "hr" else 0)
            expect(page.get_by_role("button", name="Maya Sen", exact=False)).to_have_count(1 if role == "hr" else 0)
        if role == "analyst":
            visit("/research")
            page.get_by_role("button", name="Which development finance institutions appear?").click()
            expect(page.locator(".research-result blockquote").first).to_be_visible()
            capture("research-assistant")

        assert not errors, (role, errors)
        assert not denied_requests, (role, denied_requests)
        page.get_by_label("Account menu").click()
        page.get_by_role("button", name="Sign out", exact=True).click()
        expect(page.get_by_role("button", name="Enter demo workspace")).to_be_visible()
        print(f"{role}: {len(expected)} allowed and {len(DENIED[role])} restricted routes", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:3000")
    parser.add_argument("--chromium", help="Use an installed Chromium instead of Playwright's bundled browser")
    parser.add_argument("--screenshots", type=Path, help="Capture screenshots to this directory")
    parser.add_argument("--ignore-https-errors", action="store_true", help="Use only for a browser runner with a separate CA trust store")
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium)
        for role in DENIED:
            check_role(browser, args.base_url.rstrip("/"), role, args.screenshots, args.ignore_https_errors)
        browser.close()


if __name__ == "__main__":
    main()
