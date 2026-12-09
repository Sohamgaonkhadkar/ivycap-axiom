# Test report

## Production release verification

The release combines the evidence-research implementation through `46e0daf7a09e3ea133fc3cad55f7efa75a3286e7` with the documentation on `main`. All 76 backend tests passed, along with frontend lint and the production build. An isolated database seeded by the previous production revision migrated successfully and retained its 66 organisations, 238 claims, 30 actions and 66 relationships.

Runtime verification checks the commit in the public health response, database readiness, SPA routes and unauthenticated access to protected exports. [GitHub main](https://github.com/Sohamgaonkhadkar/ivycap-axiom/tree/main) · [Live revision](https://ivycap-axiom.vercel.app/api/health)

## Retest on 10 December 2026 IST

Implementation `8fb0cf32fc2bf04c86ba31f5fd7d0314fb85a767` was reproduced from branch checkpoint `f97364a55e0e56f2cc09d589f8bd65063b915cd1`. Three public-HTTP briefs ran through the authenticated launch route using fresh SQLite. Arcadia assessed 70 candidates, verified 55 identities and retained 245 claims. Fifty identities had a regulator listing or operating evidence. Five qualified for further diligence, including one direct prospect, three potential competing managers and one distribution channel. Across the three runs, 80 of 85 distinct cited URLs responded with HTTP success. [Run metrics](outputs/agent-evaluation/public-http-retest-metrics.json) · [Arcadia export](outputs/agent-evaluation/arcadia-http-retest.json)

The new direct diligence prospect was IFC. The first-party disclosure records an India-domiciled fund, an approved limit of up to US$25 million equivalent and investment status. The press release describes IFC's investment in Trifecta Venture Debt Fund IV and the Series A and later borrower focus. The actual amount drawn, current cheque capacity, Arcadia-specific willingness and legal eligibility remain unknown. [IFC disclosure](https://disclosures.ifc.org/project-detail/SII/50841/trifecta-iv) · [IFC announcement](https://www.ifc.org/en/pressroom/2025/trifecta-capital-s-support-for-startups-innovation-youth-employment-and-economic-g)

The separately researched shortlist has 15 diligence entries and 30 practice drafts. Recheck reached 23 of 25 evidence URLs and 12 of 15 organisational routes. The M&G evidence endpoints, Calvert contact, M&G contact and DEG office page were unavailable to this run. These are access results. [Independent shortlist](outputs/arcadia-top-15-diligence.md) · [Link recheck](outputs/agent-evaluation/independent-shortlist-link-recheck.json)

### Authenticated local model retest

`scripts.verify_research` signed in to the product API against fresh SQLite and ran Qwen2.5-3B-Instruct Q4_K_M via llama.cpp b6635, with four CPU threads, an 8,192-token context and a bounded 90-second request limit. The GGUF SHA-256 was `626b4a6678b86442240e33df819e00132d3ba7dddfe1cdc4fbb18e0a9615c62d`. The model returned Both with India and Global in the Arcadia interpretation. An evidence call completed in 53.4 seconds, exceeding the former 15-second request limit. [Local reproduction](README.md#local-open-weight-research)

Arcadia completed with a partial result in 385.7 seconds of worker time. The run assessed 81 candidates, verified 69 identities and saved 296 claims. Sixty-three identities had a regulator listing or operating signal. Two Wikimedia HTTP requests succeeded. The sole new candidate, China–Pakistan Economic Corridor, failed official retrieval. The planner stopped on a repeated query or invalid category, including on the gap-planning attempt. Four candidates completed semantic review before the stage stopped. No rank or draft pair passed the live workflow. [Arcadia event stream](outputs/agent-evaluation/qwen-retest/arcadia-events.json) · [Run summary](outputs/agent-evaluation/qwen-retest/arcadia-summary.json)

Research Assistant answered “What sources show 360 ONE Asset?” with two statements citing saved claims 2 and 5. The test checked quote containment, URL equality and run scope. The underlying source describes 360 ONE’s asset management services and lists its registered business address. This verifies the numbered-statement review path with the local model. [Official source](https://www.360.one/asset)

The domestic pension brief verified 10 of 14 identities, retained both exclusions and returned three checked statements. Neither new search lead verified. The global development finance brief verified 28 of 36 identities after the model expanded its requested actor type into six categories. It found first-party identity evidence for the Council on Energy, Environment and Water beyond the seed catalogue. The recorded evidence left its investor type unclassified and its mandate unqualified. Both briefs completed with zero ranks and zero model-reviewed pairs. [Pension evidence](outputs/agent-evaluation/qwen-retest/domestic-pension-research.json) · [Development finance evidence](outputs/agent-evaluation/qwen-retest/global-dfi-research.json)

Across all three Qwen runs, 119 of 132 cited URLs returned HTTP success. Seven statements passed automated citation controls. Manual review found support for six statements. One CEEW statement cited a headline about India's energy future as evidence for the organisation's identity. The headline was present in the source excerpt and the semantic reviewer accepted it, although it supplied no identity evidence. [Qwen aggregate metrics](outputs/agent-evaluation/qwen-retest/research-metrics.json) · [CEEW assistant output](outputs/agent-evaluation/qwen-retest/global-dfi-summary.json)

Manual review identified a false `Mandate conflict` classification on IFC's announcement of a positive investment in Trifecta. Its exact quote supports historical diligence. The classification is retained in the historical experiment as a known error. Follow-up code at `ddf86d8f5c619e932aa35dc4e74eae40e3373b94` rejects this category when the quoted passage lacks explicit restriction language.

A separate live IFC control exercised the draft writer and critic with fresh first-party evidence from the deterministic diligence run. The critic found unsupported wording about IFC's interest, placeholder contacts, repetition and implied current capacity. The bounded revision produced no accepted pair. The control created no approval-queue action. [Draft control](outputs/agent-evaluation/qwen-retest/known-source-draft-control.json)

### Browser and sandbox verification

All 76 backend tests passed. Regression coverage includes the loopback timeout and credential boundary, dual-scope interpretation, quote and statement review, attribution of a public transaction, and rejection of unsupported conflict labels. Frontend lint and build passed on Node 24. Chromium passed all 80 desktop role and route checks and all 16 administrator routes at 390 px without page overflow. The synthetic microphone path passed with Faster Whisper and Flite. An isolated fund-to-tracker check recorded an approved sandbox delivery, reply suppression, an approved and consented synthetic meeting request and a scoped CSV export. [Workflow metrics](outputs/agent-evaluation/workflow-retest-metrics.json) · [Practice tracker CSV](outputs/agent-evaluation/outreach-tracker-retest.csv)

Public Vercel health returned revision `87a8fee07604254a2f0636e808e0b2d37672535a`. Public readiness returned 200 and the anonymous tracker export returned 401. Authenticated Vercel metadata showed the Gemini preview as the latest deployment on the feature branch, READY at source revision `e2f72bf2740e121a71b09928d894afc0819a186f`. Its health route redirected to deployment authentication. [Health](https://ivycap-axiom.vercel.app/api/health) · [Historical preview](https://vercel.com/gaonkhadkarsoham2006-5043/ivycap-axiom/7M1X94kRTd2hPVLD1gT1gShFHY2h)

## Earlier final verification

See the [one-page report](docs/evaluation-summary.md) for the current results and the [requirement matrix](docs/assignment-compliance.md) for scope. The verification entries below describe historical builds and datasets.

The earlier release passed 53 backend tests, frontend ESLint and a Node 22 production build. `tests/verify_workspaces.py` passed all 80 role and route combinations locally and on Vercel release `87a8fee`. The overview, tracker, voice and discovery screens also passed local checks at 390, 1100 and 1440 pixels. A fresh checkout reached readiness in 79 seconds with a reused npm download cache. The [handover](HANDOVER.md#earlier-production-verification) records the API and tracker permission checks. Run the following commands from the repository root to reproduce the engineering checks.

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
