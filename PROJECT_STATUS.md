# Project status

IvyCap Axiom is an independent assignment demo. Arcadia Credit Partners and Arcadia Venture Debt Fund I are fictional. Public organisational evidence, synthetic employee operations and sandbox outreach have separate provenance.

## Evidence research release

- The app now produces a source-linked Arcadia diligence top 15 from a fresh public-HTTP run. Eligibility, available commitment and current mandate remain subjects for human review. [App shortlist](outputs/agent-evaluation/arcadia-app-shortlist.csv)

- Production runs use the original Arcadia brief through the authenticated workflow. The verification report tracks evidence coverage, diligence ranks by role, provider-reviewed drafts and the sandbox checks. [Production verification](TEST_REPORT.md#production-release-verification)
- The release on `main` includes structured brief interpretation, bounded public search, checkpoint recovery, claim-level review and scoped Research Assistant answers. The GitHub and Vercel release checks are recorded in the test report. [Release verification](TEST_REPORT.md#production-release-verification)
- The public-HTTP Arcadia retest verified 55 of 70 identities and ranked five for diligence. The local Qwen retest verified 69 of 81 identities and returned two supported Arcadia statements. Its mandate screen yielded zero ranks and zero reviewed draft pairs. [Measured results](docs/evaluation-summary.md) · [Live model artifacts](outputs/agent-evaluation/qwen-retest/)
- The independent 15-prospect list contains public evidence, component scores, channel decisions and 30 practice drafts. Current eligibility and capacity remain open. [Diligence shortlist](outputs/arcadia-top-15-diligence.md)

## Earlier refinement verification

- Added a separate [15-prospect diligence shortlist](outputs/arcadia-top-15-diligence.md) with first-party deal evidence, score components, and 30 sandbox drafts. The strongest venture-debt comparators are IFC and SIDBI. The list includes two distribution channels. Arcadia-specific eligibility and current mandates remain open.
- Updated discovery to follow official registry links and group candidates by direct fit, competing managers and distribution partners. The updated Arcadia run verified 55 identities and screened four diligence prospects. Public evidence did not establish an eligible direct allocator or a ₹25 crore commitment. [Measured results](docs/evaluation-summary.md)
- Verified three live briefs, a local browser voice workflow with virtual audio, and an isolated workflow from a new fund to the tracker CSV. Passed 53 backend tests and all 80 local role and route checks. [Reproduction and artifacts](outputs/verification/README.md)
- Completed the original assignment crosswalk, individual review of the historical shortlist, practice-call guide and technical ownership exercises. [Assignment checklist](docs/assignment-compliance.md)

## Submission audit, 9 December 2026 IST

- Synced GitHub through `534eac6` before applying the audit fixes. The original local frontend checkout was preserved.
- Compared the seeded case facts against the original assignment PDF supplied by the recruiter. The recruiter’s email gives the submission deadline as 10 December 2026 EOD IST. The PDF uses an older 30 November date.
- Reworked Historical Analytics with a readable responsive chart, period and scope filters, visible KPIs, filter-aware exports, and separate states for zero activity, unavailable data and request failure. Undefined rates display as unavailable. Monthly synthetic history is a fixed demonstration dataset. Team & workload reflects current fictional task changes.
- Research Assistant searches saved claims by organisation or topic, shows actual source excerpts, and links to live discovery. Tests cover repeat and revised searches, no match, no saved evidence and request recovery.
- Fixed brief parsing around organisation abbreviations and malformed amounts. Corrected approval validation for equivalent numeric formats, preserved follow-up scheduling on repeat approval, and linked consented voice outcomes to tracker next actions. Consent withdrawal discards participant content from the active practice session.
- The archived default run found 80 candidates and verified 66 organisation identities, with 238 claims, 65 source URLs, 15 ranked prospects and 30 drafts. All 65 recorded URLs responded to a recheck after one retry. The archived run has 30 registry records and 25 first-party operating signals, with operating status open for 11 others. Identity, operating evidence, investing activity and legal eligibility are distinct.
- An isolated live pension brief verified 10 organisations using 30 claims and applied one explicit exclusion. One entry point was unavailable. The live run passed on Vercel, and an isolated end-to-end workflow exercised approval, sandbox delivery, reply cancellation, voice qualification, the tracker and reporting.
- All 16 routes were visually reviewed in Chromium at 1440, 1100 and 390 pixels. The test suite and release checks are summarised in [TEST_REPORT.md](TEST_REPORT.md).

## Role-based workspace release

- Centralised page and operation permissions across the five accounts. Added role-specific overview metrics, scoped analytics and exports, HR-only synthetic reporting, manager team and audit views, and a restricted-route screen.
- Fund Managers can approve practice actions. Investor Relations can edit and execute approved actions. The analyst workspace exposes research and public evidence without draft access.
- Updated the GitHub presentation, role matrix, architecture diagrams, demonstration script and four screenshots. Both the UI and API use the policy from the authenticated session. [Role verification](TEST_REPORT.md#role-based-access-verification)

## Hosting and open items

The public site is [IvyCap Axiom](https://ivycap-axiom.vercel.app). Vercel hosts the frontend, FastAPI and private Blob-backed SQLite under one project. Email goes to the internal sandbox. Voice runs in the browser, with typed replies or optional offline transcription. Vercel runs future follow-up maintenance daily.

The assignment still requires two genuine, consented practice-call recordings or transcripts and a 3–5 minute demo video. Automation outputs are QA fixtures. Verify the original submission materials before sending. Cheque size, actual allocation intent, legal eligibility and transaction-level history remain unknown when a credible public source does not establish them. The catalogue has uneven coverage by category, including corporate treasuries. Live collection and search interpretation are bounded. Optional Tavily was not used for audited runs.
