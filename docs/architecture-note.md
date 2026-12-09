# IvyCap Axiom · System design

A sourcing brief becomes a supervised investor research run for a fictional fund. Every run freezes the fund facts, filters and scoring policy. Public evidence, simulated deliveries and consented practice conversations have separate provenance.

| Decision | Implementation |
| --- | --- |
| Interpret and plan | Pydantic validates the brief and preserves explicit India-and-global scope. LangGraph alternates model planning and public search, with a reserved search for evidence gaps. Wikimedia or Tavily supplies public leads. |
| Retrieve and verify | HTTPX fetches bounded HTML and text PDFs. SQLite retains excerpts, hashes and PDF page links. First-party transaction pages supplement discovery. A second model pass reviews exact quotes and proposed classifications. |
| Qualify and rank | Server rules apply exclusions and six configurable scoring weights. A historical deal supports diligence. A manager's own Indian credit activity supports conflict review. Current mandate, cheque capacity and legal eligibility require separate evidence. |
| Prepare outreach | A model drafts and critiques a pair against a specific claim. Gemini constrains the response schema. Approval binds to the message version and destination. Execution rechecks suppression and delivers to the sandbox. |
| Answer and converse | Research Assistant validates claim IDs and quotes before returning cited answers. Voice practice checks local English packs and supports Gemini audio with separate participant consent. The user reviews text before submitting each microphone turn. |
| Persist and recover | SQLite holds acquisition checkpoints, events, claims, rankings, actions and relationships. Production uses ETag-conditional private Blob snapshots. Checkpoint recovery skips completed checks. Preview uses disposable per-instance storage. |

**Model and cost.** The CPU retest uses Qwen2.5-3B-Instruct Q4_K_M through llama.cpp with bounded inference. Hosted Gemini and OpenAI are optional. The local model, Wikimedia, sandbox email and offline speech incur ₹0 in provider fees per worked prospect. Hosted usage costs, compute costs and reviewer time remain unmeasured. The exercise made zero real investor contacts.

The split keeps judgement in the model and eligibility, permissions, financial rules and side effects in auditable code. React shows persisted decisions and source links for review.
