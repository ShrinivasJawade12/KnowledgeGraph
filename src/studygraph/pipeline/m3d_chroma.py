"""
Load the EXISTING bge embeddings (outputs/index/*.npy + *_meta.json) into a
persistent Chroma vector store. Does NOT re-run the pipeline or re-embed anything.

    python src/studygraph/m3d_chroma.py                 # build/upsert the collection
    python src/studygraph/m3d_chroma.py query "linear regression"
"""
import sys, json
from pathlib import Path
import numpy as np
import chromadb
from studygraph.config import OUTPUTS_DIR

CHROMA_PATH = str(OUTPUTS_DIR / "chroma")


def build(doc_id):
    idx = OUTPUTS_DIR / "index"
    emb = np.load(idx / f"{doc_id}_emb.npy").astype(float)
    meta = json.loads((idx / f"{doc_id}_meta.json").read_text(encoding="utf-8"))
    assert len(meta) == emb.shape[0], "meta / embedding count mismatch"

    client = chromadb.PersistentClient(path=CHROMA_PATH)
    col = client.get_or_create_collection(
        name=doc_id.lower(), metadata={"hnsw:space": "cosine"})

    ids, docs, metas, vecs = [], [], [], []
    for row, m in zip(emb, meta):
        ids.append(m["chunk_id"])
        docs.append(m.get("text", "") or "")
        metas.append({                       # Chroma metadata must be primitives
            "modality": m.get("modality") or "text",
            "section_id": m.get("section_id") or "",
            "chapter": m.get("chapter") or "",
            "section": m.get("section") or "",
            "subsection": m.get("subsection") or "",
            "page_start": int(m.get("page_start") or 0),
            "page_end": int(m.get("page_end") or 0),
            "subject_id": doc_id.lower(),
        })
        vecs.append(row.tolist())

    col.upsert(ids=ids, embeddings=vecs, documents=docs, metadatas=metas)
    print(f"Stored {len(ids)} chunks in Chroma collection '{col.name}' "
          f"at {CHROMA_PATH}")
    print(f"Collection now holds {col.count()} items.")


def query(doc_id, text, k=5):
    # embed the query with the SAME local bge model used in the pipeline
    from studygraph.llm_clients import EmbeddingModel
    q = np.asarray(EmbeddingModel().encode([text], is_query=True)[0], dtype=float).tolist()

    client = chromadb.PersistentClient(path=CHROMA_PATH)
    col = client.get_collection(name=doc_id.lower())
    res = col.query(query_embeddings=[q], n_results=k)
    for i, (cid, doc, md, dist) in enumerate(zip(
            res["ids"][0], res["documents"][0], res["metadatas"][0], res["distances"][0]), 1):
        loc = md.get("subsection") or md.get("section") or md.get("chapter")
        print(f"{i}. dist={dist:.3f}  {cid}  p{md.get('page_start')}  {loc}")
        print(f"     {doc[:110].strip()}...")


def main():
    doc_id = "Data_Science"
    if len(sys.argv) >= 2 and sys.argv[1] == "query":
        query(doc_id, " ".join(sys.argv[2:]))
    else:
        if len(sys.argv) >= 2:
            doc_id = sys.argv[1]
        build(doc_id)


if __name__ == "__main__":
    main()