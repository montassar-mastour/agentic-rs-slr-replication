"""Generate the full-text quality-appraisal workbook for the included corpus.

Output: Data/quality/paper1_quality_assessment.xlsx

The workbook is pre-populated to make scoring a verification task rather than
a blank-grid task:

  * a resolvable link per study (arXiv abstract page, or doi.org);
  * a provisional score of 1 where the abstract carries positive evidence for
    a criterion, left blank where it does not;
  * the matched evidence string, so a provisional score can be confirmed at a
    glance;
  * self-computing total and High/Medium/Low band.

Positive evidence is treated as reliable; ABSENCE IS NOT. A blank cell means
"not determinable from the abstract", never "criterion not met" — those cells
are the ones that genuinely require the full text. Provisional scores remain
the reviewer's to confirm or override.

Scoring: 1 = satisfied, 0.5 = partial, 0 = not satisfied (max 5).
"""
import re
import pandas as pd
from pathlib import Path
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "Data/prisma/paper1_included_final.csv"
OUT = ROOT / "Data/quality"
OUT.mkdir(parents=True, exist_ok=True)
DEST = OUT / "paper1_quality_assessment.xlsx"

CRITERIA = [
    ("QA1_objective", "Are the research objective and method clearly stated?",
     r"\bwe (?:propose|present|introduce|develop|design|study|investigate)\b|"
     r"\bthis (?:paper|study|work|article) (?:proposes|presents|introduces|investigates|examines)\b|"
     r"\bthe (?:aim|objective|goal) of this\b"),
    ("QA2_evaluation", "Is there an empirical or experimental evaluation?",
     r"\bexperiments?\b|\bwe evaluat\w+|\bevaluation (?:on|of|shows)|"
     r"\bresults (?:show|demonstrate|indicate|suggest)\b|\bbenchmark\w*\b|"
     r"\bcase stud\w+|\buser stud\w+|\bablation\b"),
    ("QA3_dataset", "Is a public or clearly described dataset used?",
     r"\bmovielens\b|\bamazon\b|\byelp\b|\bsteam\b|\bgoodreads\b|\blast\.?fm\b|"
     r"\bnetflix\b|\bcriteo\b|\btaobao\b|\btmall\b|\bml-1m\b|\bml-20m\b|"
     r"\bdatasets?\b|\breal[- ]world data\b"),
    ("QA4_metrics", "Are appropriate evaluation metrics reported?",
     r"\bndcg\b|\brecall@\d*|\bhit rate\b|\bhr@\d*|\bmrr\b|\bprecision@\d*|"
     r"\bauc\b|\bf1[- ]?score\b|\bf1\b|\bmap@\d*|\brmse\b|\bmae\b|\bmape\b|"
     r"\baccuracy of\b|\bperplexity\b"),
    ("QA5_reproducibility", "Is code, model, or sufficient implementation detail available?",
     r"github|open[- ]?sourc\w+|code (?:is |are )?(?:publicly )?available|"
     r"\bwe release\b|\bhugging ?face\b|zenodo|\bpublicly available\b"),
]

GREEN = PatternFill("solid", fgColor="D9EAD3")   # provisional score present
AMBER = PatternFill("solid", fgColor="FFF2CC")   # needs full text
HEAD = PatternFill("solid", fgColor="EFEFEF")


def link_for(doi, title):
    d = "" if pd.isna(doi) else str(doi).strip()
    if not d or d.lower() == "nan":
        q = re.sub(r"\s+", "+", str(title)[:120])
        return f"https://scholar.google.com/scholar?q={q}"
    m = re.search(r"10\.48550/arxiv\.(.+)$", d, re.I)
    if m:
        return f"https://arxiv.org/abs/{m.group(1)}"
    return f"https://doi.org/{d}"


def snippet(text, pat, width=34):
    m = re.search(pat, text, re.I)
    if not m:
        return ""
    s, e = max(0, m.start() - 8), min(len(text), m.end() + width)
    return "..." + re.sub(r"\s+", " ", text[s:e]).strip() + "..."


