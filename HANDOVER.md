# Handover

The objective is a runnable independent IvyCap Ventures assignment demo. Arcadia Venture Debt Fund I is fictional. The submission deadline is 10 December 2026, EOD IST.

## Current checkpoint

- Git branch is `main`. Latest synchronised commit is none. The user asked to defer pushing. The account created a public repository named `Sohamgaonkhadkar/ivycap-axiom`. Confirm private visibility before pushing the local branch. Use `git log -1 --oneline` for the newest local checkpoint.
- SQLite version 1 and WAL are active. Runtime databases are excluded from the archive and Git. The default preview database contains live run `4b036bcd8c33abc868`, with 66 identities, 238 claims, 15 rankings, and 30 drafts. The alternate brief ran in a separate evaluation database with 10 verified organisations.
- Review `TEST_REPORT.md` and `docs/evaluation-summary.md` for observed results. The local application passed 20 automated tests, TypeScript and Ruff checks, and desktop, mobile and consented-audio workflow testing with synthetic test audio.
- The user's genuine practice transcripts and assignment PDF remain pending. Participants can complete two separately approved sessions in the preview. Export each as Markdown. Confirm any PDF-specific requirements after receiving the original.

## Implementation map

| File | Responsibility |
|---|---|
| `backend/axiom/store.py` | Schema, authenticated users, seed facts, synthetic operations, provenance and audit |
| `backend/axiom/evidence.py`, `sources.py` | Public regulator and official website acquisition and excerpts |
| `backend/axiom/research.py` | Brief parsing, explicit research stages, deterministic ranking and draft messages |
| `backend/axiom/outreach.py` | Approval hashes, exclusions, opt-outs, follow-up scheduler rules and sandbox delivery |
| `backend/axiom/voice.py`, `speech.py` | Scoped practice dialogue, text exports, offline Faster Whisper and Flite |
| `backend/axiom/api.py`, `main.py` | Authenticated REST endpoints and single-origin deployment |
| `frontend/src/` | TypeScript UI, navigation, role-specific screens and API integration |
| `outputs/`, `docs/` | Recorded live evidence, scored shortlist and assignment reports |

React serves via FastAPI. A single worker serialises research jobs and uses a bounded source pool. Research run events and final citations persist, while interrupted research requires a new run. Business safety lives in transactional database services. OpenAPI at `/docs` lists auth, funds, research, evidence, outreach, approval, sandbox, voice, relationships, analytics, team and submission routes.

## Run and continue

Use the install and startup commands in README.md. Run `python -m pytest -q` and `npm run build --prefix frontend`. Configure the optional offline provider with FFmpeg and `bash scripts/install-speech.sh`. The only optional search credential is `TAVILY_API_KEY`. `.env.example` documents all runtime variables, including the local database and optional authenticated source archive.

Next priority is conducting the two human practice sessions and checking the original PDF. Generate the final submission bundle from a verified commit. When the user resumes GitHub sync, confirm private repository access and push the stable branch without force. Live research can be rerun from AI Discovery after local setup.
