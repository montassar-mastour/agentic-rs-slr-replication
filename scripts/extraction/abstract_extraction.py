"""Abstract-level structural extraction for the included corpus.

Input : Data/prisma/paper1_included_final.csv (post-audit corpus)
Output: Data/extraction/paper1_abstract_extraction.csv  (per-study flags)
        Data/extraction/paper1_extraction_summary.csv   (counts per category)

Scope: this classifies TITLE + ABSTRACT text only. It is reliable for
structural axes (architecture, technique, capability, interaction mode,
domain) and deliberately does NOT attempt datasets, metrics, or baselines,
which abstracts report too inconsistently to classify honestly.
"""
import re
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "Data/prisma/paper1_included_final.csv"
OUT = ROOT / "Data/extraction"
OUT.mkdir(parents=True, exist_ok=True)

# --- pattern sets -------------------------------------------------------
# Word-boundary anchored. Patterns were tuned against sampled abstracts to
# remove false positives from substrings such as "employed", "investigate",
# and "databank".

ARCHITECTURE = {
    "Multi-agent": r"\bmulti[- ]?agents?\b|\bmultiple agents\b|\bagent collaborat|"
                   r"\bcollaborative agents\b|\bagents collaborate\b|\bteam of agents\b|"
                   r"\bagent[- ]to[- ]agent\b",
    "Single-agent": r"\bsingle[- ]?agent\b",
}

TECHNIQUE = {
    "LLM": r"\bllms?\b|\blarge language models?\b|\bgpt[-0-9]?\b|\bllama\b|\bmistral\b|"
           r"\bqwen\b|\bgemini\b|\bfoundation models?\b",
    "RAG / retrieval": r"\bretrieval[- ]augmented\b|\brag\b|\bvector (?:store|database)\b|"
                       r"\bknowledge retriev",
    "Reinforcement learning": r"\breinforcement learning\b|\bpolicy gradient\b|\bq[- ]learning\b|"
                              r"\bbandits?\b|\bmdps?\b|\bpomdps?\b|\breward (?:function|model|signal)\b",
    "Other generative": r"\bgenerative ai\b|\bgenerative models?\b|\bdiffusion models?\b|\bvae\b|\bgans?\b",
}

CAPABILITY = {
    "Reasoning": r"\breasoning\b|\bchain[- ]of[- ]thought\b|\bcot\b|\bself[- ]reflect",
    "Planning": r"\bplanning\b|\bplanner\b|\bplan generation\b|\btask decomposition\b|\bsubgoals?\b",
    "Memory": r"\bmemory\b|\bmemories\b",
    # Genuine agentic tool usage. Verb-anchored so that "generative AI tools"
    # and "software tools" (products, not agent actions) are not counted.
    "Tool use": r"\btool[- ](?:use|using|augmented|calling|invocation|interaction)\b|"
                r"\bfunction[- ]calling\b|\breact[- ]style\b|\bapi calls?\b|"
                r"(?:using|use of|uses|utilis\w+|utiliz\w+|invok\w+|call\w+|"
                r"interact\w* with|access\w*|leverag\w+|equipped with)\s+"
                r"(?:a\s+|the\s+|various\s+|external\s+|multiple\s+|specialised\s+|specialized\s+)*tools?\b",
}

INTERACTION = {
    "Conversational / interactive": r"\bconversational\b|\bdialogue\b|\bdialog\b|\bmulti[- ]turn\b|"
                                    r"\binteractive recommend|\bchat[- ]?bot\b|\buser feedback loop\b",
}

EXPLAINABILITY = {
    "Explainability": r"\bexplainab|\bexplanations?\b|\binterpretab|\btransparen|\bxai\b",
}

