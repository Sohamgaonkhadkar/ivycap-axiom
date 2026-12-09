# Technical ownership notes

## Trace one request

The browser sends same-origin requests through `frontend/src/lib.ts`. FastAPI endpoints and role dependencies are in `backend/axiom/api.py` and `access.py`. `store.py` owns the SQLite schema and transactional units. Local writes use `BEGIN IMMEDIATE`; the Vercel adapter in `blob_storage.py` uses conditional updates to the private snapshot.

A brief becomes a structured, persisted run in `research.interpret` and `research.queue`. The worker in `research.run_workflow` fans out bounded reads, logs failures, and stops on cancellation. `evidence.py` owns same-origin retrieval and scoped claim extraction. `qualification` gates public-evidence fit; `score` computes weights and `drafts` consumes an attached cited claim. A successful retrieval supports the stored excerpt at its stated confidence, and unknown fields stay open.

`outreach.py` binds approval to the content version and the sandbox destination. Editing bumps the version. `send` rechecks rules in the write transaction. A reply or opt-out updates the tracker and stops scheduled follow-ups. `voice.py` owns consent and dialogue, `speech.py` handles local ASR and TTS, and `frontend/src/communications.tsx` stops playback, captures audio and waits for the participant to review recognition. Voice outcomes and email events feed the same relationship record. Audio stays on the local speech path. Newly disclosed, consented model-assisted sessions can send the masked current text turn and field-presence flags to the named provider.

## Live modifications to rehearse

- Add a brief exclusion using an exact organisation name or domain and start a fresh local run. Show the parsed exclusion and verify it disappears from ranking and outreach. No process change is required.
- Duplicate the fictional fund and change the minimum commitment in the form. Start a new run and point to the new immutable snapshot. Confirm a draft using the old minimum is rejected if that old figure is incorrectly labelled as the minimum.
- In an isolated checkout, move five points from evidence to geography in `research.WEIGHTS`. Keep the total at 100, re-run the ranking tests, and explain how exact score components change. Commitment capacity remains zero without evidence.
- Add a bounded official entry point in `sources.py` and a fixture for its expected first-party evidence. Show that a source timeout does not create a verified investor. Run `python -m pytest -q`.
- Switch from a Fund Manager to Investor Relations and show the approve/execute separation. Edit an approved sandbox email, then demonstrate that the previous approval can no longer execute.

Use separate test data for all exercises. Deploy from the existing Vercel project and preserve its private Blob configuration. Check the public asset and `/api/health` revision when available.
