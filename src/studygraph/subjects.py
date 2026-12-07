"""Subject registry: loaded from settings.subjects_file (JSON) at call time, so it can be
edited without code changes. Subjects found in the graph DB but missing from the file are
still served, with a name derived from their subject_id."""
import json
import re

from studygraph.config import settings


def registry() -> list:
    path = settings.subjects_file
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def pretty_name(subject_id: str) -> str:
    """'subject7_machine_learning' -> 'Machine Learning'."""
    core = re.sub(r"^subject\d*_?", "", subject_id or "") or subject_id or "Subject"
    return core.replace("_", " ").replace("-", " ").title()


def discovered(subject_id: str) -> dict:
    return {"id": subject_id, "name": pretty_name(subject_id), "subject_id": subject_id,
            "icon": "📘", "description": ""}


def find(sid: str, db_subject_ids=()) -> dict | None:
    """Look up by registry id, by stored subject_id, or among subjects found in the DB."""
    for s in registry():
        if sid in (s["id"], s["subject_id"]):
            return s
    return discovered(sid) if sid in db_subject_ids else None


def name_for_subject_id(subject_id: str) -> str:
    for s in registry():
        if s["subject_id"] == subject_id:
            return s["name"]
    return pretty_name(subject_id)


def for_doc(doc_id: str) -> dict:
    """Registry entry for a pipeline document (matched on doc_id), or a derived one."""
    for s in registry():
        if s.get("doc_id") == doc_id:
            return s
    sid = "subject_" + re.sub(r"[^a-z0-9]+", "_", doc_id.lower()).strip("_")
    return {**discovered(sid), "name": doc_id.replace("_", " ")}
