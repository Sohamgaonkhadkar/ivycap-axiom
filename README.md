# IvyCap Axiom

IvyCap Axiom helps a fund team find potential investors, check the evidence behind each lead, and practise the next conversation. It gives analysts a research workspace, fund managers an approval queue, Investor Relations a practice outreach workspace, and HR a view of fictional team operations.

[Open the live demo](https://ivycap-axiom.vercel.app) · [Read the architecture](ARCHITECTURE.md) · [Review the test results](TEST_REPORT.md)

## The business problem

Investor research often starts across regulator websites, press pages, spreadsheets and personal notes. A name can move from a longlist to an outreach queue while its source, fit rationale or latest contact status is still unclear. Reviewers then spend time reconstructing how a decision was made. The handoff matters most when a draft changes, a prospect replies, or someone asks the team to stop contacting them.

Axiom keeps the sourcing brief, evidence, shortlist, approvals and subsequent practice activity in one workspace. A reviewer can open the original source, see which questions still need diligence, and approve a specific action. The relationship tracker gives the next person enough context to pick up the work.

## The assignment case

The assessment uses **Arcadia Credit Partners** and **Arcadia Venture Debt Fund I** as fictional examples. Arcadia is the fund seeking investors. IvyCap Ventures is the organisation evaluating the assignment. The example fund has a ₹2,000 crore target, a ₹25 crore minimum commitment, and a mandate to lend to Series A–C VC-backed Indian startups. These facts give the sourcing and qualification workflows a common brief.

The demo distinguishes four kinds of information.

| Information | What it means |
| --- | --- |
| Arcadia fund terms | Fictional facts supplied in the assignment brief |
| Investor evidence | Public organisation records and first-party sources with stored citations |
| Team and historical operations | Synthetic staff, tasks and activity used to demonstrate planning and reporting |
| Outreach and voice outcomes | Practice email, simulated replies and consented browser sessions |

## What teams can do

| Capability | Practical value |
| --- | --- |
| **AI Discovery** interprets a brief, applies exclusions and collects public sources | Researchers can review scope before running a job and see what the source checks found or missed |
| **Investor Directory and Ranking** show evidence, score components and open questions | Reviewers can explain why a lead appears and what still requires diligence |
| **Research Assistant** searches saved evidence by organisation or topic | Teams can retrieve a citation without starting another sourcing job |
| **Outreach Studio and Approval Centre** keep drafts, decisions and delivery together | Reviewers approve a specific version, and Investor Relations can practise the handoff in the sandbox |
| **AI Voice Practice** asks for consent and records qualifying information or a next step | Teams can rehearse typical questions and review a transcript when the participant consents |
| **Relationship Tracker and Reports** show progress, replies, opt-outs and selected-period activity | Teams can see who owns the next step and export the information available to their role |
| **Team & Workload** shows fictional assignments and overdue work | HR can manage the sample queue from a separate operational view |

## End-to-end workflow

```mermaid
flowchart LR
    Brief["Set fund brief and exclusions"] --> Evidence["Find organisations and verify sources"]
    Evidence --> Shortlist["Review the shortlist and open questions"]
    Shortlist --> Draft["Prepare a practice action"]
    Draft --> Approval{"Human approval"}
    Approval -->|Revise| Draft
    Approval -->|Approve version| Practice["Sandbox email or consented voice practice"]
    Practice --> Tracker["Record outcome and next step"]
    Tracker --> Reports["Review pipeline and reports"]
    Practice -->|Reply or opt-out| Stop["Stop applicable follow-ups"]
```

### Present it in five steps

1. **Investment Analyst**. Preview the Arcadia brief in AI Discovery. Open a shortlisted investor, read an evidence excerpt and point out that identity, fit and eligibility answer different questions.
2. **Investor Relations**. Open Outreach Studio, explain the proposed message, and save an edit. The decision trail shows which version needs approval.
3. **Fund Manager**. Review the evidence in Approval Centre and approve the action. Switch back to Investor Relations and deliver the approved email to the sandbox. Record a simulated reply to stop a scheduled follow-up.
4. **Investor Relations**. Request a voice practice action, get it approved by the Fund Manager, and run a consented text or voice rehearsal. Review the result and the next action in the tracker.
5. **HR Manager**. Show the synthetic task queue and team report. Open an investment page directly to demonstrate how the workspace handles a restricted route.

## Roles and permissions

Permissions apply to API requests, on-screen controls, dashboards and report contents. The matrix describes each account's scope in the shared assignment workspace.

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

Investor Relations and Fund Managers can record permanent opt-outs from the investor or relationship workflow. New global exclusions require an Administrator. Research JSON includes practice drafts only for export roles that can also read Outreach Studio.

## System architecture

```mermaid
flowchart LR
    User["Role-based workspace"] --> UI["React and TypeScript"]
    UI -->|Same-origin requests| API["FastAPI and role policy"]
    API --> Research["Research worker and fit rules"]
    Research --> Public["Public registers and official websites"]
    API --> Practice["Approvals, sandbox delivery and voice session"]
    Practice -->|Optional audio| Speech["On-device or local speech"]
    API --> DB[("SQLite")]
    Research --> DB
    Practice --> DB
    DB -.-> Blob[("Private Vercel Blob snapshots on hosted demo")]
```

### Agent workflows

- **Discovery and verification.** A rules-based parser interprets the brief. A bounded worker reads public registries and first-party sites, checks attributable evidence, and merges duplicate organisation records. A source failure or uncertain operating status stays visible.
- **Ranking and drafts.** Deterministic scoring combines experience, geography, strategic fit, evidence and public contact route. Unverified capacity earns zero points. The system explains the result, separates channel partners and creates practice drafts from the frozen fund brief.
- **Human approval.** FastAPI binds the reviewer, content version, channel and destination to the approval. Editing resets it. The execution path checks the approval again along with exclusions, previous replies and follow-up timing.
- **Voice qualification.** A browser session discloses its practice purpose, asks for consent and uses structured prompts for commitment, timeline and next steps. The conversation stays within approved fund facts and refers return questions for human review.

## Technology stack

| Technology | Purpose | Why it fits this project |
| --- | --- | --- |
| React, TypeScript and Vite | Build and serve the single workspace UI | One UI can share components while adapting routes and actions to the account |
| FastAPI and Pydantic | Validate requests and enforce permissions and business rules | Typed request models keep the policy and workflow checks inspectable |
| SQLite | Store runs, sources, actions, approvals, sessions and audit events | A relational store supports transactions and constraints with a small local setup |
| Vercel Functions and private Blob | Host the API and persist the demo database | Frontend and API share an origin, and conditional Blob writes protect saved state |
| HTTPX and lxml | Retrieve and extract public source evidence | Bounded HTTP calls and structured parsing support traceable source checks |
| Browser speech, optional Faster Whisper and Flite | Speak responses and optionally transcribe offline | Typed participation works everywhere, while compatible installations can add audio |
| pytest and Playwright | Check workflow, API boundaries and browser behaviour | Tests exercise positive paths, denied requests and role-specific workspaces |

## Safety and reliability

- All email stays in the internal sandbox. Calls run as practice conversations in the browser. Voice requires individual approval and participant consent. Withdrawal during a session discards participant content.
- Approval is specific to an action and version. The server revalidates destination and suppression before executing, and duplicate email delivery is prevented by a database constraint.
- Verified evidence means the cited source supports the recorded claim. Legal eligibility, willingness to invest, commitment capacity and many transaction histories require additional diligence.
- The API resolves roles from authenticated sessions and scopes reports, exports and row data. The public demo intentionally offers sign-in as all five sample roles. Keep confidential records in a restricted installation with separately configured credentials.

## Testing and evaluation

The archived Arcadia run assessed **80 candidates**, verified **66 organisation identities**, recorded **238 claims** from **65 source URLs**, and produced **15 rankings and 30 practice drafts**. The link recheck succeeded after one retry. Current operating status remained open for 11 archived identities. An alternate hosted pension brief verified 10 identities and honoured the exclusion.

The five-role verification covers signed-in navigation, direct route denial, read and write permissions, scoped exports, team and audit filtering, and the Fund Manager-to-Investor Relations handoff. The role audit exercised typed voice practice. Hosted microphone behaviour still depends on the browser and installed speech pack. See the [test report](TEST_REPORT.md) for reproducible checks and release results.

## Product screenshots

| Review the pipeline | Review a practice action |
| --- | --- |
| ![Administrator executive overview with investor and approval metrics](docs/screenshots/executive-overview.png) | ![Fund Manager approval drawer with versioned review controls](docs/screenshots/approval-centre.png) |
| **Search public-source evidence** | **Manage fictional team operations** |
| ![Investment Analyst Research Assistant with source excerpts](docs/screenshots/research-assistant.png) | ![HR Manager dashboard with team and workload metrics](docs/screenshots/hr-overview.png) |

## Getting started

Install Python 3.11+ and Node.js 22+. Run these commands from the repository root.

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

Open [the local workspace](http://127.0.0.1:3000). The first startup creates the fictional fund and team. Run the default brief in AI Discovery to populate evidence. The [archived evidence CSV](outputs/arcadia-evidence.csv) and [ranked shortlist](outputs/arcadia-top-15.md) are available for offline review. Local API documentation is at [OpenAPI](http://127.0.0.1:3000/docs).

For restricted operation, copy [the environment template](.env.example) to `.env`, set `AXIOM_DEMO_MODE=false`, and provide a distinct password of at least 16 characters for each enabled account. The administrator password is required. Enable secure cookies behind HTTPS. Credentials are configured by the operator.

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
npm run build --prefix frontend
```

## Live demo

Choose a sample role and click **Enter demo workspace**. For manual sign-in, the demo usernames are `admin`, `analyst`, `manager`, `relations` and `hr`. The public sample password is `axiom-demo`. [Open IvyCap Axiom](https://ivycap-axiom.vercel.app)

## One-month internship roadmap

| Week | Proposed improvement | Success measure |
| --- | --- | --- |
| 1 | Review the sourcing rubric and add domain-specific source fixtures | Reviewers can reproduce known errors and compare evidence coverage by investor category |
| 2 | Improve handoffs with clearer ownership and review queues | A reviewer can identify waiting actions and stale research without opening multiple screens |
| 3 | Run consented practice and accessibility sessions | Record where the dialogue or navigation breaks and prioritise fixes from observed use |
| 4 | Define an internal pilot and evaluate identity integration | Agree ownership, permissions, export policy and release checks before handling confidential data |

[Presentation script](docs/demo-script.md) · [Design note](docs/architecture-note.md) · [Evaluation summary](docs/evaluation-summary.md) · [Handover](HANDOVER.md)
