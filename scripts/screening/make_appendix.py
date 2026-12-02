#!/usr/bin/env python3
"""Generate the appendix table of included studies from the extraction notes.

Every row is read from obsidian/papers/*.md and keyed to refs.bib through the
"% record N" comments, so the table cannot drift from the corpus and every
included study is cited by construction.

    python3 scripts/screening/make_appendix.py   ->  sections/appendix_studies.tex
"""
from __future__ import annotations
import io, os, re

NOTES, REFS = "obsidian/papers", "refs.bib"
OUT = "sections/appendix_studies.tex"

# Long venue strings compress to a recognisable short form.
VENUE_RULES = [
    # A manuscript under submission is a preprint whatever venue it names.
    (r"not yet published|submission 20",    "Preprint"),
    # Published versions verified after extraction (the string also names the
    # arXiv version screened, so these must precede the preprint rule).
    (r"symposium series",                   "AAAI Symposium"),
    (r"pakdd",                              "PAKDD"),
    (r"sigkdd|\bkdd\b",                     "KDD"),
    (r"annual meeting of the acl|\bacl 2026\b", "ACL"),
    (r"neural information processing|neurips", "NeurIPS"),
    (r"transactions on recommender systems", "ACM TORS"),
    (r"neural networks",                    "Neural Networks"),
    (r"machine learning \(springer\)|machine learning \d",  "Machine Learning"),
    (r"scientific reports",                 "Scientific Reports"),
    (r"tois|transactions on information systems", "ACM TOIS"),
    (r"tkde|knowledge and data engineering", "IEEE TKDE"),
    (r"findings of the acl: emnlp|findings.*emnlp", "Findings of EMNLP"),
    (r"findings of the acl: naacl|findings.*naacl", "Findings of NAACL"),
    (r"findings of the acl: eacl|findings.*eacl",   "Findings of EACL"),
    (r"knowledge-based systems",            "Knowledge-Based Systems"),
    (r"aaai-26|aaai conference",            "AAAI / IAAI"),
    (r"www companion",                      "WWW Companion"),
    (r"\bwww\b|web conference",             "WWW"),
    (r"wsdm companion",                     "WSDM Companion"),
    (r"\bwsdm\b",                           "WSDM"),
    (r"sigir",                              "SIGIR"),
    (r"recsys",                             "RecSys"),
    (r"cikm",                               "CIKM"),
    (r"umap",                               "UMAP"),
    (r"\baaai\b|iaai",                      "AAAI / IAAI"),
    (r"ceur",                               "CEUR Workshop"),
    (r"bigdata|big data",                   "IEEE BigData"),
    (r"ieee access",                        "IEEE Access"),
    (r"sustainability \(mdpi\)|mdpi",       "MDPI"),
    (r"arxiv|preprint|zenodo|preprints\.org", "Preprint"),
    # Venues that otherwise fall through to the length-truncating fallback and
    # render as unhelpful fragments ("IEEE 16th Annual Computing...").
    (r"computing and communication workshop and conference|\bccwc\b", "IEEE CCWC"),
    (r"transactions on software engineering",  "IEEE TSE"),
    (r"transactions on computational|tcss",    "IEEE TCSS"),
    (r"latin american comput|\bclei\b",        "CLEI"),
    (r"npj urban sustainability",              "npj Urban Sustainability"),
    (r"information systems frontiers",         "Inf. Systems Frontiers"),
    (r"foundations and trends",                "Found. and Trends"),
    (r"decision support systems",              "Decision Support Systems"),
    (r"digital econom|\bdefi\b",               "DEFI"),
    (r"ai-?ml systems|aimlsystems",            "AIMLSystems"),
    (r"internet of things|aiiot",              "IEEE AIIoT"),
    (r"augmented intelligence and sustainable|icaiss", "ICAISS"),
    (r"knowledge engineering and communication|ickecs", "IEEE ICKECS"),
]

def short_venue(v: str) -> str:
    lv = v.lower()
    for pat, lab in VENUE_RULES:
        if re.search(pat, lv):
            return lab
    v = re.split(r"[—,(]", v)[0].strip()
    return (v[:26] + "\\ldots") if len(v) > 27 else (v or "Not stated")

# Titles carry mathematical and accented characters the article class cannot
# typeset directly; map them rather than letting the build fail on one paper.
UNICODE = {
    "\u03c4": r"$\tau$", "\u03b1": r"$\alpha$", "\u03b2": r"$\beta$",
    "\u03bb": r"$\lambda$", "\u03bc": r"$\mu$", "\u03c0": r"$\pi$",
    "\u03c3": r"$\sigma$", "\u2192": r"$\rightarrow$", "\u00d7": r"$\times$",
    "\u2013": "--", "\u2014": "---", "\u2019": "'", "\u2018": "`",
    "\u201c": "``", "\u201d": "''", "\u2026": r"\ldots",
}

