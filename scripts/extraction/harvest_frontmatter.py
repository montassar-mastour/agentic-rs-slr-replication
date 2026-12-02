"""Harvest YAML frontmatter from the 94 extraction notes into one tidy table.

Stage 6a of the roadmap. Missing fields are written empty and counted; nothing
is inferred, completed or dropped silently. The coverage table printed at the
end is the point: every denominator used downstream should be traceable to it.

Also exposes `categories()` as the single authoritative note -> category map,
which `reconcile_taxonomy_categories.py` joins onto the taxonomy coding.

Output: Data/synthesis/landscape.csv
"""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
NOTES = ROOT / "obsidian/papers"
OUT = ROOT / "Data/synthesis/landscape.csv"

# Order matters: this is the column order of landscape.csv.
FIELDS = [
    "n", "title", "year", "venue", "type", "category", "quality_score",
    "methodology", "evidence_type", "uses_llm", "dataset", "affiliation",
    "doi", "code", "themes", "status", "extraction_depth",
    "concepts_raw", "scope_decision",
]
# `scope_decision` (stage 7, 22 Sep 2026) records a reviewer's scope ruling and
# its operative ground on the note itself, so a category change in this CSV is
# always traceable to the decision that caused it. Empty for most notes.

# Frontmatter aliases seen in the corpus. `llm_used` appears on 27 notes and
# `uses_llm` on 84; they carry the same meaning and are folded here rather than
# left as two half-populated columns.
ALIASES = {"llm_used": "uses_llm", "repo": "code", "arxiv": "doi"}

LIST_FIELDS = {"concepts", "themes"}


def read_frontmatter(path):
    """Return the frontmatter dict, or None if the note has no valid block."""
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\s*\n(.*?)\n---\s*(\n|$)", text, re.S)
    if not m:
        return None
    try:
        fm = yaml.safe_load(m.group(1))
    except yaml.YAMLError as e:
        print(f"  ! {path.name}: unparseable frontmatter ({e.__class__.__name__})",
              file=sys.stderr)
        return None
    return fm if isinstance(fm, dict) else None


def flatten(value, key):
    """Render a frontmatter value as a CSV cell without losing information."""
    if value is None:
        return ""
    if isinstance(value, list):
        parts = [str(v).strip().strip("[]") for v in value if str(v).strip()]
        return "; ".join(parts)
    if isinstance(value, bool):
        return "True" if value else "False"
    return str(value).strip()


def harvest():
    rows, no_fm = [], []
    for path in sorted(NOTES.glob("*.md")):
        m = re.match(r"(\d+)_", path.name)
        if not m:
            continue
        n = int(m.group(1))
        fm = read_frontmatter(path)
        if fm is None:
            no_fm.append(path.name)
            continue

        # fold aliases before reading fields out
        for src, dst in ALIASES.items():
            if src in fm and not fm.get(dst):
                fm[dst] = fm.pop(src)

        row = {"n": n}
        for f in FIELDS[1:]:
            key = "concepts" if f == "concepts_raw" else f
            row[f] = flatten(fm.get(key), key)
        rows.append(row)

    return rows, no_fm


def categories():
    """Authoritative note -> category map, keyed by note number."""
    out = {}
    for path in sorted(NOTES.glob("*.md")):
        m = re.match(r"(\d+)_", path.name)
        fm = read_frontmatter(path) if m else None
        if fm:
            out[int(m.group(1))] = str(fm.get("category", "")).strip()
    return out


def coverage(rows):
    print(f"\nCoverage over {len(rows)} notes")
    print(f"  {'field':18s} {'present':>7s}  {'missing':>7s}")
    for f in FIELDS:
        present = sum(1 for r in rows if str(r.get(f, "")).strip())
        missing = len(rows) - present
        flag = "  <-- partial" if missing else ""
        print(f"  {f:18s} {present:7d}  {missing:7d}{flag}")

    print("\ncategory")
    for v, c in Counter(r["category"] or "(empty)" for r in rows).most_common():
        print(f"  {v:14s} {c}")


def main():
    rows, no_fm = harvest()
    if no_fm:
        print(f"! {len(no_fm)} notes without usable frontmatter: {no_fm}",
              file=sys.stderr)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)

    print(f"wrote {OUT.relative_to(ROOT)}  ({len(rows)} rows)")
    coverage(rows)


if __name__ == "__main__":
    main()
