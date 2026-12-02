"""Join the note category onto the taxonomy coding, and re-verify Table 2.

Why this exists: `_taxonomy_coded.csv` holds more rows than the framework
characterises. The extra rows are records that left the corpus at full-text
assessment, secondary studies, and reports never retrieved. The file used to
carry no column recording that, so the filter producing the published count
lived nowhere in the artefact and any recomputation straight from the file
silently used the wrong denominator.

This sets `category` (from each note's frontmatter, the authoritative source,
where scope decisions are recorded as `scope_decision`) and `classified`, then
checks Table 2 of sections/4_taxonomy.tex against the classified rows.

Revised stage 7 (23 Sep 2026). Two changes from the earlier version:
  * Table 2 is now the five-dimension framework (role, coordination, memory,
    optimisation, span), read from the framework columns that
    code_framework_v2.py --write adds.
  * The published counts are PARSED FROM THE .tex rather than transcribed into
    this file. A transcribed copy can drift from the manuscript without anyone
    noticing; a parsed one cannot. Percentages are checked too.

Run after any edit to the coding, to a note's category, or to Table 2.
In place: Data/synthesis/_taxonomy_coded.csv
"""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harvest_frontmatter import categories  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
CODED = ROOT / "Data/synthesis/_taxonomy_coded.csv"
TEX = ROOT / "sections/4_taxonomy.tex"

# Manuscript label -> (dimension, coded value). Labels are matched after
# stripping; a Table 2 row whose label is not listed here is itself a failure.
LABELS = {
    "Agentic role": ("agent_role", {
        "In-loop recommender": "agent-as-recommender",
        "Agent as user simulator": "agent-as-simulator",
        "Agent as benchmark or environment": "agent-as-benchmark",
        "Agent-assisted (agents augment a recommender)": "agent-assisted",
        "Agent as adversary": "agent-as-adversary",
        "Agent as optimiser of the recommender": "agent-as-optimiser"}),
    "Coordination": ("coord", {
        "Role pipeline (fixed sequence of specialists)": "Role pipeline",
        "Single agent (with or without tools)": "Single agent",
        "Orchestrated roles (a coordinator dispatches)": "Orchestrated roles",
        "Composite or other (residual)": "Composite / other",
        "User and item agents": "User/item agents",
        "Entity or population agents": "Entity/population agents",
        "Peer or adversarial (debate, critique, bidding)": "Peer / adversarial"}),
    "Memory": ("memory_g", {
        "Flat profile (residual)": "Flat profile",
        "None": "None",
        "Tiered (short/long term, or event/preference/profile)": "Tiered",
        "External store (retrieval corpus, buffer, knowledge base)": "External store",
        "Graph or collaborative": "Graph / collaborative"}),
    "Optimisation": ("optimisation", {
        "Not optimised": "none",
        "Against the recommendation objective": "rec",
        "Against a proxy objective": "proxy"}),
    "Agentic span": ("span_n", {
        "One pipeline stage": "1", "Two stages": "2", "Three stages": "3",
        "Four stages": "4", "Not applicable": "n/a"}),
}


def parse_table2():
    """Return {dimension: {coded value: (n, pct)}} parsed from Table 2."""
    tex = TEX.read_text(encoding="utf-8")
    m = re.search(r"\\label\{tab:taxonomy\}(.*?)\\end\{tabular\}", tex, re.S)
    if not m:
        sys.exit("! Table 2 (\\label{tab:taxonomy}) not found in sections/4_taxonomy.tex")
    out, current, unknown = {}, None, []
    for line in m.group(1).splitlines():
        cells = [c.strip() for c in line.split("&")]
        if len(cells) != 4 or not re.match(r"^\d+$", cells[2]):
            continue
        if cells[0]:
            current = cells[0]
        dim, labels = LABELS[current]
        pct = float(re.sub(r"[^\d.]", "", cells[3]))
        if cells[1] not in labels:
            unknown.append((current, cells[1]))
            continue
        out.setdefault(dim, {})[labels[cells[1]]] = (int(cells[2]), pct)
    if unknown:
        sys.exit(f"! Table 2 rows with no label mapping: {unknown}")
    return out


def main():
    cat = categories()
    rows = list(csv.DictReader(CODED.open(encoding="utf-8")))

    for r in rows:
        c = cat.get(int(r["n"]), "")
        r["category"] = c
        # The classified set is exactly the coded rows in the primary stratum;
        # the one primary study set aside on reading (paper 7, a framework
        # paper) was never coded, so no further exclusion is needed here.
        r["classified"] = "True" if c == "P" else "False"

    fields = [f for f in rows[0] if f not in ("category", "classified")]
    fields = fields[:1] + ["category", "classified"] + fields[1:]
    with CODED.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    print(f"wrote {CODED.relative_to(ROOT)}  ({len(rows)} rows, +category +classified)\n")
    print("coded rows by category")
    for v, c in Counter(r["category"] or "(unknown)" for r in rows).most_common():
        mark = "   <-- the classified set" if v == "P" else ""
        print(f"  {v:14s} {c}{mark}")

    kept = [r for r in rows if r["classified"] == "True"]
    n = len(kept)
    print(f"\nclassified: {n}   out of corpus, carried in file: {len(rows) - n}")
    if any(not r.get("optimisation") for r in kept):
        sys.exit("! framework columns missing -- run code_framework_v2.py --write first")

    print("\nregression check: Table 2 as printed in sections/4_taxonomy.tex")
    published = parse_table2()
    bad = 0
    for dim, pub in published.items():
        got = Counter(r[dim] for r in kept)
        problems = []
        for k in sorted(set(pub) | set(got)):
            p_n, p_pct = pub.get(k, (0, 0.0))
            g_n = got.get(k, 0)
            if p_n != g_n:
                problems.append(f"{k:28s} printed n={p_n}, coded {g_n}")
            elif round(100 * g_n / n, 1) != p_pct:
                problems.append(f"{k:28s} printed {p_pct}%, correct {100 * g_n / n:.1f}%")
        if problems:
            bad += 1
            print(f"  {dim:13s} MISMATCH")
            for p in problems:
                print(f"      {p}")
        else:
            print(f"  {dim:13s} ok  ({sum(got.values())} rows, {len(got)} characteristics)")

    if bad:
        print(f"\n{bad} dimension(s) do not reproduce.")
        return 1
    print("\nTable 2 reproduces from the classified rows.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
