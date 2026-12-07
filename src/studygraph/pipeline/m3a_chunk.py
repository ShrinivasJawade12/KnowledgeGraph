import sys, re, json
from pathlib import Path
import math
from studygraph.config import OUTPUTS_DIR

sys.stdout.reconfigure(encoding="utf-8")

TARGET_CHARS = 1900   # ~512 tokens for bge; sections at/under this stay one chunk
OVERLAP_CHARS = 150
MIN_SECTION_CHARS = 20  # drop bare-heading sections like "Appendix"
EXTRACTABLE = {"content"}  # which section types become chunks


def split_paragraphs(text):
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    return paras or [text.strip()]


def split_sentences(para):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", para) if s.strip()]

def pack(text):
    """Split only if needed; into N roughly equal parts, so no tiny tails."""
    if len(text) <= TARGET_CHARS:
        return [text]
    n = math.ceil(len(text) / TARGET_CHARS)
    target = math.ceil(len(text) / n) + 60
    chunks, cur = [], ""
    for para in split_paragraphs(text):
        units = [para] if len(para) <= target else split_sentences(para)
        for u in units:
            if cur and len(cur) + len(u) + 2 > target:
                chunks.append(cur.strip())
                cur = cur[-OVERLAP_CHARS:]
            cur += ("\n\n" if cur else "") + u
    if cur.strip():
        chunks.append(cur.strip())
    return chunks

def build_number_index(sections):
    return {s["number"]: s["title"] for s in sections if s.get("number")}


def ancestry(number, title, idx):
    """Return (chapter, section, subsection) human-readable strings."""
    chapter = section = subsection = None
    if not number:
        return None, None, None
    parts = number.split(".")
    c = parts[0]
    chapter = f"{c} {idx.get(c, '')}".strip()
    if len(parts) >= 2:
        sn = ".".join(parts[:2])
        section = f"{sn} {idx.get(sn, '')}".strip()
    if len(parts) >= 3:
        subsection = f"{number} {title}".strip()
    return chapter, section, subsection


def main():
    if len(sys.argv) < 2:
        print("Usage: python m3a_chunk.py <path-to-m2_model.json>")
        sys.exit(1)
    model = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    meta = model["meta"]
    idx = build_number_index(model["sections"])
    sec_by_id = {s["id"]: s for s in model["sections"]}

    chunks = []
    for s in model["sections"]:
        if s["type"] not in EXTRACTABLE:
            continue
        if len(s["text"].strip()) < MIN_SECTION_CHARS:   # add this
            continue
        chapter, section, subsection = ancestry(s.get("number"), s["title"], idx)
        base = {
            "subject_id": meta["subject_id"], "doc_id": meta["doc_id"],
            "section_id": s["id"], "chapter": chapter,
            "section": section, "subsection": subsection,
            "page_start": s["page_start"], "page_end": s["page_end"],
        }
        for order, piece in enumerate(pack(s["text"])):
            chunks.append({
                "chunk_id": f"{s['id']}::t{order}",
                "modality": "text", "order": order,
                "char_len": len(piece), "text": piece, **base,
            })

    # table chunks (attach to owning content section only)
    for t in model.get("tables", []):
        owner = sec_by_id.get(t["section_id"])
        if not owner or owner["type"] not in EXTRACTABLE:
            continue
        chapter, section, subsection = ancestry(
            owner.get("number"), owner["title"], idx)
        chunks.append({
            "chunk_id": f"{t['id']}",
            "modality": "table", "order": 0,
            "char_len": len(t["markdown"]), "text": t["markdown"],
            "subject_id": meta["subject_id"], "doc_id": meta["doc_id"],
            "section_id": t["section_id"], "chapter": chapter,
            "section": section, "subsection": subsection,
            "page_start": t["page"], "page_end": t["page"],
            "needs_vision_recheck": True,  # per our table-noise decision
        })

    out = OUTPUTS_DIR / f"{meta['doc_id']}_chunks.json"
    out.write_text(json.dumps(chunks, indent=2, ensure_ascii=False),
                   encoding="utf-8")

    text_chunks = [c for c in chunks if c["modality"] == "text"]
    sizes = [c["char_len"] for c in text_chunks]
    multi = {}
    for c in text_chunks:
        multi[c["section_id"]] = multi.get(c["section_id"], 0) + 1
    split_secs = {k: v for k, v in multi.items() if v > 1}

    print(f"\n=== {meta['doc_id']} — chunks ===")
    print(f"Text chunks: {len(text_chunks)} | table chunks: "
          f"{len(chunks) - len(text_chunks)}")
    print(f"Text chunk chars: min={min(sizes)} max={max(sizes)} "
          f"avg={sum(sizes)//len(sizes)}")
    print(f"Sections split into >1 chunk: {len(split_secs)}")
    for sid, n in split_secs.items():
        print(f"  {sid}: {n} chunks")
    print(f"\nFull chunks -> {out}")


if __name__ == "__main__":
    main()