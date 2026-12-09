# IvyCap Axiom architecture

Axiom uses a single React workspace and a FastAPI application. The two layers share an origin. The API owns authorisation, evidence processing and transitions that affect outreach. Arcadia is the fictional fund in the assignment. Public research, synthetic staff operations and practice activity have separate provenance.

## Research execution

The FastAPI preview and launch endpoints share structured brief interpretation. The LangGraph planner receives the approved constraints and observed domains. Its only acquisition tool runs a bounded query. MediaWiki and Wikidata provide a public alternative to Tavily. Discovery events include the actual query and returned domain count. A further query can target gaps found after first-party source checks.

The retrieval layer accepts HTML and text-based PDFs and stores claim-level excerpts. PDF extraction runs in a time- and memory-bounded process. SQLite stores the content digest and a PDF page URL alongside the claim. The verification pass rejects invented excerpts and records supported, outdated or conflicting assessments. The scoring policy belongs to the immutable fund snapshot. Conflicting mandate evidence blocks shortlist inclusion.

A research checkpoint contains the acquisition plan, completed source labels, verified records and counters. Recovery checks the run owner, terminal status, cancellation flag, active jobs and two-resume limit. Production uses conditional Blob snapshots. Preview uses per-instance disposable SQLite. A cold preview instance can lose its local sessions and research. Durable production behaviour is verified separately.

Draft generation and critique run outside database transactions. The writer has no delivery tools. The writer selects a source claim, ties the initial email to a specific evidenced detail and proposes a distinct follow-up. The critic sees the chosen claim and the two messages. A constrained revision may address identified issues before the pair enters the human approval queue. Research Assistant uses scoped retrieved claims and checks citation IDs and quotes before display. Voice model assistance requires provider-specific disclosure and consent and rechecks session state before persisting the interpreted turn.

The local endpoint uses OpenAI-compatible structured generation over loopback with per-request and per-stage deadlines. Gemini also constrains output with a provider-native JSON schema, and the application validates every response. Hosted research budgets reserve time for drafting and persistence. Citation review receives separate statement numbers and evidence claim IDs. First-party deal pages supplement verified seed entry points and receive earlier semantic review. A comparable published investment supports diligence for the standard Arcadia brief. Current capacity and mandate require separate evidence.

## Overall system

```mermaid
flowchart LR
    Browser["React workspace"] -->|Session cookie| API["FastAPI request validation"]
    API --> Policy["Session and role policy"]
    Policy --> Research["Discovery and evidence worker"]
    Policy --> Workflow["Outreach and practice voice services"]
    Policy --> Reports["Scoped queries and exports"]
    Research --> Sources["Public registers and first-party sites"]
    Research --> DB[("SQLite")]
    Workflow --> DB
    Reports --> DB
    Workflow --> Speech["Offline speech or separately consented Gemini audio"]
    Browser --> Device["Browser synthesis and compatible on-device speech"]
```

## Business workflow

```mermaid
flowchart LR
    Manager["Manager configures a fund"] --> Analyst["Analyst previews and starts a brief"]
    Analyst --> Research["Verify identities and review open questions"]
    Research --> Shortlist["Review shortlist and draft"]
    Shortlist --> Review["Manager or administrator reviews the version"]
    Review --> Execution["Investor Relations runs the approved practice action"]
    Execution --> Tracker["Record reply, outcome or next step"]
    Tracker --> Reporting["Export a role-scoped report"]
    Tracker -->|Reply or opt-out| Suppression["Stop affected follow-ups"]
```

## Research and investor discovery

```mermaid
flowchart TD
    Brief["Brief, selected geography, categories and exclusions"] --> Parse["Interpret scope and snapshot fund facts"]
    Parse --> Queue["Queue one job per database"]
    Queue --> Fetch["Fetch approved sources with bounded concurrency"]
    Fetch --> Extract["Extract attributable organisation evidence"]
    Fetch -->|Unavailable| SourceLog["Record the source failure"]
    Extract --> Gate{"Evidence supports identity"}
    Gate -->|Insufficient| SourceLog
    Gate -->|Supported| Canonical["Normalise domain and name"]
    Canonical --> Merge["Merge duplicates and retain citations"]
    Merge --> Blocks{"Excluded or opted out"}
    Blocks -->|Yes| Excluded["Record exclusion and drop candidate"]
    Blocks -->|No| Rank["Score and persist results"]
    SourceLog --> Result["Run log, status and result counts"]
    Excluded --> Result
    Rank --> Result
```

The worker reads regulator directories and an official entry-point catalogue. Timeouts, size limits and public DNS checks constrain retrieval. Extracted snippets are treated as source data. Optional Tavily prioritises matching domains. It does not establish facts. Cancellation and source failures remain visible. Saved-evidence search queries the stored run and does not fetch new sources.

## Ranking and verification

