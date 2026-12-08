"""Quantitative checks behind the manuscript's reported numbers.

Rewritten at stage 7 (23 Sep 2026) for the five-dimension framework, the scope
decisions, and the protocol re-test of section 5.2.

DESIGN. The earlier version compared the data against counts TRANSCRIBED by hand
from the manuscript into this file. That is how "pipelines (14)" survived next to
a table that said 15: the transcription was checked, the manuscript was not. This
version reads every number FROM THE .tex, through an anchor phrase, and compares
it with a value recomputed from the data files. Two consequences:

  * editing a number in the manuscript without changing the data now fails;
  * editing the prose so that an anchor phrase disappears ALSO fails ("anchor not
    found"), so a check can never silently stop checking.

Checks, all of which can fail:
  1. Corpus counts (sections 2, 3, 4) and the PRISMA csv against landscape.csv
  2. Section 4 prose counts and associations against _taxonomy_coded.csv
  3. Table 3 (optimisation and memory by substrate)
  4. Section 4.1 abstract-level counts against the abstract extraction
  5. Section 5.2 performance-evidence counts against code_performance_evidence.py
  6. Quality appraisal distribution
  7. Stale-phrase guard: superseded figures that must no longer appear

Table 2 itself is checked by reconcile_taxonomy_categories.py.
Run after any change to the coding, a note's category, or a reported number.
Exit status is non-zero if anything fails.
"""
import csv
import importlib.util
import math
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEC = ROOT / "sections"
CODED = ROOT / "Data/synthesis/_taxonomy_coded.csv"
LANDSCAPE = ROOT / "Data/synthesis/landscape.csv"
# Reports that describe a study already counted: (companion, counted) -- 15 with 12 (secondary),
# 204 with 125 (primary, journal version). Study-level counts drop the companion.
COMPANIONS = {15: 12, 204: 125, 319: 79, 401: 399}   # 401: PaperPing demo of Social-RAG
# Records numbered with the update search (n > 300) that belong to the pools of the earlier
# queries: admitted there by the singular/plural keyword screen (Data/update_dec2026/update_numbering.csv).
RECOVERED_CORE = {317, 318, 319, 320, 321, 322}
RECOVERED_SUPP = {323}   # 319: RecAI, demonstration paper of InteRecAgent
# Reports of the core re-run on Scopus, Web of Science and IEEE Xplore (December 2026);
# 361-363 are update-search reports assessed after their retrieval.
CORE_RERUN = set(range(364, 422))
ABSTRACT = ROOT / "Data/extraction/paper1_abstract_extraction.csv"
PRISMA = ROOT / "Data/prisma/paper1_prisma_numbers.csv"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / f"scripts/extraction/{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------ helpers
UNITS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
         "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
         "seventeen", "eighteen", "nineteen"]
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
        "seventy": 70, "eighty": 80, "ninety": 90}


def to_num(tok):
    """'28', '0.49', 'Twenty-eight', 'six' -> number."""
    t = tok.strip().lower().replace(",", "").replace("{", "").replace("}", "")
    if re.fullmatch(r"\d+(\.\d+)?", t):
        return float(t) if "." in t else int(t)
    if t in UNITS:
        return UNITS.index(t)
    parts = t.split("-")
    if parts[0] in TENS:
        return TENS[parts[0]] + (UNITS.index(parts[1]) if len(parts) > 1 else 0)
    raise ValueError(f"cannot read a number from {tok!r}")


def text(fname):
    """Section text with LaTeX comment lines removed."""
    path = SEC / fname if (SEC / fname).exists() else ROOT / fname
    raw = path.read_text(encoding="utf-8")
    return "\n".join(l for l in raw.split("\n") if not l.lstrip().startswith("%"))


def cramers_v(rows, a, b):
    A, B, n = [r[a] for r in rows], [r[b] for r in rows], len(rows)
    ca, cb, obs = Counter(A), Counter(B), Counter(zip(A, B))
    chi = sum((obs[(x, y)] - ca[x] * cb[y] / n) ** 2 / (ca[x] * cb[y] / n)
              for x in ca for y in cb)
    return math.sqrt(chi / (n * (min(len(ca), len(cb)) - 1)))


