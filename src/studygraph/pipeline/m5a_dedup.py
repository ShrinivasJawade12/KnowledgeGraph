import sys, re, json
from pathlib import Path
import numpy as np
from rapidfuzz import fuzz

sys.stdout.reconfigure(encoding="utf-8")
from studygraph.llm_clients import EmbeddingModel
from studygraph.config import OUTPUTS_DIR

COSINE_TH = 0.85   # embedding-similarity flag threshold (tunable)
FUZZY_TH = 88      # string-similarity flag threshold


def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"\s+", " ", (s or "").lower())).strip()


def slug(s, used):
    base = re.sub(r"[^a-z0-9]+", "-", (s or "concept").lower()).strip("-") or "concept"
    cid, n = f"concept-{base}", 1
    while cid in used:
        n += 1; cid = f"concept-{base}-{n}"
    used.add(cid)
    return cid


def main():
    doc_id = sys.argv[1] if len(sys.argv) > 1 else "Data_Science"
    raw = json.loads((OUTPUTS_DIR / f"{doc_id}_concepts_raw.json").read_text(encoding="utf-8"))

    # 1) exact-match clustering on normalized canonical_name
    clusters = {}
    for c in raw:
        key = norm(c["canonical_name"]) or norm(c["name"])
        clusters.setdefault(key, []).append(c)

    used, canon = set(), []
    for key, members in clusters.items():
        central = next((m for m in members if m.get("centrality") == "central"), members[0])
        names = {m["name"] for m in members} | {m["canonical_name"] for m in members}
        types = [m["concept_type"] for m in members]
        canon_name = max((m["canonical_name"] for m in members), key=len)
        cid = slug(canon_name, used)
        canon.append({
            "canonical_id": cid,
            "canonical_name": canon_name,
            "aliases": sorted(names - {canon_name}),
            "concept_type": max(set(types), key=types.count),
            "type_votes": {t: types.count(t) for t in set(types)},
            "short_description": central["short_description"],
            "detailed_explanation": central["detailed_explanation"],
            "centrality": "central" if any(m.get("centrality") == "central"
                                           for m in members) else "mentioned",
            "member_count": len(members),
            "sources": [{"source_concept_id": m["concept_id"],
                         "section_id": m["section_id"], "chapter": m["chapter"],
                         "section": m["section"], "subsection": m["subsection"],
                         "page_start": m["page_start"], "page_end": m["page_end"],
                         "evidence": m["supporting_evidence"]} for m in members],
        })

    # 2) flag near-duplicate candidates (embeddings + fuzzy) — DO NOT merge
    emb = np.asarray(EmbeddingModel().encode(
        [f"{c['canonical_name']}. {c['short_description']}" for c in canon]),
        dtype=np.float32)
    sims = emb @ emb.T
    candidates = []
    for i in range(len(canon)):
        for j in range(i + 1, len(canon)):
            cos = float(sims[i, j])
            fz = fuzz.token_sort_ratio(canon[i]["canonical_name"],
                                       canon[j]["canonical_name"])
            if cos >= COSINE_TH or fz >= FUZZY_TH:
                candidates.append({
                    "a_id": canon[i]["canonical_id"], "b_id": canon[j]["canonical_id"],
                    "a_name": canon[i]["canonical_name"], "b_name": canon[j]["canonical_name"],
                    "a_type": canon[i]["concept_type"], "b_type": canon[j]["concept_type"],
                    "a_desc": canon[i]["short_description"], "b_desc": canon[j]["short_description"],
                    "cosine": round(cos, 3), "fuzzy": fz,
                })
    candidates.sort(key=lambda x: -max(x["cosine"], x["fuzzy"] / 100))

    (OUTPUTS_DIR / f"{doc_id}_concepts_canonical_stage5a.json").write_text(
        json.dumps(canon, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUTPUTS_DIR / f"{doc_id}_merge_candidates.json").write_text(
        json.dumps(candidates, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Raw concepts:            {len(raw)}")
    print(f"After exact-match merge: {len(canon)} canonical concepts")
    print(f"Near-duplicate candidates flagged for LLM review: {len(candidates)}\n")
    print("Top candidate pairs (name A  <->  name B | cosine | fuzzy):")
    for c in candidates[:20]:
        print(f"  {c['a_name'][:28]:<28} <-> {c['b_name'][:28]:<28} "
              f"| {c['cosine']:.2f} | {c['fuzzy']}")


if __name__ == "__main__":
    main()