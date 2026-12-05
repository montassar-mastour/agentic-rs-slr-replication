"""PRISMA 2020 flow diagram -> figures/prisma_flow.pdf/.png.

Two-column PRISMA 2020 layout (redrawn 16 Nov 2026): one column per query
(core and supplementary), each with its own removal and exclusion boxes, merging
at inclusion.

Every count is read from Data/prisma/paper1_prisma_numbers.csv, so the figure
cannot drift from the data. The figure replaces the former record-count and
exclusion-reason tables: exclusion reasons at both stages are listed in the
side boxes, tagged with the exclusion criteria (EC1-EC5) of Table 1. The chain is
checked for arithmetic closure before anything is drawn.

    python3 scripts/bibliometrics/make_prisma_flow.py
"""
import csv
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

SRC = "Data/prisma/paper1_prisma_numbers.csv"
OUT = "figures/prisma_flow.png"

rows = list(csv.DictReader(open(SRC, encoding="utf-8")))
def step(prefix, col="Count"):
    hits = [r for r in rows if r["Step"].startswith(prefix)]
    assert len(hits) == 1, f"expected one row starting {prefix!r}, got {len(hits)}"
    return int(hits[0][col])

src = {k: step(f"Records from {k}") for k in
       ["Scopus", "Web of Science", "IEEE Xplore", "OpenAlex", "Semantic Scholar", "arXiv"]}
identified = step("Total records identified")
no_abs = step("After removing records without abstract", "Removed")
dups = step("After deduplication", "Removed")
types = step("After removing non-research document types", "Removed")
year = step("After year filter", "Removed")
screened = step("After year filter")
kw_out = step("Candidates after automatic keyword screen", "Removed")
candidates = step("Candidates after automatic keyword screen")
ta_out = step("Retained at manual title/abstract review", "Removed")
audit_out = step("Taken to full text after the eligibility audit", "Removed")
sought = step("Taken to full text after the eligibility audit")
not_retrieved = step("Assessed at full text", "Removed")
assessed = step("Assessed at full text")
ft_out = step("Reports included in review", "Removed")
included = step("Reports included in review")
reasons = {r["Step"]: int(r["Removed"]) for r in rows
           if r["Stage"] == "Exclusion reason (full text)" and r["Step"] not in
           ("TOTAL", "Reports not retrieved")}
ta_reasons = {r["Step"]: int(r["Removed"]) for r in rows
              if r["Stage"] == "Exclusion reason (title/abstract)" and r["Step"] != "TOTAL"}

# Supplementary reinforcement-learning search on all six sources (Nov–Dec 2026).
sup_src = {k: step(f"Supplementary records from {k}") for k in
           ["Scopus", "Web of Science", "IEEE Xplore", "OpenAlex", "Semantic Scholar", "arXiv"]}
sup_identified = step("Supplementary records identified")
sup_clean = step("Supplementary records after cleaning")
sup_seen = step("Supplementary records already screened in main search")
sup_new = step("Supplementary new records screened")
sup_cand = step("Supplementary candidates after automatic keyword screen")
sup_ft = step("Supplementary reports assessed at full text")
sup_ft_out = step("Supplementary reports included", "Removed")
sup_inc = step("Supplementary reports included")
sup_reasons = [(r["Note"], r["Step"], int(r["Removed"])) for r in rows
               if r["Stage"] == "Exclusion reason (supplementary full text)"]
SUP_LABELS = {"not_recommender": "Not recommendation", "not_agentic": "Not agentic",
              "wrong_document_type": "Document type"}
N_SEC_REPORTS, N_SEC_STUDIES = 11, 10   # two secondary reports describe one study
sup_noabs = step("Supplementary removed: no abstract", "Removed")
sup_dups = step("Supplementary removed: duplicates", "Removed")
sup_types = step("Supplementary removed: non-research document types", "Removed")
sup_window = step("Supplementary removed: outside window", "Removed")
sup_nr = step("Supplementary reports not retrieved", "Removed")
sup_ta = [(r["Note"], r["Step"], int(r["Removed"])) for r in rows
          if r["Stage"] == "Exclusion reason (supplementary title/abstract)"]
SUP_TA_LABELS = {"not_recommender": "Not a recommender system", "off_topic": "Off-topic domain",
                 "not_agentic": "Not agentic", "editorial": "Editorial or call for papers",
                 "duplicate": "Duplicate record"}

# Display label and exclusion criterion (Table 1) for each recorded reason.
TA_LABELS = {
    "off_topic": ("EC1", "Off-topic domain"),
    "not_recommender": ("EC1", "Not a recommender system"),
    "not_fully_recommender": ("EC1", "Partial recommender"),
    "not_agentic": ("EC2", "Not agentic"),
    "editorial": ("EC3", "Editorial"),
    "tutorial": ("EC3", "Tutorial"),
    "not_primary_research": ("EC3", "Student project report"),
    "retracted": ("EC4", "Retracted"),
}
FT_LABELS = {
    "Not recommendation": ("EC1", "Not recommendation"),
    "Recommends agents, not items": ("EC1", "Recommends agents, not items"),
    "Not agentic": ("EC2", "Not agentic"),
    "Wrong document type": ("EC3", "Document type"),
}

