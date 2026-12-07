"""
StudyGraph backend API (FastAPI).

Run from the repo root:
    PYTHONPATH=src uvicorn studygraph.api.main:app --reload --port 8000
"""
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