class Report:
    def __init__(self):
        self.fail = []

    def check(self, fname, pattern, expected, what, group="v"):
        m = re.search(pattern, text(fname), re.S)
        if not m:
            self.fail.append(f"{fname}: ANCHOR NOT FOUND for {what!r}")
            print(f"   ANCHOR?  {what}")
            return
        got = to_num(m.group(group))
        ok = (abs(got - expected) < 1e-9) if isinstance(expected, float) else got == expected
        print(f"   {'ok      ' if ok else 'MISMATCH'} {what}: printed {got}, data {expected}")
        if not ok:
            self.fail.append(f"{fname}: {what} -- printed {got}, data gives {expected}")

    def ok(self, cond, what):
        print(f"   {'ok      ' if cond else 'MISMATCH'} {what}")
        if not cond:
            self.fail.append(what)

    def absent(self, pattern, what):
        hits = [(f.name, i) for f in sorted(SEC.glob("*.tex"))
                for i, l in enumerate(text(f.name).split("\n"), 1)
                if re.search(pattern, l)]
        print(f"   {'ok      ' if not hits else 'STALE   '} {what}" + (f"  {hits}" if hits else ""))
        if hits:
            self.fail.append(f"stale phrase {what!r} still present at {hits}")


# ------------------------------------------------------------------ checks
def corpus(R, land):
    print("\n1. corpus counts against landscape.csv")
    inc = [r for r in land if r["category"] in ("P", "S")]
    prim = sum(1 for r in inc if r["category"] == "P")
    M2 = "2_methodology.tex"
    R.check(M2, r"final corpus comprises (?P<v>\d+) reports", len(inc), "final corpus reports (s2.4)")
    R.check(M2, r"final corpus comprises \d+ reports, (?P<v>\d+) primary", prim, "final corpus primary (s2.4)")
    R.check(M2, r"these correspond to (?P<v>\d+) studies", len(inc) - len(COMPANIONS), "studies after the companion merges (12/15, 125/204, 79/319, 399/401)")
    prisma = {r["Step"]: r for r in csv.DictReader(PRISMA.open(encoding="utf-8"))}
    pv = lambda step, col="Count": int(prisma[step][col])  # noqa: E731
    R.check(M2, r"which yielded (?P<v>\d+) further reports",
            pv("Included reports first returned by the API update"), "API-update reports (s2.2)")
    R.check(M2, r"returned (?P<v>[\d,]+) records across the six sources", pv("Total records identified"),
            "records identified (s2.4)")
    R.check(M2, r"leaving (?P<v>[\d,]+) records for screening", pv("Records screened"), "records screened (s2.4)")
    R.check(M2, r"returned (?P<v>[\d,]+) candidates", pv("Candidates after automatic keyword screen"), "candidates (s2.4)")
    R.check(M2, r"which excluded (?P<v>\d+) and left", pv("Reports sought for retrieval", "Removed"), "title/abstract exclusions")
    R.check(M2, r"Reports were sought for the (?P<v>\d+) retained", pv("Reports sought for retrieval"), "reports sought")
    R.check(M2, r"retained records, and (?P<v>\d+) were obtained", pv("Reports assessed for eligibility"), "reports obtained")
    R.check("3_bibliometric.tex", r"\$n = (?P<v>\d+)\$ reports", len(inc), "s3 table caption")
    ok = pv("Reports included") == len(inc)
    print(f"   {'ok      ' if ok else 'MISMATCH'} PRISMA csv: reports included {pv('Reports included')}, landscape {len(inc)}")
    if not ok:
        R.fail.append("PRISMA csv reports included differs from landscape.csv")
    # every included report is cited in the paper, so the bibliography enumerates the corpus
    bib = (ROOT / "refs.bib").read_text(encoding="utf-8")
    keys = dict(re.findall(r"^% record (\d+) \[[PS]\][^\n]*\n(?:%[^\n]*\n)*@\w+\{([^,]+),", bib, re.M))
    body = "".join(f.read_text(encoding="utf-8") for f in list(SEC.glob("*.tex")) + list((ROOT / "tables").glob("*.tex")))
    cited = {k.strip() for m in re.finditer(r"\\cite[pt]?\{([^}]+)\}", body) for k in m.group(1).split(",")}
    uncited = sorted(r["n"] for r in inc if keys.get(r["n"]) not in cited)
    print(f"   {'ok      ' if not uncited else 'MISMATCH'} included reports cited in the paper: "
          f"{len(inc) - len(uncited)} of {len(inc)}")
    if uncited:
        R.fail.append(f"included reports not cited anywhere: {uncited}")
    years = Counter(r["year"] for r in inc)
    for y in ("2026", "2025", "2024"):
        R.check("3_bibliometric.tex", rf"& {y} & (?P<v>\d+) &", years[y], f"s3 year {y}")


