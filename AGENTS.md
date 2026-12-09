# IvyCap Axiom

Independent IvyCap Ventures assignment demo. Arcadia Credit Partners and its venture debt fund are fictional. The transcript of the brief supplied in chat is the available requirements source until the original PDF is attached.

1. P0 covers live sourcing and evidence for 30 organisations, interpretable top-15 rankings, two outreach drafts per investor, individually approved sandbox delivery, interactive practice voice, safety controls, and relationship records.
2. P1 covers dashboard, historical analytics, fictional employees, fund configuration, reporting and scoped research.
3. P2 covers optional startup intelligence and advanced infrastructure.

Use the React/TypeScript UI and the FastAPI/SQLite monolith. Research workflows handle public organisational evidence. Deterministic services own scoring, permissions, eligibility, approval and delivery. Forecasts and guarantees of investment returns are forbidden. Exclusions and opt-outs override approvals. Deliver email to the local sandbox only. Voice requires approval, disclosure and explicit consent, and must remain in-browser practice. Keep synthetic operations, live research and practice outcomes distinct.

Read HANDOVER.md, PROJECT_STATUS.md, TASKS.md and ARCHITECTURE.md before resuming. Keep the setup simple. Update status and run relevant tests before committing stable milestones. Keep API keys, private data and database files out of Git.

Run `npm ci --prefix frontend && npm run build --prefix frontend`, then `python -m uvicorn backend.axiom.main:app --port 3000`. Run tests with `python -m pytest`.
