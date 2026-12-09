# Test report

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
