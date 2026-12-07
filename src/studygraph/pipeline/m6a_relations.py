import sys, re, json, time
from enum import Enum
from collections import defaultdict
from pathlib import Path
from typing import List
from pydantic import BaseModel, Field

sys.stdout.reconfigure(encoding="utf-8")
from studygraph.llm_clients import LLMClient
from studygraph.config import OUTPUTS_DIR


class RelType(str, Enum):
    IS_A = "IS_A"; PART_OF = "PART_OF"; HAS_COMPONENT = "HAS_COMPONENT"
    HAS_SUBTOPIC = "HAS_SUBTOPIC"; PREREQUISITE_OF = "PREREQUISITE_OF"
    USES = "USES"; APPLIES_TO = "APPLIES_TO"; DERIVED_FROM = "DERIVED_FROM"
    RELATED_TO = "RELATED_TO"


class Relationship(BaseModel):
    source_id: str
    target_id: str
    rel_type: RelType
    explanation: str
    evidence: str = Field(description="short verbatim phrase from the section text")
    confidence: float


class RelationList(BaseModel):
    relationships: List[Relationship]


PROMPT = """You identify relationships BETWEEN concepts within ONE textbook section,
for a knowledge graph. You get the section text and the concepts (with ids) found in it.
Extract only relationships the SECTION TEXT actually supports between the listed concepts.

Relationship types (pick the MOST precise one):
IS_A, PART_OF, HAS_COMPONENT, HAS_SUBTOPIC, PREREQUISITE_OF, USES, APPLIES_TO, DERIVED_FROM, RELATED_TO

Rules:
- Use ONLY the concept ids provided; never invent concepts or ids.
- Direction matters: source -> target as the type reads (A PREREQUISITE_OF B = A needed before B).
- Do NOT connect every pair; omit pairs with no real supported relationship.
- Do NOT infer PREREQUISITE from the order concepts appear in the text.
- evidence: a short verbatim phrase copied from the section text.
- confidence 0.0-1.0; lower when the text only weakly implies the link.
- Use RELATED_TO only when no more specific type fits.

SECTION: {title}
CONCEPTS:
{concepts}

SECTION TEXT:
\"\"\"{text}\"\"\"
"""


def norm(s):
    return re.sub(r"\s+", " ", (s or "").lower()).strip()


def ev_ok(ev, text):
    e, t = norm(ev), norm(text)
    if not e:
        return False
    return e[:40] in t or len(set(e.split()) & set(t.split())) / max(len(e.split()), 1) >= 0.6


def main():
    doc_id = sys.argv[1] if len(sys.argv) > 1 else "Data_Science"
    sleep = float(sys.argv[sys.argv.index("--sleep") + 1]) if "--sleep" in sys.argv else 4.0

    model = json.loads((OUTPUTS_DIR / f"{doc_id}_m2_model.json").read_text(encoding="utf-8"))
    canon = json.loads((OUTPUTS_DIR / f"{doc_id}_concepts_canonical.json").read_text(encoding="utf-8"))

    sec2c = defaultdict(dict)  # section_id -> {canonical_id: concept}
    for c in canon:
        for s in c["sources"]:
            sec2c[s["section_id"]][c["canonical_id"]] = c
    sec_text = {s["id"]: s for s in model["sections"]}

    rels_path = OUTPUTS_DIR / f"{doc_id}_relationships_raw.json"
    done_path = OUTPUTS_DIR / f"{doc_id}_rel_done.json"
    rels = json.loads(rels_path.read_text(encoding="utf-8")) if rels_path.exists() else []
    done = set(json.loads(done_path.read_text(encoding="utf-8"))) if done_path.exists() else set()

    sections = [s for s in model["sections"]
                if s["type"] == "content" and len(sec2c.get(s["id"], {})) >= 2]
    client = LLMClient()
    print(f"{len(sections)} sections with >=2 concepts; {len(done)} already done.\n")

    def safe(prompt):
        for a in range(5):
            try:
                return client.complete(prompt, RelationList)
            except Exception as e:
                m = str(e)
                w = 60 * (a + 1) if ("RESOURCE_EXHAUSTED" in m or "429" in m) else 5
                print(f"   retry in {w}s ({m[:70]})"); time.sleep(w)
        return None

    for s in sections:
        if s["id"] in done:
            continue
        concepts = list(sec2c[s["id"]].values())
        valid = {c["canonical_id"] for c in concepts}
        listing = "\n".join(f"- id={c['canonical_id']} | {c['canonical_name']} "
                            f"({c['concept_type']})" for c in concepts)
        res = safe(PROMPT.format(title=s["title"], concepts=listing, text=s["text"]))
        if res is None:
            print("stopping; rerun to resume."); break

        kept = 0
        for i, r in enumerate(res.relationships):
            if r.source_id == r.target_id or r.source_id not in valid or r.target_id not in valid:
                continue
            rels.append({
                "edge_id": f"{s['id']}::r{i}",
                "source_id": r.source_id, "target_id": r.target_id,
                "rel_type": r.rel_type.value, "explanation": r.explanation,
                "evidence": r.evidence, "confidence": round(max(0.0, min(1.0, r.confidence)), 2),
                "evidence_verified": ev_ok(r.evidence, s["text"]),
                "section_id": s["id"],
                "chapter": next((src.get("chapter", "") for src in concepts[0]["sources"]
                                 if src["section_id"] == s["id"]), ""),
                "page_start": s["page_start"], "page_end": s["page_end"],
                "origin": "intra_section",
            })
            kept += 1
        done.add(s["id"])
        rels_path.write_text(json.dumps(rels, indent=2, ensure_ascii=False), encoding="utf-8")
        done_path.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")
        print(f"{s['id']} ({len(concepts)} concepts) -> {kept} edges")
        time.sleep(sleep)

    low = sum(1 for r in rels if not r["evidence_verified"] or r["confidence"] < 0.5)
    print(f"\nTotal edges: {len(rels)} | low-confidence/unverified (review): {low}")
    print(f"Saved -> {rels_path}")


if __name__ == "__main__":
    main()