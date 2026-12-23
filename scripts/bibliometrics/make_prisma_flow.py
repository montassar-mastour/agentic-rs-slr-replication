"""PRISMA 2020 flow diagram -> figures/prisma_flow.pdf/.png.

One column: the search is reported as one search with two agency blocks (agentic,
reinforcement learning), merged before deduplication (see
scripts/preprocessing/rebuild_prisma_december.py). Every count is read from
Data/prisma/paper1_prisma_numbers.csv, so the figure cannot drift from the data;
exclusion reasons at both stages are listed in the side boxes, tagged with the
exclusion criteria (EC1-EC5) of Table 1. The chain is checked for arithmetic
closure before anything is drawn.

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


def step(name, col="Count"):
    hits = [r for r in rows if r["Step"] == name]
    assert len(hits) == 1, f"expected one row {name!r}, got {len(hits)}"
    return int(hits[0][col])


SOURCES = ["Scopus", "Web of Science", "IEEE Xplore", "OpenAlex", "Semantic Scholar", "arXiv"]
src = {k: step(f"Records from {k}") for k in SOURCES}
identified = step("Total records identified")
no_abs = step("Removed: no abstract", "Removed")
dups = step("Removed: duplicates", "Removed")
types = step("Removed: non-research document types", "Removed")
window = step("Removed: outside window", "Removed")
screened = step("Records screened")
candidates = step("Candidates after automatic keyword screen")
kw_out = step("Candidates after automatic keyword screen", "Removed")
sought = step("Reports sought for retrieval")
ta_out = step("Reports sought for retrieval", "Removed")
not_retrieved = step("Reports not retrieved", "Removed")
assessed = step("Reports assessed for eligibility")
included = step("Reports included")
ft_out = step("Reports included", "Removed")
ta_reasons = {r["Step"]: int(r["Removed"]) for r in rows if r["Stage"] == "Exclusion reason (title/abstract)"}
ft_reasons = {r["Step"]: int(r["Removed"]) for r in rows if r["Stage"] == "Exclusion reason (report)"}

N_SEC = 17            # secondary reports
COMPANIONS = 5        # report pairs describing one study: 12/15, 125/204, 79/319, 399/401, 26/462
studies = included - COMPANIONS
primary = included - N_SEC

TA_LABELS = {
    "not_recommender": ("EC1", "Not a recommender system"),
    "off_topic": ("EC1", "Off-topic domain"),
    "not_fully_recommender": ("EC1", "Partial recommender"),
    "not_agentic": ("EC2", "Not agentic"),
    "editorial": ("EC3", "Editorial or call for papers"),
    "tutorial": ("EC3", "Tutorial"),
    "not_primary_research": ("EC3", "Not primary research"),
    "retracted": ("EC4", "Retracted"),
    "duplicate": ("", "Duplicate record"),
}
FT_LABELS = {
    "not_recommender": ("EC1", "Not recommendation"),
    "recommends_agents": ("EC1", "Recommends agents, not items"),
    "not_agentic": ("EC2", "Not agentic"),
    "wrong_document_type": ("EC3", "Document type"),
}

# Arithmetic closure: every box must follow from the one above it.
assert sum(src.values()) == identified
assert identified - no_abs - dups - types - window == screened
assert screened - kw_out == candidates
assert candidates - ta_out == sought
assert sought - not_retrieved == assessed
assert assessed - ft_out == included
assert sum(ta_reasons.values()) == ta_out
assert sum(ft_reasons.values()) == ft_out
assert set(ta_reasons) <= set(TA_LABELS), set(ta_reasons) - set(TA_LABELS)
assert set(ft_reasons) <= set(FT_LABELS), set(ft_reasons) - set(FT_LABELS)

BLUE, BLUE_BG = "#0B4F51", "#E6F3F2"
RED, RED_BG = "#9A5F0F", "#FBF1E2"
GREEN, GREEN_BG = "#2F6B2B", "#E9F2E6"
GREY = "#444444"

plt.rcParams["pdf.fonttype"] = 42   # TrueType, not Type 3 (journal PDF checks)
# Latin Modern Roman, the manuscript's body font (lmodern), as in figstyle.py
from matplotlib import font_manager  # noqa: E402
for _f in ("lmroman10-regular.otf", "lmroman10-bold.otf", "lmroman10-italic.otf"):
    _p = "/usr/share/texmf/fonts/opentype/public/lm/" + _f
    if os.path.exists(_p):
        font_manager.fontManager.addfont(_p)
plt.rcParams["font.family"] = "serif"
plt.rcParams["font.serif"] = ["Latin Modern Roman", "Nimbus Roman", "Liberation Serif", "DejaVu Serif"]
fig, ax = plt.subplots(figsize=(9.6, 11.2), dpi=220)
ax.set_xlim(0, 96); ax.set_ylim(0, 112); ax.axis("off")
fmt = lambda n: f"{n:,}"  # noqa: E731


def box(x, y, w, h, text, kind="main", bold_first=False, align="center", size=10.5):
    fc, ec = {"main": (BLUE_BG, BLUE), "out": (RED_BG, RED), "inc": (GREEN_BG, GREEN)}[kind]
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


def reason_text(reasons, labels):
    items = sorted(((labels[k][0], labels[k][1], n) for k, n in reasons.items()),
                   key=lambda t: (t[0] or "EC9", -t[2]))
    return "\n".join(f"{(ec + '  ') if ec else ''}{lab} ({n})" for ec, lab, n in items)


# phase bars
for label, col, (y0, y1) in [("Identification", "#0B4F51", (82, 108)), ("Screening", "#0F7C7E", (16, 80)),
                             ("Included", "#3F8F3A", (1.5, 11))]:
    ax.add_patch(plt.Rectangle((0.5, y0), 3.2, y1 - y0, color=col))
    ax.text(2.1, (y0 + y1) / 2, label, rotation=90, ha="center", va="center", fontsize=11,
            fontweight="bold", color="white")

MW, EW = 37, 46
M, E = 5.5, 5.5 + 37 + 3
cM = M + MW / 2

box(M, 82, MW, 26, f"Records identified\n(n = {fmt(identified)})\n\n"
    + "\n".join(f"{k} ({fmt(v)})" for k, v in src.items()), bold_first=True)
box(E, 88, EW, 14, "Removed before screening\n" + f"No abstract ({no_abs})\nDuplicates ({fmt(dups)})\n"
    f"Non-research document types ({types})\nOutside 2021–2026 ({window})", "out", bold_first=True, align="left")
arrow(M + MW, 95, E, 95, RED)

stages = [
    (70, 7, f"Records screened\n(n = {fmt(screened)})", f"Excluded by keyword rule ({fmt(kw_out)})", 7),
    (52, 7, f"Titles and abstracts assessed\n(n = {candidates})",
     f"Excluded ({ta_out})\n" + reason_text(ta_reasons, TA_LABELS), 24.5),
    (35, 7, f"Reports sought for retrieval\n(n = {sought})", f"Not retrieved ({not_retrieved})", 7),
    (18, 7, f"Reports assessed for eligibility\n(n = {assessed})",
     f"Excluded ({ft_out})\n" + reason_text(ft_reasons, FT_LABELS), 13),
]
prev = 82
for y, h, t, tx, eh in stages:
    box(M, y, MW, h, t)
    ey = y + h / 2 - eh / 2
    box(E, ey, EW, eh, tx, "out", bold_first="\n" in tx, align="left", size=10.5 if "\n" in tx else 10)
    arrow(M + MW, y + h / 2, E, y + h / 2, RED)
    arrow(cM, prev, cM, y + h)
    prev = y

box(M, 1.5, MW, 9.5, f"Studies included\n(n = {studies}; {included} reports)\n"
    f"{primary} primary, {N_SEC} secondary reports", "inc", bold_first=True, size=11.5)
arrow(cM, 18, cM, 11.2, GREEN)

fig.savefig(OUT, bbox_inches="tight", facecolor="white")
fig.savefig(OUT.replace(".png", ".pdf"), bbox_inches="tight", facecolor="white",
            metadata={"CreationDate": None})   # identical bytes when unchanged
print(f"wrote {OUT}: {identified} -> {screened} -> {candidates} -> {sought} -> {assessed} -> {included} "
      f"reports, {studies} studies")
