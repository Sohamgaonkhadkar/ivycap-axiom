# IvyCap Axiom

Independent assignment demo for IvyCap Ventures. Arcadia Credit Partners and Arcadia Venture Debt Fund I are fictional. The workspace covers public-source investor research, an explainable shortlist, individually approved practice outreach, and synthetic operations analytics.

## Run locally

Use Python 3.11+ and Node.js 22+. The application serves the frontend, API, and local sandbox on one port.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm ci --prefix frontend
npm run build --prefix frontend
python -m uvicorn backend.axiom.main:app --host 127.0.0.1 --port 3000
```

Open [the local workspace](http://127.0.0.1:3000). Select a demo role and choose **Enter demo workspace**, or sign in with username `admin` and password `axiom-demo`. For a shared installation, copy `.env.example` to `.env`, set `AXIOM_DEMO_MODE=false`, supply a 16-character or longer `AXIOM_ADMIN_PASSWORD`, and enable `AXIOM_COOKIE_SECURE=true` behind HTTPS.

The SQLite database starts with the fictional Arcadia profile and labelled synthetic team activity. For live investor evidence, open **AI discovery** and start its default brief. The recorded assignment run is packaged in `outputs/` for offline inspection.

## Walk through the assignment

1. Open **AI discovery**, enter a brief, add any exclusions, preview its interpretation, and start research. The event log shows supported results, failures, and any shortfall.
2. Open **Investor ranking**, select a prospect, and inspect its evidence, fit components, missing information, and outreach strategy. **Evaluation** exports the run and provides assignment documents.
3. Open **Approval centre**, select an initial email, verify its source excerpts, and approve the exact action. Deliver it to the in-app sandbox. An approved follow-up can be scheduled after initial delivery. Recording a simulated reply stops the follow-up.
4. Open **AI voice practice**, request a voice action for a verified organisation, approve it, then start the browser session. Have the participant decide whether to consent to the practice conversation and text transcript. Use the microphone or type replies, and export the transcript at the end. Obtain separate approval for each new practice session.
5. Open the **Relationship tracker** table or pipeline board for the practice outcome and **Safety & audit** for suppressions. **Historical analytics** filters periods and data provenance, **Reports** exports the results, and **Team & workload** manages fictional employee tasks.

### Speech

Browser speech synthesis reads assistant replies. Microphone input requires an installed on-device English (India) speech pack or the optional server-side offline transcriber. Text input works on every supported browser. For reproducible offline microphone transcription and assistant speech, install FFmpeg with the Flite filter and run the optional installer in the activated Python environment.

```bash
bash scripts/install-speech.sh
```

Set the model path printed by the installer in `.env` and restart. Microphone access needs HTTPS or localhost. The app displays the transcript for review before the participant turn is submitted. Audio is processed in memory. The saved export contains text and the practice outcome.

## Deploy both app layers to Vercel

Use the repository root for the Vercel project. The Vite build serves the frontend, and `api/index.py` runs FastAPI as a same-origin Python function. One private Vercel Blob store holds the demo SQLite database across invocations. Conditional writes reject conflicting updates, and the blob is never delivered to browsers.

Connect a private Blob store to the project’s production environment as `BLOB_READ_WRITE_TOKEN`. Set a secret `CRON_SECRET` for the daily maintenance job. Keep the production database at its default path. An isolated test deployment can set `AXIOM_BLOB_PATH` to a separate path such as `axiom/qa.sqlite`. To reproduce the public research demo, run `AXIOM_STORAGE=vercel python -m scripts.seed_vercel` from a trusted terminal with that project’s Blob token in the environment. The initializer creates a demo database, and the seed imports only the checked-in evidence export.

Build with `npm run build` and deploy from the repository root. The app runs research in the Python function and stores progress in Blob. The daily Vercel Cron job processes scheduled sandbox follow-ups, and a follow-up due immediately is processed when scheduled. The hosted demo supports browser speech synthesis, on-device recognition where available, and text input. Run the local speech installer for server-side audio rendering and offline transcription.

An optional split deployment uses `frontend/vercel.mjs` and the root backend `Dockerfile` on a persistent HTTPS host. Configure `AXIOM_BACKEND_ORIGIN` for that split frontend. The root Vercel deployment uses a same-origin API and needs no external backend URL.

## Review and test

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
npm run build --prefix frontend
```

OpenAPI is available at `/docs`. Read [the architecture](ARCHITECTURE.md), [test report](TEST_REPORT.md), [handover](HANDOVER.md), and [interview walkthrough](docs/demo-script.md). The default discovery path uses public regulator directories and an official-source catalogue. An optional `TAVILY_API_KEY` adds search-result prioritisation and may incur usage on the configured account.
