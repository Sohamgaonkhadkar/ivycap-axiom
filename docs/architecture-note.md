# IvyCap Axiom · System design

A sourcing brief becomes a supervised investor research run for a fictional fund. Every run freezes the fund facts, filters and scoring policy. Public evidence, simulated deliveries and consented practice conversations have separate provenance.

| Decision | Implementation |
| --- | --- |
| Interpret and plan | Pydantic validates structured model output. LangGraph alternates planning and public search until coverage, repetition, cancellation or budget ends the loop. Tavily and Wikimedia are selectable acquisition paths. |
| Retrieve and verify | HTTPX retrieves bounded public sources. HTML and text PDFs produce attributable excerpts, content hashes and PDF page links. The verifier checks quoted text against the retrieved passage and independently reviews the proposed classification. |
| Qualify and rank | Server rules apply exclusions and six configurable scoring weights. Missing evidence remains visible. Historical LP commitments can support experience. Current cheque capacity and legal eligibility require separate evidence. |
| Prepare outreach | A model drafts an initial email and follow-up with a source-backed rationale. A critic and deterministic checks can request revision. Approved actions are bound to their version and destination. Suppression is checked again before sandbox delivery. |
| Answer and converse | The Research Assistant retrieves claims within the authorised fund scope, verifies citation IDs and quotations, and displays sources. New practice sessions can disclose an optional external text model. Consent, transcript versions and fund answers stay under server control. |
| Persist and recover | SQLite holds acquisition checkpoints, events, claims, rankings, actions and relationships. Production uses ETag-conditional private Blob snapshots. Checkpoint recovery skips completed checks. Preview uses disposable per-instance storage. |

The frontend shows backend events and provider modes. A missing credential selects an explicit local path. Model-assisted qualification, outreach and voice quality require separate live evaluation. Browser practice does not place external calls.
