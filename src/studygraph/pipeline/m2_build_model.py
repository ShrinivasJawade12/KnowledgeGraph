import sys, re, json
from pathlib import Path
import fitz  # PyMuPDF
from studygraph import subjects
from studygraph.config import OUTPUTS_DIR
sys.stdout.reconfigure(encoding="utf-8")


FRONTMATTER = {"About PA-ADOPT", "Preface", "About OER", "Table of Contents"}


def strip_number(title: str):
    """'14.1.2 Regression' -> ('14.1.2', 'Regression'); returns (number|None, clean)."""
    m = re.match(r"^\s*(\d+(?:\.\d+)*)\.?\s+(.*)$", title)
    if m:
        return m.group(1), m.group(2).strip()
    return None, title.strip()


def classify(number, clean_title, under_appendix):
    if under_appendix or clean_title.lower().startswith("solutions for"):
        return "solution"
    if "practice questions" in clean_title.lower():
        return "practice"
    if clean_title in FRONTMATTER:
        return "frontmatter"
    if clean_title.lower() == "references":
        return "reference"
    return "content"


def parent_number(number):
    if not number or "." not in number:
        return None
    return number.rsplit(".", 1)[0]


def find_heading_y(page, clean_title):
    """Vertical position of a heading on its start page; 0 if not found."""
    targets = [clean_title]
    # also try just the last 3 words, for odd spacing/garbling
    words = clean_title.split()
    if len(words) > 3:
        targets.append(" ".join(words[:4]))
    for t in targets:
        if not t.strip():
            continue
        rects = page.search_for(t)
        if rects:
            return min(r.y0 for r in rects)
    return 0.0


def collect_text(doc, s_pg, s_y, e_pg, e_y):
    parts = []
    for pno in range(s_pg, e_pg + 1):
        page = doc[pno]
        for b in page.get_text("dict")["blocks"]:
            if b.get("type") != 0:
                continue
            y0 = b["bbox"][1]
            if pno == s_pg and y0 < s_y - 0.5:
                continue
            if pno == e_pg and y0 >= e_y - 0.5:
                continue
            block_lines = [
                "".join(sp["text"] for sp in ln.get("spans", []))
                for ln in b.get("lines", [])
            ]
            txt = "\n".join(block_lines).strip()
            if txt:
                parts.append(txt)
    return "\n\n".join(parts).strip()


def in_span(pno, y, s_pg, s_y, e_pg, e_y):
    if pno < s_pg or pno > e_pg:
        return False
    if pno == s_pg and y < s_y - 0.5:
        return False
    if pno == e_pg and y >= e_y - 0.5:
        return False
    return True


