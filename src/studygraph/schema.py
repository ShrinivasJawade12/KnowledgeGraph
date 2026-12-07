"""LadybugDB graph schema shared by the API (reads) and the loader (writes)."""

RELATION_TYPES = [
    "USES",
    "APPLIES_TO",
    "RELATED_TO",
    "IS_A",
    "PART_OF",
    "HAS_COMPONENT",
    "PREREQUISITE_OF",
    "HAS_SUBTOPIC",
    "DERIVED_FROM",
]

CONCEPT_DDL = (
    "CREATE NODE TABLE IF NOT EXISTS Concept("
    "id STRING, subject_id STRING, name STRING, type STRING, aliases STRING[], "
    "description STRING, centrality STRING, chapters STRING[], pages INT64[], "
    "PRIMARY KEY(id))"
)

REL_PROPS = ("confidence DOUBLE, origin STRING, needs_review BOOLEAN, explanation STRING, "
             "evidence STRING[], sections STRING[], occurrences INT64")


def rel_ddl(rel_type: str) -> str:
    assert rel_type in RELATION_TYPES, rel_type
    return f"CREATE REL TABLE IF NOT EXISTS {rel_type}(FROM Concept TO Concept, {REL_PROPS})"
