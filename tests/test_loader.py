from studygraph.ladybug_store import lb
from studygraph.pipeline.m7b_load_ladybug import load_graph
from tests.conftest import SAMPLE_GRAPH, SUBJECT


def rows(conn, q, p=None):
    return conn.execute(q, p or {}).get_as_pl().to_dicts()


def make_conn(tmp_path):
    db = lb.Database(str(tmp_path / "l.lbdb"))
    return db, lb.Connection(db)


def test_load_counts_skip_unknown_rel_type(tmp_path):
    _db, conn = make_conn(tmp_path)
    assert load_graph(conn, SAMPLE_GRAPH, SUBJECT) == (3, 3)


def test_node_properties_round_trip(tmp_path):
    _db, conn = make_conn(tmp_path)
    load_graph(conn, SAMPLE_GRAPH, SUBJECT)
    a = rows(conn, "MATCH (c:Concept {id:'ds-a'}) RETURN c.name AS name, c.pages AS pages, "
                   "c.aliases AS aliases, c.subject_id AS sid, c.description AS d")[0]
    assert a == {"name": "Alpha", "pages": [3, 4], "aliases": ["A"], "sid": SUBJECT, "d": "about alpha"}


def test_edge_properties_and_empty_evidence_dropped(tmp_path):
    _db, conn = make_conn(tmp_path)
    load_graph(conn, SAMPLE_GRAPH, SUBJECT)
    r = rows(conn, "MATCH (:Concept {id:'ds-a'})-[r:USES]->(:Concept {id:'ds-b'}) "
                   "RETURN r.confidence AS c, r.evidence AS ev, r.occurrences AS occ, "
                   "r.needs_review AS nr, r.origin AS o")[0]
    assert r == {"c": 0.9, "ev": ["e1"], "occ": 2, "nr": False, "o": "intra_section"}


def test_reload_is_idempotent(tmp_path):
    _db, conn = make_conn(tmp_path)
    load_graph(conn, SAMPLE_GRAPH, SUBJECT)
    load_graph(conn, SAMPLE_GRAPH, SUBJECT)
    assert rows(conn, "MATCH (c:Concept) RETURN count(c) AS n")[0]["n"] == 3
    assert rows(conn, "MATCH ()-[r]->() RETURN count(r) AS n")[0]["n"] == 3


def test_other_subject_untouched_on_reload(tmp_path):
    _db, conn = make_conn(tmp_path)
    other = {"nodes": [{"id": "x1", "name": "X", "type": "concept", "short_description": ""}],
             "edges": []}
    load_graph(conn, other, "other_subject")
    load_graph(conn, SAMPLE_GRAPH, SUBJECT)
    load_graph(conn, SAMPLE_GRAPH, SUBJECT)
    assert rows(conn, "MATCH (c:Concept {subject_id:'other_subject'}) RETURN count(c) AS n")[0]["n"] == 1


def test_unregistered_subject_is_discovered_by_api(tmp_path, monkeypatch):
    import gc
    from fastapi.testclient import TestClient
    from studygraph import ladybug_store
    from studygraph.api import main
    from studygraph.config import settings

    path = tmp_path / "x.lbdb"
    db = lb.Database(str(path)); conn = lb.Connection(db)
    load_graph(conn, SAMPLE_GRAPH, "subject9_cloud_computing")
    conn.close(); del conn, db; gc.collect()

    monkeypatch.setattr(settings, "ladybug_db_path", path)
    ladybug_store._database.cache_clear()
    with TestClient(main.app) as c:
        subs = {s["id"]: s for s in c.get("/subjects").json()}
        assert subs["subject9_cloud_computing"]["name"] == "Cloud Computing"
        assert subs["subject9_cloud_computing"]["concept_count"] == 3
        assert len(c.get("/subjects/subject9_cloud_computing/graph").json()["nodes"]) == 3
    ladybug_store._database.cache_clear(); gc.collect()
