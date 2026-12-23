"""PRISMA counts of the search, reported as one search with two agency blocks.

The search pairs the recommender block with an agentic block and with a
reinforcement-learning block; on every source each pairing was run as its own
query (or set of phrase sub-queries) and the results were merged before
deduplication. Scopus, Web of Science and IEEE Xplore were searched in December
2026; OpenAlex, Semantic Scholar and arXiv at the main retrieval (agentic block),
in November 2026 (reinforcement-learning block) and in a December 2026 update of
both blocks (records published since the main retrieval, to 5 December 2026).

Order of deduplication: records of the agentic block (Data/prisma/core_pool_december.csv),
then records of the reinforcement-learning block not already among them, then the
records of the API update of the agentic block not already among either, then those
of the API update of the reinforcement-learning block (Data/update_dec2026_rl). A
record is counted once.

Keyword screen. Candidates are the records passing the corrected four-axis rule
(sensitivity_rl_search.AXES, decision D4 of December 2026). The main screening was
run with the rule as first executed (AXES_FIRST); its candidates keep the counts of
that screening, and the records the correction adds were screened separately
(Data/rule_patch_dec2026, title/abstract and full-text decisions).

Revised criteria. Studies of the corpus excluded under the revised agency and task
rules of the V3 revision (Data/rule_patch_dec2026/changed_decisions.csv) are counted
as excluded on assessment of the report, with their operative ground.

Every candidate's outcome is read from the screening records:
  * candidates already in the main screening keep the counts of that screening
    (replication_package/data/2-4, the eligibility audit and the scope decisions);
    a second record of a work screened there (e.g. the published version of a
    preprint, now returned by Scopus under its own DOI) is counted as a duplicate;
  * every other candidate is looked up, by DOI and normalised title, in the
    title/abstract and report decisions of the later screenings (supplementary,
    update, core3_*, rebuild_*, ta_screening_plural_fix) and in the included reports.

Inputs
  Data/prisma/core_pool_december.csv, core_pool_december_counts.csv
      (rebuild_core_pool_december.py)
  Data/sensitivity/new_records_6src.csv
      cleaned records of the reinforcement-learning block not in the main pool
  Data/update_dec2026/update_api_records.csv
      cleaned records of the API update. The Semantic Scholar records of that
      execution were not kept; this file holds a re-retrieval of the same queries
      and window (7 Dec 2026, raw responses in s2_refetch/) and is used ONLY to
      count the update's non-candidate records already in the pool. The update's
      identification counts are those logged at its execution, and its candidates
      are those of its screening files.
  Data/prisma/paper1_prisma_numbers.csv
      the counts of the main screening and of the supplementary search, read
      before this script rewrites the file
Output
  Data/prisma/paper1_prisma_numbers.csv (rewritten)
  Data/prisma/prisma_december_records.csv (one row per candidate: block, outcome)
  Data/prisma/merged_pool_december.csv (records screened from both blocks, for Section 3;
      the API update is not part of the bibliometric pool)

Run:  python3 -I scripts/preprocessing/rebuild_prisma_december.py [--dry-run]
"""
import collections
import csv
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sensitivity_rl_search import AXES_FIRST_RE, AXES_RE, norm_title  # noqa: E402

csv.field_size_limit(10**9)
ROOT = os.path.dirname(os.path.dirname(HERE))
J = lambda *p: os.path.join(ROOT, *p)  # noqa: E731
PRISMA = J("Data", "prisma", "paper1_prisma_numbers.csv")
REP = J("replication_package", "data")
UPD = J("Data", "update_dec2026")
RP = J("Data", "rule_patch_dec2026")
RL2 = J("Data", "update_dec2026_rl")
N_INCLUDED = 270            # reports in the review (253 primary + 17 secondary)


