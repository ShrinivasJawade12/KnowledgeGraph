import sys, json, time
from enum import Enum
from typing import List
import numpy as np
import networkx as nx
from pydantic import BaseModel

sys.stdout.reconfigure(encoding="utf-8")
from studygraph.llm_clients import LLMClient, EmbeddingModel
from studygraph import subjects
from studygraph.config import OUTPUTS_DIR, settings

TH = 0.50          # min cosine to consider a cross-component pair
MAX_CAND = 80      # cap candidates (controls LLM cost)
BATCH = 12


class RelType(str, Enum):
    IS_A = "IS_A"; PART_OF = "PART_OF"; HAS_COMPONENT = "HAS_COMPONENT"
    HAS_SUBTOPIC = "HAS_SUBTOPIC"; PREREQUISITE_OF = "PREREQUISITE_OF"
    USES = "USES"; APPLIES_TO = "APPLIES_TO"; DERIVED_FROM = "DERIVED_FROM"
    RELATED_TO = "RELATED_TO"


class CrossRel(BaseModel):
    pair_index: int
    has_relationship: bool
    source_id: str
    target_id: str
    rel_type: RelType
    explanation: str
    confidence: float


class CrossRelList(BaseModel):
    results: List[CrossRel]


PROMPT = """These are candidate pairs of concepts from DIFFERENT parts of a {subject}
textbook. They did NOT appear together in one section, so judge only from each concept's
description whether a MEANINGFUL, specific relationship exists.

Types: IS_A, PART_OF, HAS_COMPONENT, HAS_SUBTOPIC, PREREQUISITE_OF, USES, APPLIES_TO, DERIVED_FROM, RELATED_TO
Rules:
- Use ONLY the given ids; direction matters (source -> target).
- Be conservative: if in doubt, set has_relationship=false. Do NOT link loosely-related pairs.
- Return exactly one result per pair_index.

PAIRS:
{pairs}
"""


def main():
    doc_id = sys.argv[1] if len(sys.argv) > 1 else settings.default_doc_id
    sleep = float(sys.argv[sys.argv.index("--sleep") + 1]) if "--sleep" in sys.argv else 4.0
    graph = json.loads((OUTPUTS_DIR / f"{doc_id}_graph.json").read_text(encoding="utf-8"))
    nodes, edges = graph["nodes"], graph["edges"]
    by_id = {n["id"]: n for n in nodes}

    G = nx.Graph()
    G.add_nodes_from(n["id"] for n in nodes)
    G.add_edges_from((e["source_id"], e["target_id"]) for e in edges)
    comp_of = {}
    for ci, comp in enumerate(nx.connected_components(G)):
        for n in comp:
            comp_of[n] = ci
    existing = {(e["source_id"], e["target_id"]) for e in edges}
    existing |= {(b, a) for a, b in existing}

    ids = [n["id"] for n in nodes]
    emb = np.asarray(EmbeddingModel().encode(
        [f"{by_id[i]['name']}. {by_id[i]['short_description']}" for i in ids]),
        dtype=np.float32)
    sims = emb @ emb.T

    cand = []
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            if comp_of[ids[i]] == comp_of[ids[j]]:
                continue
            if (ids[i], ids[j]) in existing:
                continue
            cos = float(sims[i, j])
            if cos >= TH:
                cand.append((cos, ids[i], ids[j]))
    cand.sort(reverse=True)
    cand = cand[:MAX_CAND]
    print(f"{len(cand)} cross-component candidates (cosine >= {TH}).")

    out = OUTPUTS_DIR / f"{doc_id}_relationships_cross.json"
    done_path = OUTPUTS_DIR / f"{doc_id}_cross_done.json"
    accepted = json.loads(out.read_text(encoding="utf-8")) if out.exists() else []
    done = json.loads(done_path.read_text(encoding="utf-8")) if done_path.exists() else 0

    client = LLMClient()
    batches = [cand[i:i + BATCH] for i in range(0, len(cand), BATCH)]
    for bi in range(done, len(batches)):
        batch = batches[bi]
        listing = "\n".join(
            f"[{k}] A: id={a} name={by_id[a]['name']} type={by_id[a]['type']} "
            f"desc={by_id[a]['short_description']}  ||  B: id={b} name={by_id[b]['name']} "
            f"type={by_id[b]['type']} desc={by_id[b]['short_description']}"
            for k, (_, a, b) in enumerate(batch))
        res = None
        for attempt in range(5):
            try:
                res = client.complete(PROMPT.format(pairs=listing, subject=subjects.for_doc(doc_id)["name"]), CrossRelList)
                break
            except Exception as e:
                m = str(e)
                w = 60 * (attempt + 1) if ("RESOURCE_EXHAUSTED" in m or "429" in m) else 5
                print(f"   retry in {w}s ({m[:70]})"); time.sleep(w)
        if res is None:
            print("stopping; rerun to resume."); break

        valid = {a for _, a, _ in batch} | {b for _, _, b in batch}
        kept = 0
        for r in res.results:
            if not r.has_relationship:
                continue
            if r.source_id == r.target_id or r.source_id not in valid or r.target_id not in valid:
                continue
            accepted.append({
                "edge_id": f"cross::b{bi}::{r.pair_index}",
                "source_id": r.source_id, "target_id": r.target_id,
                "rel_type": r.rel_type.value, "explanation": r.explanation,
                "evidence": "(inferred from concept descriptions; no shared section)",
                "confidence": round(max(0.0, min(1.0, r.confidence)), 2),
                "evidence_verified": False, "needs_review": True,
                "section_id": None, "origin": "cross_section_inferred",
            })
            kept += 1
        done = bi + 1
        out.write_text(json.dumps(accepted, indent=2, ensure_ascii=False), encoding="utf-8")
        done_path.write_text(json.dumps(done), encoding="utf-8")
        print(f"batch {bi+1}/{len(batches)} -> {kept} edges")
        time.sleep(sleep)

    print(f"\nTotal cross-section edges: {len(accepted)} (all flagged needs_review)")
    print(f"Saved -> {out}")


if __name__ == "__main__":
    main()