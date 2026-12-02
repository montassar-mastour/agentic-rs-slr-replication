"""Per-paper synthesis sheets for the taxonomy work.

Writes one markdown file per included study, routed into three folders:

  Data/synthesis/taxonomy/       studies that belong in the technical taxonomy
  Data/synthesis/out_of_scope/   flagged studies, each with the reason recorded
  Data/synthesis/secondary/      surveys, reviews, conceptual and position papers

Provenance of each field is stated in the sheet itself, because the fields come
from different sources and carry different reliability:

  * metadata, abstract        - bibliographic record
  * problem / contribution    - EXTRACTIVE from the abstract (sentence
                                selection, not paraphrase), so the wording is
                                the authors' own
  * architecture / technique  - abstract-level pattern matching
  * evaluation, quality       - full-text reading (Data/quality/manual/scores.csv)
"""
import re
from pathlib import Path

import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harvest_frontmatter import NOTES, categories, read_frontmatter  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
INC = ROOT / "Data/prisma/paper1_included_final.csv"
EXT = ROOT / "Data/extraction/paper1_abstract_extraction.csv"
QA = ROOT / "Data/quality/manual/scores.csv"
OUT = ROOT / "Data/synthesis"

# Studies flagged during the full-text read as not belonging in the taxonomy.
OUT_OF_SCOPE = {
    45: ("Not user-item recommendation", "Autonomous cloud infrastructure monitoring and self-healing; a Recommendation Agent is one of seven, and the recommended objects are remediation actions."),
    55: ("Not user-item recommendation", "Petroleum well log re-assessment; 'potential layer recommendation' refers to geological interpretation, not items suggested to users."),
    58: ("Not user-item recommendation", "Chemical reaction condition selection (catalyst, solvent, reagent). 'Recommendation' denotes parameter choice for a reaction."),
    59: ("Clinical decision support", "Oncology MDT treatment planning. Section 2.3.2 names clinical decision support explicitly as outside the review's scope."),
    62: ("Not user-item recommendation", "Electrocatalyst design for nitrogen reduction; the system recommends catalyst compositions and experimental conditions."),
    63: ("Not a recommender system", "GPU/NPU kernel synthesis. 'Recommendation systems' appears once, as an example workload requiring fast kernels."),
    65: ("Clinical decision support", "Sepsis antibiotic therapy from a single MIMIC-IV vignette; also a Case Report rather than a full study."),
    68: ("Domain named as out of scope", "EV charging station recommendation. Table 2.1 gives 'EV charging' as its worked example of recommendation vocabulary in an unrelated domain."),
    75: ("Clinical decision support", "Disease prediction and treatment recommendation; same exclusion ground as n=59 and n=65."),
    76: ("Not user-item recommendation", "Recommends dependency links between code changes in OpenStack CI/CD; the 'users' are the changes themselves."),
    81: ("Agents are not the recommender", "Agent-based economic simulation of providers and customers on a platform; the agents are market participants, the recommender is a conventional CF algorithm under study."),
    82: ("Domain named as out of scope", "EV charging station recommendation; same ground as n=68, and shares authors and metric definitions with it."),
    83: ("Not user-item recommendation", "Recommends motor actions in a two-player shepherding task; a psychology experiment on human-agent decision congruence."),
    91: ("Recommends agents, not items", "Selects which agent should execute a task from a registry. The recommendation target is a tool/agent, not an item for a user."),
    27: ("Not a research paper", "Workshop proposal: 'We invite contributions...', topics of interest, organising committee biographies."),
    30: ("Research proposal", "Doctoral-consortium plan: 'This PhD will follow...', 'we aim to develop'. Describes work not yet carried out."),
    38: ("Research proposal", "Doctoral-consortium paper with 'Results and contributions to date' and 'Next steps'; the contribution is a plan."),
    41: ("No usable full text", "Retrieval returned the ACM Digital Library page wrapper (navigation and reference list) rather than the article body. Cannot be characterised."),
}

PROBLEM_CUES = re.compile(
    r"\b(however|yet\b|but\b|challenge|limitation|struggle|fail(?:s|ed)?\b|lack|"
    r"remain(?:s)?\b|difficult|bottleneck|overlook|neglect|insufficient|"
    r"unexplored|gap\b|suffer)", re.I)
CONTRIB_CUES = re.compile(
    r"\b(we propose|we introduce|we present|we develop|we design|we build|"
    r"this paper (?:proposes|presents|introduces)|in this (?:paper|work|study)|"
    r"our (?:approach|framework|method|contribution)|to address|to this end)", re.I)
RESULT_CUES = re.compile(
    r"\b(experiments?|results?|evaluat\w+|achiev\w+|outperform\w*|improv\w+|"
    r"demonstrat\w+|show(?:s|ed)?\b)", re.I)


def sentences(text):
    text = re.sub(r"\s+", " ", str(text)).strip()
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z(])", text) if len(s.strip()) > 25]


def pick(sents, cue, limit=3):
    return [s for s in sents if cue.search(s)][:limit]


def flags(row, prefix, labels=None):
    out = []
    for c in row.index:
        if c.startswith(prefix) and row[c] == 1:
            out.append(c.split("__", 1)[1])
    return out


def slug(title, n):
    t = re.sub(r"[^A-Za-z0-9 ]", "", str(title)).strip().lower()
    return f"{n:03d}_" + "-".join(t.split()[:7])


