import sys, json
from collections import Counter, defaultdict
from pathlib import Path
import networkx as nx
from studygraph.config import OUTPUTS_DIR

sys.stdout.reconfigure(encoding="utf-8")


def main():
    doc_id = sys.argv[1] if len(sys.argv) > 1 else "Data_Science"
    canon = json.loads((OUTPUTS_DIR / f"{doc_id}_concepts_canonical.json").read_text(encoding="utf-8"))
    rels = json.loads((OUTPUTS_DIR / f"{doc_id}_relationships_raw.json").read_text(encoding="utf-8"))
    cross_path = OUTPUTS_DIR / f"{doc_id}_relationships_cross.json"
    if cross_path.exists():
        rels += json.loads(cross_path.read_text(encoding="utf-8"))

    # nodes
    nodes = []
    for c in canon:
        chs = [s["chapter"] for s in c["sources"] if s.get("chapter")]
        nodes.append({
            "id": c["canonical_id"], "name": c["canonical_name"],
            "type": c["concept_type"], "aliases": c.get("aliases", []),
            "short_description": c["short_description"],
            "centrality": c.get("centrality"),
            "primary_chapter": Counter(chs).most_common(1)[0][0] if chs else "",
            "chapters": sorted(set(chs)),
            "pages": sorted({s["page_start"] for s in c["sources"]}),
        })
    node_ids = {n["id"] for n in nodes}
    chapter_of = {n["id"]: n["primary_chapter"] for n in nodes}

    # edges: dedupe (source,target,type), merge evidence/sections, keep max confidence
    emap = {}
    for r in rels:
        if r["source_id"] not in node_ids or r["target_id"] not in node_ids:
            continue
        k = (r["source_id"], r["target_id"], r["rel_type"])
        if k not in emap:
            emap[k] = {"source_id": r["source_id"], "target_id": r["target_id"],
                       "rel_type": r["rel_type"], "explanation": r["explanation"],
                       "confidence": r["confidence"], "evidence": [r["evidence"]],
                       "sections": [r["section_id"]], "occurrences": 1,
                       "origin": r.get("origin", "intra_section"),
                       "needs_review": r.get("needs_review", False)}
        else:
            e = emap[k]; e["occurrences"] += 1
            e["sections"].append(r["section_id"]); e["evidence"].append(r["evidence"])
            if r["confidence"] > e["confidence"]:
                e["confidence"] = r["confidence"]; e["explanation"] = r["explanation"]
    edges = list(emap.values())

    graph = {
        "meta": {"subject_id": canon[0]["sources"][0].get("section_id") and
                 canon[0].get("subject_id", ""), "doc_id": doc_id,
                 "node_count": len(nodes), "edge_count": len(edges)},
        "nodes": nodes, "edges": edges,
    }
    out = OUTPUTS_DIR / f"{doc_id}_graph.json"
    out.write_text(json.dumps(graph, indent=2, ensure_ascii=False), encoding="utf-8")

    # ---- stats (Stage 8 evaluation) ----
    G = nx.DiGraph()
    for n in nodes:
        G.add_node(n["id"])
    for e in edges:
        G.add_edge(e["source_id"], e["target_id"])

    isolated = [n for n in G.nodes if G.degree(n) == 0]
    comps = sorted((len(c) for c in nx.weakly_connected_components(G)), reverse=True)
    cross = sum(1 for e in edges
                if chapter_of[e["source_id"]] != chapter_of[e["target_id"]])
    deg = sorted(G.degree, key=lambda x: -x[1])[:10]
    id2name = {n["id"]: n["name"] for n in nodes}

    print(f"=== {doc_id} graph ===")
    print(f"Nodes: {len(nodes)} | Edges (deduped): {len(edges)} "
          f"(from {len(rels)} raw)")
    print(f"Isolated nodes (no edges): {len(isolated)}")
    print(f"Weakly-connected components: {len(comps)} | sizes: {comps[:10]}")
    print(f"Cross-chapter edges: {cross}")
    print("\nRelationship types:")
    for t, n in Counter(e["rel_type"] for e in edges).most_common():
        print(f"  {t:<16} {n}")
    print("\nTop hub concepts (by degree):")
    for nid, d in deg:
        print(f"  {d:>3}  {id2name[nid]}")
    print(f"\nSaved graph -> {out}")


if __name__ == "__main__":
    main()