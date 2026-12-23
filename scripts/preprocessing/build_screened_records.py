"""Records screened: one row per record that reached the keyword screen.

The single source for every figure and statistic drawn over the screened records
(Figure 2 and the publication, venue and vocabulary analyses of Section 3), so that
a new PRISMA count reaches all of them by re-running this script and the figures.

Records, in the order of deduplication (rebuild_prisma_december.py):
  1. both agency blocks, merged (Data/prisma/merged_pool_december.csv);
  2. the API update of the agentic block, records new to (1): its candidates as
     screened (the screening files, exact) and its other records as returned by the
     re-execution of its sub-queries on 7 December 2026
     (Data/update_dec2026/update_api_records.csv), which rebuild_prisma_december.py
     also uses to count them;
  3. the API update of the reinforcement-learning block, records new to (1) and (2)
     (Data/update_dec2026_rl/new_records.csv).

The update's non-candidate records are those of the re-execution, so the file can
differ from the PRISMA count ("Records screened") by a record or two; the script
stops if the difference is larger. Every record of (2) and (3) was published in
the update window (2026), which the figure scripts use where a count by year must
close on the PRISMA count.

Output: Data/prisma/screened_records.csv
  SOURCE_DB  source the record is credited to after deduplication
  TI AB DI PY SO DT DE   title, abstract, DOI, year, venue, document type, keywords
  block      agentic | reinforcement learning | agentic (update) |
             reinforcement learning (update)

Run from the repository root:
    python3 -I scripts/preprocessing/build_screened_records.py
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sensitivity_rl_search import AXES_RE, norm_title  # noqa: E402

csv.field_size_limit(10**9)
ROOT = os.path.dirname(os.path.dirname(HERE))
J = lambda *p: os.path.join(ROOT, *p)  # noqa: E731
CORE = J("Data", "prisma", "core_pool_december.csv")
POOL = J("Data", "prisma", "merged_pool_december.csv")
UPD = J("Data", "update_dec2026")
RULE_PATCH = J("Data", "rule_patch_dec2026", "newly_captured.csv")
RL_UPDATE = J("Data", "update_dec2026_rl", "new_records.csv")
PRISMA = J("Data", "prisma", "paper1_prisma_numbers.csv")
OUT = J("Data", "prisma", "screened_records.csv")
FIELDS = ["SOURCE_DB", "TI", "AB", "DI", "PY", "SO", "DT", "DE", "block"]
TOLERANCE = 2      # records by which the file may differ from the PRISMA count


def rd(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def nd(d):
    d = (d or "").strip().lower().replace("https://doi.org/", "")
    return "" if d in ("", "na", "nan") else d


class Index:
    """Records by DOI, then normalised title (the matching of the PRISMA scripts)."""
    def __init__(self, rows=()):
        self.d, self.t = {}, {}
        for r in rows:
            self.add(r)

    def add(self, r):
        if nd(r["DI"]):
            self.d.setdefault(nd(r["DI"]), r)
        if norm_title(r["TI"]):
            self.t.setdefault(norm_title(r["TI"]), r)

    def get(self, r):
        return (self.d.get(nd(r["DI"])) if nd(r["DI"]) else None) or self.t.get(norm_title(r["TI"]))

    def __contains__(self, r):
        return self.get(r) is not None


def is_cand(r):
    """Four-axis keyword rule (corrected rule, sensitivity_rl_search.AXES_RE)."""
    t = " ".join((r.get(k) or "") for k in ("TI", "AB", "DE")).lower()
    a = {k: bool(rx.search(t)) for k, rx in AXES_RE.items()}
    return a["rs_core"] and a["agentic"] and (a["technique"] or a["explainability"])


def prisma_screened():
    return int(next(r["Count"] for r in rd(PRISMA) if r["Step"] == "Records screened"))


def main():
    core = Index(rd(CORE))
    pool = [dict(r, block="agentic" if r in core else "reinforcement learning") for r in rd(POOL)]
    seen = Index(pool)

    # API update of the agentic block: candidates as screened ...
    cand = [{"SOURCE_DB": r["source"], "TI": r["title"], "AB": r.get("abstract", ""), "DI": r["doi"],
             "PY": r["year"], "SO": r["venue"], "DT": r["document_type"], "DE": ""}
            for f in ("ta_screening.csv", "ta_screening_s2.csv", "ta_screening_plural_fix.csv")
            for r in rd(os.path.join(UPD, f)) if r.get("pool", "update") == "update"]
    cand += [{"SOURCE_DB": r["SOURCE_DB"], "TI": r["TI"], "AB": r["AB"], "DI": r["DI"],
              "PY": r["PY"], "SO": "", "DT": "", "DE": r["DE"]}
             for r in rd(RULE_PATCH) if r["origin"] == "update (first block)"]
    cand = [r for r in cand if r not in seen]
    # ... and its other records, as re-executed
    rerun = [r for r in rd(os.path.join(UPD, "update_api_records.csv")) if r not in seen]
    ridx = Index(rerun)
    for r in cand:                       # fields the screening files do not carry
        m = ridx.get(r)
        for k in ("AB", "PY", "SO", "DT", "DE"):
            if m and not (r[k] or "").strip():
                r[k] = m[k]
    cidx = Index(cand)
    other = [r for r in rerun if r not in cidx and not is_cand(r)]
    upd = [dict(r, block="agentic (update)") for r in cand + other]
    uidx = Index(upd)

    # API update of the reinforcement-learning block
    rl = [dict(r, block="reinforcement learning (update)") for r in rd(RL_UPDATE)]
    assert not any(r in seen or r in uidx for r in rl), "RL update record already screened"
    assert all(str(r["PY"]).strip()[:4] == "2026" for r in upd + rl), "update record outside 2026"

    rows = pool + upd + rl
    screened = prisma_screened()
    assert abs(len(rows) - screened) <= TOLERANCE, (len(rows), screened)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"screened records: {len(pool):,} pooled + {len(cand)} update candidates + "
          f"{len(other)} other update records + {len(rl)} RL update = {len(rows):,} "
          f"(PRISMA {screened:,}) -> {os.path.relpath(OUT, ROOT)}")


if __name__ == "__main__":
    main()