def build(pdf_path: Path, subject_id: str = None):
    doc = fitz.open(pdf_path)
    doc_id = pdf_path.stem
    toc = doc.get_toc()  # [level, title, page(1-based)]

    # 1) Build ordered section skeleton with precise start (page, y)
    under_appendix = False
    secs = []
    for level, title, page1 in toc:
        number, clean = strip_number(title)
        if clean.lower() == "appendix":
            under_appendix = True
        s_pg = page1 - 1
        s_y = find_heading_y(doc[s_pg], clean)
        secs.append({
            "number": number, "title": clean, "level": level,
            "type": classify(number, clean, under_appendix and clean.lower() != "appendix"),
            "s_pg": s_pg, "s_y": s_y,
        })

    # 2) End boundary = next section's start; last ends at doc end
    for i, s in enumerate(secs):
        if i + 1 < len(secs):
            s["e_pg"], s["e_y"] = secs[i + 1]["s_pg"], secs[i + 1]["s_y"]
        else:
            s["e_pg"], s["e_y"] = doc.page_count - 1, float("inf")

    # 3) IDs + parent links (by numbering)
    num_to_id = {}
    for i, s in enumerate(secs):
        s["id"] = f"sec-{s['number']}" if s["number"] else f"sec-f{i}"
        if s["number"]:
            num_to_id[s["number"]] = s["id"]
    for s in secs:
        p = parent_number(s["number"])
        s["parent_id"] = num_to_id.get(p)

    # 4) Text per section
    for s in secs:
        s["text"] = collect_text(doc, s["s_pg"], s["s_y"], s["e_pg"], s["e_y"])
        s["char_count"] = len(s["text"])

    # 5) Tables -> markdown, assigned to containing section
    tables = []
    for pno in range(doc.page_count):
        page = doc[pno]
        try:
            found = page.find_tables()
        except Exception:
            found = None
        for ti, tb in enumerate(found.tables if found else []):
            y0 = tb.bbox[1]
            owner = next((s for s in secs
                          if in_span(pno, y0, s["s_pg"], s["s_y"], s["e_pg"], s["e_y"])), None)
            tables.append({
                "id": f"tbl-p{pno+1}-{ti}",
                "page": pno + 1,
                "section_id": owner["id"] if owner else None,
                "markdown": tb.to_markdown(),
            })

    # 6) Figures -> saved + located + best-effort caption, assigned to section
    fig_dir = OUTPUTS_DIR / "figures"; fig_dir.mkdir(parents=True, exist_ok=True)
    figures = []
    for pno in range(doc.page_count):
        page = doc[pno]
        for fi, info in enumerate(page.get_image_info(xrefs=True)):
            xref = info.get("xref", 0)
            if not xref:
                continue
            bbox = info["bbox"]  # x0,y0,x1,y1
            # caption: first text block just below the image starting with Figure/Fig
            caption = None
            for b in page.get_text("dict")["blocks"]:
                if b.get("type") != 0:
                    continue
                by0 = b["bbox"][1]
                if 0 <= by0 - bbox[3] <= 90:
                    t = " ".join(sp["text"] for ln in b.get("lines", [])
                                 for sp in ln.get("spans", [])).strip()
                    if re.match(r"(?i)^(figure|fig\.?)\b", t):
                        caption = t[:300]
                        break
            try:
                img = doc.extract_image(xref)
                fname = fig_dir / f"{doc_id}_p{pno+1}_{fi}.{img['ext']}"
                fname.write_bytes(img["image"])
                saved = str(fname)
            except Exception:
                saved = None
            owner = next((s for s in secs
                          if in_span(pno, bbox[1], s["s_pg"], s["s_y"], s["e_pg"], s["e_y"])), None)
            figures.append({
                "id": f"fig-p{pno+1}-{fi}",
                "page": pno + 1,
                "section_id": owner["id"] if owner else None,
                "bbox": [round(v, 1) for v in bbox],
                "caption": caption,
                "image_path": saved,
                "vision_description": None,  # filled in a later milestone
            })

    model = {
        "meta": {
            "subject_id": subject_id or subjects.for_doc(doc_id)["subject_id"], "doc_id": doc_id,
            "num_pages": doc.page_count,
            "num_sections": len(secs),
            "num_content_sections": sum(s["type"] == "content" for s in secs),
            "num_tables": len(tables), "num_figures": len(figures),
        },
        "sections": [{k: s[k] for k in
                      ("id", "number", "title", "level", "type", "parent_id",
                       "s_pg", "e_pg", "char_count", "text")} for s in secs],
        "tables": tables,
        "figures": figures,
    }
    # rename page keys for readability
    for s in model["sections"]:
        s["page_start"] = s.pop("s_pg") + 1
        s["page_end"] = s.pop("e_pg") + 1
    return model


def main():
    if len(sys.argv) < 2:
        print("Usage: python m2_build_model.py <path-to-pdf> [--subject-id ID]")
        sys.exit(1)
    pdf_path = Path(sys.argv[1])
    subject_id = (sys.argv[sys.argv.index("--subject-id") + 1]
                  if "--subject-id" in sys.argv else None)
    model = build(pdf_path, subject_id)

    out = OUTPUTS_DIR / f"{pdf_path.stem}_m2_model.json"
    out.write_text(json.dumps(model, indent=2, ensure_ascii=False), encoding="utf-8")

    m = model["meta"]
    print(f"\n=== {pdf_path.name} — normalized model ===")
    print(f"Sections: {m['num_sections']} "
          f"(content={m['num_content_sections']}) | "
          f"tables={m['num_tables']} | figures={m['num_figures']}")
    print("\nContent sections (id | pages | chars | title):")
    for s in model["sections"]:
        if s["type"] == "content":
            print(f"  {s['id']:<12} p{s['page_start']:>3}-{s['page_end']:<3} "
                  f"{s['char_count']:>6}c  {s['title']}")
    print("\nSkipped (non-content):")
    for s in model["sections"]:
        if s["type"] != "content":
            print(f"  [{s['type']:<11}] {s['title']}")
    print(f"\nFull model -> {out}")


if __name__ == "__main__":
    main()