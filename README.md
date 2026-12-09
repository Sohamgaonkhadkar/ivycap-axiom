# IvyCap Axiom

An investor research and practice outreach workspace built for the IvyCap Ventures assignment. Axiom turns a sourcing brief into a shortlist with public citations, routes versioned drafts through human approval, and records the next step after sandbox email or a consented browser conversation.

[Live demo](https://ivycap-axiom.vercel.app) · [Workflow](#end-to-end-workflow) · [Architecture](#system-architecture) · [Technology stack](#technology-stack) · [Run locally](#getting-started)

The release on `main` includes evidence-grounded research, resumable acquisition, scoped citation review and the versioned sandbox approval flow. The public demo runs on Vercel. Build and runtime checks are recorded in the test report. [Release verification](TEST_REPORT.md#production-release-verification) · [Live revision](https://ivycap-axiom.vercel.app/api/health)

The standard Arcadia brief produced an [app-generated, source-linked top 15 for diligence](outputs/agent-evaluation/arcadia-app-shortlist.csv). The export identifies direct prospects, potential competing managers and distribution channels. Each entry still requires a separate eligibility review. [Run details](TEST_REPORT.md#app-generated-arcadia-shortlist)

![Executive overview showing the Arcadia research funnel, approval queue and workload](docs/screenshots/executive-overview.png)

## Product context

**Arcadia Credit Partners** and **Arcadia Venture Debt Fund I** are fictional. IvyCap Axiom is an independent prototype for the IvyCap Ventures assignment. The assignment supplies a ₹2,000 crore fund target, a ₹25 crore minimum commitment, and a mandate to lend to Series A–C VC-backed Indian startups. Those terms provide a shared brief for research, scoring, drafts and voice practice.

Investor evidence comes from public organisation sources. Staff records and historical operations are synthetic. Email runs in the internal sandbox, and browser calls are consented practice sessions.

## End-to-end workflow

```mermaid
flowchart TD
    Brief["1. Set the fund, sourcing brief and exclusions"] --> Research["2. Retrieve public evidence and merge duplicates"]
    Research --> Shortlist["3. Score candidates and draft practice actions"]
    Shortlist --> Review{"4. Human reviews the action"}
    Review -->|Request revision| Revision["Revise draft"]
    Revision --> Review
    Review -->|Approve version| Mail["5. Deliver sandbox email"]
    Review -->|Approve voice action| Voice["5. Run consented browser practice"]
    Mail --> Tracker["6. Record outcome and next step"]
    Voice --> Tracker
    Tracker --> Reports["7. Review pipeline and export reports"]
    Tracker -->|Reply or opt-out| Suppress["Stop applicable follow-ups"]
```

| Stage | Implementation |
| --- | --- |
| **Interpret** | A structured model interprets the mandate, geography, categories and evidence requirements when configured. Server rules preserve explicit exclusions and INR thresholds. The preview identifies rule-based fallback. The run stores an immutable snapshot of the fund facts. |
| **Collect and verify** | A bounded worker reads regulator directories, follows official site links for newly discovered organisations, and checks first-party mandate pages. It retains attributed excerpts and records unavailable sources or ambiguous shared domains. |
| **Rank and draft** | Fit weights allocate 25 points each to experience and capacity, 15 each to geography and strategic alignment, and 10 each to evidence and public contact route. Unverified capacity scores zero. The run ranks up to 15 prospects with sufficient public evidence and labels direct prospects, partner routes and potential conflicts separately. Each draft records its supporting claim. |
| **Approve and execute** | A reviewer approves an exact action version, and the server checks that approval, destination and suppression before sandbox delivery or browser voice practice. |
| **Track and report** | Relationship events record practice outcomes, replies and opt-outs. The tracker CSV includes practice stage, actions, last interaction and next follow-up. The workspace filters analytics and exports by role and data provenance. Research Assistant searches saved evidence for the active fund. |

## Agent-assisted workflows

With a configured OpenAI, Gemini or local model, the brief preview records the model used and flags essential ambiguity. Explicit India-and-global scope survives model interpretation. The worker uses LangGraph for adaptive search. Public results are leads. Official-page checks, exact quotes and a second model assessment support the recorded claims. Historical LP commitments contribute to investment experience. Current eligibility and capacity remain diligence questions unless independently established.

```mermaid
flowchart TD
    A[Interpret brief and freeze fund facts] --> B{Search model available?}
    B -->|Yes| P[Plan query]
    P --> S[Search Tavily or Wikimedia]
    S --> C{Coverage or round limit reached?}
    C -->|No| P
    C -->|Yes| V[Fetch and check first-party evidence]
    B -->|No| V
    V --> G{Qualification gaps and budget left?}
    G -->|Yes| T[Targeted search and retrieval]
    G -->|No| R[Apply fund weights and exclusions]
    T --> R
    R --> D[Generate and critique draft pair]
    D -->|Revision available| D
    D -->|Checks pass| H[Human approval]
    D -->|Checks exhausted| M[Human drafting required]
    H --> X[Recheck version and suppression before sandbox delivery]
```

The Research Assistant expands search phrases within the selected fund and synthesises answers from retrieved claims. Each answer has a claim ID, supporting quotation and source link. The reviewer can inspect the original evidence when synthesis is unavailable. Model-assisted voice requires explicit provider disclosure in a new practice session and the server setting `AXIOM_VOICE_MODEL=true`. Fund answers come from the selected fund snapshot. The model can interpret participant-stated fields and choose the next question. Consent, withdrawal, suppression and meeting outcomes use server rules.

## System architecture

```mermaid
flowchart LR
    Browser["React workspace"] -->|Same-origin JSON API| API["FastAPI"]
    API --> Policy["Session and role checks"]
    Policy --> Research["Discovery and ranking"]
    Policy --> Outreach["Approvals, email and voice"]
    Policy --> Reporting["Scoped queries and exports"]
    Research -->|Bounded HTTPS| Public["Public registries and official sites"]
    Research --> DB[("SQLite")]
    Outreach --> DB
    Reporting --> DB
    DB <-->|Hosted snapshots| Blob[("Private Vercel Blob")]
```

| Runtime | Frontend and API | Data and background work |
| --- | --- | --- |
| **Local** | Uvicorn runs FastAPI, which serves the Vite build and the API on port 3000. | File-backed SQLite uses write-ahead logging. A local worker runs discovery. The in-process scheduler checks for due follow-ups every 15 seconds. |
| **Vercel** | Vercel serves static Vite assets and routes `/api/*` to a Python Function under the same origin. | A request loads a private Blob snapshot into SQLite in memory. Changed snapshots are written conditionally using the saved ETag. Discovery uses an ASGI background task, and Vercel Cron runs follow-up maintenance daily. |

If another hosted request saves a newer snapshot first, the API returns `409 Conflict`. The application permits one active discovery run per database and persists run progress separately from the browser session. [Architecture, data relationships and deployment](ARCHITECTURE.md)

## Technology stack

| Layer | Technology | What it does in Axiom |
| --- | --- | --- |
| Frontend | React 19 · TypeScript 5.9 · Vite 7 | Renders a single workspace. API capabilities drive visible pages and actions. Vite builds the static bundle into `frontend/dist/`. |
| API | Python 3.12 on Vercel · FastAPI · Pydantic 2 · Uvicorn | Validates request payloads, resolves the authenticated role and applies business rules. Uvicorn runs the service locally. |
| Persistence | SQLite · Python `sqlite3` · Vercel Blob | Stores fund snapshots, claims, rankings, sessions, approval versions, deliveries, relationship events and the audit trail. |
| Evidence processing | HTTPX · lxml · pypdf · Python thread pools | Retrieves approved public sources, extracts attributable text and runs up to eight source checks concurrently. Tavily or MediaWiki/Wikidata supplies search leads. Text PDFs retain page-level citations. |
| Practice voice | On-device English recognition · consented Gemini audio fallback · optional Faster Whisper and Flite | Captures short microphone turns, lets participants review recognised text and plays the assistant’s replies. |
| Deployment | Node.js 22 build · Vercel Python Functions · Vercel Cron | Builds the UI, serves the same-origin API and handles daily hosted maintenance. |
| Verification | pytest · Playwright · Chromium | Checks workflows, access rules, direct URLs and role-specific reporting. |

[Frontend dependencies](frontend/package.json) · [Lockfile](frontend/package-lock.json) · [Python requirements](requirements.txt) · [Vercel configuration](vercel.json)

## Implementation details

### Session policy and approval

`POST /api/auth/login` sets an HTTP-only session cookie. Passwords use scrypt, and SQLite stores a SHA-256 digest of the session token. `GET /api/auth/me` returns the signed-in role, allowed pages and capabilities. Each protected FastAPI route checks the required permission before returning data or running an action.

```mermaid
sequenceDiagram
    participant IR as Investor Relations
    participant FM as Fund Manager
    participant API as FastAPI
    participant DB as SQLite
    FM->>API: Approve action version
    API->>DB: Save reviewer, content hash and allowed destination
    IR->>API: Execute the approved email
    API->>DB: Check approval, suppression and prior delivery
    alt Prospect is suppressed
        API-->>IR: Return 409 Conflict
    else Existing sandbox delivery
        API-->>IR: Return the recorded delivery
    else Approval is missing or stale
        API-->>IR: Return 409 Conflict
    else Valid approval
        API->>DB: Save delivery and audit events in one transaction
        API-->>IR: Return the sandbox delivery
    end
```

Editing a draft increments its version and clears approval. A unique `deliveries.action_id` constraint keeps repeated email execution from creating a second delivery. A follow-up requires its own approval, a delivered initial email, a due time and no stopping event. Browser voice requires separate approval and participant consent. Withdrawing consent during a session discards participant content.

### Main records

| Records | Relationship |
| --- | --- |
| `funds`, `runs`, `run_events` | A fund has many runs. Each run keeps the fund snapshot, interpreted brief and progress log. |
| `organisations`, `claims`, `rankings` | An organisation can appear in multiple runs. Claims record text and citations. A ranking links an organisation to a run. |
| `actions`, `deliveries`, `voice` | A run produces actions for organisations. An action can lead to one sandbox email delivery or a browser voice session. |
| `relationships`, `relationship_events`, `audit` | The tracker groups outcomes by organisation and fund. The audit trail records actor-attributed and system events. |

[SQLite schema](backend/axiom/store.py) · [Source retrieval](backend/axiom/evidence.py) · [Research and scoring](backend/axiom/research.py) · [Approval and delivery](backend/axiom/outreach.py)

### API reference

| Endpoint | Purpose |
| --- | --- |
| `GET /api/auth/me` | Read the signed-in role and workspace capabilities |
| `POST /api/research/interpret` | Preview interpreted scope without queuing a run |
| `POST /api/research/runs` · `GET /api/research/runs/{run_id}` | Queue research with `202 Accepted` and poll its progress |
| `GET /api/investors/{org_id}/evidence?run_id=…` | Retrieve cited excerpts for an organisation in one run |
| `GET /api/research/runs/{run_id}/export?format=csv` | Export evidence and rankings. JSON may also include drafts, depending on role. |
| `POST /api/approvals/{action_id}/approve` | Bind a decision to the current practice action version |
| `POST /api/sandbox/email/{action_id}/execute` | Execute approved email in the simulated inbox |
| `GET /api/relationships/export` | Export role-scoped tracker rows filtered by fund, stage, category and channel |
| `POST /api/voice/sessions/{session_id}/turn` | Submit a turn to a browser practice session |
| `GET /api/analytics/overview?provenance=live` | Read a period summary for a data scope allowed by the role |

A signed-out request to a protected route returns `401`. An authenticated request without the grant returns `403`. The complete schema is available in the running local app. [OpenAPI](http://127.0.0.1:3000/docs) · [API routes](backend/axiom/api.py) · [Request models](backend/axiom/schemas.py)

<details>
<summary>Preview a brief with curl</summary>

Run this against the local demo to see how AI Discovery interprets a brief before queuing research.

```bash
(
  set -e
  cookie_jar=$(mktemp)
  trap 'rm -f "$cookie_jar"' EXIT
  base_url=http://127.0.0.1:3000
  curl -fsS -c "$cookie_jar" -H 'Content-Type: application/json' \
    -d '{"username":"analyst","password":"axiom-demo"}' \
    "$base_url/api/auth/login" >/dev/null
  curl -fsS -b "$cookie_jar" -H 'Content-Type: application/json' \
    -d '{"fund_id":"arcadia","brief":"Find Indian wealth managers for Arcadia Venture Debt Fund I"}' \
    "$base_url/api/research/interpret"
  curl -fsS -b "$cookie_jar" -X POST "$base_url/api/auth/logout" >/dev/null
)
```

</details>

## Roles and permissions

The backend policy controls API access, visible workspace pages and report scope. Fund Managers review actions, Investor Relations executes approved practice actions, and HR sees synthetic team operations. Analysts can export research evidence without draft access. Global exclusions require an Administrator. Fund Managers and Investor Relations can record permanent opt-outs from investor and relationship workflows.

<details>
<summary><strong>Full workspace permission matrix</strong></summary>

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

</details>

[Role policy](backend/axiom/access.py) · [Detailed access rules](ARCHITECTURE.md#role-permission-matrix)

## Getting started

Install Python 3.11+ and Node.js 22. Run these commands from your terminal.

```bash
git clone https://github.com/Sohamgaonkhadkar/ivycap-axiom.git
cd ivycap-axiom
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm ci --prefix frontend
npm run build --prefix frontend
python -m uvicorn backend.axiom.main:app --host 127.0.0.1 --port 3000
```

The first start creates the fictional fund and team. Run a new brief to collect live results. The historical [evidence CSV](outputs/arcadia-evidence.csv) and [individual shortlist review](docs/shortlist-review.md) remain available for inspection. Open [the local workspace](http://127.0.0.1:3000).

### Configuration

| Setting | Use |
| --- | --- |
| `AXIOM_DATABASE` | Path to the local SQLite file. The default is `data/axiom.sqlite`. |
| `AXIOM_DEMO_MODE` · `AXIOM_*_PASSWORD` | For restricted operation, disable demo mode and supply a distinct password of at least 16 characters for each enabled account. The administrator password is required. |
| `AXIOM_COOKIE_SECURE` | Enable secure session cookies when running behind HTTPS. |
| `BLOB_READ_WRITE_TOKEN` · `AXIOM_BLOB_PATH` · `CRON_SECRET` | Configure private hosted storage and authenticate the Vercel maintenance request. A separate Blob path isolates a hosted test workspace. |
| `TAVILY_API_KEY` | Optional bonus discovery channel. The evaluator used public HTTP and did not configure the paid provider. |
| `OPENAI_API_KEY` or `GEMINI_API_KEY` | Server-only credential for model-assisted workflows. `AXIOM_MODEL` and `AXIOM_FALLBACK_MODEL` select the model. |
| `AXIOM_LOCAL_MODEL_URL` | Optional loopback OpenAI-compatible HTTP endpoint with a port and `/v1` path. When set, it selects local inference over cloud credentials. |
| `AXIOM_LOCAL_MODEL_TIMEOUT` | Local request limit in seconds, 45 by default and clamped to 15–90. Stage deadlines scale with the local request budget. |
| `AXIOM_SEARCH_ROUNDS` | Maximum adaptive query rounds, including a reserved gap search when possible. Default 3, maximum 8. |
| `AXIOM_STAGE_TOKEN_LIMIT` | Token budget per model stage. Optional dollar ceilings and an operator-supplied maximum price are documented in .env.example. |
| `AXIOM_VOICE_MODEL` | Enables offering provider-assisted dialogue to new practice participants. Default false. |
| `AXIOM_WHISPER_MODEL` | Optional path to a locally installed speech model. Typed practice needs no model. |
| `AXIOM_SPEECH_MODEL` | Optional Gemini model for consented speech-to-text. Uses `gemini-3.5-flash-lite` by default. `GEMINI_API_KEY` enables the audio fallback. |

[Environment template](.env.example) · [Hosted deployment](ARCHITECTURE.md#deployment) · [Optional offline speech setup](scripts/install-speech.sh)

### Local open-weight research

Start llama.cpp with a Qwen2.5-3B-Instruct Q4_K_M GGUF and a loopback listener. This is an optional CPU-based evaluation path. Use the standard setup above for the default demo.

```bash
llama-server --model /path/to/qwen2.5-3b-instruct-q4_k_m.gguf \
  --alias qwen2.5-3b-instruct-q4_k_m --host 127.0.0.1 --port 8089 \
  --threads 4 --ctx-size 8192 --parallel 1
```

In a second terminal, run the research verification with isolated SQLite data.

```bash
AXIOM_LOCAL_MODEL_URL=http://127.0.0.1:8089/v1 \
AXIOM_MODEL=qwen2.5-3b-instruct-q4_k_m \
AXIOM_LOCAL_MODEL_TIMEOUT=90 \
python -m scripts.verify_research /tmp/axiom-qwen --live-model
```

The script signs in and launches each brief through the product API. It saves the event stream, claims, rejected source checks, draft pairs and citation-checked answers. Local generation incurs zero provider fees. CPU, electricity and operator time are unmeasured.

## Product screenshots

| Fund Manager approval | Analyst evidence search | HR Manager workspace |
| --- | --- | --- |
| ![Approval drawer with the exact draft and review actions](docs/screenshots/approval-centre.png) | ![Research Assistant showing source excerpts and citations](docs/screenshots/research-assistant.png) | ![Synthetic team metrics and department workload](docs/screenshots/hr-overview.png) |

## Testing and evaluation

The automated workflow records verified identities, role-specific diligence ranks, current eligibility gaps and model-reviewed drafts as separate results. An attributable public transaction can support direct diligence. A manager's own Indian credit activity can support conflict diligence. The review still needs independent evidence of current mandate, capacity and legal eligibility. [Latest production verification](TEST_REPORT.md#production-release-verification)

The public-HTTP Arcadia retest assessed 70 candidates and verified 55 identities. Fifty had a first-party operating signal or regulator listing. Five met the diligence threshold, up from four before targeted first-party retrieval. IFC's historical investment evidence supports an initial mandate review. Current Arcadia eligibility and commitment remain open. [Retest export](outputs/agent-evaluation/arcadia-http-retest.json) · [Independent 15-prospect diligence list](outputs/arcadia-top-15-diligence.md)

The local Qwen Arcadia retest verified 69 of 81 identities and returned two source-supported Research Assistant statements. Its mandate screen retained zero ranked prospects and zero reviewed draft pairs. Across the three local-model briefs, manual review found support for six of seven generated statements. [Local model artifacts](outputs/agent-evaluation/qwen-retest/)

A local 181.7-second synthetic practice run passed 12 labelled dialogue checks and four extraction checks. The local browser test used Chromium’s virtual microphone and the offline speech model. It exercised interruption, review before submission, reopening a session, a simulated microphone denial and transcript export. The latest suite covers permissions, versioned approvals, sandbox delivery, follow-up cancellation and durable workspace state.

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
npm run lint --prefix frontend
npm run build --prefix frontend
```

[Test report](docs/evaluation-summary.md) · [Verification procedures](TEST_REPORT.md) · [Design note](docs/architecture-note.md) · [Test report PDF](docs/evaluation-summary.pdf) · [Design note PDF](docs/architecture-note.pdf)

[Top 15 public-evidence shortlist and drafts](outputs/arcadia-top-15-diligence.md) · [Shortlist CSV](outputs/arcadia-top-15-diligence.csv) · [Automated verified organisations CSV](outputs/verified-organisations.csv) · [Practice tracker CSV](outputs/verification/outreach-tracker-practice.csv)

## Limitations

Public websites establish only the specific facts cited. Access failures, undated language, attribution across related organisations and weak public cheque-size evidence reduce shortlist coverage. Research without a provider uses the catalogue and regulator workflow. Current commitment needs explicit evidence beyond AUM or historical deals. Local transcription requires FFmpeg and an installed model. Browser recognition requires a compatible on-device speech pack.

## Live demo

Choose a role and click **Enter demo workspace**. Manual sign-in supports `admin`, `analyst`, `manager`, `relations` and `hr` with the public demo password `axiom-demo`. The public demo shares a sample dataset across role sessions. [Open IvyCap Axiom](https://ivycap-axiom.vercel.app)
