# StudyGraph

PDF → concept knowledge graph (LadybugDB) → study app (React) with FastAPI backend.

## Layout
```
src/studygraph/
  config.py          settings + paths (ROOT/DATA/OUTPUTS), env vars
  subjects.py        subject registry (reads config/subjects.json, discovers DB subjects)
  schema.py          LadybugDB schema + relation types (shared by API and loader)
  ladybug_store.py   read-only LadybugDB connection
  llm_clients.py     LLM / vision / embedding wrappers
  api/
    main.py          FastAPI app, CORS, router wiring
    routes/graph.py  /subjects, /subjects/{id}/graph, /concepts/{id}
    routes/study.py  /study-guide, /study-guide/route
    repository.py    graph queries
    schemas.py       request/response models
    guide_prompts.py prompt building + objective guardrail
    llm.py           shared LLM client
  pipeline/          offline build: m1..m7a (PDF -> graph JSON), m7b_load_ladybug, common.py
frontend/index.html  single-file UI (React via CDN, no build step), served by the API at /
config/subjects.json subject list (names, icons, doc_id -> subject_id)
tests/               pytest suite
data/raw/            source PDFs
outputs/             pipeline artifacts
```

## Run (backend + UI on one server)
```powershell
pip install -r requirements.txt
copy .env.example .env            # fill in keys
python src\studygraph\api\main.py
```
Open http://localhost:8010/ for the UI (API endpoints are on the same server).
Change the port with `$env:API_PORT="<port>"` (or `API_PORT` in `.env`) before starting.

Alternatives: `$env:PYTHONPATH="src"; uvicorn studygraph.api.main:app --reload --port 8010`
(bash: `PYTHONPATH=src uvicorn studygraph.api.main:app --reload --port 8010`).

## Configuration (all via `.env` / environment)
| Variable | Default | Purpose |
|---|---|---|
| `LADYBUG_DB_PATH` | `./knowledge_graph.lbdb` | graph database file |
| `API_HOST` / `API_PORT` | `0.0.0.0` / `8010` | where the server listens |
| `CORS_ORIGINS` | localhost:5173/4173 | extra origins allowed to call the API |
| `SUBJECTS_FILE` | `config/subjects.json` | subject registry |
| `DOC_ID` | `Data_Science` | default document for pipeline steps |
| `FRONTEND_DIR` | `./frontend` | folder whose `index.html` is served at `/` |
| `DATA_DIR` / `OUTPUTS_DIR` | `./data` / `./outputs` | pipeline input/output |
| `PG_BIN` | newest `C:\Program Files\PostgreSQL\<version>\bin` | Windows DLLs for LadybugDB |
| `LLM_PROVIDER`, `LLM_MODEL`, keys, `BEDROCK_*` | see `.env.example` | LLM + embeddings |

## Subjects
Subjects are not hardcoded. `/subjects` returns every entry in `config/subjects.json` plus any
`subject_id` found in the graph DB that the file doesn't list (named from the id, e.g.
`subject9_cloud_computing` -> "Cloud Computing"). To add a book: add an entry with its `doc_id`
(the PDF file name without `.pdf`), run the pipeline for it, and load it with `m7b_load_ladybug`.
The UI picks the subject from `?subject=<id>`, else the last one used, else the first with data.

## Run pipeline (from repo root, PYTHONPATH=src)
Steps take the document id (PDF name without `.pdf`) as their argument; without one they use `DOC_ID`.
```
python -m studygraph.pipeline.m2_build_model "data/raw/Data_Science.pdf"   # [--subject-id ID]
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
- Easiest: open it from the API server (`http://localhost:<API_PORT>/`); it then calls that same server.
- Separate static host (Netlify, S3, nginx, `python -m http.server`): open it once with
  `?api=https://your-api-host` (remembered in the browser; `?api=auto` resets), and add the
  page's origin to `CORS_ORIGINS`.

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
