# Test report

## Final verification

See the [one-page report](docs/evaluation-summary.md) for the current results and the [requirement matrix](docs/assignment-compliance.md) for scope. The previous verification entries below describe historical builds and datasets.

The final revision ran `python -m pytest -q` (53 passed), frontend ESLint, and a Node 22 production build. `tests/verify_workspaces.py` passed all 80 role and route combinations locally and on the final Vercel release `87a8fee`. The overview, tracker, voice and discovery screens also passed local checks at 390, 1100 and 1440 pixels. A fresh checkout reached readiness in 79 seconds with a reused npm download cache. The [handover](HANDOVER.md#production-verification) records the release's API and tracker permission checks. Run the following commands from the repository root to reproduce the engineering checks.

```sh
python -m scripts.verify_research /tmp/axiom-research --archived outputs/arcadia-research.json
python -m scripts.verify_workflow /tmp/axiom-workflow
AXIOM_WHISPER_MODEL=/path/to/faster-whisper-base.en python -m scripts.verify_voice /tmp/axiom-voice.json --audio --pace-seconds 16
python tests/verify_workspaces.py --base-url http://127.0.0.1:3000 --chromium /usr/bin/chromium
python tests/verify_voice_browser.py --base-url http://127.0.0.1:3000 --chromium /usr/bin/chromium --sample /path/to/synthetic.wav
```

For browser tests, initialise and seed only a disposable local database with `store.initialise()` followed by `scripts.seed_vercel.seed_public_research()`. For the voice browser check, enable the local Whisper model and use a Flite or locally rendered WAV containing “We are interested in private credit. We can consider thirty crore next quarter.” The integration tests use temporary data. Genuine calls and transcripts are outside these checks.


The submission audit ran on 9 December 2026 IST. The original five-page PDF and the recruiter’s email informed the acceptance checks. The SPA build requires Node.js 22+, and the API supports Python 3.11+.

## Research measurements

| Measurement | Arcadia default brief | Indian pension managers with one exclusion |
|---|---:|---:|
| Candidates assessed | 80 | 12 |
| Organisation identities verified | 66 | 10 |
| Verification rate | 82.5% | 83.3% |
| Evidence records | 238 | 30 |
| Distinct source URLs | 65 | 1 |
| Ranked prospects | 15 | 10 |
| Outreach drafts | 30 | 20 |
| Unavailable candidate entry points | 14 | 1 |
| Exclusion matches | 0 | 1 |
| Elapsed time | 36.6 seconds | 8.1 seconds |

The initial run matched organisations to first-party identity signals or official lists. It recorded 30 regulator listings, 25 official operating-presence signals, and 11 verified identities with insufficient evidence to assess current operations. Twenty organisations had a source referencing an investment activity category and 27 had an accessible public organisational contact route. A source reference to India indicates a connection, which may be weaker than a published allocation mandate. An organisation may appear in the verification directory with an unknown category or operating status. The 15 ranking positions exclude unclassified candidates. All candidates lack evidence of willingness to commit INR 25 crore to the fictional fund.

The separate run excluded LIC Pension Fund Limited and returned a different prospect set. The deployment used public RBI, IRDAI, PFRDA and first-party pages. Optional provider calls were disabled. [Default research export](outputs/arcadia-research.json)

## Submission audit checks

- The automated suite covers authentication, roles and expired sessions, immutable fund snapshots, malformed and ambiguous briefs, public-source parsing and redirects, timeouts versus zero matches, deduplication, cancellations, approval safety, concurrent delivery, follow-up suppression, voice consent and withdrawal, report filters and database reopen.
- The UI audit exercised all 16 routes in Chromium at 1440, 1100 and 390 pixels. Analytics checks covered every preset, custom ranges, employee and department filters, reported subtotals, export parity, failed loading and retry. Research checks covered recommendations, saved evidence excerpts, another query, no results, retry and session expiry.
- A fresh isolated workflow created a fund with a ₹30 crore minimum and sourced a pension brief with an explicit HDFC Pension Management Co. Ltd exclusion. It verified 10 organisations and generated 30 claims from one public regulator list. One entry point was unavailable. The workflow checked a linked source, shortlist arithmetic and two drafts per ranked organisation. It blocked unapproved delivery, delivered an approved draft idempotently to the internal inbox, cancelled an approved future follow-up after a simulated reply, and carried an approved, consented voice outcome through the tracker and channel-filtered report. No real recipient was contacted.
- The same scoped brief ran in a protected Vercel deployment using its own private Blob database. It confirmed 10 identities, one exclusion and the visible source shortfall. The default public site uses its original database path. Application restart and redeployment preserve records.
- Rechecked all 65 distinct archived URLs. 64 responded on the first pass. Catamaran’s URL responded on a subsequent request. Link checks establish reachability in the audit environment. They do not independently verify every statement, legal eligibility or a willingness to invest.
- Local Faster Whisper and Flite had previously passed controlled speech tests. Hosted microphone capture now requires on-device recognition and an installed language pack. The audit exercised typed dialogue. The hosted on-device microphone and genuine participant calls remain unverified.

The installed FastAPI TestClient and AnyIO plugin emit upstream deprecation warnings. See the [one-page evaluation summary](docs/evaluation-summary.md) for the main limitations.

## Role-based access verification

**Automated result.** 40 pytest cases passed. The suite signs in under each role and checks authorised and denied read and write routes. It covers fund creation and editing, research execution and cancellation, approval decisions, draft editing, sandbox execution, scheduled follow-up, voice read and execute permissions, transcripts, reports, suppressions, relationship edits, team assignments and restricted credential rotation.

The approved handoff test used a Fund Manager to approve the actions and Investor Relations to deliver a sandbox email, schedule and cancel a follow-up after a simulated reply, and complete a consented typed voice session. Audit records identify the role accounts that made the approval and execution. Pre-approval execution returns a workflow conflict for an authorised operator. The wrong role receives 403.

| Account | Allowed browser routes | Restricted direct URLs | Scope checks |
| --- | ---: | ---: | --- |
| Administrator | 16 | 0 | Full pipeline, operational history and audit |
| Investment Analyst | 11 | 5 | Research dashboard, evidence-only JSON, public research history and read-only fund settings |
| Fund Manager | 16 | 0 | Approval controls, read-only outreach and voice views, fund-team filter, investment audit and no execution |
| Investor Relations | 13 | 3 | Practice dashboard and reports, editable drafts, read-only approvals and approved execution |
| HR Manager | 5 | 11 | Team tasks and synthetic reports without fund labels, investor data, activity or exports |

The Chromium script signs in using independent browser contexts. It compares the sidebar with the expected pages, visits all 16 URLs as every role, checks representative controls, and opens and inspects a role-scoped report download. It also produces the four README screenshots. [Browser verification script](tests/verify_workspaces.py)

**Release verification.** The browser matrix passed locally and on the public Vercel release. Each run covered 80 role and route combinations, including 19 direct denials. The public alias served the new static bundle, and protected APIs returned HTTP 401 when called anonymously. The deployment was built from `2d25633`. [Live release](https://ivycap-axiom.vercel.app)

**Documentation verification.** A fresh environment completed the documented dependency install, frontend build, FastAPI startup, OpenAPI load and demo sign-in. Chromium loaded the ten Mermaid frames on GitHub, and the diagrams also rendered as SVG in an independent Mermaid check. The four screenshots, repository links and matching permission matrices were verified. [README](README.md) · [Architecture](ARCHITECTURE.md)

### Reproduce locally

Install the development requirements and build the frontend as described in the [README](README.md). Use a separate test database so that expected seed records are present.

```bash
python -m pytest -q
export AXIOM_DATABASE="$PWD/data/rbac-qa.sqlite"
python -c 'from backend.axiom import store; from scripts.seed_vercel import seed_public_research; store.initialise(); seed_public_research()'
python -m uvicorn backend.axiom.main:app --host 127.0.0.1 --port 3000
```

In another terminal, install Playwright Chromium or point the script at an installed Chromium executable.

```bash
python -m playwright install chromium
python tests/verify_workspaces.py --base-url http://127.0.0.1:3000
```

The public hosted demo uses sample accounts with a shared dataset. Keep confidential or genuine participant records in a restricted installation. [Live release](https://ivycap-axiom.vercel.app)

## Development branch verification · 10 December 2026 IST

On the upgraded branch, 66 backend tests passed, including structured model fixtures, PDF page references, conflicting evidence, recovery, citation checks and a late opt-out following an earlier reply. ESLint and the TypeScript/Vite production build passed. Five-role Chromium checks passed for all 80 route/role combinations. Chromium captured a synthetic microphone sample; Faster Whisper transcribed it and an exported practice transcript survived session reload. These results do not measure conversation quality with human participants.

Three public HTTP runs in temporary SQLite produced 55/70, 10/12 and 3/7 verified identities. Six selected role labels from the earlier documented review matched six of six present organisations. This small historical classification check does not assess current eligibility or rank precision. All 241 default-run claims had an excerpt and URL. A separate role-play workflow produced a tracker CSV with reported capacity and timeline.

Reproduce locally with `python -m pytest -q`, `npm run lint --prefix frontend`, `npm run build --prefix frontend`, `python -m scripts.verify_research /tmp/axiom-eval` and `python -m scripts.verify_workflow /tmp/axiom-workflow`. Use `--live-model` on the research benchmark for configured-provider comparison. `python -m scripts.verify_provider` runs a smaller live-provider exercise and prints aggregate results. Public site content, provider latency and search coverage can change between runs.
