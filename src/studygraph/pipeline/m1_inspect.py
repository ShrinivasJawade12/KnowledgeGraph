import sys, json, statistics
from collections import Counter
from pathlib import Path
import fitz  # PyMuPDF
from studygraph.config import OUTPUTS_DIR


def page_text_profile(page):
    """How much selectable text vs how many images -> detect scanned pages."""
    text = page.get_text("text")
    images = page.get_images(full=True)
    return {
        "chars": len(text.strip()),
        "has_text_layer": len(text.strip()) > 20,
        "num_images": len(images),
    }


def collect_font_sizes(doc):
    """Body text size = the most common span size. Headings are larger."""
    sizes = []
    for page in doc:
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    if span["text"].strip():
                        sizes.append(round(span["size"], 1))
    body = Counter(sizes).most_common(1)[0][0] if sizes else 0
    return body, sorted(set(s for s in sizes if s > body), reverse=True)


def heading_candidates(doc, body_size, max_items=60):
    """Spans noticeably larger than body text = likely headings."""
    out = []
    threshold = body_size * 1.15
    for pno, page in enumerate(doc, start=1):
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                spans = line.get("spans", [])
                if not spans:
                    continue
                text = " ".join(s["text"] for s in spans).strip()
                size = max(s["size"] for s in spans)
                if text and size >= threshold and len(text) < 120:
                    out.append({"page": pno, "size": round(size, 1), "text": text})
    return out[:max_items]


def inspect(pdf_path: Path):
    doc = fitz.open(pdf_path)
    pages = [page_text_profile(p) for p in doc]
    body_size, heading_sizes = collect_font_sizes(doc)

    table_count = 0
    tables_by_page = {}
    for pno, page in enumerate(doc, start=1):
        try:
            found = page.find_tables()
            n = len(found.tables)
        except Exception:
            n = 0
        if n:
            tables_by_page[pno] = n
            table_count += n

    report = {
        "file": str(pdf_path),
        "num_pages": doc.page_count,
        "has_outline_toc": bool(doc.get_toc()),
        "toc": doc.get_toc(),  # [level, title, page]
        "pages_without_text_layer": [
            i + 1 for i, p in enumerate(pages) if not p["has_text_layer"]
        ],
        "total_images": sum(p["num_images"] for p in pages),
        "images_by_page": {
            i + 1: p["num_images"] for i, p in enumerate(pages) if p["num_images"]
        },
        "body_font_size": body_size,
        "larger_font_sizes": heading_sizes,
        "table_count": table_count,
        "tables_by_page": tables_by_page,
        "heading_candidates": heading_candidates(doc, body_size),
    }
    return report


def main():
    if len(sys.argv) < 2:
        print("Usage: python m1_inspect.py <path-to-pdf>")
        sys.exit(1)
    pdf_path = Path(sys.argv[1])
    report = inspect(pdf_path)

    out_dir = OUTPUTS_DIR
    out_dir.mkdir(exist_ok=True)
    out_file = out_dir / f"{pdf_path.stem}_m1_inspect.json"
    out_file.write_text(json.dumps(report, indent=2, ensure_ascii=False))

    # Console summary
    print(f"\n=== {pdf_path.name} ===")
    print(f"Pages: {report['num_pages']}")
    print(f"Has embedded TOC/outline: {report['has_outline_toc']} "
          f"({len(report['toc'])} entries)")
    print(f"Pages WITHOUT a text layer (should be empty): "
          f"{report['pages_without_text_layer'] or 'none'}")
    print(f"Total embedded images/figures: {report['total_images']}")
    print(f"Detected tables: {report['table_count']}")
    print(f"Body font size: {report['body_font_size']} | "
          f"larger sizes (heading tiers): {report['larger_font_sizes'][:6]}")
    print(f"Heading candidates found: {len(report['heading_candidates'])}")
    print(f"\nFull report -> {out_file}")


if __name__ == "__main__":
    main()