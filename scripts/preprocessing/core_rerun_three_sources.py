"""Core query re-executed on Scopus, Web of Science and IEEE Xplore (December 2026).

The manual exports of the core query (RS AND AG) are cleaned with the steps and
order of cleaning_paper1_agentic_rs.R and sensitivity_six_sources.py:

  drop records without abstract -> DOI, then title, dedup across the three
  sources -> non-research document types -> 2021-2026 window -> remove every
  record already screened (core pool of 1,271, supplementary search, API update
  search) -> four-axis keyword screen

Inputs (Data/update_dec2026/):
  scopus_core.csv, wos_core.txt (plain-text tagged export), ieee_core.csv
Outputs (Data/update_dec2026/):
  core3_counts.csv        counts per step, and records per source
  core3_new_records.csv   cleaned records not previously screened
  core3_candidates.csv    new records passing the keyword screen, for title/abstract assessment

Run:  python3 -I scripts/preprocessing/core_rerun_three_sources.py
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sensitivity_rl_search import AXES_RE, EXCLUDE_TYPES, norm_title, write  # noqa: E402

csv.field_size_limit(10**9)
ROOT = os.path.dirname(os.path.dirname(HERE))
UPD = os.path.join(ROOT, "Data", "update_dec2026")
PREVIOUS = [  # (path, DOI column, title column)
    (os.path.join(ROOT, "replication_package", "data", "1_screened_pool_1271.csv"), "doi", "title"),
    (os.path.join(ROOT, "Data", "sensitivity", "new_records_6src.csv"), "DI", "TI"),
    (os.path.join(UPD, "new_records.csv"), "DI", "TI"),
]


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def first(row, *keys):
    for k in keys:
        v = row.get(k)
        if v not in (None, ""):
            return str(v).strip()
    return ""


def load_scopus():
    out = []
    for r in read_csv(os.path.join(UPD, "scopus_core.csv")):
        ab = first(r, "Abstract")
        out.append({"SOURCE_DB": "Scopus", "TI": first(r, "Title"),
                    "AB": "" if ab.startswith("[No abstract available]") else ab,
                    "DI": first(r, "DOI"), "PY": first(r, "Year"),
                    "SO": first(r, "Source title"), "DT": first(r, "Document Type"),
                    "DE": ";".join(x for x in [first(r, "Author Keywords"),
                                               first(r, "Index Keywords")] if x)})
    return out


def load_wos():
    """Plain-text tagged export: two-letter tags, continuation lines indented."""
    recs, cur, key = [], {}, None
    with open(os.path.join(UPD, "wos_core.txt"), encoding="utf-8-sig") as f:
        for line in f:
            line = line.rstrip("\n")
            if line.startswith("ER"):
                recs.append(cur)
                cur, key = {}, None
            elif len(line) > 2 and line[:2].strip() and line[2] == " ":
                key = line[:2]
                cur[key] = (cur[key] + "; " if key in cur else "") + line[3:].strip()
            elif line.startswith("   ") and key:
                sep = "; " if key in ("AU", "AF", "DE", "ID", "C1") else " "
                cur[key] += sep + line.strip()
    return [{"SOURCE_DB": "Web of Science", "TI": r.get("TI", ""), "AB": r.get("AB", ""),
             "DI": r.get("DI", ""), "PY": r.get("PY", ""), "SO": r.get("SO", ""),
             "DT": r.get("DT", ""),
             "DE": ";".join(x for x in [r.get("DE", ""), r.get("ID", "")] if x)}
            for r in recs]


def load_ieee():
    return [{"SOURCE_DB": "IEEE Xplore", "TI": first(r, "Document Title"),
             "AB": first(r, "Abstract"), "DI": first(r, "DOI"),
             "PY": first(r, "Publication Year"), "SO": first(r, "Publication Title"),
             "DT": first(r, "Document Identifier"),
             "DE": ";".join(x for x in [first(r, "Author Keywords"), first(r, "IEEE Terms")] if x)}
            for r in read_csv(os.path.join(UPD, "ieee_core.csv"))]


def main():
    counts, D = [], []
    for name, fn in (("Scopus", load_scopus), ("Web of Science", load_wos), ("IEEE Xplore", load_ieee)):
        rows = fn()
        counts.append((f"Records from {name}", len(rows)))
        D += rows
    counts.append(("Total records identified", len(D)))

    D = [r for r in D if (r["AB"] or "").strip()]
    counts.append(("After removing records without abstract", len(D)))

    for r in D:
        r["DI"] = (r["DI"] or "").strip().lower()
    with_doi, without, seen_doi = [], [], set()
    for r in D:
        if r["DI"]:
            if r["DI"] not in seen_doi:
                seen_doi.add(r["DI"])
                with_doi.append(r)
        else:
            without.append(r)
    doi_titles = {norm_title(r["TI"]) for r in with_doi}
    seen_t, wo = set(), []
    for r in without:
        k = norm_title(r["TI"])
        if k not in seen_t and k not in doi_titles:
            seen_t.add(k)
            wo.append(r)
    D = with_doi + wo
    counts.append(("After deduplication (DOI, then title)", len(D)))

    D = [r for r in D if (r["DT"] or "").strip().upper() not in EXCLUDE_TYPES]
    counts.append(("After removing non-research document types", len(D)))

    D = [r for r in D if str(r["PY"]).strip()[:4].isdigit() and 2021 <= int(str(r["PY"]).strip()[:4]) <= 2026]
    counts.append(("After year filter (2021-2026)", len(D)))

    prev_doi, prev_ti = set(), set()
    for path, dcol, tcol in PREVIOUS:
        for p in read_csv(path):
            if (p.get(dcol) or "").strip():
                prev_doi.add(p[dcol].strip().lower())
            prev_ti.add(norm_title(p.get(tcol)))
    new = [r for r in D if not ((r["DI"] and r["DI"] in prev_doi) or norm_title(r["TI"]) in prev_ti)]
    counts.append(("Already screened (core, supplementary or update search)", len(D) - len(new)))
    counts.append(("New records not previously screened", len(new)))

    for r in new:
        text = " ".join([r["TI"] or "", r["AB"] or "", r["DE"] or ""]).lower()
        for a, rx in AXES_RE.items():
            r[a] = int(bool(rx.search(text)))
    cand = [r for r in new if r["rs_core"] and r["agentic"] and (r["technique"] or r["explainability"])]
    counts.append(("New records passing the automatic keyword screen", len(cand)))
    for src in ("Scopus", "Web of Science", "IEEE Xplore"):
        counts.append((f"  candidates from {src}", sum(r["SOURCE_DB"] == src for r in cand)))

    fields = ["SOURCE_DB", "TI", "AB", "DI", "PY", "SO", "DT", "DE",
              "rs_core", "agentic", "technique", "explainability"]
    write(os.path.join(UPD, "core3_new_records.csv"), new, fields)
    write(os.path.join(UPD, "core3_candidates.csv"), cand,
          fields + ["manual_decision", "exclusion_reason", "notes"])
    with open(os.path.join(UPD, "core3_counts.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Step", "Count"])
        w.writerows(counts)
    for s, c in counts:
        print(f"{s:58s} {c}")


if __name__ == "__main__":
    main()
