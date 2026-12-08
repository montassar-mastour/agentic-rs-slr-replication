"""Update search: the core query re-executed on the API sources (December 2026).

Re-runs the core sub-queries of cleaning_paper1_agentic_rs.R, unchanged, on
OpenAlex, Semantic Scholar and arXiv for the period after the original
retrieval window (2026-07-02 to the date of execution), applies the same
cleaning steps, removes every record already screened (the core pool of 1,271
records and the records of the supplementary search) and applies the same
four-axis keyword screen.

Outputs (Data/update_dec2026/):
  raw_<source>.csv     records as returned, per sub-query
  new_records.csv      cleaned records not previously screened
  new_candidates.csv   new records passing the automatic keyword screen
  counts.csv           PRISMA-style counts for the update search

Run:  python3 -I scripts/preprocessing/update_core_search.py
"""

import csv
import json
import os
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sensitivity_rl_search import (AXES_RE, EXCLUDE_TYPES, UA, get,  # noqa: E402
                                   norm_title, openalex_abstract, write)

ROOT = os.path.dirname(os.path.dirname(HERE))
POOL = os.path.join(ROOT, "replication_package", "data", "1_screened_pool_1271.csv")
SUPP = os.path.join(ROOT, "Data", "sensitivity", "new_records_6src.csv")
OUT = os.path.join(ROOT, "Data", "update_dec2026")
os.makedirs(OUT, exist_ok=True)

DATE_FROM, DATE_TO = "2026-07-02", "2026-12-05"

# Core sub-queries, verbatim from cleaning_paper1_agentic_rs.R
OA_Q = ["agentic recommender system", "agentic recommendation", "LLM recommender system",
        "large language model recommender system", "multi-agent recommender system",
        "multi-agent recommendation", "RAG recommender system",
        "retrieval augmented generation recommender system"]
S2_Q = ["agentic recommender system", "autonomous agent recommendation LLM",
        "large language model recommender system", "multi-agent recommendation",
        "RAG recommender system"]
AX_Q = ["agentic recommender system", "agentic recommendation", "autonomous agent recommendation",
        "LLM recommender system", "large language model recommendation",
        "multi-agent recommender system", "multi-agent recommendation", "RAG recommender system",
        "conversational recommender agent", "reasoning agent recommendation"]


def fetch_openalex():
    rows, done = cached("openalex")
    for q in OA_Q:
        if q in done:
            continue
        n, page, total = 0, 1, None
        while n < 1000 and (total is None or n < total):
            params = {"filter": f'title_and_abstract.search:"{q}",'
                                f"from_publication_date:{DATE_FROM},to_publication_date:{DATE_TO}",
                      "per-page": "200", "page": str(page)}
            txt = get("https://api.openalex.org/works?" + urllib.parse.urlencode(params))
            if not txt:
                break
            d = json.loads(txt)
            total = d.get("meta", {}).get("count", 0)
            if not d.get("results"):
                break
            for w in d["results"]:
                src = ((w.get("primary_location") or {}).get("source") or {})
                rows.append({"query": q, "TI": w.get("display_name") or "",
                             "AB": openalex_abstract(w.get("abstract_inverted_index")),
                             "DI": (w.get("doi") or "").replace("https://doi.org/", ""),
                             "PY": w.get("publication_year") or "",
                             "SO": src.get("display_name") or "", "DT": w.get("type") or "",
                             "DE": ";".join(k.get("display_name", "") for k in w.get("keywords") or []),
                             "published": w.get("publication_date") or ""})
                n += 1
            page += 1
            time.sleep(1)
        print(f"  OpenAlex {q}: {n} of {total}")
    return rows


def cached(name):
    """Rows of sub-queries that returned records in a previous run, and those sub-queries."""
    path = os.path.join(OUT, f"raw_{name}.csv")
    if not os.path.exists(path):
        return [], set()
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    return rows, {r["query"] for r in rows}


def fetch_s2():
    rows, done = cached("semantic_scholar")
    key = os.environ.get("SS_API_KEY", "")
    hdr = dict(UA, **({"x-api-key": key} if key else {}))
    for q in S2_Q:
        if q in done:
            continue
        params = {"query": q, "limit": "100", "publicationDateOrYear": f"{DATE_FROM}:{DATE_TO}",
                  "fields": "title,abstract,year,externalIds,venue,publicationTypes,publicationDate"}
        url = "https://api.semanticscholar.org/graph/v1/paper/search?" + urllib.parse.urlencode(params)
        txt = None
        for i in range(8):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=90) as r:
                    txt = r.read().decode("utf-8")
                break
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    time.sleep(30 * (i + 1))
                    continue
                break
            except Exception:
                time.sleep(10)
        n = 0
        if txt:
            for p in json.loads(txt).get("data", []):
                pt = p.get("publicationTypes") or []
                dt = ("ARTICLE" if "JournalArticle" in pt else "CONFERENCE PAPER" if "Conference" in pt
                      else "REVIEW" if "Review" in pt else (pt[0].upper() if pt else ""))
                rows.append({"query": q, "TI": p.get("title") or "", "AB": p.get("abstract") or "",
                             "DI": (p.get("externalIds") or {}).get("DOI") or "",
                             "PY": p.get("year") or "", "SO": p.get("venue") or "", "DT": dt,
                             "DE": "", "published": p.get("publicationDate") or ""})
                n += 1
        else:
            print(f"  Semantic Scholar FAILED for: {q}", file=sys.stderr)
        print(f"  Semantic Scholar {q}: {n}")
        time.sleep(1.5 if key else 5)
    return rows