# Arithmetic closure: every box must follow from the one above it.
assert sum(src.values()) == identified
assert identified - no_abs - dups - types - year == screened
assert screened - kw_out == candidates
assert candidates - ta_out - audit_out == sought
assert sought - not_retrieved == assessed
assert assessed - ft_out == included
assert sum(reasons.values()) == ft_out
assert sum(ta_reasons.values()) == ta_out + audit_out
assert set(ta_reasons) <= set(TA_LABELS), set(ta_reasons) - set(TA_LABELS)
assert sum(sup_src.values()) == sup_identified
assert sup_clean - sup_seen == sup_new
assert sum(n for _, _, n in sup_reasons) == sup_ft_out
assert sup_identified - sup_noabs - sup_dups - sup_types - sup_window == sup_clean
assert sup_cand - sup_ft == sum(n for _, _, n in sup_ta)
assert sup_ft - sup_nr - sup_ft_out == sup_inc
total_reports = included + sup_inc
total_studies = included - 1 + sup_inc - 1   # companions: records 12/15 (secondary), 125/204 (primary)
primary = total_reports - N_SEC_REPORTS

def reason_lines(items):
    """'EC1  Label (n = k)' lines, ordered by criterion then count."""
    items = sorted(items, key=lambda t: (t[0], -t[2]))
    return "\n".join(f"{ec}  {label} (n = {n})" for ec, label, n in items)

BLUE, BLUE_BG = "#0B4F51", "#E6F3F2"
RED, RED_BG = "#9A5F0F", "#FBF1E2"
GREEN, GREEN_BG = "#2F6B2B", "#E9F2E6"
GREY = "#444444"

plt.rcParams["pdf.fonttype"] = 42   # TrueType, not Type 3 (journal PDF checks)
# Latin Modern Roman, the manuscript's body font (lmodern), as in figstyle.py
from matplotlib import font_manager
for _f in ("lmroman10-regular.otf", "lmroman10-bold.otf", "lmroman10-italic.otf"):
    _p = "/usr/share/texmf/fonts/opentype/public/lm/" + _f
    if os.path.exists(_p):
        font_manager.fontManager.addfont(_p)
plt.rcParams["font.family"] = "serif"
plt.rcParams["font.serif"] = ["Latin Modern Roman", "Nimbus Roman", "Liberation Serif", "DejaVu Serif"]
fig, ax = plt.subplots(figsize=(13.0, 11.2), dpi=220)
ax.set_xlim(0, 130); ax.set_ylim(0, 112); ax.axis("off")
fmt = lambda n: f"{n:,}"

def box(x, y, w, h, text, kind="main", bold_first=False, align="center", size=10.5):
    fc, ec = {"main": (BLUE_BG, BLUE), "out": (RED_BG, RED), "inc": (GREEN_BG, GREEN),
              "head": ("#D6ECEB", BLUE)}[kind]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=0.6",
                                fc=fc, ec=ec, lw=1.1))
    lines = text.split("\n")
    tx = x + w / 2 if align == "center" else x + 1.2
    if bold_first:
        ax.text(tx, y + h - 1.6, lines[0], ha=align, va="top", fontsize=size, fontweight="bold", color=ec)
        if len(lines) > 1:
            ax.text(tx, y + h - 4.4, "\n".join(lines[1:]), ha=align, va="top", fontsize=size - 1.2,
                    color="#222222", linespacing=1.4)
    else:
        ax.text(tx, y + h / 2, text, ha=align, va="center", fontsize=size, color="#222222",
                linespacing=1.35)

def arrow(x0, y0, x1, y1, col=GREY):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", color=col, lw=1.2))

def reason_text(items, labels):
    items = sorted(items, key=lambda t: (t[0] or "EC9", -t[2]))
    return "\n".join(f"{(ec + '  ') if ec else ''}{labels[k]} ({n})" for ec, k, n in items)

# phase bars
for label, col, (y0, y1) in [("Identification", "#0B4F51", (82, 104)), ("Screening", "#0F7C7E", (16, 80)),
                             ("Included", "#3F8F3A", (1.5, 11))]:
    ax.add_patch(plt.Rectangle((0.5, y0), 3.2, y1 - y0, color=col))
    ax.text(2.1, (y0 + y1) / 2, label, rotation=90, ha="center", va="center", fontsize=11,
            fontweight="bold", color="white")

