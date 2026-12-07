"""
StudyGraph backend API (FastAPI).

Run from the repo root (any one of these):

    python -m studygraph.api.main                                  # needs PYTHONPATH=src
    PYTHONPATH=src uvicorn studygraph.api.main:app --reload --port 8000
    $env:PYTHONPATH="src"; uvicorn studygraph.api.main:app --reload --port 8000   # PowerShell

Host/port can be set with API_HOST / API_PORT (defaults 0.0.0.0 / 8000).
"""
import os

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from studygraph.api.routes import graph, study
from studygraph.config import settings

app = FastAPI(title="StudyGraph API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(graph.router)
app.include_router(study.router)


if __name__ == "__main__":
    uvicorn.run(app, host=os.getenv("API_HOST", "0.0.0.0"), port=int(os.getenv("API_PORT", "8000")))
