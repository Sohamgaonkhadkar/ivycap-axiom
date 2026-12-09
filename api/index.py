"""Vercel entry point for the same-origin Axiom API."""
import os
import re
from urllib.parse import parse_qsl, urlencode

if os.getenv("VERCEL_ENV") == "preview":
    # Preview checks must never mutate the production Blob snapshot.
    os.environ["AXIOM_STORAGE"] = "sqlite"
    os.environ["AXIOM_DATABASE"] = "/tmp/axiom-preview.sqlite"
else:
    os.environ.setdefault("AXIOM_STORAGE", "vercel")
os.environ.setdefault("AXIOM_COOKIE_SECURE", "true")

from backend.axiom.main import app as axiom  # noqa: E402
from starlette.responses import JSONResponse  # noqa: E402


async def app(scope, receive, send):
    if scope["type"] == "http":
        params = parse_qsl(scope.get("query_string", b"").decode("ascii"), keep_blank_values=True)
        forwarded = next((value for key, value in params if key == "__axiom_path"), "")
        path = scope["path"]
        if path in {"/", "/api/index"}:
            if not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", forwarded) or any(
                part in {".", ".."} for part in forwarded.split("/")
            ):
                await JSONResponse({"detail": "API endpoint not found"}, status_code=404)(scope, receive, send)
                return
            path = "/api/" + forwarded
        query = urlencode([(key, value) for key, value in params if key != "__axiom_path"]).encode()
        scope = {**scope, "path": path, "raw_path": path.encode(), "query_string": query}
    await axiom(scope, receive, send)
