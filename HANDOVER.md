# Handover

The objective is a runnable independent IvyCap Ventures assignment demo. Arcadia Venture Debt Fund I is fictional. The submission deadline is 10 December 2026, EOD IST.

- Git branch is `main`. Latest synchronised commit is none. The user asked to defer pushing. The account has a public repository of the same name, so confirm visibility before uploading assignment code.
- The current database uses WAL and SQLite schema version 1. Live run `4b036bcd8c33abc868` produced 66 verified organisations with 238 claims, 15 rankings, and 30 drafts. Runtime databases are git-ignored.
- `backend/axiom/store.py` defines schema, seed facts and audit events. `evidence.py` and `sources.py` discover and verify public sources. `research.py` owns the job, scoring and template drafts. `outreach.py` owns approval hashes, suppression and local execution. `voice.py` is the dialogue state machine. `speech.py` is the optional offline audio provider. `api.py` implements the authenticated API. `main.py` serves the SPA and scheduler.
- Frontend pages are grouped by workspace, research, and communications in `frontend/src`. `lib.ts` holds API access and shared types.
- Run the setup from README.md. For offline voice, install FFmpeg and run `bash scripts/install-speech.sh` in the activated Python environment. Optional Tavily enrichment uses `TAVILY_API_KEY`.
- Core endpoints are under `/api`. OpenAPI is at `/docs`. Research uses an explicit state machine, a single durable-job worker and bounded parallel source reads. The MVP runs in one application process.
- Next steps are to run the complete API and browser tests, verify the exports, and capture two human practice conversations in the real preview.