def section4(R, rows):
    """Section 4 prose (rebuilt 15 Nov 2026 for the Stage 5 rewrite)."""
    print("\n2. section 4 prose against _taxonomy_coded.csv")
    n = len(rows)
    dims = ["agent_role", "coord", "memory_g", "optimisation", "span_n"]
    vs = {(a, b): cramers_v([r for r in rows if "n/a" not in (r[a], r[b])], a, b)
          for i, a in enumerate(dims) for b in dims[i + 1:]}
    combos = len(Counter(tuple(r[d] for d in dims) for r in rows))
    s6 = {r["n"]: r for r in csv.DictReader((ROOT / "Data/extraction/stage6_coding.csv").open(encoding="utf-8"))}
    T = "4_taxonomy.tex"
    R.check(T, r"applied to the (?P<v>\d+) primary systems", n, "classified systems (s4.1)")
    R.check(T, r"largest association is \$V = (?P<v>0\.\d+)\$", round(max(vs.values()), 2), "largest pairwise V")
    R.check(T, r"smallest is \$V = (?P<v>0\.\d+)\$", round(min(vs.values()), 2), "smallest pairwise V")
    R.check(T, r"yield (?P<v>\d+) distinct combinations across", combos, "distinct five-dimension combinations")
    R.check(T, r"combinations across (?P<v>\d+) systems", n, "systems behind the combinations")
    R.check(T, r"modest \(\$V = (?P<v>0\.\d+)\$ between optimisation and span\)",
            round(vs[("optimisation", "span_n")], 2), "optimisation x span (s4.8)")
    span_rows = [r for r in rows if r["span_n"] != "n/a"]
    R.check(T, r"reported over the (?P<v>\d+) systems that recommend", len(span_rows), "span denominator (s4.7)")
    ext = sum(r["memory_g"] == "External store" for r in rows) / n
    R.ok(0.42 <= ext <= 0.49 and "Almost half of the systems keep or query a retrieval store" in text(T),
         f"memory: 'almost half' keep or query a retrieval store (data {ext:.2f})")
    org = sum(r["memory_g"] in ("Tiered", "Graph / collaborative") for r in rows) / n
    R.ok(0.14 <= org <= 0.19 and "about one system in six" in text(T),
         f"memory: tiered + graph 'about one system in six' (data {org:.2f})")
    nl_broad = sum(1 for r in rows if r["llm"] == "False" and r["span_n"] in ("3", "4") and r["interaction"] == "multi")
    R.check(T, r"only (?P<v>\w+) systems? without a language model convers", nl_broad, "non-LM multi-turn broad")
    gap = sum(1 for r in rows if r["span_n"] in ("3", "4") and r["optimisation"] == "rec"
              and s6[r["n"]]["pref_update"] == "learned")
    R.check(T, r"only (?P<v>\w+) systems combine a broad span", gap, "broad + rec + learned user")
    peer_opt = sum(1 for r in rows if r["coord"] == "Peer / adversarial" and r["optimisation"] != "none")
    ok = peer_opt == 3 and "Only three deliberative systems are optimised" in text(T)
    print(f"   {'ok      ' if ok else 'MISMATCH'} only three peer-coordinated systems are optimised (data: {peer_opt})")
    if not ok:
        R.fail.append(f"{T}: 'only three deliberative systems are optimised' -- data gives {peer_opt}")
    unopt = [r for r in rows if r["optimisation"] == "none"]
    exc = sum(1 for r in unopt if r["llm"] != "True")
    ok = exc == 2 and "With two exceptions, a rule-based recommender" in text(T)
    print(f"   {'ok      ' if ok else 'MISMATCH'} unoptimised systems are LM with two exceptions ({len(unopt)} systems, {exc} non-LM)")
    if not ok:
        R.fail.append(f"{T}: 'with two exceptions, every unoptimised system is LM' -- data gives {exc} non-LM")
    for tab in ("tab_profiles", "tab_span_profiles", "tab_two_traditions"):
        ok = rf"\input{{tables/{tab}}}" in text(T)
        print(f"   {'ok      ' if ok else 'MISSING '} generated table {tab} is input")
        if not ok:
            R.fail.append(f"{T}: generated table {tab} not input")
    return rows


