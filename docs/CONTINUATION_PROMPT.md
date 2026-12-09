# Continuation prompt for the next Codex agent

Continue the existing IvyCap Axiom assignment from the pushed branch. I will supply the original assignment brief as a separate Markdown file. Use that brief for product requirements and this prompt for the starting state, evidence, and order of work. Implement and verify the remaining scope. Keep making progress through independent work when infrastructure is blocked.

## Establish the checkpoint

- Repository: `https://github.com/Sohamgaonkhadkar/ivycap-axiom`. Branch: `feat/evidence-research-graph`.
- In the existing Cloud environment the checkout is `/workspace/work/ivycap`. If your environment is fresh, clone the repository and check out the branch. Fetch first and inspect status, the tracking commit and recent history. Preserve any newer user changes.
- Read `HANDOVER.md` from the latest checkpoint section, then `AGENTS.md`, `TEST_REPORT.md`, `docs/assignment-compliance.md` and the original brief. Prior milestone entries in the handover are historical.
- `main` was last observed at `e0d014a`. Public Vercel health last reported `87a8fee07604254a2f0636e808e0b2d37672535a`. The work is on a development branch. A protected preview can be READY while production still serves an older release.

## What you inherit

The branch implements validated Gemini and OpenAI calls, bounded LangGraph search planning, Tavily or Wikimedia public search, an evidence-gap search, HTML and bounded PDF extraction, claim-level citations, a second-pass claim review, acquisition checkpoints, fund-specific scoring, reviewed draft pairs, cited Research Assistant responses, and model-assisted practice dialogue. Existing backend approvals, role checks, mock delivery and suppression still govern actions. The latest code changes add review of published current LP cheque ranges, a consent and opt-out fix for stale active-session turns, and an API integration test with stubbed provider and search outputs.

Start with these code paths:

| Responsibility | Entry point |
| --- | --- |
| Brief and provider settings | `backend/axiom/brief.py`, `model.py`, `.env.example` |
| Graph, budgets and public sources | `backend/axiom/discovery_graph.py`, `research.py`, `public_search.py`, `sources.py` |
| Claim attribution, verification and scoring | `backend/axiom/evidence.py`, `pdf_text.py`, `claim_review.py`, `research.py` |
| Draft review, approval and suppression | `backend/axiom/draft_agent.py`, `outreach.py` |
| Scoped assistant and voice practice | `backend/axiom/assistant.py`, `voice.py`, `voice_agent.py`, `speech.py` |
| Checkpoints and deployment | `backend/axiom/store.py`, `blob_storage.py`, `api/index.py`, `vercel.json` |
| Evidence and tests | `outputs/agent-evaluation/`, `scripts/verify_provider.py`, `scripts/verify_research.py`, `scripts/verify_workflow.py`, `tests/` |

## First priority · demonstrate actual provider-assisted discovery

1. Read `outputs/agent-evaluation/live-provider-smoke.json`. A real Gemini Preview build successfully interpreted two of three briefs, produced one Nordic query, returned four public leads via two successful Wikimedia requests, and extracted a synthetic participant's ₹40 crore and next-quarter answer. There is no verified-organisation result, reviewed draft pair, cited answer or observed second search in that run. The domestic pension interpretation used its rule-based fallback. A separate human-selected query led to first-party identity evidence for Nordic Investment Bank outside the seed catalogue. Keep those two experiments distinct.
2. Reproduce locally with an authorised `GEMINI_API_KEY` or `OPENAI_API_KEY` if available. Otherwise use the authenticated Vercel connector to inspect Preview configuration and build logs. Gemini was configured for Preview only. No Tavily key was observed, so Wikimedia is an available default. Verify the actual provider response and model version before claiming success. Keep credential values and participant text out of commits, prompts, screenshots and logs.
3. Run the real authenticated launch route against isolated data and record the exact brief, mode, model, search queries and work done. Capture verified public URLs, excerpts, rejection reasons, ranking results, and any approved-for-review draft pair. Update the provider smoke to record per-lead rejection reasons. The earlier smoke skips nonqualifying records, making the failure hard to diagnose. Investigate errors, invalid structured JSON and shortfalls. Use known-official tests as controls while proving that discovery can surface unseen organisations without a fixed list.
4. Run the default Arcadia brief and at least two meaningfully different briefs through the normal workflow. Try alternate queries against primary institutional sources. Review graph branching, retries and the reserved follow-up search. During review distinguish regulator evidence for identity and activity, investor or allocator role, mandate fit, historical allocation, and current cheque-size range. Exercise the fallback and exhausted-budget paths. Keep SQLite and the existing private Blob production setup.

