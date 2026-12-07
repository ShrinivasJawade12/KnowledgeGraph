import sys, re, json, time
from collections import defaultdict, deque
from pathlib import Path
from typing import List
from pydantic import BaseModel, Field

sys.stdout.reconfigure(encoding="utf-8")
from studygraph.llm_clients import LLMClient
from studygraph.config import OUTPUTS_DIR


class MergeGroup(BaseModel):
    canonical_name: str
    member_ids: List[str] = Field(description="canonical_ids that are the SAME concept")
    reason: str


class MergeDecision(BaseModel):
    groups: List[MergeGroup]


PROMPT = """A similarity check flagged these concepts from a textbook as POSSIBLY the same.
Decide which refer to the SAME underlying concept and should be merged — including aliases
and abbreviations (e.g. 'Pip' = 'Package Installer for Python'; 'NumPy' = 'Numerical Python').

Concepts that are merely related, opposite, or siblings MUST be kept separate — e.g.
sin vs cos, while-loop vs for-loop, parent class vs child class, supervised vs unsupervised,
degree vs betweenness centrality. Put each such concept in its OWN group (member_ids of length 1).

Rules:
- Base the decision ONLY on concept meaning, not name spelling.
- Every concept_id below must appear in exactly one group.
- A group with 2+ member_ids means "merge these"; a group with 1 means "keep separate".

CONCEPTS:
{concepts}
"""


def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"\s+", " ", (s or "").lower())).strip()


def slug(s, used):
    base = re.sub(r"[^a-z0-9]+", "-", (s or "concept").lower()).strip("-") or "concept"
    cid, n = f"concept-{base}", 1
    while cid in used:
        n += 1; cid = f"concept-{base}-{n}"
    used.add(cid); return cid


def merge_cluster(members, name_hint, used):
    names = set()
    for m in members:
        names.add(m["canonical_name"]); names.update(m.get("aliases", []))
    canon_name = name_hint or max((m["canonical_name"] for m in members), key=len)
    central = next((m for m in members if m.get("centrality") == "central"), members[0])
    types = []
    for m in members:
        types += [m["concept_type"]] * m.get("member_count", 1)
    return {
        "canonical_id": slug(canon_name, used),
        "canonical_name": canon_name,
        "aliases": sorted(names - {canon_name}),
        "concept_type": max(set(types), key=types.count),
        "short_description": central["short_description"],
        "detailed_explanation": central["detailed_explanation"],
        "centrality": "central" if any(m.get("centrality") == "central"
                                        for m in members) else "mentioned",
        "member_count": sum(m.get("member_count", 1) for m in members),
        "merged_from": [m["canonical_id"] for m in members],
        "sources": [s for m in members for s in m["sources"]],
    }


def main():
    doc_id = sys.argv[1] if len(sys.argv) > 1 else "Data_Science"
    sleep = float(sys.argv[sys.argv.index("--sleep") + 1]) if "--sleep" in sys.argv else 4.0
    canon = json.loads((OUTPUTS_DIR / f"{doc_id}_concepts_canonical_stage5a.json")
                       .read_text(encoding="utf-8"))
    cands = json.loads((OUTPUTS_DIR / f"{doc_id}_merge_candidates.json")
                       .read_text(encoding="utf-8"))
    by_id = {c["canonical_id"]: c for c in canon}

    # connected components over candidate edges
    adj = defaultdict(set)
    for e in cands:
        adj[e["a_id"]].add(e["b_id"]); adj[e["b_id"]].add(e["a_id"])
    seen, comps = set(), []
    for n in adj:
        if n in seen:
            continue
        q, comp = deque([n]), set()
        while q:
            x = q.popleft()
            if x in seen:
                continue
            seen.add(x); comp.add(x); q.extend(adj[x] - seen)
        comps.append(sorted(comp))

    dec_path = OUTPUTS_DIR / f"{doc_id}_merge_decisions.json"
    decisions = json.loads(dec_path.read_text(encoding="utf-8")) if dec_path.exists() else {}
    client = LLMClient()
    print(f"{len(comps)} candidate clusters; {len(decisions)} already decided.\n")

    for comp in comps:
        key = "|".join(comp)
        if key in decisions:
            continue
        listing = "\n".join(
            f"- id={cid} | name={by_id[cid]['canonical_name']} "
            f"| type={by_id[cid]['concept_type']} | {by_id[cid]['short_description']}"
            for cid in comp)
        for attempt in range(5):
            try:
                res: MergeDecision = client.complete(
                    PROMPT.format(concepts=listing), MergeDecision)
                decisions[key] = res.model_dump()
                merges = [g.member_ids for g in res.groups if len(g.member_ids) > 1]
                print(f"cluster {comp} -> merges: {merges or 'none (all kept separate)'}")
                break
            except Exception as ex:
                msg = str(ex)
                wait = 60 * (attempt + 1) if ("RESOURCE_EXHAUSTED" in msg or "429" in msg) else 5
                print(f"   retry in {wait}s ({msg[:80]})"); time.sleep(wait)
        else:
            print("   stopping; rerun to resume."); break
        dec_path.write_text(json.dumps(decisions, indent=2, ensure_ascii=False),
                            encoding="utf-8")
        time.sleep(sleep)

    # apply: union-find over affirmed merges
    parent = {cid: cid for cid in by_id}
    name_hint = {}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x

    for key, dec in decisions.items():
        for g in dec["groups"]:
            ids = [i for i in g["member_ids"] if i in parent]
            for i in ids[1:]:
                parent[find(i)] = find(ids[0])
            if len(ids) > 1:
                name_hint[find(ids[0])] = g["canonical_name"]

    clusters = defaultdict(list)
    for cid in by_id:
        clusters[find(cid)].append(by_id[cid])

    used, final = set(), []
    for root, members in clusters.items():
        if len(members) == 1:
            final.append(members[0])
        else:
            final.append(merge_cluster(members, name_hint.get(root), used))

    out = OUTPUTS_DIR / f"{doc_id}_concepts_canonical.json"
    out.write_text(json.dumps(final, indent=2, ensure_ascii=False), encoding="utf-8")
    applied = sum(1 for m in clusters.values() if len(m) > 1)
    print(f"\nStage5a: {len(canon)} -> Stage5b final: {len(final)} concepts "
          f"({applied} merges applied)\nSaved -> {out}")


if __name__ == "__main__":
    main()