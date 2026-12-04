"""Taxonomy tree of agentic recommender systems -> figures/fig_taxonomy.pdf/.png

Draws the five framework dimensions of Table 4 as a top-down tree: the field
at the root, one column per dimension, and its characteristics below in the
table's order. Each characteristic box is shaded in proportion to the share of
the 55 classified systems that hold it; residual categories are grey and
italic. Counts are read from Data/synthesis/_taxonomy_coded.csv (primary,
classified systems) and checked against the published table before drawing.

    python3 scripts/bibliometrics/make_taxonomy_figure.py
"""
from __future__ import annotations
import sys, pathlib, textwrap
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Rectangle

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import figstyle as fs

SRC = "Data/synthesis/_taxonomy_coded.csv"

# (dimension, column, [(code value, label, residual?)]) -- order as in Table 4
DIMS = [
    ("Agentic role", "agent_role", [
        ("agent-as-recommender", "In-loop recommender", False),
        ("agent-as-simulator", "User simulator", False),
        ("agent-as-benchmark", "Benchmark or environment", False),
        ("agent-assisted", "Agent-assisted recommender", False),
        ("agent-as-adversary", "Adversary", False),
        ("agent-as-optimiser", "Recommender optimiser", False),
    ]),
    ("Coordination", "coord", [
        ("Role pipeline", "Role pipeline", False),
        ("Single agent", "Single agent", False),
        ("Orchestrated roles", "Orchestrated roles", False),
        ("Composite / other", "Composite or other", True),
        ("User/item agents", "User and item agents", False),
        ("Entity/population agents", "Entity or\npopulation agents", False),
        ("Peer / adversarial", "Peer or adversarial", False),
    ]),
    ("Memory", "memory_g", [
        ("Flat profile", "Flat profile", True),
        (None, "None", False),
        ("Tiered", "Tiered", False),
        ("External store", "External store", False),
        ("Graph / collaborative", "Graph or collaborative", False),
    ]),
    ("Optimisation", "optimisation", [
        ("none", "Not optimised", False),
        ("rec", "Recommendation objective", False),
        ("proxy", "Proxy objective", False),
    ]),
    ("Agentic span", "span_n", [
        (1.0, "One stage", False),
        (2.0, "Two stages", False),
        (3.0, "Three stages", False),
        (4.0, "Four stages", False),
        (None, "Not applicable", False),
    ]),
]
# Published counts (Table 4), checked so the figure cannot drift from the text.
EXPECTED = {
    # 81 systems: 55 core + 26 from the supplementary RL search (Nov-Dec 2026)
    "Agentic role": [60, 5, 4, 9, 2, 1],
    "Coordination": [20, 16, 10, 20, 5, 8, 2],
    "Memory": [25, 40, 6, 6, 4],
    "Optimisation": [28, 42, 11],
    "Agentic span": [29, 23, 16, 12, 1],
}


def count(df, col, val):
    return int(df[col].isna().sum()) if val is None else int((df[col] == val).sum())