## Then close the deliverables

- **Research and shortlist.** The deterministic default benchmark assessed 70 candidates, verified 55 identities, found 50 operating or registry evidence records and ranked only four diligence prospects. It established no eligible direct allocator. Aim for at least 30 verified organisations and a well-supported top 15 when evidence permits. The checked-in 15-prospect diligence shortlist was independently researched. Use it as a comparator or reference, with its provenance, and never relabel it as generated output. Keep unknown capacity and unproven eligibility visible. The new cheque range parser recognises supported INR ranges in crore, and an upper end reaching the threshold supplies a scale signal only. No prospective commitment follows from AUM or a historical deal.
- **Outreach and assistant.** Prove an evidence-linked first email and follow-up pass both semantic and deterministic checks before entering the approval queue. Confirm versioned human approval and suppression are enforced at execution. Run the Research Assistant against a real scoped run and verify answer citations against original excerpts. Record abstention or human-review outcomes where appropriate.
- **Voice and tracker.** Exercise consent, multiple answers, correction, withdrawal, opt-out and a meeting request through the normal browser/API path. Voice assistance is opt-in through `AXIOM_VOICE_MODEL=true` with provider disclosure to new sessions. Use synthetic inputs for developer verification. The candidate must personally collect the two genuine voice practice calls and record the demo. Preserve scoped transcript exports and the exact downstream tracker values.
- **Verification and release.** Rerun pytest, frontend lint and build. Rerun desktop and mobile against the built revision. The ad hoc mobile pass from the previous session failed to locate the overview heading, so wait for authenticated navigation before measuring. Test hosted routes, persisted jobs and permissions in isolation. Use existing authenticated Vercel access. Automatic approval review blocked connector operations that create or reuse a publicly accessible protection share link. Keep deployment protection enabled. File-based deployment to Preview worked when Git-source deployment returned a Vercel 429 attributed to the GitHub API. Preview normally uses disposable local SQLite. Exercise production-like Blob only with isolated storage, and preserve public production data. Before declaring production updated, verify the exact served SHA and smoke tests. Record technical blockers and what revision actually ran.
- **Documentation and exports.** Update `HANDOVER.md`, `TEST_REPORT.md`, one-page notes and the assignment crosswalk with measured results. Preserve the three evidence categories of public research, synthetic tests and genuine participant practice. Commit and push meaningful verified milestones to the existing development branch. Finish with a requirements-by-status summary that links to code, data and deployment evidence.

## Reproduce the checks

Run from the repository root. In the existing Cloud workspace, `/workspace/work/axiom-venv/bin/python` already has the local dependencies. For a new environment, follow the README and install `requirements-dev.txt`.

```sh
python -m pytest -q
npm ci --prefix frontend
npm run lint --prefix frontend
npm run build --prefix frontend
python -m scripts.verify_research /tmp/axiom-http
python -m scripts.verify_research /tmp/axiom-model --live-model
python -m scripts.verify_provider
python -m scripts.verify_workflow /tmp/axiom-workflow
```

The first research command is the deterministic public-HTTP baseline. Model-mode skips should be explicit. Keep new run data in a temporary directory until you confirm it is suitable for publication. The Chromium role suite is `tests/verify_workspaces.py`. The synthetic microphone path uses `tests/verify_voice_browser.py`, local Faster Whisper and FFmpeg/Flite. The existing handover and README have setup details. Preserve sandbox-only delivery and genuine human approvals throughout.
