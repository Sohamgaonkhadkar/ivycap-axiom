# Assignment compliance

This review follows the eight functional requirements, seven agentic skills and six weighted criteria in the supplied assignment. The table describes implementation and independently observed evidence. Eligibility and panel evaluation scores require external judgment.

## Functional requirements

| Requirement | Status | Evaluation |
| --- | --- | --- |
| 1. Discover at least 30 organisations | Implemented and tested | Three substantially different briefs ran on the same version. The Arcadia benchmark discovered 70 candidates and verified 55 identities. The benchmark includes public register results beyond the predefined catalogue. |
| 2. Verify active entities and retain working sources | Partial and tested | 50/55 had a first-party operating signal or regulator listing. This is the evidence observed, and undated operating copy can age. The current Arcadia recheck returned 2xx for 78/83 URLs. All ranked prospect citations responded. |
| 3. Enrich type, location, experience, likely cheque and role | Partial and tested | The independently reviewed shortlist records first-party transaction amounts where disclosed, including SIDBI’s Trifecta sanctions, IFC’s disclosed limit, and BIO’s completed Indian private-debt investment. Current cheque size remains unknown. |
| 4. Screen for fit and explain a top 15 | Manual shortlist complete. Automated ranking and eligibility still partial | The independently researched shortlist scores 13 institutional prospects and two distribution channels. The earlier automated benchmark screened four prospects. Legal eligibility, current mandate and willingness require further diligence. |
| 5. Choose message and channel | Complete for the reviewed top 15 | Each organisation has a channel rationale, evidence and an initial plus a follow-up sandbox draft. Two cases need a fresh public contact check. The automated run and prior archival recommendations remain separately documented. |
| 6. Draft and gate email | Implemented and tested | Initial and follow-up drafts can be edited and separately approved. Changed drafts invalidate approval. Sandbox execution is transactional and deduplicated. Replies and opt-outs stopped follow-ups in isolated tests. |
| 7. Conduct AI voice qualification | Engineering workflow tested. Human validation pending | 181.7 seconds of paced synthetic practice, explicit disclosure and consent, synthetic browser microphone capture, offline ASR/TTS, fund questions, corrected amount and timeline, meeting proposal, transcript and tracker. Collect two separately approved genuine practice transcripts. |
| 8. Maintain the outreach tracker | Implemented and tested | A new fictional fund completed an isolated live-to-sandbox workflow. The resulting CSV records practice status, outcome, last interaction, owner, next action and cancelled follow-up. |

## Seven agentic skills

| Skill | Evidence and limit |
| --- | --- |
| Agent design | The bounded research worker, evidence retriever, ranking rules and approval state machine have separate inputs and outputs. LangGraph routes bounded model-planned searches. File-based tests cover routing, independent quote checks and budget stops. Live-mode verification is tracked in the evaluation report. |
| Sourcing from the web | Live public registers and official sites support three briefs. The registry-linked discovery path has a regression test. The optional paid provider was disabled during live measurements. |
| Personalisation logic | Revised messages use an attached claim, role and channel rationale. The 30 historical messages varied mainly by strategy angle and remain labeled historical. |
| Voice agent quality | Offline ASR/TTS and deterministic dialogue passed synthetic speech and interruption checks. Natural participant performance still needs human review. |
| Safety and rules | Approval binds to exact contents and destination. Synthetic fixtures cover versioning, declines, suppression, retries, concurrent requests, financial claims and malicious webpage text. |
| Evaluation | Raw metrics distinguish candidate, identity, operating-signal and public-fit denominators. Human ground truth for qualification and intent is still absent. |
| Ownership | Repository, design and technical reference identify exact files and live exercises. Interview performance requires the candidate’s demonstration. |

## Weighted evaluation criteria

| Criterion | Weight | Evidence for the evaluator |
| --- | ---: | --- |
| Agent design | 20% | [Design note](architecture-note.md) and explicit tool/rule boundaries |
| Sourcing quality | 20% | [Public-evidence top 15](../outputs/arcadia-top-15-diligence.md), [verified list](../outputs/verified-organisations.csv) and [automated source export](../outputs/final-arcadia-research.json) |
| Outreach judgement | 15% | [Channel decisions and 30 sandbox drafts](../outputs/arcadia-top-15-diligence.md#prospect-notes-and-sandbox-drafts) and [tracker export](../outputs/verification/outreach-tracker-practice.csv) |
| Voice agent quality | 15% | [Measured results](evaluation-summary.md) and [human practice instructions](practice-calls.md) |
| Safety and rules | 15% | [Verification steps](../TEST_REPORT.md), backend role checks and local sandbox evidence |
| Ownership and live modification | 15% | [Technical reference](technical-ownership.md) and runnable verification scripts |

The candidate retains responsibility for the two genuine practice calls, consented transcript exports, the demo recording and submission.
