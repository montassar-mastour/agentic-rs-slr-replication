"""Sensitivity analysis: supplementary reinforcement-learning search.

Runs the recommender-system block combined with supplementary RL terms on the
three API sources (OpenAlex, Semantic Scholar, arXiv), using the same field
restrictions, publication window and cleaning steps as
cleaning_paper1_agentic_rs.R, then removes every record already present in the
screened pool (1,271 records) and applies the same four-axis keyword screen.

Outputs (Data/sensitivity/):
  raw_<source>.csv          records as returned, per query
  new_records.csv           cleaned records not in the screened pool
  new_candidates.csv        new records passing the automatic keyword screen
  counts.csv                PRISMA-style counts for the supplementary search

Run:  python3 -I scripts/preprocessing/sensitivity_rl_search.py
"""

import csv
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
POOL = os.path.join(ROOT, "replication_package", "data", "1_screened_pool_1271.csv")
OUT = os.path.join(ROOT, "Data", "sensitivity")
os.makedirs(OUT, exist_ok=True)

DATE_FROM, DATE_TO = "2021-01-01", "2026-07-01"
UA = {"User-Agent": "slr-sensitivity-search/1.0"}

# Supplementary terms requested by the supervisor.
RL_TERMS = [
    "reinforcement learning",
    "policy learning",
    "sequential decision-making",
    "multi-agent reinforcement learning",
    "MARL",
    "Q-learning",
    "actor-critic",
]
RS_TERMS = ["recommender system", "recommendation system"]

# Sub-queries, mirroring the decomposition used for the API sources in the
# main search (one focused phrase pair per query).
PAIRS = [(rs, rl) for rl in RL_TERMS for rs in RS_TERMS]


def load_cache(name):
    """Rows from completed queries of a previous run, and the set of those queries."""
    path = os.path.join(OUT, f"raw_{name}.csv")
    if not os.path.exists(path):
        return [], set()
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    done = {r["query"] for r in rows}
    print(f"  reusing {len(rows)} cached records from {len(done)} completed queries")
    return rows, done


def get(url, tries=6, wait=5):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and i < tries - 1:
                time.sleep(wait * (2 ** i))
                continue
            print(f"   HTTP {e.code} for {url[:120]}", file=sys.stderr)
            return None
        except Exception as e:  # network hiccup
            if i < tries - 1:
                time.sleep(wait * (2 ** i))
                continue
            print(f"   error {e} for {url[:120]}", file=sys.stderr)
            return None


# ---------------------------------------------------------------- OpenAlex
def openalex_abstract(inv):
    if not inv:
        return ""
    pos = {}
    for w, idx in inv.items():
        for p in idx:
            pos[p] = w
    return " ".join(pos[k] for k in sorted(pos))


def fetch_openalex():
    rows, done = load_cache("openalex")
    key = os.environ.get("OPENALEX_API_KEY", "")
    for rs, rl in PAIRS:
        q = f'"{rs}" AND "{rl}"'
        if q in done:
            continue
        n, page, total = 0, 1, None
        while n < 1000 and (total is None or n < total):
            params = {
                "filter": f"title_and_abstract.search:{q},"
                          f"from_publication_date:{DATE_FROM},to_publication_date:{DATE_TO}",
                "per-page": "200", "page": str(page),
            }
            if key:
                params["api_key"] = key
            txt = get("https://api.openalex.org/works?" + urllib.parse.urlencode(params))
            if not txt:
                break
            d = json.loads(txt)
            total = d.get("meta", {}).get("count", 0)
            if not d.get("results"):
                break
            for w in d.get("results", []):
                src = ((w.get("primary_location") or {}).get("source") or {})
                rows.append({
                    "query": q, "TI": w.get("display_name") or "",
                    "AB": openalex_abstract(w.get("abstract_inverted_index")),
                    "DI": (w.get("doi") or "").replace("https://doi.org/", ""),
                    "PY": w.get("publication_year") or "",
                    "SO": src.get("display_name") or "", "DT": w.get("type") or "",
                    "DE": ";".join(k.get("display_name", "") for k in w.get("keywords") or []),
                })
                n += 1
            page += 1
            time.sleep(1)
        print(f"  OpenAlex {q}: {n} of {total}")
    return rows


