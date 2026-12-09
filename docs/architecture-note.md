# IvyCap Axiom · Design note

**Purpose.** Axiom supports public institutional research and supervised outreach rehearsal for the fictional Arcadia Venture Debt Fund I. Human approval and the participant’s consent govern all practice communications.

| Responsibility | Implementation and rationale |
| --- | --- |
| Brief and orchestration | The parser extracts geography, categories, commitment, sectors and exclusions, then snapshots the fund and queues one bounded run. A stage log, terminal partial state and cancellation make failures visible. |
| Public acquisition | The worker reads regulator directories, follows first-party organisation and mandate links, and checks configured official entry points. Tavily can add search leads when configured. Lead priority and search hints do not establish facts. |
| Evidence and qualification | The verifier attaches source URLs, excerpts and retrieval times. A role, operating signal, geographic footprint and relevant experience are distinct checks. Duplicates and ambiguous shared domains are handled before ranking. |
| Ranking and outreach | A visible points schedule scores supported signals. Unknown cheque size earns zero capacity points. The message references a particular cited claim, and the role distinguishes direct diligence, distribution and possible competing managers. |
| Practice voice | Local Faster Whisper base.en handles speech-to-text where configured. FFmpeg/Flite or on-device browser speech provides output. The dialogue itself uses approved fund facts, consent and typed state. It offers a practice next step without scheduling an external appointment. |

React and FastAPI share an origin. SQLite provides transactional approvals, deliveries, voice sessions and relationship events. The hosted adapter conditionally writes the private Blob snapshot to avoid silent overwrites. Server-side role checks and versioned approvals protect the sandbox. Public page content is untrusted evidence. It cannot invoke sending, set eligibility or change application rules.

No generative model or paid search was used in the measured research runs. The observed paid-provider research expense was **₹0 per verified identity** for those runs. This excludes hosting, electricity, labour and any separate bill for a configured paid provider. Automated voice checks used synthetic audio. Human participants control their own consent and exports.

[System diagrams](../ARCHITECTURE.md) · [Measured evaluation](evaluation-summary.md)
