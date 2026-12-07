"""LadybugDB read queries used by the routes."""
import polars as pl

from studygraph.ladybug_store import get_connection
from studygraph.schema import RELATION_TYPES


def query_rows(conn, query, params=None):
    """Execute a LadybugDB query and return rows as dictionaries."""
    result = conn.execute(query, params or {})
    try:
        # Build the frame from plain rows: LadybugDB's Arrow export (get_as_pl) can crash
        # the process with an access violation under repeated use.
        frame = pl.DataFrame(result.get_all(), schema=result.get_column_names(),
                             orient="row", infer_schema_length=None)
    finally:
        result.close()
    return frame.to_dicts()


def get_concept(conn, cid):
    rows = query_rows(
        conn,
        """
        MATCH (c:Concept {id: $cid})
        RETURN c.id AS id,
               c.name AS name,
               c.type AS type,
               c.description AS description,
               c.aliases AS aliases,
               c.chapters AS chapters,
               c.pages AS pages,
               c.centrality AS centrality,
               c.subject_id AS subject_id
        """,
        {"cid": cid},
    )
    return rows[0] if rows else None


def get_neighbors(conn, cid, rel_type=None, include_description=False):
    """Fetch incoming and outgoing relationships for a concept."""
    neighbors = []

    relation_types = [rel_type] if rel_type else RELATION_TYPES

    for relation in relation_types:
        if relation not in RELATION_TYPES:
            continue

        description_field = (
            ", n.description AS description" if include_description else ""
        )

        outgoing = query_rows(
            conn,
            f"""
            MATCH (c:Concept {{id: $cid}})-[r:{relation}]->(n:Concept)
            RETURN '{relation}' AS rel_type,
                   'out' AS direction,
                   n.id AS id,
                   n.name AS name,
                   n.type AS type
                   {description_field},
                   coalesce(r.needs_review, false) AS inferred,
                   r.explanation AS explanation
            """,
            {"cid": cid},
        )

        incoming = query_rows(
            conn,
            f"""
            MATCH (n:Concept)-[r:{relation}]->(c:Concept {{id: $cid}})
            RETURN '{relation}' AS rel_type,
                   'in' AS direction,
                   n.id AS id,
                   n.name AS name,
                   n.type AS type
                   {description_field},
                   coalesce(r.needs_review, false) AS inferred,
                   r.explanation AS explanation
            """,
            {"cid": cid},
        )

        neighbors.extend(outgoing)
        neighbors.extend(incoming)

    return neighbors


def node_count(nsid: str) -> int:
    with get_connection() as conn:
        rows = query_rows(
            conn,
            """
            MATCH (c:Concept {subject_id: $sid})
            RETURN count(c) AS n
            """,
            {"sid": nsid},
        )
    return int(rows[0]["n"]) if rows else 0


def subject_ids_in_db() -> list:
    with get_connection() as conn:
        rows = query_rows(conn, "MATCH (c:Concept) RETURN DISTINCT c.subject_id AS sid")
    return [r["sid"] for r in rows if r["sid"]]
