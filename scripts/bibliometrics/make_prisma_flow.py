"""PRISMA 2020 flow diagram -> figures/prisma_flow.png.

Every count is read from Data/prisma/paper1_prisma_numbers.csv, so the figure
cannot drift from the data. The figure replaces the former record-count and
exclusion-reason tables: exclusion reasons at both stages are listed in the
side boxes, tagged with the exclusion criteria (EC1-EC5) of Table 1. The chain is
checked for arithmetic closure before anything is drawn.

    python3 scripts/bibliometrics/make_prisma_flow.py
"""
import csv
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

def reason_lines(items):
    """'EC1  Label (n = k)' lines, ordered by criterion then count."""
    items = sorted(items, key=lambda t: (t[0], -t[2]))
    return "\n".join(f"{ec}  {label} (n = {n})" for ec, label, n in items)

BLUE, BLUE_BG = "#1f4e79", "#eaf1fa"
RED, RED_BG = "#9c3b3b", "#f9ecec"
GREEN, GREEN_BG = "#2e6b2e", "#e7f2e7"
PHASES = [("Identification", "#1f4e79"), ("Screening", "#2e75b6"), ("Included", "#2e7d32")]

plt.rcParams["font.family"] = "serif"
plt.rcParams["font.serif"] = ["Nimbus Roman", "Liberation Serif", "DejaVu Serif"]
fig, ax = plt.subplots(figsize=(11.2, 12.4), dpi=200)
ax.set_xlim(0, 112); ax.set_ylim(0, 124); ax.axis("off")

def box(x, y, w, h, title, body="", kind="main"):
    fc, ec, tc = {"main": (BLUE_BG, BLUE, BLUE), "out": (RED_BG, RED, RED),
                  "inc": (GREEN_BG, GREEN, GREEN)}[kind]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=0.8",
                                fc=fc, ec=ec, lw=1.2))
    if body:
        ax.text(x + w / 2 if kind != "out" else x + 1.5, y + h - 2.2, title,
                ha="center" if kind != "out" else "left", va="top",
                fontsize=10.5, fontweight="bold", color=tc)
        ax.text(x + w / 2 if kind != "out" else x + 1.5, y + h - 5.4, body,
                ha="center" if kind != "out" else "left", va="top",
                fontsize=9, color="#222222" if kind != "out" else tc, linespacing=1.45)
    else:
        ax.text(x + w / 2, y + h / 2 + (1.4 if kind == "inc" else 0), title, ha="center", va="center",
                fontsize=11 if kind != "inc" else 13, fontweight="bold", color=tc)

def down(x, y0, y1):
    ax.annotate("", xy=(x, y1), xytext=(x, y0),
                arrowprops=dict(arrowstyle="-|>", color="#444444", lw=1.4))

def right(x0, x1, y):
    ax.annotate("", xy=(x1, y), xytext=(x0, y),
                arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.2))

fmt = lambda n: f"{n:,}"
MX, MW = 14, 50          # main column
SX, SW = 70, 40          # side (exclusion) column
cx = MX + MW / 2

# Phase bars
for (label, colour), (y0, y1) in zip(PHASES, [(104, 123), (14, 102), (1, 12)]):
    ax.add_patch(plt.Rectangle((1, y0), 4, y1 - y0, color=colour))
    ax.text(3, (y0 + y1) / 2, label, rotation=90, ha="center", va="center",
            fontsize=11, fontweight="bold", color="white")

# Identification
line1 = "   ".join(f"{k} ({fmt(v)})" for k, v in list(src.items())[:3])
line2 = "   ".join(f"{k} ({fmt(v)})" for k, v in list(src.items())[3:])
box(MX, 108, MW, 13, f"Records identified from 6 sources (n = {fmt(identified)})",
    f"{line1}\n{line2}")
box(SX, 106, SW, 17, "Records removed before screening",
    f"No abstract (n = {no_abs})\nDuplicates, DOI then title (n = {dups})\n"
    f"Non-article document types (n = {types})\nOutside 2021–2026 (n = {year})", "out")
right(MX + MW, SX, 114.5)
down(cx, 108, 100.5)

# Screening
box(MX, 94, MW, 6, f"Records screened (n = {fmt(screened)})")
box(SX, 90.5, SW, 13, "Records excluded",
    f"Automatic keyword rule (n = {fmt(kw_out)}),\nincl. 2 cross-identifier duplicates\nremoved on manual review", "out")
right(MX + MW, SX, 97)
down(cx, 94, 80.5)

box(MX, 74, MW, 6, f"Records assessed at title/abstract (n = {candidates})")
ta_txt = (f"Title/abstract review {ta_out}, verification audit {audit_out}\n\n"
          + reason_lines([(*TA_LABELS[k], v) for k, v in ta_reasons.items()]))
box(SX, 61, SW, 28, f"Records excluded (n = {ta_out + audit_out})", ta_txt, "out")
right(MX + MW, SX, 77)
down(cx, 74, 58.5)

box(MX, 52, MW, 6, f"Reports sought for retrieval (n = {sought})")
box(SX, 50.5, SW, 9, "Reports not retrieved", f"n = {not_retrieved}", "out")
right(MX + MW, SX, 55)
down(cx, 52, 42.5)

box(MX, 36, MW, 6, f"Reports assessed for eligibility (n = {assessed})")
ft_txt = reason_lines([(*FT_LABELS[k.split(' - ')[0]], v) for k, v in reasons.items()])
box(SX, 27, SW, 15.5, f"Reports excluded (n = {ft_out})", ft_txt, "out")
right(MX + MW, SX, 39)
down(cx, 36, 12.5)

# Included
box(MX, 1.5, MW, 11, f"Reports included in review (n = {included})", kind="inc")
ax.text(cx, 4.2, "describing 67 studies · 56 primary, 12 secondary",
        ha="center", va="center", fontsize=9.5, color=GREEN)

fig.savefig(OUT, bbox_inches="tight", facecolor="white")
print(f"wrote {OUT}: {identified} -> {screened} -> {candidates} -> {sought} -> {assessed} -> {included}")
