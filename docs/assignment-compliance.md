# Assignment compliance

This review follows the eight functional requirements, seven agentic skills and six weighted criteria in the supplied assignment. The table describes implementation and independently observed evidence. Eligibility and panel evaluation scores require external judgment.

## Functional requirements

| Requirement | Status | Evaluation |
| --- | --- | --- |
| 1. Discover at least 30 organisations | Implemented and tested | The public-HTTP Arcadia run assessed 70 candidates and verified 55 identities, including organisations from public registers. Two alternate briefs exercised different filters. [Current retest](../TEST_REPORT.md) |
| 2. Verify active entities and retain working sources | Partial and tested | 50/55 Arcadia identities had a first-party operating signal or regulator listing. Undated descriptions can age. The test report records current link reachability separately from claim entailment. |
| 3. Enrich type, location, experience, likely cheque and role | Partial and tested | First-party transaction pages support the IFC diligence upgrade. The independently reviewed list also records SIDBI’s Trifecta sanctions and BIO’s completed Indian private-debt investment. Current cheque size remains unknown. |
| 4. Screen for fit and explain a top 15 | Independent diligence list complete. Automated ranking and eligibility partial | The public-HTTP Arcadia run ranked five diligence prospects, up from four. The independently researched shortlist scores 13 institutions and two channels. Current eligibility and willingness remain unverified. |
| 5. Choose message and channel | Complete for the independently reviewed list | Each record has a channel rationale and two practice drafts. The latest link recheck reached 12 of 15 public contact routes and 23 of 25 evidence URLs. [Link recheck](../outputs/agent-evaluation/independent-shortlist-link-recheck.json) |
| 6. Draft and gate email | Implemented and tested | Initial and follow-up drafts can be edited and separately approved. Changed drafts invalidate approval. Sandbox execution is transactional and deduplicated. Replies and opt-outs stopped follow-ups in isolated tests. |
| 7. Conduct AI voice qualification | Engineering workflow tested. Human validation pending | Synthetic browser microphone, offline transcription, interruption, reload and transcript export passed. Earlier paced simulation measured 181.7 seconds. Two genuine, separately approved practice conversations remain candidate deliverables. |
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
