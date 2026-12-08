"""Figure 2.x -- where the screened records came from.

A two-column flow diagram over the 6,218 records retrieved before the December update
(both agency blocks, merged; Data/prisma/merged_pool_december.csv):
left  = the search source each record is credited to after deduplication,
right = the publisher of record, read from the DOI prefix.

Left nodes are coloured by source type (curated database / publisher library /
open index or repository) using the three validated SERIES hues; each flow
inherits its source's colour. Right-hand labels also give the number of
included reports from that publisher among these records.

Run from the repository root:
    python3 scripts/bibliometrics/make_source_flow.py
"""
from __future__ import annotations
import sys, pathlib
import numpy as np
import pandas as pd
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import figstyle as fs

POOL = "Data/prisma/merged_pool_december.csv"
LANDSCAPE = "Data/synthesis/landscape.csv"

PUBLISHERS = {          # DOI prefix -> label
    "10.1109": "IEEE",
    "10.1145": "ACM",
    "10.1007": "Springer",
    "10.1016": "Elsevier",
    "10.48550": "arXiv preprint",
}
RIGHT_ORDER = ["IEEE", "ACM", "Springer", "Elsevier", "Other publishers",
               "arXiv preprint", "No DOI"]

GROUPS = {   # source -> (type label, colour)
    "Scopus":           ("Curated database", fs.SERIES[0]),
    "Web of Science":   ("Curated database", fs.SERIES[0]),
    "IEEE Xplore":      ("Publisher library", fs.SERIES[1]),
    "OpenAlex":         ("Open index / repository", fs.SERIES[2]),
    "Semantic Scholar": ("Open index / repository", fs.SERIES[2]),
    "arXiv":            ("Open index / repository", fs.SERIES[2]),
}
LEFT_ORDER = list(GROUPS)


def publisher(doi, venue="") -> str:
    """Publisher from the DOI prefix. The arXiv API does not return arXiv's own
    DataCite DOI (10.48550/arXiv.<id>), so DOI-less records whose venue is
    arXiv are classed as arXiv preprints rather than as "No DOI"."""
    doi = str(doi).strip().lower() if pd.notna(doi) else ""
    if not doi:
        return "arXiv preprint" if "arxiv" in str(venue).lower() else "No DOI"
    prefix = doi.split("/")[0]
    return PUBLISHERS.get(prefix, "Other publishers")


def main() -> None:
    pool = pd.read_csv(POOL)
    pool["pub"] = [publisher(d, v) for d, v in zip(pool["DI"], pool["SO"])]
    flows = pd.crosstab(pool["SOURCE_DB"], pool["pub"])
    flows = flows.reindex(index=LEFT_ORDER, columns=RIGHT_ORDER, fill_value=0)
    total = int(flows.values.sum())
    assert total == 6218, total

    # included reports (landscape P/S) found in this pool, by DOI or normalised title
    norm = lambda t: "".join(ch for ch in str(t).lower() if ch.isalnum())
    dois = {str(d).strip().lower() for d in pool["DI"] if pd.notna(d) and str(d).strip()}
    titles = {norm(t) for t in pool["TI"]}
    land = pd.read_csv(LANDSCAPE, dtype=str).fillna("")
    land = land[land["category"].isin(["P", "S"])]
    hit = land[[d.strip().lower() in dois or norm(t) in titles for d, t in zip(land["doi"], land["title"])]]
    ft_pub = pd.Series([publisher(d, v) for d, v in zip(hit["doi"].replace("", np.nan), hit["venue"])]).value_counts()
    print(f"included reports in the pool: {len(hit)} of {len(land)}")
    k = total / 1271         # layout offsets below were tuned in record units for 1,271 records

    fs.apply()
    fig, ax = fs.figure(height=4.3)
    ax.set_axis_off()

    gap = 20 * k                 # records-equivalent vertical gap between nodes
    xl, xr, w = 0.0, 1.0, 0.035
    left_tot = flows.sum(axis=1)
    right_tot = flows.sum(axis=0)
    height = total + gap * (max(len(LEFT_ORDER), len(RIGHT_ORDER)) - 1)

    def stack(tots, order):
        span = tots.sum() + gap * (len(order) - 1)
        y = (height + span) / 2          # centre the column, stack downward
        pos = {}
        for k in order:
            pos[k] = (y - tots[k], y)
            y -= tots[k] + gap
        return pos

    lpos, rpos = stack(left_tot, LEFT_ORDER), stack(right_tot, RIGHT_ORDER)
    lcur = {k: v[1] for k, v in lpos.items()}   # running top offsets
    rcur = {k: v[1] for k, v in rpos.items()}

    # flows: left source order outer loop, right order inner, so bands nest
    for s in LEFT_ORDER:
        colour = GROUPS[s][1]
        for p in RIGHT_ORDER:
            n = flows.loc[s, p]
            if n == 0:
                continue
            y0t, y1t = lcur[s], rcur[p]
            y0b, y1b = y0t - n, y1t - n
            lcur[s], rcur[p] = y0b, y1b
            x0, x1 = xl + w, xr
            xm = (x0 + x1) / 2
            verts = [(x0, y0t), (xm, y0t), (xm, y1t), (x1, y1t),
                     (x1, y1b), (xm, y1b), (xm, y0b), (x0, y0b), (x0, y0t)]
            codes = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4,
                     Path.LINETO, Path.CURVE4, Path.CURVE4, Path.CURVE4,
                     Path.CLOSEPOLY]
            ax.add_patch(PathPatch(Path(verts, codes), facecolor=colour,
                                   alpha=0.38, lw=0.4, edgecolor=fs.SURFACE))

    # nodes + labels
    for s, (b, t) in lpos.items():
        ax.add_patch(Rectangle((xl, b), w, t - b, color=GROUPS[s][1], lw=0))
        ax.text(xl - 0.015, (b + t) / 2, f"{s}  {left_tot[s]:,}",
                ha="right", va="center", size=8.5, color=fs.INK)
    for p, (b, t) in rpos.items():
        ax.add_patch(Rectangle((xr, b), w, t - b, color=fs.INK_2, lw=0))
        ax.text(xr + w + 0.015, (b + t) / 2 + 6 * k, f"{p}  {right_tot[p]:,}",
                ha="left", va="bottom", size=8.5, color=fs.INK)
        ax.text(xr + w + 0.015, (b + t) / 2 + 2 * k,
                f"{int(ft_pub.get(p, 0))} included",
                ha="left", va="top", size=7.5, color=fs.INK_MUTED)

    ax.text(xl + w / 2, height + 32 * k, "Search source", ha="center",
            size=9, color=fs.INK_2, weight="bold")
    ax.text(xr + w / 2, height + 32 * k, "Publisher", ha="center",
            size=9, color=fs.INK_2, weight="bold")

    handles = [Rectangle((0, 0), 1, 1, color=c) for c in fs.SERIES]
    labels = ["Curated database", "Publisher library", "Open index / repository"]
    ax.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, -0.01),
              ncol=3, handlelength=1.2, columnspacing=1.6)

    ax.set_xlim(-0.42, 1.42)
    ax.set_ylim(-10, height + 50)
    fs.save(fig, "fig_source_flow")


if __name__ == "__main__":
    main()