```mermaid
flowchart TD
    Record["Verified organisation identity"] --> Claims["Assess category, geography and source quality"]
    Claims --> Score["Apply weighted fit rules"]
    Score --> Capacity["Record unverified capacity and award zero capacity points"]
    Capacity --> Sort["Sort fit scores and record unknowns"]
    Sort --> List["Save up to 15 ranked prospects"]
    List --> Angle["Choose channel, angle and practice messages"]
    List --> Review["Review eligibility and intent separately"]
```

The default weights assign 25 points each to experience and capacity, 15 each to geography and strategic alignment, and 10 each to evidence and contact route. A supported current LP ticket range can supply a capacity signal. Historical transactions contribute evidence of experience, and current capacity remains unknown without separate evidence. The workflow distinguishes institutional prospects, competing managers and distribution partners. Legal eligibility remains a human decision.

## Human approval

```mermaid
flowchart TD
    Draft["Pending practice action"] --> Check{"Authorised reviewer decision"}
    Check -->|Reject or revise| Hold["Hold for review"]
    Check -->|Approve| Bind["Bind version, reviewer, channel and destination"]
    Bind -->|Draft edited| Draft
    Bind --> Attempt["Authorised executor attempts or schedules action"]
    Attempt --> Guard{"Valid approval and suppression checks"}
    Guard -->|Fail| Deny["Block and show reason"]
    Guard -->|Pass| Sandbox["Deliver once to the sandbox or start browser practice"]
    Sandbox --> Reply["Record simulated reply or opt-out"]
    Reply --> Cancel["Cancel applicable open follow-ups"]
```

Approval records and relevant workflow changes produce audit entries. Email execution rechecks suppression, the version hash, and the server's sandbox destination. The unique delivery key makes retrying idempotent. Follow-up delivery also requires a delivered initial message, a due time and no stopping event.

## AI voice qualification

```mermaid
flowchart TD
    Request["Request and approve practice voice action"] --> Start["Open browser session"]
    Start --> Disclosure["Disclose AI assistance and request consent"]
    Disclosure --> Decision{"Consent recorded"}
    Decision -->|Declined| Close["End without participant content"]
    Decision -->|Accepted| Turn["Type, use local speech or allow Gemini audio"]
    Turn --> Review["Review text and submit the turn"]
    Review --> Facts["Respond from the approved fund snapshot"]
    Facts --> Outcome["Capture commitment, timeline or next step"]
    Facts -->|Returns question| Human["Refer for human review"]
    Human --> Turn
    Outcome -->|Continue| Turn
    Outcome -->|Complete| Tracker["Save consented transcript and tracker outcome"]
    Review -->|Withdraw| Discard["Discard participant content and close"]
```

Browser audio is optional. The client uses on-device recognition only when the compatible language pack is present, or the server can use its optional local Faster Whisper model. Flite or browser synthesis reads assistant lines. Audio input is handled in memory, and the participant reviews recognised text before submitting it.

## Database relationships

```mermaid
erDiagram
    USERS ||--o{ SESSIONS : authenticates
    USERS ||--o{ RUNS : starts
    USERS o|--o{ ACTIONS : approves
    USERS o|--o{ AUDIT : attributed_to
    FUNDS ||--o{ RUNS : configures
    RUNS ||--o{ RUN_EVENTS : records
    RUNS ||--o{ CLAIMS : collects
    RUNS ||--o{ RANKINGS : scores
    RUNS ||--o{ ACTIONS : generates
    ORGANISATIONS ||--o{ CLAIMS : has
    ORGANISATIONS ||--o{ RANKINGS : appears_in
    ORGANISATIONS ||--o{ ACTIONS : targets
    ORGANISATIONS ||--o{ RELATIONSHIPS : tracked_in
    FUNDS ||--o{ RELATIONSHIPS : tracks
    FUNDS ||--o{ ACTIONS : scopes
    ACTIONS ||--o| DELIVERIES : produces
    ACTIONS ||--o| VOICE : authorises
    ORGANISATIONS ||--o{ RELATIONSHIP_EVENTS : accumulates
    FUNDS ||--o{ RELATIONSHIP_EVENTS : scopes
    EMPLOYEES ||--o{ TASKS : assigned
    EMPLOYEES o|--o{ HISTORY : aggregates
```

Runs store immutable fund snapshots. Relationships are unique by organisation and fund. The suppression register uses canonical identifiers so a block applies across runs. Audit can record system events without a user. Synthetic history and current task status are separate datasets. This diagram shows the principal relationships. See [store.py](backend/axiom/store.py) for the full schema.

## Deployment

```mermaid
flowchart LR
    Visitor["Browser"] --> Origin["IvyCap Axiom public origin"]
    Origin --> Static["Vercel static Vite build"]
    Origin -->|API paths| Function["Vercel Python Function"]
    Cron["Vercel daily maintenance"] --> Function
    Function --> Runtime[("SQLite in memory per operation")]
    Runtime <-->|Read and conditional write| Private[("Private Vercel Blob")]
    Local["Local FastAPI and Vite build"] --> Disk[("Local SQLite with WAL")]
```