def esc(t: str) -> str:
    for a, b in [("&", r"\&"), ("%", r"\%"), ("_", r"\_"), ("#", r"\#"),
                 ("$", r"\$"), ("~", r"\textasciitilde{}")]:
        t = t.replace(a, b)
    for a, b in UNICODE.items():
        t = t.replace(a, b)
    # Anything still outside ASCII would break the build; flag it rather than
    # emitting it silently.
    leftover = sorted({c for c in t if ord(c) > 127})
    if leftover:
        print(f"  WARNING: unmapped non-ASCII {leftover} in: {t[:44]}")
    return t

def main() -> None:
    keys = {}
    for m in re.finditer(r"^% record (\d+) \[([PS])\][^\n]*\n(?:%[^\n]*\n)*@\w+\{([^,]+),",
                         io.open(REFS, encoding="utf-8").read(), re.M):
        keys[int(m.group(1))] = m.group(3)

    rows = []
    for fn in sorted(os.listdir(NOTES)):
        m = re.match(r"^(\d+)_", fn)
        if not fn.endswith(".md") or not m:
            continue
        t = io.open(os.path.join(NOTES, fn), encoding="utf-8", errors="replace").read(4000)
        g = lambda k: (re.search(rf"^{k}:\s*\"?([^\"\n]*)\"?\s*$", t, re.M) or [None, ""])[1].strip()
        cat = g("category")
        if cat not in ("P", "S"):
            continue
        n = int(m.group(1))
        title = re.split(r"[:(]", g("title"))[0].strip() or g("title")
        rows.append(dict(n=n, cat=cat, key=keys.get(n),
                         title=esc(title[:58]), year=g("year"),
                         venue=esc(short_venue(g("venue"))),
                         score=g("quality_score")))
    prim = sorted([r for r in rows if r["cat"] == "P"], key=lambda r: (-int(r["year"] or 0), r["title"].lower()))
    sec  = sorted([r for r in rows if r["cat"] == "S"], key=lambda r: (-int(r["year"] or 0), r["title"].lower()))

    def block(rs, caption, label):
        out = [r"\begin{longtable}{@{}p{6.3cm} c p{3.5cm} c c@{}}",
               f"\\caption{{{caption}}}\\label{{{label}}}\\\\",
               r"\hline",
               r"\textbf{Study} & \textbf{Year} & \textbf{Venue} & \textbf{Appraisal} & \textbf{Ref.} \\",
               r"\hline", r"\endfirsthead",
               r"\multicolumn{5}{@{}l}{\small\textit{\tablename~\thetable{} continued from the previous page}}\\",
               r"\hline",
               r"\textbf{Study} & \textbf{Year} & \textbf{Venue} & \textbf{Appraisal} & \textbf{Ref.} \\",
               r"\hline", r"\endhead",
               r"\hline",
               r"\multicolumn{5}{@{}r}{\small\textit{continued on the next page}}\\",
               r"\endfoot", r"\hline", r"\endlastfoot"]
        for r in rs:
            cite = f"\\cite{{{r['key']}}}" if r["key"] else "---"
            out.append(f"{r['title']} & {r['year']} & {r['venue']} & {r['score']} & {cite} \\\\")
        out.append(r"\end{longtable}")
        return "\n".join(out)

    doc = f"""% =======================================================================
% GENERATED by scripts/screening/make_appendix.py -- do not edit by hand.
% Regenerate after any change to the corpus:
%     python3 scripts/screening/make_appendix.py
% Every included study is cited here, so the appendix guarantees that the
% bibliography enumerates the corpus even where a study is not discussed
% in the body of the review.
% =======================================================================
\\section{{Included Studies}}
\\label{{app:included}}

The {len(rows)} reports included after full-text assessment are listed below, {len(prim)} in the
primary stratum and {len(sec)} in the secondary. \\textit{{Appraisal}} is the overall judgement of the
evidence each study delivers, on the five-point scale described in
Section~\\ref{{subsec:quality}}; the evaluative criteria of
Section~\\ref{{sec:evidence_quality}} apply to the primary stratum only, since a survey or
position paper has no evaluation of its own to appraise. Venues are given in short form.

\\subsection{{Primary Stratum}}

{block(prim, f"Included primary studies ($n = {len(prim)}$), most recent first.", "app:tab_primary")}

\\subsection{{Secondary Stratum}}

{block(sec, f"Included secondary reports ($n = {len(sec)}$), most recent first.", "app:tab_secondary")}
"""
    io.open(OUT, "w", encoding="utf-8").write(doc)
    missing = [r["n"] for r in rows if not r["key"]]
    print(f"wrote {OUT}: {len(rows)} reports ({len(prim)} primary, {len(sec)} secondary)")
    print(f"  without a bibliography key: {missing or 'none'}")


if __name__ == "__main__":
    main()