# -------------------------------------------------------- Semantic Scholar
def fetch_s2():
    rows, done = [], set()
    cache = os.path.join(OUT, "raw_semantic_scholar.csv")
    if os.path.exists(cache):
        rows = list(csv.DictReader(open(cache, encoding="utf-8")))
        done = {r["query"] for r in rows}
        print(f"  reusing {len(rows)} cached records from {len(done)} completed queries")
    key = os.environ.get("SS_API_KEY", "")
    hdr = dict(UA, **({"x-api-key": key} if key else {}))
    for rs, rl in PAIRS:
        q = f"{rl} {rs}"
        if q in done:
            continue
        params = {"query": q, "limit": "100", "year": "2021-2026",
                  "fields": "title,abstract,year,externalIds,venue,publicationTypes"}
        url = "https://api.semanticscholar.org/graph/v1/paper/search?" + urllib.parse.urlencode(params)
        txt = None
        for i in range(12 if key else 2):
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
                rows.append({
                    "query": q, "TI": p.get("title") or "", "AB": p.get("abstract") or "",
                    "DI": (p.get("externalIds") or {}).get("DOI") or "",
                    "PY": p.get("year") or "", "SO": p.get("venue") or "", "DT": dt, "DE": "",
                })
                n += 1
        else:
            print(f"  Semantic Scholar FAILED for: {q}", file=sys.stderr)
        print(f"  Semantic Scholar {q}: {n}")
        time.sleep(5 if not key else 1.5)
    return rows


# ------------------------------------------------------------------- arXiv
def fetch_arxiv():
    rows, done = load_cache("arxiv")
    ns = {"a": "http://www.w3.org/2005/Atom", "x": "http://arxiv.org/schemas/atom"}
    for rs, rl in PAIRS:
        sq = (f'(ti:"{rs}" OR abs:"{rs}") AND (ti:"{rl}" OR abs:"{rl}")')
        if sq in done:
            continue
        n, start = 0, 0
        while start < 2000:
            url = ("http://export.arxiv.org/api/query?" + urllib.parse.urlencode(
                {"search_query": sq, "start": start, "max_results": 200,
                 "sortBy": "submittedDate", "sortOrder": "descending"}))
            txt = get(url)
            if not txt:
                break
            entries = ET.fromstring(txt).findall("a:entry", ns)
            if not entries:
                break
            for e in entries:
                doi = e.find("x:doi", ns)
                rows.append({
                    "query": sq,
                    "TI": " ".join((e.findtext("a:title", "", ns)).split()),
                    "AB": " ".join((e.findtext("a:summary", "", ns)).split()),
                    "DI": doi.text if doi is not None else "",
                    "PY": (e.findtext("a:published", "", ns))[:4],
                    "SO": "arXiv", "DT": "Preprint", "DE": "",
                    "published": e.findtext("a:published", "", ns),
                })
                n += 1
            # stop once results are older than the window
            if entries[-1].findtext("a:published", "", ns)[:10] < DATE_FROM or len(entries) < 200:
                break
            start += 200
            time.sleep(5)
        print(f"  arXiv {sq}: {n}")
        time.sleep(5)
    # same window as the main search
    return [r for r in rows if DATE_FROM <= r["published"][:10] <= DATE_TO]