def sheet(n, r, ext, qa, stratum, flag=None):
    ss = sentences(r["Abstract"])
    problem = pick(ss, PROBLEM_CUES)
    contrib = pick(ss, CONTRIB_CUES)
    results = pick(ss, RESULT_CUES, 2)
    L = [f"# [{n}] {r['Title']}", ""]
    if flag:
        L += [f"> **NOT IN TAXONOMY — {flag[0]}**", ">", f"> {flag[1]}", ""]
    L += ["## Record", "",
          f"- **n** (corpus position): {n}",
          f"- **Year**: {r['Year']}   **Type**: {r['Type']}",
          f"- **Venue**: {r['Venue'] if pd.notna(r['Venue']) else '—'}",
          f"- **DOI**: {r['DOI'] if pd.notna(r['DOI']) else '—'}",
          f"- **Retrieved from**: {r['Source DB']}",
          f"- **Stratum**: {stratum}", ""]

    L += ["## Problem addressed", "",
          ("\n".join(f"- {s}" for s in problem) if problem
           else "_No explicit problem statement located in the abstract._"),
          "", "## Contribution", "",
          ("\n".join(f"- {s}" for s in contrib) if contrib
           else "_No explicit contribution statement located in the abstract._"),
          "", "_(Both sections are sentences selected verbatim from the abstract, not paraphrase.)_", ""]

    if ext is not None:
        arch = ext["architecture_resolved"]
        tech = flags(ext, "technique__") or ["—"]
        cap = flags(ext, "capability__") or ["none named in abstract"]
        inter = flags(ext, "interaction__") or ["—"]
        dom = flags(ext, "domain__") or ["no specific domain stated"]
        xai = "yes" if ext.get("explainability__Explainability", 0) == 1 else "no"
        L += ["## Structural classification", "",
              f"- **Architecture**: {arch}",
              f"- **Technique**: {', '.join(tech)}",
              f"- **Capabilities named**: {', '.join(cap)}",
              f"- **Interaction**: {', '.join(inter)}",
              f"- **Explainability addressed**: {xai}",
              f"- **Domain**: {', '.join(dom)}",
              "", "_(abstract-level pattern matching)_", ""]

    if qa is not None:
        def mark(v):
            return {1.0: "yes", 0.5: "partial", 0.0: "no"}.get(float(v), "—") if pd.notna(v) else "—"
        tot = sum(float(qa[c]) for c in ["QA2_evaluation", "QA3_dataset", "QA4_metrics", "QA5_code"]
                  if pd.notna(qa[c])) if pd.notna(qa["QA2_evaluation"]) else None
        band = ("High" if tot and tot >= 3.5 else "Medium" if tot and tot >= 2.5
                else "Low" if tot is not None else "—")
        L += ["## Evaluation and quality (from full text)", "",
              f"- **Empirical evaluation**: {mark(qa['QA2_evaluation'])}",
              f"- **Dataset described**: {mark(qa['QA3_dataset'])}",
              f"- **Metrics reported**: {mark(qa['QA4_metrics'])}",
              f"- **Code available**: {mark(qa['QA5_code'])}",
              f"- **Score**: {tot if tot is not None else '—'} / 4  (**{band}**)", "",
              "**What the full text shows:**", "", f"> {qa['note']}", ""]
    else:
        L += ["## Evaluation and quality (from full text)", "",
              "_Not appraised — no usable full text retrieved._", ""]

    L += ["## Abstract", "", re.sub(r"\s+", " ", str(r["Abstract"])).strip(), "",
          "## For the taxonomy", "",
          "- **Agent role** (recommender / assistant / simulator): _to assign_",
          "- **Coordination topology**: _to assign_",
          "- **Memory architecture**: _to assign_",
          "- **Learning paradigm**: _to assign_",
          "- **Notes**: ", ""]
    return "\n".join(L)


def main():
    inc = pd.read_csv(INC)
    ext = pd.read_csv(EXT).set_index("n")
    qa = pd.read_csv(QA).set_index("n")
    for sub in ("taxonomy", "out_of_scope", "secondary"):
        (OUT / sub).mkdir(parents=True, exist_ok=True)
        for f in (OUT / sub).glob("*.md"):
            f.unlink()

    # Routing follows each note's frontmatter `category` -- the authoritative record,
    # where scope decisions are kept (stage 7, 23 Sep 2026). OUT_OF_SCOPE above now
    # supplies only the reason text; it predates the full-text audit and, used for
    # routing, had drifted from the notes on 12 of 94 records.
    cats = categories()
    route = {"P": "taxonomy", "S": "secondary", "EXCLUDE": "out_of_scope",
             "NOT_RETRIEVED": "out_of_scope"}
    index = []
    for i, r in inc.iterrows():
        n = i + 1
        cat = cats.get(n, "")
        folder = route.get(cat, "out_of_scope")
        stratum = {"P": "primary", "S": "secondary"}.get(cat, "excluded")
        flag = OUT_OF_SCOPE.get(n) if folder == "out_of_scope" else None
        if folder == "out_of_scope" and not flag:
            fm = read_frontmatter(next(NOTES.glob(f"{n}_*.md"))) or {}
            why = str(fm.get("scope_decision") or fm.get("scope_flag") or "see note").strip()
            flag = ("Excluded (see note)", why)
        e = ext.loc[n] if n in ext.index else None
        q = qa.loc[n] if n in qa.index and pd.notna(qa.loc[n]["QA2_evaluation"]) else None
        (OUT / folder / f"{slug(r['Title'], n)}.md").write_text(sheet(n, r, e, q, stratum, flag))
        index.append({"n": n, "folder": folder, "title": r["Title"], "year": r["Year"],
                      "type": r["Type"], "stratum": stratum,
                      "reason": flag[0] if flag else ""})

    idx = pd.DataFrame(index)
    idx.to_csv(OUT / "_index.csv", index=False)
    print(idx.folder.value_counts().to_string())
    print(f"\ntotal {len(idx)} sheets -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
