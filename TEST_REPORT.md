# Test report

Tests ran on 9 December 2026 IST using Python 3.12, Node.js 24 in Cloud, and headless Chromium for browser integration. The SPA requires Node.js 22+ to build, and the API supports Python 3.11+. The original assignment PDF was unavailable. The supplied text defined the acceptance checks.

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

## Automated and browser checks

- `python -m pytest -q` passed 20 tests. Tests cover role enforcement, CSRF, fund configuration, rankings, HTML evidence, redirect refusal, deduplication, research cancellation, approval hash invalidation, destination validation, concurrent delivery idempotency, timed follow-ups, simulated replies, opt-outs, consent and practice transcripts, analytics, and database persistence.
- `npm run build --prefix frontend` passed strict TypeScript, unused symbol checks, and the production Vite build.
- Ruff passed the error and unused-import checks over the backend and tests.
- Headless Chromium loaded all 14 workspace routes and verified responsive navigation and the absence of horizontal page overflow at 390 px.
- Local offline Faster Whisper transcribed three generated speech probes correctly in about 1.64 seconds for the first clip and 0.48–0.52 seconds after warm-up. Probes covered a returns question, a commitment and timeline, and an opt-out. These probes exercise audio input. Consenting human practice transcripts remain outstanding.
- The browser walkthrough verified live ranking details and visible evidence, individual approval, sandbox delivery, and the local inbox. The test also started an approved voice session, played the disclosure, recorded consent, transcribed a controlled microphone input, verified the spoken-return guard, recorded a permanent practice opt-out, exported the transcript, and checked the relationship state. The voice test used an isolated database.

The installed FastAPI TestClient and AnyIO plugin emitted upstream deprecation warnings. No test failed in the final unit and API run.

See [the one-page evaluation summary](docs/evaluation-summary.md) for the three principal remaining weaknesses.

## Frontend redesign regression checks

- Vite and TypeScript production build passed. All 20 FastAPI application and logic tests passed.
- Chromium opened 16 workspace routes. It checked the entry image, command search and investor detail links, directory pagination and sorting, Reports downloads, Settings, the outreach editor, pipeline board, and 390 px mobile navigation. Password sign-in and HR restrictions were verified.
- The browser workflow passed individual approval, sandbox delivery, voice consent, audio playback, microphone transcription with a generated test input, transcript export, opt-out and analytics filters. Practice testing used an isolated database.
- The Vercel configuration loaded locally with a test HTTPS origin and generated API and SPA rewrites. A Vercel deployment still requires the live backend origin.

## Backend deployment packaging

The FastAPI container passed readiness, demo sign-in, fund listing and report download checks. An authenticated session remained valid after restarting the container with its data volume mounted. The Vercel CLI compiled the Vite configuration locally. Public deployment requires an authorized Vercel account and a reachable HTTPS backend.
