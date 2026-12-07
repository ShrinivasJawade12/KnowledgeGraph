"""Read endpoints: subjects, subject graph, concept detail."""
from typing import Optional

from fastapi import APIRouter, HTTPException

from studygraph import subjects as subject_registry
from studygraph.api.repository import (get_concept, get_neighbors, node_count, query_rows,
                                        subject_ids_in_db)
from studygraph.ladybug_store import get_connection
from studygraph.schema import RELATION_TYPES

router = APIRouter()


@router.get("/subjects")
def subjects():
    """Registry subjects (config/subjects.json) plus any other subject found in the DB."""
    out = []
    listed = set()

    for subject in subject_registry.registry():
        listed.add(subject["subject_id"])
        out.append(_summary(subject))

    for sid in subject_ids_in_db():
        if sid not in listed:
            out.append(_summary(subject_registry.discovered(sid)))

    return out


def _summary(subject: dict) -> dict:
    n = node_count(subject["subject_id"])
    return {
        **{k: subject.get(k, "") for k in ("id", "name", "icon", "description")},
        "active": n > 0,
        "concept_count": n,
    }


@router.get("/subjects/{sid}/graph")
def graph(
    sid: str,
    include_inferred: bool = False,
    chapter: Optional[str] = None,
    rel_type: Optional[str] = None,
    min_confidence: float = 0.0,
):
    sub = subject_registry.find(sid) or subject_registry.find(sid, subject_ids_in_db())

    if not sub:
        raise HTTPException(404, "unknown subject")

    nsid = sub["subject_id"]

    if rel_type and rel_type not in RELATION_TYPES:
        raise HTTPException(400, "unknown relationship type")

    with get_connection() as conn:
        nrows = query_rows(
            conn,
            """
            MATCH (c:Concept {subject_id: $sid})
            RETURN c.id AS id,
                   c.name AS name,
                   c.type AS type,
                   c.description AS description,
                   c.centrality AS centrality,
                   c.chapters AS chapters,
                   c.pages AS pages
            """,
            {"sid": nsid},
        )

        erows = []

        for relation in RELATION_TYPES:
            if rel_type and relation != rel_type:
                continue

            rows = query_rows(
                conn,
                f"""
                MATCH (a:Concept {{subject_id: $sid}})-[r:{relation}]->(b:Concept {{subject_id: $sid}})
                RETURN a.id AS source,
                       b.id AS target,
                       '{relation}' AS rel_type,
                       r.confidence AS confidence,
                       r.origin AS origin,
                       coalesce(r.needs_review, false) AS needs_review,
                       r.explanation AS explanation
                """,
                {"sid": nsid},
            )

            erows.extend(rows)

    nodes = []

    for c in nrows:
        chapters = c.get("chapters") or []

        if chapter and chapter not in chapters:
            continue

        nodes.append({
            "id": c["id"],
            "name": c["name"],
            "type": c.get("type"),
            "description": c.get("description"),
            "centrality": c.get("centrality"),
            "chapters": chapters,
            "primary_chapter": chapters[0] if chapters else "",
            "pages": c.get("pages") or [],
        })

    keep = {n["id"] for n in nodes}

    edges = []

    for edge in erows:
        if edge["source"] not in keep or edge["target"] not in keep:
            continue

        if not include_inferred and edge["needs_review"]:
            continue

        confidence = edge["confidence"]
        confidence = 1.0 if confidence is None else confidence

        if confidence < min_confidence:
            continue

        edges.append(edge)

    return {
        "subject": {
            k: sub[k] for k in ("id", "name", "icon")
        },
        "nodes": nodes,
        "edges": edges,
    }


@router.get("/concepts/{cid}")
def concept(cid: str):
    with get_connection() as conn:
        c = get_concept(conn, cid)

        if not c:
            raise HTTPException(404, "unknown concept")

        neighbors = get_neighbors(conn, cid)

    return {
        "id": c["id"],
        "name": c["name"],
        "type": c.get("type"),
        "description": c.get("description"),
        "aliases": c.get("aliases") or [],
        "chapters": c.get("chapters") or [],
        "pages": c.get("pages") or [],
        "neighbors": neighbors,
    }
