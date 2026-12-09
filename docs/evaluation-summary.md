# IvyCap Axiom · Final test report

**Method.** Ran three natural-language briefs in isolated SQLite using live public HTTP sources and a separate end-to-end exercise through the public API interfaces. Rechecked distinct cited URLs via HTTP GET with one retry. Reviewed all 15 historical positions and both drafts per position. Tested deterministic answers against labelled prompts, then exercised browser audio with synthetic input. Identity, operating evidence, public prospect fit and eligibility are separate.

| Measurement | Observed result |
| --- | --- |
| Arcadia default | 70 candidates, 55 verified identities (78.6%), 50 with first-party operating evidence or a regulator listing (90.9% of verified), 44.7 seconds |
| Changed briefs | Domestic pensions 10/12 identities, 0 ranked and 1 exclusion applied in 18.1 s. Global development finance 3/7 identities, 0 ranked and 2 exclusions applied in 3.9 s. |
| Public-evidence fit | 4/55 screened prospects. Three potential competing managers and one channel partner. Zero passed the direct-public-fit gate. No verified Arcadia cheque, eligibility or intent. |
| Evidence and links | 241 claims across 83 URLs for Arcadia. 78/83 returned 2xx in the recheck, including 10/10 for ranked prospects. Across the current and historical sample, 83/91 returned 2xx. |
| Drafts | 30/30 historical drafts passed the financial guardrail, although they relied on broad angles. All 8 revised drafts passed the guardrail and trace to one checked first-party claim per prospect. |
| Voice | 12/12 labelled dialogue checks and 4/4 extraction checks in a paced 181.7 s synthetic practice. In-process API median 21.3 ms, max 56.8 ms. Clean/noisy local ASR samples took 3,227/1,440 ms. Silence returned blank and malformed audio returned 422. |
| Platform and safety | 53 backend tests, lint, Node 22 production build and 80 local role/route combinations passed. Chromium virtual microphone, interruption, denial, reconnect and export passed. Sandbox test covered separate approval/execution, one delivery, reply cancellation, voice and tracker. |
| Provider charges | ₹0 for measured research requests, or ₹0 paid-provider charge per verified identity. Hosting, labour and optional providers are outside this figure. |

**What changed.** A title or a live domain formerly sufficed too often for ranking. The revised gate requires attributable investment and geographic evidence, follows first-party links, records uncertainty, and distinguishes possible competitors. A consent-prefix bug and question-to-commitment mix-up were fixed. A filtered tracker export now reflects persisted events and cancellations.

**Three remaining weaknesses.** (1) Public-source and transaction coverage leaves a material gap against 15 decision-ready prospects. (2) Legal eligibility, cheque size and allocation intent generally require direct diligence. (3) Voice language remains deterministic and hosted microphone use depends on a compatible device. The automated scorecard is a regression sample. Two genuine consented practice sessions remain the controlling human check.

[Current evidence](../outputs/final-arcadia-research.json) · [Prior 15 reviewed](shortlist-review.md) · [Detailed checks](../TEST_REPORT.md)