def main() -> None:
    d = pd.read_csv(SRC)
    d = d[(d["category"] == "P") & (d["classified"] == True)]  # noqa: E712
    total = len(d)
    assert total == 81, total  # 55 core + 26 supplementary
    tree = []
    for dim, col, leaves in DIMS:
        ns = [count(d, col, v) for v, _, _ in leaves]
        assert ns == EXPECTED[dim], (dim, ns)
        assert sum(ns) == total, (dim, sum(ns))
        tree.append((dim, [(lab, n, res) for (_, lab, res), n in zip(leaves, ns)]))

    fs.apply()
    LIGHT, MID, DARK = fs.RAMP[0], fs.PRIMARY, fs.RAMP[-1]

    fig, ax = fs.figure(height=3.9)
    ax.set_axis_off()
    W, H = 100, 70
    ax.set_xlim(0, W)

    ncol, gap = len(tree), 0.8
    cw = (W - gap * (ncol - 1)) / ncol
    xs = [i * (cw + gap) for i in range(ncol)]

    # Root
    rw, rh, ry = 52, 5.6, H - 6.0
    ax.add_patch(FancyBboxPatch(((W - rw) / 2, ry), rw, rh,
                                boxstyle="round,pad=0,rounding_size=1.0", fc=DARK, ec="none"))
    ax.text(W / 2, ry + rh / 2, "Agentic recommender systems", ha="center", va="center",
            size=9.5, color="white", weight="bold")

    # Bus from root to the five dimension headers
    hh = 4.6
    bus = ry - 3.0
    hy = bus - 3.0 - hh
    ax.plot([W / 2, W / 2], [ry, bus], color=fs.INK_MUTED, lw=0.8)
    ax.plot([xs[0] + cw / 2, xs[-1] + cw / 2], [bus, bus], color=fs.INK_MUTED, lw=0.8)

    lh, lgap = 4.3, 0.75                 # leaf box height and gap
    ymin = H
    for x, (dim, leaves) in zip(xs, tree):
        cx = x + cw / 2
        ax.plot([cx, cx], [bus, hy + hh], color=fs.INK_MUTED, lw=0.8)
        ax.add_patch(FancyBboxPatch((x, hy), cw, hh, boxstyle="round,pad=0,rounding_size=0.8",
                                    fc=MID, ec="none"))
        ax.text(cx, hy + hh / 2, dim, ha="center", va="center", size=8.6,
                color="white", weight="bold")

        # Trunk down the left edge of the column, one tick per leaf
        tx, bx = x + 0.6, x + 1.5
        bw = cw - 1.5
        y = hy - 2.0
        mids = []
        for lab, n, res in leaves:
            y0 = y - lh
            mids.append(y0 + lh / 2)
            ax.add_patch(Rectangle((bx, y0), bw, lh, fc=fs.SURFACE, ec=fs.INK_MUTED, lw=0.5))
            ax.add_patch(Rectangle((bx, y0), bw * n / total, lh,
                                   fc=fs.NEUTRAL if res else LIGHT, ec="none"))
            wrapped = lab if "\n" in lab else textwrap.fill(lab, 15, break_long_words=False)
            two = "\n" in wrapped
            ax.text(bx + 0.6, y0 + lh / 2, wrapped,
                    ha="left", va="center", size=7.0, color=fs.INK_2 if res else fs.INK,
                    style="italic" if res else "normal", linespacing=1.05)
            # on a two-line label the count sits beside the shorter line
            if two:
                l1, l2 = wrapped.split("\n")[:2]
                cy = y0 + (lh * 0.73 if len(l1) < len(l2) else lh * 0.27)
            else:
                cy = y0 + lh / 2
            ax.text(bx + bw - 0.5, cy, str(n), ha="right", va="center",
                    size=7, color=fs.INK, weight="bold")
            ymin = min(ymin, y0)
            y = y0 - lgap
        ax.plot([tx, tx], [hy, mids[-1]], color=fs.INK_MUTED, lw=0.6)
        for m in mids:
            ax.plot([tx, bx], [m, m], color=fs.INK_MUTED, lw=0.6)

    # Key
    ky = ymin - 5.0
    ax.set_ylim(ky - 1.0, H)
    ax.add_patch(Rectangle((0, ky), 3.2, 2.2, fc=LIGHT, ec=fs.INK_MUTED, lw=0.5))
    ax.text(4.2, ky + 1.1, f"Shading: share of the {total} classified systems",
            ha="left", va="center", size=6.8, color=fs.INK_2)
    ax.add_patch(Rectangle((44, ky), 3.2, 2.2, fc=fs.NEUTRAL, ec=fs.INK_MUTED, lw=0.5))
    ax.text(48.2, ky + 1.1, "Residual category (defined by exclusion)", ha="left",
            va="center", size=6.8, color=fs.INK_2, style="italic")
    fs.save(fig, "fig_taxonomy")


if __name__ == "__main__":
    main()
