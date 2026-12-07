import sys, re, json
from enum import Enum
from pathlib import Path
from typing import List
from pydantic import BaseModel, Field
import time

sys.stdout.reconfigure(encoding="utf-8")
from studygraph.llm_clients import LLMClient
from studygraph.config import OUTPUTS_DIR, settings


class ConceptType(str, Enum):
    main_topic = "main_topic"; subtopic = "subtopic"; algorithm = "algorithm"
    technique = "technique"; model = "model"; math_concept = "math_concept"
    component = "component"; application = "application"
    evaluation_metric = "evaluation_metric"; other = "other"


class Concept(BaseModel):
    name: str
    canonical_name: str = Field(description="Normalized/full form, e.g. 'ANN'->'Artificial Neural Network'")
    concept_type: ConceptType
    short_description: str = Field(description="One sentence, from the section only")
    detailed_explanation: str = Field(description="Grounded ONLY in this section; no outside knowledge")
    supporting_evidence: str = Field(description="A short verbatim phrase copied from the section text")
    centrality: str = Field(description="'central' if the section explains it, 'mentioned' if only referenced")


class ConceptList(BaseModel):
    concepts: List[Concept]


PROMPT = """You extract distinct knowledge concepts from ONE section of a textbook,
to build a knowledge graph. Follow these rules exactly:

- Identify ALL meaningful, DISTINCT concepts discussed — from the heading AND the
  explanatory paragraphs. A section usually contains SEVERAL concepts; never return
  just one concept for the whole section.
- A concept must be substantial enough to deserve its own node (a topic, technique,
  algorithm, model, component, math concept, application, or metric). Do NOT turn
  every noun or keyword into a concept.
- Use ONLY what THIS section states. Do NOT add concepts, facts, or explanations
  from your own general knowledge. If the section only mentions something in passing,
  set centrality='mentioned'.
- supporting_evidence MUST be a short phrase copied verbatim from the section text.
- canonical_name: the full, normalized name (expand abbreviations).

SECTION METADATA:
chapter: {chapter}
section: {section}
subsection: {subsection}
pages: {p0}-{p1}

SECTION TEXT:
\"\"\"
{text}
\"\"\"
"""


def norm(s):
    return re.sub(r"\s+", " ", s or "").strip().lower()


def evidence_verified(evidence, section_text):
    """Light guardrail: does the quoted evidence actually appear in the text?"""
    e, t = norm(evidence), norm(section_text)
    if not e:
        return False
    probe = e[:50]
    if probe and probe in t:
        return True
    ew = set(e.split())
    tw = set(t.split())
    return len(ew & tw) / max(len(ew), 1) >= 0.6


def main():
    args = sys.argv[1:]
    model_path = Path(args[0]) if args else OUTPUTS_DIR / f"{settings.default_doc_id}_m2_model.json"
    only = args[args.index("--section") + 1] if "--section" in args else None
    limit = int(args[args.index("--limit") + 1]) if "--limit" in args else None
    sleep = float(args[args.index("--sleep") + 1]) if "--sleep" in args else 4.0

    model = json.loads(model_path.read_text(encoding="utf-8"))
    idx = {s["number"]: s["title"] for s in model["sections"] if s.get("number")}
    sections = [s for s in model["sections"]
                if s["type"] == "content" and len(s["text"].strip()) >= 20]  # skip Appendix
    if only:
        sections = [s for s in sections if s["id"] == only]
    if limit:
        sections = sections[:limit]

    out = OUTPUTS_DIR / f"{model['meta']['doc_id']}_concepts_raw.json"
    all_concepts, done = [], set()
    if out.exists():
        all_concepts = json.loads(out.read_text(encoding="utf-8"))
        done = {c["section_id"] for c in all_concepts}
    print(f"Resuming — {len(done)} sections done, {len(all_concepts)} concepts so far.")

    client = LLMClient()

    def safe_complete(prompt, retries=5):
        for attempt in range(retries):
            try:
                return client.complete(prompt, ConceptList)
            except Exception as e:
                msg = str(e)
                if "RESOURCE_EXHAUSTED" in msg or "429" in msg:
                    wait = 60 * (attempt + 1)
                    print(f"   quota hit, waiting {wait}s (try {attempt+1}/{retries})...")
                    time.sleep(wait)
                else:
                    print(f"   error: {msg[:120]} — retrying in 5s")
                    time.sleep(5)
        return None

    todo = [s for s in sections if s["id"] not in done]
    print(f"{len(todo)} sections remaining this run.\n")

    for s in todo:
        num = s.get("number") or ""
        parts = num.split(".")
        chapter = f"{parts[0]} {idx.get(parts[0],'')}".strip() if num else ""
        section = (f"{'.'.join(parts[:2])} {idx.get('.'.join(parts[:2]),'')}".strip()
                   if len(parts) >= 2 else "")
        subsection = f"{num} {s['title']}" if len(parts) >= 3 else ""
        prompt = PROMPT.format(chapter=chapter, section=section,
                               subsection=subsection, p0=s["page_start"],
                               p1=s["page_end"], text=s["text"])

        result = safe_complete(prompt)
        if result is None:
            print(f"{s['id']} skipped after retries — stopping; rerun later to resume.")
            break

        print(f"{s['id']}  ({s['title']}) -> {len(result.concepts)} concepts")
        for i, c in enumerate(result.concepts):
            ver = evidence_verified(c.supporting_evidence, s["text"])
            rec = c.model_dump()
            rec.update({
                "concept_id": f"{s['id']}::c{i}",
                "subject_id": model["meta"]["subject_id"],
                "doc_id": model["meta"]["doc_id"],
                "section_id": s["id"], "chapter": chapter, "section": section,
                "subsection": subsection, "page_start": s["page_start"],
                "page_end": s["page_end"], "evidence_verified": ver,
            })
            all_concepts.append(rec)
        out.write_text(json.dumps(all_concepts, indent=2, ensure_ascii=False),
                       encoding="utf-8")  # save after EVERY section
        time.sleep(sleep)

    bad = sum(1 for c in all_concepts if not c["evidence_verified"])
    print(f"\nTotal concepts: {len(all_concepts)} | unverified: {bad}\nSaved -> {out}")

if __name__ == "__main__":
    main()