DOMAIN = {
    "E-commerce / retail": r"\be[- ]?commerce\b|\bonline shopping\b|\bproduct recommend|\bretail\b|"
                           r"\bshopping\b|\bmarketplace\b",
    "Entertainment / media": r"\bmovies?\b|\bfilms?\b|\bmusic\b|\bsongs?\b|\bvideo recommend|"
                             r"\bstreaming\b|\bnews recommend",
    "Health / medical": r"\bhealth[- ]?care\b|\bmedical\b|\bclinical\b|\bpatients?\b|\bdiagnos|"
                        r"\bdrugs?\b|\bhealth insurance\b|\bnutrition\b",
    "Finance": r"\bfinancial\b|\bfinance\b|\bstock market\b|\binvestment portfolio\b|\bbanking\b|"
               r"\bfintech\b|\bcredit\b|\btrading\b",
    "Tourism / travel": r"\btourism\b|\btravel\b|\bpoints?[- ]of[- ]interest\b|\bpoi\b|\bitinerar|"
                        r"\bhotels?\b|\bdestinations?\b",
    "Education": r"\beducation|\be[- ]?learning\b|\bcourse recommend|\bstudents?\b|\bmooc\b|"
                 r"\bcurriculum\b|\blearning path",
    "Scientific / research": r"\bscientific data\b|\bresearch papers?\b|\bcitations?\b|"
                             r"\bliterature recommend|\bscholarly\b",
    "Urban / mobility": r"\burban\b|\bcity\b|\bcities\b|\broute choice\b|\btransportation\b|"
                        r"\btraffic\b|\bmobility\b|\breal estate\b",
    "Food / recipe": r"\bfood\b|\brecipes?\b|\brestaurants?\b|\bmeals?\b",
    "Employment / HR": r"\bjob recommend|\bcareer\b|\brecruit|\bresumes?\b|\bhiring\b|\btalent\b",
    "Fashion": r"\bfashion\b|\bclothing\b|\bapparel\b|\boutfits?\b",
    "Software / code": r"\bcode recommend|\bsoftware engineering\b|\bapi recommend|\bdeveloper",
    "Security": r"\bcyber ?security\b|\bintrusion\b|\bthreat detection\b|\bvulnerabilit",
    "Agriculture": r"\bagricultur|\bfarming\b|\bcrops?\b",
}

GROUPS = [
    ("architecture", ARCHITECTURE), ("technique", TECHNIQUE),
    ("capability", CAPABILITY), ("interaction", INTERACTION),
    ("explainability", EXPLAINABILITY), ("domain", DOMAIN),
]


def main():
    inc = pd.read_csv(SRC)
    text = (inc["Title"].astype(str) + " " + inc["Abstract"].astype(str)).str.lower()

    out = pd.DataFrame({
        "n": range(1, len(inc) + 1),
        "title": inc["Title"], "year": inc["Year"], "study_type": inc["study_type"],
        "source_db": inc["Source DB"], "type": inc["Type"], "doi": inc["DOI"],
    })

    for gname, group in GROUPS:
        for label, pat in group.items():
            out[f"{gname}__{label}"] = text.str.contains(pat, regex=True).astype(int)

    # architecture resolved to one value per study
    def arch(r):
        if r["architecture__Multi-agent"]:
            return "Multi-agent"
        if r["architecture__Single-agent"]:
            return "Single-agent"
        return "Not specified in abstract"
    out["architecture_resolved"] = out.apply(arch, axis=1)

    dom_cols = [c for c in out.columns if c.startswith("domain__")]
    out["domain_count"] = out[dom_cols].sum(axis=1)
    out["domain_general"] = (out["domain_count"] == 0).astype(int)

    out.to_csv(OUT / "paper1_abstract_extraction.csv", index=False)

    prim = out[out.study_type == "primary"]
    rows = []
    n = len(prim)
    rows.append(("Architecture", "Multi-agent",
                 int((prim["architecture_resolved"] == "Multi-agent").sum())))
    rows.append(("Architecture", "Single-agent",
                 int((prim["architecture_resolved"] == "Single-agent").sum())))
    rows.append(("Architecture", "Not specified in abstract",
                 int((prim["architecture_resolved"] == "Not specified in abstract").sum())))
    for gname, group in GROUPS:
        if gname == "architecture":
            continue
        for label in group:
            rows.append((gname.capitalize(), label, int(prim[f"{gname}__{label}"].sum())))
    rows.append(("Domain", "No specific domain stated", int(prim["domain_general"].sum())))

    summ = pd.DataFrame(rows, columns=["dimension", "category", "n"])
    summ["pct"] = (summ["n"] / n * 100).round(1)
    summ.to_csv(OUT / "paper1_extraction_summary.csv", index=False)

    for dim in summ["dimension"].unique():
        print(f"\n=== {dim} (primary stratum, n = {n}) ===")
        s = summ[summ["dimension"] == dim].sort_values("n", ascending=False)
        for _, r in s.iterrows():
            print(f"  {r['category']:32s} {r['n']:4d}  {r['pct']:5.1f}%")


if __name__ == "__main__":
    main()