def table3(R, rows):
    """The LM vs non-LM table is generated by stage5_profiles.py; check the file is current."""
    print("\n3. LM vs non-LM table against _taxonomy_coded.csv")
    tex = (ROOT / "tables/tab_two_traditions.tex").read_text(encoding="utf-8")
    want = {"none": None, "rec": None, "proxy": None}
    for lab, val in (("Frozen", "none"), ("Outcome-optimised", "rec"), ("Proxy-optimised", "proxy")):
        m = re.search(re.escape(lab) + r" & (\d+) & (\d+)", tex)
        got = (int(m.group(1)), int(m.group(2))) if m else None
        want = (sum(1 for r in rows if r["optimisation"] == val and r["llm"] == "True"),
                sum(1 for r in rows if r["optimisation"] == val and r["llm"] == "False"))
        ok = got == want
        print(f"   {'ok      ' if ok else 'MISMATCH'} optimisation/{lab}: table {got}, data {want}")
        if not ok:
            R.fail.append(f"tab_two_traditions {lab}: table {got}, data {want} -- re-run stage5_profiles.py")


def performance(R, land):
    """Section 5.5 against code_performance_evidence.py (rebuilt 15 Nov 2026, Stage 7)."""
    print("\n5. section 5.5 against code_performance_evidence.py")
    pe = _load("code_performance_evidence")
    ev = pe.EVIDENCE
    out = Counter(v[2] for v in ev.values())
    online = [k for k, v in ev.items() if v[1] == "online"]
    lm_wins = sum(1 for v in ev.values() if v[2] == "W" and v[0] == "LM")
    venue = {int(r["n"]): (r["type"] + " " + r["venue"]).lower() for r in land}
    unref = lambda v: ("published version verified" not in v and bool(re.search(r"preprint|arxiv", v))) \
        or "not yet published" in v
    refereed = sum(1 for k in ev if not unref(venue[k]))
    D = "5_discussion.tex"
    R.check(D, r"(?P<v>[\w-]+) studies, [\w-]+ of them refereed, compare an agentic system", len(ev), "comparisons")
    R.check(D, r"(?P<v>[\w-]+) report that the agentic system is better", out["W"], "reported wins")
    R.check(D, r"(?P<v>\w+) that it is worse", out["L"], "reported losses")
    R.check(D, r"and (?P<v>\w+) report mixed results", out["M"], "mixed")
    R.check(D, r"[\w-]+ studies, (?P<v>[\w-]+) of them refereed, compare", refereed, "refereed among the comparisons")
    R.check(D, r"but so are (?P<v>[\w-]+) of the wins", lm_wins, "LM wins")
    R.check(D, r"(?P<v>[\w-]+) further studies are set aside", len(pe.EXCLUDED), "excluded comparisons")
    R.check(D, r"and there are (?P<v>\w+), \w+ in the reinforcement-learning lineage", len(online), "online tests on a rec. outcome")
    per = Counter(ev[k][0] for k in online)
    R.check(D, r"there are \w+, (?P<v>\w+) in the reinforcement-learning lineage", per["LM-free"], "online tests, RL lineage")
    R.check(D, r"reinforcement-learning lineage and (?P<v>\w+) in the language-model lineage", per["LM"], "online tests, LM lineage")
    nl = [k for k, v in ev.items() if v[0] == "LM-free"]
    share = sum(1 for k in nl if ev[k][1] == "unstated") / len(nl)
    ok = 0.22 <= share <= 0.28 and not any(ev[k][2] == "L" for k in nl) and "a quarter of its comparisons state no" in text(D)
    print(f"   {'ok      ' if ok else 'MISMATCH'} RL lineage: no losses, a quarter unstated (data {share:.2f})")
    if not ok:
        R.fail.append(f"{D}: RL 'no losses, a third state no protocol' -- data share {share:.2f}")


def quality(R, land):
    """Appraisal bands, printed in the corpus table of Section 3.1, and 4.10 denominators."""
    print("\n6. quality appraisal distribution")
    inc = [r for r in land if r["category"] in ("P", "S")]
    prim = [r for r in land if r["category"] == "P"]
    q = Counter(r["quality_score"] for r in inc)
    B = "3_bibliometric.tex"
    R.check(B, r"Score 5 \(highest\) & (?P<v>\d+) &", q["5"], "band 5")
    R.check(B, r"& Score 4 & (?P<v>\d+) &", q["4"], "band 4")
    R.check(B, r"& Score 3 & (?P<v>\d+) &", q["3"], "band 3")
    R.check(B, r"& Score 2 & (?P<v>\d+) &", q["2"], "band 2")
    T = "4_taxonomy.tex"
    R.check(T, r"was applied to the (?P<v>\d+) primary (?:studies|reports)", len(prim), "4.10 primary denominator")
    R.check(T, r"appraisal of all (?P<v>\d+) reports", len(inc), "4.10 report denominator")


