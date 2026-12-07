import sys, json
from pathlib import Path
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
from studygraph.llm_clients import EmbeddingModel
from studygraph.config import OUTPUTS_DIR

INDEX_DIR = OUTPUTS_DIR / "index"


def embed_text(chunk):
    """Prepend the section label so short fragments stay grounded."""
    label = chunk.get("subsection") or chunk.get("section") or chunk.get("chapter") or ""
    return f"{label}\n{chunk['text']}".strip()


def build(chunks_path):
    chunks = json.loads(Path(chunks_path).read_text(encoding="utf-8"))
    model = EmbeddingModel()
    texts = [embed_text(c) for c in chunks]
    print(f"Embedding {len(texts)} chunks with {model.model_name}...")
    emb = np.asarray(model.encode(texts), dtype=np.float32)

    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    doc_id = chunks[0]["doc_id"]
    np.save(INDEX_DIR / f"{doc_id}_emb.npy", emb)
    meta = [{k: c.get(k) for k in
             ("chunk_id", "modality", "section_id", "chapter", "section",
              "subsection", "page_start", "page_end", "char_len", "text")}
            for c in chunks]
    (INDEX_DIR / f"{doc_id}_meta.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    (INDEX_DIR / f"{doc_id}_manifest.json").write_text(json.dumps(
        {"doc_id": doc_id, "model": model.model_name,
         "dim": int(emb.shape[1]), "n_chunks": int(emb.shape[0])}, indent=2),
        encoding="utf-8")
    print(f"Saved index ({emb.shape[0]}x{emb.shape[1]}) -> {INDEX_DIR}")


def query(doc_id, text, k=5):
    emb = np.load(INDEX_DIR / f"{doc_id}_emb.npy")
    meta = json.loads((INDEX_DIR / f"{doc_id}_meta.json").read_text(encoding="utf-8"))
    q = np.asarray(EmbeddingModel().encode([text], is_query=True)[0], dtype=np.float32)
    scores = emb @ q
    for rank, i in enumerate(np.argsort(-scores)[:k], 1):
        m = meta[i]
        loc = m["subsection"] or m["section"] or m["chapter"]
        print(f"{rank}. {scores[i]:.3f}  [{m['modality']}] {m['chunk_id']}  "
              f"p{m['page_start']}  {loc}")
        print(f"     {m['text'][:110].strip()}...")


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "build":
        build(sys.argv[2])
    elif len(sys.argv) >= 4 and sys.argv[1] == "query":
        query(sys.argv[2], " ".join(sys.argv[3:]))
    else:
        print('Usage:\n  m3c_embed.py build outputs/Data_Science_chunks.json\n'
              '  m3c_embed.py query Data_Science "linear regression"')


if __name__ == "__main__":
    main()