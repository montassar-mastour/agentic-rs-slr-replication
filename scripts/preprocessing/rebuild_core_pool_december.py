"""Core retrieval pool with Scopus, Web of Science and IEEE Xplore taken from their
December 2026 executions of the core query.

The pool is built with the cleaning steps and order of cleaning_paper1_agentic_rs.R:
missing abstracts removed -> deduplication by DOI, then normalised title (a record
without DOI is also dropped when its title matches a DOI record) -> non-research
document types -> 2021-2026 window. Sources are merged in the script's order
(IEEE Xplore, Scopus, Web of Science, arXiv, OpenAlex, Semantic Scholar), so the
first occurrence of a duplicate is the one kept.

Inputs
  Data/update_dec2026/{ieee_core.csv, scopus_core.csv, wos_core.txt}
      December exports of the core query (loaders of core_rerun_three_sources.py)
  Data/prisma/paper1_cleaned_pool.csv
      the API records (OpenAlex, Semantic Scholar, arXiv) of the main retrieval,
      after cleaning; the raw API responses were not stored, so the API share of
      each removal step is taken from the main retrieval's log (see API_REMOVED)

Validation (--validate): the same function applied to the earlier database exports
and the same API records reproduces the 1,271-record pool exactly, record for
record and source for source.

Outputs (Data/prisma/)
  core_pool_december.csv        the cleaned pool, with the four keyword axes
  core_pool_december_counts.csv identification and removal counts

Run:  python3 -I scripts/preprocessing/rebuild_core_pool_december.py [--validate]
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import core_rerun_three_sources as cr  # noqa: E402
from sensitivity_rl_search import AXES_RE, EXCLUDE_TYPES, norm_title  # noqa: E402

csv.field_size_limit(10**9)
ROOT = os.path.dirname(os.path.dirname(HERE))
POOL_1271 = os.path.join(ROOT, "Data", "prisma", "paper1_cleaned_pool.csv")
OUT = os.path.join(ROOT, "Data", "prisma")
API = ("arXiv", "OpenAlex", "Semantic Scholar")
API_RAW = {"OpenAlex": 152, "Semantic Scholar": 476, "arXiv": 70}
# API records removed in the main retrieval, by step: the log reports each step over
# all six sources; the database share is recomputed from the exports (it is 3 / 213 / 2 / 0
# for missing abstract / duplicates / document type / window), the API share is the rest.
MAIN_LOG = {"no_abstract": 108, "duplicates": 365, "types": 2, "window": 50}
JULY = os.path.expanduser("~/PhD/Literate_Review/data/rs/")


def read(path):
    with open(path, encoding="utf-8-sig", errors="ignore", newline="") as f:
        return list(csv.DictReader(f))


def api_records():
    rows = [r for r in read(POOL_1271) if r["SOURCE_DB"] in API]
    for r in rows:
        for k in ("DI", "DE", "DT", "SO", "AB"):
            if (r.get(k) or "").strip().upper() == "NA":     # R writes missing values as "NA"
                r[k] = ""
    rows.sort(key=lambda r: API.index(r["SOURCE_DB"]))
    return rows


def clean(D):
    steps = {"identified": len(D)}
    D = [r for r in D if (r["AB"] or "").strip()]
    steps["no_abstract"] = steps["identified"] - len(D)
    for r in D:
        r["DI"] = (r["DI"] or "").strip().lower()
    with_doi, without, seen = [], [], set()
    for r in D:
        if r["DI"]:
            if r["DI"] not in seen:
                seen.add(r["DI"])
                with_doi.append(r)
        else:
            without.append(r)
    doi_titles = {norm_title(r["TI"]) for r in with_doi}
    seen_t, kept = set(), []
    for r in without:
        k = norm_title(r["TI"])
        if k not in seen_t and k not in doi_titles:
            seen_t.add(k)
            kept.append(r)
    n0 = len(D)
    D = with_doi + kept
    steps["duplicates"] = n0 - len(D)
    n0 = len(D)
    D = [r for r in D if (r["DT"] or "").strip().upper() not in EXCLUDE_TYPES]
    steps["types"] = n0 - len(D)
    n0 = len(D)

    def in_window(r):
        y = str(r["PY"]).strip()[:4]
        return y.isdigit() and 2021 <= int(y) <= 2026
    D = [r for r in D if in_window(r)]
    steps["window"] = n0 - len(D)
    return D, steps


def tag(r):
    text = " ".join([r["TI"] or "", r["AB"] or "", r["DE"] or ""]).lower()
    for a, rx in AXES_RE.items():
        r[a] = int(bool(rx.search(text)))
    return r["rs_core"] and r["agentic"] and (r["technique"] or r["explainability"])


def july_db():
    f = cr.first
    sc = [{"SOURCE_DB": "Scopus", "TI": f(r, "Title"),
           "AB": "" if f(r, "Abstract").startswith("[No abstract") else f(r, "Abstract"),
           "DI": f(r, "DOI"), "PY": f(r, "Year"), "SO": f(r, "Source title"), "DT": f(r, "Document Type"),
           "DE": ";".join(x for x in [f(r, "Author Keywords"), f(r, "Index Keywords")] if x)}
          for r in read(JULY + "scopus_paper1.csv")]
    wo = [{"SOURCE_DB": "Web of Science", "TI": f(r, "Article Title"), "AB": f(r, "Abstract"),
           "DI": f(r, "DOI"), "PY": f(r, "Publication Year"), "SO": f(r, "Source Title"),
           "DT": f(r, "Document Type"),
           "DE": ";".join(x for x in [f(r, "Author Keywords"), f(r, "Keywords Plus")] if x)}
          for r in read(JULY + "wos_paper1.csv")]
    ie = [{"SOURCE_DB": "IEEE Xplore", "TI": f(r, "Document Title"), "AB": f(r, "Abstract"),
           "DI": f(r, "DOI"), "PY": f(r, "Publication Year"), "SO": f(r, "Publication Title"),
           "DT": f(r, "Document Identifier"),
           "DE": ";".join(x for x in [f(r, "Author Keywords"), f(r, "IEEE Terms")] if x)}
          for r in read(JULY + "ieee_paper1.csv")]
    return ie + sc + wo


def main():
    validate = "--validate" in sys.argv
    db = july_db() if validate else cr.load_ieee() + cr.load_scopus() + cr.load_wos()
    db_raw = {s: sum(r["SOURCE_DB"] == s for r in db) for s in ("Scopus", "Web of Science", "IEEE Xplore")}
    _, db_steps = clean([dict(r) for r in db])                  # database share of each removal
    pool, steps = clean([dict(r) for r in db] + api_records())
    by_src = {s: sum(r["SOURCE_DB"] == s for r in pool) for s in ("IEEE Xplore", "Scopus", "Web of Science") + API}
    if validate:
        ref = read(POOL_1271)
        ok = len(pool) == len(ref) and all(
            by_src[s] == sum(r["SOURCE_DB"] == s for r in ref) for s in by_src)
        print("validation:", "reproduces the 1,271 pool" if ok else "MISMATCH", len(pool), by_src)
        return

    # API share of each removal step in the main retrieval (raw API records not stored)
    _, july_db_steps = clean([dict(r) for r in july_db()])
    api_rm = {k: MAIN_LOG[k] - july_db_steps[k] for k in MAIN_LOG}
    # API records removed in the main retrieval stay removed: their duplicates are in
    # this pool too, and the window and type filters do not depend on the other sources.
    removed = {"no_abstract": db_steps["no_abstract"] + api_rm["no_abstract"],
               "types": steps["types"] + api_rm["types"],
               "window": steps["window"] + api_rm["window"]}
    identified = sum(db_raw.values()) + sum(API_RAW.values())
    removed["duplicates"] = identified - sum(removed.values()) - len(pool)

    cand = [r for r in pool if tag(r)]
    fields = ["SOURCE_DB", "TI", "AB", "DI", "PY", "SO", "DT", "DE",
              "rs_core", "agentic", "technique", "explainability"]
    with open(os.path.join(OUT, "core_pool_december.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(pool)
    counts = [(f"Records from {s}", n) for s, n in {**db_raw, **API_RAW}.items()]
    counts += [("Total records identified", identified),
               ("Removed: no abstract", removed["no_abstract"]),
               ("Removed: duplicates", removed["duplicates"]),
               ("Removed: non-research document types", removed["types"]),
               ("Removed: outside window", removed["window"]),
               ("Records screened", len(pool)),
               ("Candidates after automatic keyword screen", len(cand))]
    counts += [(f"  pool records credited to {s}", n) for s, n in by_src.items()]
    with open(os.path.join(OUT, "core_pool_december_counts.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Step", "Count"])
        w.writerows(counts)
    for s, c in counts:
        print(f"{s:48s} {c}")


if __name__ == "__main__":
    main()
