import sys, json
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
from config import settings
from neo4j import GraphDatabase

ALLOWED = {"IS_A", "PART_OF", "HAS_COMPONENT", "HAS_SUBTOPIC", "PREREQUISITE_OF",
           "USES", "APPLIES_TO", "DERIVED_FROM", "RELATED_TO"}


def main():
    doc_id = sys.argv[1] if len(sys.argv) > 1 else "Data_Science"
    graph = json.loads(Path(f"outputs/{doc_id}_graph.json").read_text(encoding="utf-8"))
    model = json.loads(Path(f"outputs/{doc_id}_m2_model.json").read_text(encoding="utf-8"))
    subject_id = model["meta"]["subject_id"]

    nodes = [{
        "id": n["id"], "subject_id": subject_id, "name": n["name"],
        "type": n["type"], "aliases": n.get("aliases", []),
        "description": n["short_description"], "centrality": n.get("centrality"),
        "chapters": n.get("chapters", []), "pages": n.get("pages", []),
    } for n in graph["nodes"]]

    by_type = defaultdict(list)
    for e in graph["edges"]:
        if e["rel_type"] not in ALLOWED:
            continue
        by_type[e["rel_type"]].append({
            "source_id": e["source_id"], "target_id": e["target_id"],
            "props": {
                "confidence": e["confidence"],
                "origin": e.get("origin", "intra_section"),
                "needs_review": e.get("needs_review", False),
                "explanation": e["explanation"],
                "evidence": [x for x in e.get("evidence", []) if x],
                "sections": [x for x in e.get("sections", []) if x],
                "occurrences": e.get("occurrences", 1),
            },
        })

    driver = GraphDatabase.driver(
        settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password))
    with driver.session() as s:
        s.run("CREATE CONSTRAINT concept_id IF NOT EXISTS "
              "FOR (c:Concept) REQUIRE c.id IS UNIQUE")
        # wipe only THIS subject, so re-runs are idempotent and subjects stay isolated
        s.run("MATCH (c:Concept {subject_id:$sid}) DETACH DELETE c", sid=subject_id)
        s.run("UNWIND $rows AS n MERGE (c:Concept {id:n.id}) SET c += n", rows=nodes)
        total = 0
        for rtype, rows in by_type.items():
            s.run(f"""
                UNWIND $rows AS e
                MATCH (a:Concept {{id:e.source_id}}), (b:Concept {{id:e.target_id}})
                MERGE (a)-[r:`{rtype}`]->(b)
                SET r += e.props
            """, rows=rows)
            total += len(rows)
        counts = s.run("MATCH (c:Concept {subject_id:$sid}) RETURN count(c) AS n",
                       sid=subject_id).single()["n"]
    driver.close()
    print(f"Loaded subject '{subject_id}': {counts} nodes, {total} edges into Neo4j.")
    print("Browse at http://localhost:7474 — try:")
    print(f"  MATCH (c:Concept {{subject_id:'{subject_id}'}}) RETURN c LIMIT 50")


if __name__ == "__main__":
    main()