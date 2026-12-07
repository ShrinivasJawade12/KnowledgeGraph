import pytest

from studygraph.pipeline import m3a_chunk, m5a_dedup


def test_pack_short_text_single_chunk():
    assert m3a_chunk.pack("short text") == ["short text"]


def test_pack_splits_long_text_with_no_tiny_tail():
    text = "\n\n".join(f"Paragraph {i}. " + "word " * 120 for i in range(12))
    chunks = m3a_chunk.pack(text)
    assert len(chunks) > 1
    assert all(len(c) > 200 for c in chunks)
    assert all(len(c) < m3a_chunk.TARGET_CHARS * 1.5 for c in chunks)


def test_split_helpers():
    assert m3a_chunk.split_paragraphs("a\n\nb\n  \nc") == ["a", "b", "c"]
    assert m3a_chunk.split_sentences("One. Two! Three?") == ["One.", "Two!", "Three?"]


def test_ancestry():
    idx = m3a_chunk.build_number_index([{"number": "1", "title": "Intro"},
                                        {"number": "1.2", "title": "Scope"}])
    assert m3a_chunk.ancestry("1.2.3", "Detail", idx) == ("1 Intro", "1.2 Scope", "1.2.3 Detail")
    assert m3a_chunk.ancestry(None, "x", idx) == (None, None, None)


def test_norm_and_slug_dedup():
    assert m5a_dedup.norm("  Hello,   World! ") == "hello world"
    used = set()
    assert m5a_dedup.slug("Data Mining", used) == "concept-data-mining"
    assert m5a_dedup.slug("Data Mining", used) == "concept-data-mining-2"


def test_m2_section_helpers():
    pytest.importorskip("fitz")
    from studygraph.pipeline import m2_build_model as m2
    assert m2.strip_number("14.1.2 Regression") == ("14.1.2", "Regression")
    assert m2.strip_number("Preface") == (None, "Preface")
    assert m2.parent_number("14.1.2") == "14.1" and m2.parent_number("14") is None
    assert m2.classify(None, "Solutions for Chapter 1", False) == "solution"
    assert m2.classify("1", "Practice Questions", False) == "practice"
    assert m2.classify("1", "Intro", False) == "content"