def abstract(R, land, rows):
    """Abstract (main.tex), central claim as revised at Stage 5 (15 Nov 2026)."""
    print("\n8. abstract (main.tex) against the data")
    inc = [r for r in land if r["category"] in ("P", "S")]
    M = "main.tex"
    R.check(M, r"single corpus of (?P<v>\d+) studies", len(inc) - len(COMPANIONS), "abstract: studies")
    lm = [r for r in rows if r["llm"] == "True"]
    share = sum(1 for r in lm if r["optimisation"] == "none") / len(lm)
    ok = 0.5 < share <= 0.65 and "in more than half of systems" in text(M)
    print(f"   {'ok      ' if ok else 'MISMATCH'} abstract: LM agents orchestrate 'in more than half of systems' (data {share:.2f})")
    if not ok:
        R.fail.append("abstract: 'in more than half of systems' does not match the LM share of unoptimised systems")
    nl = [r for r in rows if r["llm"] == "False"]
    nl = [r for r in nl if r["span_n"] != "n/a"]
    narrow = sum(1 for r in nl if r["span_n"] in ("1", "2")) / len(nl)
    ok = narrow > 0.8 and "mostly act on one or two stages" in text(M)
    print(f"   {'ok      ' if ok else 'MISMATCH'} abstract: RL agents 'mostly act on one or two stages' (data {narrow:.2f})")
    if not ok:
        R.fail.append("abstract: RL agents acting on one or two stages no longer holds")


def stale(R):
    print("\n7. stale-phrase guard (superseded figures that must not reappear)")
    R.absent(r"\b69 (included|studies)\b|\bthe 69\b", "the 69-report corpus")
    R.absent(r"\b57 primary\b", "57 primary studies")
    R.absent(r"\b34 removals\b", "34 removals")
    R.absent(r"exactly one study in which an agentic system is compared", "'exactly one study' comparison claim (s5.2, refuted)")
    R.absent(r"four (architectural )?axes of Section|along four architectural axes", "four-axis framework")
    R.absent(r"two randomised online tests", "two online tests (ScienceDB makes three)")
    R.absent(r"not one uses agents as the primary ranker|No deployed system (in the corpus )?uses agents",
             "'no deployed system uses an agent as ranker' (TTR is one)")
    R.absent(r"appearing in a third place", "old lineage 'third place' convergence claim")
    # Superseded by the publication-status check and full-text rescoring, 24 Sep 2026.
    R.absent(r"\b26 of (the )?68\b|Twenty-six of 68|38\.2\\?% .{0,40}peer review", "26 preprints / 38.2% (19 after status check)")
    R.absent(r"\b7 of 56 studies release|\bmean of 2\.78\b|\b3\.14\b", "pre-rescoring code and mean-score figures")
    R.absent(r"every (evaluative|reporting) criterion", "'preprints higher on every criterion' (false on code)")
    # Superseded by the supplementary search (Stage 5, 15 Nov 2026): 28 of 73 are unoptimised.
    R.absent(r"[Jj]ust over half (of the (classified )?systems )?(optimise|do not optimise)|more than half of the systems optimise",
             "'just over half optimise nothing' (38% on the combined corpus)")
    R.absent(r"largest group of offline comparisons relies on sampled|rest mainly on sampled-candidate",
             "'largest group is sampled-candidate' (unstated protocols are the largest group since Stage 7)")
    pat = re.compile(r"\b55 (classified )?systems\b|\b56 primary\b|\b67 (included )?reports\b")
    hits = [(f.name, i) for f in sorted(SEC.glob("*.tex"))
            for i, l in enumerate(text(f.name).split("\n"), 1)
            if pat.search(l) and not l.lstrip().startswith("%")
            and "main search" not in l and "core search" not in l]
    print(f"   {'ok      ' if not hits else 'STALE   '} pre-merge corpus counts outside main-search statements"
          + (f"  {hits}" if hits else ""))
    if hits:
        R.fail.append(f"stale pre-merge corpus counts at {hits}")


def main():
    R = Report()
    land = list(csv.DictReader(LANDSCAPE.open(encoding="utf-8")))
    rows = [r for r in csv.DictReader(CODED.open(encoding="utf-8")) if r["classified"] == "True"]
    corpus(R, land)
    section4(R, rows)
    table3(R, rows)
    performance(R, land)
    quality(R, land)
    abstract(R, land, rows)
    stale(R)
    print("\n" + "-" * 66)
    if R.fail:
        print(f"FAIL: {len(R.fail)} problem(s)")
        for f in R.fail:
            print("  -", f)
        return 1
    print("all checks pass")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
