# StudyGraph

PDF → concept knowledge graph (LadybugDB) → study app (React) with FastAPI backend.

## Layout
```
src/studygraph/
  config.py          settings + paths (ROOT/DATA/OUTPUTS), env vars
  schema.py          LadybugDB schema + relation types (shared by API and loader)
  ladybug_store.py   read-only LadybugDB connection
  llm_clients.py     LLM / vision / embedding wrappers
  api/
    main.py          FastAPI app, CORS, router wiring
    routes/graph.py  /subjects, /subjects/{id}/graph, /concepts/{id}
    routes/study.py  /study-guide, /study-guide/route
    repository.py    graph queries      subjects.py  subject registry
    schemas.py       request/response models
    guide_prompts.py prompt building + objective guardrail
    llm.py           shared LLM client
  pipeline/          offline build: m1..m7a (PDF -> graph JSON), m7b_load_ladybug, common.py
frontend/index.html  single-file UI (React via CDN, no build step)
tests/               pytest suite
data/raw/            source PDFs
outputs/             pipeline artifacts
```

## Run backend
```
pip install -r requirements.txt
cp .env.example .env        # fill in keys
PYTHONPATH=src uvicorn studygraph.api.main:app --host 0.0.0.0 --port 8000
```
(PowerShell: `$env:PYTHONPATH="src"; uvicorn studygraph.api.main:app --port 8000`)
Or: `PYTHONPATH=src python -m studygraph.api.main` (set `API_PORT` to change the port).

## Run pipeline (from repo root, PYTHONPATH=src)
```
python -m studygraph.pipeline.m2_build_model "data/raw/Data_Science.pdf"
python -m studygraph.pipeline.m3a_chunk outputs/Data_Science_m2_model.json
python -m studygraph.pipeline.m4_extract
python -m studygraph.pipeline.m5a_dedup Data_Science
python -m studygraph.pipeline.m5b_verify Data_Science
python -m studygraph.pipeline.m6a_relations Data_Science
python -m studygraph.pipeline.m7a_build_graph Data_Science
python -m studygraph.pipeline.m7b_load_ladybug Data_Science   # stop the API first
```

## Frontend
`frontend/index.html` is the whole UI (HTML + CSS + JS). No npm/build needed; it loads React etc. from CDN.
- Local: `cd frontend && python -m http.server 5173`, open http://localhost:5173
- Hosting: upload `index.html` to any static host (Netlify, GitHub Pages, S3, nginx).
- Backend URL: edit `window.STUDYGRAPH_API_URL` near the top of `index.html`.
- Set `CORS_ORIGINS` on the backend to the frontend's deployed origin.

## Notes
- The API reads `knowledge_graph.lbdb` (LadybugDB). That file is not in git: copy it to the host or set `LADYBUG_DB_PATH`.
- `m7b_load_ladybug` writes the graph into the `.lbdb` file; stop the API while it runs (single writer).
- Embeddings use AWS Bedrock (Titan), so the host needs AWS credentials.

## Tests
```
pip install -r requirements-dev.txt
pytest
```
Tests build a temporary LadybugDB file, so no external services or API keys are needed (the LLM is faked). On Windows, LadybugDB needs the PostgreSQL DLLs; set `PG_BIN` if PostgreSQL isn't under `C:\Program Files\PostgreSQL`.

## Data stores
- LadybugDB: concept graph (`knowledge_graph.lbdb`)
- ChromaDB: chunk embeddings (`outputs/chroma`, built by `pipeline/m3d_chroma.py`)
- SQLite: used internally by ChromaDB; the codebase has no other database.
