"""
Load <doc>_graph.json into the LadybugDB file the API reads.

    PYTHONPATH=src python -m studygraph.pipeline.m7b_load_ladybug Data_Science

Stop the API first: LadybugDB allows only one writer, and the API holds the file open.
Re-running is idempotent: only this subject's concepts are replaced.
"""
import json
import sys

from studygraph.config import OUTPUTS_DIR, settings
from studygraph.schema import CONCEPT_DDL, RELATION_TYPES, rel_ddl


def ensure_schema(conn):
    conn.execute(CONCEPT_DDL)
    for rt in RELATION_TYPES:
        conn.execute(rel_ddl(rt))


def load_graph(conn, graph: dict, subject_id: str):
    """Write nodes/edges of `graph` into `conn`. Returns (node_count, edge_count)."""
    ensure_schema(conn)
    # wipe only THIS subject so subjects stay isolated and re-runs are idempotent
    conn.execute("MATCH (c:Concept {subject_id: $sid}) DETACH DELETE c", {"sid": subject_id})

    for n in graph["nodes"]:
        conn.execute(
            "CREATE (:Concept {id: $id, subject_id: $sid, name: $name, type: $type, "
            "aliases: $aliases, description: $descr, centrality: $cent, "
            "chapters: $chapters, pages: $pages})",
            {"id": n["id"], "sid": subject_id, "name": n["name"], "type": n["type"],
             "aliases": n.get("aliases") or [], "descr": n.get("short_description") or "",
             "cent": n.get("centrality"), "chapters": n.get("chapters") or [],
             "pages": [int(p) for p in n.get("pages") or []]})

    edges = 0
    for e in graph["edges"]:
        if e["rel_type"] not in RELATION_TYPES:   # whitelist: type is interpolated below
            continue
        conn.execute(
            f"MATCH (a:Concept {{id: $s}}), (b:Concept {{id: $t}}) "
            f"CREATE (a)-[:{e['rel_type']} {{confidence: $conf, origin: $origin, "
            f"needs_review: $nr, explanation: $expl, evidence: $ev, sections: $sec, "
            f"occurrences: $occ}}]->(b)",
            {"s": e["source_id"], "t": e["target_id"], "conf": e.get("confidence"),
             "origin": e.get("origin", "intra_section"),
             "nr": bool(e.get("needs_review", False)), "expl": e.get("explanation") or "",
             "ev": [x for x in e.get("evidence", []) if x],
             "sec": [x for x in e.get("sections", []) if x],
             "occ": int(e.get("occurrences", 1))})
        edges += 1
    return len(graph["nodes"]), edges


def main():
    from studygraph.ladybug_store import lb
    sys.stdout.reconfigure(encoding="utf-8")
    doc_id = sys.argv[1] if len(sys.argv) > 1 else settings.default_doc_id
    graph = json.loads((OUTPUTS_DIR / f"{doc_id}_graph.json").read_text(encoding="utf-8"))
    model = json.loads((OUTPUTS_DIR / f"{doc_id}_m2_model.json").read_text(encoding="utf-8"))
    subject_id = model["meta"]["subject_id"]

    db = lb.Database(str(settings.ladybug_db_path))
    conn = lb.Connection(db)
    try:
        n, e = load_graph(conn, graph, subject_id)
    finally:
        conn.close()
    print(f"Loaded subject '{subject_id}': {n} nodes, {e} edges -> {settings.ladybug_db_path}")


if __name__ == "__main__":
    main()
