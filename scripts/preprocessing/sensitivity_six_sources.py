"""Supplementary reinforcement-learning search across all six sources.

Extends sensitivity_rl_search.py (OpenAlex, Semantic Scholar, arXiv via API) with
the manual exports from Scopus, Web of Science and IEEE Xplore, and applies the
same cleaning and keyword screen in the same order:

  per-source title dedup -> drop records without abstract -> DOI, then title,
  dedup across sources -> non-research document types -> 2021-2026 window ->
  remove records already in the screened pool of 1,271 -> four-axis keyword screen

Inputs (Data/sensitivity/):
  raw_openalex.csv, raw_semantic_scholar.csv, raw_arxiv.csv   cached API records
  scopus_rl.csv, wos_rl.xls / wos_rl.xlsx / wos_rl.txt, ieee_rl.csv   manual exports
  api_nov2026/new_candidates.csv, ta_screening_first_pass.csv   round-1 candidates (Nov 2026) and decisions

Outputs (Data/sensitivity/, the first-round files are left untouched):
  counts_6src.csv            PRISMA counts per step and per source
  new_records_6src.csv       cleaned records not in the screened pool
  new_candidates_6src.csv    candidates passing the keyword screen, with
                             `screened_round1` = 1 where already judged in round 1
"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sensitivity_rl_search import (AXES_RE, EXCLUDE_TYPES, OUT, POOL,  # noqa: E402
                                   norm_title, write)

csv.field_size_limit(10**9)
FIELDS = ["SOURCE_DB", "TI", "AB", "DI", "PY", "SO", "DT", "DE"]


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def first(row, *keys):
    for k in keys:
        v = row.get(k)
        if v not in (None, ""):
            return str(v).strip()
    return ""


def load_api(name, file):
    path = os.path.join(OUT, file)
    if not os.path.exists(path):
        return None
    return [{k: r.get(k, "") for k in FIELDS} | {"SOURCE_DB": name} for r in read_csv(path)]


def load_ieee():
    path = os.path.join(OUT, "ieee_rl.csv")
    if not os.path.exists(path):
        return None
    out = []
    for r in read_csv(path):
        out.append({"SOURCE_DB": "IEEE Xplore",
                    "TI": first(r, "Document Title"), "AB": first(r, "Abstract"),
                    "DI": first(r, "DOI"), "PY": first(r, "Publication Year"),
                    "SO": first(r, "Publication Title"),
                    "DT": first(r, "Document Identifier"),
                    "DE": ";".join(x for x in [first(r, "Author Keywords"),
                                               first(r, "IEEE Terms")] if x)})
    return out


def load_scopus():
    path = os.path.join(OUT, "scopus_rl.csv")
    if not os.path.exists(path):
        return None
    out = []
    for r in read_csv(path):
        out.append({"SOURCE_DB": "Scopus",
                    "TI": first(r, "Title"), "AB": first(r, "Abstract"),
                    "DI": first(r, "DOI"), "PY": first(r, "Year"),
                    "SO": first(r, "Source title", "Source Title"),
                    "DT": first(r, "Document Type"),
                    "DE": ";".join(x for x in [first(r, "Author Keywords"),
                                               first(r, "Index Keywords")] if x)})
    # Scopus marks missing abstracts with a placeholder
    for r in out:
        if r["AB"].startswith("[No abstract available]"):
            r["AB"] = ""
    return out


def load_wos():
    rows = None
    for ext in ("xlsx", "xls"):
        path = os.path.join(OUT, f"wos_rl.{ext}")
        if os.path.exists(path):
            import pandas as pd
            rows = pd.read_excel(path, dtype=str).fillna("").to_dict("records")
            break
    if rows is None:
        path = os.path.join(OUT, "wos_rl.txt")
        if os.path.exists(path):
            with open(path, encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f, delimiter="\t"))
            # tab-delimited export uses two-letter field tags
            rows = [{"Article Title": r.get("TI", ""), "Abstract": r.get("AB", ""),
                     "DOI": r.get("DI", ""), "Publication Year": r.get("PY", ""),
                     "Source Title": r.get("SO", ""), "Document Type": r.get("DT", ""),
                     "Author Keywords": r.get("DE", ""), "Keywords Plus": r.get("ID", "")}
                    for r in rows]
    if rows is None:
        return None
    return [{"SOURCE_DB": "Web of Science",
             "TI": first(r, "Article Title"), "AB": first(r, "Abstract"),
             "DI": first(r, "DOI"), "PY": first(r, "Publication Year"),
             "SO": first(r, "Source Title"), "DT": first(r, "Document Type"),
             "DE": ";".join(x for x in [first(r, "Author Keywords"),
                                        first(r, "Keywords Plus")] if x)}
            for r in rows]


def main():
    # manual sources first, as in the core R pipeline, then the API sources
    loaders = [("Scopus", load_scopus), ("Web of Science", load_wos),
               ("IEEE Xplore", load_ieee),
               ("arXiv", lambda: load_api("arXiv", "raw_arxiv.csv")),
               ("OpenAlex", lambda: load_api("OpenAlex", "raw_openalex.csv")),
               ("Semantic Scholar", lambda: load_api("Semantic Scholar", "raw_semantic_scholar.csv"))]
    counts, D, missing = [], [], []
    for name, fn in loaders:
        rows = fn()
        if rows is None:
            missing.append(name)
            continue
        # As in the core R pipeline, only the API sources are deduplicated by title
        # within the source (their sub-queries overlap); the manual exports enter as
        # exported, and duplicates are removed at the cross-source step.
        if name in ("arXiv", "OpenAlex", "Semantic Scholar"):
            seen, uniq = set(), []
            for r in rows:
                k = norm_title(r["TI"])
                if k and k not in seen:
                    seen.add(k)
                    uniq.append(r)
        else:
            uniq = rows
        counts.append((f"Records from {name}", len(uniq)))
        D += uniq
    if missing:
        print("Not yet available:", ", ".join(missing))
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

    pool = read_csv(POOL)
    pool_doi = {(p["doi"] or "").strip().lower() for p in pool if p["doi"]}
    pool_ti = {norm_title(p["title"]) for p in pool}
    is_old = [(r["DI"] and r["DI"] in pool_doi) or norm_title(r["TI"]) in pool_ti for r in D]
    new = [r for r, o in zip(D, is_old) if not o]
    counts.append(("Already in the screened pool of 1,271", sum(is_old)))
    counts.append(("New records not previously screened", len(new)))

    for r in new:
        text = " ".join([r["TI"] or "", r["AB"] or "", r["DE"] or ""]).lower()
        for a, rx in AXES_RE.items():
            r[a] = int(bool(rx.search(text)))
    cand = [r for r in new if r["rs_core"] and r["agentic"] and (r["technique"] or r["explainability"])]
    counts.append(("New records passing the automatic keyword screen", len(cand)))

    # candidates already judged in the first (three-source) round
    r1 = read_csv(os.path.join(OUT, "api_nov2026", "new_candidates.csv"))  # round 1, judged Nov 2026
    r1_doi = {(r["DI"] or "").strip().lower() for r in r1 if r["DI"]}
    r1_ti = {norm_title(r["TI"]) for r in r1}
    for r in cand:
        r["screened_round1"] = int(bool((r["DI"] and r["DI"] in r1_doi) or norm_title(r["TI"]) in r1_ti))
    n_new = sum(1 for r in cand if not r["screened_round1"])
    counts.append(("  of which already screened in round 1", len(cand) - n_new))
    counts.append(("  of which to screen now", n_new))

    fields = FIELDS + ["rs_core", "agentic", "technique", "explainability"]
    write(os.path.join(OUT, "new_records_6src.csv"), new, fields)
    write(os.path.join(OUT, "new_candidates_6src.csv"), cand,
          fields + ["screened_round1", "manual_decision", "exclusion_reason", "notes"])
    with open(os.path.join(OUT, "counts_6src.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Step", "Count"])
        w.writerows(counts)
    for s, c in counts:
        print(f"{s:55s} {c}")


if __name__ == "__main__":
    main()