def main():
    inc = pd.read_csv(SRC)
    blob = (inc["Title"].astype(str) + " " + inc["Abstract"].astype(str))

    rows = []
    for i, r in inc.iterrows():
        text = blob[i]
        row = {
            "n": i + 1, "Title": r["Title"], "Year": r["Year"],
            "Type": r["Type"], "Source": r["Source DB"],
            "Link": link_for(r.get("DOI"), r["Title"]),
        }
        ev = []
        for col, _, pat in CRITERIA:
            hit = bool(re.search(pat, text, re.I))
            row[col] = 1 if hit else ""
            if hit:
                ev.append(f"{col.split('_')[0]}: {snippet(text, pat)}")
        row["Evidence from abstract"] = "  |  ".join(ev)
        row["Notes"] = ""
        rows.append(row)

    df = pd.DataFrame(rows)
    order = (["n", "Title", "Year", "Type", "Source", "Link"]
             + [c for c, _, _ in CRITERIA]
             + ["QA_total", "QA_band", "Evidence from abstract", "Notes"])
    df["QA_total"] = ""
    df["QA_band"] = ""
    df = df[order]

    guide = pd.DataFrame({"Full-text quality appraisal — Agentic Recommender Systems": [
        "",
        "HOW THIS SHEET IS PRE-FILLED",
        "  A score of 1 is entered where the ABSTRACT carries positive evidence for a",
        "  criterion. The matched text is shown in 'Evidence from abstract' so you can",
        "  confirm it in one glance.",
        "",
        "  A BLANK cell means 'not determinable from the abstract'. It does NOT mean the",
        "  criterion is unmet. Blank cells are shaded amber and are the ones that need the",
        "  full text. Green cells are provisional and remain yours to override.",
        "",
        "SCORING",
        "  1    = criterion fully satisfied",
        "  0.5  = partially satisfied",
        "  0    = not satisfied",
        "  QA_total and QA_band compute themselves once all five cells are filled.",
        "  Bands: High >= 4, Medium 2.5-3.9, Low < 2.5.",
        "",
        "SUGGESTED ORDER OF WORK",
        "  1. QA4 (metrics) and QA5 (reproducibility) are the least visible in abstracts",
        "     and drive the most variance in the final score. Do these first.",
        "  2. The 21 arXiv preprints have free full text — the Link column opens the",
        "     abstract page directly. Clear these fastest.",
        "  3. QA1 and QA2 are the most reliable pre-fills; skim to confirm rather than",
        "     re-read.",
        "",
        "CRITERIA",
    ] + [f"  {c}: {q}" for c, q, _ in CRITERIA] + [
        "",
        "BEFORE RETURNING THE FILE",
        "  Record who performed the appraisal and whether it was done independently of",
        "  the screening stage — PRISMA item 11 requires this.",
        "",
        "  Section 2.4 of the manuscript will then be written from this file: count per",
        "  criterion, band distribution, and band against publication type.",
    ]})

    with pd.ExcelWriter(DEST, engine="openpyxl") as w:
        guide.to_excel(w, sheet_name="How to use", index=False)
        df.to_excel(w, sheet_name="Quality", index=False)
        gs, ws = w.sheets["How to use"], w.sheets["Quality"]
        gs.column_dimensions["A"].width = 92
        gs["A1"].font = Font(bold=True, size=12)

        widths = {"A": 5, "B": 60, "C": 7, "D": 15, "E": 16, "F": 34,
                  "L": 10, "M": 10, "N": 80, "O": 26}
        for col, wd in widths.items():
            ws.column_dimensions[col].width = wd
        for i in range(len(CRITERIA)):
            ws.column_dimensions[get_column_letter(7 + i)].width = 13

        for c in ws[1]:
            c.font, c.fill = Font(bold=True), HEAD
            c.alignment = Alignment(wrap_text=True, vertical="center")

        dv = DataValidation(type="list", formula1='"0,0.5,1"', allow_blank=True)
        ws.add_data_validation(dv)

        for r in range(2, len(df) + 2):
            ws[f"F{r}"].hyperlink = ws[f"F{r}"].value
            ws[f"F{r}"].font = Font(color="0563C1", underline="single")
            for i in range(len(CRITERIA)):
                cell = ws[f"{get_column_letter(7 + i)}{r}"]
                cell.fill = GREEN if cell.value == 1 else AMBER
                cell.alignment = Alignment(horizontal="center")
                dv.add(cell)
            ws[f"L{r}"] = f'=IF(COUNT(G{r}:K{r})=5,SUM(G{r}:K{r}),"")'
            ws[f"M{r}"] = (f'=IF(L{r}="","",IF(L{r}>=4,"High",'
                           f'IF(L{r}>=2.5,"Medium","Low")))')
            ws[f"N{r}"].alignment = Alignment(wrap_text=True, vertical="top")
            ws[f"B{r}"].alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "G2"
        ws.auto_filter.ref = f"A1:O{len(df) + 1}"

    filled = {c: int((df[c] == 1).sum()) for c, _, _ in CRITERIA}
    total_cells = len(df) * len(CRITERIA)
    done = sum(filled.values())
    print(f"written {DEST.relative_to(ROOT)} — {len(df)} studies\n")
    for c, n in filled.items():
        print(f"  {c:22s} pre-filled {n:3d}/{len(df)}   to check: {len(df)-n:3d}")
    print(f"\n  {done}/{total_cells} cells pre-filled ({done/total_cells:.0%}); "
          f"{total_cells-done} need the full text")


if __name__ == "__main__":
    main()