# column geometry: A = core query, B = supplementary query
AM, AE, BM, BE, MW, EW = 5.5, 33.5, 68.5, 96.5, 25, 32
cA, cB = AM + MW / 2, BM + MW / 2
box(AM, 106, MW + 3 + EW, 4.5, "Core query: agentic and language-model vocabulary", "head", size=11)
box(BM, 106, MW + 3 + EW, 4.5, "Supplementary query: reinforcement-learning vocabulary", "head", size=11)

# --- identification
box(AM, 82, MW, 22, f"Records identified\n(n = {fmt(identified)})\n\n" + "\n".join(f"{k} ({fmt(v)})" for k, v in src.items()), bold_first=True)
box(AE, 82, EW, 22, "Removed before screening\n" + f"No abstract ({no_abs})\nDuplicates ({dups})\nNon-research document types ({types})\nOutside 2021–2026 ({year})", "out", bold_first=True, align="left")
box(BM, 82, MW, 22, f"Records identified\n(n = {fmt(sup_identified)})\n\n" + "\n".join(f"{k} ({fmt(v)})" for k, v in sup_src.items()), bold_first=True)
box(BE, 82, EW, 22, "Removed before screening\n" + f"No abstract ({sup_noabs})\nDuplicates ({fmt(sup_dups)})\nNon-research document types ({sup_types})\nOutside 2021–2026 ({sup_window})\nAlready screened via core query ({sup_seen})", "out", bold_first=True, align="left")
for m, e in ((AM, AE), (BM, BE)):
    arrow(m + MW, 93, e, 93, RED)

# --- screening rows: (y, height, A text, A excl, B text, B excl, excl height)
ta_items = [(TA_LABELS[k][0], k, v) for k, v in ta_reasons.items()]
ta_lab = {k: TA_LABELS[k][1] for k in ta_reasons}
ft_items = [(FT_LABELS[k.split(" - ")[0]][0], k, v) for k, v in reasons.items()]
ft_lab = {k: FT_LABELS[k.split(" - ")[0]][1] for k in reasons}
stages = [
    (70, 7, f"Records screened\n(n = {fmt(screened)})", f"Excluded by keyword rule ({fmt(kw_out)})",
            f"Records screened\n(n = {fmt(sup_new)})", f"Excluded by keyword rule ({fmt(sup_new - sup_cand)})", 7),
    (51, 7, f"Titles and abstracts assessed\n(n = {candidates})",
            f"Excluded ({ta_out + audit_out})\n" + reason_text(ta_items, ta_lab),
            f"Titles and abstracts assessed\n(n = {sup_cand})",
            f"Excluded ({sup_cand - sup_ft})\n" + reason_text(sup_ta, SUP_TA_LABELS), 22),
    (35, 7, f"Reports sought for retrieval\n(n = {sought})", f"Not retrieved ({not_retrieved})",
            f"Reports sought for retrieval\n(n = {sup_ft})", f"Not retrieved ({sup_nr})", 7),
    (18, 7, f"Reports assessed for eligibility\n(n = {assessed})",
            f"Excluded ({ft_out})\n" + reason_text(ft_items, ft_lab),
            f"Reports assessed for eligibility\n(n = {sup_ft - sup_nr})",
            f"Excluded ({sup_ft_out})\n" + reason_text([(ec, k, n) for ec, k, n in sup_reasons], SUP_LABELS), 13),
]
prev = 82
for y, h, ta, te, tb, tbe, eh in stages:
    for m, e, t, tx in ((AM, AE, ta, te), (BM, BE, tb, tbe)):
        box(m, y, MW, h, t, bold_first=False)
        ey = y + h / 2 - eh / 2
        box(e, ey, EW, eh, tx, "out", bold_first="\n" in tx, align="left",
            size=10.5 if "\n" in tx else 10)
        arrow(m + MW, y + h / 2, e, y + h / 2, RED)
        arrow(m + MW / 2, prev, m + MW / 2, y + h)
    prev = y

# --- inclusion, merging both columns
box(AM, 1.5, BE + EW - AM, 9.5,
    f"Studies included in review (n = {total_studies}; {total_reports} reports)\n"
    f"core query {included} reports · supplementary query {sup_inc} reports · "
    f"{primary} primary, {N_SEC_REPORTS} secondary", "inc", bold_first=True, size=12.5)
arrow(cA, 18, cA, 11.2, GREEN); arrow(cB, 18, cB, 11.2, GREEN)

fig.savefig(OUT, bbox_inches="tight", facecolor="white")
fig.savefig(OUT.replace(".png", ".pdf"), bbox_inches="tight", facecolor="white")
print(f"wrote {OUT}: core {identified} -> {screened} -> {candidates} -> {sought} -> {assessed} -> {included}; "
      f"supplementary {sup_identified} -> {sup_new} -> {sup_cand} -> {sup_ft} -> {sup_inc}; total {total_reports}")
