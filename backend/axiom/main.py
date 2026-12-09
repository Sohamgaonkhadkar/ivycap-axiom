"""Single-origin FastAPI application and local sandbox scheduler."""
from contextlib import asynccontextmanager
import asyncio
import logging

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from . import api, outreach, store

log = logging.getLogger(__name__)


async def scheduler():
    while True:
        await asyncio.sleep(15)
        try:
            await run_in_threadpool(outreach.schedule_tick)
        except Exception:
            log.exception("Local sandbox scheduler tick failed")


@asynccontextmanager
async def lifespan(application):
    store.initialise()
    store.recover_interrupted_runs()
    worker = asyncio.create_task(scheduler())
    try:
        yield
    finally:
        worker.cancel()


app = FastAPI(title="IvyCap Axiom", version="0.1.0", lifespan=lifespan)
app.include_router(api.router)


@app.middleware("http")
async def apply_headers(request: Request, call_next):
    if request.method in ("POST", "PATCH", "PUT", "DELETE") and request.headers.get("sec-fetch-site") == "cross-site":
        return JSONResponse({"detail": "Cross-site mutations are blocked"}, status_code=403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "microphone=(self), camera=(), geolocation=()"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    with store.connect() as db:
        db.execute("SELECT COUNT(*) FROM funds").fetchone()
    return {"status": "ready"}


dist = store.ROOT / "frontend" / "dist"
if (dist / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")


@app.get("/{path:path}", include_in_schema=False)
def view(path: str):
    if path.startswith(("api/", "assets/")):
        return JSONResponse({"detail": "Endpoint or asset was not found"}, status_code=404)
    if (dist / "index.html").is_file():
        return FileResponse(dist / "index.html", headers={"Cache-Control": "no-cache"})
    return JSONResponse({"name": "IvyCap Axiom", "detail": "Run npm ci and npm run build in frontend/ to build the web application."})
