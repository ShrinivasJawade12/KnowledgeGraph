import gc

import pytest

from studygraph.config import settings

SUBJECT = "subject1_data_science"   # maps to API subject id "data_science"

SAMPLE_GRAPH = {
    "nodes": [
        {"id": "ds-a", "name": "Alpha", "type": "concept", "short_description": "about alpha",
         "aliases": ["A"], "centrality": "central", "chapters": ["1 Intro"], "pages": [3, 4]},
        {"id": "ds-b", "name": "Beta", "type": "technique", "short_description": "about beta",
         "chapters": ["2 Stats"], "pages": [10]},
        {"id": "ds-c", "name": "Gamma", "type": "concept", "short_description": "about gamma",
         "chapters": ["1 Intro"], "pages": [5]},
    ],
    "edges": [
        {"source_id": "ds-a", "target_id": "ds-b", "rel_type": "USES", "confidence": 0.9,
         "explanation": "alpha uses beta", "evidence": ["e1", ""], "sections": ["1.1"],
         "occurrences": 2},
        {"source_id": "ds-b", "target_id": "ds-c", "rel_type": "PART_OF", "confidence": 0.5,
         "explanation": "beta part of gamma"},
        {"source_id": "ds-a", "target_id": "ds-c", "rel_type": "RELATED_TO", "confidence": 0.8,
         "explanation": "inferred link", "needs_review": True, "origin": "cross_section"},
        {"source_id": "ds-a", "target_id": "ds-c", "rel_type": "NOT_A_REAL_TYPE",
         "explanation": "must be skipped"},
    ],
}


@pytest.fixture
def lbdb_path(tmp_path):
    """A real LadybugDB file populated by the loader."""
    from studygraph.ladybug_store import lb
    from studygraph.pipeline.m7b_load_ladybug import load_graph

    path = tmp_path / "test.lbdb"
    db = lb.Database(str(path))
    conn = lb.Connection(db)
    load_graph(conn, SAMPLE_GRAPH, SUBJECT)
    conn.close()
    del conn, db
    gc.collect()          # release the write lock before the API opens it read-only
    return path


@pytest.fixture
def client(lbdb_path, monkeypatch):
    from fastapi.testclient import TestClient
    from studygraph import ladybug_store
    from studygraph.api import main

    monkeypatch.setattr(settings, "ladybug_db_path", lbdb_path)
    ladybug_store._database.cache_clear()
    with TestClient(main.app) as c:
        yield c
    ladybug_store._database.cache_clear()
    gc.collect()
