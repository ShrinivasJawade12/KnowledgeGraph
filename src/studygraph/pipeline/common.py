"""Helpers shared by the pipeline stages."""
import re


def norm(s):
    """Lowercase, strip punctuation and collapse whitespace (used for fuzzy concept matching)."""
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"\s+", " ", (s or "").lower())).strip()


def slug(s, used):
    """Unique `concept-<slug>` id; `used` (a set) is updated in place."""
    base = re.sub(r"[^a-z0-9]+", "-", (s or "concept").lower()).strip("-") or "concept"
    cid, n = f"concept-{base}", 1
    while cid in used:
        n += 1
        cid = f"concept-{base}-{n}"
    used.add(cid)
    return cid