# ---------------------------------------------------------------- cleaning
def norm_title(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


# Four-axis keyword rule as first executed (main screening, and every search run
# before 22 Dec 2026). Kept so that the screening already done can be reproduced.
AXES_FIRST = {
    "rs_core": ["recommender systems?", "recommendation systems?", "recommender agent",
                "recommendation agent", "recommender", "recommendation",
                "collaborative filtering", "content.based filtering", "hybrid recommendation",
                "matrix factorization", "knowledge.based recommendation"],
    "agentic": ["agentic", "autonomous agent", "llm.powered agent", "decision.making agent",
                "agent.based", "multi.agent", "multi agent", "intelligent agent", "ai agent",
                "autonomous recommender", "agentic ai", "tool.use agent", "planning agent",
                "reasoning agent"],
    "technique": ["large language model", "llm", "rag", "retrieval.augmented generation",
                  "retrieval augmented generation", "markov decision process", "pomdp",
                  "reinforcement learning", "transformer", "generative ai", "gpt",
                  "chain.of.thought", "in.context learning", "fine.tuning", "prompt engineering"],
    "explainability": ["explainable ai", "xai", "interpretable", "transparent recommendation",
                       "explanation generation", "user explanation", "justification"],
}
# Corrected agentic axis (decision D4, 22 Dec 2026). The first rule matched agent
# vocabulary only in fixed phrases, so records describing their system as "LLM
# agents", "language-model agents", "agents", "MARL" or "an agent framework" were
# removed automatically. The singular "agent" alone is not added: in the
# reinforcement-learning literature it usually denotes a single policy, which the
# review treats as a conventional recommender (IC2/EC2). The corrected rule is the
# rule of the review; every record of the screened pool and of the updates was
# re-screened with it (agentic_axis_patch.py).
ADDED_AGENTIC = ["agents", "llm agent", "llm.based agent", "llm.driven agent",
                 "language.model agent", "language.model.based agent",
                 "marl", "multiple agents",
                 "agent framework", "agent system", "agent architecture"]
AXES = dict(AXES_FIRST, agentic=AXES_FIRST["agentic"] + ADDED_AGENTIC)
# each term matches in the singular or the plural
AXES_RE = {a: re.compile(r"\b(" + "|".join(t) + r")s?\b") for a, t in AXES.items()}
AXES_FIRST_RE = {a: re.compile(r"\b(" + "|".join(t) + r")s?\b") for a, t in AXES_FIRST.items()}
EXCLUDE_TYPES = {"EDITORIAL", "NOTE", "LETTER", "BOOK REVIEW", "CORRECTION", "RETRACTED",
                 "ERRATUM", "NEWS", "REFERENCE-ENTRY", "UNDEFINED"}


def write(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main():
    counts = []
    raw = {}
    for name, fn in [("OpenAlex", fetch_openalex), ("Semantic Scholar", fetch_s2), ("arXiv", fetch_arxiv)]:
        print(f"Fetching {name} ...")
        rows = fn()
        for r in rows:
            r["SOURCE_DB"] = name
        # per-source title dedup, as in the R script
        seen, uniq = set(), []
        for r in rows:
            k = norm_title(r["TI"])
            if k and k not in seen:
                seen.add(k)
                uniq.append(r)
        raw[name] = uniq
        write(os.path.join(OUT, f"raw_{name.replace(' ', '_').lower()}.csv"), rows,
              ["SOURCE_DB", "query", "TI", "AB", "DI", "PY", "SO", "DT", "DE", "published"])
        counts.append((f"Records from {name}", len(uniq)))

    # merge in the same source order as the main search
    D = raw["arXiv"] + raw["OpenAlex"] + raw["Semantic Scholar"]
    counts.append(("Total records identified", len(D)))

    D = [r for r in D if (r["AB"] or "").strip()]
    counts.append(("After removing records without abstract", len(D)))

    for r in D:
        r["DI"] = (r["DI"] or "").strip().lower()
    with_doi, without = [], []
    seen_doi = set()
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

    D = [r for r in D if str(r["PY"]).isdigit() and 2021 <= int(r["PY"]) <= 2026]
    counts.append(("After year filter (2021-2026)", len(D)))

    # remove records already in the screened pool
    pool = list(csv.DictReader(open(POOL, encoding="utf-8")))
    pool_doi = {(p["doi"] or "").strip().lower() for p in pool if p["doi"]}
    pool_ti = {norm_title(p["title"]) for p in pool}
    already = [r for r in D if (r["DI"] and r["DI"] in pool_doi) or norm_title(r["TI"]) in pool_ti]
    new = [r for r in D if r not in already]
    counts.append(("Already in the screened pool of 1,271", len(already)))
    counts.append(("New records not previously screened", len(new)))

    for r in new:
        text = " ".join([r["TI"] or "", r["AB"] or "", r["DE"] or ""]).lower()
        for a, rx in AXES_RE.items():
            r[a] = int(bool(rx.search(text)))
    cand = [r for r in new if r["rs_core"] and r["agentic"] and (r["technique"] or r["explainability"])]
    counts.append(("New records passing the automatic keyword screen", len(cand)))

    fields = ["SOURCE_DB", "TI", "AB", "DI", "PY", "SO", "DT", "DE",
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
