# IvyCap Axiom architecture

## Application and storage

The browser runs a React and TypeScript SPA. Vite builds its static bundle. FastAPI serves the bundle, authenticated REST endpoints, and generated exports on one origin locally. The public Vercel project serves the Vite bundle and same-origin FastAPI Python function. It stores private SQLite snapshots in Vercel Blob with conditional writes. Local installations use SQLite in WAL mode. The database stores funds and immutable run snapshots, users and expiring sessions, research jobs and events, organisations and citations, rankings, outreach actions and approval versions, sandbox deliveries, voice sessions, suppressions, relationship history, and operations activity. Foreign keys and uniqueness constraints protect relationships, candidate identities, delivery idempotency, and action scope.

| Area | Implementation |
|---|---|
| Workspace, evidence, outreach, and operations screens | `frontend/src/shell.tsx`, `overview.tsx`, `dashboard.tsx`, `research.tsx`, `communications.tsx`, `operations.tsx` |
| Runtime and HTTP routes | `backend/axiom/main.py`, `api.py`, `schemas.py` |
| Persistence and synthetic operations | `backend/axiom/store.py` |
| Collection and evidence checks | `backend/axiom/sources.py`, `evidence.py` |
| Brief interpretation, ranking and drafting | `backend/axiom/research.py` |
| Approvals and exactly-once local execution | `backend/axiom/outreach.py` |
| Practice dialogue and offline speech | `backend/axiom/voice.py`, `speech.py` |

## Sourcing flow

The workflow parses the brief, selects geography and category scope, constructs bounded query variants, and reads live public regulators and first-party websites. A worker processes up to eight independent sources at once. HTML parsing extracts relevant text while discarding executable page elements. Only trusted, pinned HTTPS source domains are fetched or followed. Request timeouts, response size limits, and a public DNS check bound the fetch path. Membership in a regulatory list, first-party operating statements, and unknown operating status appear as distinct assessments.

The workflow canonicalises organisation domains and names, merges supported evidence, records uncertain possible matches, and excludes suppressed entities. Scoring considers experience, evidence of capacity, geographic alignment, strategic fit, evidence quality, and a verified public contact route. Unverified components contribute zero. Source evidence supports the assessment and personalisation angle, while an eligible investor decision remains with a human. A channel partner has a distribution-focused strategy. The run shows exactly how many verified organisations and ranked prospects the budget found.

A deterministic draft service uses the run's fund facts and assessment-specific angles to prepare initial and follow-up emails. The application records source excerpts, retrieval time, verification status, reliability and confidence. The run records structured progress and failures. A process restart marks an active run as interrupted. Completed research remains in SQLite.

## Approval, voice and access

Administrator and fund manager roles review outreach. Every approval binds the action, version, reviewer, channel and server-configured practice destination. Editing clears approval. Execution rechecks the approved hash, suppression, destination, and follow-up timing inside a write transaction. A unique delivery constraint keeps retries idempotent. The scheduler creates local sandbox deliveries. A simulated reply or opt-out suppresses follow-ups.

The voice state machine discloses AI identity and requests participation and transcript consent. It retrieves approved facts from the fund snapshot and applies deterministic handling for return questions, next steps, opt-outs, and stopping. Optional offline speech processes a bounded microphone turn. A compatible browser can use on-device recognition, and the participant reviews the text before submitting. Withdrawing consent during a session discards recorded participant content. Only consented text and practice outcomes are persisted.

Password hashes use scrypt. Cookie sessions are HTTP-only and roles are checked on API routes. HR access is limited to synthetic team operations. Audit events record decisions and practice execution. Backend business data and synthetic metrics retain separate provenance. Reporting uses IST date boundaries for live and practice event timestamps.

## Scale and limitations

The demo runs one research job at a time per database. Vercel stores job progress independently of the browser and prevents conflicting snapshot updates. Team workload and seeded historical operations use separate synthetic records. The hosted maintenance job runs daily. Public page quality varies, so the demo surfaces missing or inaccessible sources. The available brief includes no return information, and eligibility and commitment capacity require further diligence. See [the one-page note](docs/architecture-note.md) for the submission summary.