def fetch_arxiv():
    rows, done = cached("arxiv")
    ns = {"a": "http://www.w3.org/2005/Atom", "x": "http://arxiv.org/schemas/atom"}
    for q in AX_Q:
        if q in done:
            continue
        sq = f'(ti:"{q}" OR abs:"{q}")'
        n, start = 0, 0
        while start < 2000:
            url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(
                {"search_query": sq, "start": start, "max_results": 200,
                 "sortBy": "submittedDate", "sortOrder": "descending"})
            txt = get(url)
            if not txt:
                break
            entries = ET.fromstring(txt).findall("a:entry", ns)
            if not entries:
                break
            for e in entries:
                doi = e.find("x:doi", ns)
                rows.append({"query": q, "TI": " ".join(e.findtext("a:title", "", ns).split()),
                             "AB": " ".join(e.findtext("a:summary", "", ns).split()),
                             "DI": doi.text if doi is not None else "",
                             "PY": e.findtext("a:published", "", ns)[:4], "SO": "arXiv",
                             "DT": "Preprint", "DE": "",
                             "published": e.findtext("a:published", "", ns)[:10]})
                n += 1
            if entries[-1].findtext("a:published", "", ns)[:10] < DATE_FROM or len(entries) < 200:
                break
            start += 200
            time.sleep(5)
        print(f"  arXiv {q}: {n}")
        time.sleep(5)
    return rows


def main():
    counts, raw = [], {}
    for name, fn in [("OpenAlex", fetch_openalex), ("Semantic Scholar", fetch_s2), ("arXiv", fetch_arxiv)]:
        print(f"Fetching {name} ...")
        rows = fn()
        for r in rows:
            r["SOURCE_DB"] = name
        write(os.path.join(OUT, f"raw_{name.replace(' ', '_').lower()}.csv"), rows,
              ["SOURCE_DB", "query", "TI", "AB", "DI", "PY", "SO", "DT", "DE", "published"])
        # update window, enforced on the publication date for every source
        rows = [r for r in rows if r["published"] and DATE_FROM <= r["published"][:10] <= DATE_TO]
        seen, uniq = set(), []
        for r in rows:
            k = norm_title(r["TI"])
            if k and k not in seen:
                seen.add(k)
                uniq.append(r)
        raw[name] = uniq
        counts.append((f"Records from {name}", len(uniq)))

    D = raw["arXiv"] + raw["OpenAlex"] + raw["Semantic Scholar"]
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
    # title dedup across DOI records too (preprint and published version)
    D, seen_all = [], set()
    for r in with_doi + wo:
        k = norm_title(r["TI"])
        if k not in seen_all:
            seen_all.add(k)
            D.append(r)
    counts.append(("After deduplication (DOI, then title)", len(D)))

    D = [r for r in D if (r["DT"] or "").strip().upper() not in EXCLUDE_TYPES]
    counts.append(("After removing non-research document types", len(D)))

    prev_doi, prev_ti = set(), set()
    for path, dcol, tcol in ((POOL, "doi", "title"), (SUPP, "DI", "TI")):
        for p in csv.DictReader(open(path, encoding="utf-8")):
            if (p.get(dcol) or "").strip():
                prev_doi.add(p[dcol].strip().lower())
            prev_ti.add(norm_title(p.get(tcol)))
    new = [r for r in D if not ((r["DI"] and r["DI"] in prev_doi) or norm_title(r["TI"]) in prev_ti)]
    counts.append(("Already screened (core or supplementary search)", len(D) - len(new)))
    counts.append(("New records not previously screened", len(new)))

    for r in new:
        text = " ".join([r["TI"] or "", r["AB"] or "", r["DE"] or ""]).lower()
        for a, rx in AXES_RE.items():
            r[a] = int(bool(rx.search(text)))
    cand = [r for r in new if r["rs_core"] and r["agentic"] and (r["technique"] or r["explainability"])]
    counts.append(("New records passing the automatic keyword screen", len(cand)))

    fields = ["SOURCE_DB", "TI", "AB", "DI", "PY", "published", "SO", "DT", "DE",
              "rs_core", "agentic", "technique", "explainability"]
    write(os.path.join(OUT, "new_records.csv"), new, fields)
    write(os.path.join(OUT, "new_candidates.csv"), cand,
          fields + ["manual_decision", "exclusion_reason", "notes"])
    with open(os.path.join(OUT, "counts.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Step", "Count"])
        w.writerows(counts)
    for s, c in counts:
        print(f"{s:55s} {c}")


if __name__ == "__main__":
    main()
