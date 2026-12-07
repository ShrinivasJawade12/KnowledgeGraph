import gc

import pytest

from studygraph.api.repository import query_rows
from studygraph.ladybug_store import lb
from studygraph.pipeline.m7b_load_ladybug import load_graph
from tests.conftest import SAMPLE_GRAPH, SUBJECT


def rows(conn, q, p=None):
    return query_rows(conn, q, p)


@pytest.fixture
def conn(tmp_path):
    """Fresh DB per test. Close the connection before the database: freeing them in the
    other order crashes the native library later in the run."""
    db = lb.Database(str(tmp_path / "l.lbdb"))
    c = lb.Connection(db)
    yield c
    c.close()
    db.close()
    del c, db
    gc.collect()


def test_load_counts_skip_unknown_rel_type(conn):
    assert load_graph(conn, SAMPLE_GRAPH, SUBJECT) == (3, 3)


def test_node_properties_round_trip(conn):
    load_graph(conn, SAMPLE_GRAPH, SUBJECT)
    a = rows(conn, "MATCH (c:Concept {id:'ds-a'}) RETURN c.name AS name, c.pages AS pages, "
                   "c.aliases AS aliases, c.subject_id AS sid, c.description AS d")[0]
    assert a == {"name": "Alpha", "pages": [3, 4], "aliases": ["A"], "sid": SUBJECT, "d": "about alpha"}


def test_edge_properties_and_empty_evidence_dropped(conn):
    load_graph(conn, SAMPLE_GRAPH, SUBJECT)
    r = rows(conn, "MATCH (:Concept {id:'ds-a'})-[r:USES]->(:Concept {id:'ds-b'}) "
                   "RETURN r.confidence AS c, r.evidence AS ev, r.occurrences AS occ, "
                   "r.needs_review AS nr, r.origin AS o")[0]
    assert r == {"c": 0.9, "ev": ["e1"], "occ": 2, "nr": False, "o": "intra_section"}


def test_reload_is_idempotent(conn):
    load_graph(conn, SAMPLE_GRAPH, SUBJECT)
    load_graph(conn, SAMPLE_GRAPH, SUBJECT)
    assert rows(conn, "MATCH (c:Concept) RETURN count(c) AS n")[0]["n"] == 3
    assert rows(conn, "MATCH ()-[r]->() RETURN count(r) AS n")[0]["n"] == 3


def test_other_subject_untouched_on_reload(conn):
    other = {"nodes": [{"id": "x1", "name": "X", "type": "concept", "short_description": ""}],
             "edges": []}
    load_graph(conn, other, "other_subject")
    load_graph(conn, SAMPLE_GRAPH, SUBJECT)
    load_graph(conn, SAMPLE_GRAPH, SUBJECT)
    assert rows(conn, "MATCH (c:Concept {subject_id:'other_subject'}) RETURN count(c) AS n")[0]["n"] == 1


def test_unregistered_subject_is_discovered_by_api(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from studygraph import ladybug_store
    from studygraph.api import main
    from studygraph.config import settings

    path = tmp_path / "x.lbdb"
    db = lb.Database(str(path))
    writer = lb.Connection(db)
    load_graph(writer, SAMPLE_GRAPH, "subject9_cloud_computing")
    writer.close()
    db.close()
    del writer, db
    gc.collect()

    monkeypatch.setattr(settings, "ladybug_db_path", path)
    ladybug_store._database.cache_clear()
    with TestClient(main.app) as c:
        subs = {s["id"]: s for s in c.get("/subjects").json()}
        assert subs["subject9_cloud_computing"]["name"] == "Cloud Computing"
        assert subs["subject9_cloud_computing"]["concept_count"] == 3
        assert len(c.get("/subjects/subject9_cloud_computing/graph").json()["nodes"]) == 3
    ladybug_store._database.cache_clear(); gc.collect()