The [hosted site](https://ivycap-axiom.vercel.app) serves both layers from one Vercel project. The [Vercel configuration](vercel.json) routes pages and API requests separately. Blob snapshots rehydrate SQLite during an operation. A conditional write detects a conflicting update. The scheduled maintenance route requires a server-side secret and processes due practice follow-ups and expired jobs. Hosted follow-up maintenance runs daily. Local FastAPI uses a worker and a file-backed database.

Production builds use the repository root on `main`. The deployment takes its private database and scheduled-maintenance credentials from the existing project configuration. The database schema adds new fields to existing snapshots during initialization. Smoke checks use the public revision and readiness endpoints and verify that protected routes require authentication. Previews use disposable SQLite. [Environment template](.env.example) · [Production checks](TEST_REPORT.md#production-release-verification)

## Role-permission matrix

The policy in [access.py](backend/axiom/access.py) defines operation grants, page access and data sources. Login and session restoration return the effective capabilities for the sidebar, route guard and controls. FastAPI guards each API operation against the authenticated role. The browser never supplies its own trusted role.

| Module | Administrator | Investment Analyst | Fund Manager | Investor Relations | HR Manager |
| --- | --- | --- | --- | --- | --- |
| Executive overview | Research, approvals, relationships and team | Research and shortlist | Research, approvals, relationships and fund teams | Pipeline and practice outreach | Synthetic team and tasks |
| Fund management | Create and edit | View | Create and edit | View | — |
| AI Discovery | Run and cancel any job | Run and cancel own jobs | Run and cancel any job | View progress and results | — |
| Investor directory | Read, export, record opt-outs | Research and export evidence | Read, export, record opt-outs | Read and record opt-outs | — |
| Investor ranking | Review and export | Evaluate and export evidence | Review and export | View | — |
| Outreach Studio | Edit and execute approved email | — | Review | Edit and execute approved email | — |
| Approval Centre | Approve, reject, request revisions | — | Approve, reject, request revisions | View | — |
| AI Voice Practice | Request, execute approved sessions and review | — | Review sessions and transcripts | Request and execute approved sessions, review outcomes | — |
| Relationship Tracker | Manage | Read public research events | Manage | Manage | — |
| Team & Workload | View and manage all | — | Read Fund Management and Investment Research | — | View and manage all |
| Historical Analytics | Research, practice and synthetic operations | Research | Research and practice | Practice | Synthetic operations |
| Reports | All available summaries and research exports | Research summaries and evidence exports | Research and practice summaries and research exports | Practice summaries | Synthetic operations summaries |
| Research Assistant | Search saved evidence | Search saved evidence | Search saved evidence | Search saved evidence | — |
| Evaluation | Read, export and access source ZIP if configured | Read and export evidence | Read and export | — | — |
| Safety & Audit | Global suppressions and full audit history | — | View suppression register and investment audit history | — | — |
| Settings | Session, fund and safety links | Session | Session and permitted workspace links | Session and practice controls | Session |

### Enforcement and data scope

- Unauthenticated requests receive 401. Authenticated requests outside the role's grants receive 403. Disallowed workspace URLs show an access-restricted view. The static SPA carries no private records.
- Analytics and reports check provenance before querying. HR synthetic responses omit fund names and investment metrics. Analyst research JSON keeps citations and omits drafts. Analyst relationship views omit practice fields and events.
- The manager team query scopes both staff and tasks to two departments. Manager audit views exclude login and staff-task events. The Administrator can manage the suppression register. Managers and Investor Relations can record permanent opt-outs from investor or relationship work.
- Sessions use hashed tokens and HTTP-only cookies. Accounts use scrypt password hashes. Restricted mode requires a configured Administrator password and enables other roles only when their passwords are configured. Rotation invalidates the affected account's stored sessions.
- The public sample is a shared dataset with role-selectable sign-in. Role enforcement applies per session. There is no tenant-level isolation, employee provisioning UI or identity-provider integration.

## Implementation map

| Component | Files |
| --- | --- |
| Workspace, roles and permissions | [Frontend](frontend/src/) · [Policy](backend/axiom/access.py) · [API](backend/axiom/api.py) |
| Public-source discovery and scoring | [Research](backend/axiom/research.py) · [Evidence](backend/axiom/evidence.py) · [Source catalogue](backend/axiom/sources.py) |
| Approval, delivery, voice and speech | [Outreach](backend/axiom/outreach.py) · [Voice](backend/axiom/voice.py) · [Speech](backend/axiom/speech.py) |
| Data, deployment and verification | [Schema](backend/axiom/store.py) · [Blob adapter](backend/axiom/blob_storage.py) · [Function entry](api/index.py) · [Test report](TEST_REPORT.md) |

See the [one-page design note](docs/architecture-note.md) for the assignment summary.
