"""
StudyGraph backend API (FastAPI).

Run from the repo root (any one of these):

    python src/studygraph/api/main.py                              # simplest
    python -m studygraph.api.main                                  # needs PYTHONPATH=src
    PYTHONPATH=src uvicorn studygraph.api.main:app --reload --port 8010
    $env:PYTHONPATH="src"; uvicorn studygraph.api.main:app --reload --port 8010   # PowerShell

Host/port can be set with API_HOST / API_PORT (defaults 0.0.0.0 / 8010).
The UI is served at http://localhost:<API_PORT>/ (from FRONTEND_DIR).
"""
import os
import sys
from pathlib import Path

if __package__ in (None, ""):   # run as a plain script: make `studygraph` importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import uvicorn  # noqa: E402
from fastapi import FastAPI, HTTPException  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import FileResponse, JSONResponse  # noqa: E402

from studygraph.api.routes import graph, study  # noqa: E402
from studygraph.config import settings  # noqa: E402
from studygraph.ladybug_store import DatabaseMissing  # noqa: E402

app = FastAPI(title="StudyGraph API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(graph.router)


@app.exception_handler(DatabaseMissing)
def database_missing(_request, exc):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


app.include_router(study.router)


@app.get("/", include_in_schema=False)
def ui():
    """Serve the single-file frontend, so one server hosts both UI and API."""
    page = settings.frontend_dir / "index.html"
    if not page.exists():
        raise HTTPException(404, f"frontend not found at {page} (set FRONTEND_DIR)")
    return FileResponse(page)


if __name__ == "__main__":
    uvicorn.run(app, host=os.getenv("API_HOST", "0.0.0.0"), port=int(os.getenv("API_PORT", "8010")))