def rd(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def nd(d):
    d = (d or "").strip().lower().replace("https://doi.org/", "")
    return "" if d in ("", "na") else d


def is_cand(r, axes=AXES_RE):
    """Corrected keyword rule; axes=AXES_FIRST_RE gives the rule as first executed."""
    t = " ".join([r.get("TI") or "", r.get("AB") or "", r.get("DE") or ""]).lower()
    a = {k: bool(rx.search(t)) for k, rx in axes.items()}
    return a["rs_core"] and a["agentic"] and (a["technique"] or a["explainability"])


def first_rule(r):
    return is_cand(r, AXES_FIRST_RE)


def changed_decisions():
    """Corpus studies excluded under the revised criteria: n -> (reason, doi, title)."""
    land = {r["n"]: r for r in rd(J("Data", "synthesis", "landscape.csv"))}
    return {int(r["n"]): (r["reason"], land[r["n"]]["doi"], land[r["n"]]["title"])
            for r in rd(J(RP, "changed_decisions.csv"))}


class Index:
    def __init__(self):
        self.d, self.t = {}, {}

    def add(self, doi, title, val):
        if nd(doi):
            self.d.setdefault(nd(doi), val)
        if norm_title(title):
            self.t.setdefault(norm_title(title), val)

    def get(self, doi, title):
        return (self.d.get(nd(doi)) if nd(doi) else None) or self.t.get(norm_title(title))


def build_outcomes():
    changed = changed_decisions()
    inc = Index()
    for r in rd(J("Data", "synthesis", "landscape.csv")):
        if r["category"] in ("P", "S"):
            inc.add(r["doi"], r["title"], ("included", r["n"]))
    for r in rd(J(UPD, "update_numbering.csv")):
        if int(r["n"]) not in changed:
            inc.add(r["doi"], r["title"], ("included", r["n"]))
    ft = Index()
    for n, (reason, doi, title) in changed.items():
        ft.add(doi, title, ("ft_exclude", reason))
    for r in rd(J(RP, "fulltext_decisions.csv")):
        if r["decision"] == "not_retrieved":
            ft.add(r["doi"], r["title"], ("not_retrieved", ""))
        elif r["decision"] == "exclude":
            ft.add(r["doi"], r["title"], ("ft_exclude", r["reason"]))
    for f in (J(UPD, "core3_fulltext_decisions.csv"), J(UPD, "rebuild_fulltext_decisions.csv"),
              J(REP, "11b_update_fulltext_decisions.csv"), J(REP, "9c_rl_block_fulltext_decisions.csv")):
        for r in rd(f):
            if r["decision"] == "include":
                continue
            if r["decision"] == "not_retrieved" or r.get("fulltext") in ("not_retrieved", "incomplete"):
                ft.add(r["doi"], r["title"], ("not_retrieved", ""))
            elif r["decision"] == "exclude":
                reason = {"EC3": "wrong_document_type"}.get(r["reason"], r["reason"])
                ft.add(r["doi"], r["title"], ("ft_exclude", reason))
    ta = Index()
    for f, dec in ((J(UPD, "core3_ta_screening.csv"), "first_pass"), (J(UPD, "rebuild_ta_screening.csv"), "first_pass"),
                   (J(UPD, "ta_screening_plural_fix.csv"), "first_pass"),
                   (J(REP, "11a_update_title_abstract_decisions.csv"), "decision"),
                   (J(REP, "9b_rl_block_title_abstract_decisions.csv"), "decision"),
                   (J(RP, "title_abstract_decisions.csv"), "decision")):
        for r in rd(f):
            reason = {"already_included": "duplicate"}.get(r["reason"], r["reason"])
            ta.add(r["doi"], r["title"], ("ta_exclude", reason) if r[dec] == "exclude" else ("ta_pass", ""))

    def outcome(doi, title):
        for ix in (inc, ft):
            o = ix.get(doi, title)
            if o:
                return o
        o = ta.get(doi, title)
        if o and o[0] == "ta_exclude":
            return o
        raise SystemExit(f"no recorded outcome for candidate: {title[:90]}")
    return outcome


def tally(records, outcome, seen_n):
    """Outcome counts for a list of candidate records; a second record of an included
    report already counted (in this column or an earlier one) is a duplicate."""
    c = collections.Counter()
    for r in records:
        o = outcome(r["DI"], r["TI"])
        if o[0] == "included":
            if o[1] in seen_n:
                o = ("ta_exclude", "duplicate")
            else:
                seen_n.add(o[1])
        r["outcome"] = ":".join(x for x in o if x)
        c[o] += 1
    return c


def split(c):
    ta = collections.Counter({k[1]: v for k, v in c.items() if k[0] == "ta_exclude"})
    ftx = collections.Counter({k[1]: v for k, v in c.items() if k[0] == "ft_exclude"})
    nr = sum(v for k, v in c.items() if k[0] == "not_retrieved")
    inc = sum(v for k, v in c.items() if k[0] == "included")
    return ta, ftx, nr, inc


def main():
    dry = "--dry-run" in sys.argv
    old = rd(PRISMA + ".pre_december") if os.path.exists(PRISMA + ".pre_december") else rd(PRISMA)
    val = lambda step, col="Count": int(next(r for r in old if r["Step"] == step)[col])  # noqa: E731
    outcome = build_outcomes()
    changed = changed_decisions()

    # ---------------------------------------------------- agentic block (core pool)
    pool = rd(J("Data", "prisma", "core_pool_december.csv"))
    pc = {r["Step"]: int(r["Count"]) for r in rd(J("Data", "prisma", "core_pool_december_counts.csv"))}
    cand = [r for r in pool if is_cand(r)]
    july = rd(J("Data", "prisma", "paper1_cleaned_pool.csv"))
    jc = Index()
    for r in july:
        if first_rule(r):      # the main screening ran the rule as first executed
            jc.add(r["DI"], r["TI"], 1)
    linked = [r for r in cand if jc.get(r["DI"], r["TI"])]
    other = [r for r in cand if not jc.get(r["DI"], r["TI"])]
    pidx = Index()
    for r in pool:
        pidx.add(r["DI"], r["TI"], 1)
    # main-screening candidates no longer in the pool (in the earlier Web of Science
    # export only): their title/abstract exclusions leave the count
    ta2 = rd(J(REP, "2_title_abstract_decisions.csv"))
    gone_reasons = collections.Counter()
    gone = [r for r in july if first_rule(r) and not pidx.get(r["DI"], r["TI"])]
    for r in gone:
        d = next((x for x in ta2 if norm_title(x["Title"]) == norm_title(r["TI"])), None)
        assert d and d["Decision"] == "exclude", r["TI"]
        gone_reasons[d["Exclusion Reason"]] += 1
    main_units = val("Candidates after automatic keyword screen") - len(gone)
    main_dups = len(linked) - main_units
    assert main_dups >= 0
    main_ta = collections.Counter({r["Step"]: int(r["Removed"]) for r in old
                                   if r["Stage"] == "Exclusion reason (title/abstract)" and r["Step"] != "TOTAL"})
    main_ta.subtract(gone_reasons)
    main_ta["duplicate"] += main_dups
    main_ta = +main_ta
    main_sought = val("Taken to full text after the eligibility audit")
    main_nr = val("Assessed at full text", "Removed")
    MAIN_FT = {"Not recommendation - no user/item space": "not_recommender",
               "Recommends agents, not items": "recommends_agents",
               "Wrong document type": "wrong_document_type",
               "Not agentic - no agentic component": "not_agentic"}
    main_ft = collections.Counter({MAIN_FT[r["Step"]]: int(r["Removed"]) for r in old
                                   if r["Stage"] == "Exclusion reason (full text)"
                                   and r["Step"] not in ("TOTAL", "Reports not retrieved")})
    main_inc = val("Reports included in review")
    # main-screening studies excluded under the revised criteria
    for n, (reason, _, _) in changed.items():
        if n < 100:
            main_inc -= 1
            main_ft[reason] += 1
    assert main_units - sum(main_ta.values()) + main_dups == main_sought
    assert main_sought - main_nr - sum(main_ft.values()) == main_inc

    seen_n = set()
    for r in rd(J("Data", "synthesis", "landscape.csv")):
        if r["category"] in ("P", "S") and int(r["n"]) < 100:
            seen_n.add(r["n"])
    # core-pool records admitted by the singular/plural keyword screen were screened
    # with the main screening and numbered with the update search (317-322)
    for r in rd(J(UPD, "ta_screening_plural_fix.csv")):
        if r["pool"] == "core":
            o = outcome(r["doi"], r["title"])
            if o[0] == "included":
                seen_n.add(o[1])
    assert len(seen_n) == main_inc, (len(seen_n), main_inc)
    c_other = tally(other, outcome, seen_n)

    # ---------------------------------------- reinforcement-learning block, new records
    sup_all = rd(J("Data", "sensitivity", "new_records_6src.csv"))
    sup_clean = val("Supplementary records after cleaning")
    sup_in_main = sup_clean - len(sup_all)          # in the main pool, which the core pool contains
    sup_new = [r for r in sup_all if not pidx.get(r["DI"], r["TI"])]
    sup_cand = [r for r in sup_new if is_cand(r)]
    assert sum(first_rule(r) for r in sup_all) == val("Supplementary candidates after automatic keyword screen")
    c_sup = tally(sup_cand, outcome, seen_n)
    sidx = Index()
    for r in sup_new:
        sidx.add(r["DI"], r["TI"], 1)

    # ---------------------------------------------------------------- API update
    upd = rd(J(UPD, "update_api_records.csv"))
    ucand = [{"TI": r["title"], "DI": r["doi"], "SOURCE_DB": r.get("source", "")}
             for f in ("ta_screening.csv", "ta_screening_s2.csv") for r in rd(J(UPD, f))]
    ucand += [{"TI": r["title"], "DI": r["doi"], "SOURCE_DB": r.get("source", "")}
              for r in rd(J(UPD, "ta_screening_plural_fix.csv")) if r["pool"] == "update"]
    assert len(ucand) == val("Update candidates after automatic keyword screen")
    # update records the corrected rule adds (screened with the corrected-rule records)
    ucand += [{"TI": r["TI"], "DI": r["DI"], "SOURCE_DB": r["SOURCE_DB"]}
              for r in rd(J(RP, "newly_captured.csv")) if r["origin"] == "update (first block)"]
    seen_before = lambda r: pidx.get(r["DI"], r["TI"]) or sidx.get(r["DI"], r["TI"])  # noqa: E731
    upd_cand = [r for r in ucand if not seen_before(r)]
    upd_clean = val("Update records identified") - val("Update removed: no abstract", "Removed") \
        - val("Update removed: duplicates", "Removed") - val("Update removed: non-research document types", "Removed")
    upd_overlap = sum(1 for r in upd if seen_before(r))
    upd_new_n = upd_clean - upd_overlap
    c_upd = tally(upd_cand, outcome, seen_n)
    uidx = Index()
    for r in upd:
        uidx.add(r["DI"], r["TI"], 1)
    for r in upd_cand:
        uidx.add(r["DI"], r["TI"], 1)

    # ------------------------------- API update of the reinforcement-learning block
    rlc = {r["Step"]: int(r["Count"]) for r in rd(J(RL2, "counts.csv"))}
    rl_new = rd(J(RL2, "new_records.csv"))
    assert len(rl_new) == rlc["New records not previously screened"]
    seen_rl = lambda r: seen_before(r) or uidx.get(r["DI"], r["TI"])  # noqa: E731
    assert not any(seen_rl(r) for r in rl_new)
    rl_cand = [r for r in rl_new if is_cand(r)]
    c_rl = tally(rl_cand, outcome, seen_n)
    assert len(seen_n) == N_INCLUDED, len(seen_n)

    # ---------------------------------------------------------------- assemble
    o_ta, o_ft, o_nr, o_inc = split(c_other)
    s_ta, s_ft, s_nr, s_inc = split(c_sup)
    u_ta, u_ft, u_nr, u_inc = split(c_upd)
    r_ta, r_ft, r_nr, r_inc = split(c_rl)
    ta_all = main_ta + o_ta + s_ta + u_ta + r_ta
    ft_all = main_ft + o_ft + s_ft + u_ft + r_ft

    SRC = ("Scopus", "Web of Science", "IEEE Xplore", "OpenAlex", "Semantic Scholar", "arXiv")
    src_ag = {s: pc[f"Records from {s}"] for s in SRC}
    src_rl = {s: val(f"Supplementary records from {s}") for s in SRC}
    src_up = {s: (val(f"Update records from {s}") if s in ("OpenAlex", "Semantic Scholar", "arXiv") else 0) for s in SRC}
    src_up2 = {s: rlc.get(f"Records from {s}", 0) for s in SRC}
    src = {s: src_ag[s] + src_rl[s] + src_up[s] + src_up2[s] for s in SRC}
    identified = sum(src.values())
    assert sum(src_up2.values()) == rlc["Total records identified"]
    rl_no_abs = rlc["Total records identified"] - rlc["After removing records without abstract"]
    rl_dups = rlc["After removing records without abstract"] - rlc["After deduplication (DOI, then title)"]
    rl_types = rlc["After deduplication (DOI, then title)"] - rlc["After removing non-research document types"]
    rl_overlap = rlc["Already in the screened pool"]
    no_abs = pc["Removed: no abstract"] + val("Supplementary removed: no abstract", "Removed") \
        + val("Update removed: no abstract", "Removed") + rl_no_abs
    dups = pc["Removed: duplicates"] + val("Supplementary removed: duplicates", "Removed") + sup_in_main \
        + (len(sup_all) - len(sup_new)) + val("Update removed: duplicates", "Removed") + upd_overlap \
        + rl_dups + rl_overlap
    types = pc["Removed: non-research document types"] \
        + val("Supplementary removed: non-research document types", "Removed") \
        + val("Update removed: non-research document types", "Removed") + rl_types
    window = pc["Removed: outside window"] + val("Supplementary removed: outside window", "Removed")
    screened = pc["Records screened"] + len(sup_new) + upd_new_n + len(rl_new)
    assert identified - no_abs - dups - types - window == screened, "identification does not close"
    n_cand = len(cand) + len(sup_cand) + len(upd_cand) + len(rl_cand)
    # records the corrected rule adds: candidates of the pool failing the first rule, the
    # update records it adds (their screening files carry no abstract, so they are counted
    # from the screening sheet), and the candidates of the reinforcement-learning update
    # that fail the first rule
    upd_added = {norm_title(r["TI"]) for r in rd(J(RP, "newly_captured.csv")) if r["origin"] == "update (first block)"}
    n_added = (sum(1 for r in cand + sup_cand if not first_rule(r))
               + sum(1 for r in upd_cand if norm_title(r["TI"]) in upd_added)
               + sum(1 for r in rl_cand if not first_rule(r)))
    n_ta = sum(ta_all.values())
    sought = n_cand - n_ta
    nr = main_nr + o_nr + s_nr + u_nr + r_nr
    ftout = sum(ft_all.values())
    included = main_inc + o_inc + s_inc + u_inc + r_inc
    assert sought - nr - ftout == included == N_INCLUDED, (sought, nr, ftout, included)
    land = rd(J("Data", "synthesis", "landscape.csv"))
    n_p = sum(r["category"] == "P" for r in land)
    n_s = sum(r["category"] == "S" for r in land)
    assert n_p + n_s == N_INCLUDED

    rows = [("Identification", f"Records from {s}", src[s], "",
             f"agentic block {src_ag[s]} + reinforcement-learning block {src_rl[s]}"
             + (f" + update {src_up[s] + src_up2[s]} (agentic {src_up[s]}, reinforcement learning {src_up2[s]})"
                if src_up[s] else "")) for s in SRC]
    rows += [
        ("Identification", "Total records identified", identified, "",
         "Scopus, Web of Science and IEEE Xplore searched December 2026 (both blocks); OpenAlex, Semantic "
         "Scholar and arXiv searched at the main retrieval (agentic block) and November 2026 "
         "(reinforcement-learning block), both blocks updated to 5 December 2026"),
        ("Identification", "Removed: no abstract", "", no_abs, ""),
        ("Identification", "Removed: duplicates", "", dups,
         "DOI, then normalised title, across sources, blocks and executions"),
        ("Identification", "Removed: non-research document types", "", types, ""),
        ("Identification", "Removed: outside window", "", window, "2021-2026"),
        ("Screening", "Records screened", screened, "", ""),
        ("Screening", "Candidates after automatic keyword screen", n_cand, screened - n_cand,
         "Four-axis rule: recommender core AND agentic AND (technical OR explainability), each term "
         "matched in the singular or the plural"),
        ("Screening", "Reports sought for retrieval", sought, n_ta,
         "Excluded at title/abstract, incl. the eligibility audit and second records of works already screened"),
        ("Eligibility", "Reports not retrieved", "", nr, "No open-access or institutional copy obtained"),
        ("Eligibility", "Reports assessed for eligibility", sought - nr, "", ""),
        ("Included", "Reports included", included, ftout,
         f"Excluded on assessment of the report. {n_p} primary and {n_s} secondary reports"),
    ]
    rows += [("Exclusion reason (title/abstract)", k, "", v, "") for k, v in ta_all.most_common()]
    rows += [("Exclusion reason (report)", k, "", v, "") for k, v in ft_all.most_common()]
    rows += [("Contribution", "Included reports first returned by the agentic block", main_inc + o_inc, "", ""),
             ("Contribution", "Included reports returned only by the reinforcement-learning block", s_inc, "", ""),
             ("Contribution", "Included reports first returned by the API update", u_inc + r_inc, "",
              f"agentic block {u_inc}, reinforcement-learning block {r_inc}"),
             ("Contribution", "API update records already in the pool", "", upd_overlap + rl_overlap,
              f"agentic block {upd_overlap} (non-candidates counted on the re-retrieval of 7 Dec 2026; "
              f"candidates exact), reinforcement-learning block {rl_overlap}"),
             ("Contribution", "Candidates added by the corrected keyword rule", n_added, "",
              "records passing the corrected agentic axis but not the rule as first executed"),
             ("Contribution", "Corpus reports excluded under the revised criteria", "", len(changed),
              "agency rule (EC2) or task rule (EC1), V3 revision")]
    rows += [("Presentation", r["Step"], "", "", r["Note"]) for r in old if r["Stage"] == "Presentation"
             and r["Step"].startswith(("STAGE 7", "SCOPE"))]

    for r in rows:
        print(" | ".join(str(x) for x in r[:4]))
    if dry:
        return
    if not os.path.exists(PRISMA + ".pre_december"):
        shutil.copy(PRISMA, PRISMA + ".pre_december")
    with open(PRISMA, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Stage", "Step", "Count", "Removed", "Note"])
        w.writerows(rows)
    with open(J("Data", "prisma", "prisma_december_records.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["block", "source", "title", "doi", "outcome"])
        for col, recs in (("agentic", other), ("reinforcement-learning", sup_cand), ("api-update", upd_cand),
                          ("api-update-rl", rl_cand)):
            for r in recs:
                w.writerow([col, r.get("SOURCE_DB", ""), r["TI"], r["DI"], r["outcome"]])
        for r in linked:
            w.writerow(["agentic (main screening)", r["SOURCE_DB"], r["TI"], r["DI"], "see main screening record"])
    fields = ["SOURCE_DB", "TI", "AB", "DI", "PY", "SO", "DT", "DE", "rs_core", "agentic", "technique", "explainability"]
    for r in pool + sup_new:   # flags under the corrected rule
        t = " ".join([r["TI"] or "", r["AB"] or "", r["DE"] or ""]).lower()
        for a, rx in AXES_RE.items():
            r[a] = int(bool(rx.search(t)))
    with open(J("Data", "prisma", "merged_pool_december.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(pool + sup_new)
    print("wrote", PRISMA, "and merged pool of", len(pool) + len(sup_new), "records")


if __name__ == "__main__":
    main()
